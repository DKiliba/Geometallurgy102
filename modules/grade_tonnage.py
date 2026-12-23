"""Cutoff curves for grade, recovery, or any numeric geometallurgical column."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

NAMED_ANALYSES = ("Grade-tonnage", "Recovery-tonnage")

_GRADE_HINTS = ("grade", "au", "cu", "ag", "fe", "zn", "pb", "ni", "co", "mo", "ppm")
_RECOVERY_HINTS = ("recovery", "recov", "metal_recovery")
_GRIND_HINTS = ("grind", "p80", "p50", "micron")
_SULPHUR_HINTS = ("sulph", "sulf")
_MASS_PULL_HINTS = ("mass_pull", "mass pull")
_TONNAGE_HINTS = ("tonnage", "tonnes", "tons")

_CURVE_COLUMNS = [
    "cutoff",
    "tonnage",
    "tonnage_pct",
    "mean_value",
    "contained",
    "contained_pct",
    "grade",
    "metal",
    "metal_pct",
]


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def _hint_hit(name: str, hints: tuple[str, ...]) -> bool:
    raw = str(name).lower()
    norm = _norm(name)
    for hint in hints:
        token = _norm(hint)
        if not token:
            continue
        if len(token) <= 3:
            if re.search(rf"(^|_){re.escape(token)}(_|$)", norm):
                return True
        elif hint.lower() in raw or token in norm:
            return True
    return False


def guess_column(columns, hints: tuple[str, ...]) -> str | None:
    """First column whose name matches a hint, or None."""
    for column in columns:
        if _hint_hit(column, hints):
            return column
    return None


def infer_parameter_kind(name: str) -> str:
    """Classify a column so the explanation uses the right metallurgical words."""
    if _hint_hit(name, _RECOVERY_HINTS):
        return "recovery"
    if _hint_hit(name, _MASS_PULL_HINTS):
        return "mass_pull"
    if _hint_hit(name, _GRIND_HINTS):
        return "grind"
    if _hint_hit(name, _SULPHUR_HINTS):
        return "sulphur"
    if _hint_hit(name, _GRADE_HINTS):
        return "grade"
    return "parameter"


def analysis_options(columns) -> list[str]:
    """Grade-tonnage, Recovery-tonnage, then every other numeric column."""
    options = list(NAMED_ANALYSES)
    for column in columns:
        if column not in options:
            options.append(str(column))
    return options


def resolve_parameter(analysis: str, column: str | None, columns) -> tuple[str, str]:
    """Return the column to cut off and the language kind for that choice."""
    names = [str(c) for c in columns]
    if analysis == "Grade-tonnage":
        chosen = column or guess_column(names, _GRADE_HINTS) or (names[0] if names else "")
        return chosen, "grade"
    if analysis == "Recovery-tonnage":
        chosen = column or guess_column(names, _RECOVERY_HINTS) or (names[0] if names else "")
        return chosen, "recovery"
    if analysis in names:
        return analysis, infer_parameter_kind(analysis)
    fallback = names[0] if names else str(analysis)
    return fallback, infer_parameter_kind(fallback)


def guess_grade_column(columns) -> str | None:
    return guess_column(columns, _GRADE_HINTS)


def guess_recovery_column(columns) -> str | None:
    return guess_column(columns, _RECOVERY_HINTS)


def guess_tonnage_column(columns, parameter: str | None = None) -> str | None:
    for column in columns:
        if column == parameter:
            continue
        if _hint_hit(column, _TONNAGE_HINTS):
            return column
    return None


def grade_tonnage_curve(
    df: pd.DataFrame,
    grade_col: str,
    tonnage_col: str | None = None,
    cutoffs: np.ndarray | None = None,
) -> pd.DataFrame:
    """
    Build a cutoff curve for any numeric column.

    ``grade_col`` is the parameter being cut off (grade, recovery, grind, and so on).
    If ``tonnage_col`` is missing, each row counts as 1 tonne.
    ``grade`` / ``metal`` / ``metal_pct`` stay as aliases of the generic columns.
    """
    if grade_col not in df.columns:
        return pd.DataFrame(columns=_CURVE_COLUMNS)

    data = df[[grade_col]].copy()
    if tonnage_col and tonnage_col in df.columns:
        data["tonnage"] = pd.to_numeric(df[tonnage_col], errors="coerce")
    else:
        data["tonnage"] = 1.0
    data[grade_col] = pd.to_numeric(data[grade_col], errors="coerce")
    data = data.dropna()
    if data.empty:
        return pd.DataFrame(columns=_CURVE_COLUMNS)

    values = data[grade_col]
    if cutoffs is None:
        upper = float(values.quantile(0.95))
        lower = float(values.min())
        if not np.isfinite(upper) or upper < lower:
            upper = float(values.max())
        cutoffs = np.linspace(lower, upper, 25)

    rows = []
    total_tonnage = float(data["tonnage"].sum())
    total_contained = float((data[grade_col] * data["tonnage"]).sum())

    for co in cutoffs:
        mask = data[grade_col] >= co
        sel = data[mask]
        tonnage = float(sel["tonnage"].sum())
        contained = float((sel[grade_col] * sel["tonnage"]).sum())
        mean_value = float(contained / tonnage) if tonnage > 0 else 0.0
        tonnage_pct = float(tonnage / total_tonnage * 100) if total_tonnage else 0.0
        contained_pct = float(contained / total_contained * 100) if total_contained else 0.0
        rows.append({
            "cutoff": round(float(co), 4),
            "tonnage": round(tonnage, 4),
            "tonnage_pct": round(tonnage_pct, 2),
            "mean_value": round(mean_value, 4),
            "contained": round(contained, 4),
            "contained_pct": round(contained_pct, 2),
            "grade": round(mean_value, 4),
            "metal": round(contained, 4),
            "metal_pct": round(contained_pct, 2),
        })

    return pd.DataFrame(rows)


def _fmt(value: float) -> str:
    value = float(value)
    if not np.isfinite(value):
        return "n/a"
    if abs(value) >= 1000:
        return f"{value:,.1f}"
    if abs(value) >= 100:
        return f"{value:.1f}"
    if abs(value) >= 10:
        return f"{value:.2f}"
    return f"{value:.3f}"


def explain_cutoff(
    result: dict,
    *,
    parameter_name: str,
    parameter_kind: str = "parameter",
    support: str = "sample",
    tonnage_col: str | None = None,
) -> str:
    """Plain-language reading of one cutoff, including what the retained tonnes mean."""
    if not result:
        return ""

    cutoff = _fmt(result["recommended_cutoff"])
    tonnes_pct = float(result.get("tonnage_pct", 0.0))
    kept = float(result.get("contained_pct", result.get("metal_pct", 0.0)))
    mean_value = _fmt(result.get("mean_value", result.get("grade_at_cutoff", 0.0)))
    target = float(result.get("target_retention_pct", result.get("target_metal_pct", 0.0)))
    below_tonnes = max(0.0, 100.0 - tonnes_pct)
    below_kept = max(0.0, 100.0 - kept)
    name = parameter_name or "the selected column"

    if support == "kriged":
        support_note = (
            "This curve is the kriged estimate: each value is a kriged cell or block, not a raw sample. "
            "Cells are treated as equal, so the tonne share is the share of estimated cells at or above the cutoff."
        )
    else:
        support_note = (
            "This curve is sample support: it uses the rows in the loaded table, not a kriged block model."
        )
    if support != "kriged":
        if tonnage_col:
            support_note += f" Tonnes are taken from {tonnage_col}."
        else:
            support_note += " Each row counts as one tonne."

    if parameter_kind == "grade":
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"Material at or above this cutoff holds {tonnes_pct:.1f}% of the tonnes and {kept:.1f}% of the contained metal "
            f"(the target was {target:.0f}% of the contained metal). "
            f"The average grade above the cutoff is {mean_value}. "
            f"Material below the cutoff is {below_tonnes:.1f}% of the tonnes and carries the other {below_kept:.1f}% of the metal, "
            f"so this cutoff drops lower-grade tonnes ahead of the metal."
        )
    elif parameter_kind == "recovery":
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"Feed at or above this recovery is {tonnes_pct:.1f}% of the tonnes and holds {kept:.1f}% of the recovery-weighted mass "
            f"(the target was {target:.0f}%). "
            f"Average recovery above the cutoff is {mean_value}. "
            f"The other {below_tonnes:.1f}% of the tonnes sit below the cutoff and contribute the remaining {below_kept:.1f}% of recovery-weighted mass. "
            f"That lower-recovery fraction is the feed that pulls the plant average down."
        )
    elif parameter_kind == "grind":
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"{tonnes_pct:.1f}% of the tonnes sit at or above this grind size, and their average is {mean_value} "
            f"(the target was {target:.0f}% of the grind-weighted tonnes). "
            f"A higher value is a coarser grind, so material above the cutoff is the coarser fraction. "
            f"The finer {below_tonnes:.1f}% of the tonnes fall below the cutoff."
        )
    elif parameter_kind == "sulphur":
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"{tonnes_pct:.1f}% of the tonnes are at or above this sulphur level and carry {kept:.1f}% of the sulphur-weighted mass "
            f"(the target was {target:.0f}%). "
            f"Average sulphur above the cutoff is {mean_value}. "
            f"The other {below_tonnes:.1f}% of the tonnes are the lower-sulphur fraction and may need a different process route."
        )
    elif parameter_kind == "mass_pull":
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"{tonnes_pct:.1f}% of the tonnes sit at or above this mass pull and hold {kept:.1f}% of the mass-pull-weighted total "
            f"(the target was {target:.0f}%). "
            f"Their average mass pull is {mean_value}. "
            f"Mass pull above the cutoff means more of the feed reports to concentrate. "
            f"The remaining {below_tonnes:.1f}% of the tonnes pull less mass."
        )
    else:
        body = (
            f"The cutoff on {name} is {cutoff}. "
            f"{tonnes_pct:.1f}% of the tonnes are at or above this value and they hold {kept:.1f}% of the {name}-weighted total "
            f"(the target was {target:.0f}%). "
            f"The average of {name} above the cutoff is {mean_value}. "
            f"The other {below_tonnes:.1f}% of the tonnes fall below the cutoff. "
            f"If this column is a minimum specification, material below the cutoff is the fraction you would reject."
        )
    return f"{support_note} {body}"


def cutoff_sensitivity(
    gt_curve: pd.DataFrame,
    target_metal_pct: float = 90.0,
    parameter_name: str = "grade",
    parameter_kind: str | None = None,
    support: str = "sample",
    tonnage_col: str | None = None,
) -> dict:
    """Find the cutoff whose retained share is closest to the target, and explain it."""
    if gt_curve is None or gt_curve.empty:
        return {}

    pct_col = "contained_pct" if "contained_pct" in gt_curve.columns else "metal_pct"
    mean_col = "mean_value" if "mean_value" in gt_curve.columns else "grade"
    idx = (gt_curve[pct_col] - target_metal_pct).abs().idxmin()
    row = gt_curve.loc[idx]
    kind = parameter_kind or infer_parameter_kind(parameter_name)
    result = {
        "target_metal_pct": float(target_metal_pct),
        "target_retention_pct": float(target_metal_pct),
        "recommended_cutoff": float(row["cutoff"]),
        "tonnage_at_cutoff": float(row["tonnage"]),
        "tonnage_pct": float(row["tonnage_pct"]) if "tonnage_pct" in row else 0.0,
        "grade_at_cutoff": float(row[mean_col]),
        "mean_value": float(row[mean_col]),
        "metal_pct": float(row[pct_col]),
        "contained_pct": float(row[pct_col]),
        "parameter_name": parameter_name,
        "parameter_kind": kind,
        "support": support,
    }
    result["explanation"] = explain_cutoff(
        result,
        parameter_name=parameter_name,
        parameter_kind=kind,
        support=support,
        tonnage_col=tonnage_col,
    )
    return result


def mean_axis_title(parameter_kind: str, parameter_name: str) -> str:
    labels = {
        "grade": "Average grade",
        "recovery": "Average recovery",
        "grind": "Average grind",
        "sulphur": "Average sulphur",
        "mass_pull": "Average mass pull",
    }
    return labels.get(parameter_kind, f"Average {parameter_name}")
