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
from modules.feature_engineering import FeatureEngineer, column_skew, stationarity_report
from modules.unsupervised_learning import run_sparse_random_projection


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


def render_feature_engineering_gaps(df: pd.DataFrame) -> None:
    """Items 6-9 and 11 on Feature Engineering."""
    st.markdown("---")
    st.subheader("Encodings, cycles, bins, scaling, and stationarity")

    cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    numeric = df.select_dtypes(include=np.number).columns.tolist()

    st.markdown("**Categorical encodings beyond one-hot**")
    if cat_cols:
        col = st.selectbox("Categorical column", cat_cols, key="enc_col")
        method = st.selectbox(
            "Encoding",
            ["dummy", "effect", "label", "ordinal", "count", "frequency", "binary"],
            key="enc_method",
        )
        drop_first = st.checkbox("Drop one dummy to avoid the dummy-variable trap", value=True, key="enc_drop")
        if st.button("Apply encoding", key="enc_run"):
            fe = FeatureEngineer(df)
            fe.encode_categorical(col, method=method, drop_first=drop_first)
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.session_state.feature_engineering_log = list(st.session_state.get("feature_engineering_log", [])) + applied
            st.success(f"Added {applied}")
    else:
        st.info("No categorical columns to encode.")

    st.markdown("**Cyclical encoding**")
    if numeric:
        cyc_col = st.selectbox("Cycle column (hour, day of week, or month)", numeric, key="cyc_col")
        period = st.selectbox("Period", [24, 7, 12, 60], key="cyc_period")
        if st.button("Add sine and cosine", key="cyc_run"):
            fe = FeatureEngineer(st.session_state.get("processed_df", df))
            fe.add_cyclical(cyc_col, float(period))
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.success(f"Added {applied}. The end of the cycle now sits next to the start.")

    st.markdown("**Feature discretization**")
    if numeric:
        bin_col = st.selectbox("Numeric column to bin", numeric, key="bin_col")
        bins = st.slider("Number of bins", 2, 20, 4, key="bin_n")
        strategy = st.radio("Bin rule", ["equal_width", "equal_frequency"], horizontal=True, key="bin_rule")
        if bins > 10:
            st.warning("Too many bins can overfit a later model.")
        if st.button("Bin and one-hot", key="bin_run"):
            fe = FeatureEngineer(st.session_state.get("processed_df", df))
            fe.discretize(bin_col, bins=bins, strategy=strategy)
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.success(f"Added {applied}")

    st.markdown("**Scaler choice**")
    st.caption("Scaling does not remove skew. A skewed column still needs a transform such as log or Box-Cox.")
    if numeric:
        scale_cols = st.multiselect("Columns to scale", numeric, default=numeric[: min(4, len(numeric))], key="scale_cols")
        scale_method = st.radio("Scaler", ["standard", "minmax"], horizontal=True, key="scale_method")
        skewed = [c for c in scale_cols if abs(column_skew(df[c])) >= 1]
        if skewed:
            st.warning("Skewed columns: " + ", ".join(skewed) + ". Scaling will not fix that skew.")
        if st.button("Add scaled columns", key="scale_run") and scale_cols:
            fe = FeatureEngineer(st.session_state.get("processed_df", df))
            fe.scale_columns(scale_cols, method=scale_method)
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.success(f"Added {applied}")

    st.markdown("**Stationarity check and differencing**")
    if numeric:
        stat_col = st.selectbox("Time-ordered column", numeric, key="fe_stat_col")
        if st.button("Check stationarity", key="fe_stat_run"):
            report = stationarity_report(df[stat_col])
            st.json(report)
            if not report.get("stationary"):
                st.info("The series is not stationary. Add a difference or percent-change feature.")
        how = st.radio("New feature", ["difference", "percent change"], horizontal=True, key="fe_diff_how")
        if st.button("Add difference feature", key="fe_diff_run"):
            fe = FeatureEngineer(st.session_state.get("processed_df", df))
            fe.add_difference(stat_col, relative=(how == "percent change"))
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.success(f"Added {applied}")


def render_statistics_stationarity(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Stationarity check")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if not numeric:
        st.info("No numeric column to test.")
        return
    col = st.selectbox("Time-ordered column", numeric, key="stats_stat_col")
    if st.button("Mark stationary or not", key="stats_stat_run"):
        report = stationarity_report(df[col])
        if report.get("stationary"):
            st.success(f"{col} looks stationary. {report['reason']}")
        else:
            st.warning(f"{col} is not stationary. {report['reason']}")
        st.json(report)


def render_domaining_sparse_projection(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Sparse random projection")
    st.caption("Use this when PCA is too slow on a very wide numeric table. Distances are roughly preserved.")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Columns", numeric, default=numeric[: min(8, len(numeric))], key="srp_cols")
    n_comp = st.slider("Projected dimensions", 2, 10, 2, key="srp_n")
    if st.button("Run sparse random projection", key="srp_run") and len(cols) >= 2:
        out = run_sparse_random_projection(df, cols, n_components=n_comp)
        comp = pd.DataFrame(out["components"], columns=[f"RP{i+1}" for i in range(out["n_components"])])
        fig = px.scatter(comp, x="RP1", y="RP2", title="Sparse random projection")
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Projection density: {out['density']:.3f}")


def ml_preprocessor_controls():
    """Items 9 and 10: scaler choice and when not to scale. Defaults keep the current scaled pipeline."""
    scaler = st.radio(
        "Numeric scaler",
        ["Standardize", "Min-max"],
        horizontal=True,
        key="_ml_scaler_choice",
        help="Scaling does not remove skew. Transform a skewed column before relying on a scaled linear model.",
    )
    skip = st.checkbox(
        "Skip scaling for trees, forests, Naive Bayes, and gradient boosting",
        value=False,
        key="_ml_skip_tree_scale",
        help="Keep scaling for KNN, SVM, and linear models fit with gradient methods.",
    )
    return scaler, skip


TREE_LIKE_MODELS = {
    "DecisionTreeRegressor",
    "DecisionTreeClassifier",
    "RandomForestRegressor",
    "RandomForestClassifier",
    "GradientBoostingRegressor",
    "GradientBoostingClassifier",
    "ExtraTreesRegressor",
    "ExtraTreesClassifier",
    "AdaBoostRegressor",
    "AdaBoostClassifier",
    "HistGradientBoostingRegressor",
    "HistGradientBoostingClassifier",
    "XGBRegressor",
    "XGBClassifier",
    "LGBMRegressor",
    "LGBMClassifier",
    "CatBoostRegressor",
    "CatBoostClassifier",
    "GaussianNB",
    "BernoulliNB",
}

