"""User ORM model for authentication, profile preferences, and history ownership."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import DateTime, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False)
    target_role: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    experience_level: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    preferred_languages: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    target_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    theme_preference: Mapped[str] = mapped_column(String(16), default="dark", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    job_descriptions: Mapped[List["JobDescription"]] = relationship(
        back_populates="uploader", cascade="all, delete-orphan"
    )
    interview_sessions: Mapped[List["InterviewSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    candidate_answers: Mapped[List["CandidateAnswer"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    performance_reports: Mapped[List["PerformanceReport"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

