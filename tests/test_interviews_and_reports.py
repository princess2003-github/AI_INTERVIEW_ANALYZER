"""Tests for Modules 5, 6, 7, 8, and 9: Adaptive Interviews, Conceptual Evaluation, Reports & Dashboard."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).resolve().parent / "test_interviews.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SEED_MAX_JOBS"] = "5"
# Explicitly force fallback mode during deterministic unit tests
os.environ["LLM_PROVIDER"] = "disabled"

from backend.main import app  # noqa: E402
from backend.app.database.session import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def auth_client():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Interview Candidate",
                "email": "candidate@example.com",
                "password": "Password123",
                "experience_level": "beginner",
            },
        )
        token = reg.json()["access_token"]
        yield client, {"Authorization": f"Bearer {token}"}


def test_full_adaptive_interview_lifecycle_and_report(auth_client):
    client, headers = auth_client

    # Start a 3-question interview starting at Beginner (difficulty 1)
    start_resp = client.post(
        "/api/interviews/start",
        headers=headers,
        json={
            "domain": "Programming",
            "programming_language": "Python",
            "target_skills": ["Python", "SQL", "FastAPI"],
            "experience_level": "beginner",
            "duration_minutes": 15,
            "max_questions": 3,
        },
    )
    assert start_resp.status_code == 201
    session = start_resp.json()
    session_id = session["id"]
    assert session["current_difficulty"] == 1
    assert len(session["questions"]) == 1

    # Q1: Strong conceptual answer -> should score well and step up or maintain mastery
    q1 = session["questions"][0]
    a1_resp = client.post(
        f"/api/interviews/{session_id}/answer",
        headers=headers,
        json={
            "question_id": q1["id"],
            "answer_text": (
                "Python lists are mutable dynamic arrays whereas tuples are immutable sequences. "
                "Because tuples are immutable, they have lower memory overhead and can be hashable "
                "as dictionary keys when their elements are immutable. Lists are ideal when you need "
                "in-place appends or mutations, while tuples suit fixed heterogeneous records."
            ),
            "time_taken_seconds": 45,
        },
    )
    assert a1_resp.status_code == 200
    a1_data = a1_resp.json()
    assert a1_data["session_status"] == "in_progress"
    assert a1_data["evaluation"]["evaluation_mode"] == "semantic_fallback"
    assert a1_data["evaluation"]["score"] >= 55.0
    assert a1_data["next_question"] is not None
    assert a1_data["next_question"]["question_text"] != q1["question_text"]

    # Q2: Deliberately weak/short answer -> should detect missing concepts and lower/cap difficulty
    q2 = a1_data["next_question"]
    a2_resp = client.post(
        f"/api/interviews/{session_id}/answer",
        headers=headers,
        json={
            "question_id": q2["id"],
            "answer_text": "Not sure.",
            "time_taken_seconds": 5,
        },
    )
    assert a2_resp.status_code == 200
    a2_data = a2_resp.json()
    assert a2_data["evaluation"]["correctness_label"] == "incorrect"
    assert len(a2_data["evaluation"]["missing_concepts"]) > 0
    assert a2_data["next_question"] is not None

    # Q3: Final question completes session and creates PerformanceReport
    q3 = a2_data["next_question"]
    a3_resp = client.post(
        f"/api/interviews/{session_id}/answer",
        headers=headers,
        json={
            "question_id": q3["id"],
            "answer_text": (
                "FastAPI uses Python type annotations and Pydantic models to validate incoming JSON "
                "payloads automatically, returning HTTP 422 on invalid types and generating interactive "
                "OpenAPI Swagger documentation alongside dependency injection."
            ),
            "time_taken_seconds": 40,
        },
    )
    assert a3_resp.status_code == 200
    a3_data = a3_resp.json()
    assert a3_data["session_status"] == "completed"
    assert a3_data["report_id"] is not None

    # Fetch generated PerformanceReport (Module 8)
    rep_resp = client.get(f"/api/reports/session/{session_id}", headers=headers)
    assert rep_resp.status_code == 200
    report = rep_resp.json()
    assert report["overall_score"] > 0
    assert len(report["learning_roadmap"]) >= 2

    # Fetch Dashboard Analytics (Module 9)
    dash_resp = client.get("/api/analytics/dashboard", headers=headers)
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["kpis"]["completed_interviews"] == 1
    assert len(dash["recent_interviews"]) == 1
