"""Shared statistics for the dashboard, machine-learning holdout, and report."""

from __future__ import annotations

import numpy as np
import pandas as pd


def guess_hole_column(columns) -> str | None:
    keys = ("hole_id", "holeid", "bhid", "dhid", "drillhole", "drill_hole", "hole")
    for column in columns:
        name = str(column).lower().replace(" ", "_")
        if any(key in name for key in keys):
            return column
    return None


def guess_coordinates(columns) -> tuple[str | None, str | None]:
    lower = [(column, str(column).lower().replace(" ", "_")) for column in columns]

    def find(keys, blocked=()):
        for column, name in lower:
            if column in blocked:
                continue
            if any(key == name or key in name for key in keys):
                return column
        return None

    east = find(("easting", "east", "x_coord", "xcoord"))
    north = find(("northing", "north", "y_coord", "ycoord"), blocked=(east,))
    if east and north:
        return east, north
    exact = {name: column for column, name in lower}
    if "x" in exact and "y" in exact:
        return exact["x"], exact["y"]
    return None, None


def random_test_mask(n: int, test_fraction: float, seed: int) -> np.ndarray:
    test_fraction = float(np.clip(test_fraction, 0.05, 0.5))
    n_test = int(np.clip(round(n * test_fraction), 1, max(n - 1, 1)))
    mask = np.zeros(n, dtype=bool)
    if n < 2:
        return mask
    pick = np.random.default_rng(seed).choice(n, size=n_test, replace=False)
    mask[pick] = True
    return mask


def hole_test_mask(holes: pd.Series, test_fraction: float, seed: int) -> np.ndarray | None:
    """Hold out whole holes until the test fraction is reached. Keeps at least one hole to train."""
    holes = pd.Series(holes).reset_index(drop=True)
    unique = pd.unique(holes.dropna())
    if len(unique) < 2:
        return None
    order = np.random.default_rng(seed).permutation(unique)
    target = max(1, int(round(len(holes) * test_fraction)))
    chosen = []
    count = 0
    for hole_id in order[:-1]:
        chosen.append(hole_id)
        count += int((holes == hole_id).sum())
        if count >= target:
            break
    if not chosen:
        return None
    return holes.isin(chosen).to_numpy()


def coordinate_block_mask(x, y, test_fraction: float, seed: int, bins: int = 4) -> np.ndarray:
    """Hold out spatial cells. Cells come from rank quantiles, so clustered drilling stays together."""
    x = pd.to_numeric(pd.Series(x), errors="coerce").reset_index(drop=True)
    y = pd.to_numeric(pd.Series(y), errors="coerce").reset_index(drop=True)
    valid = x.notna() & y.notna()
    if int(valid.sum()) < 8:
        return random_test_mask(len(x), test_fraction, seed)
    xb = pd.qcut(x[valid].rank(method="first"), q=min(bins, int(valid.sum())), labels=False, duplicates="drop")
    yb = pd.qcut(y[valid].rank(method="first"), q=min(bins, int(valid.sum())), labels=False, duplicates="drop")
    block = pd.Series(index=x.index, dtype=object)
    block.loc[valid] = xb.astype(str).to_numpy() + ":" + yb.astype(str).to_numpy()
    ids = [item for item in pd.unique(block.dropna())]
    if len(ids) < 2:
        return random_test_mask(len(x), test_fraction, seed)
    order = np.random.default_rng(seed).permutation(ids)
    mask = np.zeros(len(x), dtype=bool)
    target = max(1, int(round(len(x) * test_fraction)))
    for block_id in order[:-1]:
        mask = mask | (block == block_id).to_numpy()
        if int(mask.sum()) >= target:
            break
    if not mask.any() or mask.all():
        return random_test_mask(len(x), test_fraction, seed)
    return mask


