"""PyTorch LSTM model, trainer, evaluator, and multi-step forecaster."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from backend.app.core.config import PROJECT_ROOT
from ml_models.preprocessing.timeseries import prepare_train_test_sequences

TIMESERIES_CSV = PROJECT_ROOT / "datasets" / "skill_demand_timeseries.csv"
LSTM_WEIGHTS_PATH = PROJECT_ROOT / "trained_models" / "lstm_skill_forecaster.pt"
LSTM_METRICS_PATH = PROJECT_ROOT / "trained_models" / "lstm_eval_metrics.json"


class SkillDemandLSTM(nn.Module):
    """2-layer PyTorch LSTM regressor for sequential skill demand forecasting."""

    def __init__(self, input_size: int = 1, hidden_size: int = 32, num_layers: int = 2, dropout: float = 0.15):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0.0,
            batch_first=True,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_size, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        last_hidden = out[:, -1, :]
        return self.head(last_hidden)


def _compute_regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    y_true = np.asarray(y_true, dtype=np.float64).flatten()
    y_pred = np.asarray(y_pred, dtype=np.float64).flatten()
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    eps = 1.0  # Stabilized percentage error when counts are near zero
    mape = float(np.mean(np.abs(y_true - y_pred) / np.maximum(np.abs(y_true), eps)) * 100.0)
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "mape": round(mape, 2)}


def _moving_average_baseline(series: np.ndarray, split_idx: int, window: int = 4) -> np.ndarray:
    preds = []
    for idx in range(split_idx, len(series)):
        start = max(0, idx - window)
        preds.append(float(np.mean(series[start:idx])))
    return np.array(preds, dtype=np.float64)


def _linear_trend_baseline(series: np.ndarray, split_idx: int) -> np.ndarray:
    x_train = np.arange(split_idx).reshape(-1, 1)
    y_train = series[:split_idx]
    reg = LinearRegression().fit(x_train, y_train)
    x_test = np.arange(split_idx, len(series)).reshape(-1, 1)
    return np.clip(reg.predict(x_test), 0.0, None)


def train_and_evaluate_lstm(
    df: Optional[pd.DataFrame] = None,
    window_size: int = 8,
    epochs: int = 90,
    horizon: int = 8,
    seed: int = 42,
) -> Dict:
    """
    Train a global normalized PyTorch LSTM across real historical skill series,
    compare against Moving Average and Linear Trend baselines on the chronological test split,
    and generate multi-step future forecasts.
    """
    torch.manual_seed(seed)
    np.random.seed(seed)

    if df is None:
        if not TIMESERIES_CSV.exists():
            raise FileNotFoundError(f"Missing time-series dataset at {TIMESERIES_CSV}")
        df = pd.read_csv(TIMESERIES_CSV)

    df = df.copy()
    df["period_date"] = pd.to_datetime(df["period_date"])
    df = df.sort_values(["skill_name", "period_date"])

    # Prepare normalized windows across all skills with sufficient history
    all_X_train, all_y_train = [], []
    skill_bundles: Dict[str, Dict] = {}

    for skill_name, grp in df.groupby("skill_name"):
        grp = grp.sort_values("period_date")
        values = grp["mention_count"].to_numpy(dtype=np.float32)
        if len(values) < window_size + 6:
            continue
        X_tr, y_tr, X_te, y_te, scaler, split_idx = prepare_train_test_sequences(
            values, window_size=window_size, train_ratio=0.8
        )
        all_X_train.append(X_tr)
        all_y_train.append(y_tr)
        skill_bundles[str(skill_name)] = {
            "dates": grp["period_date"].dt.date.tolist(),
            "values": values,
            "X_test": X_te,
            "y_test": y_te,
            "scaler": scaler,
            "split_idx": split_idx,
            "is_synthetic": bool(grp["is_synthetic"].any()) if "is_synthetic" in grp else False,
            "source_label": str(grp["source_label"].iloc[0]) if "source_label" in grp else "job_corpus",
        }

    if not all_X_train:
        raise ValueError("Not enough historical data points to train the LSTM model.")

    X_train_cat = torch.from_numpy(np.concatenate(all_X_train, axis=0))
    y_train_cat = torch.from_numpy(np.concatenate(all_y_train, axis=0))

    model = SkillDemandLSTM(input_size=1, hidden_size=32, num_layers=2, dropout=0.15)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.005, weight_decay=1e-4)
    criterion = nn.MSELoss()

    model.train()
    for _epoch in range(epochs):
        optimizer.zero_grad()
        preds = model(X_train_cat)
        loss = criterion(preds, y_train_cat)
        loss.backward()
        optimizer.step()

    model.eval()

    # Evaluate per skill on unseen test horizon and forecast future `horizon` steps
    per_skill_reports: Dict[str, Dict] = {}
    lstm_maes, lstm_rmses, ma_maes, ma_rmses, lin_maes, lin_rmses = [], [], [], [], [], []

    for skill_name, bundle in skill_bundles.items():
        values = bundle["values"]
        dates = bundle["dates"]
        scaler = bundle["scaler"]
        split_idx = bundle["split_idx"]
        X_test = bundle["X_test"]

        with torch.no_grad():
            test_scaled_preds = model(torch.from_numpy(X_test)).numpy()
        lstm_test_preds = np.clip(scaler.inverse_transform(test_scaled_preds).flatten(), 0.0, None)
        y_actual_test = values[split_idx:]

        ma_preds = _moving_average_baseline(values, split_idx, window=4)
        lin_preds = _linear_trend_baseline(values, split_idx)

        lstm_m = _compute_regression_metrics(y_actual_test, lstm_test_preds)
        ma_m = _compute_regression_metrics(y_actual_test, ma_preds)
        lin_m = _compute_regression_metrics(y_actual_test, lin_preds)

        lstm_maes.append(lstm_m["mae"])
        lstm_rmses.append(lstm_m["rmse"])
        ma_maes.append(ma_m["mae"])
        ma_rmses.append(ma_m["rmse"])
        lin_maes.append(lin_m["mae"])
        lin_rmses.append(lin_m["rmse"])

        # Multi-step recursive future forecast from the final `window_size` observations
        scaled_full = scaler.transform(values.reshape(-1, 1)).flatten().tolist()
        rolling_seq = scaled_full[-window_size:]
        future_preds = []
        with torch.no_grad():
            for _ in range(horizon):
                inp = torch.tensor(rolling_seq, dtype=torch.float32).view(1, window_size, 1)
                next_scaled = float(model(inp).item())
                next_val = float(
                    np.clip(scaler.inverse_transform([[next_scaled]])[0][0], 0.0, None)
                )
                future_preds.append(round(next_val, 2))
                rolling_seq = rolling_seq[1:] + [next_scaled]

        # Build unified chronological series (historical + test validation + future horizon)
        series_points = []
        for idx, (d, val) in enumerate(zip(dates, values)):
            pred_val = None
            if idx >= split_idx:
                pred_val = round(float(lstm_test_preds[idx - split_idx]), 2)
            series_points.append(
                {
                    "date": d.isoformat(),
                    "actual_demand": round(float(val), 2),
                    "predicted_demand": pred_val,
                    "is_forecast": False,
                }
            )

        last_date = dates[-1]
        for step_i, f_val in enumerate(future_preds, start=1):
            f_date = last_date + timedelta(weeks=step_i)
            series_points.append(
                {
                    "date": f_date.isoformat(),
                    "actual_demand": None,
                    "predicted_demand": f_val,
                    "is_forecast": True,
                }
            )

        per_skill_reports[skill_name] = {
            "skill_name": skill_name,
            "model_name": "lstm_2layer_pytorch",
            "is_synthetic_input": bundle["is_synthetic"],
            "data_provenance": bundle["source_label"],
            "metrics": lstm_m,
            "baselines": {
                "moving_average_4w": ma_m,
                "linear_trend": lin_m,
            },
            "series": series_points,
        }

    summary = {
        "model_architecture": "PyTorch LSTM (2 layers, hidden=32, window=8 weeks)",
        "num_skills_trained": len(per_skill_reports),
        "total_train_sequences": int(len(X_train_cat)),
        "epochs": epochs,
        "forecast_horizon_weeks": horizon,
        "overall_metrics": {
            "lstm": {
                "mean_mae": round(float(np.mean(lstm_maes)), 4),
                "mean_rmse": round(float(np.mean(lstm_rmses)), 4),
            },
            "moving_average_baseline": {
                "mean_mae": round(float(np.mean(ma_maes)), 4),
                "mean_rmse": round(float(np.mean(ma_rmses)), 4),
            },
            "linear_trend_baseline": {
                "mean_mae": round(float(np.mean(lin_maes)), 4),
                "mean_rmse": round(float(np.mean(lin_rmses)), 4),
            },
        },
        "skills": per_skill_reports,
    }

    LSTM_WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "state_dict": model.state_dict(),
            "window_size": window_size,
            "hidden_size": 32,
            "num_layers": 2,
        },
        LSTM_WEIGHTS_PATH,
    )
    with open(LSTM_METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    result = train_and_evaluate_lstm()
    print(json.dumps(result["overall_metrics"], indent=2))

