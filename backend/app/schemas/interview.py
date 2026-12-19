"""Pydantic schemas for adaptive interviews, evaluations, reports, and analytics dashboard."""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class InterviewStartRequest(BaseModel):
    domain: str = Field(..., min_length=2, max_length=64)
    programming_language: str = Field(..., min_length=1, max_length=64)
    target_skills: List[str] = Field(default_factory=list)
    experience_level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    duration_minutes: int = Field(default=20, ge=5, le=90)
    max_questions: int = Field(default=6, ge=2, le=15)


class SubmitAnswerRequest(BaseModel):
    question_id: int
    answer_text: str = Field(..., min_length=2, max_length=8000)
    time_taken_seconds: Optional[int] = Field(default=None, ge=0)


class EvaluationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    score: float
    correctness_label: str
    matched_concepts: List[str]
    missing_concepts: List[str]
    feedback_summary: str
    improvement_suggestions: List[str]
    evaluation_mode: str
    next_difficulty: int
    latency_ms: Optional[float] = None
    evaluated_at: datetime


class AnswerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    answer_text: str
    time_taken_seconds: Optional[int] = None
    submitted_at: datetime
    evaluation: Optional[EvaluationOut] = None


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sequence_order: int
    skill_tag: str
    question_type: str
    difficulty_level: str
    question_text: str
    expected_concepts: List[str]
    generation_mode: str
    latency_ms: Optional[float] = None
    created_at: datetime
    answer: Optional[AnswerOut] = None


class InterviewSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    domain: str
    programming_language: str
    target_skills: List[str]
    experience_level: str
    duration_minutes: int
    max_questions: int
    current_difficulty: int
    mastery_score: float
    status: str
    overall_score: Optional[float] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    questions: List[QuestionOut] = Field(default_factory=list)


class PerformanceReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    user_id: int
    overall_score: float
    skill_breakdown: Dict[str, float]
    strong_areas: List[str]
    weak_areas: List[str]
    missing_concepts: List[str]
    recommended_emerging_skills: List[Dict]
    learning_roadmap: List[Dict]
    created_at: datetime


class AnswerSubmissionResponse(BaseModel):
    session_status: str
    current_difficulty: int
    mastery_score: float
    evaluation: EvaluationOut
    next_question: Optional[QuestionOut] = None
    report_id: Optional[int] = None

