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
from modules.gap_cluster import (
    autoencoder_reconstruction,
    run_agglomerative,
    run_breathing_kmeans,
    run_dbscan_pp,
    run_gmm,
    run_kernel_pca,
    run_tsne,
    run_umap_view,
)
from modules.gap_ml_tools import (
    bayesian_tune,
    calibration_and_platt,
    conformal_interval,
    fit_extra_model,
    group_holdout_split,
    labeled_xy,
    null_model_leakage_test,
    prune_random_forest,
    train_val_test_split,
)
from modules.gap_plots import (
    cluster_selection_curves,
    double_descent_curve,
    ks_plot_data,
    partial_dependence_table,
    pca_cumulative_variance,
    pps_matrix,
    split_impurity_curve,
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
        scale_method = st.radio("Scaler", ["standard", "minmax", "robust"], horizontal=True, key="scale_method")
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
        ["Standardize", "Min-max", "Robust"],
        horizontal=True,
        key="_ml_scaler_choice",
        help="Scaling does not remove skew. Transform a skewed column before relying on a scaled linear model. Robust scaling uses the median and IQR.",
    )
    skip = st.checkbox(
        "Skip scaling for trees, forests, Naive Bayes, and gradient boosting",
        value=True,
        key="_ml_skip_tree_scale",
        help="Keep scaling for KNN, SVM, and linear models fit with gradient methods.",
    )
    return scaler, skip


def render_statistics_association_gaps(df: pd.DataFrame) -> None:
    """Items 13 and 14 on Statistics."""
    st.markdown("---")
    st.subheader("Predictive Power Score")
    st.caption("This score is asymmetric. Correlation is symmetric and mostly numeric.")
    cols = list(df.columns)
    chosen = st.multiselect("Columns", cols, default=cols[: min(5, len(cols))], key="pps_cols")
    if st.button("Compute Predictive Power Score", key="pps_run") and len(chosen) >= 2:
        matrix = pps_matrix(df, chosen)
        st.dataframe(matrix, use_container_width=True)
        fig = px.imshow(matrix.astype(float), text_auto=".2f", title="Predictive Power Score (row predicts column)")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("KS plot")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if len(numeric) >= 1:
        left = st.selectbox("First sample column", numeric, key="ks_left")
        mode = st.radio("Compare with", ["Another column", "A split of the same column"], horizontal=True, key="ks_mode")
        if mode == "Another column" and len(numeric) >= 2:
            right_col = st.selectbox("Second column", [c for c in numeric if c != left], key="ks_right")
            series_b = df[right_col]
            label_b = right_col
        else:
            mid = len(df) // 2
            series_b = df[left].iloc[mid:]
            label_b = f"{left} second half"
        if st.button("Draw KS plot", key="ks_run"):
            data = ks_plot_data(df[left] if mode == "Another column" else df[left].iloc[: len(df)//2], series_b)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=data["x"], y=data["cdf_a"], name=left if mode == "Another column" else f"{left} first half"))
            fig.add_trace(go.Scatter(x=data["x"], y=data["cdf_b"], name=label_b))
            if data["gap_x"] is not None:
                fig.add_vline(x=data["gap_x"], line_dash="dash", annotation_text=f"gap {data['gap']:.3f}")
            fig.update_layout(title="KS plot", xaxis_title="Value", yaxis_title="Cumulative share")
            st.plotly_chart(fig, use_container_width=True)
            st.write(f"KS statistic {data['ks_statistic']}, p-value {data['p_value']}")


def render_visualization_distribution_pair(df: pd.DataFrame, column: str) -> None:
    """Item 20: pair a box plot with the violin or raw distribution."""
    st.markdown("**Box plot with the distribution beside it**")
    st.caption("Different shapes can share the same five-number summary.")
    fig = go.Figure()
    fig.add_trace(go.Box(y=df[column], name="Box", boxmean=True))
    fig.add_trace(go.Violin(y=df[column], name="Violin", box_visible=True, meanline_visible=True))
    fig.update_layout(title=f"{column}: box and violin")
    st.plotly_chart(fig, use_container_width=True)


def render_ml_plot_gaps(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    """Items 15, 18, and 19 on Machine Learning."""
    st.markdown("---")
    st.subheader("Precision-recall curve")
    model = st.session_state.get("best_model")
    if task == "classification" and model is not None and hasattr(model, "predict_proba"):
        try:
            from sklearn.metrics import precision_recall_curve, average_precision_score
            X = df[features]
            y_raw = df[target]
            le = st.session_state.get("label_encoder")
            y = le.transform(y_raw.astype(str)) if le is not None else y_raw
            proba = model.predict_proba(X)
            if proba.shape[1] == 2:
                precision, recall, _ = precision_recall_curve(y, proba[:, 1])
                fig = go.Figure(go.Scatter(x=recall, y=precision, mode="lines", name="PR"))
                fig.update_layout(title="Precision-recall curve", xaxis_title="Recall", yaxis_title="Precision")
                st.plotly_chart(fig, use_container_width=True)
                st.caption(f"Average precision: {average_precision_score(y, proba[:, 1]):.3f}")
            else:
                st.info("Precision-recall curve is drawn for binary classification.")
        except Exception as exc:
            st.info(f"Precision-recall curve not available: {exc}")
    else:
        st.info("Train a classification model to draw the precision-recall curve.")

    st.subheader("Partial dependence")
    if model is not None and features:
        chosen = st.multiselect("Features for partial dependence", features, default=features[:1], key="pdp_feats")
        if st.button("Plot partial dependence", key="pdp_run") and 1 <= len(chosen) <= 2:
            try:
                table = partial_dependence_table(model, df[features], chosen)
                if len(chosen) == 1:
                    fig = px.line(table, x=chosen[0], y="partial_dependence", title="Partial dependence")
                else:
                    fig = px.density_heatmap(table, x=chosen[0], y=chosen[1], z="partial_dependence", title="2-way partial dependence")
                st.plotly_chart(fig, use_container_width=True)
            except Exception as exc:
                st.error(str(exc))

    st.subheader("Gini and entropy split plot")
    st.caption("Compares Gini impurity and entropy across candidate decision-tree splits.")
    numeric = [c for c in features if pd.api.types.is_numeric_dtype(df[c])]
    if task == "classification" and numeric:
        split_col = st.selectbox("Candidate split feature", numeric, key="gini_col")
        if st.button("Compare Gini and entropy", key="gini_run"):
            gini = split_impurity_curve(df[split_col], df[target], "gini")
            entropy = split_impurity_curve(df[split_col], df[target], "entropy")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=gini["threshold"], y=gini["impurity"], name="Gini"))
            fig.add_trace(go.Scatter(x=entropy["threshold"], y=entropy["impurity"], name="Entropy"))
            fig.update_layout(title=f"Split impurity for {split_col}", xaxis_title="Threshold", yaxis_title="Weighted impurity")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Choose a classification target and a numeric feature to compare Gini and entropy across splits.")


def render_domaining_plot_gaps(df: pd.DataFrame) -> None:
    """Items 16 and 17 on Domaining & Clustering."""
    st.markdown("---")
    st.subheader("Elbow curve and silhouette curve")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Clustering columns", numeric, default=numeric[: min(4, len(numeric))], key="elbow_cols")
    if st.button("Plot elbow and silhouette", key="elbow_run") and len(cols) >= 2:
        curves = cluster_selection_curves(df, cols)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=curves["k"], y=curves["inertia"], name="Inertia", yaxis="y1"))
        fig.add_trace(go.Scatter(x=curves["k"], y=curves["silhouette"], name="Silhouette", yaxis="y2"))
        fig.update_layout(title="Elbow and silhouette", yaxis=dict(title="Inertia"), yaxis2=dict(title="Silhouette", overlaying="y", side="right"))
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(curves, use_container_width=True, hide_index=True)

    st.subheader("Cumulative explained variance")
    if st.button("Plot cumulative PCA variance", key="pca_cum_run") and len(cols) >= 2:
        out = pca_cumulative_variance(df, cols)
        fig = go.Figure(go.Scatter(x=list(range(1, len(out["cumulative"]) + 1)), y=out["cumulative"], mode="lines+markers"))
        fig.update_layout(title="Cumulative explained variance", xaxis_title="Components", yaxis_title="Cumulative share")
        st.plotly_chart(fig, use_container_width=True)
        if out["warn_2d"]:
            st.warning(f"The first two components explain only {out['first_two']:.1%} of the variance. A 2D PCA plot can hide most of the structure.")
        else:
            st.success(f"The first two components explain {out['first_two']:.1%} of the variance.")


