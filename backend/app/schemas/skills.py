"""Pydantic schemas for job ingestion, emerging skills, BERT analysis, and LSTM predictions."""

from datetime import date, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    company: Optional[str] = Field(default=None, max_length=160)
    location: Optional[str] = Field(default=None, max_length=160)
    domain: Optional[str] = Field(default=None, max_length=64)
    description_text: str = Field(..., min_length=20)
    posted_date: Optional[date] = None
    extraction_method: str = Field(default="bert_semantic")


class JobDescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    domain: str
    description_text: str
    posted_date: Optional[date] = None
    source_type: str
    source_name: Optional[str] = None
    created_at: datetime


class ExtractedSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    raw_term: str
    canonical_skill: str
    domain_category: str
    extraction_method: str
    confidence_score: float


class SkillFrequencyItem(BaseModel):
    canonical_skill: str
    domain_category: str
    mention_count: int
    demand_share_pct: float
    growth_rate_pct: Optional[float] = None


class DomainBreakdownItem(BaseModel):
    domain: str
    skill_mentions: int
    job_count: int


class SkillTrendPoint(BaseModel):
    period_date: date
    mention_count: int
    demand_share: float
    is_synthetic: bool
    source_label: str


class SemanticRelatedSkill(BaseModel):
    canonical_skill: str
    domain_category: str
    similarity_score: float
    aliases: List[str] = Field(default_factory=list)


class SkillAnalysisSummary(BaseModel):
    total_jobs: int
    total_extracted_skills: int
    unique_skills: int
    top_skills: List[SkillFrequencyItem]
    domain_breakdown: List[DomainBreakdownItem]
    bert_model_info: Dict[str, str | float | bool]
    evaluation_metrics: Optional[Dict] = None


class PredictionPoint(BaseModel):
    date: date
    actual_demand: Optional[float] = None
    predicted_demand: Optional[float] = None
    is_forecast: bool = False


class SkillPredictionSummary(BaseModel):
    skill_name: str
    model_name: str
    data_provenance: str
    is_synthetic_input: bool
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    baseline_comparison: Optional[Dict] = None
    series: List[PredictionPoint]

