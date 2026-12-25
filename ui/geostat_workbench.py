"""Variogram comparison, directional continuity, and ordinary kriging."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

DIRECTIONS = (
    ("N–S", 0.0),
    ("NE–SW", 45.0),
    ("E–W", 90.0),
    ("NW–SE", 135.0),
)


def _clean_locations(x, y, values, z=None):
    x = np.asarray(pd.to_numeric(x, errors="coerce"), dtype=float)
    y = np.asarray(pd.to_numeric(y, errors="coerce"), dtype=float)
    values = np.asarray(pd.to_numeric(values, errors="coerce"), dtype=float)
    mask = np.isfinite(x) & np.isfinite(y) & np.isfinite(values)
    elevation = None
    if z is not None:
        elevation = np.asarray(pd.to_numeric(z, errors="coerce"), dtype=float)
        mask = mask & np.isfinite(elevation)
        elevation = elevation[mask]
    if int(mask.sum()) < 8:
        raise ValueError("Need at least 8 complete sample locations.")
    return x[mask], y[mask], values[mask], elevation


def sample_pairs(x, y, values, elevation=None, weights=None, max_pairs: int = 80000, seed: int = 42):
    """Sample unique pairs without building a full distance matrix."""
    n = len(values)
    total = n * (n - 1) // 2
    rng = np.random.default_rng(seed)
    if total <= max_pairs:
        left, right = np.triu_indices(n, k=1)
    else:
        left = rng.integers(0, n, size=max_pairs * 2)
        right = rng.integers(0, n, size=max_pairs * 2)
        swap = left > right
        left[swap], right[swap] = right[swap], left[swap]
        keep = left < right
        left, right = left[keep][:max_pairs], right[keep][:max_pairs]
    dx = x[right] - x[left]
    dy = y[right] - y[left]
    distance = np.hypot(dx, dy)
    if elevation is not None:
        distance = np.hypot(distance, elevation[right] - elevation[left])
    gamma = 0.5 * (values[left] - values[right]) ** 2
    azimuth = np.degrees(np.arctan2(dx, dy)) % 180.0
    if weights is None:
        pair_weight = np.ones(len(left), dtype=float)
    else:
        pair_weight = np.asarray(weights, dtype=float)[left] * np.asarray(weights, dtype=float)[right]
    return distance, gamma, azimuth, pair_weight


def _bin_variogram(distance, gamma, n_lags: int, max_distance: float | None = None, pair_weight=None):
    finite = np.isfinite(distance) & np.isfinite(gamma) & (distance > 0)
    distance = distance[finite]
    gamma = gamma[finite]
    if pair_weight is None:
        pair_weight = np.ones(len(distance), dtype=float)
    else:
        pair_weight = np.asarray(pair_weight, dtype=float)[finite]
    if len(distance) < 10:
        return np.array([]), np.array([]), np.array([])
    if max_distance is None:
        max_distance = float(np.quantile(distance, 0.6))
    keep = distance <= max_distance
    distance = distance[keep]
    gamma = gamma[keep]
    pair_weight = pair_weight[keep]
    edges = np.linspace(0, max_distance, n_lags + 1)
    centers, semis, counts = [], [], []
    for i in range(n_lags):
        in_bin = (distance > edges[i]) & (distance <= edges[i + 1])
        count = int(in_bin.sum())
        if count < 5:
            continue
        centers.append(float(np.average(distance[in_bin], weights=pair_weight[in_bin])))
        semis.append(float(np.average(gamma[in_bin], weights=pair_weight[in_bin])))
        counts.append(count)
    return np.asarray(centers), np.asarray(semis), np.asarray(counts, dtype=float)


def experimental_variogram(x, y, values, n_lags: int = 15, elevation=None, azimuth=None, tolerance=22.5):
    from ui.study_metrics import cell_weights

    x, y, values, elevation = _clean_locations(x, y, values, elevation)
    sample_weight = cell_weights(x, y)
    distance, gamma, pair_azimuth, pair_weight = sample_pairs(x, y, values, elevation, sample_weight)
    max_distance = float(np.quantile(distance[distance > 0], 0.6)) if np.any(distance > 0) else None
    if azimuth is None:
        chosen = np.ones(len(distance), dtype=bool)
    else:
        delta = np.abs(((pair_azimuth - azimuth + 90) % 180) - 90)
        chosen = delta <= tolerance
    h, semi, counts = _bin_variogram(distance[chosen], gamma[chosen], n_lags, max_distance, pair_weight[chosen])
    return h, semi, counts, x, y, values


def experimental_range(h, gamma) -> float:
    """Distance where the variogram reaches 80% of its plateau, ignoring a high first lag."""
    if len(h) == 0:
        return float("nan")
    plateau = float(np.median(gamma[-3:])) if len(gamma) >= 3 else float(np.max(gamma))
    if plateau <= 0:
        return float(h[-1])
    start = 1 if len(h) > 4 else 0
    if float(gamma[0]) >= 0.7 * plateau:
        return float(h[-1])
    above = np.where(gamma[start:] >= 0.8 * plateau)[0]
    if len(above) == 0:
        return float(h[-1])
    return float(h[int(start + above[0])])


def anisotropy_from_directions(directions: list[dict]) -> dict | None:
    """Major axis is the longest well-sampled range. The ratio is capped at 4."""
    usable = [row for row in directions if row.get("Experimental range") and int(row.get("Pairs") or 0) >= 25]
    if len(usable) < 2:
        return None
    major = max(usable, key=lambda row: row["Experimental range"])
    minor = min(usable, key=lambda row: row["Experimental range"])
    minor_range = float(minor["Experimental range"])
    major_range = float(major["Experimental range"])
    if minor_range <= 0 or major_range < 1.5 * minor_range:
        return None
    raw_ratio = major_range / minor_range
    azimuth = dict(DIRECTIONS).get(major["Direction"], 0.0)
    return {
        "azimuth": float(azimuth),
        "major": major_range,
        "minor": minor_range,
        "ratio": float(min(raw_ratio, 4.0)),
        "capped": raw_ratio > 4.0,
        "major_name": major["Direction"],
        "minor_name": minor["Direction"],
    }


def to_isotropic(x, y, azimuth_deg: float, ratio: float):
    """Stretch the short axis so Euclidean distance matches the major range."""
    theta = np.radians(azimuth_deg)
    east = np.asarray(x, dtype=float)
    north = np.asarray(y, dtype=float)
    along = east * np.sin(theta) + north * np.cos(theta)
    across = (east * np.cos(theta) - north * np.sin(theta)) * ratio
    return along, across


def normal_scores(values: np.ndarray) -> np.ndarray:
    from scipy.stats import norm, rankdata

    ranks = rankdata(values, method="average")
    probability = np.clip((ranks - 0.5) / len(values), 1e-6, 1 - 1e-6)
    return norm.ppf(probability)


def back_transform(estimates, original, scores) -> np.ndarray:
    """Map normal-score estimates back through the empirical grade distribution."""
    estimates = np.asarray(estimates, dtype=float)
    order = np.argsort(scores)
    source = np.asarray(scores, dtype=float)[order]
    target = np.asarray(original, dtype=float)[order]
    source, unique_at = np.unique(source, return_index=True)
    target = target[unique_at]
    transformed = np.interp(estimates, source, target, left=target[0], right=target[-1])
    transformed[~np.isfinite(estimates)] = np.nan
    return transformed


def moment_variogram(h, gamma, model_type: str, values) -> dict:
    variance = float(np.var(values)) if len(values) else 1.0
    nugget = float(gamma[0]) if len(gamma) else 0.0
    sill = float(max(variance, np.max(gamma) if len(gamma) else variance, nugget + 1e-6))
    fitted_range = experimental_range(h, gamma)
    if not np.isfinite(fitted_range) or fitted_range <= 0:
        fitted_range = float(np.max(h)) if len(h) else 1.0
    return {"type": model_type, "nugget": min(nugget, sill * 0.95), "sill": sill, "range": float(fitted_range)}


def swath_table(sample_coord, sample_value, grid_coord, grid_value, n_bins: int = 8) -> list[dict]:
    sample_coord = np.asarray(sample_coord, dtype=float)
    sample_value = np.asarray(sample_value, dtype=float)
    grid_coord = np.asarray(grid_coord, dtype=float).ravel()
    grid_value = np.asarray(grid_value, dtype=float).ravel()
    ok_s = np.isfinite(sample_coord) & np.isfinite(sample_value)
    ok_g = np.isfinite(grid_coord) & np.isfinite(grid_value)
    if int(ok_s.sum()) < 4 or int(ok_g.sum()) < 4:
        return []
    low = float(min(sample_coord[ok_s].min(), grid_coord[ok_g].min()))
    high = float(max(sample_coord[ok_s].max(), grid_coord[ok_g].max()))
    if high <= low:
        return []
    edges = np.linspace(low, high, n_bins + 1)
    rows = []
    for i in range(n_bins):
        in_sample = ok_s & (sample_coord >= edges[i]) & (sample_coord < edges[i + 1] if i < n_bins - 1 else sample_coord <= edges[i + 1])
        in_grid = ok_g & (grid_coord >= edges[i]) & (grid_coord < edges[i + 1] if i < n_bins - 1 else grid_coord <= edges[i + 1])
        if int(in_sample.sum()) < 1 or int(in_grid.sum()) < 1:
            continue
        rows.append({
            "Center": round(float((edges[i] + edges[i + 1]) / 2), 2),
            "Samples": round(float(np.mean(sample_value[in_sample])), 4),
            "Estimate": round(float(np.mean(grid_value[in_grid])), 4),
            "Sample count": int(in_sample.sum()),
            "Gap": round(float(np.mean(grid_value[in_grid]) - np.mean(sample_value[in_sample])), 4),
        })
    return rows


def block_means(xx, yy, estimate, variance, block_x: float, block_y: float) -> pd.DataFrame:
    """Average the point grid inside mining blocks. This is a discretized block estimate."""
    x = np.asarray(xx, dtype=float)
    y = np.asarray(yy, dtype=float)
    est = np.asarray(estimate, dtype=float)
    var = np.asarray(variance, dtype=float)
    origin_x, origin_y = float(np.nanmin(x)), float(np.nanmin(y))
    ix = np.floor((x - origin_x) / block_x).astype(int)
    iy = np.floor((y - origin_y) / block_y).astype(int)
    frame = pd.DataFrame({
        "ix": ix.ravel(), "iy": iy.ravel(),
        "x": x.ravel(), "y": y.ravel(),
        "estimate": est.ravel(), "variance": var.ravel(),
    }).dropna(subset=["estimate"])
    if frame.empty:
        return pd.DataFrame(columns=["Block easting", "Block northing", "Estimate", "Variance", "Points"])
    grouped = frame.groupby(["ix", "iy"], as_index=False).agg(
        **{
            "Block easting": ("x", "mean"),
            "Block northing": ("y", "mean"),
            "Estimate": ("estimate", "mean"),
            "Variance": ("variance", "mean"),
            "Points": ("estimate", "size"),
        }
    )
    return grouped.drop(columns=["ix", "iy"])


def mask_other_domains(xx, yy, sample_x, sample_y, sample_domain, selected, estimate, variance):
    """Blank grid nodes whose nearest sample belongs to another domain."""
    from scipy.spatial import cKDTree

    estimate = np.array(estimate, dtype=float, copy=True)
    variance = np.array(variance, dtype=float, copy=True)
    labels = pd.Series(sample_domain).astype(str).to_numpy()
    tree = cKDTree(np.column_stack([sample_x, sample_y]))
    nodes = np.column_stack([np.asarray(xx, dtype=float).ravel(), np.asarray(yy, dtype=float).ravel()])
    _, nearest = tree.query(nodes, k=1)
    outside = labels[nearest] != str(selected)
    estimate.ravel()[outside] = np.nan
    variance.ravel()[outside] = np.nan
    return estimate, variance


def compare_models(h, gamma, n_pairs) -> pd.DataFrame:
    from geostrata_variogram_fitting import fit_variogram

    rows = []
    for model in ("Spherical", "Exponential", "Gaussian"):
        try:
            fit = fit_variogram(h, gamma, n_pairs, model, method="WLS")
            sill = float(fit.get("sill", np.nan))
            nugget = float(fit.get("nugget", np.nan))
            rows.append({
                "Model": model,
                "Nugget": round(nugget, 4),
                "Sill": round(sill, 4),
                "Range": round(float(fit.get("range", np.nan)), 4),
                "RMSE": round(float(fit.get("rmse", np.nan)), 4),
                "Nugget / Sill": round(nugget / sill, 3) if sill else np.nan,
                "_fit": fit,
            })
        except Exception as exc:
            rows.append({
                "Model": model,
                "Nugget": np.nan,
                "Sill": np.nan,
                "Range": np.nan,
                "RMSE": np.nan,
                "Nugget / Sill": np.nan,
                "_fit": None,
                "Note": str(exc),
            })
    return pd.DataFrame(rows).sort_values("RMSE", na_position="last")


def _variogram_dict(name: str, fit: dict) -> dict:
    return {
        "type": name,
        "nugget": float(fit["nugget"]),
        "sill": float(fit["sill"]),
        "range": float(fit["range"]),
    }


def subsample_for_kriging(x, y, values, limit: int = 3000, seed: int = 42):
    """Keep every sample up to a few thousand; larger sets use a seeded subset."""
    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    values = np.asarray(values, dtype=float).ravel()
    n = int(len(values))
    if n <= limit:
        return x, y, values, n
    take = np.random.default_rng(seed).choice(n, size=int(limit), replace=False)
    return x[take], y[take], values[take], n


def krige_points(
    x, y, values, targets, variogram,
    n_neighbors: int = 24,
    exclude_self: bool = False,
    anisotropy=None,
    progress=None,
    within_range: bool = True,
    kind: str = "ordinary",
    mean_value=None,
):
    """Local ordinary or simple kriging. Each node uses a small neighbor set, not an n by n matrix."""
    from scipy.spatial import cKDTree

    if kind == "simple":
        from geostrata_professional_kriging import simple_kriging as solve_node
    else:
        from geostrata_professional_kriging import ordinary_kriging as solve_node

    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    values = np.asarray(values, dtype=float).ravel()
    n_neighbors = int(min(max(int(n_neighbors), 4), 24))
    targets = np.asarray(targets, dtype=float)
    if anisotropy and anisotropy.get("ratio", 1) >= 1.5:
        x, y = to_isotropic(x, y, anisotropy["azimuth"], anisotropy["ratio"])
        transformed_x, transformed_y = to_isotropic(targets[:, 0], targets[:, 1], anisotropy["azimuth"], anisotropy["ratio"])
        targets = np.column_stack([transformed_x, transformed_y])
    coords_xy = np.column_stack([x, y])
    tree = cKDTree(coords_xy)
    k = min(n_neighbors + (1 if exclude_self else 0), len(values))
    predictions = np.full(len(targets), np.nan)
    variances = np.full(len(targets), np.nan)
    first_error = None
    known_mean = float(np.mean(values) if mean_value is None else mean_value)
    report_every = max(len(targets) // 25, 1)
    for i, point in enumerate(np.asarray(targets, dtype=float)):
        try:
            distances, neighbors = tree.query(point, k=k)
            distances = np.atleast_1d(np.asarray(distances, dtype=float))
            neighbors = np.atleast_1d(neighbors)
            if exclude_self and len(neighbors) > 1:
                distances = distances[1:]
                neighbors = neighbors[1:]
            if within_range:
                search = float(variogram.get("range") or 0) * 1.5
                if search > 0:
                    neighbors = neighbors[distances <= search]
            if len(neighbors) < 4:
                continue
            local = {"x": x[neighbors], "y": y[neighbors]}
            target = (float(point[0]), float(point[1]))
            if kind == "simple":
                prediction, variance, _, _ = solve_node(local, values[neighbors], target, variogram, known_mean)
            else:
                prediction, variance, _, _ = solve_node(local, values[neighbors], target, variogram)
            predictions[i] = float(prediction)
            variances[i] = float(variance)
        except Exception as exc:
            if first_error is None:
                first_error = exc
        if progress is not None and (i % report_every == 0 or i + 1 == len(targets)):
            try:
                progress(i + 1, len(targets))
            except Exception:
                progress = None
    return predictions, variances, first_error


def kriging_grid(
    x, y, values, variogram,
    nx: int = 22,
    ny: int = 22,
    n_neighbors: int = 24,
    anisotropy=None,
    progress=None,
    within_range: bool = True,
    kind: str = "ordinary",
    mean_value=None,
):
    nx = int(max(nx, 2))
    ny = int(max(ny, 2))
    xmin, xmax = np.quantile(x, [0.02, 0.98])
    ymin, ymax = np.quantile(y, [0.02, 0.98])
    gx = np.linspace(float(xmin), float(xmax), nx)
    gy = np.linspace(float(ymin), float(ymax), ny)
    xx, yy = np.meshgrid(gx, gy)
    targets = np.column_stack([xx.ravel(), yy.ravel()])
    predictions, variances, error = krige_points(
        x, y, values, targets, variogram, n_neighbors,
        exclude_self=False, anisotropy=anisotropy, progress=progress,
        within_range=within_range, kind=kind, mean_value=mean_value,
    )
    return xx, yy, predictions.reshape(xx.shape), variances.reshape(xx.shape), error


def cross_validate(x, y, values, variogram, n_checks: int = 30, n_neighbors: int = 24, seed: int = 42, anisotropy=None):
    n = len(values)
    take = np.arange(n) if n <= n_checks else np.random.default_rng(seed).choice(n, size=n_checks, replace=False)
    predictions, _, error = krige_points(
        x, y, values,
        np.column_stack([x[take], y[take]]),
        variogram,
        n_neighbors,
        exclude_self=True,
        anisotropy=anisotropy,
    )
    actual = values[take]
    ok = np.isfinite(predictions)
    if int(ok.sum()) < 4:
        return {
            "n": int(ok.sum()), "rmse": None, "mae": None, "bias": None, "correlation": None, "error": error,
            "actual": [], "predicted": [], "positions": [],
        }
    residual = predictions[ok] - actual[ok]
    correlation = float(np.corrcoef(actual[ok], predictions[ok])[0, 1]) if np.std(actual[ok]) > 0 else float("nan")
    return {
        "n": int(ok.sum()),
        "rmse": float(np.sqrt(np.mean(residual ** 2))),
        "mae": float(np.mean(np.abs(residual))),
        "bias": float(np.mean(residual)),
        "correlation": correlation,
        "error": error,
        "actual": actual[ok].tolist(),
        "predicted": predictions[ok].tolist(),
        "positions": take[ok].astype(int).tolist(),
    }


def collapse_duplicates(samples: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Average grades that share a coordinate so one location is not kriged twice."""
    work = samples.copy()
    work["_key"] = list(zip(np.round(work["x"].to_numpy(dtype=float), 4), np.round(work["y"].to_numpy(dtype=float), 4)))
    extra = int(work["_key"].duplicated().sum())
    if extra == 0:
        return samples, 0
    rows, indexes = [], []
    for _, group in work.groupby("_key", sort=False):
        row = {"x": float(group["x"].mean()), "y": float(group["y"].mean()), "v": float(group["v"].mean())}
        if "z" in group.columns:
            row["z"] = float(group["z"].mean())
        rows.append(row)
        indexes.append(group.index[0])
    return pd.DataFrame(rows, index=indexes), extra


