"""Streamlit panels for the 22 analysis methods. Existing pages call these."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules.danalytica_methods import (
    acf_pacf_values,
    add_missing_indicators,
    balanced_shap_background,
    breusch_pagan_ols,
    cohens_d,
    consensus_outlier_review,
    cooks_distance_ols,
    cramers_v,
    expanding_window_cv,
    fisher_exact_table,
    group_kfold_cv,
    iterative_impute_columns,
    knn_impute_columns,
    levene_spread_check,
    modified_zscore_outliers,
    mutual_info_ranking,
    permutation_group_test,
    rfecv_score_curve,
    robust_scale_columns,
    transform_column,
    tukey_after_anova,
    validation_decision_threshold,
)
from modules.feature_engineering import FeatureEngineer
from modules.time_series_forecasting import backtest_forecast


def _active_df(df: pd.DataFrame | None = None) -> pd.DataFrame | None:
    if df is not None:
        return df
    if st.session_state.get("processed_df") is not None:
        return st.session_state.processed_df
    return st.session_state.get("df")


def render_cleaning_methods(df: pd.DataFrame) -> None:
    """Missing-value fills, indicators, consensus outliers, and modified z-scores."""
    st.markdown("---")
    st.subheader("Neighbor and model imputation")
    st.caption("KNN fills a missing assay from similar rows. Iterative imputation models each incomplete column from the others. Fit on the columns being cleaned, and leave the modeling target out.")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if numeric:
        impute_cols = st.multiselect("Columns to impute", numeric, default=numeric[: min(4, len(numeric))], key="adv_impute_cols")
        exclude_target = st.selectbox("Modeling target to leave unchanged (optional)", ["(none)"] + list(df.columns), key="adv_impute_target")
        method = st.radio("Imputation", ["K-nearest neighbors", "Iterative"], horizontal=True, key="adv_impute_method")
        if method == "K-nearest neighbors":
            k = st.slider("Neighbors", 1, 15, 5, key="adv_impute_k")
        else:
            sample_rows = st.slider("Rows used to fit the iterative model", 50, 2000, 400, 50, key="adv_impute_sample")
        if st.button("Apply advanced imputation", key="adv_impute_run") and impute_cols:
            cols = [c for c in impute_cols if c != exclude_target]
            try:
                if method == "K-nearest neighbors":
                    filled = knn_impute_columns(df, cols, n_neighbors=k)
                else:
                    filled = iterative_impute_columns(df, cols, sample_rows=sample_rows)
                if exclude_target != "(none)":
                    filled[exclude_target] = df[exclude_target]
                st.session_state.processed_df = filled
                from ui.data_prep_panels import record_prep_step
                record_prep_step({
                    "op": "knn_impute" if method == "K-nearest neighbors" else "iterative_impute",
                    "columns": cols,
                    "exclude_target": None if exclude_target == "(none)" else exclude_target,
                    "n_neighbors": int(k) if method == "K-nearest neighbors" else None,
                    "sample_rows": None if method == "K-nearest neighbors" else int(sample_rows),
                })
                remaining = int(filled[cols].isna().sum().sum())
                st.success(f"Imputed {cols}. Remaining missing values in those columns: {remaining}.")
            except Exception as exc:
                st.error(str(exc))

    st.subheader("Missing-value indicators")
    st.caption("A 0/1 column records that an assay was not run. That fact can itself predict the target.")
    miss_cols = st.multiselect(
        "Columns that need a missing indicator",
        list(df.columns),
        default=[c for c in df.columns if df[c].isna().any()][:6],
        key="miss_ind_cols",
    )
    if st.button("Add missing indicators", key="miss_ind_run") and miss_cols:
        out, added = add_missing_indicators(df, miss_cols)
        st.session_state.processed_df = out
        from ui.data_prep_panels import record_prep_step
        record_prep_step({"op": "missing_indicators", "columns": miss_cols})
        st.success(f"Added {added}")

    st.subheader("Consensus outlier review")
    st.caption("IQR, modified z-score, Isolation Forest, and local outlier factor each flag rows. Consensus marks the rows several methods agree on.")
    if numeric:
        out_cols = st.multiselect("Columns for consensus review", numeric, default=numeric[: min(5, len(numeric))], key="cons_cols")
        contamination = st.slider("Contamination quota", 0.01, 0.2, 0.05, 0.01, key="cons_contam")
        min_methods = st.slider("Methods that must agree", 2, 4, 2, key="cons_agree")
        if st.button("Run consensus outlier review", key="cons_run") and out_cols:
            try:
                result = consensus_outlier_review(df, out_cols, contamination=contamination, min_methods=min_methods)
                st.warning(result["iqr_multiple_column_note"])
                st.caption(result["contamination_note"])
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric("IQR, any column", result["n_iqr_any"])
                c2.metric("IQR, two columns", result["n_iqr_two_columns"])
                c3.metric("Modified z", result["n_modified_z"])
                c4.metric("Isolation Forest", result["n_isolation_forest"])
                c5.metric("Consensus", result["n_consensus"])
                flagged = result["table"][result["table"]["consensus"]].copy()
                st.dataframe(flagged.head(40), use_container_width=True)
            except Exception as exc:
                st.error(str(exc))

        st.subheader("Modified z-score outliers")
        z_col = st.selectbox("Column for the modified z-score", numeric, key="clean_z_col")
        if st.button("Flag modified z-score outliers", key="clean_z_run"):
            report = modified_zscore_outliers(df[z_col])
            if report["warning"]:
                st.warning(report["warning"])
            else:
                st.write(f"Median {report['median']:.4g}, MAD {report['mad']:.4g}. Flagged {report['n_flagged']} values beyond {report['threshold']}.")
                flagged_idx = report["flags"][report["flags"]].index
                st.dataframe(df.loc[flagged_idx, [z_col]].head(40), use_container_width=True)


def render_statistics_descriptive_methods(df: pd.DataFrame) -> None:
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if not numeric:
        return
    st.markdown("---")
    st.subheader("Modified z-score")
    st.caption("Distance from the median, scaled by the median absolute deviation. A cutoff of 3.5 stays usable when a few extreme assays inflate the ordinary standard deviation.")
    col = st.selectbox("Column", numeric, key="stats_z_col")
    if st.button("Compute modified z-scores", key="stats_z_run"):
        report = modified_zscore_outliers(df[col])
        if report["warning"]:
            st.warning(report["warning"])
        else:
            st.metric("Flagged", report["n_flagged"])
            preview = pd.DataFrame({"value": df[col], "modified_z": report["scores"], "flagged": report["flags"]})
            st.dataframe(preview.sort_values("modified_z", key=lambda s: s.abs(), ascending=False).head(30), use_container_width=True)


def render_hypothesis_followups(
    df: pd.DataFrame,
    test_type: str,
    numeric_var: str | None = None,
    group_var: str | None = None,
    groups: list | None = None,
    chi2: float | None = None,
    contingency: pd.DataFrame | None = None,
    expected=None,
) -> None:
    """Levene, Tukey, effect size, and Fisher beside the existing test result."""
    if test_type in ["Two-sample t-test (Independent)", "Paired t-test", "Mann-Whitney U test", "Welch's t-test"] and groups is not None and len(groups) == 2:
        st.markdown("#### Spread check and effect size")
        try:
            levene = levene_spread_check(groups[0], groups[1], center="median")
            st.write(f"Levene test (median center): statistic {levene['statistic']:.4f}, p-value {levene['p_value']:.4g}.")
            if levene["equal_spread"]:
                st.success(levene["advice"])
            else:
                st.warning(levene["advice"])
        except Exception as exc:
            st.info(f"Levene test not available: {exc}")
        try:
            effect = cohens_d(groups[0], groups[1])
            st.metric("Cohen's d", f"{effect['cohens_d']:.3f}", effect["magnitude"])
            st.caption("A small p-value can still be a small practical difference. Cohen's d is the mean gap in pooled standard-deviation units.")
        except Exception as exc:
            st.info(f"Cohen's d not available: {exc}")

    if test_type in ["ANOVA (one-way)", "Kruskal-Wallis test"] and groups is not None and len(groups) >= 2:
        st.markdown("#### Spread check")
        try:
            levene = levene_spread_check(*groups, center="median")
            st.write(f"Levene test (median center): statistic {levene['statistic']:.4f}, p-value {levene['p_value']:.4g}.")
            if levene["equal_spread"]:
                st.success(levene["advice"])
            else:
                st.warning(levene["advice"])
        except Exception as exc:
            st.info(f"Levene test not available: {exc}")
        if test_type == "ANOVA (one-way)" and numeric_var and group_var:
            st.markdown("#### Tukey comparisons")
            try:
                tukey = tukey_after_anova(df[numeric_var], df[group_var])
                st.caption("Adjusted p-values and simultaneous confidence intervals for each group pair.")
                st.dataframe(tukey["table"], use_container_width=True, hide_index=True)
            except Exception as exc:
                st.info(f"Tukey comparisons not available: {exc}")

    if test_type == "Chi-square test" and contingency is not None and chi2 is not None:
        n = int(contingency.to_numpy().sum())
        effect = cramers_v(chi2, n, contingency.shape[0], contingency.shape[1])
        st.metric("Cramér's V", f"{effect['cramers_v']:.3f}", effect["magnitude"])
        st.caption("Cramér's V is the association strength. A small p-value on a large table can still be a weak association.")
        low_expected = expected is not None and np.any(np.asarray(expected) < 5)
        if contingency.shape == (2, 2):
            st.markdown("#### Fisher's exact test")
            if low_expected:
                st.warning("An expected count is below 5, so Fisher's exact test is the safer check on this 2×2 table.")
            try:
                fisher = fisher_exact_table(contingency.to_numpy())
                st.write(f"Odds ratio {fisher['odds_ratio']:.4g}, p-value {fisher['p_value']:.4g}.")
            except Exception as exc:
                st.info(f"Fisher's exact test not available: {exc}")
        elif low_expected:
            st.warning("An expected count is below 5. Fisher's exact test is available when both variables have two levels.")


def render_hypothesis_extra_tests(df: pd.DataFrame) -> None:
    """Permutation test and a standalone Fisher / Levene / Tukey path on the hypothesis tab."""
    st.markdown("---")
    st.subheader("Permutation test for a group difference")
    st.caption("Shuffle the group labels and count how often the shuffled difference is at least as large as the observed one.")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
    if numeric and cat_cols:
        value_col = st.selectbox("Numeric variable", numeric, key="perm_value")
        group_col = st.selectbox("Grouping variable (2 groups)", cat_cols, key="perm_group")
        statistic = st.radio("Statistic", ["mean", "median"], horizontal=True, key="perm_stat")
        n_perm = st.slider("Permutations", 200, 4000, 1000, 100, key="perm_n")
        repeat_col = st.selectbox("Repeated-sample column (optional)", ["(none)"] + list(df.columns), key="perm_repeat")
        if repeat_col != "(none)" and df[repeat_col].duplicated().any():
            st.warning("Rows repeat on that column, so they are not exchangeable. A shuffle of individual rows can make the p-value look too small.")
        if st.button("Run permutation test", key="perm_run"):
            grouped = df[[value_col, group_col]].dropna().groupby(group_col)[value_col]
            groups = [g for _, g in grouped]
            if len(groups) != 2:
                st.error(f"This permutation test needs exactly 2 groups. Found {len(groups)}.")
            else:
                result = permutation_group_test(groups[0], groups[1], statistic=statistic, n_perm=n_perm)
                st.metric("Observed difference", f"{result['observed_difference']:.4g}")
                st.metric("Permutation p-value", f"{result['p_value']:.4g}")
                st.caption(result["exchangeability_note"])

    st.subheader("Fisher's exact test")
    if len(cat_cols) >= 2:
        left = st.selectbox("First categorical variable", cat_cols, key="fisher_left")
        right = st.selectbox("Second categorical variable", [c for c in cat_cols if c != left], key="fisher_right")
        if st.button("Run Fisher's exact test", key="fisher_run"):
            table = pd.crosstab(df[left], df[right])
            st.dataframe(table, use_container_width=True)
            if table.shape != (2, 2):
                st.info("Fisher's exact test is offered for a 2×2 table. Collapse levels or use chi-square for a larger table.")
            else:
                result = fisher_exact_table(table.to_numpy())
                st.write(f"Odds ratio {result['odds_ratio']:.4g}, p-value {result['p_value']:.4g}.")


def render_transform_methods(df: pd.DataFrame, column: str) -> None:
    st.markdown("---")
    st.subheader("Yeo-Johnson and quantile transforms")
    st.caption("Yeo-Johnson works with zeros and negative values. A quantile map pulls ranks onto a normal or uniform shape when outliers dominate, and it is hard to reverse.")
    method = st.radio("Transform", ["Yeo-Johnson", "Quantile to normal", "Quantile to uniform"], horizontal=True, key="yj_method")
    if st.button("Apply transform", key="yj_run"):
        key = {"Yeo-Johnson": "yeo-johnson", "Quantile to normal": "quantile-normal", "Quantile to uniform": "quantile-uniform"}[method]
        result = transform_column(df[column], key)
        st.session_state.stats_transform_preview = result["values"]
        if result.get("lambda") is not None:
            st.write(f"Yeo-Johnson lambda: {result['lambda']:.4g}")
        st.caption(result["note"])
        preview = pd.DataFrame({"original": df[column], "transformed": result["values"]}).dropna().head(20)
        st.dataframe(preview, use_container_width=True)
        fig = px.histogram(result["values"].dropna(), title=f"{column} after {method}")
        st.plotly_chart(fig, use_container_width=True)
    if st.button("Store transformed column on the working table", key="yj_store"):
        key = {"Yeo-Johnson": "yeo-johnson", "Quantile to normal": "quantile-normal", "Quantile to uniform": "quantile-uniform"}[method]
        fe = FeatureEngineer(st.session_state.get("processed_df", df))
        fe.add_transformed_column(column, key)
        out, applied = fe.build()
        st.session_state.processed_df = out
        st.success(f"Added {applied}")


def render_ols_extra_diagnostics(model) -> None:
    st.markdown("---")
    st.subheader("Cook's distance")
    cooks = cooks_distance_ols(model)
    st.write(f"{cooks['n_above_guide']} row(s) sit above the 4/n guide of {cooks['guide']:.4g}. {cooks['note']}")
    ordered = cooks["table"].copy()
    if hasattr(model.resid, "index"):
        ordered = ordered.set_index("row").reindex(model.resid.index).reset_index()
    fig = go.Figure(go.Scatter(x=np.arange(len(ordered)), y=ordered["cooks_distance"], mode="markers", name="Cook's distance"))
    fig.add_hline(y=cooks["guide"], line_dash="dash", annotation_text="4/n")
    fig.update_layout(title="Cook's distance", xaxis_title="Fitted row", yaxis_title="Cook's distance")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(cooks["table"].head(20), use_container_width=True, hide_index=True)

    st.subheader("Breusch-Pagan test")
    bp = breusch_pagan_ols(model)
    st.write(f"LM statistic {bp['lm_statistic']:.4f}, p-value {bp['lm_pvalue']:.4g}.")
    if bp["constant_variance"]:
        st.success(bp["note"])
    else:
        st.warning(bp["note"])


def render_acf_pacf(series: pd.Series, key_prefix: str = "acf") -> None:
    st.subheader("ACF and PACF")
    st.caption("ACF is how the series relates to its own lags. PACF is the direct lag relationship after shorter lags are removed. Use the charts to choose an ARIMA order instead of leaving (1, 1, 1).")
    nlags = st.slider("Lags", 5, 40, 20, key=f"{key_prefix}_lags")
    if st.button("Plot ACF and PACF", key=f"{key_prefix}_run"):
        try:
            result = acf_pacf_values(series, nlags=nlags)
            lags = result["lags"]
            acf_fig = go.Figure()
            acf_fig.add_trace(go.Bar(x=lags, y=result["acf"], name="ACF"))
            conf = np.asarray(result["acf_conf"])
            acf_fig.add_trace(go.Scatter(x=lags, y=conf[:, 0] - np.asarray(result["acf"]), mode="lines", line=dict(width=0), showlegend=False))
            acf_fig.add_trace(go.Scatter(x=lags, y=conf[:, 1] - np.asarray(result["acf"]), mode="lines", fill="tonexty", name="95% band", line=dict(width=0)))
            acf_fig.update_layout(title="Autocorrelation", xaxis_title="Lag", yaxis_title="ACF")
            st.plotly_chart(acf_fig, use_container_width=True)
            pacf_fig = go.Figure()
            pacf_fig.add_trace(go.Bar(x=lags, y=result["pacf"], name="PACF"))
            pacf_fig.update_layout(title="Partial autocorrelation", xaxis_title="Lag", yaxis_title="PACF")
            st.plotly_chart(pacf_fig, use_container_width=True)
        except Exception as exc:
            st.error(str(exc))


def render_statistics_timeseries_methods(df: pd.DataFrame) -> None:
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if not numeric:
        return
    st.markdown("---")
    col = st.selectbox("Series for ACF and PACF", numeric, key="stats_acf_col")
    render_acf_pacf(df[col], key_prefix="stats_acf")


def render_feature_engineering_methods(df: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Robust scaling, transforms, ranking, and elimination")
    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if numeric:
        st.markdown("**Robust scaling**")
        st.caption("Median and IQR scaling keeps a few extreme rows from setting the scale. Group-wise scaling fits that scale separately inside each ore type or plant.")
        scale_cols = st.multiselect("Columns", numeric, default=numeric[: min(4, len(numeric))], key="fe_robust_cols")
        group_options = ["(none)"] + [c for c in df.columns if c not in scale_cols]
        group_col = st.selectbox("Scale inside each group", group_options, key="fe_robust_group")
        if st.button("Add robust-scaled columns", key="fe_robust_run") and scale_cols:
            out, added = robust_scale_columns(
                st.session_state.get("processed_df", df),
                scale_cols,
                group_col=None if group_col == "(none)" else group_col,
            )
            st.session_state.processed_df = out
            st.success(f"Added {added}")

        st.markdown("**Store a Yeo-Johnson or quantile column**")
        t_col = st.selectbox("Column to transform", numeric, key="fe_tf_col")
        t_method = st.selectbox("Transform", ["yeo-johnson", "quantile-normal", "quantile-uniform"], key="fe_tf_method")
        if "quantile" in t_method:
            st.caption("A quantile map is hard to reverse.")
        if st.button("Add transformed column", key="fe_tf_run"):
            fe = FeatureEngineer(st.session_state.get("processed_df", df))
            fe.add_transformed_column(t_col, t_method)
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.success(f"Added {applied}")

    st.markdown("**Mutual-information ranking**")
    target = st.selectbox("Target", list(df.columns), key="fe_mi_target")
    feature_pool = [c for c in numeric if c != target]
    if st.button("Rank features by mutual information", key="fe_mi_run") and feature_pool:
        y = df[target]
        task = "classification" if (y.dtype == object or str(y.dtype) == "category" or y.nunique() <= 12) else "regression"
        ranking = mutual_info_ranking(df[feature_pool], y, task=task)
        st.dataframe(ranking, use_container_width=True, hide_index=True)
        fig = px.bar(ranking, x="mutual_information", y="feature", orientation="h", title="Mutual information")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Recursive feature elimination**")
    st.caption("The selector is fit inside the training folds. The curve shows holdout score against the number of features kept.")
    rfe_target = st.selectbox("Target for elimination", list(df.columns), key="fe_rfe_target")
    rfe_features = st.multiselect("Candidate features", [c for c in numeric if c != rfe_target], default=[c for c in numeric if c != rfe_target][:8], key="fe_rfe_feats")
    if st.button("Run elimination curve", key="fe_rfe_run") and len(rfe_features) >= 2:
        y = df[rfe_target]
        task = "classification" if (y.dtype == object or str(y.dtype) == "category" or y.nunique() <= 12) else "regression"
        try:
            result = rfecv_score_curve(df[rfe_features], y, task=task)
            fig = px.line(result["curve"], x="n_features", y="holdout_score", markers=True, title="Holdout score by features kept")
            st.plotly_chart(fig, use_container_width=True)
            st.write(f"Selected {result['n_features_selected']} features on {result['rows_used']} rows: {result['kept']}")
        except Exception as exc:
            st.error(str(exc))


def render_ml_feature_ranking(df: pd.DataFrame, target: str) -> None:
    st.markdown("**Mutual-information feature ranking**")
    st.caption("Use this ranking to choose model columns. It scores curved relationships that Pearson correlation misses.")
    numeric = [c for c in df.select_dtypes(include=np.number).columns if c != target]
    if st.button("Rank candidate features", key="ml_mi_run") and numeric:
        y = df[target]
        task = "classification" if st.session_state.get("_ml_task") == "Classification" else "regression"
        ranking = mutual_info_ranking(df[numeric], y, task=task)
        st.dataframe(ranking, use_container_width=True, hide_index=True)


def ml_missing_indicator_control() -> bool:
    return st.checkbox(
        "Add missing-value indicators in the numeric imputer",
        value=False,
        key="_ml_missing_indicators",
        help="The imputer then records which numeric values were missing.",
    )


def render_ml_group_kfold(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    st.markdown("---")
    st.subheader("Group k-fold cross-validation")
    st.caption("Every row of a plant, campaign, or batch stays inside one fold. The score is the average across folds, not a single group holdout.")
    group_col = st.selectbox("Group column", [c for c in df.columns if c != target], key="ml_gkf_col")
    n_splits = st.slider("Folds", 2, 8, 4, key="ml_gkf_splits")
    if st.button("Run group k-fold", key="ml_gkf_run"):
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        from sklearn.impute import SimpleImputer
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler

        y = df[target].astype(str) if task == "classification" else pd.to_numeric(df[target], errors="coerce")
        X = df[features]
        numeric = X.select_dtypes(include=np.number)
        if numeric.empty:
            st.error("Group k-fold on this page uses the numeric features.")
            return
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", RandomForestClassifier(n_estimators=40, random_state=42) if task == "classification" else RandomForestRegressor(n_estimators=40, random_state=42)),
        ])
        try:
            result = group_kfold_cv(pipe, numeric, y, df[group_col], n_splits=n_splits, task=task)
            st.metric(result["metric"], f"{result['mean']:.4f}", f"± {result['std']:.4f}")
            st.dataframe(pd.DataFrame(result["folds"]), use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(str(exc))


def shap_background_controls(task: str):
    options = ["Column mean", "Random sample"]
    if task == "classification":
        options.append("Balanced class sample")
    choice = st.radio("SHAP background", options, horizontal=True, key="shap_bg_choice")
    st.caption("The base value is the prediction on the chosen background. A balanced sample keeps a rare class from being compared only with the majority.")
    return choice


def build_shap_background(choice: str, transformed: np.ndarray, y_sample: pd.Series | None, feature_count: int):
    if choice == "Column mean" or y_sample is None:
        return np.nanmean(transformed, axis=0)
    frame = pd.DataFrame(transformed)
    if choice == "Balanced class sample":
        background = balanced_shap_background(frame, y_sample.reset_index(drop=True), per_class=6)
        return background.to_numpy(dtype=float)
    take = min(16, len(frame))
    return frame.sample(n=take, random_state=42).to_numpy(dtype=float)


def render_workbench_cv_methods(df: pd.DataFrame, target: str, features: list[str], task: str, X: pd.DataFrame, y: pd.Series, pipe) -> None:
    st.markdown("**Expanding-window and group k-fold**")
    extra = st.radio(
        "Additional validation",
        ["None", "Expanding-window CV", "Group k-fold"],
        horizontal=True,
        key="wb_extra_cv",
    )
    if extra == "Expanding-window CV":
        time_cols = list(df.columns)
        time_col = st.selectbox("Time or order column", time_cols, key="wb_tscv_time")
        n_splits = st.slider("Expanding windows", 2, 8, 4, key="wb_tscv_splits")
        if st.button("Run expanding-window CV", key="wb_tscv_run"):
            try:
                y_fit = y.astype(str) if task == "classification" else y
                result = expanding_window_cv(pipe, X, y_fit, n_splits=n_splits, task=task, time_order=df[time_col])
                st.metric(result["metric"], f"{result['mean']:.4f}", f"± {result['std']:.4f}")
                st.caption("Each fold trains only on earlier rows, using the existing time-series split helper.")
                st.dataframe(pd.DataFrame(result["folds"]), use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(str(exc))
    elif extra == "Group k-fold":
        group_col = st.selectbox("Group column", list(df.columns), key="wb_gkf_col")
        n_splits = st.slider("Group folds", 2, 8, 4, key="wb_gkf_splits")
        if st.button("Run group k-fold CV", key="wb_gkf_run"):
            try:
                y_fit = y.astype(str) if task == "classification" else y
                result = group_kfold_cv(pipe, X, y_fit, df[group_col], n_splits=n_splits, task=task)
                st.metric(result["metric"], f"{result['mean']:.4f}", f"± {result['std']:.4f}")
                st.dataframe(pd.DataFrame(result["folds"]), use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(str(exc))


def render_workbench_threshold(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    if task != "classification":
        return
    st.markdown("---")
    st.subheader("Validation-set decision threshold")
    st.caption("Sweep the probability cutoff on a validation split and keep the cutoff that maximizes F1 or recall. The test rows stay unused. 0.5 is rarely the useful cutoff on an imbalanced target.")
    metric = st.radio("Choose the cutoff by", ["f1", "recall"], horizontal=True, key="wb_thr_metric")
    if st.button("Sweep validation threshold", key="wb_thr_run"):
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.model_selection import train_test_split
        from ui.comprehensive_pages import _build_simple_pipe

        y = df[target].astype(str)
        if y.nunique() != 2:
            st.info("Threshold sweep is for a binary target.")
            return
        X_train, X_temp, y_train, y_temp = train_test_split(df[features], y, test_size=0.4, random_state=42, stratify=y)
        X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp)
        pipe = _build_simple_pipe(RandomForestClassifier(n_estimators=80, random_state=42), X_train)
        pipe.fit(X_train, y_train)
        classes = list(pipe.named_steps["model"].classes_)
        positive = classes[-1]
        proba = pipe.predict_proba(X_val)[:, classes.index(positive)]
        y_bin = (y_val == positive).astype(int)
        result = validation_decision_threshold(y_bin, proba, metric=metric)
        st.metric("Chosen cutoff", f"{result['best_threshold']:.2f}")
        st.write(f"Validation F1 {result['best_f1']:.3f}, recall {result['best_recall']:.3f}. {result['note']}")
        curve = pd.DataFrame(result["curve"])
        fig = px.line(curve, x="threshold", y=["f1", "recall"], title="Validation threshold sweep")
        st.plotly_chart(fig, use_container_width=True)
        test_proba = pipe.predict_proba(X_test)[:, classes.index(positive)]
        test_pred = np.where(test_proba >= result["best_threshold"], positive, classes[0])
        from sklearn.metrics import f1_score
        st.caption(f"Held-out test F1 at that cutoff, scored once: {f1_score(y_test, test_pred, pos_label=positive):.3f}. Test rows were not used to choose the cutoff.")


def render_workbench_rfe(df: pd.DataFrame, target: str, features: list[str], task: str) -> None:
    st.markdown("---")
    st.subheader("Recursive feature elimination")
    st.caption("Weak features are dropped one step at a time. The selector is fit inside the training folds.")
    if st.button("Plot elimination score curve", key="wb_rfe_run") and len(features) >= 2:
        numeric = [c for c in features if pd.api.types.is_numeric_dtype(df[c])]
        if len(numeric) < 2:
            st.info("Elimination needs at least two numeric features.")
            return
        try:
            result = rfecv_score_curve(df[numeric], df[target], task=task)
            fig = px.line(result["curve"], x="n_features", y="holdout_score", markers=True, title="Holdout score by features kept")
            st.plotly_chart(fig, use_container_width=True)
            st.write(f"Kept {result['kept']}")
        except Exception as exc:
            st.error(str(exc))


def render_forecast_methods(df: pd.DataFrame, series_col: str) -> None:
    st.markdown("---")
    render_acf_pacf(df[series_col], key_prefix="fc_acf")
    st.subheader("Forecast interval coverage")
    st.caption("On the backtest, report the share of held-out points that fell inside the stated interval, and the average interval width.")
    method = st.radio("Backtest method", ["ARIMA", "Exponential Smoothing"], horizontal=True, key="fc_cov_method")
    horizon = st.slider("Held-out periods", 3, 12, 6, key="fc_cov_h")
    if st.button("Score interval coverage", key="fc_cov_run"):
        try:
            order = (
                int(st.session_state.get("fc_arima_p", 1)),
                int(st.session_state.get("fc_arima_d", 1)),
                int(st.session_state.get("fc_arima_q", 1)),
            )
            bt = backtest_forecast(
                df[series_col],
                horizon=horizon,
                method="arima" if method == "ARIMA" else "exp",
                order=order,
                seasonal_periods=st.session_state.get("_forecast_sp", 12),
            )
            st.metric("Coverage", f"{bt['coverage']:.1%}")
            st.metric("Mean interval width", f"{bt['mean_interval_width']:.4g}")
            st.metric("Backtest MAE", f"{bt['mae']:.4f}")
            if method == "ARIMA":
                st.caption(f"Backtest ARIMA order: {bt.get('order')}")
            st.write(f"{bt['n_inside']} of {horizon} held-out points fell inside the interval.")
        except Exception as exc:
            st.error(str(exc))
