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

    def encode_categorical(
        self,
        column: str,
        method: str = "dummy",
        drop_first: bool = False,
        ordinal_order: list[str] | None = None,
    ) -> "FeatureEngineer":
        """Dummy, effect, label, ordinal, count, frequency, or binary encoding."""
        if column not in self.df.columns:
            return self
        series = self.df[column].astype(str).fillna("missing")
        method = method.lower()
        if method in ("dummy", "onehot", "one-hot"):
            dummies = pd.get_dummies(series, prefix=column, drop_first=drop_first, dtype=float)
            for name in dummies.columns:
                self.df[name] = dummies[name]
                self.applied.append(name)
        elif method == "effect":
            dummies = pd.get_dummies(series, prefix=column, drop_first=False, dtype=float)
            if dummies.shape[1] >= 2:
                baseline = dummies.columns[-1]
                for name in dummies.columns[:-1]:
                    effect_name = f"{name}_effect"
                    self.df[effect_name] = dummies[name] - dummies[baseline]
                    self.applied.append(effect_name)
        elif method == "label":
            codes, _ = pd.factorize(series)
            name = f"{column}_label"
            self.df[name] = codes
            self.applied.append(name)
        elif method == "ordinal":
            order = ordinal_order or sorted(series.unique())
            mapping = {value: i for i, value in enumerate(order)}
            name = f"{column}_ordinal"
            self.df[name] = series.map(mapping).astype(float)
            self.applied.append(name)
        elif method in ("count", "frequency"):
            counts = series.value_counts()
            name = f"{column}_{method}"
            values = series.map(counts).astype(float)
            if method == "frequency":
                values = values / max(len(series), 1)
            self.df[name] = values
            self.applied.append(name)
        elif method == "binary":
            codes, uniques = pd.factorize(series)
            width = max(1, int(np.ceil(np.log2(max(len(uniques), 2)))))
            for bit in range(width):
                name = f"{column}_bin_{bit}"
                self.df[name] = ((codes >> bit) & 1).astype(float)
                self.applied.append(name)
        return self

    def add_cyclical(self, column: str, period: float) -> "FeatureEngineer":
        values = pd.to_numeric(self.df[column], errors="coerce")
        self.df[f"{column}_sin"] = np.sin(2 * np.pi * values / period)
        self.df[f"{column}_cos"] = np.cos(2 * np.pi * values / period)
        self.applied.extend([f"{column}_sin", f"{column}_cos"])
        return self

    def discretize(self, column: str, bins: int = 4, strategy: str = "equal_width") -> "FeatureEngineer":
        values = pd.to_numeric(self.df[column], errors="coerce")
        if strategy == "equal_frequency":
            cats = pd.qcut(values, q=bins, duplicates="drop")
        else:
            cats = pd.cut(values, bins=bins)
        name = f"{column}_bin"
        self.df[name] = cats.astype(str)
        dummies = pd.get_dummies(self.df[name], prefix=name, dtype=float)
        for dummy in dummies.columns:
            self.df[dummy] = dummies[dummy]
            self.applied.append(dummy)
        self.applied.append(name)
        return self

    def scale_columns(self, columns: list[str], method: str = "standard", group_col: str | None = None) -> "FeatureEngineer":
        from sklearn.preprocessing import MinMaxScaler, StandardScaler

        method = method.lower()
        if method == "robust":
            from modules.danalytica_methods import robust_scale_columns

            present = [c for c in columns if c in self.df.columns]
            if not present:
                return self
            scaled, added = robust_scale_columns(self.df, present, group_col=group_col)
            self.df = scaled
            self.applied.extend(added)
            return self
        if method == "minmax":
            scaler = MinMaxScaler()
        else:
            scaler = StandardScaler()
            method = "standard"
        present = [c for c in columns if c in self.df.columns]
        if not present:
            return self
        scaled = scaler.fit_transform(self.df[present].apply(pd.to_numeric, errors="coerce"))
        for i, col in enumerate(present):
            name = f"{col}_{method}"
            self.df[name] = scaled[:, i]
            self.applied.append(name)
        return self

    def add_transformed_column(self, column: str, method: str) -> "FeatureEngineer":
        from modules.danalytica_methods import transform_column

        if column not in self.df.columns:
            return self
        result = transform_column(self.df[column], method)
        name = f"{column}_{result['method'].replace('-', '_')}"
        self.df[name] = result["values"]
        self.applied.append(name)
        return self

    def add_difference(self, column: str, relative: bool = False) -> "FeatureEngineer":
        values = pd.to_numeric(self.df[column], errors="coerce")
        if relative:
            name = f"{column}_pct_change"
            self.df[name] = values.pct_change()
        else:
            name = f"{column}_diff"
            self.df[name] = values.diff()
        self.applied.append(name)
        return self

    def build(self) -> tuple[pd.DataFrame, list[str]]:
        return self.df, self.applied


def column_skew(series: pd.Series) -> float:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if len(values) < 3:
        return 0.0
    return float(values.skew())


def stationarity_report(series: pd.Series) -> dict[str, Any]:
    """ADF check: a drifting mean or variance is marked not stationary."""
    from statsmodels.tsa.stattools import adfuller

    values = pd.to_numeric(series, errors="coerce").dropna()
    if len(values) < 12:
        return {"stationary": False, "reason": "Need at least 12 values.", "adf_pvalue": None}
    stat, pvalue, *_ = adfuller(values, autolag="AIC")
    half = len(values) // 2
    mean_shift = abs(values.iloc[:half].mean() - values.iloc[half:].mean())
    var_ratio = (values.iloc[half:].var() + 1e-9) / (values.iloc[:half].var() + 1e-9)
    stationary = bool(pvalue < 0.05)
    return {
        "adf_statistic": float(stat),
        "adf_pvalue": float(pvalue),
        "stationary": stationary,
        "mean_shift": float(mean_shift),
        "variance_ratio": float(var_ratio),
        "reason": "ADF rejects a unit root." if stationary else "Mean or variance drifts; difference or percent change is safer.",
    }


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
