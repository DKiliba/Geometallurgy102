"""Local industrial statistics: designs, gage R&R, sample size, and mixed models."""

from __future__ import annotations

from itertools import product
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats


# Standard two-level fractions. Each generator is a product of the named base factors.
FRACTIONAL_GENERATORS: dict[tuple[int, int], list[tuple[str, tuple[str, ...]]]] = {
    (3, 1): [("C", ("A", "B"))],
    (4, 1): [("D", ("A", "B", "C"))],
    (5, 1): [("E", ("A", "B", "C", "D"))],
    (5, 2): [("D", ("A", "B")), ("E", ("A", "C"))],
    (6, 1): [("F", ("A", "B", "C", "D", "E"))],
    (6, 2): [("E", ("A", "B", "C")), ("F", ("B", "C", "D"))],
    (7, 1): [("G", ("A", "B", "C", "D", "E", "F"))],
    (7, 2): [("F", ("A", "B", "C", "D")), ("G", ("A", "B", "D", "E"))],
    (7, 3): [("E", ("A", "B", "C")), ("F", ("B", "C", "D")), ("G", ("A", "C", "D"))],
}


def _factor_names(n_factors: int) -> list[str]:
    if n_factors < 2 or n_factors > 7:
        raise ValueError("Use between 2 and 7 factors")
    return [chr(ord("A") + i) for i in range(n_factors)]


def two_level_design(
    factors: list[dict[str, Any]],
    fraction: int = 0,
    randomize: bool = False,
    seed: int = 1,
) -> dict[str, Any]:
    """Build a two-level factorial or fractional-factorial table.

    Each factor dict needs name, low, and high. Coded columns stay at -1 and +1.
    """
    if len(factors) < 2 or len(factors) > 7:
        raise ValueError("Use between 2 and 7 factors")
    names = [str(item["name"]).strip() for item in factors]
    if any(not name for name in names):
        raise ValueError("Each factor needs a name")
    if len(set(names)) != len(names):
        raise ValueError("Factor names must be unique")
    for name in names:
        if name == "run" or name.endswith("_coded"):
            raise ValueError("Factor names cannot be 'run' or end with '_coded'")
        if f"{name}_coded" in names:
            raise ValueError("A factor name collides with another factor's coded column")
    letters = _factor_names(len(factors))
    letter_of = dict(zip(names, letters))
    n_base = len(factors) - int(fraction)
    if fraction < 0:
        raise ValueError("Fraction must be zero or a positive reduction")
    if fraction and (len(factors), fraction) not in FRACTIONAL_GENERATORS:
        raise ValueError("That fractional design is not in the supported list")
    if n_base < 2:
        raise ValueError("The fraction leaves too few base factors")

    base_letters = letters[:n_base]
    coded_rows = list(product([-1, 1], repeat=n_base))
    coded = pd.DataFrame(coded_rows, columns=base_letters)
    generators = []
    if fraction:
        for derived, bases in FRACTIONAL_GENERATORS[(len(factors), fraction)]:
            product_col = np.ones(len(coded), dtype=int)
            for base in bases:
                product_col = product_col * coded[base].to_numpy()
            coded[derived] = product_col
            generators.append(f"{derived} = " + "".join(bases))
    coded = coded[letters]

    table = pd.DataFrame({"run": np.arange(1, len(coded) + 1)})
    for item, letter in zip(factors, letters):
        low, high = item["low"], item["high"]
        table[f"{item['name']}_coded"] = coded[letter].to_numpy()
        table[item["name"]] = np.where(coded[letter].to_numpy() > 0, high, low)
    if randomize:
        table = table.sample(frac=1.0, random_state=seed).reset_index(drop=True)
        table["run"] = np.arange(1, len(table) + 1)
    return {
        "design": table,
        "factor_names": names,
        "coded_columns": [f"{name}_coded" for name in names],
        "n_runs": int(len(table)),
        "fraction": int(fraction),
        "generators": generators,
        "letter_map": letter_of,
    }


