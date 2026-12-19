"""Tests for Modules 2, 3, and 4: Job ingestion, BERT skill extraction, and LSTM predictions."""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).resolve().parent / "test_skills.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SEED_MAX_JOBS"] = "5"

from backend.main import app  # noqa: E402
from backend.app.database.session import Base, engine  # noqa: E402
from ml_models.lstm.forecaster import train_and_evaluate_lstm  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def auth_headers():
    with TestClient(app) as client:
        resp = client.post(
            "/api/auth/register",
            json={
                "full_name": "Test Researcher",
                "email": "researcher@example.com",
                "password": "Password123",
                "experience_level": "intermediate",
            },
        )
        token = resp.json()["access_token"]
        yield client, {"Authorization": f"Bearer {token}"}


def test_job_upload_bert_extraction_and_analysis(auth_headers):
    client, headers = auth_headers

    # Upload JSON job postings
    sample_jobs = [
        {
            "title": "Senior AI Engineer",
            "company": "AI Labs",
            "domain": "AI/ML",
            "posted_date": "2025-01-15",
            "description": "Build retrieval augmented generation pipelines with Python, PyTorch, FastAPI, and Kubernetes container orchestration.",
        },
        {
            "title": "Cloud Security Specialist",
            "company": "SecCloud",
            "domain": "Cybersecurity",
            "posted_date": "2025-02-01",
            "description": "Harden AWS infrastructure using Terraform, SIEM monitoring, and OAuth2/JWT cryptography.",
        },
    ]
    files = {
        "file": ("jobs.json", json.dumps(sample_jobs).encode("utf-8"), "application/json")
    }
    up_resp = client.post("/api/jobs/upload", headers=headers, files=files)
    assert up_resp.status_code == 201
    up_data = up_resp.json()
    assert up_data["jobs_ingested"] == 2
    assert up_data["skills_extracted"] >= 5

    # Analysis summary
    an_resp = client.get("/api/skills/analysis", headers=headers)
    assert an_resp.status_code == 200
    summary = an_resp.json()
    assert summary["total_jobs"] >= 2
    assert len(summary["domain_breakdown"]) == 7

    # Semantic related skills
    rel_resp = client.get("/api/skills/related?query=container%20orchestration&top_k=3", headers=headers)
    assert rel_resp.status_code == 200
    assert len(rel_resp.json()) == 3

    # Live preview comparison
    prev_resp = client.post(
        "/api/skills/extract-preview",
        headers=headers,
        json={"text": "Experience in building FastAPI backends, PyTorch neural networks, and Docker containers."},
    )
    assert prev_resp.status_code == 200
    assert len(prev_resp.json()["bert_skills"]) >= 3


def test_lstm_forecasting_endpoints(auth_headers):
    client, headers = auth_headers

    # Ensure trained LSTM metrics exist
    train_and_evaluate_lstm(epochs=30, horizon=4)

    ov_resp = client.get("/api/predictions/overview", headers=headers)
    assert ov_resp.status_code == 200
    ov = ov_resp.json()
    assert ov["num_skills_trained"] >= 5
    assert "lstm" in ov["overall_metrics"]

    first_skill = ov["skills"][0]["skill_name"]
    det_resp = client.get(f"/api/predictions/skill/{first_skill}", headers=headers)
    assert det_resp.status_code == 200
    det = det_resp.json()
    assert det["mae"] >= 0
    assert det["rmse"] >= 0
    assert any(pt["is_forecast"] for pt in det["series"])
