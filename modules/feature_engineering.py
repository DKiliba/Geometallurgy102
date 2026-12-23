"""Feature engineering for industrial and geomet datasets."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


class FeatureEngineer:
    """Apply lag, rolling, interaction, and domain-specific features."""

    METALLURGY_KEYWORDS = ("recovery", "grade", "feed", "concentrate", "tail", "mass", "pull", "yield")

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.applied: list[str] = []

    def add_lags(self, columns: list[str], lags: list[int] = (1, 3, 7)) -> "FeatureEngineer":
        for col in columns:
            if col not in self.df.columns:
                continue
            for lag in lags:
                name = f"{col}_lag_{lag}"
                self.df[name] = self.df[col].shift(lag)
                self.applied.append(name)
        return self

    def add_rolling(self, columns: list[str], windows: list[int] = (7, 14, 30), agg: str = "mean") -> "FeatureEngineer":
        funcs = {"mean": "mean", "sum": "sum", "std": "std", "min": "min", "max": "max"}
        fn = funcs.get(agg, "mean")
        for col in columns:
            if col not in self.df.columns:
                continue
            for w in windows:
                name = f"{col}_roll_{w}_{agg}"
                self.df[name] = getattr(self.df[col].rolling(w, min_periods=1), fn)()
                self.applied.append(name)
        return self

    def add_interactions(self, pairs: list[tuple[str, str]]) -> "FeatureEngineer":
        for a, b in pairs:
            if a in self.df.columns and b in self.df.columns:
                name = f"{a}_x_{b}"
                self.df[name] = self.df[a] * self.df[b]
                self.applied.append(name)
        return self

    def add_ratios(self, numerator: str, denominator: str, name: str | None = None) -> "FeatureEngineer":
        if numerator in self.df.columns and denominator in self.df.columns:
            denom = self.df[denominator].replace(0, np.nan)
            feat = name or f"{numerator}_per_{denominator}"
            self.df[feat] = self.df[numerator] / denom
            self.applied.append(feat)
        return self

    def add_metallurgical_features(self) -> "FeatureEngineer":
        """Auto-detect common metallurgical column pairs."""
        cols = {c.lower(): c for c in self.df.columns}
        pairs = [
            ("feed_grade", "recovery", "feed_grade_x_recovery"),
            ("grade", "recovery", "grade_x_recovery"),
            ("throughput", "recovery", "throughput_x_recovery"),
        ]
        for a_key, b_key, _ in pairs:
            a = next((cols[k] for k in cols if a_key in k), None)
            b = next((cols[k] for k in cols if b_key in k and k != (a or "")), None)
            if a and b:
                self.add_interactions([(a, b)])

        if "mass_pull" not in self.df.columns:
            feed = next((cols[k] for k in cols if "feed" in k and "grade" in k), None)
            conc = next((cols[k] for k in cols if "concentrate" in k and "grade" in k), None)
            if feed and conc:
                self.add_ratios(conc, feed, "concentrate_to_feed_grade_ratio")
        return self

    def remove_low_variance(self, threshold: float = 0.01) -> tuple["FeatureEngineer", list[str]]:
        removed = []
        numeric = self.df.select_dtypes(include=np.number)
        for col in numeric.columns:
            if numeric[col].std(skipna=True) < threshold:
                removed.append(col)
                self.df.drop(columns=[col], inplace=True)
        return self, removed

    def remove_high_correlation(self, threshold: float = 0.95) -> tuple["FeatureEngineer", list[str]]:
        removed = []
        numeric = self.df.select_dtypes(include=np.number)
        if numeric.shape[1] < 2:
            return self, removed
        corr = numeric.corr().abs()
        upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
        for col in upper.columns:
            if any(upper[col] > threshold):
                removed.append(col)
                self.df.drop(columns=[col], inplace=True)
        return self, removed

    def suggest_interactions(self, max_pairs: int = 5) -> list[tuple[str, str]]:
        numeric = self.df.select_dtypes(include=np.number).columns.tolist()
        pairs = []
        for i, a in enumerate(numeric):
            for b in numeric[i + 1 :]:
                pairs.append((a, b))
                if len(pairs) >= max_pairs:
                    return pairs
        return pairs

    def build(self) -> tuple[pd.DataFrame, list[str]]:
        return self.df, self.applied


def auto_feature_engineering(df: pd.DataFrame, time_col: str | None = None) -> dict[str, Any]:
    """One-click feature engineering pipeline."""
    fe = FeatureEngineer(df)
    numeric = df.select_dtypes(include=np.number).columns.tolist()

    if time_col and time_col in df.columns:
        df_sorted = df.sort_values(time_col)
        fe = FeatureEngineer(df_sorted)
        fe.add_lags(numeric[:5], lags=[1, 3, 7])
        fe.add_rolling(numeric[:5], windows=[7, 14])

    fe.add_metallurgical_features()
    fe, removed_var = fe.remove_low_variance()
    fe, removed_corr = fe.remove_high_correlation()
    out, applied = fe.build()
    return {
        "dataframe": out,
        "new_features": applied,
        "removed_low_variance": removed_var,
        "removed_high_correlation": removed_corr,
    }
