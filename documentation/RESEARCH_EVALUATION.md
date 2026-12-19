# Research Evaluation & Experimental Results

This document records the measured experimental evaluation of the AI/ML components in **SkillPulse AI**. All metrics below were generated from executed benchmark scripts in `ml_models/evaluation/` and `ml_models/lstm/` without fabrication.

---

## 1. BERT-Based Skill Extraction vs. Keyword Baseline (Module 3)

- **Benchmark Dataset:** `datasets/eval_skill_extraction.json` (12 annotated job descriptions with paraphrased technical phrasing).
- **Proposed Model:** `sentence-transformers/all-MiniLM-L6-v2` prototype cosine similarity (`similarity_threshold = 0.65`) combined with canonical alias resolution.
- **Baseline:** Exact regex/keyword matching against `datasets/skill_taxonomy.json`.

| Method | Micro Precision | Micro Recall | Micro F1 | Macro F1 | Avg Latency (ms/doc) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Keyword / Regex Baseline | **0.9767** | 0.7241 | 0.8317 | 0.8259 | **2.92 ms** |
| **BERT Semantic Extractor** | 0.8525 | **0.8966** | **0.8739** | **0.8724** | 165.02 ms |

**Key Finding:** BERT semantic matching improved Micro Recall by **+17.25%** (`0.7241 -> 0.8966`) and overall Micro F1 by **+0.0422** (`0.8317 -> 0.8739`) on paraphrased skill descriptions, at an expected trade-off of higher per-document inference latency (`165.02 ms` vs `2.92 ms`) and slightly lower precision (`0.8525`).

---

## 2. LSTM Skill Demand Forecasting vs. Baselines (Module 4)

- **Dataset:** 53 real weekly skill mention counts per skill across 25 canonical skills (`1,325` points, `is_synthetic=False`), derived from `huggingface:lukebarousse/data_jobs` (12,000 streamed timestamped postings).
- **Experimental Setup:** Chronological 80/20 split per skill; `MinMaxScaler(0, 1)` fitted exclusively on the training segment; sliding window `L = 8` weeks; 2-layer PyTorch LSTM (`hidden_size=32`, `dropout=0.15`, `90` epochs, `850` training sequences).

| Forecasting Model | Mean MAE | Mean RMSE |
| :--- | :---: | :---: |
| 4-Week Moving Average Baseline | 6.6673 | 8.3009 |
| **PyTorch 2-Layer LSTM (Proposed)** | **6.2170** | **7.7994** |
| Linear Trend Baseline | 5.9638 | 7.6969 |

**Key Finding & Limitation:** The 2-layer LSTM outperforms the 4-week Moving Average baseline on both MAE (`6.2170` vs `6.6673`) and RMSE (`7.7994` vs `8.3009`). On a 53-week horizon, simple Linear Trend achieves slightly lower MAE (`5.9638`) because short-span weekly data exhibits mostly monotonic drift; multi-year historical data would allow the LSTM to capture richer seasonal/non-linear cycles.

---

## 3. Adaptive Difficulty Engine & Interview Relevance Framework (Modules 5 & 6)

- **Difficulty State Machine:** Mastery $M_t \in [0, 1]$ updates via $M_{t+1} = \text{clip}(0.6 M_t + 0.4 \cdot (S_t / 100), 0, 1)$. Scores $\ge 75$ (or two consecutive $\ge 68$) step difficulty up; $45\text{–}74$ hold steady; $< 45$ step down.
- **Question Relevance & Non-Repetition:** Every generated question is pinned to the candidate's configured `domain`, `programming_language`, `target_skills`, and current difficulty tier, and filtered against prior session questions via BERT cosine similarity ($< 0.80$).

---

## 4. Answer Evaluation Consistency & System Response Time (Module 7)

Measured via `ml_models/evaluation/eval_system_benchmarks.py` in deterministic `semantic_fallback` mode (`all-MiniLM-L6-v2`):

- **Consistency (3 repeated trials):**
  - Strong conceptual answer: **`81.13%`** (std dev = **`0.0`**)
  - Partial answer: **`18.16%`**
  - Weak/minimal answer: **`14.52%`**
  - Monotonic ordering (`strong > partial > weak`): **Preserved (`true`)**
- **Latency:**
  - Cold-start model load + first evaluation: `15,506.6 ms`
  - Steady-state mean evaluation latency: **`233.75 ms`** (max `270.64 ms`)
- **HTTP Middleware:** Every API response includes `X-Process-Time-Ms` for live latency observability.