def render_workbench_complexity_curve(df: pd.DataFrame, target: str, features: list[str]) -> None:
    st.markdown("---")
    st.subheader("Bias-variance and double-descent curve")
    st.caption("Train and validation error are plotted against model complexity, including widths past the interpolation point.")
    if st.button("Plot complexity curve", key="dd_run"):
        try:
            curve = double_descent_curve(df[features], df[target])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=curve["complexity"], y=curve["train_mse"], name="Train error"))
            fig.add_trace(go.Scatter(x=curve["complexity"], y=curve["validation_mse"], name="Validation error"))
            fig.update_layout(title="Error against complexity", xaxis_title="Random-feature width", yaxis_title="MSE")
            st.plotly_chart(fig, use_container_width=True)
        except Exception as exc:
            st.error(str(exc))


def render_ml_validation_and_models(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    """Items 9-10 already sit above. This panel covers items 22-23 and 26-36, 38-39."""
    st.markdown("---")
    st.subheader("Train, validation, and one-use test split")
    st.caption("Change the model on the validation set. Score the test set only once.")
    if st.button("Make train / validation / test split", key="tvt_run"):
        X = df[features]
        y = df[target]
        strat = y if task == "classification" else None
        try:
            parts = train_val_test_split(X, y, stratify=strat)
        except ValueError:
            parts = train_val_test_split(X, y, stratify=None)
        st.session_state.tvt_split = {
            "train": len(parts[0]),
            "val": len(parts[1]),
            "test": len(parts[2]),
            "test_used": False,
        }
        st.session_state.tvt_parts = parts
    split_info = st.session_state.get("tvt_split")
    if split_info:
        st.write(split_info)
        if st.button("Score the test set once", key="tvt_score") and st.session_state.get("best_model") is not None:
            if split_info.get("test_used"):
                st.error("The test set was already scored. Make a new split before scoring again.")
            else:
                _, _, X_test, _, _, y_test = st.session_state.tvt_parts
                pred = st.session_state.best_model.predict(X_test)
                if task == "regression":
                    from sklearn.metrics import r2_score
                    st.metric("One-use test R²", f"{r2_score(y_test, pred):.4f}")
                else:
                    from sklearn.metrics import accuracy_score
                    le = st.session_state.get("label_encoder")
                    y_cmp = le.transform(y_test.astype(str)) if le is not None else y_test
                    st.metric("One-use test accuracy", f"{accuracy_score(y_cmp, pred):.4f}")
                split_info["test_used"] = True
                st.session_state.tvt_split = split_info

    st.subheader("Group holdout on any column")
    group_col = st.selectbox("Group column", list(df.columns), key="group_holdout_col")
    if st.button("Hold out whole groups", key="group_holdout_run"):
        train_idx, test_idx = group_holdout_split(df, group_col)
        overlap = set(df.loc[train_idx, group_col]) & set(df.loc[test_idx, group_col])
        st.write(f"Train rows {len(train_idx)}, test rows {len(test_idx)}. Groups on both sides: {len(overlap)}.")
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        from sklearn.metrics import accuracy_score, r2_score
        from modules.gap_ml_tools import _simple_pipe
        y = df[target]
        est = RandomForestClassifier(n_estimators=40, random_state=42) if task == "classification" else RandomForestRegressor(n_estimators=40, random_state=42)
        pipe = _simple_pipe(est, df[features])
        y_train = y.loc[train_idx].astype(str) if task == "classification" else y.loc[train_idx]
        pipe.fit(df.loc[train_idx, features], y_train)
        pred = pipe.predict(df.loc[test_idx, features])
        if task == "classification":
            st.metric("Group-holdout accuracy", f"{accuracy_score(y.loc[test_idx].astype(str), pred):.4f}")
        else:
            st.metric("Group-holdout R²", f"{r2_score(pd.to_numeric(y.loc[test_idx], errors='coerce'), pred):.4f}")

    st.subheader("Additional models")
    regression_models = [
        "Quantile regression",
        "GLM",
        "Zero-inflated regression",
        "NGBoost",
        "TabM",
        "Out-of-core random patches",
        "Cost-complexity pruning",
    ]
    classification_models = [
        "Naive Bayes",
        "Distance-weighted KNN",
        "Cost-complexity pruning",
        "Ordinal classification",
        "Focal loss",
    ]
    choices = regression_models if task == "regression" else classification_models
    model_name = st.selectbox("Model", choices, key="extra_model_name")
    params = {}
    if model_name == "Quantile regression":
        params["quantile"] = st.slider("Quantile", 0.05, 0.95, 0.5, 0.05, key="q_reg")
    if model_name == "GLM":
        params["family"] = st.selectbox("GLM family", ["poisson", "gamma", "gaussian"], key="glm_family")
        st.caption("Poisson fits counts. Gamma fits a positive target whose variance grows with the mean.")
    if model_name == "Cost-complexity pruning":
        params["ccp_alpha"] = st.slider("ccp_alpha", 0.0, 0.1, 0.01, 0.005, key="ccp_alpha")
    if model_name == "Distance-weighted KNN":
        params["k"] = st.slider("Neighbors", 1, 25, 7, key="knn_k")
    if model_name == "Focal loss":
        params["gamma"] = st.slider("Focal gamma", 0.0, 5.0, 2.0, 0.5, key="focal_gamma")
    if model_name == "NGBoost":
        st.caption("NGBoost returns a predictive distribution: a mean and a scale, not only a point estimate.")
    if model_name == "TabM":
        st.caption("TabM trains one shared MLP backbone with batch-ensemble members, then averages those members.")
    if model_name == "Out-of-core random patches":
        st.caption("The table is read in chunks. Each tree is fit on a row patch and a column patch from one chunk.")
    if model_name == "Ordinal classification":
        order_text = st.text_input("Class order, lowest to highest", value="", key="ordinal_order", help="Leave blank to infer numeric order, or low / medium / high.")
        if order_text.strip():
            params["class_order"] = [part.strip() for part in order_text.split(",") if part.strip()]
    if model_name == "Zero-inflated regression":
        st.caption("Classifies zero versus non-zero, then regresses only the non-zero rows.")
    if model_name == "Ordinal classification":
        st.caption("Ordered classes are fit as ordered labels, not unrelated categories.")
    if st.button("Fit selected model", key="extra_model_run"):
        try:
            y = df[target]
            if task == "classification":
                y = y.astype(str)
            result = fit_extra_model(model_name, df[features], y, task, **params)
            st.json({k: v for k, v in result.items() if k != "model"})
            st.session_state.extra_gap_model = result["model"]
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Random-forest tree pruning")
    if st.button("Prune forest trees by validation score", key="rf_prune_run"):
        model = st.session_state.get("best_model")
        try:
            from sklearn.model_selection import train_test_split
            X_train, X_val, y_train, y_val = train_test_split(df[features], df[target], test_size=0.25, random_state=42)
            y_prune = y_val
            if task == "classification":
                le = st.session_state.get("label_encoder")
                y_prune = le.transform(y_val.astype(str)) if le is not None else y_val
            pruned = prune_random_forest(model, X_val, y_prune, task)
            curve = pd.DataFrame(pruned["curve"])
            fig = px.line(curve, x="trees", y="score", title="Cumulative validation score by trees kept")
            st.plotly_chart(fig, use_container_width=True)
            st.session_state.best_model = pruned["model"]
            kept = pruned["model"].named_steps["model"].n_estimators if hasattr(pruned["model"], "named_steps") else pruned["model"].n_estimators
            st.success(f"Dropped the weaker trees. The stored forest now keeps {kept} trees.")
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Top-k accuracy")
    st.caption("For multiclass models, report whether the true class is among the top k probabilities.")
    if task == "classification" and st.session_state.get("best_model") is not None:
        k = st.slider("k", 1, 5, 2, key="topk_k")
        if st.button("Compute top-k accuracy", key="topk_run"):
            model = st.session_state.best_model
            if not hasattr(model, "predict_proba"):
                st.info("The current best model does not return probabilities.")
            else:
                from modules.gap_ml_tools import top_k_accuracy
                le = st.session_state.get("label_encoder")
                y = le.transform(df[target].astype(str)) if le is not None else df[target]
                proba = model.predict_proba(df[features])
                classes = getattr(model, "classes_", np.unique(y))
                kk = min(k, proba.shape[1])
                score = top_k_accuracy(y, proba, kk, classes=classes)
                st.metric(f"Top-{kk} accuracy", f"{score:.4f}")

    st.subheader("Calibration check and Platt scaling")
    if task == "classification" and st.session_state.get("best_model") is not None:
        if st.button("Check calibration and apply Platt scaling", key="platt_run"):
            try:
                from sklearn.model_selection import train_test_split
                le = st.session_state.get("label_encoder")
                y = pd.Series(le.transform(df[target].astype(str)) if le is not None else df[target], index=df.index)
                if y.nunique() != 2:
                    st.info("Platt scaling is applied to binary scores.")
                else:
                    X_cal, X_eval, y_cal, y_eval = train_test_split(df[features], y, test_size=0.3, random_state=42, stratify=y)
                    out = calibration_and_platt(st.session_state.best_model, X_cal, y_cal, X_eval, y_eval)
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(x=out["raw_mean"], y=out["raw_fraction"], name="Raw", mode="lines+markers"))
                    fig.add_trace(go.Scatter(x=out["platt_mean"], y=out["platt_fraction"], name="Platt", mode="lines+markers"))
                    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="Perfect", line=dict(dash="dash")))
                    fig.update_layout(title="Calibration", xaxis_title="Predicted probability", yaxis_title="Observed frequency")
                    st.plotly_chart(fig, use_container_width=True)
            except Exception as exc:
                st.error(str(exc))