def main_effects_summary(
    design: pd.DataFrame,
    response: pd.Series | np.ndarray | list,
    factor_names: list[str],
) -> pd.DataFrame:
    """Main effect is the mean response at the high level minus the mean at the low level."""
    y = pd.to_numeric(pd.Series(response), errors="coerce")
    if len(y) != len(design):
        raise ValueError("Enter one response for each design run")
    if y.isna().any():
        raise ValueError("Every run needs a numeric response")
    rows = []
    for name in factor_names:
        coded_col = f"{name}_coded" if f"{name}_coded" in design.columns else name
        coded = pd.to_numeric(design[coded_col], errors="coerce")
        low = y[coded < 0]
        high = y[coded > 0]
        if low.empty or high.empty:
            raise ValueError(f"Factor {name} does not have both low and high runs")
        rows.append(
            {
                "factor": name,
                "n_low": int(len(low)),
                "n_high": int(len(high)),
                "mean_low": float(low.mean()),
                "mean_high": float(high.mean()),
                "effect": float(high.mean() - low.mean()),
            }
        )
    return pd.DataFrame(rows)


_GAGE_STUDY_MESSAGE = (
    "Choose three different columns for part, operator, and measurement. "
    "Those roles are not a valid gage study on this table."
)
_GAGE_GRID_MESSAGE = (
    "The chosen part, operator, and measurement columns cannot be calculated as a crossed Gage R&R grid."
)


def _gage_series(df: pd.DataFrame, column: str, role: str) -> pd.Series:
    """Return one column as a Series, or explain why the study cannot use it."""
    if column not in df.columns:
        raise ValueError(f"The {role} column is not in the table.")
    selected = df.loc[:, column]
    if isinstance(selected, pd.DataFrame):
        raise ValueError(
            "The table has more than one column with the same name, so this Gage R&R study cannot be calculated. "
            "Rename the columns so part, operator, and measurement are unique."
        )
    return selected


