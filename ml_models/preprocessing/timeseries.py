"""Sliding-window time-series preprocessing with strict train/test split scaling."""

from __future__ import annotations

from typing import Tuple

import numpy as np
from sklearn.preprocessing import MinMaxScaler


def create_sliding_windows(
    series: np.ndarray, window_size: int = 8
) -> Tuple[np.ndarray, np.ndarray]:
    """Convert a 1D array into [N, window_size, 1] inputs and [N, 1] targets."""
    xs, ys = [], []
    for i in range(len(series) - window_size):
        xs.append(series[i : i + window_size])
        ys.append(series[i + window_size])
    if not xs:
        return np.empty((0, window_size, 1), dtype=np.float32), np.empty((0, 1), dtype=np.float32)
    return (
        np.array(xs, dtype=np.float32).reshape(-1, window_size, 1),
        np.array(ys, dtype=np.float32).reshape(-1, 1),
    )


def prepare_train_test_sequences(
    values: np.ndarray,
    window_size: int = 8,
    train_ratio: float = 0.8,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, MinMaxScaler, int]:
    """
    Chronologically split a 1D demand series and fit MinMaxScaler ONLY on the training portion
    to avoid temporal data leakage.
    """
    arr = np.asarray(values, dtype=np.float32).reshape(-1, 1)
    n = len(arr)
    split_idx = max(window_size + 4, int(n * train_ratio))
    split_idx = min(split_idx, n - 2)

    scaler = MinMaxScaler(feature_range=(0.0, 1.0))
    train_scaled = scaler.fit_transform(arr[:split_idx]).flatten()
    full_scaled = scaler.transform(arr).flatten()

    X_train, y_train = create_sliding_windows(train_scaled, window_size=window_size)

    # Build test windows whose targets fall in [split_idx, n)
    xs_test, ys_test = [], []
    for target_idx in range(split_idx, n):
        start_idx = target_idx - window_size
        if start_idx >= 0:
            xs_test.append(full_scaled[start_idx:target_idx])
            ys_test.append(full_scaled[target_idx])

    X_test = (
        np.array(xs_test, dtype=np.float32).reshape(-1, window_size, 1)
        if xs_test
        else np.empty((0, window_size, 1), dtype=np.float32)
    )
    y_test = (
        np.array(ys_test, dtype=np.float32).reshape(-1, 1)
        if ys_test
        else np.empty((0, 1), dtype=np.float32)
    )
    return X_train, y_train, X_test, y_test, scaler, split_idx

