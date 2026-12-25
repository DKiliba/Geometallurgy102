"""Rank Machine Learning predictors against a chosen target.

Scores use training rows only. Identifiers, holdout coordinates, and columns
already flagged as leaky stay out of the suggestion, and the caller can still
offer those columns for a manual choice.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from modules.danalytica_methods import mutual_info_ranking

# Cap category tables so a high-cardinality text column cannot build a huge crosstab.
_MAX_CATEGORY_LEVELS = 40


_IDENTIFIER = re.compile(
    r"(^id$|_id$|^id_|sample[_\s-]?id|sampleid|samp[_\s-]?id|"
    r"hole[_\s-]?id|holeid|bhid|dhid|drill[_\s-]?hole|drillhole|(^|[_\s-])hole([_\s-]|$))",
    re.IGNORECASE,
)


def suggestion_cap(n_train: int) -> int:
    """Fewer predictors when the training side is small."""
    n_train = int(n_train)
    if n_train < 12:
        return 1
    if n_train < 25:
        return 2
    if n_train < 50:
        return 3
    if n_train < 100:
        return 5
    return 6


def holdout_is_tiny(n_train: int, n_test: int) -> bool:
    return int(n_test) < 8 or int(n_train) < 10


def frame_order_hash(df: pd.DataFrame) -> str:
    """Hash table contents and row order. A reorder changes the digest."""
    hashed = pd.util.hash_pandas_object(df, index=True)
    return hashlib.sha256(np.asarray(hashed.values).tobytes()).hexdigest()


def positional_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Copy with a unique positional index so duplicate labels cannot widen a split."""
    out = df.copy()
    out.index = pd.RangeIndex(len(out))
    return out


def rank_training_candidates(
    df: pd.DataFrame,
    train_index,
    target: str,
    candidates: list[str],
    task: str = "regression",
) -> pd.DataFrame:
    """Rank using only the training positions of this table."""
    train_df = df.loc[pd.Index(train_index)]
    return rank_candidates(train_df, target, candidates, task=task)


def identifier_reason(column: str) -> str | None:
    name = str(column).strip()
    if _IDENTIFIER.search(name.replace(" ", "_")) or name.lower() in {"id", "sample", "hole"}:
        return "identifier such as a hole or sample id"
    return None


def candidate_columns(
    df: pd.DataFrame,
    target: str,
    *,
    holdout_coordinates: list[str] | None = None,
    holdout_identifiers: list[str] | None = None,
    leak_flags: pd.DataFrame | None = None,
) -> tuple[list[str], list[dict[str, str]]]:
    """Return columns eligible for ranking, and columns set aside with a reason."""
    excluded: list[dict[str, str]] = []
    eligible: list[str] = []
    coord_set = {c for c in (holdout_coordinates or []) if c and c != target}
    ident_set = {c for c in (holdout_identifiers or []) if c and c != target}
    leak_reasons: dict[str, str] = {}
    if leak_flags is not None and not leak_flags.empty and "column" in leak_flags.columns:
        for _, row in leak_flags.iterrows():
            column = row["column"]
            if column == target:
                continue
            leak_reasons[column] = str(row.get("reasons") or "flagged as leaky for this target")

    for column in df.columns:
        if column == target:
            continue
        reasons = []
        ident = identifier_reason(column)
        if ident:
            reasons.append(ident)
        elif column in ident_set:
            reasons.append("identifier used for the holdout")
        if column in coord_set:
            reasons.append("coordinate used for the holdout")
        if column in leak_reasons:
            reasons.append(leak_reasons[column])
        if reasons:
            excluded.append({"column": str(column), "reason": "; ".join(reasons)})
        else:
            eligible.append(column)
    return eligible, excluded


def _is_numeric(series: pd.Series) -> bool:
    return bool(pd.api.types.is_bool_dtype(series) or pd.api.types.is_numeric_dtype(series))


def _correlation_ratio(feature: pd.Series, labels: pd.Series) -> float:
    """Share of numeric variance between classes. Label order does not change it."""
    frame = pd.DataFrame(
        {
            "feature": pd.to_numeric(feature, errors="coerce"),
            "label": labels.astype(str),
        }
    ).dropna()
    if len(frame) < 3 or frame["feature"].nunique() < 2 or frame["label"].nunique() < 2:
        return float("nan")
    overall = float(frame["feature"].mean())
    total = float(((frame["feature"] - overall) ** 2).sum())
    if total <= 0:
        return float("nan")
    between = 0.0
    for _, group in frame.groupby("label"):
        between += len(group) * (float(group["feature"].mean()) - overall) ** 2
    return float(np.sqrt(max(between / total, 0.0)))


def _category_score(feature: pd.Series, target: pd.Series, task: str) -> float:
    frame = pd.DataFrame({"feature": feature, "target": target}).dropna()
    if frame.empty or frame["feature"].nunique() < 2:
        return float("nan")
    if int(frame["feature"].nunique()) > _MAX_CATEGORY_LEVELS:
        return float("nan")
    frame = frame.copy()
    frame["feature"] = frame["feature"].astype(str)
    if task == "classification":
        labels = frame["target"].astype(str)
        if int(labels.nunique()) > _MAX_CATEGORY_LEVELS:
            return float("nan")
        table = pd.crosstab(frame["feature"], labels)
        if table.size == 0 or table.to_numpy().sum() == 0:
            return float("nan")
        chi2 = stats.chi2_contingency(table, correction=False)[0]
        n = float(table.to_numpy().sum())
        denom = n * (min(table.shape) - 1)
        if denom <= 0:
            return float("nan")
        return float(np.sqrt(chi2 / denom))
    values = pd.to_numeric(frame["target"], errors="coerce")
    frame = frame.loc[values.notna()].copy()
    frame["target"] = values.loc[values.notna()]
    if frame.empty or frame["target"].nunique() < 2:
        return float("nan")
    overall = float(frame["target"].mean())
    total = float(((frame["target"] - overall) ** 2).sum())
    if total <= 0:
        return float("nan")
    between = 0.0
    for _, group in frame.groupby("feature"):
        between += len(group) * (float(group["target"].mean()) - overall) ** 2
    return float(between / total)


