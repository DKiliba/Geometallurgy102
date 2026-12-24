"""Streamlit UI pages for comprehensive analytics extensions."""

from __future__ import annotations

import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from modules.data_profiling import generate_data_profile, profile_quality_score
from modules.model_validation import cross_validate_model, learning_curve_data, block_holdout_split, time_holdout_split
from modules.hyperparameter_tuning import automl_lite, tune_model
from modules.feature_engineering import FeatureEngineer, auto_feature_engineering
from modules.time_series_forecasting import forecast_arima, forecast_exponential_smoothing, backtest_forecast
from modules.unsupervised_learning import run_pca, run_kmeans, run_dbscan, assign_domains_to_dataframe
from modules.metallurgical_response import (
    PERCENTAGE_BOUND_NOTE,
    default_scenarios,
    fit_recovery_response,
    outside_bound_warning,
    scenario_compare,
)
from modules.grade_tonnage import (
    analysis_options,
    cutoff_sensitivity,
    grade_tonnage_curve,
    guess_grade_column,
    guess_recovery_column,
    guess_tonnage_column,
    infer_parameter_kind,
    mean_axis_title,
    resolve_parameter,
)
from ui.theme import apply_plotly_theme
from modules.spatial_ml import add_spatial_features, spatial_block_cv_groups
from modules.mass_balance import mass_balance_check, accounting_summary, two_product_balance
from modules.experiment_tracking import ExperimentTracker
from modules.class_imbalance import analyze_imbalance, apply_smote, evaluate_classification, get_class_weights
from modules.workflow_templates import list_templates, get_template, WORKFLOW_TEMPLATES
from modules.model_monitoring import feature_drift_report, model_performance_decay


def _get_df():
    if "processed_df" in st.session_state and st.session_state.processed_df is not None:
        return st.session_state.processed_df
    if "df" in st.session_state and st.session_state.df is not None:
        return st.session_state.df
    return None


def _build_simple_pipe(estimator, X):
    num = X.select_dtypes(include=np.number).columns.tolist()
    cat = [c for c in X.columns if c not in num]
    pre = ColumnTransformer([
        ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num),
        ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), cat),
    ])
    return Pipeline([("preprocess", pre), ("model", estimator)])


def render_data_profile_panel(df: pd.DataFrame, expanded: bool = False):
    """Inline profile panel for upload page."""
    profile = generate_data_profile(df)
    with st.expander("📋 Automated Data Profile", expanded=expanded):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Quality Score", f"{profile['quality_score']}/100")
        c2.metric("Rows", profile["shape"]["rows"])
        c3.metric("Columns", profile["shape"]["columns"])
        c4.metric("Duplicates", profile["duplicate_rows"])
        st.dataframe(pd.DataFrame(profile["column_profiles"]), use_container_width=True)
        if profile["high_correlation_pairs"]:
            st.markdown("**High correlation pairs (|r| ≥ 0.85)**")
            st.dataframe(pd.DataFrame(profile["high_correlation_pairs"]), use_container_width=True)
        from ui.gap_panels import render_profile_leaky_flags
        render_profile_leaky_flags(df)
        st.session_state.data_profile = profile
        st.session_state.suggested_ml_target = profile["suggested_targets"][0] if profile["suggested_targets"] else None
        st.session_state.suggested_ml_features = profile["suggested_features"]


def page_workflow_templates():
    st.header("Workflows")
    st.markdown("Guided analysis paths for common geometallurgy tasks.")
    templates = list_templates()
    cols = st.columns(2)
    for i, tmpl in enumerate(templates):
        with cols[i % 2]:
            full = get_template(tmpl["id"])
            with st.container():
                st.subheader(full["title"])
                st.caption(full["description"])
                for step in full["steps"]:
                    st.markdown(f"- {step}")
                if st.button(f"Start: {tmpl['title']}", key=f"wf_{tmpl['id']}"):
                    st.session_state.active_workflow = tmpl["id"]
                    st.session_state.current_page = full["suggested_pages"][0] if full["suggested_pages"] else st.session_state.current_page
                    st.success(f"Workflow activated: {full['title']}")
                    st.rerun()


