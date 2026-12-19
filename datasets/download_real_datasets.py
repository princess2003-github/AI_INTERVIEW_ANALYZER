"""
Download and normalize real public datasets from Hugging Face Hub:
1. `jacob-hugging-face/job-descriptions` -> full-text tech job descriptions (`datasets/job_descriptions.csv`)
2. `lukebarousse/data_jobs` (streamed slice) -> genuine timestamped skill demand history (`datasets/skill_demand_timeseries.csv`)
"""

from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import pandas as pd
from datasets import load_dataset

DATASETS_DIR = Path(__file__).resolve().parent
TAXONOMY_PATH = DATASETS_DIR / "skill_taxonomy.json"


def _load_alias_map() -> Dict[str, tuple[str, str]]:
    with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    mapping: Dict[str, tuple[str, str]] = {}
    for entry in data["skills"]:
        canonical = entry["canonical"]
        domain = entry["domain"]
        mapping[canonical.lower()] = (canonical, domain)
        for alias in entry.get("aliases", []):
            mapping[alias.lower()] = (canonical, domain)
    return mapping


def infer_domain(title: str, text: str) -> str:
    combined = f"{title} {text}".lower()
    if any(k in combined for k in ["llm", "machine learning", "deep learning", "nlp", "pytorch", "tensorflow", "ai engineer"]):
        return "AI/ML"
    if any(k in combined for k in ["data scientist", "data analyst", "data engineer", "spark", "tableau", "power bi", "snowflake"]):
        return "Data Science"
    if any(k in combined for k in ["security", "cyber", "siem", "pentest", "soc analyst", "iam", "owasp"]):
        return "Cybersecurity"
    if any(k in combined for k in ["cloud", "devops", "kubernetes", "terraform", "aws", "azure", "gcp", "sre"]):
        return "Cloud"
    if any(k in combined for k in ["frontend", "backend", "full stack", "react", "node.js", "fastapi", "django", "web developer"]):
        return "Web Development"
    if any(k in combined for k in ["software engineer", "programmer", "java", "c++", "golang", "python developer"]):
        return "Programming"
    return "Other"


def fetch_job_descriptions(max_rows: int = 300) -> Path:
    print("Downloading `jacob-hugging-face/job-descriptions`...")
    ds = load_dataset("jacob-hugging-face/job-descriptions", split="train")
    df = ds.to_pandas()

    tech_pattern = re.compile(
        r"(software|developer|engineer|data|machine learning|ai|cloud|devops|security|cyber|analyst|architect|python|java|react|full.?stack)",
        re.IGNORECASE,
    )

    records: List[Dict] = []
    for _, row in df.iterrows():
        title = str(row.get("position_title") or "").strip()
        company = str(row.get("company_name") or "Tech Employer").strip()
        desc = str(row.get("job_description") or "").strip()
        if not title or len(desc) < 100:
            continue
        if not (tech_pattern.search(title) or tech_pattern.search(desc[:400])):
            continue

        records.append(
            {
                "title": title[:190],
                "company": company[:150],
                "location": "United States / Remote",
                "domain": infer_domain(title, desc),
                "description": re.sub(r"\s+", " ", desc)[:4000],
                "posted_date": "",
                "source_type": "builtin_real",
                "source_name": "huggingface:jacob-hugging-face/job-descriptions",
            }
        )
        if len(records) >= max_rows:
            break

    out_path = DATASETS_DIR / "job_descriptions.csv"
    pd.DataFrame(records).to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {len(records)} real job descriptions -> {out_path}")
    return out_path


def fetch_timestamped_skill_demand(stream_rows: int = 12000) -> Path:
    """
    Stream genuine timestamped postings from `lukebarousse/data_jobs`
    and aggregate weekly/monthly mention counts per canonical skill.
    """
    print(f"Streaming {stream_rows} timestamped postings from `lukebarousse/data_jobs`...")
    alias_map = _load_alias_map()
    ds = load_dataset("lukebarousse/data_jobs", split="train", streaming=True)

    # Bucket by week start (Monday) so LSTM has sufficient real sequence length (~52+ points across 2023)
    weekly_counts: Dict[tuple[str, str], int] = defaultdict(int)
    weekly_totals: Dict[str, int] = defaultdict(int)
    skill_domains: Dict[str, str] = {}

    processed = 0
    for row in ds:
        processed += 1
        if processed > stream_rows:
            break

        posted_raw = row.get("job_posted_date")
        skills_raw = row.get("job_skills")
        if not posted_raw or not skills_raw:
            continue

        try:
            dt = pd.to_datetime(posted_raw, errors="coerce")
            if pd.isna(dt):
                continue
            # Use weekly period start (Monday) for rich real sequential resolution
            period_str = dt.to_period("W").start_time.strftime("%Y-%m-%d")
        except Exception:
            continue

        try:
            skill_list = ast.literal_eval(skills_raw) if isinstance(skills_raw, str) else list(skills_raw)
        except Exception:
            continue

        if not isinstance(skill_list, list):
            continue

        weekly_totals[period_str] += 1
        seen_in_job = set()
        for raw_skill in skill_list:
            key = str(raw_skill).strip().lower()
            if key in alias_map:
                canonical, domain = alias_map[key]
                skill_domains[canonical] = domain
                if canonical not in seen_in_job:
                    seen_in_job.add(canonical)
                    weekly_counts[(canonical, period_str)] += 1

    # Keep skills with meaningful support and build regular weekly grid
    all_periods = sorted(weekly_totals.keys())
    skill_totals: Dict[str, int] = defaultdict(int)
    for (skill, _), cnt in weekly_counts.items():
        skill_totals[skill] += cnt

    top_skills = [s for s, total in sorted(skill_totals.items(), key=lambda x: -x[1]) if total >= 25][:25]

    rows: List[Dict] = []
    for skill in top_skills:
        domain = skill_domains.get(skill, "Other")
        for period in all_periods:
            total_jobs = max(1, weekly_totals[period])
            cnt = weekly_counts.get((skill, period), 0)
            rows.append(
                {
                    "skill_name": skill,
                    "domain_category": domain,
                    "period_date": period,
                    "mention_count": cnt,
                    "demand_share": round((cnt / total_jobs) * 100.0, 4),
                    "is_synthetic": False,
                    "source_label": "huggingface:lukebarousse/data_jobs (real weekly counts)",
                }
            )

    out_path = DATASETS_DIR / "skill_demand_timeseries.csv"
    pd.DataFrame(rows).to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {len(rows)} real weekly demand points across {len(top_skills)} skills ({len(all_periods)} weeks) -> {out_path}")
    return out_path


if __name__ == "__main__":
    fetch_job_descriptions(max_rows=300)
    fetch_timestamped_skill_demand(stream_rows=12000)
