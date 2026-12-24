"""Streamlit panels for Daily Dose feature gaps. Existing pages call these."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules.data_quality_gaps import (
    fuzzy_duplicate_pairs,
    label_and_issue_audit,
    leakage_audit,
    leaky_variable_flags,
    mahalanobis_scores,
)


def _df():
    if st.session_state.get("processed_df") is not None:
        return st.session_state.processed_df
    if st.session_state.get("df") is not None:
        return st.session_state.df
    return None


def render_profile_leaky_flags(df: pd.DataFrame) -> None:
    """Item 5: leaky-variable check beside the automated profile."""
    st.markdown("**Leaky-variable check**")
    st.caption("Flags columns that would not be known at prediction time, including forward lags.")
    target = st.selectbox(
        "Prediction target for the leaky-variable check",
        ["(none)"] + list(df.columns),
        key="profile_leaky_target",
    )
    flags = leaky_variable_flags(df, target=None if target == "(none)" else target)
    if flags.empty:
        st.success("No leaky-looking columns were flagged.")
    else:
        st.warning(f"{len(flags)} column(s) may leak information.")
        st.dataframe(flags, use_container_width=True, hide_index=True)


def render_data_quality_gaps(df: pd.DataFrame) -> None:
    """Items 1-4 on Data Upload & Cleaning."""
    st.markdown("---")
    st.subheader("Data quality checks")

    with st.expander("Fuzzy duplicate detection", expanded=False):
        st.caption("Near-duplicates are compared only inside buckets, not against every other row.")
        cols = st.multiselect("Columns used to match records", list(df.columns), default=list(df.columns[: min(4, df.shape[1])]), key="fuzzy_cols")
        threshold = st.slider("Similarity threshold", 0.7, 0.99, 0.88, 0.01, key="fuzzy_threshold")
        if st.button("Find fuzzy duplicates", key="fuzzy_run") and cols:
            pairs = fuzzy_duplicate_pairs(df, columns=cols, threshold=threshold)
            if pairs.empty:
                st.success("No fuzzy duplicates above that threshold.")
            else:
                st.warning(f"Found {len(pairs)} near-duplicate pair(s).")
                st.dataframe(pairs, use_container_width=True, hide_index=True)

    with st.expander("Label and data-issue audit", expanded=False):
        st.caption("Flags likely mislabeled rows, outliers, out-of-distribution rows, and near-duplicates.")
        target = st.selectbox("Label column (optional)", ["(none)"] + list(df.columns), key="audit_target")
        if st.button("Run issue audit", key="audit_run"):
            result = label_and_issue_audit(df, target=None if target == "(none)" else target)
            st.write(f"Reviewed {result['rows_reviewed']} rows. Flagged {result['n_flagged']}.")
            if result["flagged"].empty:
                st.success("No issue rows were flagged.")
            else:
                st.dataframe(result["flagged"], use_container_width=True, hide_index=True)

    with st.expander("Mahalanobis outlier score", expanded=False):
        st.caption("Distance accounts for correlation and scale. Euclidean distance does not.")
        numeric = df.select_dtypes(include=np.number).columns.tolist()
        cols = st.multiselect("Numeric columns", numeric, default=numeric[: min(5, len(numeric))], key="maha_clean_cols")
        if st.button("Score Mahalanobis outliers", key="maha_clean_run") and len(cols) >= 2:
            try:
                scored = mahalanobis_scores(df, cols)
                cutoff = scored.attrs.get("cutoff")
                st.write(f"Outlier cutoff (chi-square 97.5%): {cutoff:.3f}")
                st.metric("Flagged rows", int(scored["outlier"].sum()))
                st.dataframe(scored.sort_values("mahalanobis", ascending=False).head(50), use_container_width=True, hide_index=True)
            except ValueError as exc:
                st.error(str(exc))

    with st.expander("Leakage audit", expanded=False):
        st.caption("Warns when preprocessing, features, or the split can leak test information.")
        target = st.selectbox("Target", ["(none)"] + list(df.columns), key="leak_clean_target")
        features = st.multiselect("Features", [c for c in df.columns if c != target], default=[c for c in df.columns if c != target][:6], key="leak_clean_features")
        split_kind = st.radio("Split you plan to use", ["random", "time", "group"], horizontal=True, key="leak_clean_split")
        time_col = st.selectbox("Time column", ["(none)"] + list(df.columns), key="leak_clean_time")
        group_col = st.selectbox("Group column", ["(none)"] + list(df.columns), key="leak_clean_group")
        fit_full = st.checkbox("Preprocessing was fit on the full table", key="leak_clean_full")
        if st.button("Run leakage audit", key="leak_clean_run"):
            warnings = leakage_audit(
                df,
                target=None if target == "(none)" else target,
                features=features,
                split_kind=split_kind,
                time_col=None if time_col == "(none)" else time_col,
                group_col=None if group_col == "(none)" else group_col,
                preprocessing_fit_on_full_table=fit_full,
            )
            if not warnings:
                st.success("No leakage warnings for this setup.")
            else:
                st.dataframe(pd.DataFrame(warnings), use_container_width=True, hide_index=True)


def render_statistics_quality_gaps(df: pd.DataFrame) -> None:
    """Item 3 on Statistics."""
    st.markdown("---")
    st.subheader("Mahalanobis outlier score")
    st.caption("A multivariate distance that uses the covariance, so correlated columns are not double-counted.")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Columns", numeric, default=numeric[: min(5, len(numeric))], key="maha_stats_cols")
    if st.button("Compute Mahalanobis scores", key="maha_stats_run") and len(cols) >= 2:
        try:
            scored = mahalanobis_scores(df, cols)
            fig = px.histogram(scored, x="mahalanobis", title="Mahalanobis distance")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(scored.sort_values("mahalanobis", ascending=False).head(30), use_container_width=True, hide_index=True)
        except ValueError as exc:
            st.error(str(exc))


def render_ml_leakage_audit(df: pd.DataFrame, target: str, features: list[str], split_kind: str) -> None:
    """Item 4 on Machine Learning."""
    st.markdown("---")
    st.subheader("Leakage audit")
    time_guess = next((c for c in df.columns if "date" in c.lower() or "time" in c.lower()), None)
    group_guess = next((c for c in df.columns if c not in features and c != target), None)
    warnings = leakage_audit(
        df,
        target=target,
        features=features,
        split_kind="random" if split_kind == "Random split" else "group",
        time_col=time_guess,
        group_col=group_guess if split_kind == "Random split" else None,
        preprocessing_fit_on_full_table=False,
    )
    if warnings:
        st.warning("Leakage checks found issues to review before trusting the score.")
        st.dataframe(pd.DataFrame(warnings), use_container_width=True, hide_index=True)
    else:
        st.success("No leakage warnings for the current target, features, and split.")