def page_feature_engineering():
    st.header("Feature engineering")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    numeric = df.select_dtypes(include=np.number).columns.tolist()
    tab1, tab2, tab3 = st.tabs(["Manual", "Auto Pipeline", "Applied Features"])

    with tab1:
        cols = st.multiselect("Numeric columns", numeric, default=numeric[:5])
        lags = st.multiselect("Lag periods", [1, 3, 7, 14, 30], default=[1, 3, 7])
        windows = st.multiselect("Rolling windows", [7, 14, 30], default=[7, 14])
        fe = FeatureEngineer(df)
        if st.button("Add lags & rolling"):
            fe.add_lags(cols, lags).add_rolling(cols, windows)
            out, applied = fe.build()
            st.session_state.processed_df = out
            st.session_state.feature_engineering_log = applied
            st.success(f"Added {len(applied)} features")

        st.markdown("**Interaction pairs**")
        pairs = fe.suggest_interactions(5)
        selected_pairs = st.multiselect("Pairs", [f"{a} × {b}" for a, b in pairs])
        if st.button("Add interactions") and selected_pairs:
            parsed = [tuple(s.split(" × ")) for s in selected_pairs]
            fe2 = FeatureEngineer(st.session_state.processed_df if "processed_df" in st.session_state else df)
            fe2.add_interactions(parsed)
            out, applied = fe2.build()
            st.session_state.processed_df = out
            st.success(f"Added interactions: {applied}")

    with tab2:
        time_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c]) or "date" in c.lower()]
        time_col = st.selectbox("Time column (optional)", ["None"] + time_cols)
        if st.button("Run Auto Feature Engineering", type="primary"):
            result = auto_feature_engineering(df, time_col=None if time_col == "None" else time_col)
            st.session_state.processed_df = result["dataframe"]
            st.session_state.feature_engineering_log = result["new_features"]
            st.success(f"Created {len(result['new_features'])} features; removed {len(result['removed_low_variance']) + len(result['removed_high_correlation'])} redundant columns")

    with tab3:
        log = st.session_state.get("feature_engineering_log", [])
        st.write(f"**{len(log)} engineered features**")
        if log:
            st.dataframe(pd.DataFrame({"feature": log}), use_container_width=True)

    from ui.gap_panels import render_feature_engineering_gaps
    render_feature_engineering_gaps(_get_df())
    from ui.gap_panels import render_graph_features
    render_graph_features(_get_df())
    from ui.method_panels import render_feature_engineering_methods
    render_feature_engineering_methods(_get_df())


