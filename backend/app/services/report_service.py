"""Module 8 & 9: Personalized Performance Report, Skill-Gap Analysis, and Analytics Dashboard."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from backend.app.models.interview import (
    CandidateAnswer,
    InterviewQuestion,
    InterviewSession,
    PerformanceReport,
)
from backend.app.models.skills import ExtractedSkill, JobDescription
from backend.app.services.prediction_service import list_predicted_skills
from backend.app.services.skill_service import get_skill_analysis_summary


def generate_performance_report(db: Session, session_id: int) -> PerformanceReport:
    """Compute and persist a comprehensive skill-gap report and learning roadmap for a session."""
    existing = db.scalar(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    if existing:
        return existing

    session = db.scalar(
        select(InterviewSession)
        .options(
            joinedload(InterviewSession.questions)
            .joinedload(InterviewQuestion.answer)
            .joinedload(CandidateAnswer.evaluation)
        )
        .where(InterviewSession.id == session_id)
    )
    if not session:
        raise ValueError(f"InterviewSession {session_id} not found.")

    skill_scores: Dict[str, List[float]] = defaultdict(list)
    missing_concepts_all: List[str] = []
    all_scores: List[float] = []

    for q in session.questions:
        if q.answer and q.answer.evaluation:
            ev = q.answer.evaluation
            all_scores.append(ev.score)
            skill_scores[q.skill_tag].append(ev.score)
            for mc in ev.missing_concepts:
                if mc not in missing_concepts_all:
                    missing_concepts_all.append(mc)

    overall_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
    skill_breakdown = {
        skill: round(sum(vals) / len(vals), 2) for skill, vals in skill_scores.items()
    }
    strong_areas = [s for s, sc in skill_breakdown.items() if sc >= 72.0]
    weak_areas = [s for s, sc in skill_breakdown.items() if sc < 65.0]

    # Recommend top emerging market skills not yet mastered by the candidate
    market_summary = get_skill_analysis_summary(db, domain=None, limit=15)
    recommended_emerging = []
    for item in market_summary.get("top_skills", []):
        sk = item["canonical_skill"]
        if sk not in strong_areas:
            recommended_emerging.append(
                {
                    "skill": sk,
                    "domain": item["domain_category"],
                    "demand_share_pct": item["demand_share_pct"],
                    "growth_rate_pct": item.get("growth_rate_pct"),
                    "reason": (
                        f"High market demand ({item['demand_share_pct']}% of analyzed roles)"
                        + (f" with {item['growth_rate_pct']}% recent growth" if item.get("growth_rate_pct") else "")
                    ),
                }
            )
        if len(recommended_emerging) >= 5:
            break

    # Build structured 3-phase personalized learning roadmap
    roadmap = []
    if weak_areas or missing_concepts_all:
        roadmap.append(
            {
                "phase": "Phase 1 (Weeks 1–2): Close Conceptual Gaps",
                "focus_skills": weak_areas or list(skill_breakdown.keys())[:2],
                "action_items": [
                    f"Master missing concept: {c}" for c in missing_concepts_all[:4]
                ]
                or ["Review core theoretical foundations and write annotated code examples."],
            }
        )
    roadmap.append(
        {
            "phase": "Phase 2 (Weeks 3–4): Applied Coding & System Design",
            "focus_skills": session.target_skills[:3] or [session.programming_language],
            "action_items": [
                f"Build a small end-to-end {session.domain} project using {session.programming_language}.",
                "Practice 5 timed intermediate/advanced scenario problems explaining trade-offs aloud.",
            ],
        }
    )
    roadmap.append(
        {
            "phase": "Phase 3 (Weeks 5–6): Emerging Market Alignment",
            "focus_skills": [r["skill"] for r in recommended_emerging[:3]],
            "action_items": [
                f"Adopt {r['skill']} ({r['domain']}) — {r['reason']}."
                for r in recommended_emerging[:3]
            ]
            or ["Retake an adaptive interview at the next difficulty tier to verify mastery."],
        }
    )

    report = PerformanceReport(
        session_id=session.id,
        user_id=session.user_id,
        overall_score=overall_score,
        skill_breakdown=skill_breakdown,
        strong_areas=strong_areas,
        weak_areas=weak_areas,
        missing_concepts=missing_concepts_all,
        recommended_emerging_skills=recommended_emerging,
        learning_roadmap=roadmap,
    )
    db.add(report)
    session.overall_score = overall_score
    db.add(session)
    db.commit()
    db.refresh(report)
    return report


def get_dashboard_analytics(db: Session, user_id: int) -> Dict:
    """Aggregate KPIs, emerging trends, LSTM highlights, interview scores, and skill gaps for Module 9."""
    total_jobs = db.scalar(select(func.count(JobDescription.id))) or 0
    total_extracted = db.scalar(select(func.count(ExtractedSkill.id))) or 0
    skill_summary = get_skill_analysis_summary(db, domain=None, limit=8)

    # Top LSTM emerging forecasts
    try:
        pred_overview = list_predicted_skills(db)
        top_forecasts = sorted(
            pred_overview.get("skills", []),
            key=lambda x: x.get("forecast_change_pct", 0.0),
            reverse=True,
        )[:6]
    except Exception:
        top_forecasts = []

    # User's interview history & skill gap calculation
    sessions = db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == user_id)
        .order_by(desc(InterviewSession.started_at))
    ).all()
    reports = db.scalars(
        select(PerformanceReport)
        .where(PerformanceReport.user_id == user_id)
        .order_by(desc(PerformanceReport.created_at))
    ).all()

    completed = [s for s in sessions if s.status == "completed" and s.overall_score is not None]
    avg_interview_score = (
        round(sum(s.overall_score for s in completed) / len(completed), 2) if completed else 0.0
    )

    # Aggregate user's average score per skill across reports
    user_skill_scores: Dict[str, List[float]] = defaultdict(list)
    for rep in reports:
        for sk, sc in (rep.skill_breakdown or {}).items():
            user_skill_scores[sk].append(float(sc))

    skill_gaps = []
    for item in skill_summary.get("top_skills", [])[:8]:
        sk = item["canonical_skill"]
        scores_for_sk = user_skill_scores.get(sk, [])
        candidate_prof = round(sum(scores_for_sk) / len(scores_for_sk), 1) if scores_for_sk else 0.0
        market_demand = item["demand_share_pct"]
        skill_gaps.append(
            {
                "skill": sk,
                "market_demand_pct": market_demand,
                "candidate_score": candidate_prof,
                "gap_status": (
                    "Strong"
                    if candidate_prof >= 75
                    else ("Developing" if candidate_prof >= 45 else "Gap / Untested")
                ),
            }
        )

    return {
        "kpis": {
            "total_job_descriptions": total_jobs,
            "total_extracted_skills": total_extracted,
            "unique_skills": skill_summary["unique_skills"],
            "completed_interviews": len(completed),
            "average_interview_score": avg_interview_score,
        },
        "top_demanded_skills": skill_summary["top_skills"],
        "domain_breakdown": skill_summary["domain_breakdown"],
        "emerging_forecasts": top_forecasts,
        "skill_gaps": skill_gaps,
        "interview_trend": [
            {
                "session_id": s.id,
                "date": s.started_at.strftime("%Y-%m-%d"),
                "domain": s.domain,
                "score": s.overall_score,
            }
            for s in reversed(completed[:10])
        ],
        "recent_interviews": [
            {
                "id": s.id,
                "domain": s.domain,
                "programming_language": s.programming_language,
                "experience_level": s.experience_level,
                "status": s.status,
                "overall_score": s.overall_score,
                "started_at": s.started_at,
                "has_report": any(r.session_id == s.id for r in reports),
            }
            for s in sessions[:8]
        ],
    }