def cell_weights(x, y, bins: int = 8) -> np.ndarray:
    """Inverse cell-count weights, scaled to a mean of 1. Clustered samples weigh less."""
    x = np.asarray(pd.to_numeric(x, errors="coerce"), dtype=float)
    y = np.asarray(pd.to_numeric(y, errors="coerce"), dtype=float)
    weights = np.ones(len(x), dtype=float)
    valid = np.isfinite(x) & np.isfinite(y)
    if int(valid.sum()) < 8:
        return weights
    frame = pd.DataFrame({"x": x[valid], "y": y[valid]})
    bins = int(min(bins, max(2, round(np.sqrt(len(frame))))))
    frame["cx"] = pd.qcut(frame["x"].rank(method="first"), q=bins, duplicates="drop")
    frame["cy"] = pd.qcut(frame["y"].rank(method="first"), q=bins, duplicates="drop")
    counts = frame.groupby(["cx", "cy"], observed=True)["x"].transform("size")
    raw = 1.0 / counts.to_numpy(dtype=float)
    weights[valid] = raw / raw.mean()
    return weights


def declustered_mean(x, y, values, bins: int = 8) -> float:
    """Cell-declustered mean. Weight of a sample is 1 / count in its cell."""
    frame = pd.DataFrame({
        "x": pd.to_numeric(x, errors="coerce"),
        "y": pd.to_numeric(y, errors="coerce"),
        "v": pd.to_numeric(values, errors="coerce"),
    }).dropna()
    if len(frame) < 8:
        return float("nan")
    frame["cx"] = pd.qcut(frame["x"].rank(method="first"), q=min(bins, len(frame)), duplicates="drop")
    frame["cy"] = pd.qcut(frame["y"].rank(method="first"), q=min(bins, len(frame)), duplicates="drop")
    counts = frame.groupby(["cx", "cy"], observed=True)["v"].transform("size")
    weights = 1.0 / counts.to_numpy(dtype=float)
    return float(np.average(frame["v"].to_numpy(dtype=float), weights=weights))


