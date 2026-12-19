"""Adaptive interview, evaluation, and performance report ORM models."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain: Mapped[str] = mapped_column(String(64), nullable=False)
    programming_language: Mapped[str] = mapped_column(String(64), nullable=False)
    target_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    experience_level: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    max_questions: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    current_difficulty: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    mastery_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="in_progress", nullable=False, index=True)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="interview_sessions")
    questions: Mapped[List["InterviewQuestion"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewQuestion.sequence_order",
    )
    report: Mapped[Optional["PerformanceReport"]] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    skill_tag: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    difficulty_level: Mapped[str] = mapped_column(String(32), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    expected_concepts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(32), default="llm", nullable=False)
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    session: Mapped["InterviewSession"] = relationship(back_populates="questions")
    answer: Mapped[Optional["CandidateAnswer"]] = relationship(
        back_populates="question", uselist=False, cascade="all, delete-orphan"
    )


class CandidateAnswer(Base):
    __tablename__ = "candidate_answers"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("interview_questions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    time_taken_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    question: Mapped["InterviewQuestion"] = relationship(back_populates="answer")
    user: Mapped["User"] = relationship(back_populates="candidate_answers")
    evaluation: Mapped[Optional["InterviewEvaluation"]] = relationship(
        back_populates="answer", uselist=False, cascade="all, delete-orphan"
    )


class InterviewEvaluation(Base):
    __tablename__ = "interview_evaluations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    answer_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_answers.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    correctness_label: Mapped[str] = mapped_column(String(32), nullable=False)
    matched_concepts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_concepts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    feedback_summary: Mapped[str] = mapped_column(Text, nullable=False)
    improvement_suggestions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    evaluation_mode: Mapped[str] = mapped_column(String(32), default="llm", nullable=False)
    next_difficulty: Mapped[int] = mapped_column(Integer, nullable=False)
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    answer: Mapped["CandidateAnswer"] = relationship(back_populates="evaluation")


class PerformanceReport(Base):
    __tablename__ = "performance_reports"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    strong_areas: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weak_areas: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_concepts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommended_emerging_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    learning_roadmap: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    session: Mapped["InterviewSession"] = relationship(back_populates="report")
    user: Mapped["User"] = relationship(back_populates="performance_reports")

