"""Canonical skill taxonomy loader and baseline keyword/domain mapping helpers."""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple

from backend.app.core.config import PROJECT_ROOT

TAXONOMY_PATH = PROJECT_ROOT / "datasets" / "skill_taxonomy.json"


@lru_cache()
def load_skill_taxonomy() -> Dict:
    """Load canonical technical skills, aliases, and domain categories."""
    with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_canonical_skills() -> List[Dict]:
    return load_skill_taxonomy()["skills"]


def get_domains() -> List[str]:
    return load_skill_taxonomy()["domains"]


def build_alias_lookup() -> Dict[str, Tuple[str, str]]:
    """Map lowercase skill names and aliases -> (canonical_skill, domain_category)."""
    lookup: Dict[str, Tuple[str, str]] = {}
    for entry in get_canonical_skills():
        canonical = entry["canonical"]
        domain = entry["domain"]
        lookup[canonical.lower()] = (canonical, domain)
        for alias in entry.get("aliases", []):
            lookup[alias.lower()] = (canonical, domain)
    return lookup


def extract_skills_keyword_baseline(text: str) -> List[Dict]:
    """
    Baseline regex/keyword skill extractor used as:
    1. Fast deterministic baseline for Module 2 ingestion.
    2. Comparison benchmark against the Module 3 BERT semantic extractor.
    """
    if not text:
        return []

    lowered = text.lower()
    seen_canonical = set()
    results = []

    for entry in get_canonical_skills():
        canonical = entry["canonical"]
        domain = entry["domain"]
        terms = [canonical] + entry.get("aliases", [])
        for term in terms:
            # Handle special punctuation tokens like C++, C#, .NET cleanly
            escaped = re.escape(term.lower())
            pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
            if re.search(pattern, lowered):
                if canonical not in seen_canonical:
                    seen_canonical.add(canonical)
                    results.append(
                        {
                            "raw_term": term,
                            "canonical_skill": canonical,
                            "domain_category": domain,
                            "extraction_method": "keyword_baseline",
                            "confidence_score": 1.0,
                        }
                    )
                break
    return results


def infer_job_domain(title: str, description: str, explicit_domain: str | None = None) -> str:
    """Assign one of the 7 standard technical domains if not explicitly provided."""
    valid_domains = set(get_domains())
    if explicit_domain and explicit_domain.strip() in valid_domains:
        return explicit_domain.strip()

    combined = f"{title} {description}".lower()
    if any(k in combined for k in ["llm", "machine learning", "deep learning", "nlp", "pytorch", "tensorflow", "ai engineer", "generative ai"]):
        return "AI/ML"
    if any(k in combined for k in ["data scientist", "data analyst", "data engineer", "spark", "tableau", "power bi", "snowflake", "pandas"]):
        return "Data Science"
    if any(k in combined for k in ["cybersecurity", "security engineer", "siem", "penetration", "pentest", "soc", "owasp", "cryptography"]):
        return "Cybersecurity"
    if any(k in combined for k in ["cloud", "devops", "kubernetes", "terraform", "aws", "azure", "gcp", "docker", "sre"]):
        return "Cloud"
    if any(k in combined for k in ["frontend", "backend", "full stack", "full-stack", "react", "node.js", "fastapi", "django", "web developer"]):
        return "Web Development"
    if any(k in combined for k in ["software engineer", "developer", "programmer", "java", "c++", "golang", "rust", "python"]):
        return "Programming"
    return "Other"

