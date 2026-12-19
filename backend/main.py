"""FastAPI application entrypoint for SkillPulse AI."""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.auth import router as auth_router
from backend.app.api.interviews import router as interviews_router
from backend.app.api.predictions import router as predictions_router
from backend.app.api.reports import router as reports_router
from backend.app.api.skills import router as skills_router
from backend.app.core.config import get_settings
from backend.app.database.session import SessionLocal, init_db
from backend.app.services.skill_service import seed_builtin_datasets

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and seed real built-in datasets if empty."""
    init_db()
    if settings.SEED_ON_STARTUP:
        with SessionLocal() as db:
            seed_builtin_datasets(db, max_jobs=settings.SEED_MAX_JOBS)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Based Emerging Skill Analysis and Adaptive Technical Interview Generation",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_response_time_header(request: Request, call_next):
    """Measure per-request latency for research performance benchmarking."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response


app.include_router(auth_router)
app.include_router(skills_router)
app.include_router(predictions_router)
app.include_router(interviews_router)
app.include_router(reports_router)


@app.get("/api/health", tags=["System"])
def health_check():
    """Return service health and AI/DB configuration flags (without exposing secrets)."""
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "database_backend": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        "llm_provider": settings.LLM_PROVIDER,
        "llm_configured": settings.is_llm_configured,
        "bert_model": settings.BERT_MODEL_NAME,
    }