def correlation_matrix(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    from scipy import stats

    data = frame.apply(pd.to_numeric, errors="coerce")
    columns = list(data.columns)
    corr = pd.DataFrame(np.eye(len(columns)), index=columns, columns=columns)
    pvals = pd.DataFrame(np.zeros((len(columns), len(columns))), index=columns, columns=columns)
    for i, left in enumerate(columns):
        for j in range(i + 1, len(columns)):
            right = columns[j]
            pair = data[[left, right]].dropna()
            if len(pair) < 3 or pair.iloc[:, 0].nunique() < 2 or pair.iloc[:, 1].nunique() < 2:
                r, p = np.nan, np.nan
            else:
                r, p = stats.pearsonr(pair.iloc[:, 0], pair.iloc[:, 1])
            corr.loc[left, right] = corr.loc[right, left] = r
            pvals.loc[left, right] = pvals.loc[right, left] = p
    return corr, pvals


def variance_inflation(frame: pd.DataFrame) -> pd.DataFrame:
    """VIF from the R-squared of each column regressed on the others."""
    data = frame.apply(pd.to_numeric, errors="coerce").dropna()
    rows = []
    if data.shape[1] < 2 or len(data) <= data.shape[1]:
        return pd.DataFrame(columns=["Parameter", "VIF", "R² on other variables", "Reading"])
    for column in data.columns:
        y = data[column].to_numpy(dtype=float)
        others = data.drop(columns=column).to_numpy(dtype=float)
        design = np.column_stack([np.ones(len(data)), others])
        beta, *_ = np.linalg.lstsq(design, y, rcond=None)
        fitted = design @ beta
        ss_res = float(np.sum((y - fitted) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 0.0 if ss_tot <= 0 else 1.0 - ss_res / ss_tot
        r2 = float(np.clip(r2, 0.0, 0.999999))
        vif = 1.0 / (1.0 - r2)
        if vif >= 10:
            reading = "Unstable — redundant with the other variables"
        elif vif >= 5:
            reading = "Watch — shared information with other variables"
        else:
            reading = "Acceptable"
        rows.append({
            "Parameter": column,
            "VIF": round(vif, 2),
            "R² on other variables": round(r2, 3),
            "Reading": reading,
        })
    return pd.DataFrame(rows).sort_values("VIF", ascending=False)


def format_study_markdown(holdout: dict | None, geo: dict | None) -> str:
    lines = []
    if holdout:
        strategy = holdout.get("strategy", "holdout")
        if holdout.get("task") == "regression" and holdout.get("r2") is not None:
            lines.append(
                f"- **Model evidence:** {strategy}. Holdout R² {holdout['r2']:.3f}, MAE {holdout.get('mae', float('nan')):.4g}."
            )
        elif holdout.get("accuracy") is not None:
            lines.append(f"- **Model evidence:** {strategy}. Holdout accuracy {holdout['accuracy']:.3f}.")
    if geo:
        lines.append(
            f"- **Variogram:** {geo.get('variable')} · {geo.get('model')} · "
            f"nugget {geo.get('nugget')} · sill {geo.get('sill')} · range {geo.get('range')}."
        )
        if geo.get("cv_rmse") is not None:
            bias = geo.get("cv_bias")
            bias_text = "n/a" if bias is None else f"{bias:.4g}"
            lines.append(
                f"- **Kriging cross-validation:** RMSE {geo['cv_rmse']:.4g}, bias {bias_text} (kriged minus actual), "
                f"correlation {geo.get('cv_correlation', float('nan')):.3f} on {geo.get('cv_n', 0)} left-out samples."
            )
        if geo.get("anisotropic"):
            lines.append(
                f"- **Anisotropy:** major {geo.get('major_direction')} range {geo.get('major_range')}, "
                f"minor {geo.get('minor_direction')} range {geo.get('minor_range')}. "
                "The kriging search uses that ellipse."
            )
        elif geo.get("direction_note"):
            lines.append(f"- **Directions:** {geo.get('direction_note')}.")
        if geo.get("normal_scores"):
            lines.append("- **Transform:** the variogram and kriging used normal scores, then the estimate was back-transformed.")
        if geo.get("rk_rmse") is not None:
            lines.append(
                f"- **Regression kriging:** machine-learning prediction plus kriged residual, RMSE {geo['rk_rmse']:.4g} "
                f"against the machine-learning RMSE {float(geo.get('ml_rmse') if geo.get('ml_rmse') is not None else float('nan')):.4g}."
            )
        if geo.get("domain") not in (None, "All domains"):
            lines.append(f"- **Domain:** estimates are limited to `{geo.get('domain')}`.")
    return "\n".join(lines)


def pack_study(target, features, holdout, geo) -> dict:
    """Small project record: target, holdout score, and variogram. Maps are refit from the data."""
    score = {}
    if holdout:
        for key in ("strategy", "task", "r2", "mae", "accuracy"):
            if holdout.get(key) is not None:
                score[key] = holdout[key]
    model = {}
    if geo:
        for key in (
            "variable", "x_col", "y_col", "model", "nugget", "sill", "range",
            "major_direction", "major_range", "minor_direction", "minor_range",
            "anisotropic", "normal_scores", "cv_rmse", "cv_bias", "cv_correlation", "rk_rmse",
            "ml_rmse", "domain", "n_samples",
        ):
            if geo.get(key) is not None:
                model[key] = geo[key]
    return {
        "version": 1,
        "ml_target_name": target,
        "ml_feature_names": list(features or []),
        "ml_holdout": score,
        "geo_study": model,
    }


def apply_study(payload: dict) -> dict:
    if not isinstance(payload, dict) or payload.get("version") != 1:
        raise ValueError("This file is not a DANALYTICA study.")
    return {
        "ml_target_name": payload.get("ml_target_name"),
        "ml_feature_names": list(payload.get("ml_feature_names") or []),
        "ml_holdout": payload.get("ml_holdout") or {},
        "geo_study": payload.get("geo_study") or {},
    }
