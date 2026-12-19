"""Business logic for Job Description ingestion, NLP skill extraction, and trend aggregation."""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.models.skills import ExtractedSkill, JobDescription, SkillDemandHistory
from backend.app.utils.job_parser import parse_date_safe
from backend.app.utils.taxonomy import (
    extract_skills_keyword_baseline,
    get_domains,
    infer_job_domain,
)
from ml_models.bert.skill_extractor import get_bert_extractor

JOB_DATASET_CSV = PROJECT_ROOT / "datasets" / "job_descriptions.csv"
TIMESERIES_CSV = PROJECT_ROOT / "datasets" / "skill_demand_timeseries.csv"
BERT_EVAL_JSON = PROJECT_ROOT / "trained_models" / "bert_eval_metrics.json"


def extract_skills_for_text(text: str, method: str = "bert_semantic") -> List[Dict]:
    """Extract technical skills using either BERT semantic matching or keyword baseline."""
    if method == "keyword_baseline":
        return extract_skills_keyword_baseline(text)
    extractor = get_bert_extractor()
    return extractor.extract(text)


def ingest_jobs(
    db: Session,
    records: List[Dict],
    uploaded_by: Optional[int] = None,
    source_type: str = "user_upload",
    source_name: Optional[str] = None,
    extraction_method: str = "bert_semantic",
) -> Dict:
    """Persist job descriptions and extract skills for each posting."""
    batch_id = str(uuid.uuid4())[:12]
    jobs_created = 0
    skills_created = 0

    for rec in records:
        domain = infer_job_domain(rec["title"], rec["description_text"], rec.get("domain"))
        job = JobDescription(
            uploaded_by=uploaded_by,
            title=rec["title"],
            company=rec.get("company"),
            location=rec.get("location"),
            domain=domain,
            description_text=rec["description_text"],
            posted_date=rec.get("posted_date"),
            source_type=rec.get("source_type", source_type),
            source_name=rec.get("source_name", source_name),
            batch_id=batch_id,
        )
        db.add(job)
        db.flush()  # Obtain job.id before inserting child skills
        jobs_created += 1

        extracted = extract_skills_for_text(rec["description_text"], method=extraction_method)
        for item in extracted:
            db.add(
                ExtractedSkill(
                    job_id=job.id,
                    raw_term=item["raw_term"][:120],
                    canonical_skill=item["canonical_skill"],
                    domain_category=item["domain_category"],
                    extraction_method=item["extraction_method"],
                    confidence_score=float(item["confidence_score"]),
                )
            )
            skills_created += 1

    db.commit()
    return {
        "batch_id": batch_id,
        "jobs_ingested": jobs_created,
        "skills_extracted": skills_created,
        "extraction_method": extraction_method,
    }


def seed_builtin_datasets(db: Session, max_jobs: int = 150) -> Dict:
    """
    Load built-in real datasets from `datasets/` into the database if not already present.
    """
    existing_jobs = db.scalar(select(func.count(JobDescription.id))) or 0
    existing_hist = db.scalar(select(func.count(SkillDemandHistory.id))) or 0

    jobs_seeded = 0
    skills_seeded = 0
    hist_seeded = 0

    if existing_jobs == 0 and JOB_DATASET_CSV.exists():
        df = pd.read_csv(JOB_DATASET_CSV).head(max_jobs)
        records = []
        for _, row in df.iterrows():
            desc = str(row.get("description") or "").strip()
            if len(desc) < 20:
                continue
            records.append(
                {
                    "title": str(row.get("title") or "Software Engineer")[:200],
                    "company": str(row.get("company") or "")[:160] or None,
                    "location": str(row.get("location") or "")[:160] or None,
                    "domain": str(row.get("domain") or "") or None,
                    "description_text": desc,
                    "posted_date": parse_date_safe(row.get("posted_date")),
                    "source_type": str(row.get("source_type") or "builtin_real"),
                    "source_name": str(row.get("source_name") or "datasets/job_descriptions.csv"),
                }
            )
        res = ingest_jobs(
            db,
            records,
            uploaded_by=None,
            source_type="builtin_real",
            source_name="datasets/job_descriptions.csv",
            extraction_method="bert_semantic",
        )
        jobs_seeded = res["jobs_ingested"]
        skills_seeded = res["skills_extracted"]

    if existing_hist == 0 and TIMESERIES_CSV.exists():
        ts_df = pd.read_csv(TIMESERIES_CSV)
        for _, row in ts_df.iterrows():
            p_date = parse_date_safe(row.get("period_date"))
            if not p_date:
                continue
            db.add(
                SkillDemandHistory(
                    skill_name=str(row["skill_name"]),
                    domain_category=str(row["domain_category"]),
                    period_date=p_date,
                    mention_count=int(row["mention_count"]),
                    demand_share=float(row["demand_share"]),
                    is_synthetic=bool(row.get("is_synthetic", False)),
                    source_label=str(row.get("source_label") or "huggingface:lukebarousse/data_jobs"),
                )
            )
            hist_seeded += 1
        db.commit()

    return {
        "jobs_seeded": jobs_seeded,
        "skills_seeded": skills_seeded,
        "history_points_seeded": hist_seeded,
    }


