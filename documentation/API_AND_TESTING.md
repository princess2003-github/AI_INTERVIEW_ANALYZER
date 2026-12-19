# API Reference & Testing Documentation

## 1. REST API Endpoints

### Authentication (`/api/auth`)
- `POST /api/auth/register` — Register student account (Argon2id hashing, returns JWT).
- `POST /api/auth/login` — Authenticate and issue JWT bearer token.
- `POST /api/auth/logout` — Logout confirmation.
- `GET /api/auth/me` — Get current user profile.
- `PUT /api/auth/profile` — Update target role, languages, skills, experience level, theme.
- `POST /api/auth/change-password` — Verify current password and update hash.
- `GET /api/auth/history-summary` — Compact interview activity summary.

### Job Ingestion & Skill Analysis (`/api/jobs`, `/api/skills`)
- `GET /api/jobs` — List ingested job descriptions (`?domain=...`).
- `POST /api/jobs` — Add a single job description and extract skills.
- `POST /api/jobs/upload` — Upload `.csv` or `.json` job dataset.
- `POST /api/jobs/seed-builtin` — Seed built-in HuggingFace datasets.
- `GET /api/skills/domains` — List the 7 skill domains.
- `GET /api/skills/analysis` — Aggregated skill frequencies, domain breakdown, and BERT benchmark metrics.
- `GET /api/skills/available-history` — List skills with historical demand data.
- `GET /api/skills/history/{skill_name}` — Chronological demand series for a skill.
- `GET /api/skills/related` — BERT cosine-similarity related skill lookup.
- `POST /api/skills/extract-preview` — Live BERT vs. keyword baseline comparison.

### LSTM Forecasting (`/api/predictions`)
- `GET /api/predictions/overview` — Forecast summary and global MAE/RMSE metrics.
- `GET /api/predictions/skill/{skill_name}` — Actual vs. LSTM-predicted trajectory and baseline metrics.
- `POST /api/predictions/retrain` — Retrain PyTorch LSTM on current DB history.

### Adaptive Interviews (`/api/interviews`)
- `POST /api/interviews/start` — Start session and generate Question 1.
- `GET /api/interviews` — List user's interview sessions.
- `GET /api/interviews/{session_id}` — Full session detail with questions, answers, and evaluations.
- `POST /api/interviews/{session_id}/answer` — Evaluate answer conceptually, adapt difficulty, and issue next question or complete session.
- `POST /api/interviews/{session_id}/finish` — Finish early and generate performance report.

### Reports & Analytics (`/api/reports`, `/api/analytics`)
- `GET /api/reports` — List user's performance reports.
- `GET /api/reports/session/{session_id}` — Get or generate report with skill gaps and 6-week roadmap.
- `GET /api/analytics/dashboard` — Aggregated KPIs, top skills, forecasts, skill gaps, and trends.

---

## 2. Automated Test Suite (`tests/`)

Run all tests with:
```powershell
pytest tests/ -v
```

- `tests/test_auth.py`: Health check, latency header, registration, duplicate email guard, login, profile update, password change, logout.
- `tests/test_skills_and_predictions.py`: JSON job upload, BERT extraction, 7-domain aggregation, semantic similarity search, LSTM training & forecast endpoints.
- `tests/test_interviews_and_reports.py`: Full adaptive interview lifecycle from beginner difficulty through strong/weak answers, conceptual fallback evaluation, session completion, `PerformanceReport` generation, and dashboard analytics aggregation.