def page_ml_workbench():
    st.header("Model workbench")
    st.caption("Cross-validation, hyperparameter tuning, AutoML, imbalance handling, experiment tracking")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    cols = df.columns.tolist()
    target = st.selectbox("Target", cols, index=cols.index(st.session_state.suggested_ml_target) if st.session_state.get("suggested_ml_target") in cols else 0)
    features = st.multiselect("Features", [c for c in cols if c != target], default=st.session_state.get("suggested_ml_features", [])[:8] or [c for c in cols if c != target][:5])
    if not features:
        st.info("Select features.")
        return

    y = df[target]
    from modules.gap_ml_tools import infer_supervised_task
    task = infer_supervised_task(y)
    X = df[features]

    tab_cv, tab_tune, tab_automl, tab_imb, tab_exp = st.tabs([
        "Cross-Validation", "Hyperparameter Tuning", "AutoML-lite", "Class Imbalance", "Experiments"
    ])

    with tab_cv:
        split_mode = st.radio("Validation strategy", ["K-Fold CV", "Time holdout", "Block holdout"])
        from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
        est = RandomForestClassifier(n_estimators=100, random_state=42) if task == "classification" else RandomForestRegressor(n_estimators=100, random_state=42)
        pipe = _build_simple_pipe(est, X)

        if st.button("Run Cross-Validation", type="primary"):
            if split_mode == "K-Fold CV":
                cv_result = cross_validate_model(pipe, X, y, task=task, n_splits=5)
                st.subheader("CV Metrics (95% CI)")
                for metric, vals in cv_result["metrics"].items():
                    st.metric(metric.upper(), f"{vals['mean']:.4f}", f"± {vals['std']:.4f}")
                    st.caption(f"95% CI: [{vals['ci95_low']:.4f}, {vals['ci95_high']:.4f}]")
                st.session_state.last_cv_result = cv_result
            elif split_mode == "Time holdout":
                time_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c]) or "date" in c.lower()]
                if not time_cols:
                    st.error("No datetime column for time holdout.")
                else:
                    tc = st.selectbox("Time column", time_cols, key="cv_time_col")
                    tr_idx, te_idx = time_holdout_split(df, tc)
                    pipe.fit(X.loc[tr_idx], y.loc[tr_idx])
                    y_pred = pipe.predict(X.loc[te_idx])
                    st.success(f"Time holdout: train={len(tr_idx)}, test={len(te_idx)}")
                    if task == "regression":
                        from sklearn.metrics import r2_score, mean_absolute_error
                        st.metric("R²", f"{r2_score(y.loc[te_idx], y_pred):.4f}")
                        st.metric("MAE", f"{mean_absolute_error(y.loc[te_idx], y_pred):.4f}")
            else:
                block_cols = [c for c in df.columns if any(k in c.lower() for k in ("block", "domain", "hole", "sample_id"))]
                if not block_cols:
                    st.error("No block/domain column found. Use K-Fold or add a block ID column.")
                else:
                    bc = st.selectbox("Block column", block_cols, key="cv_block_col")
                    tr_idx, te_idx = block_holdout_split(df, bc)
                    pipe.fit(X.loc[tr_idx], y.loc[tr_idx])
                    y_pred = pipe.predict(X.loc[te_idx])
                    st.success(f"Block holdout: train={len(tr_idx)}, test={len(te_idx)}")

        from ui.method_panels import render_workbench_cv_methods
        render_workbench_cv_methods(df, target, features, task, X, y, pipe)

        if st.button("Generate Learning Curve"):
            lc = learning_curve_data(pipe, X, y, task=task)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=lc["train_sizes"], y=lc["train_scores_mean"], name="Train", error_y=dict(array=lc["train_scores_std"])))
            fig.add_trace(go.Scatter(x=lc["train_sizes"], y=lc["val_scores_mean"], name="Validation", error_y=dict(array=lc["val_scores_std"])))
            fig.update_layout(title="Learning Curve", xaxis_title="Training size", yaxis_title=lc["scoring"])
            st.plotly_chart(fig, use_container_width=True)

    with tab_tune:
        n_iter = st.slider("Search iterations", 5, 50, 15)
        if st.button("Run Hyperparameter Tuning", type="primary"):
            with st.spinner("Tuning..."):
                result = tune_model(X, y, task=task, n_iter=n_iter)
            if result["best"]:
                st.success(f"Best: {result['best']['model']} (CV={result['best']['cv_score']:.4f})")
                st.json(result["best"]["best_params"])
                st.dataframe(pd.DataFrame(result["results"]), use_container_width=True)
                st.session_state.best_model = result["best"]["pipeline"]
                st.session_state.best_model_type = task

    with tab_automl:
        if st.button("Run AutoML-lite", type="primary"):
            with st.spinner("AutoML running..."):
                out = automl_lite(df, target, features)
            st.success(f"Task: {out['task']} | Features: {len(out['features'])}")
            if out.get("best"):
                st.dataframe(pd.DataFrame(out["results"]), use_container_width=True)
                st.session_state.best_model = out["best"]["pipeline"]
                st.session_state.best_model_type = out["task"]

    with tab_imb:
        if task != "classification":
            st.info("Imbalance tools apply to classification tasks.")
        else:
            info = analyze_imbalance(y.astype(str))
            st.json(info)
            if info["is_imbalanced"]:
                st.warning(f"Imbalanced dataset (ratio {info['imbalance_ratio']}:1)")
            use_smote = st.checkbox("Apply SMOTE before training")
            if st.button("Analyze & Train with class weights"):
                from sklearn.ensemble import RandomForestClassifier
                weights = get_class_weights(y.astype(str))
                st.write("Class weights:", weights)
                if use_smote:
                    try:
                        Xs, ys = apply_smote(X, y.astype(str))
                        st.success(f"SMOTE: {len(y)} → {len(ys)} samples")
                        pipe = _build_simple_pipe(RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced"), Xs)
                        from sklearn.model_selection import train_test_split
                        Xtr, Xte, ytr, yte = train_test_split(Xs, ys, test_size=0.2, random_state=42, stratify=ys)
                        pipe.fit(Xtr, ytr)
                        ev = evaluate_classification(yte, pipe.predict(Xte))
                        st.text(ev["report"])
                    except Exception as e:
                        st.error(str(e))
            from ui.method_panels import render_workbench_threshold
            render_workbench_threshold(df, target, features, task)

    with tab_exp:
        tracker = ExperimentTracker()
        exp_name = st.text_input("Experiment name", value=f"run_{pd.Timestamp.now().strftime('%H%M%S')}")
        if st.button("Save current best model to experiments") and st.session_state.get("best_model"):
            metrics = st.session_state.get("last_cv_result", {}).get("metrics", {"note": "saved from workbench"})
            exp_id = tracker.save_experiment(
                name=exp_name, metrics=metrics, features=features, target=target,
                task=task, model=st.session_state.best_model, df=df,
            )
            st.success(f"Saved experiment {exp_id}")
            st.caption("The dataset snapshot for this run was stored with the experiment.")
        from ui.gap_panels import render_dataset_snapshot_note
        render_dataset_snapshot_note()
        exps = tracker.list_experiments()
        if not exps.empty:
            st.dataframe(exps, use_container_width=True)
            compare_ids = st.multiselect("Compare experiments", exps["id"].tolist())
            if compare_ids:
                st.dataframe(tracker.compare_experiments(compare_ids), use_container_width=True)

    from ui.gap_panels import render_workbench_complexity_curve, render_workbench_validation_gaps
    render_workbench_complexity_curve(df, target, features)
    render_workbench_validation_gaps(df, target, features, task)
    from ui.method_panels import render_workbench_rfe
    render_workbench_rfe(df, target, features, task)


def page_forecasting():
    st.header("Forecasting")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    numeric = df.select_dtypes(include=np.number).columns.tolist()
    series_col = st.selectbox("Series to forecast", numeric)
    horizon = st.slider("Forecast horizon", 3, 60, 12)
    method = st.radio("Method", ["ARIMA", "Exponential Smoothing"])
    arima_order = (1, 1, 1)
    if method == "ARIMA":
        c_p, c_d, c_q = st.columns(3)
        arima_order = (
            int(c_p.number_input("ARIMA p", min_value=0, max_value=5, value=1, key="fc_arima_p")),
            int(c_d.number_input("ARIMA d", min_value=0, max_value=2, value=1, key="fc_arima_d")),
            int(c_q.number_input("ARIMA q", min_value=0, max_value=5, value=1, key="fc_arima_q")),
        )
        st.caption("Choose p and q from the ACF and PACF charts below rather than leaving the order at (1, 1, 1).")

    if st.button("Generate Forecast", type="primary"):
        series = df[series_col]
        try:
            if method == "ARIMA":
                result = forecast_arima(series, horizon=horizon, order=arima_order)
            else:
                sp = st.session_state.get("_forecast_sp", 12)
                result = forecast_exponential_smoothing(series, horizon=horizon, seasonal_periods=sp)
            hist = result["history"]
            fig = go.Figure()
            fig.add_trace(go.Scatter(y=hist, name="History", mode="lines"))
            fc_idx = list(range(len(hist), len(hist) + len(result["forecast"])))
            fig.add_trace(go.Scatter(x=fc_idx, y=result["forecast"], name="Forecast", mode="lines+markers"))
            if "lower" in result:
                fig.add_trace(go.Scatter(x=fc_idx, y=result["upper"], line=dict(width=0), showlegend=False))
                fig.add_trace(go.Scatter(x=fc_idx, y=result["lower"], fill="tonexty", name="95% CI"))
            fig.update_layout(title=f"{series_col} Forecast ({result['method']})", xaxis_title="Period", yaxis_title=series_col)
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(str(e))

    if st.button("Backtest last N periods"):
        try:
            bt = backtest_forecast(
                df[series_col],
                horizon=min(horizon, 10),
                method="arima" if method == "ARIMA" else "exp",
                order=arima_order,
                seasonal_periods=st.session_state.get("_forecast_sp", 12),
            )
            st.metric("Backtest MAE", f"{bt['mae']:.4f}")
            st.metric("Backtest RMSE", f"{bt['rmse']:.4f}")
            if method == "ARIMA":
                st.caption(f"Backtest ARIMA order: {bt.get('order')}")
            if bt.get("coverage") is not None:
                st.metric("Interval coverage", f"{bt['coverage']:.1%}")
                st.metric("Mean interval width", f"{bt['mean_interval_width']:.4g}")
                st.caption(f"{bt.get('n_inside', 0)} held-out points fell inside the stated interval.")
        except Exception as e:
            st.error(str(e))

    from ui.method_panels import render_forecast_methods
    render_forecast_methods(df, series_col)


def page_domaining():
    st.header("Domaining")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    numeric = df.select_dtypes(include=np.number).columns.tolist()
    features = st.multiselect("Variables for clustering", numeric, default=numeric[:5])
    tab_pca, tab_km, tab_db = st.tabs(["PCA", "K-Means Domains", "DBSCAN"])

    with tab_pca:
        n_pc = st.slider("Components", 2, min(5, len(features)), 2)
        if st.button("Run PCA") and len(features) >= 2:
            pca_out = run_pca(df, features, n_pc)
            comp_df = pd.DataFrame(pca_out["components"], columns=[f"PC{i+1}" for i in range(n_pc)])
            fig = px.scatter(comp_df, x="PC1", y="PC2", title="PCA Scatter")
            st.plotly_chart(fig, use_container_width=True)
            st.bar_chart(pd.Series(pca_out["explained_variance_ratio"], index=[f"PC{i+1}" for i in range(n_pc)]))

    with tab_km:
        k = st.slider("Clusters", 2, 10, 3)
        if st.button("Run K-Means", type="primary"):
            km = run_kmeans(df, features, n_clusters=k)
            st.metric("Silhouette Score", f"{km['silhouette']:.3f}" if km["silhouette"] else "N/A")
            st.dataframe(km["cluster_profiles"], use_container_width=True)
            out = assign_domains_to_dataframe(df, km["labels"], km["index"])
            st.session_state.processed_df = out
            st.success("Domain labels added as `ore_domain` column")

    with tab_db:
        eps = st.slider("DBSCAN eps", 0.1, 2.0, 0.5)
        min_s = st.slider("Min samples", 2, 20, 5)
        if st.button("Run DBSCAN"):
            db = run_dbscan(df, features, eps=eps, min_samples=min_s)
            st.write(f"Clusters: {db['n_clusters']}, Noise points: {db['noise_points']}")

    from ui.gap_panels import render_domaining_sparse_projection, render_domaining_plot_gaps
    render_domaining_sparse_projection(df)
    render_domaining_plot_gaps(df)
    from ui.gap_panels import render_domaining_cluster_gaps
    render_domaining_cluster_gaps(df)


def page_metallurgical_response():
    st.header("Response modeling")
    st.caption(
        "This page fits a polynomial of the selected response on the selected predictors. "
        "It is not the two-product recovery formula."
    )
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    numeric = df.select_dtypes(include=np.number).columns.tolist()
    if not numeric:
        st.warning("The loaded table has no numeric column.")
        return
    recovery_names = [c for c in numeric if "recovery" in str(c).lower()]
    default_index = numeric.index(recovery_names[0]) if recovery_names else 0
    response_col = st.selectbox("Response", numeric, index=default_index)
    predictor_options = [c for c in numeric if c != response_col]
    predictors = st.multiselect(
        "Predictors",
        predictor_options,
        default=predictor_options[:3],
        key=f"met_predictors_{response_col}",
    )
    degree = st.slider("Polynomial degree", 1, 3, 2)

    if st.button("Fit Response Surface", type="primary") and predictors:
        result = fit_recovery_response(df, response_col, predictors, poly_degree=degree)
        r1, r2, r3 = st.columns(3)
        r1.metric("In-sample R²", f"{result['r2']:.4f}")
        r2.metric("Holdout R²", "n/a" if result.get("holdout_r2") is None else f"{result['holdout_r2']:.4f}")
        r3.metric("MAE", f"{result['mae']:.4f}")
        if result.get("is_percentage") and result.get("holdout_outside_0_100"):
            st.warning(
                f"{result['holdout_outside_0_100']} holdout predictions fall outside 0–100. "
                "The polynomial surface can leave that range."
            )
        terms = [f"{coef:.4g}·{name}" for name, coef in result.get("coefficients", {}).items()]
        if terms:
            st.caption(
                f"Equation: {response_col} = {' + '.join(terms)} + {result['intercept']:.4g}. "
                "Holdout R² uses a 20% split, then the surface is refit on every row for the scenarios below."
            )
        st.session_state.met_response_model = result["model"]
        st.session_state.met_predictors = predictors

        st.markdown("**Scenario comparison**")
        baseline, scenarios = default_scenarios(df, predictors)
        comp = scenario_compare(
            result["model"],
            predictors,
            baseline,
            scenarios,
            bound_0_100=bool(result.get("is_percentage")),
        )
        if result.get("is_percentage"):
            st.caption(PERCENTAGE_BOUND_NOTE)
        warning = outside_bound_warning(comp)
        if warning:
            st.warning(warning)
        st.dataframe(comp, use_container_width=True)


def _option_index(options, value) -> int:
    try:
        return list(options).index(value)
    except ValueError:
        return 0


def _kriged_value_frame(geo: dict) -> pd.DataFrame | None:
    """One row per finite kriged cell, named with the estimated variable."""
    grid = (geo or {}).get("grid") or {}
    estimate = grid.get("estimate")
    if estimate is None:
        return None
    values = np.asarray(estimate, dtype=float).ravel()
    values = values[np.isfinite(values)]
    if values.size == 0:
        return None
    name = ((geo.get("study") or {}).get("variable")) or "estimate"
    return pd.DataFrame({str(name): values})


def page_grade_tonnage():
    st.header("Cutoff analysis")
    st.caption(
        "Choose grade, recovery, or any other numeric column. "
        "Set the share of that parameter you want to keep. "
        "The cutoff is the value where the retained share is closest to your target."
    )
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    geo = st.session_state.get("geo_result") or {}
    kriged_table = geo.get("tonnage")
    kriged_frame = _kriged_value_frame(geo)
    if kriged_table:
        variable = ((geo.get("study") or {}).get("variable")) or "the estimated variable"
        st.subheader("Kriged estimate")
        st.dataframe(pd.DataFrame(kriged_table), use_container_width=True, hide_index=True)
        st.caption(
            f"This table is the kriged estimate of {variable}. "
            "Tonnes are estimated cells or blocks. It is not the sample curve below unless you select kriged estimate as the curve support."
        )

    support = "sample"
    if kriged_table or kriged_frame is not None:
        support_label = st.radio(
            "Curve support",
            ["Sample support", "Kriged estimate"],
            horizontal=True,
            key="gt_support",
            help="Sample support uses the loaded table. Kriged estimate uses the kriged cell or block values from Geostatistics.",
        )
        support = "kriged" if support_label == "Kriged estimate" else "sample"
        if support == "kriged" and kriged_frame is None:
            st.warning("Kriged cell values are not stored yet. The curve below stays on sample support. Fit Geostatistics first if you want the kriged curve.")
            support = "sample"

    work = df
    tonnage_name = None
    if support == "kriged":
        work = kriged_frame
        parameter = work.columns[0]
        kind = infer_parameter_kind(parameter)
        st.info(f"The curve uses the kriged estimate of {parameter}. Each cell counts equally.")
    else:
        numeric = df.select_dtypes(include=np.number).columns.tolist()
        if not numeric:
            st.warning("The loaded table has no numeric column to cut off.")
            return
        analysis = st.selectbox(
            "Analysis",
            analysis_options(numeric),
            key="gt_analysis",
            help="Grade-tonnage and Recovery-tonnage are cutoff studies. Any other choice cuts off that column.",
        )
        if analysis == "Grade-tonnage":
            guessed = guess_grade_column(numeric) or numeric[0]
            parameter = st.selectbox(
                "Grade column",
                numeric,
                index=_option_index(numeric, guessed),
                key="gt_grade_column",
            )
            kind = "grade"
        elif analysis == "Recovery-tonnage":
            guessed = guess_recovery_column(numeric)
            if guessed is None:
                st.caption("No column name looks like recovery. Choose the recovery column.")
                guessed = numeric[0]
            parameter = st.selectbox(
                "Recovery column",
                numeric,
                index=_option_index(numeric, guessed),
                key="gt_recovery_column",
            )
            kind = "recovery"
        else:
            parameter, kind = resolve_parameter(analysis, None, numeric)
            st.caption(f"Cutoff parameter: {parameter}. Rows at or above the cutoff are kept.")
        tonnage_options = ["None"] + [col for col in numeric if col != parameter]
        guessed_tonnage = guess_tonnage_column(numeric, parameter) or "None"
        tonnage_choice = st.selectbox(
            "Tonnage column (optional)",
            tonnage_options,
            index=_option_index(tonnage_options, guessed_tonnage),
            key="gt_tonnage_column",
        )
        tonnage_name = None if tonnage_choice == "None" else tonnage_choice

    target = st.slider(
        "Target retention (%)",
        50,
        99,
        90,
        key="gt_target_retention",
        help="Share of parameter × tonnes to keep at or above the cutoff. For grade, that share is contained metal.",
    )

    gt = grade_tonnage_curve(work, parameter, tonnage_name)
    if gt.empty:
        st.warning(f"{parameter} has no numeric values to cut off.")
        return

    sens = cutoff_sensitivity(
        gt,
        target,
        parameter_name=parameter,
        parameter_kind=kind,
        support=support,
        tonnage_col=tonnage_name,
    )
    if sens.get("explanation"):
        st.info(sens["explanation"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Cutoff", f"{sens['recommended_cutoff']:.4g}")
    c2.metric("Tonnes above cutoff", f"{sens['tonnage_pct']:.1f}%")
    c3.metric(mean_axis_title(kind, parameter), f"{sens['mean_value']:.4g}")
    retained_label = "Metal retained" if kind == "grade" else "Parameter retained"
    c4.metric(retained_label, f"{sens['contained_pct']:.1f}%")

    fig = make_subplot_fig(gt, parameter, kind, support, sens.get("recommended_cutoff"))
    st.plotly_chart(fig, use_container_width=True)
    support_caption = "Kriged estimate" if support == "kriged" else "Sample support"
    st.caption(f"Curve support: {support_caption}. The dashed line is the cutoff for the {target}% retention target.")

    value_label = mean_axis_title(kind, parameter).replace("Average ", "")
    display = gt.loc[:, ["cutoff", "tonnage", "tonnage_pct", "mean_value", "contained", "contained_pct"]].rename(columns={
        "cutoff": f"Cutoff ({parameter})",
        "tonnage": "Tonnes",
        "tonnage_pct": "Tonnes %",
        "mean_value": f"Average {value_label}",
        "contained": f"{value_label} × tonnes",
        "contained_pct": "Retained %",
    })
    st.dataframe(display, use_container_width=True, hide_index=True)
    st.session_state.grade_tonnage_curve = gt
    st.session_state.grade_tonnage_cutoff = sens


def make_subplot_fig(gt, parameter_name, parameter_kind="parameter", support="sample", cutoff=None):
    mean_col = "mean_value" if "mean_value" in gt.columns else "grade"
    mean_name = mean_axis_title(parameter_kind, parameter_name)
    support_label = "kriged estimate" if support == "kriged" else "sample support"
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=gt["cutoff"], y=gt["tonnage_pct"], name="Tonnes retained %", line=dict(color="#0369A1", width=3)), secondary_y=False)
    fig.add_trace(go.Scatter(x=gt["cutoff"], y=gt[mean_col], name=mean_name, line=dict(color="#C2410C", width=3)), secondary_y=True)
    apply_plotly_theme(fig)
    fig.update_yaxes(title_text="Tonnes retained %", secondary_y=False)
    fig.update_yaxes(title_text=mean_name, secondary_y=True)
    fig.update_xaxes(title_text=f"Cutoff on {parameter_name}")
    fig.update_layout(title=f"{parameter_name} cutoff curve ({support_label})")
    if cutoff is not None:
        fig.add_vline(
            x=float(cutoff),
            line_dash="dash",
            line_color="#000000",
            annotation_text="Cutoff",
            annotation_font_color="#000000",
            annotation_position="top right",
        )
    return fig


def page_spatial_ml():
    st.header("Spatial machine learning")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    cols = df.columns.tolist()
    numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
    x_choices = [c for c in cols if c.lower() in ("x", "east", "easting")] or numeric_cols or cols
    y_choices = [c for c in cols if c.lower() in ("y", "north", "northing")] or numeric_cols or cols
    x_col = st.selectbox("X coordinate", x_choices)
    y_index = 1 if y_choices == x_choices and len(y_choices) > 1 else 0
    y_col = st.selectbox("Y coordinate", y_choices, index=y_index)
    value_col = st.selectbox("Value column", numeric_cols or cols)
    n_neighbors = st.slider("Neighborhood size", 3, 20, 5)

    def _numeric_coordinates() -> bool:
        x_ok = pd.to_numeric(df[x_col], errors="coerce").notna().sum() >= 2
        y_ok = pd.to_numeric(df[y_col], errors="coerce").notna().sum() >= 2
        if x_ok and y_ok:
            return True
        st.error("X and Y coordinates need numeric columns. Text columns such as hole IDs cannot be used as coordinates.")
        return False

    if st.button("Add Spatial Features", type="primary"):
        if _numeric_coordinates():
            located = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(located) < n_neighbors + 1:
                st.error(
                    f"Spatial features need more than {n_neighbors} rows with numeric coordinates. "
                    "Lower the neighborhood size or choose coordinate columns with more rows."
                )
            else:
                try:
                    enriched = add_spatial_features(df, x_col, y_col, value_col, n_neighbors)
                except Exception:
                    st.error("Spatial features could not be added from the selected columns.")
                else:
                    st.session_state.processed_df = enriched
                    st.success("Added local_mean and local_std spatial features")

    if st.button("Create Spatial Blocks for CV"):
        if _numeric_coordinates():
            try:
                blocks = spatial_block_cv_groups(df, x_col, y_col, n_blocks=5)
            except Exception:
                st.error("Spatial blocks could not be created from the selected coordinates.")
            else:
                out = df.copy()
                out["spatial_block"] = blocks
                st.session_state.processed_df = out
                st.success("Added `spatial_block` column for block cross-validation")


def page_mass_balance():
    st.header("Mass balance")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    cols = df.columns.tolist()
    mass_choices = df.select_dtypes(include=np.number).columns.tolist() or cols
    st.caption("The balance check compares mass flows. Feed tonnes should equal concentrate tonnes plus tail tonnes. Do not put grades in these three boxes.")
    c1, c2, c3 = st.columns(3)
    feed = c1.selectbox("Feed mass", mass_choices)
    conc = c2.selectbox("Concentrate mass", mass_choices, index=min(1, len(mass_choices) - 1))
    tail = c3.selectbox("Tail mass", mass_choices, index=min(2, len(mass_choices) - 1))
    tolerance = st.slider("Tolerance (%)", 0.5, 10.0, 2.0)

    if st.button("Run Mass Balance Check", type="primary"):
        result = mass_balance_check(df, feed, conc, tail, tolerance_pct=tolerance)
        if "error" in result:
            st.error(result["error"])
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Rows checked", result["rows_checked"])
            c2.metric("Violations", result["violations"])
            c3.metric("Max imbalance %", result["max_imbalance_pct"])
            if result["violations"] > 0:
                st.warning(f"{result['violation_pct']}% of rows exceed {tolerance}% tolerance")

    st.markdown("---")
    st.subheader("Recovery from feed, concentrate and tail grades")
    st.caption("Choose grade columns. Metal recovery is concentrate grade times mass pull, divided by feed grade.")
    grade_choices = df.select_dtypes(include=np.number).columns.tolist()
    if not grade_choices:
        st.info("Recovery from grades needs numeric grade columns.")
    else:
        g1, g2, g3 = st.columns(3)
        feed_grade = g1.selectbox("Feed grade", grade_choices, key="mb_feed_grade")
        conc_grade = g2.selectbox("Concentrate grade", grade_choices, index=min(1, len(grade_choices) - 1), key="mb_conc_grade")
        tail_grade = g3.selectbox("Tail grade", grade_choices, index=min(2, len(grade_choices) - 1), key="mb_tail_grade")
        if st.button("Calculate recovery from grades"):
            try:
                balance = two_product_balance(df[feed_grade], df[conc_grade], df[tail_grade])
                out = df.copy()
                out["mass_pull_pct"] = balance["mass_pull_pct"].to_numpy()
                out["calculated_recovery"] = balance["recovery_pct"].to_numpy()
                out.loc[balance["impossible_grade"].to_numpy(), "calculated_recovery"] = np.nan
                st.session_state.processed_df = out
                impossible = int(balance["impossible_grade"].sum())
                if impossible:
                    st.warning(f"{impossible} rows have an impossible grade set: concentrate below feed, tail above feed, or concentrate equal to tail. Those recoveries are left blank.")
                valid = out["calculated_recovery"].dropna()
                if len(valid):
                    st.metric("Median metal recovery %", f"{valid.median():.2f}")
                else:
                    st.info("No row had a usable feed, concentrate, and tail grade set.")
                st.dataframe(out[[feed_grade, conc_grade, tail_grade, "mass_pull_pct", "calculated_recovery"]].head(20), use_container_width=True)
            except Exception:
                st.error("Recovery could not be calculated from the selected grade columns.")


def page_model_monitoring():
    st.header("Model monitoring")
    df = _get_df()
    if df is None or df.empty:
        st.warning("Upload data first.")
        return

    st.markdown("Compare reference (training) data vs current (production) data.")
    ref_source = st.radio("Reference data", ["Use session training split", "Upload reference CSV"])
    if ref_source == "Upload reference CSV":
        ref_file = st.file_uploader("Reference CSV", type=["csv"])
        ref_df = pd.read_csv(ref_file) if ref_file else None
    else:
        ref_df = st.session_state.get("reference_df", df.sample(frac=0.5, random_state=42))

    current_df = df
    features = st.multiselect("Features to monitor", df.select_dtypes(include=np.number).columns.tolist())

    if st.button("Run Drift Report", type="primary") and ref_df is not None:
        report = feature_drift_report(ref_df, current_df, features)
        st.dataframe(report, use_container_width=True)
        drifted = report[report["drift_detected"]]
        if not drifted.empty:
            st.warning(f"Drift detected in {len(drifted)} features")
        psi_values = pd.to_numeric(report["psi"], errors="coerce") if not report.empty else pd.Series(dtype=float)
        if psi_values.notna().any():
            plot_df = report.loc[psi_values.notna()].copy()
            fig = px.bar(plot_df, x="feature", y="psi", color="severity", title="PSI by Feature")
            fig.update_yaxes(rangemode="tozero")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("PSI could not be calculated. Each feature needs at least two numeric rows in the reference sample and the current table.")

    st.markdown("---")
    st.subheader("Performance Decay")
    ref_m = st.text_input("Reference metrics JSON", value='{"r2": 0.85, "mae": 1.2}')
    cur_m = st.text_input("Current metrics JSON", value='{"r2": 0.72, "mae": 1.8}')
    if st.button("Check performance decay"):
        decay = model_performance_decay(json.loads(ref_m), json.loads(cur_m))
        if decay["retrain_recommended"]:
            st.warning("Retraining recommended")
            st.dataframe(pd.DataFrame(decay["alerts"]), use_container_width=True)
        else:
            st.success("Model performance stable")

    if ref_df is not None and features:
        from ui.gap_panels import render_monitoring_gaps
        render_monitoring_gaps(ref_df, current_df, features)