def grade_to_score(cutoff: float, original, scores) -> float:
    order = np.argsort(np.asarray(original, dtype=float))
    source = np.asarray(original, dtype=float)[order]
    target = np.asarray(scores, dtype=float)[order]
    source, at = np.unique(source, return_index=True)
    return float(np.interp(cutoff, source, target[at]))


def exceedance_probability(mean, variance, cutoff: float) -> np.ndarray:
    from scipy.stats import norm

    mean = np.asarray(mean, dtype=float)
    deviation = np.sqrt(np.clip(np.asarray(variance, dtype=float), 0, None))
    probability = np.full(mean.shape, np.nan)
    known = np.isfinite(mean) & (deviation > 0)
    probability[known] = 1.0 - norm.cdf((cutoff - mean[known]) / deviation[known])
    certain = np.isfinite(mean) & (deviation == 0)
    probability[certain] = np.where(mean[certain] >= cutoff, 1.0, 0.0)
    return probability


def grade_variance_from_scores(score_mean, score_variance, original, scores) -> np.ndarray:
    """Delta-method grade variance from the slope of the back-transform."""
    step = 0.05
    high = back_transform(np.asarray(score_mean, dtype=float) + step, original, scores)
    low = back_transform(np.asarray(score_mean, dtype=float) - step, original, scores)
    slope = (high - low) / (2 * step)
    return np.clip(slope ** 2 * np.asarray(score_variance, dtype=float), 0, None)


