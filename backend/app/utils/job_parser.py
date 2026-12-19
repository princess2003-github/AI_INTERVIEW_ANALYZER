"""CSV and JSON parser for job description dataset ingestion."""

import io
import json
from datetime import date, datetime
from typing import Dict, List, Optional

import pandas as pd


def parse_date_safe(val: object) -> Optional[date]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    text = str(val).strip()
    if not text or text.lower() in {"nan", "none", "null", "nat"}:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d", "%m/%d/%Y", "%Y-%m"):
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    try:
        parsed = pd.to_datetime(text, errors="coerce")
        if pd.notna(parsed):
            return parsed.date()
    except Exception:
        pass
    return None


def parse_job_upload(filename: str, raw_bytes: bytes) -> List[Dict]:
    """Parse uploaded CSV or JSON bytes into normalized job description dicts."""
    lower = filename.lower()
    records: List[Dict] = []

    if lower.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(raw_bytes))
        raw_rows = df.to_dict(orient="records")
    elif lower.endswith(".json"):
        decoded = json.loads(raw_bytes.decode("utf-8"))
        if isinstance(decoded, dict):
            raw_rows = decoded.get("jobs") or decoded.get("data") or [decoded]
        elif isinstance(decoded, list):
            raw_rows = decoded
        else:
            raise ValueError("JSON root must be an array of job objects or an object with 'jobs'.")
    else:
        raise ValueError("Unsupported file format. Please upload a .csv or .json file.")

    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        title = str(
            row.get("title")
            or row.get("job_title")
            or row.get("position_title")
            or "Technical Role"
        ).strip()
        desc = str(
            row.get("description")
            or row.get("job_description")
            or row.get("description_text")
            or ""
        ).strip()
        if len(desc) < 20:
            continue

        records.append(
            {
                "title": title[:200],
                "company": str(row.get("company") or row.get("company_name") or "").strip()[:160] or None,
                "location": str(row.get("location") or row.get("job_location") or "").strip()[:160] or None,
                "domain": str(row.get("domain") or "").strip() or None,
                "description_text": desc[:8000],
                "posted_date": parse_date_safe(
                    row.get("posted_date") or row.get("job_posted_date") or row.get("date")
                ),
            }
        )
    return records

