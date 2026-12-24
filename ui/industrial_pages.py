"""Streamlit pages for design of experiments, gage R&R, sample size, and mixed models."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.industrial_stats import (
    FRACTIONAL_GENERATORS,
    fit_mixed_model,
    gage_rr_crossed,
    main_effects_summary,
    two_group_power,
    two_group_sample_size,
    two_level_design,
)


def _row_level_df():
    """Gage and mixed-model studies need the cleaned rows, including categorical groups."""
    if isinstance(st.session_state.get("processed_df"), pd.DataFrame):
        return st.session_state.processed_df
    return st.session_state.get("df")


def page_design_of_experiments() -> None:
    st.header("Design of experiments")
    st.caption("Build a two-level factorial or fractional factorial table, then summarize main effects after the responses are entered. This is a local design aid, not a validated commercial DOE package.")
    n_factors = st.slider("Number of factors", 2, 7, 3, key="doe_n_factors")
    fraction_options = [0] + sorted({p for (k, p) in FRACTIONAL_GENERATORS if k == n_factors})
    fraction = st.selectbox(
        "Design",
        fraction_options,
        format_func=lambda p: "Full factorial" if p == 0 else f"Fractional factorial, 2^({n_factors}-{p})",
        key="doe_fraction",
    )
    factors = []
    for i in range(n_factors):
        c1, c2, c3 = st.columns(3)
        name = c1.text_input(f"Factor {i + 1} name", value=chr(ord("A") + i), key=f"doe_name_{i}")
        low = c2.text_input(f"{name or i} low", value="-1", key=f"doe_low_{i}")
        high = c3.text_input(f"{name or i} high", value="1", key=f"doe_high_{i}")
        factors.append({"name": name, "low": low, "high": high})
    randomize = st.checkbox("Randomize run order", value=False, key="doe_random")
    if st.button("Build design table", type="primary", key="doe_build"):
        try:
            result = two_level_design(factors, fraction=int(fraction), randomize=randomize)
        except Exception as exc:
            st.error(str(exc))
        else:
            st.session_state.doe_result = result
            st.session_state.doe_design_id = int(st.session_state.get("doe_design_id") or 0) + 1
    result = st.session_state.get("doe_result")
    if not result:
        return
    if result["generators"]:
        st.write("Generators: " + "; ".join(result["generators"]))
    st.write(f"{result['n_runs']} runs")
    st.dataframe(result["design"], use_container_width=True)
    st.download_button(
        "Download design table",
        result["design"].to_csv(index=False),
        file_name="danalytica_design.csv",
        mime="text/csv",
        key="doe_download",
    )

    st.subheader("Main effects")
    st.caption("Enter one response for each run, in the same order as the design table.")
    edited = st.data_editor(
        result["design"].assign(response=pd.NA),
        use_container_width=True,
        key=f"doe_response_editor_{st.session_state.get('doe_design_id', 0)}",
        disabled=[c for c in result["design"].columns],
    )
    if st.button("Summarize main effects", key="doe_effects"):
        try:
            summary = main_effects_summary(result["design"], edited["response"], result["factor_names"])
        except Exception as exc:
            st.error(str(exc))
        else:
            st.dataframe(summary, use_container_width=True)
            st.bar_chart(summary.set_index("factor")["effect"])


def page_gage_rr() -> None:
    st.header("Gage R&R")
    st.caption("Crossed study with part, operator, and repeat measurements. Variance components use a balanced ANOVA.")
    df = _row_level_df()
    if df is None or df.empty:
        st.warning("Upload a crossed gage table first.")
        return
    columns = list(df.columns)
    if df.columns.duplicated().any():
        st.warning("This table has duplicate column names. Rename them before a Gage R&R calculation.")
    if len(columns) < 3:
        st.warning("A crossed gage study needs separate part, operator, and measurement columns.")
    part = st.selectbox("Part", columns, index=0, key="gage_part")
    operator = st.selectbox("Operator", columns, index=min(1, len(columns) - 1), key="gage_operator")
    measurement = st.selectbox("Measurement", columns, index=min(2, len(columns) - 1), key="gage_meas")
    if st.button("Calculate Gage R&R", type="primary", key="gage_run"):
        try:
            result = gage_rr_crossed(df, part, operator, measurement)
        except ValueError as exc:
            st.error(str(exc))
            return
        except Exception:
            st.error(
                "The chosen columns are not a valid part, operator, and measurement study, "
                "or the grid cannot be calculated."
            )
            return
        st.write(
            f"{result['n_parts']} parts, {result['n_operators']} operators, {result['n_repeats']} repeats."
        )
        st.dataframe(result["anova"], use_container_width=True)
        st.dataframe(result["components"], use_container_width=True)
        c1, c2, c3 = st.columns(3)
        if result["percent_study_variation"] is not None:
            c1.metric("% study variation, gage", f"{result['percent_study_variation']:.2f}")
        if result["percent_contribution"] is not None:
            c2.metric("% contribution, gage", f"{result['percent_contribution']:.2f}")
        if result["ndc"] is not None:
            c3.metric("Number of distinct categories", f"{result['ndc']:.2f}")
        st.caption(result["note"])


def page_sample_size() -> None:
    st.header("Sample size and power")
    st.caption("Two-group comparison of means. The mean difference is group 1 minus group 2. A one-sided alternative must match that sign.")
    mean_diff = st.number_input("Mean difference to detect", value=0.5, key="ss_diff")
    sd = st.number_input("Common standard deviation", min_value=0.0001, value=1.0, key="ss_sd")
    alpha = st.number_input("Significance level", min_value=0.001, max_value=0.2, value=0.05, key="ss_alpha")
    power = st.number_input("Target power", min_value=0.5, max_value=0.99, value=0.80, key="ss_power")
    ratio = st.number_input("Group 2 size divided by group 1 size", min_value=0.1, value=1.0, key="ss_ratio")
    alternative = st.selectbox("Alternative", ["two-sided", "larger", "smaller"], key="ss_alt")
    if st.button("Calculate sample size", type="primary", key="ss_run"):
        try:
            result = two_group_sample_size(mean_diff, sd, alpha=alpha, power=power, ratio=ratio, alternative=alternative)
        except Exception as exc:
            st.error(str(exc))
        else:
            st.metric("Group 1", result["n_group1"])
            st.metric("Group 2", result["n_group2"])
            st.metric("Total", result["n_total"])
            st.write(f"Effect size {result['effect_size']:.3f}. Achieved power {result['power_achieved']:.3f}.")
            st.caption(result["note"])

    st.subheader("Power for a chosen sample size")
    n1 = st.number_input("Group 1 size", min_value=2, value=30, step=1, key="pw_n1")
    n2 = st.number_input("Group 2 size", min_value=2, value=30, step=1, key="pw_n2")
    if st.button("Calculate power", key="pw_run"):
        try:
            result = two_group_power(mean_diff, sd, int(n1), int(n2), alpha=alpha, alternative=alternative)
        except Exception as exc:
            st.error(str(exc))
        else:
            st.metric("Power", f"{result['power']:.3f}")


def page_mixed_model() -> None:
    st.header("Mixed model")
    st.caption("Random-intercept model, including a repeated-measures layout with subject as the group. If the fit is not reliable, the page reports that limit.")
    df = _row_level_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return
    numeric = df.select_dtypes(include="number").columns.tolist()
    if not numeric:
        st.warning("The working table has no numeric columns.")
        return
    response = st.selectbox("Response", numeric, key="mm_response")
    group = st.selectbox("Group or subject", list(df.columns), key="mm_group")
    fixed = st.multiselect("Fixed effects", [c for c in df.columns if c not in {response, group}], key="mm_fixed")
    slope_choices = ["(none)"] + [c for c in numeric if c != response]
    slope = st.selectbox("Random slope (optional)", slope_choices, key="mm_slope")
    if st.button("Fit mixed model", type="primary", key="mm_run"):
        if not fixed and slope == "(none)":
            st.warning("Choose at least one fixed effect before fitting.")
            return
        try:
            result = fit_mixed_model(
                df,
                response=response,
                fixed_effects=fixed,
                group=group,
                random_slope=None if slope == "(none)" else slope,
            )
        except Exception as exc:
            st.error(str(exc))
            return
        if not result.get("ok"):
            st.warning(result.get("limit", "The mixed model was not fit."))
            return
        st.write(f"Formula: `{result['formula']}` with random `{result['re_formula']}` by `{result['group']}`.")
        st.write(f"{result['n_obs']} rows, {result['n_groups']} groups. Residual scale {result['scale']}.")
        st.dataframe(result["coefficients"], use_container_width=True)
        st.caption(result["note"])