def support_tonnage(values, area: float, thickness: float, density: float, cutoffs) -> list[dict]:
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    rows = []
    for cutoff in cutoffs:
        above = values[values >= cutoff]
        tonnes = float(len(above) * area * thickness * density)
        contained = float(np.sum(above) * area * thickness * density) if len(above) else 0.0
        rows.append({
            "Cutoff": round(float(cutoff), 4),
            "Cells": int(len(above)),
            "Tonnes": round(tonnes, 1),
            "Grade": None if tonnes <= 0 else round(contained / tonnes, 4),
            "Contained metal": round(contained, 1),
        })
    return rows


def _score_pair(actual, predicted) -> tuple[float | None, float | None, float | None]:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    ok = np.isfinite(actual) & np.isfinite(predicted)
    if int(ok.sum()) < 4:
        return None, None, None
    residual = predicted[ok] - actual[ok]
    rmse = float(np.sqrt(np.mean(residual ** 2)))
    correlation = float(np.corrcoef(actual[ok], predicted[ok])[0, 1]) if np.std(actual[ok]) > 0 else float("nan")
    return rmse, correlation, float(np.mean(residual))


def run_estimation(
    samples: pd.DataFrame,
    n_lags: int = 15,
    normal_score: bool = True,
    block_x: float = 0,
    block_y: float = 0,
    domain_frame: pd.DataFrame | None = None,
    selected_domain: str | None = None,
    ml_prediction: pd.Series | None = None,
    cutoff: float | None = None,
    density: float = 2.7,
    thickness: float = 1.0,
) -> dict:
    """Fit, krige with geometric anisotropy, and score the estimate in original units."""
    samples, n_duplicates = collapse_duplicates(samples)
    sx = samples["x"].to_numpy(dtype=float)
    sy = samples["y"].to_numpy(dtype=float)
    sv = samples["v"].to_numpy(dtype=float)
    skew = float(pd.Series(sv).skew()) if len(sv) > 3 else 0.0
    use_scores = bool(normal_score and abs(skew) >= 1.0)
    scores = normal_scores(sv) if use_scores else sv
    elevation = samples["z"].to_numpy(dtype=float) if "z" in samples.columns else None
    # Each lag needs several pairs. A short table with the default lag count
    # can leave fewer than four occupied lags, so step the lag count down
    # until the experimental variogram has enough points to fit.
    lags_used = max(int(n_lags), 4)
    h, gamma, counts, *_rest = experimental_variogram(sx, sy, scores, n_lags=lags_used, elevation=elevation)
    while len(h) < 4 and lags_used > 4:
        lags_used -= 1
        h, gamma, counts, *_rest = experimental_variogram(sx, sy, scores, n_lags=lags_used, elevation=elevation)
    if len(h) < 4:
        raise ValueError("Not enough sample pairs to fit a variogram. Check coordinates and the variable.")
    table = compare_models(h, gamma, counts)
    best = table.dropna(subset=["RMSE"]).head(1)
    if best.empty or best.iloc[0]["_fit"] is None:
        raise ValueError("None of the models could be fitted to this sample.")
    winner = best.iloc[0]
    model = _variogram_dict(str(winner["Model"]), winner["_fit"])
    directions = []
    for name, azimuth in DIRECTIONS:
        dh, dg, dc, *_ignored = experimental_variogram(sx, sy, scores, n_lags=lags_used, elevation=elevation, azimuth=azimuth)
        directions.append({
            "Direction": name,
            "Experimental range": None if len(dh) == 0 else round(experimental_range(dh, dg), 2),
            "Lags": int(len(dh)),
            "Pairs": int(dc.sum()) if len(dc) else 0,
            "h": dh.tolist(),
            "gamma": dg.tolist(),
        })
    anisotropy = anisotropy_from_directions(directions)
    krige_model = dict(model)
    if anisotropy:
        krige_model["range"] = anisotropy["major"]
    xx, yy, estimate, variance, grid_error = kriging_grid(sx, sy, scores, krige_model, anisotropy=anisotropy)
    cv = cross_validate(sx, sy, scores, krige_model, anisotropy=anisotropy)
    grade_cutoffs = np.unique(np.round(np.quantile(sv, [0.2, 0.4, 0.5, 0.6, 0.8]), 4))
    chosen_cutoff = float(np.median(sv) if cutoff is None or cutoff <= 0 else cutoff)
    if chosen_cutoff not in grade_cutoffs:
        grade_cutoffs = np.sort(np.append(grade_cutoffs, chosen_cutoff))
    probability_cutoff = grade_to_score(chosen_cutoff, sv, scores) if use_scores else chosen_cutoff
    probability = exceedance_probability(estimate, variance, probability_cutoff)
    if use_scores:
        variance = grade_variance_from_scores(estimate, variance, sv, scores)
        estimate = back_transform(estimate, sv, scores)
        if cv.get("predicted"):
            cv["predicted"] = back_transform(np.asarray(cv["predicted"]), sv, scores).tolist()
            cv["actual"] = sv[np.asarray(cv["positions"], dtype=int)].tolist()
            cv["rmse"], cv["correlation"], cv["bias"] = _score_pair(cv["actual"], cv["predicted"])
    if selected_domain and domain_frame is not None and not domain_frame.empty:
        estimate, variance = mask_other_domains(
            xx, yy,
            domain_frame["x"].to_numpy(dtype=float),
            domain_frame["y"].to_numpy(dtype=float),
            domain_frame["domain"],
            selected_domain,
            estimate,
            variance,
        )
        probability, _ignored_probability_variance = mask_other_domains(
            xx, yy,
            domain_frame["x"].to_numpy(dtype=float),
            domain_frame["y"].to_numpy(dtype=float),
            domain_frame["domain"],
            selected_domain,
            probability,
            probability,
        )
    swaths = {
        "Easting": swath_table(sx, sv, xx, estimate),
        "Northing": swath_table(sy, sv, yy, estimate),
    }
    blocks = None
    if block_x > 0 and block_y > 0:
        blocks = block_means(xx, yy, estimate, variance, block_x, block_y)
    if blocks is not None and not blocks.empty:
        support_values = blocks["Estimate"].to_numpy(dtype=float)
        support_area = float(block_x * block_y)
    else:
        support_values = estimate
        x_step = np.diff(np.unique(np.round(xx[0], 6)))
        y_step = np.diff(np.unique(np.round(yy[:, 0], 6)))
        support_area = float(abs(np.median(x_step) * np.median(y_step))) if len(x_step) and len(y_step) else 1.0
    tonnage = support_tonnage(support_values, support_area, max(thickness, 0.0), max(density, 0.0), grade_cutoffs)

    rk = None
    if ml_prediction is not None:
        aligned = ml_prediction.reindex(samples.index)
        residual = pd.Series(sv, index=samples.index) - aligned
        usable = residual.notna()
        if int(usable.sum()) >= 8:
            rx = sx[usable.to_numpy()]
            ry = sy[usable.to_numpy()]
            rv = residual[usable].to_numpy(dtype=float)
            rh, rg, rc, *_ = experimental_variogram(rx, ry, rv, n_lags=n_lags)
            if len(rh) >= 4:
                residual_model = moment_variogram(rh, rg, model["type"], rv)
                if anisotropy:
                    residual_model["range"] = anisotropy["major"]
                rxx, ryy, residual_grid, _, residual_error = kriging_grid(rx, ry, rv, residual_model, anisotropy=anisotropy)
                residual_cv = cross_validate(rx, ry, rv, residual_model, anisotropy=anisotropy)
                positions = np.asarray(residual_cv.get("positions") or [], dtype=int)
                if len(positions):
                    grade_actual = sv[usable.to_numpy()][positions]
                    grade_ml = aligned[usable].to_numpy(dtype=float)[positions]
                    grade_rk = grade_ml + np.asarray(residual_cv["predicted"], dtype=float)
                    rk_rmse, rk_corr, _rk_bias = _score_pair(grade_actual, grade_rk)
                    ml_rmse, _ml_corr, _ml_bias = _score_pair(grade_actual, grade_ml)
                else:
                    grade_actual, grade_rk, rk_rmse, rk_corr, ml_rmse = [], [], None, None, None
                rk = {
                    "grid_x": rxx.tolist(),
                    "grid_y": ryy.tolist(),
                    "residual": np.where(np.isfinite(residual_grid), residual_grid, None).tolist(),
                    "rmse": rk_rmse,
                    "correlation": rk_corr,
                    "ml_rmse": ml_rmse,
                    "actual": np.asarray(grade_actual, dtype=float).tolist() if len(positions) else [],
                    "predicted": np.asarray(grade_rk, dtype=float).tolist() if len(positions) else [],
                    "error": None if residual_error is None else str(residual_error),
                }
    return {
        "table": table.drop(columns=[c for c in table.columns if str(c).startswith("_") or c == "Note"], errors="ignore"),
        "winner": winner,
        "model": model,
        "krige_model": krige_model,
        "directions": directions,
        "anisotropy": anisotropy,
        "h": h, "gamma": gamma, "counts": counts,
        "xx": xx, "yy": yy, "estimate": estimate, "variance": variance,
        "grid_error": grid_error,
        "cv": cv,
        "swaths": swaths,
        "blocks": blocks,
        "rk": rk,
        "normal_scores": use_scores,
        "skew": skew,
        "n_samples": int(len(sv)),
        "n_duplicates": n_duplicates,
        "lags_used": int(lags_used),
        "lags_requested": int(n_lags),
        "cutoff": chosen_cutoff,
        "probability": probability,
        "tonnage": tonnage,
        "sample_x": sx, "sample_y": sy, "sample_v": sv,
    }


