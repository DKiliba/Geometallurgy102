"""Checks for Machine Learning candidate ranking. Training rows only."""

import numpy as np
import pandas as pd

from modules.data_quality_gaps import leaky_variable_flags
from modules.ml_candidate_ranking import (
    candidate_columns,
    frame_order_hash,
    holdout_is_tiny,
    positional_frame,
    rank_candidates,
    rank_training_candidates,
    suggest_features,
    suggestion_cap,
)


def _table(n=80, seed=0):
    rng = np.random.default_rng(seed)
    sulfur = rng.normal(size=n)
    tonnes = rng.normal(size=n)
    recovery = 70 + 8 * sulfur + rng.normal(scale=3.0, size=n)
    frame = pd.DataFrame(
        {
            "hole_id": [f"H{i // 8}" for i in range(n)],
            "sample_id": [f"S{i}" for i in range(n)],
            "easting": rng.normal(size=n),
            "northing": rng.normal(size=n),
            "sulfur": sulfur,
            "sulfur_copy": sulfur + rng.normal(scale=0.01, size=n),
            "tonnes": tonnes,
            "ore_type": np.where(sulfur > 0, "oxide", "fresh"),
            "recovery": recovery,
            "recovery_lab": recovery,
        }
    )
    return frame


def test_identifiers_coordinates_and_leaks_are_set_aside():
    df = _table()
    flags = leaky_variable_flags(df, target="recovery")
    eligible, excluded = candidate_columns(
        df,
        "recovery",
        holdout_coordinates=["easting", "northing"],
        leak_flags=flags,
    )
    reasons = {row["column"]: row["reason"] for row in excluded}
    assert "hole_id" in reasons
    assert "sample_id" in reasons
    assert "coordinate used for the holdout" in reasons["easting"]
    assert "recovery_lab" in reasons
    assert "sulfur" in eligible
    assert "ore_type" in eligible
    assert "recovery" not in eligible


def test_ranking_ignores_holdout_rows():
    df = _table(n=60)
    train_index = df.index[:40]
    # A column that only tracks the target on holdout rows must not change the training rank.
    df["holdout_only"] = 0.0
    df.loc[df.index[40:], "holdout_only"] = df.loc[df.index[40:], "recovery"]
    columns = ["sulfur", "tonnes", "holdout_only", "ore_type"]
    ranking = rank_training_candidates(df, train_index, "recovery", columns, task="regression")
    assert list(ranking["feature"])[0] == "sulfur"
    changed = df.copy()
    changed.loc[changed.index[40:], "holdout_only"] = changed.loc[changed.index[40:], "recovery"] * -3
    changed.loc[changed.index[40:], "recovery"] = changed.loc[changed.index[40:], "sulfur"]
    again = rank_training_candidates(changed, train_index, "recovery", columns, task="regression")
    assert list(ranking["feature"]) == list(again["feature"])
    leaked = rank_candidates(df, "recovery", columns, task="regression")
    leaked_score = float(leaked.loc[leaked["feature"] == "holdout_only", "abs_spearman"].iloc[0])
    train_score = ranking.loc[ranking["feature"] == "holdout_only", "abs_spearman"].iloc[0]
    assert pd.isna(train_score) or train_score < 0.2
    assert leaked_score > 0.3
    assert list(leaked["feature"]) != list(ranking["feature"])
    category = ranking.loc[ranking["feature"] == "ore_type"].iloc[0]
    assert category["kind"] == "category"
    assert pd.isna(category["spearman"])
    assert category["usable_rows"] == len(train_index)
    assert "missing_share" in ranking.columns


def test_classification_rank_ignores_label_order_and_missing_categories():
    df = _table(n=60)
    df["grade_band"] = np.where(df["sulfur"] > 0.4, "high", np.where(df["sulfur"] < -0.4, "low", "mid"))
    df.loc[df.index[:5], "ore_type"] = np.nan
    first = rank_candidates(df, "grade_band", ["sulfur", "tonnes", "ore_type"], task="classification")
    renamed = df.copy()
    renamed["grade_band"] = renamed["grade_band"].map({"high": "c", "mid": "a", "low": "b"})
    second = rank_candidates(renamed, "grade_band", ["sulfur", "tonnes", "ore_type"], task="classification")
    assert list(first["feature"]) == list(second["feature"])
    sulfur = first.loc[first["feature"] == "sulfur"].iloc[0]
    assert pd.isna(sulfur["spearman"])
    assert pd.notna(sulfur["class_association"])
    category = first.loc[first["feature"] == "ore_type"].iloc[0]
    assert category["usable_rows"] == 55
    assert category["missing_share"] > 0


def test_high_cardinality_category_is_not_scored():
    df = _table(n=50)
    df["lab_note"] = [f"note-{i}" for i in range(len(df))]
    ranking = rank_candidates(df, "recovery", ["lab_note", "sulfur"], task="regression")
    note = ranking.loc[ranking["feature"] == "lab_note"].iloc[0]
    assert pd.isna(note["category_score"])
    assert pd.isna(note["rank_score"])


def test_group_column_and_duplicate_index_and_row_order():
    df = _table(n=40)
    eligible, excluded = candidate_columns(df, "recovery", holdout_identifiers=["ore_type"])
    assert "ore_type" not in eligible
    assert any(row["column"] == "ore_type" for row in excluded)
    duplicated = df.copy()
    duplicated.index = [0] * len(duplicated)
    positional = positional_frame(duplicated)
    assert positional.index.is_unique
    assert len(positional.loc[[0, 1]]) == 2
    reordered = df.iloc[::-1].reset_index(drop=True)
    assert frame_order_hash(df) != frame_order_hash(reordered)


def test_suggestion_drops_redundant_copy_and_caps_by_rows():
    df = _table(n=40)
    ranking = rank_candidates(df, "recovery", ["sulfur", "sulfur_copy", "tonnes", "ore_type"], task="regression")
    suggested = suggest_features(ranking, df, n_train=len(df))
    assert "sulfur" in suggested
    assert "sulfur_copy" not in suggested
    assert suggestion_cap(20) == 2
    assert len(suggested) <= suggestion_cap(len(df))
    assert holdout_is_tiny(30, 4)
    assert not holdout_is_tiny(40, 12)


if __name__ == "__main__":
    test_identifiers_coordinates_and_leaks_are_set_aside()
    test_ranking_ignores_holdout_rows()
    test_suggestion_drops_redundant_copy_and_caps_by_rows()
    test_classification_rank_ignores_label_order_and_missing_categories()
    test_high_cardinality_category_is_not_scored()
    test_group_column_and_duplicate_index_and_row_order()
    print("ok")
