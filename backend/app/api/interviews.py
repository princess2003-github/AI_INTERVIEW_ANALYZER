"""REST endpoints for adaptive technical interviews and conceptual answer evaluation (Modules 5, 6, 7)."""

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from backend.app.api.deps import get_current_user
from backend.app.database.session import get_db
from backend.app.models.interview import (
    CandidateAnswer,
    InterviewEvaluation,
    InterviewQuestion,
    InterviewSession,
)
from backend.app.models.user import User
from backend.app.schemas.interview import (
    AnswerSubmissionResponse,
    EvaluationOut,
    InterviewSessionOut,
    InterviewStartRequest,
    QuestionOut,
    SubmitAnswerRequest,
)
from backend.app.services.adaptive_engine import (
    compute_next_state,
    initial_difficulty_and_mastery,
    select_or_generate_question,
)
from backend.app.services.evaluation_service import evaluate_candidate_answer
from backend.app.services.report_service import generate_performance_report

router = APIRouter(prefix="/api/interviews", tags=["Adaptive Interviews"])


def _load_session_full(db: Session, session_id: int, user_id: int) -> InterviewSession:
    session = db.scalar(
        select(InterviewSession)
        .options(
            joinedload(InterviewSession.questions)
            .joinedload(InterviewQuestion.answer)
            .joinedload(CandidateAnswer.evaluation)
        )
        .where(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session


@router.post("/start", response_model=InterviewSessionOut, status_code=status.HTTP_201_CREATED)
def start_interview(
    payload: InterviewStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Initialize an adaptive interview session and generate Question 1."""
    init_diff, init_mastery = initial_difficulty_and_mastery(payload.experience_level)
    target_skills = [s.strip() for s in payload.target_skills if s.strip()]
    if not target_skills:
        target_skills = [payload.programming_language, payload.domain]

    session = InterviewSession(
        user_id=current_user.id,
        domain=payload.domain,
        programming_language=payload.programming_language,
        target_skills=target_skills,
        experience_level=payload.experience_level,
        duration_minutes=payload.duration_minutes,
        max_questions=payload.max_questions,
        current_difficulty=init_diff,
        mastery_score=init_mastery,
        status="in_progress",
    )
    db.add(session)
    db.flush()

    q_data = select_or_generate_question(
        domain=session.domain,
        programming_language=session.programming_language,
        target_skills=session.target_skills,
        difficulty_int=session.current_difficulty,
        sequence_order=1,
        previous_questions=[],
    )
    q1 = InterviewQuestion(
        session_id=session.id,
        sequence_order=1,
        **q_data,
    )
    db.add(q1)
    db.commit()
    return _load_session_full(db, session.id, current_user.id)


@router.get("", response_model=List[InterviewSessionOut])
def list_my_interviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all interview sessions belonging to the authenticated user."""
    sessions = db.scalars(
        select(InterviewSession)
        .options(
            joinedload(InterviewSession.questions)
            .joinedload(InterviewQuestion.answer)
            .joinedload(CandidateAnswer.evaluation)
        )
        .where(InterviewSession.user_id == current_user.id)
        .order_by(desc(InterviewSession.started_at))
    ).unique().all()
    return sessions


@router.get("/{session_id}", response_model=InterviewSessionOut)
def get_interview_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get complete state, questions, answers, and evaluations for an interview session."""
    return _load_session_full(db, session_id, current_user.id)


@router.post("/{session_id}/answer", response_model=AnswerSubmissionResponse)
def submit_answer(
    session_id: int,
    payload: SubmitAnswerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Evaluate candidate answer, update adaptive difficulty, and generate next question or finish."""
    session = _load_session_full(db, session_id, current_user.id)
    if session.status != "in_progress":
        raise HTTPException(status_code=400, detail="This interview session is already completed.")

    question = next((q for q in session.questions if q.id == payload.question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found in this session.")
    if question.answer is not None:
        raise HTTPException(status_code=400, detail="This question has already been answered.")

    # Persist candidate answer
    ans = CandidateAnswer(
        question_id=question.id,
        user_id=current_user.id,
        answer_text=payload.answer_text.strip(),
        time_taken_seconds=payload.time_taken_seconds,
    )
    db.add(ans)
    db.flush()

    # Evaluate answer conceptually
    eval_data = evaluate_candidate_answer(
        question_text=question.question_text,
        expected_concepts=question.expected_concepts,
        candidate_answer=ans.answer_text,
        skill_tag=question.skill_tag,
        difficulty_level=question.difficulty_level,
    )

    recent_scores = [
        q.answer.evaluation.score
        for q in session.questions
        if q.answer and q.answer.evaluation
    ] + [eval_data["score"]]

    next_diff, new_mastery, correctness = compute_next_state(
        current_difficulty=session.current_difficulty,
        current_mastery=session.mastery_score,
        latest_score=eval_data["score"],
        recent_scores=recent_scores,
    )

    evaluation = InterviewEvaluation(
        answer_id=ans.id,
        score=eval_data["score"],
        correctness_label=correctness,
        matched_concepts=eval_data["matched_concepts"],
        missing_concepts=eval_data["missing_concepts"],
        feedback_summary=eval_data["feedback_summary"],
        improvement_suggestions=eval_data["improvement_suggestions"],
        evaluation_mode=eval_data["evaluation_mode"],
        next_difficulty=next_diff,
        latency_ms=eval_data["latency_ms"],
    )
    db.add(evaluation)

    session.current_difficulty = next_diff
    session.mastery_score = new_mastery

    answered_count = len(recent_scores)
    next_question_obj = None
    report_id = None

    if answered_count >= session.max_questions:
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        session.overall_score = round(sum(recent_scores) / len(recent_scores), 2)
        db.commit()
        db.refresh(evaluation)
        report = generate_performance_report(db, session.id)
        report_id = report.id
    else:
        prev_texts = [q.question_text for q in session.questions]
        next_q_data = select_or_generate_question(
            domain=session.domain,
            programming_language=session.programming_language,
            target_skills=session.target_skills,
            difficulty_int=next_diff,
            sequence_order=answered_count + 1,
            previous_questions=prev_texts,
        )
        next_question_obj = InterviewQuestion(
            session_id=session.id,
            sequence_order=answered_count + 1,
            **next_q_data,
        )
        db.add(next_question_obj)
        db.commit()
        db.refresh(evaluation)
        db.refresh(next_question_obj)

    return AnswerSubmissionResponse(
        session_status=session.status,
        current_difficulty=session.current_difficulty,
        mastery_score=session.mastery_score,
        evaluation=EvaluationOut.model_validate(evaluation),
        next_question=QuestionOut.model_validate(next_question_obj) if next_question_obj else None,
        report_id=report_id,
    )


@router.post("/{session_id}/finish")
def finish_interview_early(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Finish an interview session early and generate its performance report."""
    session = _load_session_full(db, session_id, current_user.id)
    if session.status != "completed":
        scores = [
            q.answer.evaluation.score
            for q in session.questions
            if q.answer and q.answer.evaluation
        ]
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        session.overall_score = round(sum(scores) / len(scores), 2) if scores else 0.0
        db.commit()
    report = generate_performance_report(db, session.id)
    return {"session_id": session.id, "report_id": report.id, "overall_score": report.overall_score}