def _workbench_split_key(df: pd.DataFrame, target: str, features: list[str], task: str) -> tuple:
    cols = [target, *[col for col in features if col in df.columns]]
    present = [col for col in cols if col in df.columns]
    digest = int(pd.util.hash_pandas_object(df.loc[:, present], index=True).sum()) if present else 0
    return (str(target), tuple(features), str(task), int(len(df)), digest, tuple(map(str, df.columns)))


def render_workbench_validation_gaps(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    """Items 22-25 and 31, 37 on the workbench."""
    st.markdown("---")
    st.subheader("Train, validation, and one-use test")
    st.caption("Use validation for model changes. Score the test set only once.")
    split_key = _workbench_split_key(df, target, features, task)
    if st.button("Create workbench split", key="wb_tvt_create"):
        try:
            X_labeled, y_labeled = labeled_xy(df[features], df[target], task)
            if len(y_labeled) < 3:
                st.error("Need at least 3 labeled rows to create a train, validation, and test split.")
            else:
                seed = int(st.session_state.get("wb_split_seed", 41)) + 1
                st.session_state.wb_tvt = train_val_test_split(X_labeled, y_labeled, random_state=seed)
                st.session_state.wb_split_seed = seed
                st.session_state.wb_tvt_key = split_key
                st.session_state.wb_test_used = False
                st.session_state.wb_model = None
        except ValueError as exc:
            st.error(str(exc))
    split = st.session_state.get("wb_tvt")
    split_matches = st.session_state.get("wb_tvt_key") == split_key
    if isinstance(split, tuple) and len(split) == 6 and not split_matches:
        st.info("The saved split does not match the current table, target, or features. Create a new workbench split.")
    if isinstance(split, tuple) and len(split) == 6 and split_matches:
        X_train, X_val, X_test, y_train, y_val, y_test = split
        st.write({"train": len(X_train), "validation": len(X_val), "test": len(X_test)})
        if st.button("Fit on train and score validation", key="wb_val_score"):
            from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
            from sklearn.metrics import accuracy_score, r2_score
            from modules.gap_ml_tools import _simple_pipe, preserve_class_labels
            est = RandomForestClassifier(n_estimators=40, random_state=42) if task == "classification" else RandomForestRegressor(n_estimators=40, random_state=42)
            pipe = _simple_pipe(est, X_train)
            y_fit = preserve_class_labels(y_train) if task == "classification" else y_train
            pipe.fit(X_train, y_fit)
            st.session_state.wb_model = pipe
            pred = pipe.predict(X_val)
            if task == "classification":
                st.metric("Validation accuracy", f"{accuracy_score(preserve_class_labels(y_val), pred):.4f}")
            else:
                st.metric("Validation R²", f"{r2_score(y_val, pred):.4f}")
        if st.button("Score the workbench test set once", key="wb_test_score"):
            if st.session_state.get("wb_test_used"):
                st.error("The test set was already scored. Make a new split before scoring again.")
            elif st.session_state.get("wb_model") is None:
                st.info("Fit on the training rows and read the validation score before the one-use test.")
            else:
                from sklearn.metrics import accuracy_score, r2_score
                from modules.gap_ml_tools import preserve_class_labels
                pred = st.session_state.wb_model.predict(X_test)
                if task == "classification":
                    st.metric("One-use test accuracy", f"{accuracy_score(preserve_class_labels(y_test), pred):.4f}")
                else:
                    st.metric("One-use test R²", f"{r2_score(y_test, pred):.4f}")
                st.session_state.wb_test_used = True

    st.subheader("Group holdout")
    group_col = st.selectbox("Any group column", list(df.columns), key="wb_group_col")
    if st.button("Split by group", key="wb_group_run"):
        tr, te = group_holdout_split(df, group_col)
        overlap = set(df.loc[tr, group_col]) & set(df.loc[te, group_col])
        st.write(f"{len(tr)} train rows, {len(te)} test rows. Groups on both sides: {len(overlap)}.")
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        from sklearn.metrics import accuracy_score, r2_score
        from modules.gap_ml_tools import _simple_pipe
        est = RandomForestClassifier(n_estimators=40, random_state=42) if task == "classification" else RandomForestRegressor(n_estimators=40, random_state=42)
        pipe = _simple_pipe(est, df[features])
        y_fit = df.loc[tr, target].astype(str) if task == "classification" else df.loc[tr, target]
        pipe.fit(df.loc[tr, features], y_fit)
        pred = pipe.predict(df.loc[te, features])
        if task == "classification":
            st.metric("Group-holdout accuracy", f"{accuracy_score(df.loc[te, target].astype(str), pred):.4f}")
        else:
            st.metric("Group-holdout R²", f"{r2_score(pd.to_numeric(df.loc[te, target], errors='coerce'), pred):.4f}")

    st.subheader("Null-model leakage test")
    if st.button("Fit shuffled target", key="null_run"):
        try:
            result = null_model_leakage_test(df[features], df[target], task)
            if result["leakage_suspected"]:
                st.warning(f"Shuffled-target score is still {result['null_score']:.3f}. Leakage is suspected.")
            else:
                st.success(f"Shuffled-target score is {result['null_score']:.3f}. No strong leakage signal.")
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Bayesian hyperparameter search")
    n_iter = st.slider("Bayesian iterations", 5, 25, 10, key="bayes_iter")
    if st.button("Run Bayesian search", key="bayes_run"):
        with st.spinner("Searching..."):
            try:
                result = bayesian_tune(df[features], df[target], task, n_iter=n_iter)
                st.success(f"Best CV score {result['best_score']:.4f}")
                st.json(result["best_params"])
            except Exception as exc:
                st.error(str(exc))

    st.subheader("Distance-weighted KNN and adaptive k")
    st.caption("Neighbors are weighted by distance. k shrinks when the neighbor set is mixed.")
    if task == "classification" and st.button("Fit adaptive KNN", key="wb_knn"):
        try:
            result = fit_extra_model("Distance-weighted KNN", df[features], df[target].astype(str), "classification")
            st.json({k: v for k, v in result.items() if k != "model"})
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Focal loss for imbalance")
    st.caption("Easy majority-class rows are down-weighted, in addition to SMOTE and class weights.")
    gamma = st.slider("Focal gamma", 0.0, 5.0, 2.0, 0.5, key="wb_focal")
    if task == "classification" and st.button("Train with focal weights", key="wb_focal_run"):
        try:
            result = fit_extra_model("Focal loss", df[features], df[target].astype(str), "classification", gamma=gamma)
            st.json({k: v for k, v in result.items() if k != "model"})
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Active-learning label queue")
    label_col = st.selectbox("Label column", list(df.columns), key="al_label")
    if st.button("Rank low-confidence rows", key="al_run"):
        from sklearn.ensemble import RandomForestClassifier
        labeled = df[df[label_col].notna()]
        unlabeled = df[df[label_col].isna()]
        if labeled.empty or unlabeled.empty:
            st.session_state.al_queue = None
            st.info("Need both labeled rows and rows with a blank label.")
        else:
            feats = [c for c in features if c != label_col]
            pipe_y = labeled[label_col].astype(str)
            numeric = labeled[feats].select_dtypes(include=np.number)
            if numeric.empty:
                st.session_state.al_queue = None
                st.info("Active learning needs numeric features.")
            else:
                clf = RandomForestClassifier(n_estimators=60, random_state=42)
                clf.fit(numeric.fillna(numeric.median()), pipe_y)
                proba = clf.predict_proba(unlabeled[numeric.columns].fillna(numeric.median()))
                queue = unlabeled.copy()
                queue["confidence"] = proba.max(axis=1)
                st.session_state.al_queue = queue.sort_values("confidence")
                st.session_state.al_label_col = label_col
    queue = st.session_state.get("al_queue")
    if queue is not None and not queue.empty:
        st.dataframe(queue.head(20), use_container_width=True)
        edit_idx = st.selectbox("Row to label", queue.head(20).index.tolist(), key="al_row")
        new_label = st.text_input("Label", key="al_new_label")
        if st.button("Save label", key="al_save") and new_label:
            updated = df.copy()
            updated.loc[edit_idx, st.session_state.get("al_label_col", label_col)] = new_label
            st.session_state.processed_df = updated
            st.session_state.al_queue = None
            st.success("Label saved. Rank the queue again before the next fit.")


def render_prediction_uncertainty(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Conformal prediction risk")
    st.caption("A single label or point value does not show how sure the model is.")
    model = st.session_state.get("best_model")
    features = st.session_state.get("ml_feature_names")
    target = st.session_state.get("ml_target_name")
    if model is None or not features or target not in df.columns:
        st.info("Train a model first.")
        return
    alpha = st.slider("Miscoverage", 0.05, 0.3, 0.1, 0.05, key="conformal_alpha")
    if st.button("Build conformal interval", key="conformal_run"):
        try:
            from sklearn.model_selection import train_test_split
            X_cal, X_new, y_cal, _ = train_test_split(df[features], df[target], test_size=0.3, random_state=42)
            if st.session_state.get("best_model_type") == "classification":
                from modules.gap_ml_tools import conformal_prediction_set
                le = st.session_state.get("label_encoder")
                y_cal_use = le.transform(y_cal.astype(str)) if le is not None else y_cal
                out = conformal_prediction_set(model, X_cal, y_cal_use, X_new.head(10), alpha=alpha)
                st.write(f"Prediction-set threshold: {out['radius']:.4f} at alpha {alpha}.")
                st.dataframe(pd.DataFrame({"prediction_set": [", ".join(s) for s in out["sets"]], "set_size": out["set_sizes"]}), use_container_width=True)
            else:
                out = conformal_interval(model, X_cal, y_cal, X_new.head(10), alpha=alpha)
                st.write(f"Interval radius: {out['radius']:.4f} at alpha {alpha}.")
                st.dataframe(pd.DataFrame({"prediction": out["prediction"], "lower": out["lower"], "upper": out["upper"]}), use_container_width=True)
        except Exception as exc:
            st.error(str(exc))


def render_domaining_cluster_gaps(df: pd.DataFrame) -> None:
    """Items 41-47, plus autoencoder review."""
    st.markdown("---")
    st.subheader("Further clustering and projection")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Columns", numeric, default=numeric[: min(4, len(numeric))], key="cluster_gap_cols")
    if len(cols) < 2:
        st.info("Select at least two numeric columns.")
        return

    k = st.slider("Clusters or components", 2, 8, 3, key="cluster_gap_k")
    c1, c2, c3 = st.columns(3)
    if c1.button("Gaussian mixture", key="gmm_run"):
        out = run_gmm(df, cols, n_components=k)
        st.write(f"Soft assignments. Mean top probability: {np.mean(out['max_probability']):.3f}")
        st.dataframe(pd.DataFrame({"row": out["index"], "cluster": out["labels"]}).head(20), use_container_width=True)
    if c2.button("Agglomerative clustering", key="agg_run"):
        out = run_agglomerative(df, cols, n_clusters=k)
        st.write(f"Connectivity clustering with {out['linkage']} linkage.")
        st.dataframe(pd.Series(out["labels"]).value_counts().rename("rows"), use_container_width=True)
    if c3.button("Breathing K-Means", key="breath_run"):
        out = run_breathing_kmeans(df, cols, n_clusters=k)
        st.write("Breathing K-Means split and merged clusters instead of only repeating random starts.")
        st.dataframe(pd.Series(out["labels"]).value_counts().rename("rows"), use_container_width=True)

    if st.button("Kernel PCA", key="kpca_run"):
        out = run_kernel_pca(df, cols)
        comp = pd.DataFrame(out["components"], columns=["KPC1", "KPC2"])
        st.plotly_chart(px.scatter(comp, x="KPC1", y="KPC2", title="Kernel PCA"), use_container_width=True)

    perplexity = st.slider("t-SNE perplexity", 5, 50, 30, key="tsne_perp")
    exaggeration = st.slider("t-SNE early exaggeration", 4, 24, 12, key="tsne_exag")
    if st.button("t-SNE view", key="tsne_run"):
        out = run_tsne(df, cols, perplexity=perplexity, early_exaggeration=exaggeration)
        comp = pd.DataFrame(out["components"], columns=["x", "y"])
        st.plotly_chart(px.scatter(comp, x="x", y="y", title="t-SNE"), use_container_width=True)
        st.warning("Projected shapes and gaps are not the original cluster geometry.")
    if st.button("UMAP view", key="umap_run"):
        out = run_umap_view(df, cols)
        comp = pd.DataFrame(out["components"], columns=["x", "y"])
        st.plotly_chart(px.scatter(comp, x="x", y="y", title=out["method"]), use_container_width=True)
        st.warning("A neighbor projection can show gaps that are not present in the original columns.")

    if st.button("Autoencoder reconstruction error", key="ae_run"):
        out = autoencoder_reconstruction(df, cols)
        st.metric("Mean reconstruction error", f"{out['mean_error']:.4f}")
        st.metric("Denoising error", f"{out['denoise_error']:.4f}")
        flagged = pd.DataFrame({"row": out["index"], "error": out["reconstruction_error"], "anomaly": out["anomaly"]})
        st.dataframe(flagged.sort_values("error", ascending=False).head(20), use_container_width=True, hide_index=True)

    eps = st.slider("DBSCAN++ eps", 0.2, 2.0, 0.8, key="dbpp_eps")
    if st.button("DBSCAN++", key="dbpp_run"):
        out = run_dbscan_pp(df, cols, eps=eps)
        st.write(f"Clusters: {out['n_clusters']}. Noise: {out['noise_points']}. Sampled rows: {out['sampled_rows']}.")


def render_visualization_embeddings(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("t-SNE and UMAP views")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Columns", numeric, default=numeric[: min(4, len(numeric))], key="viz_embed_cols")
    if len(cols) < 2:
        return
    if st.button("Show t-SNE", key="viz_tsne"):
        out = run_tsne(df, cols)
        comp = pd.DataFrame(out["components"], columns=["x", "y"])
        st.plotly_chart(px.scatter(comp, x="x", y="y", title="t-SNE"), use_container_width=True)
        st.warning("Projected shapes and gaps are not the original cluster geometry.")
    if st.button("Show UMAP", key="viz_umap"):
        out = run_umap_view(df, cols)
        comp = pd.DataFrame(out["components"], columns=["x", "y"])
        st.plotly_chart(px.scatter(comp, x="x", y="y", title=out["method"]), use_container_width=True)
        st.warning("A neighbor projection can show gaps that are not present in the original columns.")


def render_statistics_autoencoder(df: pd.DataFrame) -> None:
    st.subheader("Autoencoder outlier review")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cols = st.multiselect("Columns", numeric, default=numeric[: min(4, len(numeric))], key="stats_ae_cols")
    if st.button("Flag high reconstruction error", key="stats_ae_run") and len(cols) >= 2:
        out = autoencoder_reconstruction(df, cols)
        st.write(f"Anomaly cutoff: {out['cutoff']:.4f}")
        flagged = pd.DataFrame({"row": out["index"], "error": out["reconstruction_error"], "anomaly": out["anomaly"]})
        st.dataframe(flagged[flagged["anomaly"]], use_container_width=True, hide_index=True)


def render_monitoring_gaps(reference_df: pd.DataFrame, current_df: pd.DataFrame, features: list[str]) -> None:
    from modules.model_monitoring import bhattacharyya_distance, feature_drift_report, multivariate_covariate_shift
    from modules.gap_plots import ks_plot_data

    st.markdown("---")
    st.subheader("KS plot")
    if features:
        col = st.selectbox("Feature for KS plot", features, key="mon_ks_col")
        if st.button("Draw monitoring KS plot", key="mon_ks_run"):
            data = ks_plot_data(reference_df[col], current_df[col])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=data["x"], y=data["cdf_a"], name="Reference"))
            fig.add_trace(go.Scatter(x=data["x"], y=data["cdf_b"], name="Current"))
            if data["gap_x"] is not None:
                fig.add_vline(x=data["gap_x"], line_dash="dash", annotation_text=f"gap {data['gap']:.3f}")
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Bhattacharyya distance")
    if features and st.button("Score Bhattacharyya distance", key="bhatt_run"):
        rows = [{"feature": col, "bhattacharyya": bhattacharyya_distance(reference_df[col], current_df[col])} for col in features]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.subheader("Multivariate covariate-shift check")
    st.caption("Reconstruction error can rise even when each feature's own distribution looks unchanged.")
    if features and st.button("Check joint shift", key="multi_shift_run"):
        try:
            result = multivariate_covariate_shift(reference_df, current_df, features)
            st.json(result)
            if result["shift_detected"]:
                st.warning("Current reconstruction error is well above the reference loss.")
            else:
                st.success("Joint reconstruction error is close to the reference.")
        except Exception as exc:
            st.error(str(exc))

    st.subheader("Shadow, canary, A/B, and interleaved tests")
    mode = st.radio("Production test", ["Shadow", "Canary", "A/B", "Interleaved"], horizontal=True, key="prod_test_mode")
    st.caption("Shadow logs the candidate without replacing the current model. Canary and A/B score only a slice of new rows. Interleaved alternates rows.")
    target_options = [c for c in current_df.columns if pd.api.types.is_numeric_dtype(current_df[c])]
    if target_options:
        target = st.selectbox("Comparison target", target_options, key="prod_target_pick")
        if st.button("Compare candidate with current model", key="prod_compare"):
            from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
            from sklearn.metrics import mean_absolute_error
            X = current_df[features].select_dtypes(include=np.number).fillna(0)
            y = pd.to_numeric(current_df[target], errors="coerce")
            mask = y.notna()
            X, y = X.loc[mask], y.loc[mask]
            ref_X = reference_df[features].select_dtypes(include=np.number).fillna(0)
            ref_y = pd.to_numeric(reference_df[target], errors="coerce") if target in reference_df.columns else None
            if len(X) < 10 or ref_y is None or ref_y.notna().sum() < 10:
                st.info("Need more numeric rows, and the target must be present in the reference table.")
            else:
                ref_mask = ref_y.notna()
                saved = st.session_state.get("best_model")
                saved_features = st.session_state.get("ml_feature_names") or []
                if saved is not None and list(saved_features) == list(features):
                    current = saved
                    current_pred_all = np.asarray(current.predict(current_df.loc[mask, features]), dtype=float)
                else:
                    current = RandomForestRegressor(n_estimators=40, random_state=42).fit(ref_X.loc[ref_mask], ref_y.loc[ref_mask])
                    current_pred_all = current.predict(X)
                candidate = GradientBoostingRegressor(random_state=42).fit(ref_X.loc[ref_mask], ref_y.loc[ref_mask])
                candidate_pred_all = candidate.predict(X)
                if mode == "Shadow":
                    scored = pd.DataFrame({"current": current_pred_all, "candidate": candidate_pred_all})
                    st.session_state.shadow_candidate_scores = scored
                    st.dataframe(scored.head(20), use_container_width=True)
                    st.success("Candidate scores were logged. The current model was not replaced.")
                elif mode == "Canary":
                    slice_n = max(1, len(X) // 10)
                    st.metric("Canary candidate MAE", f"{mean_absolute_error(y.iloc[:slice_n], candidate_pred_all[:slice_n]):.4f}")
                    st.metric("Canary current MAE", f"{mean_absolute_error(y.iloc[:slice_n], current_pred_all[:slice_n]):.4f}")
                elif mode == "A/B":
                    half = len(X) // 2
                    st.metric("A current MAE", f"{mean_absolute_error(y.iloc[:half], current_pred_all[:half]):.4f}")
                    st.metric("B candidate MAE", f"{mean_absolute_error(y.iloc[half:], candidate_pred_all[half:]):.4f}")
                else:
                    st.metric("Interleaved current MAE", f"{mean_absolute_error(y.iloc[::2], current_pred_all[::2]):.4f}")
                    st.metric("Interleaved candidate MAE", f"{mean_absolute_error(y.iloc[1::2], candidate_pred_all[1::2]):.4f}")


def render_graph_features(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Graph degree and centrality features")
    st.caption("Use this when the table can be read as nodes and edges.")
    cols = list(df.columns)
    source = st.selectbox("Source column", cols, key="graph_src")
    target = st.selectbox("Target column", cols, index=min(1, len(cols) - 1), key="graph_tgt")
    if st.button("Add graph features", key="graph_run"):
        import networkx as nx
        graph = nx.from_pandas_edgelist(df, source=source, target=target, create_using=nx.DiGraph)
        degree = dict(graph.degree())
        in_degree = dict(graph.in_degree())
        out_degree = dict(graph.out_degree())
        between = nx.betweenness_centrality(graph)
        close = nx.closeness_centrality(graph)
        try:
            eigen = nx.eigenvector_centrality(graph, max_iter=200)
        except Exception:
            eigen = {node: np.nan for node in graph.nodes}
        out = df.copy()
        out["graph_degree"] = out[source].map(degree)
        out["graph_in_degree"] = out[source].map(in_degree)
        out["graph_out_degree"] = out[source].map(out_degree)
        out["graph_betweenness"] = out[source].map(between)
        out["graph_closeness"] = out[source].map(close)
        out["graph_eigenvector"] = out[source].map(eigen)
        st.session_state.processed_df = out
        st.success("Added degree and centrality columns for the source node.")
        st.dataframe(out[[source, "graph_degree", "graph_betweenness", "graph_closeness", "graph_eigenvector"]].head(20), use_container_width=True)


def render_confounder_review(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Confounder review")
    st.caption("Compare an association with and without a control column before treating a correlation as a cause.")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if len(numeric) < 3:
        st.info("Need at least three numeric columns.")
        return
    x = st.selectbox("Association column", numeric, key="conf_x")
    y = st.selectbox("Outcome column", [c for c in numeric if c != x], key="conf_y")
    control = st.selectbox("Control column", [c for c in numeric if c not in (x, y)], key="conf_c")
    if st.button("Compare association", key="conf_run"):
        pair = df[[x, y, control]].dropna()
        raw = float(pair[x].corr(pair[y]))
        # Partial correlation via residual regression.
        from sklearn.linear_model import LinearRegression
        rx = pair[x] - LinearRegression().fit(pair[[control]], pair[x]).predict(pair[[control]])
        ry = pair[y] - LinearRegression().fit(pair[[control]], pair[y]).predict(pair[[control]])
        partial = float(pd.Series(rx).corr(pd.Series(ry)))
        st.metric("Correlation", f"{raw:.3f}")
        st.metric("Correlation after control", f"{partial:.3f}")
        if abs(partial) < abs(raw) * 0.5:
            st.warning("The association weakens after the control. The control may explain part of the raw correlation.")
        else:
            st.info("The association stays similar after the control.")


def render_onnx_export() -> None:
    st.subheader("ONNX export")
    model = st.session_state.get("best_model")
    features = st.session_state.get("ml_feature_names") or []
    if model is None:
        st.info("Train a model first.")
        return
    if st.button("Export fitted pipeline to ONNX", key="onnx_run"):
        try:
            from modules.gap_ml_tools import export_pipeline_onnx, score_onnx
            frame = st.session_state.get("processed_df")
            if frame is None:
                frame = st.session_state.get("df")
            if frame is None or not features:
                st.error("Train a model on the current table before exporting.")
            else:
                sample = frame[features].head(8)
                onnx_bytes = export_pipeline_onnx(model, sample)
                scored = score_onnx(onnx_bytes, sample)
                st.session_state.onnx_bytes = onnx_bytes
                st.success(f"Exported {len(onnx_bytes)} bytes and scored {len(scored)} rows with ONNX Runtime.")
        except Exception as exc:
            st.error(f"ONNX export failed: {exc}")
    if st.session_state.get("onnx_bytes"):
        st.download_button("Download ONNX", data=st.session_state.onnx_bytes, file_name="danalytica_model.onnx")


def render_dataset_snapshot_note() -> None:
    st.caption("Saving an experiment also stores the dataset snapshot used for that run, not only a hash.")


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

