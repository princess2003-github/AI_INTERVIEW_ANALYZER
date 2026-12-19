"""Tests for Module 1: Authentication, JWT security, and user profile management."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use an isolated SQLite database for test execution
TEST_DB_PATH = Path(__file__).resolve().parent / "test_auth.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SEED_ON_STARTUP"] = "false"

from backend.main import app  # noqa: E402
from backend.app.database.session import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database_backend"] == "sqlite"
    assert "X-Process-Time-Ms" in resp.headers


def test_register_login_profile_and_password_flow(client: TestClient):
    # Register
    reg_payload = {
        "full_name": "Aarav Sharma",
        "email": "aarav@example.com",
        "password": "StrongPassword123",
        "target_role": "AI Engineer",
        "experience_level": "intermediate",
    }
    reg_resp = client.post("/api/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201
    reg_data = reg_resp.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == "aarav@example.com"

    # Duplicate email fails cleanly
    dup_resp = client.post("/api/auth/register", json=reg_payload)
    assert dup_resp.status_code == 409

    # Login
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "StrongPassword123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Me
    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Aarav Sharma"

    # Update profile
    upd_resp = client.put(
        "/api/auth/profile",
        headers=headers,
        json={
            "preferred_languages": ["Python", "TypeScript"],
            "target_skills": ["PyTorch", "FastAPI", "Kubernetes"],
            "theme_preference": "light",
        },
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["theme_preference"] == "light"
    assert "PyTorch" in upd_resp.json()["target_skills"]

    # Change password
    pwd_resp = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={
            "current_password": "StrongPassword123",
            "new_password": "NewStrongPassword456",
        },
    )
    assert pwd_resp.status_code == 200

    # Old password fails, new password succeeds
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "StrongPassword123"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "NewStrongPassword456"},
    )
    assert good_login.status_code == 200

    # Logout
    out_resp = client.post("/api/auth/logout", headers=headers)
    assert out_resp.status_code == 200
