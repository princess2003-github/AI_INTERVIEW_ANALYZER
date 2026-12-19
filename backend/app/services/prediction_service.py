"""Service layer for LSTM skill demand forecasting and database persistence."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.models.skills import SkillDemandHistory, SkillPrediction
from ml_models.lstm.forecaster import (
    LSTM_METRICS_PATH,
    train_and_evaluate_lstm,
)


def _load_or_train_lstm_report(db: Session, horizon: int = 8) -> Dict:
    if LSTM_METRICS_PATH.exists():
        try:
            with open(LSTM_METRICS_PATH, "r", encoding="utf-8") as f:
                report = json.load(f)
            if report.get("skills"):
                return report
        except Exception:
            pass
    return retrain_lstm_from_db(db, horizon=horizon)


def retrain_lstm_from_db(db: Session, horizon: int = 8) -> Dict:
    """Train LSTM using historical rows from DB (or CSV fallback) and persist predictions."""
    rows = db.scalars(
        select(SkillDemandHistory).order_by(
            SkillDemandHistory.skill_name, SkillDemandHistory.period_date
        )
    ).all()

    if rows:
        df = pd.DataFrame(
            [
                {
                    "skill_name": r.skill_name,
                    "domain_category": r.domain_category,
                    "period_date": r.period_date,
                    "mention_count": r.mention_count,
                    "demand_share": r.demand_share,
                    "is_synthetic": r.is_synthetic,
                    "source_label": r.source_label,
                }
                for r in rows
            ]
        )
    else:
        df = None

    report = train_and_evaluate_lstm(df=df, horizon=horizon)

    # Sync forecast rows into `skill_predictions` table
    db.execute(delete(SkillPrediction))
    now_ts = datetime.now(timezone.utc)
    for skill_name, skill_data in report["skills"].items():
        mae = skill_data["metrics"]["mae"]
        rmse = skill_data["metrics"]["rmse"]
        is_synth = bool(skill_data["is_synthetic_input"])
        for pt in skill_data["series"]:
            if pt["predicted_demand"] is None:
                continue
            db.add(
                SkillPrediction(
                    skill_name=skill_name,
                    model_name=skill_data["model_name"],
                    forecast_date=date.fromisoformat(pt["date"]),
                    predicted_demand=float(pt["predicted_demand"]),
                    actual_demand=pt["actual_demand"],
                    mae=mae,
                    rmse=rmse,
                    is_synthetic_input=is_synth,
                    trained_at=now_ts,
                )
            )
    db.commit()
    return report


def list_predicted_skills(db: Session) -> Dict:
    report = _load_or_train_lstm_report(db)
    items: List[Dict] = []
    for skill_name, sdata in report.get("skills", {}).items():
        series = sdata["series"]
        hist_vals = [p["actual_demand"] for p in series if not p["is_forecast"] and p["actual_demand"] is not None]
        fut_vals = [p["predicted_demand"] for p in series if p["is_forecast"] and p["predicted_demand"] is not None]
        last_actual = hist_vals[-1] if hist_vals else 0.0
        next_forecast = fut_vals[-1] if fut_vals else last_actual
        trend_delta_pct = (
            round(((next_forecast - last_actual) / max(1.0, last_actual)) * 100.0, 2)
            if hist_vals
            else 0.0
        )
        items.append(
            {
                "skill_name": skill_name,
                "latest_actual": last_actual,
                "forecast_end": next_forecast,
                "forecast_change_pct": trend_delta_pct,
                "mae": sdata["metrics"]["mae"],
                "rmse": sdata["metrics"]["rmse"],
                "mape": sdata["metrics"]["mape"],
                "is_synthetic_input": sdata["is_synthetic_input"],
                "data_provenance": sdata["data_provenance"],
            }
        )
    items.sort(key=lambda x: x["forecast_end"], reverse=True)
    return {
        "model_architecture": report.get("model_architecture"),
        "overall_metrics": report.get("overall_metrics"),
        "num_skills_trained": report.get("num_skills_trained"),
        "forecast_horizon_weeks": report.get("forecast_horizon_weeks"),
        "skills": items,
    }


def get_skill_prediction_detail(db: Session, skill_name: str) -> Optional[Dict]:
    report = _load_or_train_lstm_report(db)
    sdata = report.get("skills", {}).get(skill_name)
    if not sdata:
        return None
    return {
        "skill_name": skill_name,
        "model_name": sdata["model_name"],
        "data_provenance": sdata["data_provenance"],
        "is_synthetic_input": sdata["is_synthetic_input"],
        "mae": sdata["metrics"]["mae"],
        "rmse": sdata["metrics"]["rmse"],
        "mape": sdata["metrics"]["mape"],
        "baseline_comparison": sdata["baselines"],
        "series": sdata["series"],
    }

