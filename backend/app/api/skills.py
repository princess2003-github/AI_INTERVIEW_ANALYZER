"""REST endpoints for job description ingestion, emerging skill analytics, and BERT analysis (Modules 2 & 3)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, distinct, select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.database.session import get_db
from backend.app.models.skills import ExtractedSkill, JobDescription, SkillDemandHistory
from backend.app.models.user import User
from backend.app.schemas.skills import (
    JobCreateRequest,
    JobDescriptionOut,
    SemanticRelatedSkill,
    SkillAnalysisSummary,
    SkillTrendPoint,
)
from backend.app.services.skill_service import (
    extract_skills_for_text,
    get_skill_analysis_summary,
    ingest_jobs,
    seed_builtin_datasets,
)
from backend.app.utils.job_parser import parse_job_upload
from backend.app.utils.taxonomy import get_domains
from ml_models.bert.skill_extractor import get_bert_extractor

router = APIRouter(prefix="/api", tags=["Skill Analysis & BERT NLP"])


class ExtractPreviewRequest(BaseModel):
    text: str = Field(..., min_length=15, max_length=10000)


@router.get("/jobs", response_model=List[JobDescriptionOut])
def list_job_descriptions(
    domain: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """List ingested job descriptions with optional domain filter."""
    stmt = select(JobDescription).order_by(desc(JobDescription.id))
    if domain and domain != "All":
        stmt = stmt.where(JobDescription.domain == domain)
    jobs = db.scalars(stmt.offset(offset).limit(limit)).all()
    return [JobDescriptionOut.model_validate(j) for j in jobs]


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_single_job(
    payload: JobCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a single job description and extract skills immediately."""
    result = ingest_jobs(
        db,
        [payload.model_dump(exclude={"extraction_method"})],
        uploaded_by=current_user.id,
        source_type="user_upload",
        source_name="manual_entry",
        extraction_method=payload.extraction_method,
    )
    return result


@router.post("/jobs/upload", status_code=status.HTTP_201_CREATED)
async def upload_job_file(
    file: UploadFile = File(...),
    extraction_method: str = Form(default="bert_semantic"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a CSV or JSON file containing job descriptions and extract technical skills."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing uploaded filename.")
    raw = await file.read()
    try:
        records = parse_job_upload(file.filename, raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}") from exc

    if not records:
        raise HTTPException(
            status_code=400,
            detail="No valid job descriptions found. Ensure columns like 'title' and 'description' exist.",
        )

    return ingest_jobs(
        db,
        records[:300],
        uploaded_by=current_user.id,
        source_type="user_upload",
        source_name=file.filename,
        extraction_method=extraction_method,
    )


@router.post("/jobs/seed-builtin")
def seed_builtin_data(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Seed built-in public HuggingFace datasets into the database if empty."""
    return seed_builtin_datasets(db)


@router.get("/skills/domains")
def list_skill_domains():
    """Return the 7 standard skill domains."""
    return {"domains": get_domains()}


@router.get("/skills/analysis", response_model=SkillAnalysisSummary)
def get_skills_analysis(
    domain: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=5, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return emerging skill frequencies, domain breakdown, and BERT benchmark metrics."""
    return get_skill_analysis_summary(db, domain=domain, limit=limit)


@router.get("/skills/available-history")
def list_skills_with_history(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """List canonical skills that have historical time-series demand records."""
    skills = db.scalars(
        select(distinct(SkillDemandHistory.skill_name)).order_by(SkillDemandHistory.skill_name)
    ).all()
    return {"skills": list(skills)}


@router.get("/skills/history/{skill_name}", response_model=List[SkillTrendPoint])
def get_skill_demand_history(
    skill_name: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return chronological historical demand data for a specific skill."""
    rows = db.scalars(
        select(SkillDemandHistory)
        .where(SkillDemandHistory.skill_name == skill_name)
        .order_by(SkillDemandHistory.period_date)
    ).all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No historical demand data for '{skill_name}'.")
    return [SkillTrendPoint.model_validate(r) for r in rows]


@router.get("/skills/related", response_model=List[SemanticRelatedSkill])
def get_semantically_related_skills(
    query: str = Query(..., min_length=1, max_length=120),
    top_k: int = Query(default=6, ge=1, le=20),
    _current_user: User = Depends(get_current_user),
):
    """Use BERT cosine similarity to find semantically related skills and synonyms."""
    extractor = get_bert_extractor()
    return extractor.find_related_skills(query, top_k=top_k)


@router.post("/skills/extract-preview")
def preview_bert_vs_baseline_extraction(
    payload: ExtractPreviewRequest,
    _current_user: User = Depends(get_current_user),
):
    """Compare BERT semantic skill extraction vs. keyword baseline on arbitrary job text."""
    bert_skills = extract_skills_for_text(payload.text, method="bert_semantic")
    baseline_skills = extract_skills_for_text(payload.text, method="keyword_baseline")
    bert_names = {s["canonical_skill"] for s in bert_skills}
    base_names = {s["canonical_skill"] for s in baseline_skills}
    return {
        "bert_skills": bert_skills,
        "baseline_skills": baseline_skills,
        "semantic_only_discoveries": sorted(bert_names - base_names),
        "bert_info": get_bert_extractor().status_info,
    }

