# Datasets & Machine Learning Model Documentation

## 1. Datasets & Data Provenance

1. **Full-Text Job Descriptions (`datasets/job_descriptions.csv`)**
   - **Source:** `jacob-hugging-face/job-descriptions` (Hugging Face Hub, filtered to 300 real technical job postings across Software Engineering, AI/ML, Cloud, Cybersecurity, Data Science, and Web Development).
   - **Usage:** Ingested into `job_descriptions` and processed by the BERT skill extractor to populate `extracted_skills`.
   - **Extensibility:** Users can upload additional `.csv` or `.json` files via **Emerging Skill Analysis → Upload CSV / JSON**.

2. **Timestamped Skill Demand Time-Series (`datasets/skill_demand_timeseries.csv`)**
   - **Source:** `lukebarousse/data_jobs` (12,000 streamed real job postings with genuine `job_posted_date` timestamps aggregated into 53 weekly periods across the top 25 canonical skills).
   - **Provenance Flagging:** Every record carries `is_synthetic=False` and `source_label="huggingface:lukebarousse/data_jobs (real weekly counts)"`. Both the database (`skill_demand_history`, `skill_predictions`) and UI explicitly distinguish real historical data from synthetic data.

3. **Canonical Skill Taxonomy (`datasets/skill_taxonomy.json`)**
   - Defines 52 canonical technical skills and their common aliases/abbreviations across 7 domains:
     `Programming`, `AI/ML`, `Cloud`, `Cybersecurity`, `Data Science`, `Web Development`, `Other`.

4. **Skill Extraction Gold Benchmark (`datasets/eval_skill_extraction.json`)**
   - 12 annotated technical job snippets with ground-truth canonical skill labels used to evaluate BERT semantic extraction against the keyword/regex baseline.

---

## 2. BERT Skill Extraction (`ml_models/bert/skill_extractor.py`)

- **Model:** `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional contextual BERT embeddings).
- **Method:**
  1. High-precision lexical/alias pass for exact unambiguous tokens (`C++`, `SQL`, `AWS`, etc.).
  2. Candidate 1-to-4 word phrase generation from job description clauses.
  3. Prototype-level cosine similarity against individually encoded canonical skills and aliases (`similarity_threshold = 0.65`).
- **Role in Application:** Resolves semantic variations (e.g., *"container clusters"* / *"container orchestration"* → `Kubernetes`, *"semantic document retrieval"* → `RAG`), powers related-skill exploration, prevents duplicate interview questions (cosine similarity `< 0.80`), and provides local semantic answer grading fallback.

---

## 3. PyTorch LSTM Demand Forecaster (`ml_models/lstm/forecaster.py`)

- **Architecture:** 2-layer PyTorch `nn.LSTM(input_size=1, hidden_size=32, num_layers=2, dropout=0.15)` followed by a 2-layer MLP head (`32 -> 16 -> 1`).
- **Preprocessing:** Chronological 80/20 split per skill; `MinMaxScaler(0, 1)` fitted strictly on the training split to prevent data leakage; sliding windows of `window_size = 8` weeks.
- **Artifact:** Saved weights and configuration at `trained_models/lstm_skill_forecaster.pt` and evaluation metrics at `trained_models/lstm_eval_metrics.json`.

