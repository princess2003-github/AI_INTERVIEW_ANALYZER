# SkillPulse AI — Emerging Skill Analysis & Adaptive Technical Interview Platform

A full-stack, research-oriented web application built for final-year academic demonstration. The platform extracts and analyzes emerging technical skills from real job descriptions using BERT semantic embeddings, forecasts skill demand trajectories with a PyTorch LSTM model, conducts adaptive difficulty technical interviews via LLMs (with deterministic semantic fallback), evaluates answers conceptually, and generates personalized skill-gap learning roadmaps.

---

## Architecture Overview

- **Frontend:** React 18, Vite, Tailwind CSS, Recharts, Lucide Icons (`frontend/`)
- **Backend:** FastAPI, SQLAlchemy 2.0 ORM, Pydantic v2, Argon2id + JWT Auth (`backend/`)
- **AI / ML:**
  - **BERT NLP (`ml_models/bert/`):** `sentence-transformers/all-MiniLM-L6-v2` prototype cosine similarity for skill extraction, synonym resolution, and anti-repetition filtering.
  - **LSTM Forecasting (`ml_models/lstm/`):** 2-layer PyTorch LSTM trained on chronological 8-week sliding windows (`MinMaxScaler` fit on train split only) and saved to `trained_models/lstm_skill_forecaster.pt`.
  - **LLM & Semantic Evaluation (`backend/app/services/`):** Provider-agnostic adapter supporting Google Gemini, OpenAI-compatible APIs, and local Ollama, with strict JSON validation, retry backoff, and an explicit SBERT semantic fallback evaluator.
- **Database:** SQLite (`backend/app.db`) by default via SQLAlchemy ORM; PostgreSQL-ready via `DATABASE_URL` and Alembic (`backend/alembic.ini`).

---

## Quick Start

### 1. Environment Setup
```powershell
Copy-Item .env.example .env
# Optional: Add GEMINI_API_KEY or OPENAI_API_KEY inside .env
```

### 2. Backend Setup & Execution
```powershell
python -m venv .venv --system-site-packages
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run API server (automatically initializes SQLite DB and seeds real datasets on first boot)
uvicorn backend.main:app --reload --port 8000
```
API Swagger docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup & Execution
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Re-running ML Evaluations & Tests
```powershell
# BERT Precision/Recall/F1 benchmark
python -m ml_models.evaluation.eval_bert

# Train & evaluate PyTorch LSTM forecaster
python -m ml_models.lstm.forecaster

# Answer evaluation consistency & latency benchmark
python -m ml_models.evaluation.eval_system_benchmarks

# Full pytest test suite
pytest tests/ -v
```

### 5. Migrating from SQLite to PostgreSQL
Update `DATABASE_URL` in `.env`:
```env
DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/skillpulse
```
Then start the FastAPI server or run Alembic migrations.