def render_geostat_workbench(df: pd.DataFrame | None) -> None:
    import streamlit as st

    st.header("Geostatistics")
    st.caption(
        "Directional ranges set the search ellipse. The map is checked with cross-validation and swath plots, and a machine-learning residual is kriged when that model has been trained."
    )
    if df is None or df.empty:
        st.warning("Upload sample coordinates and a grade or response column first.")
        return
    numeric = df.select_dtypes(include="number").columns.tolist()
    if len(numeric) < 3:
        st.info("Need two coordinate columns and one numeric variable.")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        x_col = st.selectbox("Easting / X", numeric, index=0, key="geo_x")
    with c2:
        y_col = st.selectbox("Northing / Y", [c for c in numeric if c != x_col], index=0, key="geo_y")
    with c3:
        value_col = st.selectbox("Variable", [c for c in numeric if c not in (x_col, y_col)], index=0, key="geo_z")
    with c4:
        elev_options = ["None"] + [c for c in numeric if c not in (x_col, y_col, value_col)]
        elev_col = st.selectbox("Elevation (optional)", elev_options, key="geo_elev")

    domain_cols = [c for c in df.columns if "domain" in str(c).lower()]
    domain_col = domain_cols[0] if domain_cols else None
    opt1, opt2, opt3 = st.columns(3)
    with opt1:
        n_lags = st.slider("Number of lags", 8, 25, 15, key="geo_lags")
    with opt2:
        use_normal = st.checkbox("Normal-score a skewed grade", value=True, key="geo_normal", help="Applied when skewness is beyond 1. The estimate is transformed back to the original grade.")
    with opt3:
        domain_choice = "All domains"
        if domain_col:
            labels = ["All domains"] + sorted(df[domain_col].dropna().astype(str).unique().tolist())
            domain_choice = st.selectbox("Domain boundary", labels, key="geo_domain")
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        block_x = st.number_input("Block width (0 = points)", min_value=0.0, value=0.0, key="geo_block_x")
    with b2:
        block_y = st.number_input("Block height (0 = points)", min_value=0.0, value=0.0, key="geo_block_y")
    with b3:
        cutoff = st.number_input("Cutoff (0 = median)", min_value=0.0, value=0.0, key="geo_cutoff")
    with b4:
        density = st.number_input("Density (t/m³)", min_value=0.1, value=2.7, key="geo_density")
    thickness = st.number_input("Thickness (m)", min_value=0.1, value=1.0, key="geo_thickness", help="Used with the cell or block area to turn the estimate into tonnes.")

    if st.button("Fit variogram and krige", type="primary", key="geo_fit"):
        work = pd.DataFrame({
            "x": pd.to_numeric(df[x_col], errors="coerce"),
            "y": pd.to_numeric(df[y_col], errors="coerce"),
            "v": pd.to_numeric(df[value_col], errors="coerce"),
        }, index=df.index)
        if elev_col != "None":
            work["z"] = pd.to_numeric(df[elev_col], errors="coerce")
        domain_frame = None
        if domain_col:
            domain_frame = pd.DataFrame({
                "x": work["x"], "y": work["y"], "domain": df[domain_col].astype(str),
            }).dropna(subset=["x", "y"])
            if domain_choice != "All domains":
                work = work.loc[df[domain_col].astype(str) == domain_choice]
        work = work.dropna()
        if len(work) > 2500:
            work = work.sample(2500, random_state=42)
        ml_fit = st.session_state.get("ml_point_fit") or {}
        ml_series = None
        if ml_fit.get("target") == value_col and ml_fit.get("y_pred"):
            ml_series = pd.Series(ml_fit["y_pred"], index=ml_fit.get("index"))
        try:
            with st.spinner("Fitting the variogram, kriging the ellipse, and checking the estimate..."):
                fitted = run_estimation(
                    work, n_lags=n_lags, normal_score=use_normal,
                    block_x=float(block_x), block_y=float(block_y),
                    domain_frame=domain_frame,
                    selected_domain=None if domain_choice == "All domains" else domain_choice,
                    ml_prediction=ml_series,
                    cutoff=float(cutoff),
                    density=float(density),
                    thickness=float(thickness),
                )
        except Exception as exc:
            st.error(str(exc))
            return
        anisotropy = fitted["anisotropy"]
        model = fitted["krige_model"]
        direction_note = ", ".join(
            f"{row['Direction']} {row['Experimental range']}"
            for row in fitted["directions"] if row["Experimental range"] is not None
        )
        rk = fitted["rk"] or {}
        study = {
            "variable": value_col,
            "x_col": x_col,
            "y_col": y_col,
            "model": model["type"],
            "nugget": round(float(model["nugget"]), 4),
            "sill": round(float(model["sill"]), 4),
            "range": round(float(model["range"]), 4),
            "fit_rmse": float(fitted["winner"]["RMSE"]),
            "nugget_ratio": None if pd.isna(fitted["winner"]["Nugget / Sill"]) else float(fitted["winner"]["Nugget / Sill"]),
            "cv_rmse": fitted["cv"].get("rmse"),
            "cv_bias": fitted["cv"].get("bias"),
            "cv_correlation": fitted["cv"].get("correlation"),
            "cv_n": fitted["cv"].get("n"),
            "anisotropic": anisotropy is not None,
            "direction_note": direction_note,
            "major_direction": None if anisotropy is None else anisotropy["major_name"],
            "anisotropy_capped": bool(anisotropy and anisotropy.get("capped")),
            "major_range": None if anisotropy is None else round(anisotropy["major"], 2),
            "minor_direction": None if anisotropy is None else anisotropy["minor_name"],
            "minor_range": None if anisotropy is None else round(anisotropy["minor"], 2),
            "normal_scores": fitted["normal_scores"],
            "rk_rmse": rk.get("rmse"),
            "ml_rmse": rk.get("ml_rmse"),
            "domain": domain_choice,
            "n_samples": fitted["n_samples"],
            "lags_used": fitted.get("lags_used"),
            "lags_requested": fitted.get("lags_requested"),
        }
        estimate = fitted["estimate"]
        variance = fitted["variance"]
        st.session_state.geo_study = study
        st.session_state.geo_result = {
            "study": study,
            "table": fitted["table"],
            "h": fitted["h"].tolist(),
            "gamma": fitted["gamma"].tolist(),
            "counts": fitted["counts"].tolist(),
            "directions": fitted["directions"],
            "grid": {
                "x": fitted["xx"].tolist(),
                "y": fitted["yy"].tolist(),
                "estimate": np.where(np.isfinite(estimate), estimate, None).tolist(),
                "variance": np.where(np.isfinite(variance), variance, None).tolist(),
            },
            "grid_error": None if fitted["grid_error"] is None else str(fitted["grid_error"]),
            "cv": {
                "actual": fitted["cv"].get("actual") or [],
                "predicted": fitted["cv"].get("predicted") or [],
                "error": None if fitted["cv"].get("error") is None else str(fitted["cv"].get("error")),
            },
            "swaths": fitted["swaths"],
            "blocks": None if fitted["blocks"] is None else fitted["blocks"].to_dict("records"),
            "rk": rk or None,
            "normal_scores": fitted["normal_scores"],
            "skew": fitted["skew"],
            "duplicates": fitted["n_duplicates"],
            "cutoff": fitted["cutoff"],
            "probability": np.where(np.isfinite(fitted["probability"]), fitted["probability"], None).tolist(),
            "tonnage": fitted["tonnage"],
        }
        geo_state = dict(st.session_state.get("geostrata_data") or {})
        geo_state["variogram_model"] = model
        geo_state["variable_name"] = value_col
        st.session_state.geostrata_data = geo_state

    result = st.session_state.get("geo_result")
    if not result:
        st.info("Choose X, Y, and the variable, then fit the model. The fitted variogram is reused for the map and the cross-validation.")
        return

    study = result["study"]
    st.subheader("Model comparison")
    st.dataframe(result["table"], use_container_width=True, hide_index=True)
    st.success(
        f"Best model: **{study['model']}** · nugget {study['nugget']} · "
        f"sill {study['sill']} · range {study['range']} · fit RMSE {study['fit_rmse']}"
    )
    if study.get("lags_used") and study.get("lags_requested") and study["lags_used"] != study["lags_requested"]:
        st.caption(
            f"Used {study['lags_used']} lags instead of {study['lags_requested']} so each lag keeps enough sample pairs."
        )
    if study.get("nugget_ratio") is not None and study["nugget_ratio"] > 0.6:
        st.warning("A high nugget-to-sill ratio means short-scale noise dominates. Kriging will stay close to the local mean.")
    elif study.get("nugget_ratio") is not None and study["nugget_ratio"] < 0.2:
        st.info("A low nugget-to-sill ratio means most variance is spatially structured.")

    from geostrata_variogram_fitting import MODEL_FUNCTIONS

    h = np.asarray(result["h"], dtype=float)
    gamma = np.asarray(result["gamma"], dtype=float)
    counts = np.asarray(result["counts"], dtype=float)
    h_line = np.linspace(0, float(np.max(h)), 80)
    model_fn = MODEL_FUNCTIONS.get(study["model"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=h, y=gamma, mode="markers", name="Omnidirectional",
        marker=dict(size=np.clip(counts / max(counts.max(), 1) * 18, 6, 18), color="#0F766E"),
    ))
    palette = ["#0369A1", "#C2410C", "#6D28D9", "#A16207"]
    for color, direction in zip(palette, result["directions"]):
        if direction["h"]:
            fig.add_trace(go.Scatter(
                x=direction["h"], y=direction["gamma"], mode="lines+markers",
                name=direction["Direction"], line=dict(color=color, width=2),
            ))
    if model_fn is not None:
        fig.add_trace(go.Scatter(
            x=h_line,
            y=model_fn(h_line, study["nugget"], study["sill"], study["range"]),
            mode="lines", name=f"{study['model']} fit",
            line=dict(color="#0F172A", width=3),
        ))
    fig.update_layout(
        title=f"Variogram of {study['variable']}",
        xaxis_title="Lag distance",
        yaxis_title="Semivariance",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        height=480,
        legend=dict(orientation="h", y=1.12),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Marker size is the number of pairs in each omnidirectional lag. Colored lines are the four search directions.")

    st.subheader("Directional continuity")
    st.dataframe(
        pd.DataFrame(result["directions"]).drop(columns=["h", "gamma"]),
        use_container_width=True,
        hide_index=True,
    )
    if study.get("anisotropic"):
        st.success(
            f"The search ellipse follows {study.get('major_direction')} at range {study.get('major_range')} "
            f"and {study.get('minor_direction')} at range {study.get('minor_range')}."
        )
        if study.get("anisotropy_capped"):
            st.caption("The ellipse ratio was limited to 4 so a sparse direction cannot stretch the search without limit.")
    else:
        st.info("Directional ranges are similar, so the search is circular at the omnidirectional range.")
    if result.get("normal_scores"):
        st.caption(f"Skewness is {result.get('skew', 0):.2f}, so the variogram was fitted to normal scores and the map was transformed back to grade.")

    grid = result["grid"]
    estimate = np.array(grid["estimate"], dtype=float)
    variance = np.array(grid["variance"], dtype=float)
    left, right = st.columns(2)
    with left:
        est_fig = go.Figure(go.Heatmap(
            x=grid["x"][0], y=[row[0] for row in grid["y"]], z=estimate,
            colorscale="Viridis", colorbar=dict(title=study["variable"]),
        ))
        est_fig.update_layout(title="Ordinary kriging estimate", xaxis_title=study["x_col"], yaxis_title=study["y_col"], height=420)
        st.plotly_chart(est_fig, use_container_width=True)
    with right:
        var_fig = go.Figure(go.Heatmap(
            x=grid["x"][0], y=[row[0] for row in grid["y"]], z=variance,
            colorscale="YlOrRd", colorbar=dict(title="Variance"),
        ))
        var_fig.update_layout(title="Kriging variance", xaxis_title=study["x_col"], yaxis_title=study["y_col"], height=420)
        st.plotly_chart(var_fig, use_container_width=True)
    if result.get("duplicates"):
        st.caption(f"{result['duplicates']} duplicate locations were averaged before kriging.")
    if result.get("probability"):
        probability = np.array(result["probability"], dtype=float)
        prob_fig = go.Figure(go.Heatmap(
            x=grid["x"][0], y=[row[0] for row in grid["y"]], z=probability,
            zmin=0, zmax=1, colorscale="YlGnBu", colorbar=dict(title="Probability"),
        ))
        prob_fig.update_layout(
            title=f"Probability above cutoff {result.get('cutoff')}",
            xaxis_title=study["x_col"], yaxis_title=study["y_col"], height=420,
        )
        st.plotly_chart(prob_fig, use_container_width=True)
        st.caption("The probability uses the kriging mean and variance. After a normal-score transform it is calculated in normal-score units, then the grade map is transformed back.")
    if result.get("tonnage"):
        st.subheader("Grade-tonnage of the estimate")
        st.dataframe(pd.DataFrame(result["tonnage"]), use_container_width=True, hide_index=True)
        st.caption("Tonnes use the estimated cells or blocks, the thickness, and the density. Contained metal is grade times tonnes, in the grade unit you supplied.")
    if result.get("grid_error"):
        st.caption(f"Some grid nodes could not be solved. First message: {result['grid_error']}")
    st.caption("Each grid node uses the nearest samples in the search ellipse. A node whose nearest sample is outside the chosen domain is left blank.")

    if study.get("cv_rmse") is not None:
        st.subheader("Cross-validation of this model")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Left-out samples", study.get("cv_n"))
        m2.metric("RMSE", f"{study['cv_rmse']:.4g}")
        m3.metric("Bias", "n/a" if study.get("cv_bias") is None else f"{study['cv_bias']:.4g}")
        m4.metric("Correlation", "n/a" if study.get("cv_correlation") is None else f"{study['cv_correlation']:.3f}")
        cv_actual = np.asarray((result.get("cv") or {}).get("actual") or [], dtype=float)
        cv_pred = np.asarray((result.get("cv") or {}).get("predicted") or [], dtype=float)
        if len(cv_actual) >= 4 and len(cv_actual) == len(cv_pred):
            cv_fig = go.Figure()
            cv_fig.add_trace(go.Scatter(x=cv_actual, y=cv_pred, mode="markers", name="Left-out", marker=dict(color="#0F766E", size=8)))
            span = [float(np.min(cv_actual)), float(np.max(cv_actual))]
            cv_fig.add_trace(go.Scatter(x=span, y=span, mode="lines", name="1:1", line=dict(color="#C2410C", dash="dash")))
            cv_fig.update_layout(title="Left-out actual vs kriged", xaxis_title=f"Actual {study['variable']}", yaxis_title="Kriged", height=380, paper_bgcolor="#FFFFFF", plot_bgcolor="#F8FAFC")
            st.plotly_chart(cv_fig, use_container_width=True)
        st.caption("Bias is kriged minus actual. A bias away from zero means the estimate is consistently high or low. Each point is a sample estimated from its neighbors.")
    elif (result.get("cv") or {}).get("error"):
        st.warning(f"Cross-validation could not be completed. {result['cv']['error']}")

    swaths = result.get("swaths") or {}
    drawn = [name for name, rows in swaths.items() if rows]
    if drawn:
        st.subheader("Swath check")
        swath_cols = st.columns(len(drawn))
        for column, name in zip(swath_cols, drawn):
            rows = swaths[name]
            with column:
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=[row["Center"] for row in rows], y=[row["Samples"] for row in rows], mode="lines+markers", name="Samples", line=dict(color="#0F766E")))
                fig.add_trace(go.Scatter(x=[row["Center"] for row in rows], y=[row["Estimate"] for row in rows], mode="lines+markers", name="Estimate", line=dict(color="#C2410C")))
                fig.update_layout(title=f"Swath along {name}", xaxis_title=name, yaxis_title=study["variable"], height=340, paper_bgcolor="#FFFFFF", legend=dict(orientation="h", y=1.12))
                st.plotly_chart(fig, use_container_width=True)
        drifted = [
            f"{name} near {row['Center']}"
            for name in drawn
            for row in swaths[name]
            if row.get("Sample count", 0) >= 5 and abs(row.get("Gap", 0)) > 0.15 * max(abs(row["Samples"]), 1e-6)
        ]
        if drifted:
            st.warning("The estimate drifts from the samples in " + ", ".join(drifted[:4]) + ".")
        st.caption("Each swath bin shows the sample average and the estimate. A gap above 15% in a bin with at least five samples means the model is drifting.")

    if result.get("blocks"):
        st.subheader("Block estimate")
        block_frame = pd.DataFrame(result["blocks"])
        st.dataframe(block_frame, use_container_width=True, hide_index=True)
        st.caption("Each block is the average of the point estimates inside it. Use a width and height equal to the mining block when this grade will be turned into tonnes.")

    rk = result.get("rk") or {}
    if rk.get("rmse") is not None:
        st.subheader("Regression kriging")
        k1, k2 = st.columns(2)
        k1.metric("Machine-learning RMSE", f"{rk.get('ml_rmse', float('nan')):.4g}")
        k2.metric("After kriged residual", f"{rk['rmse']:.4g}")
        if rk.get("actual") and rk.get("predicted"):
            rk_fig = go.Figure()
            rk_fig.add_trace(go.Scatter(x=rk["actual"], y=rk["predicted"], mode="markers", name="Corrected", marker=dict(color="#0369A1", size=8)))
            lo = float(np.min(rk["actual"]))
            hi = float(np.max(rk["actual"]))
            rk_fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="1:1", line=dict(color="#C2410C", dash="dash")))
            rk_fig.update_layout(title="Machine-learning prediction plus kriged residual", xaxis_title="Actual", yaxis_title="Corrected prediction", height=380, paper_bgcolor="#FFFFFF")
            st.plotly_chart(rk_fig, use_container_width=True)
        if rk.get("residual"):
            resid_fig = go.Figure(go.Heatmap(
                x=rk["grid_x"][0], y=[row[0] for row in rk["grid_y"]], z=np.array(rk["residual"], dtype=float),
                colorscale="RdBu", reversescale=True, colorbar=dict(title="Residual"),
            ))
            resid_fig.update_layout(title="Kriged machine-learning residual", xaxis_title=study["x_col"], yaxis_title=study["y_col"], height=420)
            st.plotly_chart(resid_fig, use_container_width=True)
        st.caption("The residual is the grade minus the machine-learning prediction. Adding the kriged residual back is the spatial correction. Train Machine Learning on this target first; the page picks up that fit automatically.")

    export = pd.DataFrame({
        study["x_col"]: np.array(grid["x"]).ravel(),
        study["y_col"]: np.array(grid["y"]).ravel(),
        "estimate": estimate.ravel(),
        "kriging_variance": variance.ravel(),
    })
    st.download_button(
        "Download kriging grid",
        export.to_csv(index=False),
        file_name=f"kriging_{study['variable']}.csv",
        mime="text/csv",
        key="geo_grid_download",
    )
