"""Spatial features for ML integration."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def add_spatial_features(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    value_col: str,
    n_neighbors: int = 5,
) -> pd.DataFrame:
    """Add local spatial statistics as ML features."""
    from sklearn.neighbors import NearestNeighbors

    out = df.copy()
    coords = out[[x_col, y_col]].dropna()
    if len(coords) < n_neighbors + 1:
        return out

    nn = NearestNeighbors(n_neighbors=n_neighbors + 1)
    nn.fit(coords)
    distances, indices = nn.kneighbors(coords)

    local_mean = []
    local_std = []
    for i, idx_row in enumerate(indices):
        vals = out.loc[coords.index[idx_row[1:]], value_col]
        local_mean.append(vals.mean())
        local_std.append(vals.std() if len(vals) > 1 else 0)

    out.loc[coords.index, f"{value_col}_local_mean"] = local_mean
    out.loc[coords.index, f"{value_col}_local_std"] = local_std
    out[f"{value_col}_local_mean"] = out[f"{value_col}_local_mean"].fillna(out[value_col].mean())
    out[f"{value_col}_local_std"] = out[f"{value_col}_local_std"].fillna(0)
    return out


def spatial_block_cv_groups(df: pd.DataFrame, x_col: str, y_col: str, n_blocks: int = 5) -> pd.Series:
    """Assign spatial blocks for block cross-validation."""
    x = df[x_col].values
    y = df[y_col].values
    x_bins = pd.cut(x, bins=n_blocks, labels=False)
    y_bins = pd.cut(y, bins=n_blocks, labels=False)
    return (x_bins.astype(str) + "_" + y_bins.astype(str)).astype("category").cat.codes