def _combined_rank_score(table: pd.DataFrame) -> pd.Series:
    """Average within-table percentiles so Spearman, mutual information, and category scores share a scale."""
    parts = []
    for column in ("abs_spearman", "class_association", "mutual_information", "category_score"):
        if column not in table.columns:
            continue
        values = pd.to_numeric(table[column], errors="coerce")
        if values.notna().sum() == 0:
            continue
        parts.append(values.rank(pct=True, ascending=True))
    if not parts:
        return pd.Series(np.nan, index=table.index)
    stacked = pd.concat(parts, axis=1)
    return stacked.mean(axis=1, skipna=True)


def rank_candidates(
    train_df: pd.DataFrame,
    target: str,
    candidates: list[str],
    task: str = "regression",
) -> pd.DataFrame:
    """Score candidates on the training rows. Holdout rows must already be removed."""
    rows: list[dict[str, Any]] = []
    if target not in train_df.columns or train_df.empty:
        return pd.DataFrame(
            columns=[
                "feature",
                "kind",
                "spearman",
                "abs_spearman",
                "class_association",
                "mutual_information",
                "category_score",
                "usable_rows",
                "missing_share",
                "rank_score",
            ]
        )

    numeric = [c for c in candidates if c in train_df.columns and _is_numeric(train_df[c])]
    mi_map: dict[str, float] = {}
    if numeric:
        try:
            ranked = mutual_info_ranking(train_df[numeric], train_df[target], task=task)
            mi_map = {
                str(row["feature"]): float(row["mutual_information"])
                for _, row in ranked.iterrows()
            }
        except Exception:
            mi_map = {}

    y = train_df[target]
    for column in candidates:
        if column not in train_df.columns:
            continue
        series = train_df[column]
        missing_share = float(series.isna().mean()) if len(series) else 1.0
        if _is_numeric(series):
            numeric_x = pd.to_numeric(series, errors="coerce")
            spearman = float("nan")
            class_association = float("nan")
            if task == "regression":
                pair = pd.DataFrame({"x": numeric_x, "y": pd.to_numeric(y, errors="coerce")}).dropna()
                usable = int(len(pair))
                if usable >= 3 and pair["x"].nunique() > 1 and pair["y"].nunique() > 1:
                    spearman = float(stats.spearmanr(pair["x"], pair["y"]).correlation)
            else:
                pair = pd.DataFrame({"x": numeric_x, "y": y}).dropna()
                usable = int(len(pair))
                class_association = _correlation_ratio(numeric_x, y)
            abs_spearman = abs(spearman) if pd.notna(spearman) else float("nan")
            mi = mi_map.get(column, float("nan"))
            rows.append(
                {
                    "feature": column,
                    "kind": "numeric",
                    "spearman": spearman,
                    "abs_spearman": abs_spearman,
                    "class_association": class_association,
                    "mutual_information": mi,
                    "category_score": np.nan,
                    "usable_rows": usable,
                    "missing_share": missing_share,
                    "rank_score": np.nan,
                }
            )
        else:
            paired = pd.DataFrame({"feature": series, "target": y}).dropna()
            score = _category_score(series, y, task)
            rows.append(
                {
                    "feature": column,
                    "kind": "category",
                    "spearman": np.nan,
                    "abs_spearman": np.nan,
                    "class_association": np.nan,
                    "mutual_information": np.nan,
                    "category_score": score,
                    "usable_rows": int(len(paired)),
                    "missing_share": missing_share,
                    "rank_score": np.nan,
                }
            )

    table = pd.DataFrame(rows)
    if table.empty:
        return table
    table["rank_score"] = _combined_rank_score(table)
    return table.sort_values(
        ["rank_score", "usable_rows"], ascending=[False, False], na_position="last"
    ).reset_index(drop=True)


def suggest_features(
    ranking: pd.DataFrame,
    train_df: pd.DataFrame,
    n_train: int,
    corr_limit: float = 0.7,
) -> list[str]:
    """Keep top candidates, dropping a numeric column redundant with a higher one."""
    if ranking is None or ranking.empty:
        return []
    cap = suggestion_cap(n_train)
    chosen: list[str] = []
    chosen_numeric: list[str] = []
    for _, row in ranking.iterrows():
        if len(chosen) >= cap:
            break
        feature = row["feature"]
        score = row["rank_score"]
        if pd.isna(score):
            continue
        if row["kind"] == "numeric" and chosen_numeric and feature in train_df.columns:
            redundant = False
            current = pd.to_numeric(train_df[feature], errors="coerce")
            for kept in chosen_numeric:
                other = pd.to_numeric(train_df[kept], errors="coerce")
                pair = pd.concat([current, other], axis=1).dropna()
                if len(pair) < 3 or pair.iloc[:, 0].nunique() < 2 or pair.iloc[:, 1].nunique() < 2:
                    continue
                corr = float(pair.iloc[:, 0].corr(pair.iloc[:, 1], method="spearman"))
                if pd.notna(corr) and abs(corr) > corr_limit:
                    redundant = True
                    break
            if redundant:
                continue
        chosen.append(feature)
        if row["kind"] == "numeric":
            chosen_numeric.append(feature)
    return chosen