def gage_rr_crossed(
    df: pd.DataFrame,
    part_col: str,
    operator_col: str,
    measurement_col: str,
) -> dict[str, Any]:
    """Crossed Gage R&R by ANOVA for part, operator, and repeat measurements."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Upload a crossed gage table first.")
    if len({part_col, operator_col, measurement_col}) != 3:
        raise ValueError(_GAGE_STUDY_MESSAGE)

    try:
        part = _gage_series(df, part_col, "part")
        operator = _gage_series(df, operator_col, "operator")
        measurement = pd.to_numeric(_gage_series(df, measurement_col, "measurement"), errors="coerce")
        work = pd.DataFrame(
            {
                "part": part.to_numpy(),
                "operator": operator.to_numpy(),
                "measurement": measurement.to_numpy(),
            }
        )
        work = work.dropna()
        if work.empty:
            raise ValueError("No complete part, operator, and measurement rows")
        if not np.isfinite(work["measurement"].to_numpy(dtype=float)).all():
            raise ValueError("The measurement column must contain finite numeric values.")

        counts = work.groupby(["part", "operator"], observed=True)["measurement"].size()
        repeats = int(counts.min())
        if repeats < 2:
            raise ValueError("A crossed gage study needs at least two repeats for every part and operator")
        if counts.nunique() != 1:
            raise ValueError("This crossed calculation needs the same number of repeats in every part-operator cell")

        n_parts = int(work["part"].nunique())
        n_operators = int(work["operator"].nunique())
        if n_parts < 2 or n_operators < 2:
            raise ValueError("Use at least two parts and two operators")
        if len(counts) != n_parts * n_operators:
            raise ValueError("Every part must be measured by every operator before the balanced Gage R&R calculation")

        grand = float(work["measurement"].mean())
        part_mean = work.groupby("part", observed=True)["measurement"].mean()
        operator_mean = work.groupby("operator", observed=True)["measurement"].mean()
        cell_mean = work.groupby(["part", "operator"], observed=True)["measurement"].mean()

        ss_part = float(n_operators * repeats * ((part_mean - grand) ** 2).sum())
        ss_operator = float(n_parts * repeats * ((operator_mean - grand) ** 2).sum())
        ss_cells = 0.0
        for (part_id, operator_id), mean in cell_mean.items():
            ss_cells += (
                float(mean) - float(part_mean.loc[part_id]) - float(operator_mean.loc[operator_id]) + grand
            ) ** 2
        ss_interaction = float(repeats * ss_cells)
        ss_error = 0.0
        for _, group in work.groupby(["part", "operator"], observed=True):
            ss_error += float(((group["measurement"] - group["measurement"].mean()) ** 2).sum())

        df_part = n_parts - 1
        df_operator = n_operators - 1
        df_interaction = df_part * df_operator
        df_error = n_parts * n_operators * (repeats - 1)
        ms_part = ss_part / df_part
        ms_operator = ss_operator / df_operator
        ms_interaction = ss_interaction / df_interaction
        ms_error = ss_error / df_error
    except ValueError:
        raise
    except (TypeError, KeyError, ZeroDivisionError, FloatingPointError):
        raise ValueError(_GAGE_GRID_MESSAGE) from None

    var_repeat = max(ms_error, 0.0)
    var_interaction = max((ms_interaction - ms_error) / repeats, 0.0)
    var_operator = max((ms_operator - ms_interaction) / (n_parts * repeats), 0.0)
    var_part = max((ms_part - ms_interaction) / (n_operators * repeats), 0.0)
    var_repro = var_operator + var_interaction
    var_gage = var_repeat + var_repro
    var_total = var_gage + var_part
    sd_gage = float(np.sqrt(var_gage))
    sd_total = float(np.sqrt(var_total)) if var_total > 0 else 0.0
    pct_study = float(100.0 * sd_gage / sd_total) if sd_total else None
    pct_contrib = float(100.0 * var_gage / var_total) if var_total else None
    ndc = float(1.41 * np.sqrt(var_part) / sd_gage) if sd_gage else None

    anova = pd.DataFrame(
        [
            {"source": "Part", "df": df_part, "ss": ss_part, "ms": ms_part},
            {"source": "Operator", "df": df_operator, "ss": ss_operator, "ms": ms_operator},
            {"source": "Part x Operator", "df": df_interaction, "ss": ss_interaction, "ms": ms_interaction},
            {"source": "Repeatability", "df": df_error, "ss": ss_error, "ms": ms_error},
        ]
    )
    components = pd.DataFrame(
        [
            {"component": "Repeatability", "variance": var_repeat, "sd": float(np.sqrt(var_repeat))},
            {"component": "Operator", "variance": var_operator, "sd": float(np.sqrt(var_operator))},
            {"component": "Part x Operator", "variance": var_interaction, "sd": float(np.sqrt(var_interaction))},
            {"component": "Reproducibility", "variance": var_repro, "sd": float(np.sqrt(var_repro))},
            {"component": "Gage R&R", "variance": var_gage, "sd": sd_gage},
            {"component": "Part-to-part", "variance": var_part, "sd": float(np.sqrt(var_part))},
            {"component": "Total", "variance": var_total, "sd": sd_total},
        ]
    )
    return {
        "n_parts": n_parts,
        "n_operators": n_operators,
        "n_repeats": repeats,
        "anova": anova,
        "components": components,
        "percent_study_variation": pct_study,
        "percent_contribution": pct_contrib,
        "ndc": ndc,
        "note": "Variance components come from a balanced crossed ANOVA. Negative estimates are set to zero. This is a local calculation, not a certified measurement-system certificate.",
    }


def two_group_sample_size(
    mean_diff: float,
    sd: float,
    alpha: float = 0.05,
    power: float = 0.80,
    ratio: float = 1.0,
    alternative: str = "two-sided",
) -> dict[str, Any]:
    """Sample size for a two-group mean comparison, using the two-sample t power formula."""
    from statsmodels.stats.power import TTestIndPower

    if sd <= 0:
        raise ValueError("Standard deviation must be positive")
    if mean_diff == 0:
        raise ValueError("Mean difference must not be zero")
    if not 0 < alpha < 1 or not 0 < power < 1:
        raise ValueError("Alpha and power must be between 0 and 1")
    if ratio <= 0:
        raise ValueError("Group size ratio must be positive")
    effect = float(mean_diff) / float(sd)
    if alternative == "larger" and effect <= 0:
        raise ValueError("A 'larger' alternative needs a positive mean difference, group 1 minus group 2.")
    if alternative == "smaller" and effect >= 0:
        raise ValueError("A 'smaller' alternative needs a negative mean difference, group 1 minus group 2.")
    if alternative == "two-sided":
        effect = abs(effect)
    solver = TTestIndPower()
    n1 = float(
        solver.solve_power(
            effect_size=effect,
            alpha=alpha,
            power=power,
            ratio=ratio,
            alternative=alternative,
        )
    )
    n1_ceil = int(np.ceil(n1))
    n2_ceil = int(np.ceil(n1_ceil * ratio))
    achieved = float(
        solver.solve_power(
            effect_size=effect,
            nobs1=n1_ceil,
            alpha=alpha,
            ratio=n2_ceil / n1_ceil,
            alternative=alternative,
        )
    )
    return {
        "effect_size": effect,
        "n_group1": n1_ceil,
        "n_group2": n2_ceil,
        "n_total": n1_ceil + n2_ceil,
        "alpha": alpha,
        "power_target": power,
        "power_achieved": achieved,
        "alternative": alternative,
        "note": "This is the two-sample t-test sample size for a mean difference, group 1 minus group 2. It assumes independent groups and a common standard deviation.",
    }


def two_group_power(
    mean_diff: float,
    sd: float,
    n_group1: int,
    n_group2: int | None = None,
    alpha: float = 0.05,
    alternative: str = "two-sided",
) -> dict[str, Any]:
    from statsmodels.stats.power import TTestIndPower

    if sd <= 0 or n_group1 < 2:
        raise ValueError("Need a positive standard deviation and at least two observations in group 1")
    n2 = int(n_group2 if n_group2 is not None else n_group1)
    if n2 < 2:
        raise ValueError("Need at least two observations in group 2")
    effect = float(mean_diff) / float(sd)
    if alternative == "larger" and effect <= 0:
        raise ValueError("A 'larger' alternative needs a positive mean difference, group 1 minus group 2.")
    if alternative == "smaller" and effect >= 0:
        raise ValueError("A 'smaller' alternative needs a negative mean difference, group 1 minus group 2.")
    if alternative == "two-sided":
        effect = abs(effect)
    power = float(
        TTestIndPower().solve_power(
            effect_size=effect,
            nobs1=n_group1,
            alpha=alpha,
            ratio=n2 / n_group1,
            alternative=alternative,
        )
    )
    return {"effect_size": effect, "power": power, "n_group1": int(n_group1), "n_group2": n2, "alpha": alpha}


def _patsy_name(name: str) -> str:
    escaped = str(name).replace("\\", "\\\\").replace('"', '\\"')
    return f'Q("{escaped}")'


def fit_mixed_model(
    df: pd.DataFrame,
    response: str,
    fixed_effects: list[str],
    group: str,
    random_slope: str | None = None,
) -> dict[str, Any]:
    """Fit a random-intercept mixed model. Return a limit instead of a fake result."""
    import warnings
    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

    import statsmodels.formula.api as smf

    if response not in df.columns or group not in df.columns:
        return {"ok": False, "limit": "Response and grouping columns must be in the table."}
    fixed_effects = [col for col in list(fixed_effects or []) if col]
    if random_slope and random_slope not in fixed_effects:
        fixed_effects.append(random_slope)
    if not fixed_effects:
        return {"ok": False, "limit": "Choose at least one fixed effect. The fit was not run."}
    missing = [col for col in [response, group, *fixed_effects] if col not in df.columns]
    if missing:
        return {"ok": False, "limit": f"These columns are not in the table: {missing}."}
    cols = list(dict.fromkeys([response, group, *fixed_effects]))
    work = df.loc[:, cols].copy()
    work[response] = pd.to_numeric(work[response], errors="coerce")
    for col in fixed_effects:
        if pd.api.types.is_numeric_dtype(work[col]):
            work[col] = pd.to_numeric(work[col], errors="coerce")
    if random_slope:
        work[random_slope] = pd.to_numeric(work[random_slope], errors="coerce")
    work = work.dropna()
    n_groups = int(work[group].nunique())
    if len(work) > 20_000 or n_groups > 500:
        return {
            "ok": False,
            "limit": "This mixed model is larger than the local limit of 20,000 rows and 500 groups. The fit was not run.",
        }
    if n_groups < 3:
        return {
            "ok": False,
            "limit": "A mixed model needs at least three groups. The fit was not run.",
        }
    if len(work) < n_groups + len(fixed_effects) + 3:
        return {
            "ok": False,
            "limit": "There are too few complete rows for this mixed model. The fit was not run.",
        }

    terms = []
    for col in fixed_effects:
        quoted = _patsy_name(col)
        if pd.api.types.is_numeric_dtype(work[col]):
            terms.append(quoted)
        else:
            terms.append(f"C({quoted})")
    formula = f"{_patsy_name(response)} ~ " + " + ".join(terms)
    re_formula = "1"
    if random_slope:
        if random_slope not in work.columns or not pd.api.types.is_numeric_dtype(work[random_slope]):
            return {"ok": False, "limit": "A random slope needs one numeric column. The fit was not run."}
        re_formula = f"~{_patsy_name(random_slope)}"

    def _fit():
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = smf.mixedlm(formula, work, groups=work[group], re_formula=re_formula)
            fitted = model.fit(reml=True, method="lbfgs", maxiter=200, disp=False)
            messages = [str(item.message) for item in caught]
        return fitted, messages

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            fit, messages = pool.submit(_fit).result(timeout=20)
    except FuturesTimeout:
        return {
            "ok": False,
            "limit": "The mixed-model fit exceeded the 20 second local time limit. Coefficients are not shown.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "limit": f"statsmodels could not fit this mixed model reliably: {exc}",
        }

    warning_text = " ".join(messages).lower()
    if any(token in warning_text for token in ("singular", "boundary", "not positive definite", "covariance")):
        return {
            "ok": False,
            "limit": "The mixed-model fit reported a singular or boundary covariance. Coefficients are not shown.",
            "converged": bool(getattr(fit, "converged", False)),
        }

    converged = bool(getattr(fit, "converged", False))
    if not converged:
        return {
            "ok": False,
            "limit": "The mixed-model fit did not converge. Coefficients are not shown.",
            "converged": False,
        }
    scale = getattr(fit, "scale", None)
    if scale is None or not np.isfinite(scale) or float(scale) < 0:
        return {"ok": False, "limit": "The mixed-model residual variance is not usable. Coefficients are not shown."}
    try:
        cov = np.asarray(fit.cov_re, dtype=float)
        if cov.size and (not np.isfinite(cov).all() or float(np.min(np.linalg.eigvalsh(cov))) < -1e-8):
            return {"ok": False, "limit": "The random-effects covariance is not usable. Coefficients are not shown."}
    except Exception:
        return {"ok": False, "limit": "The random-effects covariance could not be checked. Coefficients are not shown."}

    params = fit.params
    bse = fit.bse
    rows = []
    for name in params.index:
        rows.append(
            {
                "term": str(name),
                "estimate": float(params[name]),
                "std_error": float(bse[name]) if name in bse.index and np.isfinite(bse[name]) else None,
            }
        )
    return {
        "ok": True,
        "converged": True,
        "formula": formula,
        "re_formula": re_formula,
        "group": group,
        "n_obs": int(fit.nobs),
        "n_groups": n_groups,
        "coefficients": pd.DataFrame(rows),
        "scale": float(fit.scale) if np.isfinite(fit.scale) else None,
        "note": "Random-intercept mixed model from statsmodels. Repeated measures use the subject as the grouping factor. This is not a substitute for a reviewed mixed-model analysis.",
    }