def _compute_skill_growth_map(db: Session) -> Dict[str, float]:
    """Compare recent 4 periods vs prior 4 periods in SkillDemandHistory for emerging growth %."""
    rows = db.execute(
        select(
            SkillDemandHistory.skill_name,
            SkillDemandHistory.period_date,
            SkillDemandHistory.mention_count,
        ).order_by(SkillDemandHistory.skill_name, SkillDemandHistory.period_date)
    ).all()

    by_skill: Dict[str, List[int]] = defaultdict(list)
    for skill, _pdate, cnt in rows:
        by_skill[skill].append(cnt)

    growth_map: Dict[str, float] = {}
    for skill, counts in by_skill.items():
        if len(counts) < 6:
            continue
        mid = len(counts) // 2
        prev_avg = sum(counts[:mid]) / max(1, mid)
        recent_avg = sum(counts[mid:]) / max(1, len(counts) - mid)
        if prev_avg > 0:
            growth_map[skill] = round(((recent_avg - prev_avg) / prev_avg) * 100.0, 2)
    return growth_map


def get_skill_analysis_summary(
    db: Session,
    domain: Optional[str] = None,
    limit: int = 20,
) -> Dict:
    """Compute aggregated skill frequencies, domain distribution, and BERT metadata."""
    job_query = select(func.count(JobDescription.id))
    if domain and domain != "All":
        job_query = job_query.where(JobDescription.domain == domain)
    total_jobs = db.scalar(job_query) or 0

    skill_base = select(
        ExtractedSkill.canonical_skill,
        ExtractedSkill.domain_category,
        func.count(ExtractedSkill.id).label("cnt"),
    )
    if domain and domain != "All":
        skill_base = skill_base.where(ExtractedSkill.domain_category == domain)

    grouped = db.execute(
        skill_base.group_by(ExtractedSkill.canonical_skill, ExtractedSkill.domain_category).order_by(
            desc("cnt")
        )
    ).all()

    total_extracted = sum(row.cnt for row in grouped)
    unique_skills = len(grouped)
    growth_map = _compute_skill_growth_map(db)

    top_skills = []
    denom = max(1, total_jobs)
    for row in grouped[:limit]:
        top_skills.append(
            {
                "canonical_skill": row.canonical_skill,
                "domain_category": row.domain_category,
                "mention_count": row.cnt,
                "demand_share_pct": round((row.cnt / denom) * 100.0, 2),
                "growth_rate_pct": growth_map.get(row.canonical_skill),
            }
        )

    # Domain breakdown across all domains
    domain_skill_counts = dict(
        db.execute(
            select(ExtractedSkill.domain_category, func.count(ExtractedSkill.id)).group_by(
                ExtractedSkill.domain_category
            )
        ).all()
    )
    domain_job_counts = dict(
        db.execute(
            select(JobDescription.domain, func.count(JobDescription.id)).group_by(JobDescription.domain)
        ).all()
    )
    domain_breakdown = [
        {
            "domain": dom,
            "skill_mentions": int(domain_skill_counts.get(dom, 0)),
            "job_count": int(domain_job_counts.get(dom, 0)),
        }
        for dom in get_domains()
    ]

    eval_metrics = None
    if BERT_EVAL_JSON.exists():
        try:
            with open(BERT_EVAL_JSON, "r", encoding="utf-8") as f:
                eval_metrics = json.load(f)
        except Exception:
            eval_metrics = None

    extractor = get_bert_extractor()
    return {
        "total_jobs": total_jobs,
        "total_extracted_skills": total_extracted,
        "unique_skills": unique_skills,
        "top_skills": top_skills,
        "domain_breakdown": domain_breakdown,
        "bert_model_info": extractor.status_info,
        "evaluation_metrics": eval_metrics,
    }

