"""Checks for Machine Learning candidate ranking. Training rows only."""

import numpy as np
import pandas as pd

from modules.data_quality_gaps import leaky_variable_flags
from modules.ml_candidate_ranking import (
    candidate_columns,
    holdout_is_tiny,
    rank_candidates,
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
    train = df.iloc[:40].copy()
    holdout = df.iloc[40:].copy()
    # A column that only tracks the target on holdout rows must not rank first.
    train["holdout_only"] = 0.0
    holdout["holdout_only"] = holdout["recovery"]
    ranking = rank_candidates(train, "recovery", ["sulfur", "tonnes", "holdout_only", "ore_type"], task="regression")
    assert list(ranking["feature"])[0] == "sulfur"
    holdout_row = ranking.loc[ranking["feature"] == "holdout_only"].iloc[0]
    sulfur_row = ranking.loc[ranking["feature"] == "sulfur"].iloc[0]
    assert pd.isna(holdout_row["abs_spearman"]) or holdout_row["abs_spearman"] < sulfur_row["abs_spearman"]
    assert ranking.loc[ranking["feature"] == "holdout_only"].index[0] > ranking.loc[ranking["feature"] == "sulfur"].index[0]
    category = ranking.loc[ranking["feature"] == "ore_type"].iloc[0]
    assert category["kind"] == "category"
    assert pd.isna(category["spearman"])
    assert category["usable_rows"] == len(train)
    assert "missing_share" in ranking.columns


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
    print("ok")
