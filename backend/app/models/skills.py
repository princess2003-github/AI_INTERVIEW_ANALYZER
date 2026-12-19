"""Job description and skill analytics ORM models."""

from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uploaded_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    company: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    domain: Mapped[str] = mapped_column(String(64), default="Other", nullable=False, index=True)
    description_text: Mapped[str] = mapped_column(Text, nullable=False)
    posted_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(
        String(32), default="builtin_real", nullable=False, index=True
    )
    source_name: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    uploader: Mapped[Optional["User"]] = relationship(back_populates="job_descriptions")
    extracted_skills: Mapped[List["ExtractedSkill"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )


class ExtractedSkill(Base):
    __tablename__ = "extracted_skills"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    raw_term: Mapped[str] = mapped_column(String(120), nullable=False)
    canonical_skill: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    domain_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    extraction_method: Mapped[str] = mapped_column(
        String(48), default="bert_semantic", nullable=False, index=True
    )
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    job_description: Mapped["JobDescription"] = relationship(back_populates="extracted_skills")


class SkillDemandHistory(Base):
    __tablename__ = "skill_demand_history"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    domain_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    period_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    mention_count: Mapped[int] = mapped_column(Integer, nullable=False)
    demand_share: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    source_label: Mapped[str] = mapped_column(String(120), default="job_corpus", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SkillPrediction(Base):
    __tablename__ = "skill_predictions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(64), default="lstm_v1", nullable=False)
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    predicted_demand: Mapped[float] = mapped_column(Float, nullable=False)
    actual_demand: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mae: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rmse: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_synthetic_input: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

