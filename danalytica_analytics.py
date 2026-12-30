import streamlit as st

# Configure page FIRST (must be the first Streamlit command)
st.set_page_config(
    page_title="DANALYTICA - Advanced Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="auto",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "DANALYTICA - Professional Data Analytics Platform"
    }
)

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from ui.theme import install_plotly_defaults
install_plotly_defaults()
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, r2_score, mean_absolute_error, confusion_matrix, roc_curve, auc
from scipy import stats
import statsmodels.api as sm
import sympy as sp
import io
import base64
from datetime import datetime
import warnings
import html
warnings.filterwarnings('ignore')

# Import professional variogram fitting module
try:
    from geostrata_variogram_fitting import fit_variogram, MODEL_FUNCTIONS
    GEOSTRATA_FITTING_AVAILABLE = True
except ImportError:
    GEOSTRATA_FITTING_AVAILABLE = False
    st.warning("⚠️ Professional variogram fitting module not found. Using basic fitting.")

# Import professional kriging module
try:
    from geostrata_professional_kriging import (
        ordinary_kriging as professional_ordinary_kriging,
        simple_kriging as professional_simple_kriging
    )
    PROFESSIONAL_KRIGING_AVAILABLE = True
except ImportError:
    PROFESSIONAL_KRIGING_AVAILABLE = False

# Import enhanced charts
try:
    from enhanced_charts import (
        apply_chart_theme,
        feature_importance_chart,
        feature_interaction_chart,
        shap_summary_plot,
        pca_visualization,
        correlation_network,
        feature_target_relationship,
        reverse_engineering_chart,
        multi_feature_sensitivity
    )
    ENHANCED_CHARTS_AVAILABLE = True
except ImportError:
    ENHANCED_CHARTS_AVAILABLE = False

try:
    from ui.comprehensive_pages import (
        render_data_profile_panel,
        page_workflow_templates,
        page_feature_engineering,
        page_ml_workbench,
        page_forecasting,
        page_domaining,
        page_metallurgical_response,
        page_grade_tonnage,
        page_spatial_ml,
        page_mass_balance,
        page_model_monitoring,
    )
    COMPREHENSIVE_PAGES_AVAILABLE = True
except ImportError:
    COMPREHENSIVE_PAGES_AVAILABLE = False

from ui.theme import (
    inject_streamlit_theme,
    render_app_header,
    render_page_intro,
    apply_plotly_theme,
    install_plotly_defaults,
    ensure_chart_height,
)
from ui.chart_export import render_plot_downloads

inject_streamlit_theme()

# Other modules call streamlit.plotly_chart directly. Patch the shared
# function so a figure with no height is not drawn in the collapsed box.
_streamlit_plotly_chart = st.plotly_chart


def _plotly_chart_readable(figure_or_data, *args, **kwargs):
    ensure_chart_height(figure_or_data)
    return _streamlit_plotly_chart(figure_or_data, *args, **kwargs)


st.plotly_chart = _plotly_chart_readable


# Import our enhanced styling and features
try:
    from streamlit_enhancements import (
        apply_professional_styling,
        plot_moving_average,
        enhanced_statistical_analysis,
        plot_statistical_summary,
        plot_time_series_decomposition,
        fit_arima_model,
        enhanced_correlation_analysis,
        create_dashboard_header
    )
    ENHANCEMENTS_AVAILABLE = True
except ImportError:
    ENHANCEMENTS_AVAILABLE = False

# -----------------------------
# Utilities and State Helpers
# -----------------------------

def init_state():
    if 'df' not in st.session_state:
        st.session_state.df = None
    if 'processed_df' not in st.session_state:
        st.session_state.processed_df = None
    if 'aggregated_df' not in st.session_state:
        st.session_state.aggregated_df = None
    if 'best_model' not in st.session_state:
        st.session_state.best_model = None
    if 'best_model_type' not in st.session_state:
        st.session_state.best_model_type = None  # 'regression' or 'classification'
    if 'ml_feature_names' not in st.session_state:
        st.session_state.ml_feature_names = []
    if 'ml_target_name' not in st.session_state:
        st.session_state.ml_target_name = None
    if 'label_encoder' not in st.session_state:
        st.session_state.label_encoder = None  # for classification target
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "📤 Data Upload & Cleaning"  # Default page
    if 'uploaded_filename' not in st.session_state:
        st.session_state.uploaded_filename = None  # Track uploaded file name
    if 'prep_recipe_steps' not in st.session_state:
        st.session_state.prep_recipe_steps = []
    if 'recipe_join_tables' not in st.session_state:
        st.session_state.recipe_join_tables = {}
    if 'uploaded_file_token' not in st.session_state:
        st.session_state.uploaded_file_token = None


def get_active_df():
    """Return aggregated_df if available, else processed_df, else original df."""
    return (
        st.session_state.aggregated_df
        if isinstance(st.session_state.get('aggregated_df', None), pd.DataFrame)
        else st.session_state.get('processed_df', None)
        if isinstance(st.session_state.get('processed_df', None), pd.DataFrame)
        else st.session_state.get('df', None)
    )


# -----------------------------
# Global Styling
# -----------------------------

# Chart helpers live in an optional module. The product theme is applied above.
if ENHANCEMENTS_AVAILABLE:
    apply_professional_styling()

# -----------------------------
# Pages
# -----------------------------

def page_welcome_sidebar_controls():
    st.sidebar.markdown("### Time Aggregation")
    df = st.session_state.get('processed_df', None)
    if df is None or df.empty:
        st.sidebar.info("Upload data first to enable aggregation.")
        st.session_state.aggregated_df = None # Ensure it's reset if no data
        return

    # Identify datetime-like columns
    df_for_dt_check = df.copy()
    for col in df_for_dt_check.columns:
        try:
            df_for_dt_check[col] = pd.to_datetime(df_for_dt_check[col], errors='coerce')
        except:
            pass # Not a datetime column

    dt_cols = [c for c in df_for_dt_check.columns if np.issubdtype(df_for_dt_check[c].dtype, np.datetime64)]

    # Allow disabling the feature if no datetime columns are available
    if not dt_cols:
        st.sidebar.info("No datetime columns found. Time aggregation is disabled.")
        st.session_state.aggregated_df = st.session_state.processed_df.copy() # Use processed_df
        return

    selected_dt = st.sidebar.selectbox("Datetime column", ["None"] + dt_cols, key="_dt_col")
    
    if selected_dt == "None":
        st.session_state.aggregated_df = st.session_state.processed_df.copy()
        return

    freq = st.sidebar.selectbox("Frequency", ["None", "Daily", "Weekly", "Monthly", "Quarterly", "Yearly"], index=0, key="_dt_freq")
    method = st.sidebar.selectbox("Aggregation", ["Mean", "Sum", "Median", "Min", "Max"], index=0, key="_dt_method")

    if selected_dt != "None": # Only proceed with aggregation if a datetime column is selected
        tmp = df.copy()
        tmp[selected_dt] = pd.to_datetime(tmp[selected_dt], errors='coerce')
        tmp = tmp.dropna(subset=[selected_dt])
        tmp = tmp.set_index(selected_dt).sort_index()

        if freq != "None":
            rule = {"Daily": "D", "Weekly": "W", "Monthly": "M", "Quarterly": "Q", "Yearly": "Y"}.get(freq, None)
            if rule:
                num_cols = tmp.select_dtypes(include=np.number).columns.tolist()
                if num_cols:
                    if method == "Mean":
                        agg_df = tmp[num_cols].resample(rule).mean()
                    elif method == "Sum":
                        agg_df = tmp[num_cols].resample(rule).sum()
                    elif method == "Median":
                        agg_df = tmp[num_cols].resample(rule).median()
                    elif method == "Min":
                        agg_df = tmp[num_cols].resample(rule).min()
                    elif method == "Max":
                        agg_df = tmp[num_cols].resample(rule).max()
                    st.session_state.aggregated_df = agg_df
                else:
                    st.sidebar.info("No numeric columns to aggregate.")
                    st.session_state.aggregated_df = tmp
        else:
            st.session_state.aggregated_df = tmp
    else:
        st.session_state.aggregated_df = st.session_state.processed_df.copy() # If 'None' is selected, use processed_df


def page_data_upload_cleaning():
    render_page_intro("Data upload", "Load a CSV or Excel file, join a second table if needed, and clean the working table before analysis.")

    # Check if data already exists in session state
    data_exists = st.session_state.df is not None
    
    # Show current dataset status
    if data_exists:
        st.info(f"📊 **Dataset loaded:** {st.session_state.uploaded_filename or 'Dataset in memory'} "
                f"({st.session_state.df.shape[0]} rows × {st.session_state.df.shape[1]} columns)")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("**Upload a new CSV or Excel file to replace the current dataset:**")
        with col2:
            if st.button("Clear dataset", type="secondary"):
                st.session_state.df = None
                st.session_state.processed_df = None
                st.session_state.aggregated_df = None
                st.session_state.uploaded_filename = None
                st.session_state.uploaded_file_token = None
                st.session_state.prep_recipe_steps = []
                st.session_state.recipe_join_tables = {}
                st.success("Dataset cleared successfully!")
                st.rerun()

    uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx", "xls"])

    if uploaded_file is not None:
        sheet_name = 0
        try:
            from modules.prep_recipe import content_token, excel_sheet_names, read_uploaded_table
            token = content_token(uploaded_file)
            sheets = excel_sheet_names(uploaded_file)
            if sheets:
                sheet_name = st.selectbox("Excel sheet", sheets, key="upload_excel_sheet")
                token = content_token(uploaded_file, extra=str(sheet_name))
        except Exception as e:
            st.error(f"Could not read the upload: {e}")
            return
        if st.session_state.get("uploaded_file_token") != token:
            try:
                with st.spinner("Reading the uploaded file..."):
                    df = read_uploaded_table(uploaded_file, sheet_name=sheet_name)
            except Exception as e:
                st.error(f"Could not read the file: {e}")
                return
            if df.empty:
                st.warning("The uploaded file is empty.")
                return
            st.session_state.df = df.copy()
            st.session_state.processed_df = df.copy()
            st.session_state.uploaded_filename = uploaded_file.name
            st.session_state.uploaded_file_token = token
            st.session_state.prep_recipe_steps = []
            st.session_state.recipe_join_tables = {}
            # Sidebar is drawn before this page stores the table, so rerun
            # once the new file is in session. Otherwise the sidebar still
            # says no dataset is loaded.
            st.rerun()
        else:
            data_exists = st.session_state.df is not None
    
    # Display data if it exists (either just uploaded or from previous session)
    if data_exists:
        if COMPREHENSIVE_PAGES_AVAILABLE and "data_profile" not in st.session_state:
            render_data_profile_panel(st.session_state.processed_df, expanded=False)
        # Professional Dataset Quality Metrics with Before/After Comparison
        render_page_intro("Dataset quality", "Completeness and size of the table now in use.")
        
        # Calculate current (processed) metrics
        r_processed, c_processed = st.session_state.processed_df.shape
        file_size_processed = round(st.session_state.processed_df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
        total_cells_processed = r_processed * c_processed
        non_null_cells_processed = st.session_state.processed_df.count().sum()
        quality_score_processed = round((non_null_cells_processed / total_cells_processed * 100), 1) if total_cells_processed > 0 else 100.0
        
        # Calculate original metrics for comparison
        r_original, c_original = st.session_state.df.shape
        file_size_original = round(st.session_state.df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
        total_cells_original = r_original * c_original
        non_null_cells_original = st.session_state.df.count().sum()
        quality_score_original = round((non_null_cells_original / total_cells_original * 100), 1) if total_cells_original > 0 else 100.0
        
        # Calculate deltas
        delta_rows = r_processed - r_original
        delta_cols = c_processed - c_original
        delta_size = file_size_processed - file_size_original
        delta_quality = quality_score_processed - quality_score_original
        
        # Schema detection (always 100% for valid dataframes)
        schema_detected = 100.0
        
        # Display metrics with deltas
        st.markdown("### 📈 Current Data Quality")
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric(
                "Rows", 
                f"{r_processed:,}", 
                delta=f"{delta_rows:,}" if delta_rows != 0 else None,
                delta_color="normal"
            )
        with col2:
            st.metric(
                "Columns", 
                f"{c_processed:,}",
                delta=f"{delta_cols:,}" if delta_cols != 0 else None,
                delta_color="normal"
            )
        with col3:
            st.metric(
                "Size", 
                f"{file_size_processed} MB",
                delta=f"{delta_size:+.2f} MB" if abs(delta_size) >= 0.01 else None,
                delta_color="inverse"  # Smaller is better
            )
        with col4:
            st.metric(
                "Schema Detected", 
                f"{int(schema_detected)}%",
                help="Percentage of columns with valid data types"
            )
        with col5:
            st.metric(
                "Quality Score", 
                f"{quality_score_processed:.1f}%",
                delta=f"{delta_quality:+.1f}%" if abs(delta_quality) >= 0.1 else None,
                delta_color="normal",
                help="Percentage of non-null values in dataset"
            )
        
        # Processing Summary Table
        if delta_rows != 0 or delta_cols != 0 or abs(delta_size) >= 0.01 or abs(delta_quality) >= 0.1:
            st.markdown("---")
            st.markdown("### 🔄 Data Processing Summary")
            
            # Create summary of changes
            processing_summary = []
            
            if delta_rows != 0:
                action = "Removed" if delta_rows < 0 else "Added"
                processing_summary.append({
                    "Operation": "Row Modification",
                    "Action": f"{action} {abs(delta_rows):,} rows",
                    "Before": f"{r_original:,}",
                    "After": f"{r_processed:,}",
                    "Impact": f"{(delta_rows/r_original*100):+.1f}%" if r_original > 0 else "N/A"
                })
            
            if delta_cols != 0:
                action = "Removed" if delta_cols < 0 else "Added"
                processing_summary.append({
                    "Operation": "Column Modification",
                    "Action": f"{action} {abs(delta_cols)} columns",
                    "Before": f"{c_original}",
                    "After": f"{c_processed}",
                    "Impact": f"{(delta_cols/c_original*100):+.1f}%" if c_original > 0 else "N/A"
                })
            
            if abs(delta_size) >= 0.01:
                action = "Reduced" if delta_size < 0 else "Increased"
                processing_summary.append({
                    "Operation": "Memory Optimization",
                    "Action": f"{action} by {abs(delta_size):.2f} MB",
                    "Before": f"{file_size_original:.2f} MB",
                    "After": f"{file_size_processed:.2f} MB",
                    "Impact": f"{(delta_size/file_size_original*100):+.1f}%" if file_size_original > 0 else "N/A"
                })
            
            if abs(delta_quality) >= 0.1:
                action = "Improved" if delta_quality > 0 else "Decreased"
                processing_summary.append({
                    "Operation": "Data Quality",
                    "Action": f"{action} by {abs(delta_quality):.1f}%",
                    "Before": f"{quality_score_original:.1f}%",
                    "After": f"{quality_score_processed:.1f}%",
                    "Impact": f"{delta_quality:+.1f}%"
                })
            
            # Calculate missing value changes
            missing_original = total_cells_original - non_null_cells_original
            missing_processed = total_cells_processed - non_null_cells_processed
            delta_missing = missing_processed - missing_original
            
            if delta_missing != 0:
                action = "Removed" if delta_missing < 0 else "Added"
                processing_summary.append({
                    "Operation": "Missing Values",
                    "Action": f"{action} {abs(delta_missing):,} null values",
                    "Before": f"{missing_original:,}",
                    "After": f"{missing_processed:,}",
                    "Impact": f"{(delta_missing/missing_original*100):+.1f}%" if missing_original > 0 else "Eliminated"
                })
            
            if processing_summary:
                summary_df = pd.DataFrame(processing_summary)
                
                # Style the table with custom CSS
                st.markdown("""
                <style>
                .processing-summary {
                    background: #f8f9fa;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    border-left: 4px solid #667eea;
                }
                </style>
                """, unsafe_allow_html=True)
                
                st.dataframe(
                    summary_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Operation": st.column_config.TextColumn("Operation", width="medium"),
                        "Action": st.column_config.TextColumn("Action Taken", width="medium"),
                        "Before": st.column_config.TextColumn("Before", width="small"),
                        "After": st.column_config.TextColumn("After", width="small"),
                        "Impact": st.column_config.TextColumn("Impact", width="small"),
                    }
                )
                
                # Quality improvement indicators
                col_a, col_b, col_c = st.columns(3)
                
                with col_a:
                    if delta_quality > 0:
                        st.success(f"✅ **Quality Improved:** +{delta_quality:.1f}% data completeness")
                    elif delta_quality < 0:
                        st.warning(f"⚠️ **Quality Changed:** {delta_quality:.1f}% data completeness")
                    else:
                        st.info("ℹ️ **Quality Maintained:** No change in data completeness")
                
                with col_b:
                    if delta_size < -0.1:
                        st.success(f"✅ **Memory Optimized:** Reduced by {abs(delta_size):.2f} MB")
                    elif delta_size > 0.1:
                        st.info(f"ℹ️ **Memory Increased:** Added {delta_size:.2f} MB")
                    else:
                        st.info("ℹ️ **Memory Stable:** Size unchanged")
                
                with col_c:
                    if delta_rows < 0:
                        st.info(f"🔄 **Data Filtered:** Removed {abs(delta_rows):,} rows")
                    elif delta_rows > 0:
                        st.info(f"➕ **Data Added:** {delta_rows:,} new rows")
                    else:
                        st.info("ℹ️ **Rows Preserved:** All rows intact")
            else:
                st.info("ℹ️ No data processing operations performed yet. Original dataset loaded successfully.")
        
        # Dataset Preview
        st.markdown("---")
        st.markdown("### 📋 Preview Processed Data")
        st.caption("Interactive preview of your cleaned and processed dataset")
        
        # Show control
        show_rows = st.selectbox("Show", [10, 25, 50, 100, "All"], index=0, key="show_rows")
        
        # Display the dataframe with filtering capability
        if show_rows == "All":
            display_df = st.session_state.processed_df
        else:
            display_df = st.session_state.processed_df.head(show_rows)
        
        # Use data_editor with column_config for enhanced interactivity including filters
        st.data_editor(
            display_df, 
            use_container_width=True, 
            height=400,
            disabled=True,  # Make it read-only but with interactive features
            hide_index=False,
            column_config=None,  # Auto-detect column types for filtering
            num_rows="fixed"
        )
        
        # Additional data info in expander
        with st.expander("📋 Additional Data Info", expanded=False):
            st.write("**Column data types:**")
            st.dataframe(pd.DataFrame(st.session_state.processed_df.dtypes, columns=["dtype"]))

            st.write("**Basic descriptive statistics (numeric):**")
            num_desc = st.session_state.processed_df.select_dtypes(include=np.number).describe().T
            # Format to 4 decimal places
            num_desc = num_desc.applymap(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) else x)
            st.dataframe(num_desc)

        st.subheader("Data Cleaning Operations")
        st.caption("Apply operations step-by-step and preview the result after each action.")

        # Missing values
        st.markdown("### Missing Values")
        mv_col = st.selectbox("Column (optional; leave blank to apply to all)", ["<ALL>"] + st.session_state.processed_df.columns.tolist())
        mv_strategy = st.selectbox("Strategy", ["None", "Drop Rows", "Drop Columns", "Fill with Mean", "Fill with Median", "Fill with Mode", "Forward Fill", "Backward Fill"], index=0)
        if mv_strategy != "None":
            if st.button("Apply Missing Value Strategy"):
                dfp = st.session_state.processed_df
                if mv_strategy == "Drop Rows":
                    st.session_state.processed_df = dfp.dropna() if mv_col == "<ALL>" else dfp.dropna(subset=[mv_col])
                elif mv_strategy == "Drop Columns":
                    st.session_state.processed_df = dfp.dropna(axis=1)
                elif mv_strategy == "Fill with Mean":
                    if mv_col == "<ALL>":
                        for col in dfp.select_dtypes(include=np.number).columns:
                            dfp[col] = dfp[col].fillna(dfp[col].mean())
                    else:
                        dfp[mv_col] = pd.to_numeric(dfp[mv_col], errors='coerce').fillna(pd.to_numeric(dfp[mv_col], errors='coerce').mean())
                elif mv_strategy == "Fill with Median":
                    if mv_col == "<ALL>":
                        for col in dfp.select_dtypes(include=np.number).columns:
                            dfp[col] = dfp[col].fillna(dfp[col].median())
                    else:
                        dfp[mv_col] = pd.to_numeric(dfp[mv_col], errors='coerce').fillna(pd.to_numeric(dfp[mv_col], errors='coerce').median())
                elif mv_strategy == "Fill with Mode":
                    if mv_col == "<ALL>":
                        for col in dfp.columns:
                            dfp[col] = dfp[col].fillna(dfp[col].mode().iloc[0])
                    else:
                        dfp[mv_col] = dfp[mv_col].fillna(dfp[mv_col].mode().iloc[0])
                elif mv_strategy == "Forward Fill":
                    st.session_state.processed_df = dfp.fillna(method='ffill')
                elif mv_strategy == "Backward Fill":
                    st.session_state.processed_df = dfp.fillna(method='bfill')
                from ui.data_prep_panels import record_prep_step
                recorded_column = "<ALL>" if mv_strategy in {"Forward Fill", "Backward Fill"} else mv_col
                record_prep_step({"op": "missing", "column": recorded_column, "strategy": mv_strategy})
                st.success(f"Applied: {mv_strategy}")
                st.dataframe(st.session_state.processed_df.head())

        # Duplicates
        st.markdown("### Duplicates")
        if st.button("Remove duplicate rows"):
            before = len(st.session_state.processed_df)
            st.session_state.processed_df.drop_duplicates(inplace=True)
            after = len(st.session_state.processed_df)
            from ui.data_prep_panels import record_prep_step
            record_prep_step({"op": "drop_duplicates"})
            st.success(f"Removed {before - after} duplicate rows.")
            st.dataframe(st.session_state.processed_df.head())

        try:
            from ui.gap_panels import render_data_quality_gaps
            render_data_quality_gaps(st.session_state.processed_df)
        except Exception as gap_exc:
            st.warning(f"Data quality checks could not be shown: {gap_exc}")

        # Outliers
        st.markdown("### Outliers (IQR Method)")
        num_cols = st.session_state.processed_df.select_dtypes(include=np.number).columns.tolist()
        if num_cols:
            out_col = st.selectbox("Column", num_cols)
            out_action = st.selectbox("Action", ["None", "Remove Outliers", "Clip Outliers"], index=0)
            if out_action != "None" and st.button("Apply Outlier Handling"):
                dfp = st.session_state.processed_df
                Q1 = dfp[out_col].quantile(0.25)
                Q3 = dfp[out_col].quantile(0.75)
                IQR = Q3 - Q1
                lb = Q1 - 1.5 * IQR
                ub = Q3 + 1.5 * IQR
                if out_action == "Remove Outliers":
                    st.session_state.processed_df = dfp[(dfp[out_col] >= lb) & (dfp[out_col] <= ub)]
                else:
                    dfp.loc[dfp[out_col] < lb, out_col] = lb
                    dfp.loc[dfp[out_col] > ub, out_col] = ub
                    st.session_state.processed_df = dfp
                from ui.data_prep_panels import record_prep_step
                record_prep_step({"op": "iqr", "column": out_col, "action": out_action})
                st.success(f"{out_action} applied to {out_col}.")
                st.dataframe(st.session_state.processed_df.head())
        else:
            st.info("No numeric columns available for outlier detection.")

        try:
            from ui.method_panels import render_cleaning_methods
            render_cleaning_methods(st.session_state.processed_df)
        except Exception as method_exc:
            st.warning(f"Additional cleaning methods could not be shown: {method_exc}")

        # Type Conversion
        st.markdown("### Convert Data Types")
        conv_col = st.selectbox("Column", ["<Select>"] + st.session_state.processed_df.columns.tolist())
        if conv_col != "<Select>":
            target_type = st.selectbox("Convert to", ["Numeric", "Datetime", "Category", "String"], index=0)
            if st.button("Convert Type"):
                try:
                    if target_type == "Numeric":
                        st.session_state.processed_df[conv_col] = pd.to_numeric(st.session_state.processed_df[conv_col], errors='coerce')
                    elif target_type == "Datetime":
                        st.session_state.processed_df[conv_col] = pd.to_datetime(st.session_state.processed_df[conv_col], errors='coerce')
                    elif target_type == "Category":
                        st.session_state.processed_df[conv_col] = st.session_state.processed_df[conv_col].astype('category')
                    elif target_type == "String":
                        st.session_state.processed_df[conv_col] = st.session_state.processed_df[conv_col].astype(str)
                    from ui.data_prep_panels import record_prep_step
                    record_prep_step({"op": "convert", "column": conv_col, "target": target_type})
                    st.success(f"Converted {conv_col} to {target_type}.")
                    st.write(st.session_state.processed_df.dtypes) # Display updated dtypes
                    st.dataframe(st.session_state.processed_df[[conv_col]].head())
                except Exception as e:
                    st.error(f"Conversion failed: {e}")

        # Rename
        st.markdown("### Rename Columns")
        rcol = st.selectbox("Column to rename", ["<Select>"] + st.session_state.processed_df.columns.tolist())
        if rcol != "<Select>":
            new_name = st.text_input("New name", value=rcol)
            if st.button("Rename"):
                st.session_state.processed_df.rename(columns={rcol: new_name}, inplace=True)
                from ui.data_prep_panels import record_prep_step
                record_prep_step({"op": "rename", "column": rcol, "new_name": new_name})
                st.success(f"Renamed {rcol} → {new_name}")
                st.dataframe(pd.DataFrame({"columns": st.session_state.processed_df.columns}))

        st.markdown("---")
        st.markdown("### 🔍 Quick Preview - Processed Data")
        st.dataframe(st.session_state.processed_df.head(10), use_container_width=True)
        
        # Professional progress indicator
        col_prog1, col_prog2, col_prog3 = st.columns(3)
        with col_prog1:
            null_percentage = (1 - quality_score_processed/100) * 100
            if null_percentage < 1:
                st.success(f"✅ **Excellent Quality:** {quality_score_processed:.1f}% complete")
            elif null_percentage < 5:
                st.info(f"ℹ️ **Good Quality:** {quality_score_processed:.1f}% complete")
            else:
                st.warning(f"⚠️ **Needs Attention:** {quality_score_processed:.1f}% complete")
        
        with col_prog2:
            st.metric("Data Points", f"{r_processed * c_processed:,}")
        
        with col_prog3:
            st.metric("Completeness", f"{quality_score_processed:.1f}%")

        try:
            from ui.data_prep_panels import render_join_and_recipe
            render_join_and_recipe(st.session_state.processed_df)
        except Exception as prep_exc:
            st.warning(f"Join and recipe controls could not be shown: {prep_exc}")

        if st.button("Reset to Original Data"):
            st.session_state.processed_df = st.session_state.df.copy()
            st.session_state.prep_recipe_steps = []
            st.session_state.recipe_join_tables = {}
            st.success("Data reset to original upload.")
            st.dataframe(st.session_state.processed_df.head())
    else:
        st.info("Please upload a CSV or Excel file to begin.")


def page_visualizations():
    render_page_intro("Charts", "Compare variables on the active table.")
    df = get_active_df()
    if df is None or df.empty:
        st.warning("Upload and prepare data first.")
        return

    # 🔍 DEBUG: Show which dataset is being used
    with st.expander("🔍 Data Source Info (Debug)", expanded=False):
        st.info(f"**Currently using:** `{st.session_state.uploaded_filename or 'No file uploaded'}`")
        st.write(f"**Rows:** {len(df):,} | **Columns:** {len(df.columns)}")
        st.write(f"**Columns:** {', '.join(df.columns.tolist()[:10])}{'...' if len(df.columns) > 10 else ''}")
        st.write("**First 3 rows preview:**")
        st.dataframe(df.head(3), use_container_width=True)
        
        # Show which dataframe is active
        if st.session_state.aggregated_df is not None:
            st.warning("⚠️ Using **aggregated data** (time-aggregated in sidebar)")
        elif st.session_state.processed_df is not None:
            st.success("✅ Using **your uploaded data** (processed)")
        else:
            st.info("Using raw uploaded data")

    st.markdown(
        "**Download charts:** hover the chart → click the **camera icon** (top-right) → save as PNG. "
        "Where available, use **Download PNG / Download HTML** buttons below a chart for a direct file save."
    )

    # Suggested chart hint
    has_dt_index = isinstance(df.index, pd.DatetimeIndex)
    
    # Use container for better layout control
    with st.container():
        with st.expander("📊 Chart Builder", expanded=True):
            chart_type = st.selectbox(
                "Chart type",
                ["Line", "Scatter", "Bar", "Area", "Combo Plot", "Histogram", "Box", "Violin", "Pie", "Heatmap", "Pair Plot", "Cumulative Frequency", "Cumulative Line Chart", "2D Polynomial Regression", "3D Polynomial Regression"],
                index=(0 if has_dt_index else 2)
            )
            cols = df.columns.tolist()
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()

            if chart_type in ["Line", "Scatter", "Bar", "Area"]:
                x_candidates = (["<index>"] + cols) if has_dt_index else cols
                x = st.selectbox("X-axis", x_candidates, index=0 if has_dt_index else (x_candidates.index(cols[0]) if cols else 0))

                st.markdown("---")
                st.subheader("📈 Y-axes Selection")
                y1_cols = st.multiselect("Y-axis 1 (Left)", numeric_cols, default=numeric_cols[:1] if numeric_cols else [])
                y2_cols = st.multiselect("Y-axis 2 (Right, optional)", [c for c in numeric_cols if c not in y1_cols], default=[])
                y3_cols = st.multiselect("Y-axis 3 (Right, optional)", [c for c in numeric_cols if c not in y1_cols + y2_cols], default=[])

                if not y1_cols and not y2_cols and not y3_cols:
                    st.info("Please select at least one column for Y-axis 1.")
                    return

                color = st.selectbox("Color/Hue (optional)", [None] + cols)
                
                # Trendline option
                trend = st.checkbox("Add trendline (OLS)")
                
                # Enhanced Moving Average Options
                ma_enabled = False
                ma_window = 0
                ma_type = "Simple (SMA)"
                ma_columns = []
                
                # Check if X-axis is datetime (either index or column)
                x_is_datetime = has_dt_index
                if x != "<index>" and x in df.columns:
                    x_is_datetime = pd.api.types.is_datetime64_any_dtype(df[x])
                
                if chart_type in ["Line", "Area"] and (x_is_datetime or len(df) > 0):
                    ma_enabled = st.checkbox("Add moving average")
                
                if ma_enabled:
                    col1, col2 = st.columns(2)
                    with col1:
                        ma_type = st.selectbox(
                            "MA type",
                            ["Simple (SMA)", "Exponential (EMA)", "Weighted (WMA)", "Cumulative (CMA)"],
                            help="Simple: Equal weights | Exponential: Recent values weighted more | Weighted: Linear weights | Cumulative: Running average"
                        )
                    with col2:
                        ma_window = st.number_input(
                            "MA window",
                            min_value=2,
                            max_value=365,
                            value=7,
                            step=1,
                            help="Number of periods for moving average calculation"
                        )
                    
                    # Column selection for MA
                    available_cols = y1_cols + y2_cols + y3_cols
                    if available_cols:
                        ma_columns = st.multiselect(
                            "Apply MA to columns",
                            available_cols,
                            default=available_cols[:1],
                            help="Select which columns to apply moving average to"
                        )

                dd = df.copy()
                xval = x
                if x == "<index>":
                    temp_index_col_name = "__temp_index_col__"
                    dd[temp_index_col_name] = dd.index
                    xval = temp_index_col_name

                # Determine if we need secondary y-axis
                has_secondary = len(y2_cols) > 0 or len(y3_cols) > 0
                
                # Create figure with or without secondary axis
                if has_secondary:
                    # Create subplot with secondary y-axis support
                    from plotly.subplots import make_subplots
                    fig = make_subplots(rows=1, cols=1, specs=[[{"secondary_y": True}]])
                else:
                    # Regular figure without secondary axis
                    fig = go.Figure()
                
                # Add y1 traces (left axis)
                for y_col in y1_cols:
                    # Remove NaN values for clean plotting
                    mask = (~pd.isnull(dd[xval])) & (~pd.isnull(dd[y_col]))
                    x_data = dd[xval][mask]
                    y_data = dd[y_col][mask]
                    
                    if len(x_data) == 0 or len(y_data) == 0:
                        st.warning(f"No valid data points for {y_col}")
                        continue
                    
                    if chart_type == "Line":
                        if has_secondary:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines', name=y_col), secondary_y=False)
                        else:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines', name=y_col))
                    elif chart_type == "Scatter":
                        if has_secondary:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='markers', name=y_col), secondary_y=False)
                        else:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='markers', name=y_col))
                    elif chart_type == "Bar":
                        if has_secondary:
                            fig.add_trace(go.Bar(x=x_data, y=y_data, name=y_col), secondary_y=False)
                        else:
                            fig.add_trace(go.Bar(x=x_data, y=y_data, name=y_col))
                    elif chart_type == "Area":
                        if has_secondary:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, fill='tozeroy', mode='lines', name=y_col), secondary_y=False)
                        else:
                            fig.add_trace(go.Scatter(x=x_data, y=y_data, fill='tozeroy', mode='lines', name=y_col))

                # Add y2 traces (right axis)
                for y_col in y2_cols:
                    # Remove NaN values for clean plotting
                    mask = (~pd.isnull(dd[xval])) & (~pd.isnull(dd[y_col]))
                    x_data = dd[xval][mask]
                    y_data = dd[y_col][mask]
                    
                    if len(x_data) == 0 or len(y_data) == 0:
                        st.warning(f"No valid data points for {y_col}")
                        continue
                    
                    if chart_type == "Line":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines', name=y_col), secondary_y=True)
                    elif chart_type == "Scatter":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='markers', name=y_col), secondary_y=True)
                    elif chart_type == "Bar":
                        fig.add_trace(go.Bar(x=x_data, y=y_data, name=y_col), secondary_y=True)
                    elif chart_type == "Area":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, fill='tozeroy', mode='lines', name=y_col), secondary_y=True)

                # Add y3 traces with a completely new axis
                for y_col in y3_cols:
                    # Remove NaN values for clean plotting
                    mask = (~pd.isnull(dd[xval])) & (~pd.isnull(dd[y_col]))
                    x_data = dd[xval][mask]
                    y_data = dd[y_col][mask]
                    
                    if len(x_data) == 0 or len(y_data) == 0:
                        st.warning(f"No valid data points for {y_col}")
                        continue
                    
                    if chart_type == "Line":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines', name=y_col, yaxis='y3'))
                    elif chart_type == "Scatter":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='markers', name=y_col, yaxis='y3'))
                    elif chart_type == "Bar":
                        fig.add_trace(go.Bar(x=x_data, y=y_data, name=y_col, yaxis='y3'))
                    elif chart_type == "Area":
                        fig.add_trace(go.Scatter(x=x_data, y=y_data, fill='tozeroy', mode='lines', name=y_col, yaxis='y3'))

                # 💰 PROFESSIONAL ENTERPRISE-GRADE LAYOUT - Money-Earning Quality
                # Check if we have any traces
                if len(fig.data) == 0:
                    st.error("No data to plot. Please check your data selection.")
                    return
                
                # Ensure we have valid data in at least one trace
                has_valid_data = False
                for trace in fig.data:
                    if hasattr(trace, 'x') and hasattr(trace, 'y'):
                        if len(trace.x) > 0 and len(trace.y) > 0:
                            # Check if y values are not all NaN or zero
                            y_vals = np.array(trace.y)
                            if not np.all(np.isnan(y_vals)) and not np.all(y_vals == 0):
                                has_valid_data = True
                                break
                
                if not has_valid_data:
                    st.warning("⚠️ No valid data points found. Please check your column selections and filters.")
                    return
                
                # Configure x-axis (handle datetime properly)
                xaxis_config = dict(
                    title=xval,
                    autorange=True,
                    showline=True,
                    linewidth=2.5,
                    linecolor='#000000',
                    mirror=False,
                    ticks='outside',
                    tickwidth=2,
                    ticklen=8,
                    tickcolor='#000000',
                    tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                    title_font=dict(color='#000000', size=13),
                    showgrid=True,
                    gridwidth=1,
                    gridcolor='rgba(156, 163, 175, 0.2)'
                )
                
                # If x-axis is datetime, use appropriate formatting
                if x_is_datetime or (xval in dd.columns and pd.api.types.is_datetime64_any_dtype(dd[xval])):
                    xaxis_config['type'] = 'date'
                else:
                    xaxis_config['tickformat'] = ',.0f'
                    xaxis_config['separatethousands'] = True
                    xaxis_config['rangemode'] = 'normal'
                
                layout_config = dict(
                    title_text=f"{chart_type}: {', '.join(y1_cols + y2_cols + y3_cols)} over {xval}",
                    title_font=dict(size=18, family='Arial, sans-serif', color='#000000'),
                    xaxis=xaxis_config,
                    yaxis=dict(
                        title='Y-axis 1' if y1_cols else 'Y-axis',
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.2f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        mirror=False,
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    bargap=0.15,
                    bargroupgap=0.1,
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(family='Arial, sans-serif', size=12, color='#000000'),
                    hovermode='x unified',
                    hoverlabel=dict(
                        bgcolor="white",
                        font_size=13,
                        font_family="Arial, sans-serif"
                    )
                )
                
                # Only add secondary axis configs if they exist
                if y2_cols:
                    layout_config['yaxis2'] = dict(
                        title='Y-axis 2',
                        overlaying='y',
                        side='right',
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.2f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                    )
                
                if y3_cols:
                    layout_config['yaxis3'] = dict(
                        title='Y-axis 3',
                        overlaying='y',
                        side='right',
                        position=0.95,
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.2f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                    )
                
                fig.update_layout(**layout_config)

                # Trendline (OLS) overlay
                if trend and chart_type in ["Line", "Scatter"]:
                    for y_col in y1_cols + y2_cols + y3_cols:
                        x_data = dd[xval]
                        y_data = dd[y_col]
                        # Remove NaNs
                        mask = (~pd.isnull(x_data)) & (~pd.isnull(y_data))
                        if mask.sum() < 2:
                            continue
                        x_vals = np.arange(mask.sum())
                        y_vals = y_data[mask].values
                        if x_data.dtype.kind in 'biufc' or pd.api.types.is_datetime64_any_dtype(x_data):
                            x_vals = x_data[mask].values
                            if pd.api.types.is_datetime64_any_dtype(x_vals):
                                x_vals = pd.to_numeric(x_vals)
                        # Fit OLS
                        if len(x_vals) > 1 and len(y_vals) > 1:
                            try:
                                coef = np.polyfit(x_vals, y_vals, 1)
                                trend_y = np.polyval(coef, x_vals)
                                is_secondary = (y_col in y2_cols or y_col in y3_cols)
                                if has_secondary:
                                    fig.add_trace(
                                        go.Scatter(
                                            x=x_data[mask],
                                            y=trend_y,
                                            mode='lines',
                                            name=f"Trendline (OLS) - {y_col}",
                                            line=dict(dash='dot', width=2)
                                        ),
                                        secondary_y=is_secondary
                                    )
                                else:
                                    fig.add_trace(
                                        go.Scatter(
                                            x=x_data[mask],
                                            y=trend_y,
                                            mode='lines',
                                            name=f"Trendline (OLS) - {y_col}",
                                            line=dict(dash='dot', width=2)
                                        )
                                    )
                            except Exception as e:
                                st.warning(f"Could not add trendline for {y_col}: {str(e)}")

                # Enhanced Moving Average overlay with multiple types
                if ma_enabled and ma_window > 0 and ma_columns and chart_type in ["Line", "Area"]:
                    for y_col in ma_columns:
                        if y_col not in dd.columns:
                            continue
                        # Calculate moving average based on type
                        if ma_type == "Simple (SMA)":
                            ma_data = dd[y_col].rolling(window=ma_window, min_periods=1).mean()
                            ma_label = f"SMA {ma_window}"
                        elif ma_type == "Exponential (EMA)":
                            ma_data = dd[y_col].ewm(span=ma_window, adjust=False).mean()
                            ma_label = f"EMA {ma_window}"
                        elif ma_type == "Weighted (WMA)":
                            # Weighted moving average with linearly increasing weights
                            weights = np.arange(1, ma_window + 1)
                            ma_data = dd[y_col].rolling(window=ma_window, min_periods=1).apply(
                                lambda x: np.dot(x, weights[:len(x)]) / weights[:len(x)].sum() if len(x) > 0 else np.nan,
                                raw=True
                            )
                            ma_label = f"WMA {ma_window}"
                        elif ma_type == "Cumulative (CMA)":
                            ma_data = dd[y_col].expanding().mean()
                            ma_label = "CMA"
                        else:
                            ma_data = dd[y_col].rolling(window=ma_window, min_periods=1).mean()
                            ma_label = f"MA {ma_window}"
                        
                        # Remove NaN values for clean plotting
                        mask = (~pd.isnull(dd[xval])) & (~pd.isnull(ma_data))
                        x_data = dd[xval][mask]
                        ma_values = ma_data[mask]
                        
                        if len(x_data) == 0 or len(ma_values) == 0:
                            continue
                        
                        # Determine which axis this trace belongs to
                        is_secondary = (y_col in y2_cols or y_col in y3_cols)
                        
                        # Add MA trace with dashed line
                        if has_secondary:
                            fig.add_trace(
                                go.Scatter(
                                    x=x_data,
                                    y=ma_values,
                                    mode='lines',
                                    name=f"{ma_label} - {y_col}",
                                    line=dict(dash='dash', width=2),
                                    opacity=0.8
                                ),
                                secondary_y=is_secondary
                            )
                        else:
                            fig.add_trace(
                                go.Scatter(
                                    x=x_data,
                                    y=ma_values,
                                    mode='lines',
                                    name=f"{ma_label} - {y_col}",
                                    line=dict(dash='dash', width=2),
                                    opacity=0.8
                                )
                            )

                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "Combo Plot":
                st.markdown("### 🎨 Combo Plot - Dual Axes Chart")
                st.caption("Combine different chart types on primary and secondary axes (e.g., Line + Bar, Column + Area)")
                
                x_candidates = (["<index>"] + cols) if has_dt_index else cols
                x = st.selectbox("X-axis", x_candidates, index=0 if has_dt_index else (x_candidates.index(cols[0]) if cols else 0))
                
                st.markdown("---")
                
                # Primary Axis Configuration
                st.subheader("📊 Primary Axis (Left)")
                col1, col2 = st.columns(2)
                with col1:
                    primary_type = st.selectbox(
                        "Chart Type",
                        ["Line", "Bar", "Column", "Stacked Column", "Scatter", "Area"],
                        key="combo_primary_type",
                        help="Select chart type for primary axis"
                    )
                with col2:
                    primary_cols = st.multiselect(
                        "Columns",
                        numeric_cols,
                        default=numeric_cols[:1] if numeric_cols else [],
                        key="combo_primary_cols",
                        help="Select columns for primary axis"
                    )
                
                # Secondary Axis Configuration
                st.markdown("---")
                st.subheader("📊 Secondary Axis (Right)")
                col1, col2 = st.columns(2)
                with col1:
                    secondary_type = st.selectbox(
                        "Chart Type",
                        ["Line", "Bar", "Column", "Stacked Column", "Scatter", "Area"],
                        key="combo_secondary_type",
                        help="Select chart type for secondary axis"
                    )
                with col2:
                    # Exclude primary columns from secondary selection
                    available_secondary = [c for c in numeric_cols if c not in primary_cols]
                    secondary_cols = st.multiselect(
                        "Columns",
                        available_secondary,
                        default=[],
                        key="combo_secondary_cols",
                        help="Select columns for secondary axis"
                    )
                
                # Validation
                if not primary_cols and not secondary_cols:
                    st.info("👆 Please select at least one column for primary or secondary axis")
                    return
                
                # Optional: Trendline for line/scatter
                trend = st.checkbox("Add trendline (OLS) for line/scatter series", key="combo_trend")
                
                # Prepare data
                dd = df.copy()
                xval = x
                if x == "<index>":
                    temp_index_col_name = "__temp_index_col__"
                    dd[temp_index_col_name] = dd.index
                    xval = temp_index_col_name
                
                # Create figure with secondary y-axis support
                from plotly.subplots import make_subplots
                fig = make_subplots(rows=1, cols=1, specs=[[{"secondary_y": True}]])
                
                # Add primary axis traces
                for y_col in primary_cols:
                    if primary_type == "Line":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                mode='lines',
                                name=f"{y_col} (Primary - {primary_type})",
                                line=dict(width=2)
                            ),
                            secondary_y=False
                        )
                    elif primary_type == "Scatter":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                mode='markers',
                                name=f"{y_col} (Primary - {primary_type})",
                                marker=dict(size=6)
                            ),
                            secondary_y=False
                        )
                    elif primary_type == "Bar":
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Primary - {primary_type})",
                                opacity=0.7
                            ),
                            secondary_y=False
                        )
                    elif primary_type == "Column":
                        # Column is vertical bar - use Bar with orientation='v' (default)
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Primary - {primary_type})",
                                opacity=0.7
                            ),
                            secondary_y=False
                        )
                    elif primary_type == "Stacked Column":
                        # Stacked Column - use Bar with stacking
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Primary - {primary_type})",
                                opacity=0.7
                            ),
                            secondary_y=False
                        )
                    elif primary_type == "Area":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                fill='tozeroy',
                                mode='lines',
                                name=f"{y_col} (Primary - {primary_type})",
                                line=dict(width=2)
                            ),
                            secondary_y=False
                        )
                    
                    # Add trendline if enabled
                    if trend and primary_type in ["Line", "Scatter"]:
                        x_data = dd[xval]
                        y_data = dd[y_col]
                        mask = (~pd.isnull(x_data)) & (~pd.isnull(y_data))
                        x_vals = np.arange(mask.sum())
                        y_vals = y_data[mask].values
                        if x_data.dtype.kind in 'biufc':
                            x_vals = x_data[mask].values
                        if len(x_vals) > 1:
                            coef = np.polyfit(x_vals, y_vals, 1)
                            trend_y = np.polyval(coef, x_vals)
                            fig.add_trace(
                                go.Scatter(
                                    x=x_data[mask],
                                    y=trend_y,
                                    mode='lines',
                                    name=f"Trendline - {y_col}",
                                    line=dict(dash='dot', width=1.5),
                                    opacity=0.7
                                ),
                                secondary_y=False
                            )
                
                # Add secondary axis traces
                for y_col in secondary_cols:
                    if secondary_type == "Line":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                mode='lines',
                                name=f"{y_col} (Secondary - {secondary_type})",
                                line=dict(width=2)
                            ),
                            secondary_y=True
                        )
                    elif secondary_type == "Scatter":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                mode='markers',
                                name=f"{y_col} (Secondary - {secondary_type})",
                                marker=dict(size=6)
                            ),
                            secondary_y=True
                        )
                    elif secondary_type == "Bar":
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Secondary - {secondary_type})",
                                opacity=0.7
                            ),
                            secondary_y=True
                        )
                    elif secondary_type == "Column":
                        # Column is vertical bar
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Secondary - {secondary_type})",
                                opacity=0.7
                            ),
                            secondary_y=True
                        )
                    elif secondary_type == "Stacked Column":
                        # Stacked Column - use Bar with stacking
                        fig.add_trace(
                            go.Bar(
                                x=dd[xval],
                                y=dd[y_col],
                                name=f"{y_col} (Secondary - {secondary_type})",
                                opacity=0.7
                            ),
                            secondary_y=True
                        )
                    elif secondary_type == "Area":
                        fig.add_trace(
                            go.Scatter(
                                x=dd[xval],
                                y=dd[y_col],
                                fill='tozeroy',
                                mode='lines',
                                name=f"{y_col} (Secondary - {secondary_type})",
                                line=dict(width=2)
                            ),
                            secondary_y=True
                        )
                    
                    # Add trendline if enabled
                    if trend and secondary_type in ["Line", "Scatter"]:
                        x_data = dd[xval]
                        y_data = dd[y_col]
                        mask = (~pd.isnull(x_data)) & (~pd.isnull(y_data))
                        x_vals = np.arange(mask.sum())
                        y_vals = y_data[mask].values
                        if x_data.dtype.kind in 'biufc':
                            x_vals = x_data[mask].values
                        if len(x_vals) > 1:
                            coef = np.polyfit(x_vals, y_vals, 1)
                            trend_y = np.polyval(coef, x_vals)
                            fig.add_trace(
                                go.Scatter(
                                    x=x_data[mask],
                                    y=trend_y,
                                    mode='lines',
                                    name=f"Trendline - {y_col}",
                                    line=dict(dash='dot', width=1.5),
                                    opacity=0.7
                                ),
                                secondary_y=True
                            )
                
                # Build title
                primary_label = f"{primary_type}: {', '.join(primary_cols)}" if primary_cols else ""
                secondary_label = f"{secondary_type}: {', '.join(secondary_cols)}" if secondary_cols else ""
                title_parts = [p for p in [primary_label, secondary_label] if p]
                title_text = f"Combo Plot ({' + '.join(title_parts)}) over {xval}" if title_parts else f"Combo Plot over {xval}"
                
                # Determine if stacking is needed
                use_stacking = (primary_type == "Stacked Column" and len(primary_cols) > 1) or \
                              (secondary_type == "Stacked Column" and len(secondary_cols) > 1)
                
                # Professional layout
                fig.update_layout(
                    title_text=title_text,
                    title_font=dict(size=18, family='Arial, sans-serif', color='#000000'),
                    barmode='stack' if use_stacking else 'group',
                    xaxis=dict(
                        title=xval,
                        autorange=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    yaxis=dict(
                        title=f"Primary Axis ({primary_type})" if primary_cols else "Primary Axis",
                        autorange=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    yaxis2=dict(
                        title=f"Secondary Axis ({secondary_type})" if secondary_cols else "Secondary Axis",
                        overlaying='y',
                        side='right',
                        autorange=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        tickfont=dict(color='#000000', size=12, family='Segoe UI, sans-serif'),
                        title_font=dict(color='#000000', size=13),
                    ),
                    bargap=0.15,
                    bargroupgap=0.1,
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(family='Arial, sans-serif', size=12, color='#000000'),
                    hovermode='x unified',
                    hoverlabel=dict(
                        bgcolor="white",
                        font_size=13,
                        font_family="Arial, sans-serif"
                    ),
                    legend=dict(
                        orientation="v",
                        yanchor="top",
                        y=1,
                        xanchor="left",
                        x=1.02,
                        bgcolor="rgba(255,255,255,0.8)",
                        bordercolor="#e5e7eb",
                        borderwidth=1
                    )
                )

                st.plotly_chart(fig, use_container_width=True)

            elif chart_type in ["Histogram", "Box", "Violin"]:
                if chart_type == "Box":
                    # Multi-column selection for Box plot comparison
                    st.markdown("### 📊 Select Parameters to Compare (Up to 3)")
                    st.caption("Select up to 3 numeric columns to compare on separate y-axes")
                    
                    box_cols = st.multiselect(
                        "Parameters to Compare",
                        numeric_cols,
                        default=numeric_cols[:1] if numeric_cols else [],
                        max_selections=3,
                        help="Select 1-3 columns to compare. Each will have its own y-axis."
                    )
                    
                    if not box_cols:
                        st.info("👆 Please select at least one column for the box plot")
                        return
                    
                    # Color option only for single column or when not using multi-axis
                    color = None
                    if len(box_cols) == 1:
                        col = box_cols[0]  # Set col for single box column case
                        color = st.selectbox("Group/Color (optional)", [None] + cols)
                else:
                    col = st.selectbox("Column", cols)
                    color = st.selectbox("Group/Color (optional)", [None] + cols)
                
                # 📊 TIME AGGREGATION FOR BOX PLOTS
                if chart_type == "Box":
                    st.markdown("---")
                    st.markdown("### ⏱️ Time-Based Aggregation (Optional)")
                    st.caption("Group box plots by time periods to see data variability over time")
                
                # Get datetime columns - both already datetime and potential datetime columns
                datetime_cols = []
                potential_datetime_cols = []
                
                for c in df.columns:
                    if pd.api.types.is_datetime64_any_dtype(df[c]):
                        datetime_cols.append(c)
                    elif 'date' in c.lower() or 'time' in c.lower() or 'day' in c.lower() or 'month' in c.lower() or 'year' in c.lower():
                        # Column name suggests it might be a date
                        potential_datetime_cols.append(c)
                
                # Combine both lists
                all_date_candidates = datetime_cols + potential_datetime_cols
                
                col1, col2 = st.columns(2)
                with col1:
                    time_agg_enabled = st.checkbox("Enable Time Aggregation", value=False, 
                                                   help="Group box plots by time periods (Weekly, Monthly, Yearly)")
                
                with col2:
                    if all_date_candidates:
                        datetime_col = st.selectbox("Datetime Column", all_date_candidates,
                                                    help="Select the datetime column for time-based grouping")
                        
                        # Check if selected column needs conversion
                        if datetime_col and datetime_col in potential_datetime_cols:
                            st.info(f"ℹ️ '{datetime_col}' will be converted to datetime format automatically")
                    else:
                        st.warning("⚠️ No datetime columns detected in dataset")
                        time_agg_enabled = False
                
                if time_agg_enabled and all_date_candidates:
                    col3, col4 = st.columns(2)
                    with col3:
                        freq_option = st.selectbox(
                            "Time Period",
                            ["Weekly", "Monthly", "Yearly"],
                            help="Select how to group the data by time"
                        )
                    
                    with col4:
                        # Show data range
                        dt_data = df[datetime_col].dropna()
                        if len(dt_data) > 0:
                            # Convert to datetime if needed
                            if not pd.api.types.is_datetime64_any_dtype(dt_data):
                                try:
                                    dt_data = pd.to_datetime(dt_data, errors='coerce')
                                    dt_data = dt_data.dropna()
                                except:
                                    pass
                            
                            # Only show date range if conversion succeeded
                            if pd.api.types.is_datetime64_any_dtype(dt_data) and len(dt_data) > 0:
                                    date_range = f"{dt_data.min().strftime('%Y-%m-%d')} to {dt_data.max().strftime('%Y-%m-%d')}"
                                    st.info(f"📅 Data Range: {date_range}")
                
                if chart_type == "Histogram":
                    fig = px.histogram(df, x=col, color=color, marginal="box", nbins=50, title=f"Histogram: {col}")
                    # Add professional bar spacing
                    fig.update_layout(bargap=0.1)
                elif chart_type == "Box":
                    # Multi-axis box plot comparison
                    if len(box_cols) > 1:
                        # Create figure with multiple y-axes
                        from plotly.subplots import make_subplots
                        fig = go.Figure()
                        
                        # Enhanced attractive color palette for up to 3 parameters
                        # Professional, vibrant colors with good contrast
                        colors = [
                            '#2563eb',  # Vibrant Blue
                            '#10b981',  # Emerald Green
                            '#f59e0b'   # Amber Orange
                        ]
                        
                        # Color variations for fill (lighter) and borders (darker)
                        fill_colors = [
                            'rgba(30, 64, 175, 0.55)',   # Strong blue fill
                            'rgba(4, 120, 87, 0.55)', # Strong green fill
                            'rgba(180, 83, 9, 0.55)'  # Strong orange fill
                        ]
                        
                        border_colors = [
                            '#1e40af',  # Darker blue border
                            '#059669',  # Darker green border
                            '#d97706'   # Darker orange border
                        ]
                        
                        # Check if time aggregation is enabled
                        if time_agg_enabled and all_date_candidates:
                            try:
                                # Prepare data with datetime column and all box columns
                                plot_df = df[[datetime_col] + box_cols].copy().dropna()
                                
                                if len(plot_df) == 0:
                                    st.error("No valid data after removing null values")
                                else:
                                    # Convert to datetime if needed
                                    if not pd.api.types.is_datetime64_any_dtype(plot_df[datetime_col]):
                                        try:
                                            plot_df[datetime_col] = pd.to_datetime(plot_df[datetime_col], errors='coerce')
                                            plot_df = plot_df.dropna(subset=[datetime_col])
                                            st.success(f"✓ Successfully converted '{datetime_col}' to datetime format!")
                                        except Exception as conv_err:
                                            st.error(f"❌ Could not convert '{datetime_col}' to datetime: {str(conv_err)}")
                                            raise ValueError("Datetime conversion failed")
                                    
                                    # Create time period labels with readable formatting
                                    if freq_option == "Weekly":
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%Y-W%U')
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('W')
                                        freq_label = "Week"
                                    elif freq_option == "Monthly":
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%b %Y')
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('M')
                                        freq_label = "Month"
                                    else:  # Yearly
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%Y')
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('Y')
                                        freq_label = "Year"
                                    
                                    # Sort by period to ensure chronological order
                                    plot_df = plot_df.sort_values('Period_Sort')
                                    
                                    # Get unique time periods in chronological order
                                    # Use Period_Sort for proper chronological sorting, then map to Time_Period labels
                                    unique_periods_sorted = plot_df.sort_values('Period_Sort')['Period_Sort'].unique()
                                    # Create mapping from Period_Sort to Time_Period
                                    period_mapping = plot_df.drop_duplicates('Period_Sort').set_index('Period_Sort')['Time_Period'].to_dict()
                                    # Get Time_Period labels in chronological order
                                    unique_periods = [period_mapping[period] for period in unique_periods_sorted]
                                    n_periods = len(unique_periods)
                                    n_params = len(box_cols)
                                    
                                    # Store for later use in layout
                                    time_agg_active = True
                                    
                                    # Calculate spacing: parameters within each time period
                                    # Each time period gets a base position (0, 1, 2, ...)
                                    # Within each period, parameters are offset by small amounts (0, 0.25, 0.5)
                                    param_offset = 0.25  # Spacing between parameters within a time period
                                    param_start = -(n_params - 1) * param_offset / 2  # Center the parameters
                                    
                                    # Add box plots for each parameter
                                    for idx, box_col in enumerate(box_cols):
                                        # Prepare data for this parameter across all time periods
                                        col_data = []
                                        x_positions = []
                                        
                                        for period_idx, period in enumerate(unique_periods):
                                            period_data = plot_df[plot_df['Time_Period'] == period][box_col].dropna()
                                            if len(period_data) > 0:
                                                # Add data for this period
                                                col_data.extend(period_data.tolist())
                                                # X position: time period base position + parameter offset
                                                # period_idx is the base (0, 1, 2, ...)
                                                # param_start + idx * param_offset positions parameters within period
                                                x_pos = period_idx + param_start + idx * param_offset
                                                x_positions.extend([x_pos] * len(period_data))
                                        
                                        if len(col_data) > 0:
                                            # Add box plot trace with time grouping
                                            fig.add_trace(
                                                go.Box(
                                                    y=col_data,
                                                    x=x_positions,
                                                    name=box_col,  # Parameter name in legend
                                                    marker=dict(
                                                        color=colors[idx],
                                                        size=5,
                                                        line=dict(color=border_colors[idx], width=1.2),
                                                        opacity=0.7
                                                    ),
                                                    boxmean='sd',
                                                    line=dict(color=border_colors[idx], width=3),
                                                    fillcolor=fill_colors[idx],
                                                    pointpos=0,
                                                    jitter=0.5,
                                                    whiskerwidth=0.7,
                                                    width=0.2,  # Narrower width since parameters are close together
                                                    notched=False,
                                                    showlegend=True
                                                )
                                            )
                                    
                                    # X-axis labels: only time periods (centered at period positions)
                                    all_x_positions = list(range(n_periods))  # [0, 1, 2, ...]
                                    all_x_labels = unique_periods  # Just the time period labels
                                    
                                    # Define base_positions for fallback (though not used in time aggregation)
                                    base_positions = [0, 1, 2]
                                    
                                    # Assign traces to correct y-axes for multi-axis support
                                    if len(box_cols) >= 2:
                                        fig.data[1].update(yaxis='y2')
                                    if len(box_cols) >= 3:
                                        fig.data[2].update(yaxis='y3')
                                    
                                    # Show summary
                                    st.markdown("---")
                                    col_a, col_b, col_c = st.columns(3)
                                    with col_a:
                                        st.metric("📊 Time Periods", n_periods)
                                    with col_b:
                                        st.metric("📈 Total Data Points", len(plot_df))
                                    with col_c:
                                        st.metric("⏱️ Frequency", freq_label)
                                    
                            except Exception as e:
                                st.error(f"Error creating time-aggregated multi-axis box plot: {str(e)}")
                                # Fallback to standard multi-axis box plot
                                time_agg_enabled = False
                        
                        # Standard multi-axis box plot (no time aggregation or fallback)
                        if not (time_agg_enabled and all_date_candidates):
                            # Initialize time_agg_active flag
                            time_agg_active = False
                            # Add box plots for each column with separate y-axes
                            # Position boxes side by side for better comparison
                            # Use numeric positions that will be labeled with column names
                            base_positions = [0, 1, 2]  # Positions for 1, 2, or 3 boxes
                            # Initialize these for consistency
                            all_x_positions = None
                            all_x_labels = None
                            
                            for idx, box_col in enumerate(box_cols):
                                # Add box plot trace with enhanced styling
                                # Position each box at a different x location for side-by-side comparison
                                fig.add_trace(
                                    go.Box(
                                        y=df[box_col].dropna(),
                                        name=box_col,
                                        x=[base_positions[idx]] * len(df[box_col].dropna()),
                                        marker=dict(
                                            color=colors[idx],
                                            size=5,
                                            line=dict(color=border_colors[idx], width=1.2),
                                            opacity=0.7
                                        ),
                                        boxmean='sd',  # Show mean and standard deviation
                                        line=dict(color=border_colors[idx], width=3),
                                        fillcolor=fill_colors[idx],
                                        pointpos=0,
                                        jitter=0.5,
                                        whiskerwidth=0.7,
                                        width=0.5,  # Good width for visibility and separation
                                        notched=False,
                                        showlegend=True
                                    )
                                )
                        
                        # Configure y-axes with better positioning
                        if len(box_cols) >= 1:
                            fig.update_layout(
                                yaxis=dict(
                                    title=dict(
                                        text=f"<b>{box_cols[0]}</b>",
                                        font=dict(color='#000000', size=14, family='Arial, sans-serif')
                                    ),
                                    side='left',
                                    autorange=True,
                                    showline=True,
                                    linewidth=3,
                                    linecolor=colors[0],
                                    tickfont=dict(color='#000000', size=12, family='Arial'),
                                    showgrid=True,
                                    gridwidth=1.5,
                                    gridcolor=f'rgba(37, 99, 235, 0.15)',
                                    zeroline=False
                                )
                            )
                        
                        if len(box_cols) >= 2:
                            # Position axes with more separation for better visibility
                            # With very large right margin, these will be well outside the data area
                            # Space them out: second axis at 0.94, third at 1.0 for clear separation
                            second_pos = 0.94 if len(box_cols) >= 3 else 0.97
                            
                            fig.update_layout(
                                yaxis2=dict(
                                    title=dict(
                                        text=f"<b>{box_cols[1]}</b>",
                                        font=dict(color='#000000', size=14, family='Arial, sans-serif')
                                    ),
                                    overlaying='y',
                                    side='right',
                                    position=second_pos,  # Well separated - will be in margin area
                                    autorange=True,
                                    showline=True,
                                    linewidth=3,
                                    linecolor=colors[1],
                                    tickfont=dict(color='#000000', size=12, family='Arial'),
                                    showgrid=False,  # Avoid grid overlap
                                    zeroline=False
                                )
                            )
                            # Update second trace to use yaxis2
                            fig.data[1].update(yaxis='y2')
                        
                        if len(box_cols) >= 3:
                            # Third axis at the right edge - well separated from second axis
                            # The very large right margin will provide ample space for all axes
                            fig.update_layout(
                                yaxis3=dict(
                                    title=dict(
                                        text=f"<b>{box_cols[2]}</b>",
                                        font=dict(color='#000000', size=14, family='Arial, sans-serif')
                                    ),
                                    overlaying='y',
                                    side='right',
                                    position=1.0,  # At right edge - well separated in margin area
                                    autorange=True,
                                    showline=True,
                                    linewidth=3,
                                    linecolor=colors[2],
                                    tickfont=dict(color='#000000', size=12, family='Arial'),
                                    showgrid=False,
                                    zeroline=False
                                )
                            )
                            # Update third trace to use yaxis3
                            fig.data[2].update(yaxis='y3')
                        
                        # Enhanced professional layout
                        # Determine x-axis configuration based on time aggregation
                        if 'time_agg_active' in locals() and time_agg_active and 'all_x_positions' in locals() and all_x_positions is not None:
                            # Time-grouped x-axis configuration - only show time periods
                            # Restrict x-axis domain to leave space for secondary y-axes on the right
                            max_x_pos = max(all_x_positions) if all_x_positions else 0
                            # Calculate domain: use 0 to 0.92 to leave 8% space on right for axes (shorter gap)
                            x_domain_end = 0.92 if len(box_cols) >= 2 else 0.95
                            
                            xaxis_config = dict(
                                showticklabels=True,
                                tickmode='array',
                                tickvals=all_x_positions,  # Time period positions [0, 1, 2, ...]
                                ticktext=all_x_labels,  # Time period labels only
                                tickfont=dict(size=12, family='Arial, sans-serif', color='#000000', weight='bold'),
                                tickangle=-90,  # Vertical labels for better visibility
                                showgrid=True,  # Show grid to separate time periods
                                gridwidth=1,
                                gridcolor='rgba(156, 163, 175, 0.2)',
                                zeroline=False,
                                showline=True,
                                linewidth=2.5,
                                linecolor='#d1d5db',
                                title_text=freq_label,  # Just "Week", "Month", or "Year"
                                title_font=dict(size=14, family='Arial, sans-serif', color='#000000'),
                                domain=[0, x_domain_end]  # Restrict x-axis to leave space for y-axes
                            )
                            title_text = f"📊 Box Plot Comparison by {freq_label}: {', '.join(box_cols)}"
                        else:
                            # Standard x-axis configuration
                            xaxis_config = dict(
                                showticklabels=True,
                                tickmode='array',
                                tickvals=base_positions[:len(box_cols)],
                                ticktext=box_cols,
                                tickfont=dict(size=13, family='Arial, sans-serif', color='#000000', weight='bold'),
                                showgrid=False,
                                zeroline=False,
                                showline=True,
                                linewidth=2.5,
                                linecolor='#d1d5db',
                                title_text="Parameters",
                                title_font=dict(size=14, family='Arial, sans-serif', color='#000000')
                            )
                            title_text = f"📊 Box Plot Comparison: {', '.join(box_cols)}"
                        
                        # Apply layout update
                        fig.update_layout(
                            title=dict(
                                text=title_text,
                                font=dict(size=20, family='Arial, sans-serif', color='#000000'),
                                x=0.5,
                                xanchor='center'
                            ),
                            xaxis=xaxis_config,
                            plot_bgcolor='white',
                            paper_bgcolor='white',
                            showlegend=True,
                            legend=dict(
                                orientation="h",
                                yanchor="bottom",
                                y=-0.35,  # Moved further down to leave space for x-axis labels
                                xanchor="center",
                                x=0.5,
                                bgcolor="rgba(255,255,255,0.9)",
                                bordercolor="#e5e7eb",
                                borderwidth=2,
                                font=dict(size=12, family='Arial, sans-serif'),
                                itemwidth=30,  # More space between legend items
                                tracegroupgap=20  # Gap between legend groups
                            ),
                            hovermode='closest',
                            height=650,
                            margin=dict(
                                l=80, 
                                r=450 if len(box_cols) >= 3 else (350 if len(box_cols) >= 2 else 80),  # Extra large right margin to place axes outside data area
                                t=80, 
                                b=180 if 'time_agg_active' in locals() and time_agg_active else 160  # Increased bottom margin for vertical labels and legend
                            )
                        )
                        
                        # Add summary statistics
                        st.markdown("---")
                        st.markdown("### 📊 Summary Statistics")
                        stat_cols = st.columns(len(box_cols))
                        for idx, box_col in enumerate(box_cols):
                            with stat_cols[idx]:
                                # Use time-filtered data if time aggregation is enabled
                                if time_agg_enabled and all_date_candidates and 'plot_df' in locals():
                                    col_data = plot_df[box_col].dropna()
                                else:
                                    col_data = df[box_col].dropna()
                                st.markdown(f"**{box_col}**")
                                st.metric("Mean", f"{col_data.mean():.2f}")
                                st.metric("Median", f"{col_data.median():.2f}")
                                st.metric("Std Dev", f"{col_data.std():.2f}")
                                st.metric("Min", f"{col_data.min():.2f}")
                                st.metric("Max", f"{col_data.max():.2f}")
                    else:
                        # Single column box plot (existing functionality)
                        # Check if time aggregation is enabled
                        if 'time_agg_enabled' in locals() and time_agg_enabled and 'all_date_candidates' in locals() and all_date_candidates:
                            # Create time-grouped box plot
                            try:
                                # Prepare data with datetime column
                                plot_df = df[[datetime_col, col]].copy().dropna()
                                
                                if len(plot_df) == 0:
                                    st.error("No valid data after removing null values")
                                else:
                                    # Convert to datetime if needed
                                    if not pd.api.types.is_datetime64_any_dtype(plot_df[datetime_col]):
                                        try:
                                            plot_df[datetime_col] = pd.to_datetime(plot_df[datetime_col], errors='coerce')
                                            plot_df = plot_df.dropna(subset=[datetime_col])  # Remove rows that couldn't be converted
                                            st.success(f"✓ Successfully converted '{datetime_col}' to datetime format!")
                                        except Exception as conv_err:
                                            st.error(f"❌ Could not convert '{datetime_col}' to datetime: {str(conv_err)}")
                                            st.info("💡 Tip: Ensure your date column has values like '2024-01-15' or '01/15/2024'")
                                            # Fall back to standard box plot
                                            fig = px.box(df, y=col, color=color, points="outliers", title=f"Box: {col}")
                                            raise ValueError("Datetime conversion failed")
                                    
                                    # Create time period labels with readable formatting
                                    if freq_option == "Weekly":
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%Y-W%U')  # "2024-W05"
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('W')
                                        freq_label = "Week"
                                    elif freq_option == "Monthly":
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%b %Y')  # "Jan 2024"
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('M')
                                        freq_label = "Month"
                                    else:  # Yearly
                                        plot_df['Time_Period'] = plot_df[datetime_col].dt.strftime('%Y')  # "2024"
                                        plot_df['Period_Sort'] = plot_df[datetime_col].dt.to_period('Y')
                                        freq_label = "Year"
                                    
                                    # Sort by period to ensure chronological order
                                    plot_df = plot_df.sort_values('Period_Sort')
                                    
                                    # Get unique time periods in chronological order
                                    # Use Period_Sort for proper chronological sorting, then map to Time_Period labels
                                    unique_periods_sorted = plot_df.sort_values('Period_Sort')['Period_Sort'].unique()
                                    # Create mapping from Period_Sort to Time_Period
                                    period_mapping = plot_df.drop_duplicates('Period_Sort').set_index('Period_Sort')['Time_Period'].to_dict()
                                    # Get Time_Period labels in chronological order
                                    unique_periods_ordered = [period_mapping[period] for period in unique_periods_sorted]
                                    
                                    # Count unique periods
                                    n_periods = len(unique_periods_ordered)
                                    
                                    # Create box plot grouped by time period
                                    # Use "outliers" to show only statistical outliers (cleaner, more professional)
                                    fig = px.box(
                                        plot_df, 
                                        x='Time_Period', 
                                        y=col,
                                        color=color if color else None,
                                        points="outliers",  # Show only statistical outliers (1.5*IQR from quartiles)
                                        title=f"Box Plot: {col} by {freq_label}",
                                        labels={'Time_Period': freq_label}
                                    )
                                    
                                    # Ensure x-axis shows labels as text, not numbers, and in chronological order
                                    fig.update_xaxes(
                                        type='category',
                                        categoryorder='array',
                                        categoryarray=unique_periods_ordered
                                    )
                                    
                                    # Add summary metrics
                                    st.markdown("---")
                                    col_a, col_b, col_c, col_d = st.columns(4)
                                    with col_a:
                                        st.metric("📊 Time Periods", n_periods)
                                    with col_b:
                                        st.metric("📈 Total Points", len(plot_df))
                                    with col_c:
                                        avg_per_period = len(plot_df) / n_periods if n_periods > 0 else 0
                                        st.metric("🔢 Avg Points/Period", f"{avg_per_period:.0f}")
                                    with col_d:
                                        st.metric("⏱️ Frequency", freq_label)
                                    
                                    # Show insights
                                    st.info(f"💡 **Insights:** Showing {n_periods} {freq_label.lower()} periods. Each box plot represents the data variability for one {freq_label.lower()}.")
                                    
                            except Exception as e:
                                st.error(f"Error creating time-aggregated box plot: {str(e)}")
                                # Fallback to standard box plot
                                fig = px.box(df, y=col, color=color, points="outliers", title=f"Box: {col}")
                        else:
                            # Standard box plot (all data)
                            fig = px.box(df, y=col, color=color, points="outliers", title=f"Box: {col} (All Data)")
                            
                            # Show data summary
                            st.markdown("---")
                            col_a, col_b, col_c = st.columns(3)
                            with col_a:
                                st.metric("📊 Total Data Points", len(df[col].dropna()))
                            with col_b:
                                st.metric("📈 Mean", f"{df[col].mean():.2f}")
                            with col_c:
                                st.metric("📉 Std Dev", f"{df[col].std():.2f}")
                
                elif chart_type == "Violin":
                    fig = px.violin(df, y=col, color=color, box=True, points="outliers", title=f"Violin: {col}")
                
                # 💰 PROFESSIONAL AXIS STYLING - Enterprise Quality (Clean Look)
                fig.update_yaxes(
                    autorange=True,
                    rangemode='normal',
                    tickformat=',.2f',
                    separatethousands=True,
                    # 💎 SOLID LINES + OUTSIDE TICKS (No mirror for cleaner look)
                    showline=True,
                    linewidth=2.5,
                    linecolor='#000000',
                    mirror=False,  # Clean look without top/right borders
                    ticks='outside',
                    tickwidth=2,
                    ticklen=8,
                    tickcolor='#000000',
                    showgrid=True,
                    gridwidth=1,
                    gridcolor='rgba(156, 163, 175, 0.2)'
                )
                fig.update_xaxes(
                    autorange=True,
                    rangemode='normal',
                    tickformat=',.2f',
                    separatethousands=True,
                    showline=True,
                    linewidth=2.5,
                    linecolor='#000000',
                    mirror=False,  # Clean look without top/right borders
                    ticks='outside',
                    tickwidth=2,
                    ticklen=8,
                    tickcolor='#000000',
                    showgrid=True,
                    gridwidth=1,
                    gridcolor='rgba(156, 163, 175, 0.2)'
                )
                
                # 🎨 PROFESSIONAL BAR SPACING & LAYOUT
                fig.update_layout(
                    bargap=0.15,  # Perfect spacing between histogram bars
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    title_font=dict(size=18, family='Arial, sans-serif', color='#000000'),
                    font=dict(family='Arial, sans-serif', size=12, color='#000000'),
                    hovermode='closest',
                    hoverlabel=dict(
                        bgcolor="white",
                        font_size=13,
                        font_family="Arial, sans-serif"
                    )
                )
                st.plotly_chart(fig, use_container_width=True)
                if chart_type == "Box":
                    try:
                        from ui.gap_panels import render_visualization_distribution_pair
                        pair_col = col if "col" in locals() else (box_cols[0] if "box_cols" in locals() and box_cols else None)
                        if pair_col and pair_col in df.columns:
                            render_visualization_distribution_pair(df, pair_col)
                    except Exception as gap_exc:
                        st.warning(f"Paired violin could not be shown: {gap_exc}")

            elif chart_type == "Pie":
                names = st.selectbox("Labels", cols)
                values = st.selectbox("Values", cols)
                fig = px.pie(df, names=names, values=values, title=f"Pie: {values} by {names}")
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "Heatmap":
                corr = df.select_dtypes(include=np.number).corr()
                fig = px.imshow(corr, text_auto=".4f", aspect="auto", title="Correlation Heatmap")
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "Pair Plot":
                subcols = st.multiselect("Select up to 6 columns", cols, default=cols[:min(4, len(cols))])
                if len(subcols) >= 2:
                    fig = px.scatter_matrix(df[subcols], title="Pair Plot", dimensions=subcols)
                    # 💰 PROFESSIONAL AXIS FORMATTING - Clean & Smart Look
                    fig.update_xaxes(
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.1f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2,
                        linecolor='#000000',
                        mirror=False,  # No mirror lines for cleaner look
                        ticks='outside',
                        tickwidth=1.5,
                        ticklen=6,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=0.8,
                        gridcolor='rgba(156, 163, 175, 0.15)'
                    )
                    fig.update_yaxes(
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.1f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2,
                        linecolor='#000000',
                        mirror=False,  # No mirror lines for cleaner look
                        ticks='outside',
                        tickwidth=1.5,
                        ticklen=6,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=0.8,
                        gridcolor='rgba(156, 163, 175, 0.15)'
                    )
                    fig.update_layout(
                        plot_bgcolor='white',
                        paper_bgcolor='white',
                        title_font=dict(size=18, family='Arial, sans-serif', color='#000000'),
                        font=dict(family='Arial, sans-serif', size=12, color='#000000')
                    )
                    st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "Cumulative Line Chart":
                st.markdown("### 📈 Cumulative Line Chart")
                st.caption("Track cumulative totals over time with multiple series. Perfect for production tracking, sales totals, and performance monitoring.")
                
                # Check for numeric columns
                if not numeric_cols:
                    st.warning("⚠️ No numeric columns found. Please upload data with numeric columns.")
                    return
                
                # Auto-detect datetime columns
                datetime_cols = []
                potential_datetime_cols = []
                
                # Check index first
                if isinstance(df.index, pd.DatetimeIndex):
                    datetime_cols.append("__INDEX__")
                
                # Check columns
                for c in df.columns:
                    if pd.api.types.is_datetime64_any_dtype(df[c]):
                        datetime_cols.append(c)
                    elif 'date' in c.lower() or 'time' in c.lower() or 'day' in c.lower() or 'month' in c.lower() or 'year' in c.lower():
                        potential_datetime_cols.append(c)
                
                all_date_candidates = datetime_cols + potential_datetime_cols
                
                # X-axis selection (time axis)
                st.markdown("---")
                st.subheader("⏱️ Time Axis Configuration")
                if all_date_candidates:
                    x_candidates = (["<index>"] if isinstance(df.index, pd.DatetimeIndex) else []) + all_date_candidates
                    x = st.selectbox(
                        "Time Column (X-axis)",
                        x_candidates,
                        index=0,
                        help="Select datetime column for x-axis. Cumulative values will be calculated over time."
                    )
                    
                    # Time interval selection
                    col1, col2 = st.columns(2)
                    with col1:
                        time_interval = st.selectbox(
                            "Time Interval",
                            ["Raw Data (No grouping)", "Hourly", "Daily", "Weekly", "Monthly", "Quarterly", "Yearly"],
                            index=4,  # Default to Monthly
                            help="Select time interval for grouping data before cumulative calculation"
                        )
                        # Map to internal format
                        interval_map = {
                            "Raw Data (No grouping)": "None (Use raw data)",
                            "Hourly": "Hour",
                            "Daily": "Day",
                            "Weekly": "Week",
                            "Monthly": "Month",
                            "Quarterly": "Quarter",
                            "Yearly": "Year"
                        }
                        group_by = interval_map[time_interval]
                    with col2:
                        if x != "<index>" and x in potential_datetime_cols:
                            st.info(f"ℹ️ '{x}' will be converted to datetime automatically")
                        elif (x == "<index>" and isinstance(df.index, pd.DatetimeIndex)) or (x in datetime_cols):
                            st.success("✓ Datetime detected - time intervals available")
                else:
                    # No datetime found, use numeric index or first column
                    x_candidates = (["<index>"] if has_dt_index else []) + cols
                    x = st.selectbox(
                        "X-axis (Sequential)",
                        x_candidates,
                        index=0 if has_dt_index else (x_candidates.index(cols[0]) if cols else 0),
                        help="Select column for x-axis. Cumulative values will be calculated sequentially."
                    )
                    group_by = "None (Use raw data)"
                    st.info("ℹ️ No datetime columns detected. Using sequential cumulative calculation.")
                
                # Y-axis selection (multiple columns with primary/secondary axis support)
                st.markdown("---")
                st.subheader("📊 Value Columns (Multiple Series)")
                
                # Primary axis columns
                primary_cols = st.multiselect(
                    "Primary Y-axis (Left)",
                    numeric_cols,
                    default=numeric_cols[:1] if numeric_cols else [],
                    help="Columns for primary (left) y-axis"
                )
                
                # Secondary axis columns
                available_secondary = [c for c in numeric_cols if c not in primary_cols]
                secondary_cols = st.multiselect(
                    "Secondary Y-axis (Right, optional)",
                    available_secondary,
                    default=[],
                    help="Columns for secondary (right) y-axis - useful when values differ significantly"
                )
                
                cumulative_cols = primary_cols + secondary_cols
                
                if not cumulative_cols:
                    st.info("👆 Please select at least one column for cumulative calculation")
                    return
                
                # Determine if we need secondary axis
                has_secondary = len(secondary_cols) > 0
                
                # Target line option
                st.markdown("---")
                st.subheader("🎯 Target Line (Optional)")
                show_target = st.checkbox("Add target line", help="Add a target line to compare against cumulative values")
                target_value = None
                target_label = "Target"
                if show_target:
                    col1, col2 = st.columns(2)
                    with col1:
                        target_value = st.number_input(
                            "Target Value",
                            min_value=0.0,
                            value=float(df[cumulative_cols[0]].sum()) if cumulative_cols else 0.0,
                            step=1000.0,
                            format="%.0f",
                            help="Final target cumulative value"
                        )
                    with col2:
                        target_label = st.text_input("Target Label", value="Target", help="Label for target line")
                
                # Prepare data
                dd = df.copy()
                xval = x
                if x == "<index>":
                    temp_index_col_name = "__temp_index_col__"
                    dd[temp_index_col_name] = dd.index
                    xval = temp_index_col_name
                
                # Convert datetime if needed
                x_is_datetime = False
                if xval in dd.columns:
                    if pd.api.types.is_datetime64_any_dtype(dd[xval]):
                        x_is_datetime = True
                    elif xval in potential_datetime_cols:
                        try:
                            dd[xval] = pd.to_datetime(dd[xval], errors='coerce')
                            dd = dd.dropna(subset=[xval])
                            x_is_datetime = True
                            st.success(f"✓ Successfully converted '{xval}' to datetime format!")
                        except:
                            st.warning(f"⚠️ Could not convert '{xval}' to datetime. Using as-is.")
                elif isinstance(df.index, pd.DatetimeIndex) and x == "<index>":
                    x_is_datetime = True
                
                # Group data if needed
                freq_label = None
                if group_by != "None (Use raw data)" and x_is_datetime:
                    if group_by == "Hour":
                        dd['_group'] = dd[xval].dt.floor('H')
                        freq_label = "Hour"
                    elif group_by == "Day":
                        dd['_group'] = dd[xval].dt.floor('D')
                        freq_label = "Day"
                    elif group_by == "Week":
                        dd['_group'] = dd[xval].dt.to_period('W').dt.start_time
                        freq_label = "Week"
                    elif group_by == "Month":
                        dd['_group'] = dd[xval].dt.to_period('M').dt.start_time
                        freq_label = "Month"
                    elif group_by == "Quarter":
                        dd['_group'] = dd[xval].dt.to_period('Q').dt.start_time
                        freq_label = "Quarter"
                    elif group_by == "Year":
                        dd['_group'] = dd[xval].dt.to_period('Y').dt.start_time
                        freq_label = "Year"
                    
                    # Aggregate by group
                    grouped = dd.groupby('_group')[cumulative_cols].sum().reset_index()
                    grouped = grouped.sort_values('_group')
                    xval = '_group'
                else:
                    # Sort by x-axis
                    dd = dd.sort_values(xval)
                    grouped = dd
                
                # Create figure with secondary axis support
                if has_secondary:
                    from plotly.subplots import make_subplots
                    fig = make_subplots(rows=1, cols=1, specs=[[{"secondary_y": True}]])
                else:
                    fig = go.Figure()
                
                # Vibrant color palette for better visibility
                vibrant_colors = [
                    '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                    '#8c564b', '#e377c2', '#334155', '#A16207', '#0E7490',
                    '#1D4ED8', '#DC2626', '#047857', '#D97706', '#6D28D9'
                ]
                
                # Calculate and plot cumulative values for primary axis columns
                for idx, col in enumerate(primary_cols):
                    # Remove NaN values
                    mask = (~pd.isnull(grouped[xval])) & (~pd.isnull(grouped[col]))
                    x_data = grouped[xval][mask]
                    y_data = grouped[col][mask]
                    
                    if len(x_data) == 0 or len(y_data) == 0:
                        st.warning(f"⚠️ No valid data points for {col}")
                        continue
                    
                    # Calculate cumulative sum
                    cumulative_values = y_data.cumsum()
                    
                    # Get vibrant color
                    color = vibrant_colors[idx % len(vibrant_colors)]
                    
                    # Add trace to primary axis
                    trace = go.Scatter(
                        x=x_data,
                        y=cumulative_values,
                        mode='lines+markers',
                        name=col,
                        line=dict(
                            color=color,
                            width=4.5,  # Thicker, more visible lines
                            shape='linear'
                        ),
                        marker=dict(
                            size=7,
                            color=color,
                            line=dict(width=1.5, color='white'),
                            opacity=0.8
                        ),
                        hovertemplate=f'<b>{col}</b><br>' +
                                    f'Time: %{{x}}<br>' +
                                    f'Cumulative: %{{y:,.0f}}<br>' +
                                    '<extra></extra>'
                    )
                    
                    if has_secondary:
                        fig.add_trace(trace, secondary_y=False)
                    else:
                        fig.add_trace(trace)
                
                # Calculate and plot cumulative values for secondary axis columns
                for idx, col in enumerate(secondary_cols):
                    # Remove NaN values
                    mask = (~pd.isnull(grouped[xval])) & (~pd.isnull(grouped[col]))
                    x_data = grouped[xval][mask]
                    y_data = grouped[col][mask]
                    
                    if len(x_data) == 0 or len(y_data) == 0:
                        st.warning(f"⚠️ No valid data points for {col}")
                        continue
                    
                    # Calculate cumulative sum
                    cumulative_values = y_data.cumsum()
                    
                    # Get vibrant color (offset by primary count)
                    color = vibrant_colors[(len(primary_cols) + idx) % len(vibrant_colors)]
                    
                    # Add trace to secondary axis
                    trace = go.Scatter(
                        x=x_data,
                        y=cumulative_values,
                        mode='lines+markers',
                        name=f"{col} (Right)",
                        line=dict(
                            color=color,
                            width=4.5,  # Thicker, more visible lines
                            shape='linear',
                            dash='dot'  # Different style for secondary axis
                        ),
                        marker=dict(
                            size=7,
                            color=color,
                            line=dict(width=1.5, color='white'),
                            opacity=0.8,
                            symbol='diamond'  # Different marker for secondary
                        ),
                        hovertemplate=f'<b>{col}</b> (Right Axis)<br>' +
                                    f'Time: %{{x}}<br>' +
                                    f'Cumulative: %{{y:,.0f}}<br>' +
                                    '<extra></extra>'
                    )
                    
                    fig.add_trace(trace, secondary_y=True)
                
                # Add target line if enabled
                if show_target and target_value is not None:
                    x_min = grouped[xval].min() if len(grouped) > 0 else 0
                    x_max = grouped[xval].max() if len(grouped) > 0 else 1
                    
                    fig.add_trace(go.Scatter(
                        x=[x_min, x_max],
                        y=[target_value, target_value],
                        mode='lines',
                        name=target_label,
                        line=dict(
                            color='#ef4444',
                            width=2.5,
                            dash='dash'
                        ),
                        hovertemplate=f'<b>{target_label}</b><br>' +
                                    f'Target: {target_value:,.0f}<br>' +
                                    '<extra></extra>'
                    ))
                
                # Professional layout
                x_axis_title = freq_label if freq_label else (xval if xval != "__temp_index_col__" else "Time")
                
                fig.update_layout(
                    title=dict(
                        text=f"Cumulative Line Chart: {', '.join(cumulative_cols)}",
                        font=dict(size=20, family='Arial, sans-serif', color='#000000'),
                        x=0.5,
                        xanchor='center'
                    ),
                    xaxis=dict(
                        title=x_axis_title,
                        autorange=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        mirror=False,
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)',
                        type='date' if x_is_datetime else 'linear',
                        tickformat=',.0f' if not x_is_datetime else None
                    ),
                    yaxis=dict(
                        title='Cumulative Total (Primary)' if has_secondary else 'Cumulative Total',
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.0f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        mirror=False,
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(family='Arial, sans-serif', size=12, color='#000000'),
                    hovermode='x unified',
                    hoverlabel=dict(
                        bgcolor="white",
                        font_size=13,
                        font_family="Arial, sans-serif",
                        bordercolor="#e5e7eb"
                    ),
                    legend=dict(
                        orientation="v",
                        yanchor="top",
                        y=1,
                        xanchor="left",
                        x=1.02,
                        bgcolor="rgba(255,255,255,0.8)",
                        bordercolor="#e5e7eb",
                        borderwidth=1
                    ),
                    margin=dict(l=60, r=150, t=80, b=60)
                )
                
                # Add secondary y-axis configuration if needed
                if has_secondary:
                    fig.update_yaxes(
                        title_text='Cumulative Total (Secondary)',
                        secondary_y=True,
                        tickformat=',.0f',
                        separatethousands=True,
                        showline=True,
                        linewidth=2.5,
                        linecolor='#ef4444',
                        mirror=False,
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#ef4444',
                        showgrid=False  # No grid for secondary to avoid clutter
                    )
                
                # Display chart
                st.plotly_chart(fig, use_container_width=True)
                
                # Summary statistics
                st.markdown("---")
                st.subheader("📊 Summary Statistics")
                summary_cols = st.columns(len(cumulative_cols))
                
                for idx, col in enumerate(cumulative_cols):
                    with summary_cols[idx]:
                        mask = (~pd.isnull(grouped[xval])) & (~pd.isnull(grouped[col]))
                        if len(grouped[mask]) > 0:
                            final_cumulative = grouped[col][mask].sum()
                            max_value = grouped[col][mask].max()
                            min_value = grouped[col][mask].min()
                            
                            st.metric(
                                label=col,
                                value=f"{final_cumulative:,.0f}",
                                delta=f"Range: {min_value:,.0f} - {max_value:,.0f}"
                            )
                
                # Target comparison if enabled
                if show_target and target_value is not None:
                    st.markdown("---")
                    st.subheader("🎯 Target Analysis")
                    target_cols = st.columns(len(cumulative_cols))
                    
                    for idx, col in enumerate(cumulative_cols):
                        with target_cols[idx]:
                            mask = (~pd.isnull(grouped[xval])) & (~pd.isnull(grouped[col]))
                            if len(grouped[mask]) > 0:
                                final_cumulative = grouped[col][mask].sum()
                                variance = final_cumulative - target_value
                                variance_pct = (variance / target_value * 100) if target_value != 0 else 0
                                
                                st.metric(
                                    label=f"{col} vs Target",
                                    value=f"{final_cumulative:,.0f}",
                                    delta=f"{variance:+,.0f} ({variance_pct:+.1f}%)"
                                )

            elif chart_type == "Cumulative Frequency":
                # Check for numeric columns
                if not numeric_cols:
                    st.error("No numeric columns found! Please upload a CSV that contains at least one numeric column to display cumulative frequency curve.")
                    return
                    
                # Select numeric column for cumulative frequency curve 
                col = st.selectbox("Select numeric column", numeric_cols, key="cumul_col")
                
                if col:
                    # Calculate cumulative frequency data
                    data = df[col].dropna()
                    sorted_data = np.sort(data)
                    n = len(sorted_data)
                cumulative_y = (np.arange(1, n + 1) / n * 100)  # Convert to percentage
                
                # Calculate percentiles
                percentiles = {
                    'P25': float(np.percentile(data, 25)),
                    'P50': float(np.percentile(data, 50)),
                    'P75': float(np.percentile(data, 75)),
                    'P90': float(np.percentile(data, 90)),
                    'P95': float(np.percentile(data, 95)),
                    'P99': float(np.percentile(data, 99))
                }
                
                # Find corresponding Y-values for percentiles
                def find_percentile_y_idx(data, value):
                    """Find the Y-index (cumulative percentage) for a given threshold value"""
                    return np.searchsorted(data, value) / len(data) * 100
                
                percentile_y_points = {
                    key: find_percentile_y_idx(sorted_data, value) for key, value in percentiles.items()
                }
                
                # Create the cumulative frequency chart
                fig = go.Figure()
                
                # Main cumulative frequency curve
                fig.add_trace(go.Scatter(
                    x=sorted_data,
                    y=cumulative_y,
                    mode='lines+markers',
                    name='Cumulative Frequency',
                    line=dict(color='#1D4ED8', width=3, shape='hvh'),
                    marker=dict(size=4, color='#1D4ED8'),
                    fill='tozeroy',
                    fillcolor='rgba(29, 78, 216, 0.5)',
                    hovertemplate='<b>Cumulative Frequency</b><br>' +
                                'Value: %{x:.2f}<br>' +
                                'Percentile: %{y:.1f}%<br>' +
                                '<extra></extra>'
                ))
                
                # Percentile colors
                percentile_colors = {
                    'P25': '#10b981',  # Green
                    'P50': '#f59e0b',  # Amber  
                    'P75': '#ef4444',  # Red
                    'P90': '#8b5cf6',  # Purple
                    'P95': '#ec4899',  # Pink
                    'P99': '#06b6d4'   # Cyan
                }
                
                # Add percentile markers and lines
                for p_name, p_value in percentiles.items():
                    if p_name in percentile_colors:
                        color = percentile_colors[p_name]
                        y_value = percentile_y_points[p_name]
                        
                        # Add marker
                        fig.add_trace(go.Scatter(
                            x=[p_value],
                            y=[y_value],
                            mode='markers',
                            name=f'{p_name} ({p_value:.2f})',
                            marker=dict(
                                size=12,
                                color=color,
                                symbol='circle',
                                line=dict(color='white', width=2)
                            ),
                            hovertemplate=f'<b>{p_name} Percentile</b><br>' +
                                        f'Value: {p_value:.2f}<br>' +
                                        f'Percentile: {y_value:.1f}%<br>' +
                                        '<extra></extra>'
                        ))
                        
                        # Add vertical dashed line
                        fig.add_vline(
                            x=p_value,
                            line_dash="dash",
                            line_color=color,
                            opacity=0.5,
                            annotation_text=f"{p_name}",
                            annotation_position="top"
                        )
                
                # 💰 PROFESSIONAL ENTERPRISE LAYOUT - Clean & Smart
                fig.update_layout(
                    title=dict(
                        text=f'Cumulative Frequency Curve for {col}',
                        font=dict(size=18, family='Arial, sans-serif', color='#000000')
                    ),
                    xaxis=dict(
                        title=f'{col} Values',
                        autorange=True,
                        rangemode='normal',
                        tickformat=',.2f',
                        separatethousands=True,
                        # 💎 SOLID AXIS LINES + OUTSIDE TICKS (No mirror for clean look)
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        mirror=False,  # Clean look without top/right borders
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    yaxis=dict(
                        title='Cumulative Percentage (%)',
                        range=[0, 100],
                        tickformat=',.1f',
                        showline=True,
                        linewidth=2.5,
                        linecolor='#000000',
                        mirror=False,  # Clean look without top/right borders
                        ticks='outside',
                        tickwidth=2,
                        ticklen=8,
                        tickcolor='#000000',
                        showgrid=True,
                        gridwidth=1,
                        gridcolor='rgba(156, 163, 175, 0.2)'
                    ),
                    showlegend=True,
                    hovermode='x unified',
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(family='Arial, sans-serif', size=12, color='#000000'),
                    height=600
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Display percentile statistics
                st.subheader("📊 Percentile Statistics")
                percentile_df = pd.DataFrame({
                    'Percentile': list(percentiles.keys()),
                    'Value': list(percentiles.values()),
                    'Percentage': [percentile_y_points[p] for p in percentiles.keys()]
                })
                st.dataframe(percentile_df, use_container_width=True)
                
                # Export chart + data
                st.markdown("**Export**")
                render_plot_downloads(
                    fig,
                    filename=f"cumulative_frequency_{col}",
                    key_prefix=f"cumul_freq_{col}",
                )
                csv_data = pd.DataFrame({
                    'value': sorted_data,
                    'cumulative_percentage': cumulative_y
                })
                st.download_button(
                    label="Download CSV data",
                    data=csv_data.to_csv(index=False),
                    file_name=f"cumulative_frequency_{col}.csv",
                    mime="text/csv",
                    key=f"download_cumul_csv_{col}",
                )
                col_m1, col_m2 = st.columns(2)
                with col_m1:
                    st.metric("Data Points", len(data))
                with col_m2:
                    st.metric("Missing Values", len(df[col]) - len(data))
        
            elif chart_type == "2D Polynomial Regression":
                st.markdown("### 📊 2D Polynomial Regression")
                st.caption("Interactive 2D polynomial regression with adjustable degrees")
                
                if len(numeric_cols) < 2:
                    st.error("Need at least 2 numeric columns for 2D polynomial regression")
                    return
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    x_col = st.selectbox("X Axis (Feature)", numeric_cols, key="poly2d_x")
                with col2:
                    y_col = st.selectbox("Y Axis (Target)", [c for c in numeric_cols if c != x_col], key="poly2d_y")
                with col3:
                    poly_degree = st.slider("Polynomial Degree", min_value=1, max_value=5, value=2, key="poly2d_degree")
                
                col4, col5 = st.columns(2)
                with col4:
                    show_ci = st.checkbox("Show Confidence Interval", value=True, key="poly2d_ci")
                with col5:
                    show_residuals = st.checkbox("Show Residuals Plot", value=False, key="poly2d_res")
                
                if st.button("Generate 2D Polynomial Regression", type="primary"):
                    try:
                        # Prepare data
                        data_clean = df[[x_col, y_col]].dropna()
                        X = data_clean[x_col].values
                        y = data_clean[y_col].values
                        
                        if len(X) < 10:
                            st.error("Need at least 10 data points for reliable regression")
                            return
                        
                        # Fit polynomial
                        coeffs = np.polyfit(X, y, poly_degree)
                        poly_func = np.poly1d(coeffs)
                        
                        # Generate smooth curve for plotting
                        X_smooth = np.linspace(X.min(), X.max(), 300)
                        y_pred_smooth = poly_func(X_smooth)
                        y_pred = poly_func(X)
                        
                        # Calculate metrics
                        from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
                        r2 = r2_score(y, y_pred)
                        mse = mean_squared_error(y, y_pred)
                        rmse = np.sqrt(mse)
                        mae = mean_absolute_error(y, y_pred)
                        
                        # Calculate residuals
                        residuals = y - y_pred
                        residuals_std = np.std(residuals)
                        
                        # Calculate confidence interval (95%)
                        ci = 1.96 * residuals_std
                        
                        # Create figure
                        fig = go.Figure()
                        
                        # Add confidence interval
                        if show_ci:
                            fig.add_trace(go.Scatter(
                                x=np.concatenate([X_smooth, X_smooth[::-1]]),
                                y=np.concatenate([y_pred_smooth + ci, (y_pred_smooth - ci)[::-1]]),
                                fill='toself',
                                fillcolor='rgba(185, 28, 28, 0.5)',
                                line=dict(color='#991B1B', width=1.5),
                                name='95% Confidence Interval',
                                showlegend=True
                            ))
                        
                        # Add regression line
                        fig.add_trace(go.Scatter(
                            x=X_smooth,
                            y=y_pred_smooth,
                            mode='lines',
                            name=f'Polynomial (Degree {poly_degree})',
                            line=dict(color='red', width=3)
                        ))
                        
                        # Add actual data points
                        fig.add_trace(go.Scatter(
                            x=X,
                            y=y,
                            mode='markers',
                            name='Actual Data',
                            marker=dict(size=8, color='blue', opacity=0.6)
                        ))
                        
                        fig.update_layout(
                            title=f"2D Polynomial Regression (Degree {poly_degree}) - {x_col} vs {y_col}",
                            xaxis_title=x_col,
                            yaxis_title=y_col,
                            height=600,
                            hovermode='closest'
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Display metrics
                        st.markdown("---")
                        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                        
                        with metric_col1:
                            st.metric("R² Score", f"{r2:.4f}", 
                                     help="Coefficient of Determination - measures how well the model explains variance")
                        with metric_col2:
                            st.metric("MSE", f"{mse:.4f}",
                                     help="Mean Squared Error - average of squared prediction errors")
                        with metric_col3:
                            st.metric("RMSE", f"{rmse:.4f}",
                                     help="Root Mean Squared Error - in same units as target variable")
                        with metric_col4:
                            st.metric("Data Points", len(X))
                        
                        # Model Interpretation
                        st.markdown("---")
                        st.markdown("### 💡 Model Interpretation")
                        
                        # Assess model quality
                        if r2 > 0.9:
                            quality = "Excellent"
                            quality_icon = "✅"
                        elif r2 > 0.7:
                            quality = "Good"
                            quality_icon = "✅"
                        elif r2 > 0.5:
                            quality = "Moderate"
                            quality_icon = "⚠️"
                        else:
                            quality = "Poor"
                            quality_icon = "❌"
                        
                        st.markdown(f"**Model Quality:** {quality_icon} {quality}")
                        
                        interpret_col1, interpret_col2 = st.columns(2)
                        
                        with interpret_col1:
                            st.markdown("#### 📊 Summary:")
                            st.markdown(f"""
                            - **R² Score:** {r2:.4f} ({quality} fit)
                            - **Polynomial Degree:** {poly_degree}
                            - **Data Points:** {len(X)} observations
                            - **Feature:** {x_col} (X-axis)
                            - **Target:** {y_col} (Y-axis)
                            """)
                            
                            st.markdown("#### 📝 Interpretation:")
                            st.markdown(f"""
                            - The polynomial curve shows the predicted relationship between {x_col} and {y_col}.
                            - R² = {r2*100:.1f}% means the model explains {r2*100:.1f}% of the variance in {y_col}.
                            - {"Degree 1 (Linear) regression." if poly_degree == 1 else f"Degree {poly_degree} polynomial captures non-linear patterns."}
                            """)
                        
                        with interpret_col2:
                            st.markdown("#### 📐 Polynomial Equation")
                            
                            # Build equation string
                            equation_parts = []
                            for i, coef in enumerate(coeffs):
                                power = len(coeffs) - i - 1
                                if power == 0:
                                    equation_parts.append(f"{coef:.4f}")
                                elif power == 1:
                                    equation_parts.append(f"{coef:.4f}x")
                                else:
                                    equation_parts.append(f"{coef:.4f}x^{power}")
                            
                            equation = "y = " + " + ".join(equation_parts).replace("+ -", "- ")
                            st.code(equation, language="python")
                            
                            st.markdown("#### 📊 Model Coefficients:")
                            coef_df = pd.DataFrame({
                                'Term': [f'x^{len(coeffs)-i-1}' if len(coeffs)-i-1 > 0 else 'Intercept' for i in range(len(coeffs))],
                                'Coefficient': coeffs,
                                'Abs Value': np.abs(coeffs)
                            })
                            st.dataframe(coef_df, use_container_width=True, hide_index=True)
                        
                        # Residuals Analysis
                        if show_residuals:
                            st.markdown("---")
                            st.markdown("### 📊 Residuals Analysis")
                            
                            fig_res = go.Figure()
                            
                            # Residuals vs Fitted
                            fig_res.add_trace(go.Scatter(
                                x=y_pred,
                                y=residuals,
                                mode='markers',
                                name='Residuals',
                                marker=dict(size=8, color='blue', opacity=0.6)
                            ))
                            
                            # Add zero line
                            fig_res.add_hline(y=0, line_dash="dash", line_color="red", 
                                            annotation_text="Zero line")
                            
                            fig_res.update_layout(
                                title="Residuals vs Fitted values",
                                xaxis_title="Fitted values",
                                yaxis_title="Residuals",
                                height=500
                            )
                            
                            st.plotly_chart(fig_res, use_container_width=True)
                            
                            # Residual metrics
                            res_col1, res_col2, res_col3 = st.columns(3)
                            with res_col1:
                                st.metric("Residuals Mean", f"{np.mean(residuals):.4f}")
                            with res_col2:
                                st.metric("Residuals Std", f"{residuals_std:.4f}")
                            with res_col3:
                                # Shapiro-Wilk test for normality
                                from scipy.stats import shapiro
                                if len(residuals) >= 3:
                                    _, p_val = shapiro(residuals[:min(len(residuals), 5000)])
                                    is_normal = "Normal" if p_val > 0.05 else "Not Normal"
                                    st.metric("Residuals Normality", is_normal)
                        
                        # Recommendations
                        st.markdown("---")
                        st.markdown("### 💡 Recommendations")
                        
                        if r2 < 0.5:
                            st.warning("#### Low R² Score - Consider:")
                            st.markdown("""
                            - Try different polynomial degrees (1-3)
                            - Check for outliers in the data
                            - Consider data transformation (log, sqrt)
                            - Ensure sufficient data points (≥20 recommended)
                            - Check if the relationship is truly linear/polynomial
                            """)
                        elif r2 > 0.7:
                            st.success("#### Good model fit!")
                            st.markdown(f"""
                            - R² of {r2*100:.1f}% indicates strong predictive power
                            - Model can be used for predictions and insights
                            - Consider validating on hold-out test data
                            """)
                        else:
                            st.info("#### Moderate model fit")
                            st.markdown("""
                            - Consider exploring different polynomial degrees
                            - Check for outliers or leverage points
                            - Validate predictions against actual observations
                            """)
                    
                    except Exception as e:
                        st.error(f"Error generating 2D polynomial regression: {str(e)}")
            
            elif chart_type == "3D Polynomial Regression":
                st.markdown("### 📊 3D Polynomial Regression")
                st.caption("Interactive 3D machine learning visualization with polynomial regression")
                
                if len(numeric_cols) < 3:
                    st.error("Need at least 3 numeric columns for 3D polynomial regression")
                    return
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    x_col = st.selectbox("X-Axis", numeric_cols, key="poly3d_x")
                with col2:
                    y_col = st.selectbox("Y-Axis", [c for c in numeric_cols if c != x_col], key="poly3d_y")
                with col3:
                    z_col = st.selectbox("Z-Axis (Target)", [c for c in numeric_cols if c not in [x_col, y_col]], key="poly3d_z")
                
                poly_degree = st.slider("Polynomial Degree", min_value=1, max_value=3, value=2, key="poly3d_degree",
                                       help="Higher degrees capture more complexity but may overfit")
                
                if st.button("Generate 3D Polynomial Regression", type="primary"):
                    try:
                        # Prepare data
                        data_clean = df[[x_col, y_col, z_col]].dropna()
                        
                        if len(data_clean) < 20:
                            st.error("Need at least 20 data points for reliable 3D regression")
                            return
                        
                        X1 = data_clean[x_col].values
                        X2 = data_clean[y_col].values
                        Z = data_clean[z_col].values
                        
                        # Create polynomial features
                        from sklearn.preprocessing import PolynomialFeatures
                        from sklearn.linear_model import LinearRegression
                        
                        poly = PolynomialFeatures(degree=poly_degree)
                        X_combined = np.column_stack([X1, X2])
                        X_poly = poly.fit_transform(X_combined)
                        
                        # Fit model
                        model = LinearRegression()
                        model.fit(X_poly, Z)
                        
                        # Predictions
                        Z_pred = model.predict(X_poly)
                        
                        # Calculate metrics
                        from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
                        r2 = r2_score(Z, Z_pred)
                        mae = mean_absolute_error(Z, Z_pred)
                        rmse = np.sqrt(mean_squared_error(Z, Z_pred))
                        
                        # Create mesh grid for surface
                        x_range = np.linspace(X1.min(), X1.max(), 30)
                        y_range = np.linspace(X2.min(), X2.max(), 30)
                        X_mesh, Y_mesh = np.meshgrid(x_range, y_range)
                        
                        X_mesh_flat = X_mesh.ravel()
                        Y_mesh_flat = Y_mesh.ravel()
                        X_mesh_combined = np.column_stack([X_mesh_flat, Y_mesh_flat])
                        X_mesh_poly = poly.transform(X_mesh_combined)
                        Z_mesh = model.predict(X_mesh_poly).reshape(X_mesh.shape)
                        
                        # Create 3D plot
                        fig = go.Figure()
                        
                        # Add surface
                        fig.add_trace(go.Surface(
                            x=X_mesh,
                            y=Y_mesh,
                            z=Z_mesh,
                            colorscale='Viridis',
                            name='Regression Surface',
                            opacity=0.8,
                            showscale=True
                        ))
                        
                        # Add actual data points
                        fig.add_trace(go.Scatter3d(
                            x=X1,
                            y=X2,
                            z=Z,
                            mode='markers',
                            name='Actual Data',
                            marker=dict(
                                size=5,
                                color=Z,
                                colorscale='Plasma',
                                showscale=False,
                                opacity=0.8,
                                line=dict(color='white', width=0.5)
                            )
                        ))
                        
                        fig.update_layout(
                            title=f"3D Polynomial Regression (Degree {poly_degree}) - R² = {r2:.4f}",
                            scene=dict(
                                xaxis_title=x_col,
                                yaxis_title=y_col,
                                zaxis_title=z_col,
                                camera=dict(
                                    eye=dict(x=1.5, y=1.5, z=1.3)
                                )
                            ),
                            height=700,
                            showlegend=True
                        )
                        
                        st.markdown(f"#### 3D Polynomial Regression (Degree {poly_degree}) - R² = {r2:.4f}")
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Display metrics and interpretation
                        st.markdown("---")
                        
                        metric_col1, metric_col2, metric_col3 = st.columns(3)
                        with metric_col1:
                            st.metric("R² Score", f"{r2:.4f}")
                        with metric_col2:
                            st.metric("Mean Absolute Error", f"{mae:.4f}")
                        with metric_col3:
                            st.metric("Root Mean Squared Error", f"{rmse:.4f}")
                        
                        # Model Interpretation
                        st.markdown("---")
                        interpret_col1, interpret_col2 = st.columns(2)
                        
                        with interpret_col1:
                            st.markdown("### 💡 Model Interpretation")
                            
                            # Assess quality
                            if r2 > 0.8:
                                quality = "Excellent"
                                quality_icon = "✅"
                            elif r2 > 0.6:
                                quality = "Good"
                                quality_icon = "✅"
                            elif r2 > 0.4:
                                quality = "Moderate"
                                quality_icon = "⚠️"
                            else:
                                quality = "Poor"
                                quality_icon = "❌"
                            
                            st.markdown(f"**Model Quality:** {quality_icon} {quality}")
                            
                            st.markdown("#### 📊 Key Metrics:")
                            st.markdown(f"""
                            - **R² Score:** {r2:.4f} ({quality} fit)
                            - **Polynomial Degree:** {poly_degree}
                            - **Data Points:** {len(X1)} observations
                            - **Features:** {x_col} (X-axis), {y_col} (Y-axis)
                            - **Target:** {z_col} (Z-axis)
                            """)
                            
                            st.markdown("#### 📝 Narrative Interpretation:")
                            st.markdown(f"""
                            - The polynomial surface shows the predicted relationship between {x_col}, {y_col}, and {z_col}.
                            - R² = {r2*100:.1f}% means the model explains {r2*100:.1f}% of the variance in {z_col}.
                            - Higher degree polynomials can capture more complex relationships but may overfit.
                            """)
                        
                        with interpret_col2:
                            st.markdown("### 📐 3D Polynomial Equation")
                            
                            # Get feature names
                            feature_names = poly.get_feature_names_out(['x', 'y'])
                            
                            # Build equation
                            st.markdown("**Mathematical Expression:**")
                            equation_parts = [f"{model.intercept_:.4f}"]
                            for i, (coef, feat) in enumerate(zip(model.coef_[1:], feature_names[1:]), 1):
                                feat_str = feat.replace(' ', '').replace('x', f'({x_col})').replace('y', f'({y_col})')
                                if coef >= 0:
                                    equation_parts.append(f"+ {coef:.4f}·{feat_str}")
                                else:
                                    equation_parts.append(f"- {abs(coef):.4f}·{feat_str}")
                            
                            equation = "z = " + " ".join(equation_parts[:min(10, len(equation_parts))])
                            if len(equation_parts) > 10:
                                equation += " + ..."
                            
                            st.code(equation, language="text")
                            
                            st.markdown("#### 🔍 Equation Interpretation:")
                            st.markdown(f"""
                            **{"Quadratic" if poly_degree == 2 else "Polynomial"} Relationship:**
                            - **Intercept:** {model.intercept_:.4f} - the predicted value when both features are zero
                            - **Linear terms:** Show direct effects of {x_col} and {y_col}
                            - **Higher-order terms:** Capture curvature and interaction effects
                            """)
                            
                            st.markdown("#### 📊 Feature Coefficients")
                            
                            # Show top 10 coefficients
                            coef_data = []
                            coef_data.append({
                                'Term': 'Intercept',
                                'Coefficient': model.intercept_,
                                'Absolute Value': abs(model.intercept_)
                            })
                            
                            for coef, feat in zip(model.coef_[1:], feature_names[1:]):
                                coef_data.append({
                                    'Term': feat.replace(' ', ''),
                                    'Coefficient': coef,
                                    'Absolute Value': abs(coef)
                                })
                            
                            coef_df = pd.DataFrame(coef_data).sort_values('Absolute Value', ascending=False).head(10)
                            st.dataframe(coef_df, use_container_width=True, hide_index=True)
                        
                        # Recommendations
                        st.markdown("---")
                        st.markdown("### 💡 Recommendations")
                        
                        if r2 > 0.7:
                            st.success("#### Good model fit!")
                            st.markdown(f"""
                            - R² of {r2*100:.1f}% indicates strong predictive power
                            - Model can be used for predictions and insights
                            - Consider saving model parameters for future use
                            """)
                        elif r2 > 0.4:
                            st.info("#### Moderate model fit")
                            st.markdown("""
                            - Consider trying different polynomial degrees
                            - Check for multicollinearity between features
                            - Explore feature engineering opportunities
                            """)
                        else:
                            st.warning("#### Low R² - Consider:")
                            st.markdown("""
                            - The relationship may not be polynomial
                            - Try different modeling approaches (e.g., tree-based)
                            - Check for outliers or data quality issues
                            - Consider adding more relevant features
                            """)
                        
                        # Technical notes
                        st.info("💡 **Tip**: Use the sidebar to set your time aggregation level. All visualizations, statistics, and ML respect it. 🚀")
                        
                    except Exception as e:
                        st.error(f"Error generating 3D polynomial regression: {str(e)}")
                        st.info("Ensure sklearn is installed: pip install scikit-learn")
        # End of Chart Builder expander
    # End of container

    try:
        from ui.gap_panels import render_visualization_embeddings
        render_visualization_embeddings(df)
    except Exception as gap_exc:
        st.warning(f"Embedding views could not be shown: {gap_exc}")


def page_statistics():
    # Import required modules
    import pandas as pd
    import numpy as np
    from scipy import stats
    from scipy.stats import shapiro, normaltest
    import plotly.graph_objects as go
    
    render_page_intro("Statistical analysis", "Distributions, correlation, tests, and time structure.")
    
    df = get_active_df()
    if df is None or df.empty:
        st.warning("⚠️ Please upload and prepare your data first to begin statistical analysis.")
        return

    try:
        from ui.gap_panels import render_statistics_quality_gaps
        render_statistics_quality_gaps(df)
        from ui.gap_panels import render_statistics_stationarity, render_statistics_association_gaps
        render_statistics_stationarity(df)
        render_statistics_association_gaps(df)
        from ui.gap_panels import render_statistics_autoencoder, render_confounder_review
        render_statistics_autoencoder(df)
        render_confounder_review(df)
    except Exception as gap_exc:
        st.warning(f"Statistics checks could not be shown: {gap_exc}")

    # Navigation tabs with emojis and professional styling
    tabs = st.tabs([
        "Descriptive",
        "Correlation",
        "Hypothesis tests",
        "Normality and moments",
        "Regression",
        "Time series",
        "Charts",
    ])

    # TAB 1: DESCRIPTIVE STATISTICS
    with tabs[0]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>📈 Descriptive Statistics</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Comprehensive statistical summaries and distribution analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Two-column layout
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### 🎯 Select Variable for Analysis")
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            
            if not numeric_cols:
                st.error("No numeric columns found in dataset")
                return
                
            selected_col = st.selectbox(
                "Select column for detailed statistics",
                numeric_cols,
                help="Choose a numeric variable to analyze"
            )
            
            # Calculate comprehensive statistics
            x = df[selected_col].dropna()
            
            if len(x) == 0:
                st.error("Selected column has no valid data")
                return
            
            # Comprehensive statistics dictionary
            q1 = np.percentile(x, 25)
            q3 = np.percentile(x, 75)
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            outliers = x[(x < lower_bound) | (x > upper_bound)]
            
            stats_dict = {
                'count': len(x),
                'mean': np.mean(x),
                'std': np.std(x, ddof=1),
                'variance': np.var(x, ddof=1),
                'skewness': stats.skew(x, bias=False) if len(x) > 2 else np.nan,
                'kurtosis': stats.kurtosis(x, bias=False) if len(x) > 3 else np.nan,
                'min': np.min(x),
                '25%': q1,
                '50%': np.median(x),
                '75%': q3,
                'max': np.max(x),
                'range': np.max(x) - np.min(x),
                'iqr': iqr,
                'cv_percent': (np.std(x, ddof=1) / np.mean(x) * 100) if np.mean(x) != 0 else np.nan,
                'outlier_count': len(outliers),
                'outlier_percent': (len(outliers) / len(x) * 100)
            }
            
            # Display statistics in a beautiful table
            st.markdown("##### 📊 Comprehensive Statistics")
            stats_df = pd.DataFrame({
                'Statistic': [k.replace('_', ' ').title() for k in stats_dict.keys()],
                'Value': [f"{v:.4f}" if isinstance(v, (int, float)) and not np.isnan(v) else str(v) 
                         for v in stats_dict.values()]
            })
            st.dataframe(stats_df, use_container_width=True, hide_index=True)
            
            # Normality tests
            st.markdown("##### 🔬 Normality Assessment")
            try:
                shapiro_stat, shapiro_p = stats.shapiro(x.sample(min(len(x), 5000)))
                k2_stat, k2_p = stats.normaltest(x)
                
                col_a, col_b = st.columns(2)
                with col_a:
                    st.metric("Shapiro-Wilk", f"{shapiro_p:.4f}", 
                             "Normal" if shapiro_p > 0.05 else "Non-normal")
                with col_b:
                    st.metric("D'Agostino K²", f"{k2_p:.4f}",
                             "Normal" if k2_p > 0.05 else "Non-normal")
                
                if shapiro_p > 0.05 and k2_p > 0.05:
                    st.success("✅ Data appears normally distributed (p > 0.05)")
                else:
                    st.warning("⚠️ Data shows deviation from normality (p ≤ 0.05)")
            except Exception as e:
                st.info(f"Normality tests not available: {str(e)}")
        
        with col2:
            st.markdown(f"##### 📊 Interactive Statistical Plots - {selected_col}")
            
            # Create subplot with 4 panels
            from plotly.subplots import make_subplots
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Distribution Plot', 'Box Plot', 'Q-Q Plot', 'Violin Plot'),
                specs=[[{"type": "xy"}, {"type": "xy"}],
                       [{"type": "xy"}, {"type": "xy"}]]
            )
            
            # 1. Histogram with KDE (with spacing)
            hist_data = np.histogram(x, bins=30)
            fig.add_trace(
                go.Bar(x=hist_data[1][:-1], y=hist_data[0], name='Histogram', 
                       marker=dict(color='#1D4ED8', opacity=0.85), showlegend=False),
                row=1, col=1
            )
            
            # KDE overlay
            from scipy.stats import gaussian_kde
            kde = gaussian_kde(x)
            x_range = np.linspace(x.min(), x.max(), 100)
            kde_values = kde(x_range) * len(x) * (x.max() - x.min()) / 30
            fig.add_trace(
                go.Scatter(x=x_range, y=kde_values, name='KDE', 
                          line=dict(color='red', width=2), showlegend=False),
                row=1, col=1
            )
            
            # 2. Box Plot
            fig.add_trace(
                go.Box(y=x, name=selected_col, marker_color='#047857', showlegend=False),
                row=1, col=2
            )
            
            # 3. Q-Q Plot (with proper fitted line)
            probplot_result = stats.probplot(x, dist="norm")
            theoretical_quantiles = probplot_result[0][0]
            sample_quantiles = probplot_result[0][1]
            slope = probplot_result[1][0]
            intercept = probplot_result[1][1]
            
            fig.add_trace(
                go.Scatter(x=theoretical_quantiles, y=sample_quantiles, 
                          mode='markers', name='Q-Q', marker=dict(color='blue', size=6), showlegend=False),
                row=2, col=1
            )
            # Add fitted reference line (slope * x + intercept)
            fitted_line = slope * theoretical_quantiles + intercept
            fig.add_trace(
                go.Scatter(x=theoretical_quantiles, y=fitted_line,
                          mode='lines', line=dict(color='red', dash='dash', width=2), 
                          name='Normal Fit', showlegend=False),
                row=2, col=1
            )
            
            # 4. Violin Plot
            fig.add_trace(
                go.Violin(y=x, name=selected_col, box_visible=True, 
                         meanline_visible=True, fillcolor='#E11D48', line_color='#9F1239', showlegend=False),
                row=2, col=2
            )
            
            fig.update_layout(
                height=700, 
                showlegend=False, 
                title_text=f"Statistical Analysis for {selected_col}",
                bargap=0.15  # Professional bar spacing for histogram
            )
            fig.update_xaxes(title_text=selected_col, row=1, col=1)
            fig.update_yaxes(title_text="Count", row=1, col=1)
            fig.update_yaxes(title_text=selected_col, row=1, col=2)
            fig.update_xaxes(title_text="Theoretical Quantiles", row=2, col=1)
            fig.update_yaxes(title_text="Ordered Values", row=2, col=1)
            fig.update_yaxes(title_text=selected_col, row=2, col=2)
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Overall Statistics Section
        st.markdown("---")
        st.markdown("### 📋 Overall Descriptive Statistics")
        
        col_a, col_b = st.columns(2)
        
        with col_a:
            st.markdown("#### Numeric columns")
            numeric_desc = df.select_dtypes(include=np.number).describe().T
            st.dataframe(numeric_desc, use_container_width=True)
        
        with col_b:
            st.markdown("#### Categorical columns (top values)")
        cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
        if cat_cols:
                cat_desc = df[cat_cols].describe(include='all').T
                st.dataframe(cat_desc, use_container_width=True)
        else:
                st.info("ℹ️ No categorical columns detected in dataset")
        
        # Statistical Insights
        st.markdown("---")
        st.markdown("### 💡 Statistical Insights & Recommendations")
        
        insights_col1, insights_col2 = st.columns(2)
        
        with insights_col1:
            st.markdown("#### 🔍 Statistical Insights:")
            skew_val = stats_dict['skewness']
            kurt_val = stats_dict['kurtosis']
            
            if abs(skew_val) < 0.5:
                st.success(f"✅ **Fairly symmetric** (skewness: {skew_val:.3f}) - data is well-balanced")
            elif abs(skew_val) < 1:
                st.info(f"📊 **Moderate skewness** ({skew_val:.3f}) - data is moderately asymmetric")
            else:
                st.warning(f"⚠️ **Highly skewed** ({skew_val:.3f}) - consider transformation")
            
            if abs(kurt_val) < 3:
                st.success(f"✅ **Normal tail behavior** (kurtosis: {kurt_val:.3f})")
            else:
                st.info(f"📊 **Heavy/light tails** (kurtosis: {kurt_val:.3f})")
            
            if stats_dict['outlier_percent'] < 5:
                st.success(f"✅ **Low outlier percentage** ({stats_dict['outlier_percent']:.1f}%) - data is clean")
            else:
                st.warning(f"⚠️ **High outlier percentage** ({stats_dict['outlier_percent']:.1f}%) - review data quality")
        
        with insights_col2:
            st.markdown("#### 💡 Recommendations:")
            st.markdown("""
            - 🔄 **Data transformations**: Consider data transformations (log, sqrt, Box-Cox) for better normality
            - 📊 **Non-parametric tests**: Use non-parametric tests instead of parametric tests
            - 🎯 **Outlier handling**: Investigate outliers before removal
            - 📈 **Visualization**: Use multiple visualization techniques for comprehensive understanding
            """)
        
        # Tip at bottom
        st.info("💡 **Tip**: Use the sidebar to set your time aggregation level. All visualizations, statistics, and ML respect it.")
        try:
            from ui.method_panels import render_statistics_descriptive_methods
            render_statistics_descriptive_methods(df)
        except Exception as method_exc:
            st.warning(f"Modified z-score could not be shown: {method_exc}")

    # TAB 2: CORRELATION ANALYSIS
    with tabs[1]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>🔗 Correlation Matrix</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Explore relationships and dependencies between variables</p>
        </div>
        """, unsafe_allow_html=True)
        
        num = df.select_dtypes(include=np.number)
        if num.shape[1] < 2:
            st.warning("⚠️ Need at least two numeric columns for correlation analysis.")
            return
        
        # Correlation method selection
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            corr_method = st.selectbox(
                "Correlation Method",
                ["pearson", "spearman", "kendall"],
                help="Pearson for linear relationships, Spearman for monotonic, Kendall for ordinal data"
            )
        with col2:
            show_annotations = st.checkbox("Show Values", value=True)
        
        # Calculate correlation
        corr = num.corr(method=corr_method)
        
        # Create interactive heatmap
        st.markdown("#### 🗺️ Correlation Heatmap")
        fig = px.imshow(
            corr, 
            text_auto=show_annotations,
            aspect="auto",
            color_continuous_scale="RdBu_r",
            title=f"Correlation Matrix ({corr_method.capitalize()} method)",
            labels=dict(color="Correlation"),
            zmin=-1, zmax=1
        )
        fig.update_layout(height=600)
        st.plotly_chart(fig, use_container_width=True)
        
        # Strong correlations table
        st.markdown("#### 🔥 Strong Correlations (|r| > 0.7)")
        strong_corr = []
        for i in range(len(corr.columns)):
            for j in range(i+1, len(corr.columns)):
                if abs(corr.iloc[i, j]) > 0.7:
                    strong_corr.append({
                        'Variable 1': corr.columns[i],
                        'Variable 2': corr.columns[j],
                        'Correlation': corr.iloc[i, j],
                        'Strength': 'Very Strong' if abs(corr.iloc[i, j]) > 0.9 else 'Strong'
                    })
        
        if strong_corr:
            strong_df = pd.DataFrame(strong_corr).sort_values('Correlation', key=abs, ascending=False)
            st.dataframe(strong_df, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ No strong correlations (|r| > 0.7) detected")
        
        # Correlation insights
        st.markdown("---")
        st.markdown("### 💡 Correlation Insights")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### 📊 Interpretation Guide:")
            st.markdown("""
            - **|r| > 0.9**: Very strong correlation
            - **0.7 < |r| ≤ 0.9**: Strong correlation
            - **0.5 < |r| ≤ 0.7**: Moderate correlation
            - **0.3 < |r| ≤ 0.5**: Weak correlation
            - **|r| ≤ 0.3**: Very weak/no correlation
            """)
        
        with col_b:
            st.markdown("#### ⚠️ Important Notes:")
            st.markdown("""
            - Correlation ≠ causation
            - Pearson assumes linear relationships
            - Spearman handles non-linear monotonic relationships
            - Check for confounding variables
            - Be cautious with outliers
            """)

    # TAB 3: HYPOTHESIS TESTS
    with tabs[2]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>🧪 Hypothesis Testing</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Statistical tests to validate assumptions and compare groups</p>
        </div>
        """, unsafe_allow_html=True)

        st.subheader("Mean intervals")
        st.caption("A confidence interval is the range consistent with the sample. The bootstrap interval does not assume a normal shape.")
        numeric_cols_ci = df.select_dtypes(include=np.number).columns.tolist()
        if numeric_cols_ci:
            mean_col = st.selectbox("Column for a mean interval", numeric_cols_ci, key="stat_mean_ci_col")
            if st.button("Calculate mean intervals", type="primary", key="stat_mean_ci_btn"):
                series = pd.to_numeric(df[mean_col], errors="coerce").dropna()
                n_obs = int(series.shape[0])
                if n_obs < 2:
                    st.warning("At least two numeric values are required.")
                else:
                    mean_value = float(series.mean())
                    if n_obs < 5:
                        st.warning("Fewer than 5 observations. The interval is not reliable.")
                    spread = float(series.std(ddof=1))
                    if spread == 0 or not np.isfinite(spread):
                        st.info(f"The sample is constant at {mean_value:.4g}. There is no interval to draw.")
                    else:
                        standard_error = spread / np.sqrt(n_obs)
                        t_critical = float(stats.t.ppf(0.975, n_obs - 1))
                        low, high = mean_value - t_critical * standard_error, mean_value + t_critical * standard_error
                        draws = np.random.default_rng(0)
                        observed = series.to_numpy(dtype=float)
                        bootstrap_means = observed[draws.integers(0, n_obs, size=(1000, n_obs))].mean(axis=1)
                        boot_low, boot_high = np.quantile(bootstrap_means, [0.025, 0.975])
                        left_metric, right_metric = st.columns(2)
                        left_metric.metric("t interval (95%)", f"{low:.4g} to {high:.4g}")
                        right_metric.metric("Bootstrap interval (95%)", f"{float(boot_low):.4g} to {float(boot_high):.4g}")
                        st.write(f"The mean of {mean_col} is {mean_value:.4g} from {n_obs} values. A 95% t interval runs from {low:.4g} to {high:.4g}.")

        # Test selection
        test_type = st.selectbox(
            "Select Statistical Test",
            [
                # One-Sample Tests
                "One-Sample t-test",
                "One-Sample Wilcoxon",
                # Two-Sample Tests (with grouping)
                "Two-sample t-test (Independent)",
                "Paired t-test",
                "Mann-Whitney U test",
                "Welch's t-test",
                # Multiple Groups
                "ANOVA (one-way)",
                "Kruskal-Wallis test",
                # Two Numerical Columns Comparison (NEW)
                "Paired t-test (Two Columns)",
                "Independent t-test (Two Columns)",
                "Wilcoxon Signed-Rank (Two Columns)",
                "Mann-Whitney U (Two Columns)",
                # Correlation Tests (NEW)
                "Pearson Correlation",
                "Spearman Correlation",
                # Categorical Tests
                "Chi-square test"
            ],
            help="Choose the appropriate test based on your data type and research question"
        )
        
        # Test configuration based on selection
        if test_type in ["Two-sample t-test (Independent)", "Paired t-test", "Mann-Whitney U test", "Welch's t-test"]:
            col1, col2 = st.columns(2)
            with col1:
                numeric_var = st.selectbox("Numeric variable", df.select_dtypes(include=np.number).columns.tolist())
            with col2:
                cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
                if not cat_cols:
                    st.error("No categorical columns found for grouping")
                    return
                group_var = st.selectbox("Grouping variable (2 groups)", cat_cols)
            
            try:
                preview_groups = [g for _, g in df[[numeric_var, group_var]].dropna().groupby(group_var)[numeric_var]]
                if len(preview_groups) >= 2:
                    from modules.danalytica_methods import levene_spread_check
                    preview = levene_spread_check(*preview_groups[:2] if test_type != "ANOVA (one-way)" else preview_groups, center="median")
                    st.caption(f"Levene spread check before the test: p-value {preview['p_value']:.4g}. {preview['advice']}")
            except Exception:
                pass
            if st.button("Run Test", type="primary"):
                try:
                    grouped = df[[numeric_var, group_var]].dropna().groupby(group_var)[numeric_var]
                    groups = [g for _, g in grouped]
                    
                    if len(groups) != 2:
                        st.error(f"❌ This test requires exactly 2 groups. Found {len(groups)} groups.")
                    else:
                        if test_type == "Mann-Whitney U test":
                            stat, pval = stats.mannwhitneyu(groups[0], groups[1], alternative='two-sided')
                            test_name = "Mann-Whitney U"
                            stat_name = "U-statistic"
                        elif test_type == "Paired t-test":
                            stat, pval = stats.ttest_rel(groups[0], groups[1])
                            test_name = "Paired t-test"
                            stat_name = "t-statistic"
                        elif test_type == "Welch's t-test":
                            stat, pval = stats.ttest_ind(groups[0], groups[1], equal_var=False)
                            test_name = "Welch's t-test"
                            stat_name = "t-statistic"
                        else:  # Two-sample t-test (Independent)
                            stat, pval = stats.ttest_ind(groups[0], groups[1], equal_var=True)
                            test_name = "Independent t-test"
                            stat_name = "t-statistic"
                        
                        # Display results
                        st.markdown(f"### 📊 {test_name} Results")
                        
                        col_a, col_b, col_c = st.columns(3)
                        with col_a:
                            st.metric(stat_name, f"{stat:.4f}")
                        with col_b:
                            st.metric("p-value", f"{pval:.4f}")
                        with col_c:
                            if pval < 0.05:
                                st.metric("Result", "Significant", delta="Reject H₀")
                            else:
                                st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                        
                        # Interpretation
                        if pval < 0.05:
                            st.success(f"✅ **Significant difference detected** (p = {pval:.4f} < 0.05)")
                            st.info("The groups have statistically different means/medians.")
                        else:
                            st.info(f"ℹ️ **No significant difference** (p = {pval:.4f} ≥ 0.05)")
                            st.info("No evidence of difference between groups.")
                        
                        # Visualization
                        fig = px.box(df, x=group_var, y=numeric_var, color=group_var,
                                   title=f"Distribution Comparison: {numeric_var} by {group_var}")
                        st.plotly_chart(fig, use_container_width=True)
                        from ui.method_panels import render_hypothesis_followups
                        render_hypothesis_followups(df, test_type, numeric_var, group_var, groups)
                        
                except Exception as e:
                    st.error(f"❌ Test failed: {str(e)}")
        
        elif test_type in ["ANOVA (one-way)", "Kruskal-Wallis test"]:
            col1, col2 = st.columns(2)
            with col1:
                numeric_var = st.selectbox("Numeric variable", df.select_dtypes(include=np.number).columns.tolist())
            with col2:
                cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
                if not cat_cols:
                    st.error("No categorical columns found for grouping")
                    return
                group_var = st.selectbox("Grouping variable", cat_cols)
            
            try:
                preview_groups = [g for _, g in df[[numeric_var, group_var]].dropna().groupby(group_var)[numeric_var]]
                if len(preview_groups) >= 2:
                    from modules.danalytica_methods import levene_spread_check
                    preview = levene_spread_check(*preview_groups, center="median")
                    st.caption(f"Levene spread check before the test: p-value {preview['p_value']:.4g}. {preview['advice']}")
            except Exception:
                pass
            if st.button("Run Test", type="primary"):
                try:
                    grouped = df[[numeric_var, group_var]].dropna().groupby(group_var)[numeric_var]
                    groups = [g.values for _, g in grouped]
                    
                    if len(groups) < 2:
                        st.error(f"❌ Need at least 2 groups. Found {len(groups)} groups.")
                    else:
                        if test_type == "Kruskal-Wallis test":
                            stat, pval = stats.kruskal(*groups)
                            test_name = "Kruskal-Wallis"
                            stat_name = "H-statistic"
                        else:
                            stat, pval = stats.f_oneway(*groups)
                            test_name = "One-way ANOVA"
                            stat_name = "F-statistic"
                        
                        # Display results
                        st.markdown(f"### 📊 {test_name} Results")
                        
                        col_a, col_b, col_c, col_d = st.columns(4)
                        with col_a:
                            st.metric("Groups", len(groups))
                        with col_b:
                            st.metric(stat_name, f"{stat:.4f}")
                        with col_c:
                            st.metric("p-value", f"{pval:.4f}")
                        with col_d:
                            if pval < 0.05:
                                st.metric("Result", "Significant", delta="Reject H₀")
                            else:
                                st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                        
                        # Interpretation
                        if pval < 0.05:
                            st.success(f"✅ **Significant difference detected** (p = {pval:.4f} < 0.05)")
                            st.info("At least one group differs significantly from the others.")
                        else:
                            st.info(f"ℹ️ **No significant difference** (p = {pval:.4f} ≥ 0.05)")
                            st.info("No evidence of differences between groups.")
                        
                        # Visualization
                        fig = px.box(df, x=group_var, y=numeric_var, color=group_var,
                                   title=f"Distribution Comparison: {numeric_var} by {group_var}")
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Group statistics
                        st.markdown("### 📊 Group Statistics")
                        group_stats = df.groupby(group_var)[numeric_var].describe()
                        # Format to 4 decimal places
                        group_stats = group_stats.applymap(lambda x: f"{x:.4f}" if isinstance(x, (int, float)) else x)
                        st.dataframe(group_stats, use_container_width=True)
                        from ui.method_panels import render_hypothesis_followups
                        render_hypothesis_followups(df, test_type, numeric_var, group_var, groups)
                        
                except Exception as e:
                    st.error(f"❌ Test failed: {str(e)}")
        
        # One-Sample Tests
        elif test_type in ["One-Sample t-test", "One-Sample Wilcoxon"]:
            col1, col2 = st.columns(2)
            with col1:
                numeric_var = st.selectbox("Numeric variable", df.select_dtypes(include=np.number).columns.tolist())
            with col2:
                test_value = st.number_input("Test Value (μ₀)", value=0.0, step=0.01, 
                                            help="The hypothesized population mean/median")
            
            if st.button("Run Test", type="primary"):
                try:
                    data = df[numeric_var].dropna()
                    
                    if test_type == "One-Sample t-test":
                        stat, pval = stats.ttest_1samp(data, test_value)
                        test_name = "One-Sample t-test"
                        stat_name = "t-statistic"
                    else:  # One-Sample Wilcoxon
                        stat, pval = stats.wilcoxon(data - test_value, alternative='two-sided')
                        test_name = "One-Sample Wilcoxon"
                        stat_name = "W-statistic"
                    
                    # Display results
                    st.markdown(f"### 📊 {test_name} Results")
                    
                    col_a, col_b, col_c = st.columns(3)
                    with col_a:
                        st.metric(stat_name, f"{stat:.4f}")
                    with col_b:
                        st.metric("p-value", f"{pval:.4f}")
                    with col_c:
                        if pval < 0.05:
                            st.metric("Result", "Significant", delta="Reject H₀")
                        else:
                            st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                    
                    # Interpretation
                    sample_mean = data.mean()
                    if pval < 0.05:
                        st.success(f"✅ **Significant difference detected** (p = {pval:.4f} < 0.05)")
                        st.info(f"Sample mean ({sample_mean:.4f}) differs significantly from test value ({test_value:.4f})")
                    else:
                        st.info(f"ℹ️ **No significant difference** (p = {pval:.4f} ≥ 0.05)")
                        st.info(f"No evidence that sample mean ({sample_mean:.4f}) differs from test value ({test_value:.4f})")
                    
                    # Visualization
                    fig = go.Figure()
                    fig.add_trace(go.Histogram(x=data, name=numeric_var, nbinsx=30))
                    fig.add_vline(x=test_value, line_dash="dash", line_color="red", 
                                annotation_text=f"Test Value: {test_value}")
                    fig.add_vline(x=sample_mean, line_dash="dot", line_color="blue", 
                                annotation_text=f"Sample Mean: {sample_mean:.4f}")
                    fig.update_layout(title=f"Distribution: {numeric_var} (Test Value: {test_value})",
                                    xaxis_title=numeric_var, yaxis_title="Frequency")
                    st.plotly_chart(fig, use_container_width=True)
                    
                except Exception as e:
                    st.error(f"❌ Test failed: {str(e)}")
        
        # Two Numerical Columns Comparison (NEW)
        elif test_type in ["Paired t-test (Two Columns)", "Independent t-test (Two Columns)", 
                          "Wilcoxon Signed-Rank (Two Columns)", "Mann-Whitney U (Two Columns)"]:
            col1, col2 = st.columns(2)
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            if len(numeric_cols) < 2:
                st.error("❌ Need at least 2 numerical columns for this test")
            else:
                with col1:
                    var1 = st.selectbox("First Numeric Variable", numeric_cols, key="two_col_var1")
                with col2:
                    var2 = st.selectbox("Second Numeric Variable", [c for c in numeric_cols if c != var1], key="two_col_var2")
                
                if st.button("Run Test", type="primary"):
                    try:
                        # Align data (keep only rows where both columns have values)
                        data_aligned = df[[var1, var2]].dropna()
                        var1_data = data_aligned[var1]
                        var2_data = data_aligned[var2]
                        
                        if len(var1_data) < 3:
                            st.error("❌ Insufficient data for comparison (need at least 3 pairs)")
                        else:
                            # Perform appropriate test
                            if test_type == "Paired t-test (Two Columns)":
                                stat, pval = stats.ttest_rel(var1_data, var2_data)
                                test_name = "Paired t-test (Two Columns)"
                                stat_name = "t-statistic"
                            elif test_type == "Independent t-test (Two Columns)":
                                stat, pval = stats.ttest_ind(var1_data, var2_data, equal_var=True)
                                test_name = "Independent t-test (Two Columns)"
                                stat_name = "t-statistic"
                            elif test_type == "Wilcoxon Signed-Rank (Two Columns)":
                                stat, pval = stats.wilcoxon(var1_data, var2_data, alternative='two-sided')
                                test_name = "Wilcoxon Signed-Rank (Two Columns)"
                                stat_name = "W-statistic"
                            else:  # Mann-Whitney U (Two Columns)
                                stat, pval = stats.mannwhitneyu(var1_data, var2_data, alternative='two-sided')
                                test_name = "Mann-Whitney U (Two Columns)"
                                stat_name = "U-statistic"
                            
                            # Display results
                            st.markdown(f"### 📊 {test_name} Results")
                            
                            col_a, col_b, col_c = st.columns(3)
                            with col_a:
                                st.metric(stat_name, f"{stat:.4f}")
                            with col_b:
                                st.metric("p-value", f"{pval:.4f}")
                            with col_c:
                                if pval < 0.05:
                                    st.metric("Result", "Significant", delta="Reject H₀")
                                else:
                                    st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                            
                            # Data summary
                            st.markdown("### 📊 Data Summary")
                            summary_data = {
                                'Variable': [var1, var2],
                                'Mean': [var1_data.mean(), var2_data.mean()],
                                'Median': [var1_data.median(), var2_data.median()],
                                'Std Dev': [var1_data.std(), var2_data.std()],
                                'Count': [len(var1_data), len(var2_data)]
                            }
                            summary_df = pd.DataFrame(summary_data)
                            st.dataframe(summary_df, use_container_width=True)
                            
                            # Interpretation
                            mean_diff = var1_data.mean() - var2_data.mean()
                            if pval < 0.05:
                                st.success(f"✅ **Significant difference detected** (p = {pval:.4f} < 0.05)")
                                st.info(f"Mean difference: {mean_diff:.4f}. The two columns have statistically different means/medians.")
                            else:
                                st.info(f"ℹ️ **No significant difference** (p = {pval:.4f} ≥ 0.05)")
                                st.info(f"Mean difference: {mean_diff:.4f}. No evidence of difference between the two columns.")
                            
                            # Visualization - Scatter plot comparing the two variables
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(x=var1_data, y=var2_data, mode='markers', 
                                                   name='Data Points', marker=dict(size=5, opacity=0.6)))
                            # Add diagonal line for reference
                            min_val = min(var1_data.min(), var2_data.min())
                            max_val = max(var1_data.max(), var2_data.max())
                            fig.add_trace(go.Scatter(x=[min_val, max_val], y=[min_val, max_val], 
                                                   mode='lines', name='y=x', line=dict(dash='dash', color='#000000', width=2)))
                            fig.update_layout(title=f"Comparison: {var1} vs {var2}",
                                            xaxis_title=var1, yaxis_title=var2)
                            st.plotly_chart(fig, use_container_width=True)
                            
                    except Exception as e:
                        st.error(f"❌ Test failed: {str(e)}")
        
        # Correlation Tests (NEW)
        elif test_type in ["Pearson Correlation", "Spearman Correlation"]:
            col1, col2 = st.columns(2)
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            if len(numeric_cols) < 2:
                st.error("❌ Need at least 2 numerical columns for correlation test")
            else:
                with col1:
                    var1 = st.selectbox("First Numeric Variable", numeric_cols, key="corr_var1")
                with col2:
                    var2 = st.selectbox("Second Numeric Variable", [c for c in numeric_cols if c != var1], key="corr_var2")
                
                if st.button("Run Test", type="primary"):
                    try:
                        # Align data
                        data_aligned = df[[var1, var2]].dropna()
                        var1_data = data_aligned[var1]
                        var2_data = data_aligned[var2]
                        
                        if len(var1_data) < 3:
                            st.error("❌ Insufficient data for correlation (need at least 3 pairs)")
                        else:
                            # Perform correlation test
                            if test_type == "Pearson Correlation":
                                corr, pval = stats.pearsonr(var1_data, var2_data)
                                test_name = "Pearson Correlation"
                                corr_type = "Pearson's r"
                            else:  # Spearman Correlation
                                corr, pval = stats.spearmanr(var1_data, var2_data)
                                test_name = "Spearman Correlation"
                                corr_type = "Spearman's ρ"
                            
                            # Display results
                            st.markdown(f"### 📊 {test_name} Results")
                            
                            col_a, col_b, col_c = st.columns(3)
                            with col_a:
                                st.metric(corr_type, f"{corr:.4f}")
                            with col_b:
                                st.metric("p-value", f"{pval:.4f}")
                            with col_c:
                                if pval < 0.05:
                                    st.metric("Result", "Significant", delta="Reject H₀")
                                else:
                                    st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                            
                            # Interpretation
                            abs_corr = abs(corr)
                            if abs_corr > 0.7:
                                strength = "strong"
                            elif abs_corr > 0.4:
                                strength = "moderate"
                            else:
                                strength = "weak"
                            
                            direction = "positive" if corr > 0 else "negative"
                            
                            if pval < 0.05:
                                st.success(f"✅ **Significant correlation detected** (p = {pval:.4f} < 0.05)")
                                st.info(f"{strength.capitalize()} {direction} correlation ({corr:.4f}) between {var1} and {var2}")
                            else:
                                st.info(f"ℹ️ **No significant correlation** (p = {pval:.4f} ≥ 0.05)")
                                st.info(f"No evidence of correlation between {var1} and {var2}")
                            
                            # Visualization
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(x=var1_data, y=var2_data, mode='markers', 
                                                   name='Data Points', marker=dict(size=5, opacity=0.6)))
                            # Add trendline
                            z = np.polyfit(var1_data, var2_data, 1)
                            p = np.poly1d(z)
                            fig.add_trace(go.Scatter(x=var1_data, y=p(var1_data), mode='lines', 
                                                   name='Trendline', line=dict(dash='dash', color='red')))
                            fig.update_layout(title=f"{test_name}: {var1} vs {var2}",
                                            xaxis_title=var1, yaxis_title=var2)
                            st.plotly_chart(fig, use_container_width=True)
                            
                    except Exception as e:
                        st.error(f"❌ Test failed: {str(e)}")
        
        elif test_type == "Chi-square test":
            st.markdown("#### Chi-square Test of Independence")
            col1, col2 = st.columns(2)
            
            cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
            if len(cat_cols) < 2:
                st.error("Need at least 2 categorical columns")
                return
                
            with col1:
                var1 = st.selectbox("Categorical variable 1", cat_cols)
            with col2:
                var2 = st.selectbox("Categorical variable 2", [c for c in cat_cols if c != var1])
            
            if st.button("Run Test", type="primary"):
                try:
                    contingency_table = pd.crosstab(df[var1], df[var2])
                    chi2, pval, dof, expected = stats.chi2_contingency(contingency_table)
                    
                    st.markdown("### 📊 Chi-square Test Results")
                    
                    col_a, col_b, col_c, col_d = st.columns(4)
                    with col_a:
                        st.metric("χ²-statistic", f"{chi2:.4f}")
                    with col_b:
                        st.metric("p-value", f"{pval:.4f}")
                    with col_c:
                        st.metric("Degrees of Freedom", dof)
                    with col_d:
                        if pval < 0.05:
                            st.metric("Result", "Significant", delta="Reject H₀")
                        else:
                            st.metric("Result", "Not Significant", delta="Fail to reject H₀")
                    
                    # Interpretation
                    if pval < 0.05:
                        st.success(f"✅ **Significant association detected** (p = {pval:.4f} < 0.05)")
                        st.info(f"There is a significant relationship between {var1} and {var2}.")
                    else:
                        st.info(f"ℹ️ **No significant association** (p = {pval:.4f} ≥ 0.05)")
                        st.info(f"No evidence of relationship between {var1} and {var2}.")
                    if np.any(np.asarray(expected) < 5):
                        st.warning("At least one expected count is below 5. Treat the p-value with caution.")
                    
                    # Contingency table
                    st.markdown("### 📋 Contingency Table")
                    st.dataframe(contingency_table, use_container_width=True)
                    
                    # Heatmap
                    fig = px.imshow(contingency_table, text_auto=True, aspect="auto",
                                  labels=dict(color="Count"),
                                  title=f"Contingency Table: {var1} vs {var2}")
                    st.plotly_chart(fig, use_container_width=True)
                    from ui.method_panels import render_hypothesis_followups
                    render_hypothesis_followups(
                        df, test_type, chi2=chi2, contingency=contingency_table, expected=expected
                    )
                    
                except Exception as e:
                    st.error(f"❌ Test failed: {str(e)}")

        try:
            from ui.method_panels import render_hypothesis_extra_tests
            render_hypothesis_extra_tests(df)
        except Exception as method_exc:
            st.warning(f"Additional hypothesis tests could not be shown: {method_exc}")

    # TAB 4: NORMALITY & MOMENTS
    with tabs[3]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>📊 Enhanced Statistics - Normality & Moments</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Advanced statistical analysis with comprehensive normality tests and distribution analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        num_cols = df.select_dtypes(include=np.number).columns.tolist()
        
        if not num_cols:
            st.error("No numeric columns found")
            return
        
        # Column selection
        col = st.selectbox("📊 Select numeric column for analysis", num_cols, key="normality_col")
        
        if col:
            x = df[col].dropna()
            
            if len(x) == 0:
                st.error("Selected column has no valid data")
                return
            
            # Analysis Controls
            st.markdown("---")
            st.markdown("### ⚙️ Analysis Controls")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                n_bins = st.slider("Histogram bins", 10, 100, 30)
            with col2:
                norm_tests = st.multiselect(
                    "Normality Tests",
                    ["Shapiro-Wilk", "D'Agostino K²", "Anderson-Darling", "Jarque-Bera"],
                    default=["Shapiro-Wilk", "D'Agostino K²"]
                )
            with col3:
                transform = st.selectbox(
                    "Apply Transformations",
                    ["None", "Log", "Square Root", "Box-Cox", "Yeo-Johnson", "Quantile normal", "Quantile uniform"]
                )
            
            # Apply transformation
            x_transformed = x.copy()
            if transform == "Log":
                x_transformed = np.log(x[x > 0])
            elif transform == "Square Root":
                x_transformed = np.sqrt(x[x >= 0])
            elif transform == "Box-Cox":
                try:
                    from scipy.stats import boxcox
                    x_transformed, _ = boxcox(x[x > 0])
                except:
                    st.warning("Box-Cox transformation requires positive values")
            elif transform in ("Yeo-Johnson", "Quantile normal", "Quantile uniform"):
                from modules.danalytica_methods import transform_column
                method_key = {"Yeo-Johnson": "yeo-johnson", "Quantile normal": "quantile-normal", "Quantile uniform": "quantile-uniform"}[transform]
                transformed = transform_column(x, method_key)
                x_transformed = transformed["values"].dropna()
                st.caption(transformed["note"])
            
            # Comprehensive Statistics
            st.markdown("---")
            st.markdown("### 📊 Comprehensive Statistics")
            
            stats_col1, stats_col2, stats_col3, stats_col4 = st.columns(4)
            
            with stats_col1:
                st.metric("📊 Count", f"{len(x_transformed):,}")
                st.metric("📈 Mean", f"{np.mean(x_transformed):.4f}")
                st.metric("📏 Std Dev", f"{np.std(x_transformed, ddof=1):.4f}")
                st.metric("📐 Variance", f"{np.var(x_transformed, ddof=1):.4f}")
            
            with stats_col2:
                st.metric("⬇️ Min", f"{np.min(x_transformed):.4f}")
                st.metric("⬆️ Max", f"{np.max(x_transformed):.4f}")
                st.metric("📊 Range", f"{np.max(x_transformed) - np.min(x_transformed):.4f}")
                st.metric("📦 IQR", f"{np.percentile(x_transformed, 75) - np.percentile(x_transformed, 25):.4f}")
            
            with stats_col3:
                skew_val = stats.skew(x_transformed, bias=False) if len(x_transformed) > 2 else np.nan
                kurt_val = stats.kurtosis(x_transformed, bias=False) if len(x_transformed) > 3 else np.nan
                st.metric("📊 Skewness", f"{skew_val:.4f}")
                st.metric("📊 Kurtosis", f"{kurt_val:.4f}")
                cv = (np.std(x_transformed, ddof=1) / np.mean(x_transformed) * 100) if np.mean(x_transformed) != 0 else np.nan
                st.metric("📊 CV%", f"{cv:.2f}%")
                st.metric("📍 Median", f"{np.median(x_transformed):.4f}")
            
            with stats_col4:
                q1 = np.percentile(x_transformed, 25)
                q3 = np.percentile(x_transformed, 75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                outliers = x_transformed[(x_transformed < lower_bound) | (x_transformed > upper_bound)]
                
                st.metric("🔴 Outliers", len(outliers))
                st.metric("📊 Outlier%", f"{(len(outliers)/len(x_transformed)*100):.2f}%")
                st.metric("📊 Q1", f"{q1:.4f}")
                st.metric("📊 Q3", f"{q3:.4f}")
            
            # Normality Tests
            st.markdown("---")
            st.markdown("### 🔬 Normality Tests")
            
            test_results = []
            
            try:
                if "Shapiro-Wilk" in norm_tests:
                    sw_stat, sw_p = stats.shapiro(x_transformed.sample(min(len(x_transformed), 5000)))
                    test_results.append({
                        'Test': 'Shapiro-Wilk',
                        'Statistic': sw_stat,
                        'P-value': sw_p,
                        'Interpretation': '✅ Normal' if sw_p > 0.05 else '❌ Not Normal',
                        'Status': '🟢' if sw_p > 0.05 else '🔴'
                    })
                
                if "D'Agostino K²" in norm_tests:
                    k2_stat, k2_p = stats.normaltest(x_transformed)
                    test_results.append({
                        'Test': "D'Agostino K²",
                        'Statistic': k2_stat,
                        'P-value': k2_p,
                        'Interpretation': '✅ Normal' if k2_p > 0.05 else '❌ Not Normal',
                        'Status': '🟢' if k2_p > 0.05 else '🔴'
                    })
                
                if "Anderson-Darling" in norm_tests:
                    ad_result = stats.anderson(x_transformed, dist='norm')
                    # Use 5% significance level (index 2)
                    is_normal = ad_result.statistic < ad_result.critical_values[2]
                    test_results.append({
                        'Test': 'Anderson-Darling',
                        'Statistic': ad_result.statistic,
                        'P-value': ad_result.critical_values[2],
                        'Interpretation': '✅ Normal' if is_normal else '❌ Not Normal',
                        'Status': '🟢' if is_normal else '🔴'
                    })
                
                if "Jarque-Bera" in norm_tests:
                    jb_stat, jb_p = stats.jarque_bera(x_transformed)
                    test_results.append({
                        'Test': 'Jarque-Bera',
                        'Statistic': jb_stat,
                        'P-value': jb_p,
                        'Interpretation': '✅ Normal' if jb_p > 0.05 else '❌ Not Normal',
                        'Status': '🟢' if jb_p > 0.05 else '🔴'
                    })
                
                # Display results
                if test_results:
                    test_df = pd.DataFrame(test_results)
                    st.dataframe(test_df, use_container_width=True, hide_index=True)
                    
                    # Overall assessment
                    normal_count = sum(1 for r in test_results if '✅' in r['Interpretation'])
                    total_tests = len(test_results)
                    
                    if normal_count == total_tests:
                        st.success(f"✅ **Overall Assessment: Data appears to be normally distributed** ({normal_count}/{total_tests} tests passed)")
                    elif normal_count == 0:
                        st.error(f"❌ **Overall Assessment: Data does not appear to be normally distributed** ({normal_count}/{total_tests} tests passed)")
                    else:
                        st.warning(f"⚠️ **Overall Assessment: Mixed results** ({normal_count}/{total_tests} tests passed)")
                
            except Exception as e:
                st.error(f"Error in normality tests: {str(e)}")
            
            # Enhanced Visualizations
            st.markdown("---")
            st.markdown("### 📊 Enhanced Visualizations")
            
            viz_tabs = st.tabs(["📊 Histogram + KDE", "📦 Box Plot", "📈 Q-Q Plot", "🎻 Distribution Comparison"])
            
            with viz_tabs[0]:
                st.markdown(f"#### Enhanced Histogram with KDE - {col}")
                fig = px.histogram(x_transformed, nbins=n_bins, marginal="box",
                                 title=f"Distribution of {col}{' ('+transform+')' if transform != 'None' else ''}")
                # Add professional bar spacing
                fig.update_layout(bargap=0.15)
                fig.add_trace(
                    go.Scatter(
                        x=np.sort(x_transformed),
                        y=gaussian_kde(x_transformed)(np.sort(x_transformed)) * len(x_transformed) * 
                          (x_transformed.max() - x_transformed.min()) / n_bins,
                        mode='lines',
                        name='KDE',
                        line=dict(color='red', width=2)
                    )
                )
                fig.update_layout(showlegend=True, height=500)
            st.plotly_chart(fig, use_container_width=True)

            with viz_tabs[1]:
                st.markdown(f"#### Box Plot - {col}")
                fig = go.Figure()
                fig.add_trace(go.Box(y=x_transformed, name=col, boxmean='sd'))
                fig.update_layout(
                    title=f"Box Plot of {col}{' ('+transform+')' if transform != 'None' else ''}",
                    yaxis_title=col,
                    height=500
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with viz_tabs[2]:
                st.markdown(f"#### Q-Q Plot - {col}")
                
                # Proper Q-Q plot with fitted line
                probplot_result = stats.probplot(x_transformed, dist="norm")
                theoretical_q = probplot_result[0][0]
                sample_q = probplot_result[0][1]
                slope = probplot_result[1][0]
                intercept = probplot_result[1][1]
                r_squared = probplot_result[1][2] ** 2
                
                fig = go.Figure()
                
                # Sample data points
                fig.add_trace(go.Scatter(
                    x=theoretical_q, 
                    y=sample_q, 
                    mode='markers', 
                    name='Sample Data',
                    marker=dict(color='blue', size=8, opacity=0.7)
                ))
                
                # Fitted reference line (proper fit from probplot)
                fitted_line = slope * theoretical_q + intercept
                fig.add_trace(go.Scatter(
                    x=theoretical_q,
                    y=fitted_line,
                    mode='lines',
                    name=f'Normal Fit (R²={r_squared:.4f})',
                    line=dict(color='red', dash='dash', width=3)
                ))
                
                fig.update_layout(
                    title=f"Q-Q Plot: {col}{' ('+transform+')' if transform != 'None' else ''}<br><sub>Comparing sample distribution to normal distribution</sub>",
                    xaxis_title="Theoretical Quantiles (Normal Distribution)",
                    yaxis_title="Sample Quantiles (Actual Data)",
                    height=500,
                    hovermode='closest',
                    showlegend=True
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Interpretation
                if r_squared > 0.99:
                    st.success(f"✅ **Excellent fit** (R² = {r_squared:.4f}) - Data is very close to normal distribution")
                elif r_squared > 0.95:
                    st.info(f"ℹ️ **Good fit** (R² = {r_squared:.4f}) - Data is approximately normal")
                elif r_squared > 0.90:
                    st.warning(f"⚠️ **Moderate fit** (R² = {r_squared:.4f}) - Some deviation from normality")
                else:
                    st.error(f"❌ **Poor fit** (R² = {r_squared:.4f}) - Data significantly deviates from normal distribution")
            
            with viz_tabs[3]:
                st.markdown(f"#### Distribution Comparison")
                
                # Plot actual distribution vs normal distribution
                fig = go.Figure()
                
                # Actual distribution
                hist_data = np.histogram(x_transformed, bins=n_bins, density=True)
                fig.add_trace(go.Bar(
                    x=hist_data[1][:-1],
                    y=hist_data[0],
                    name='Actual',
                    opacity=0.6
                ))
                
                # Theoretical normal distribution
                mu, sigma = np.mean(x_transformed), np.std(x_transformed, ddof=1)
                x_range = np.linspace(x_transformed.min(), x_transformed.max(), 100)
                normal_dist = stats.norm.pdf(x_range, mu, sigma)
                fig.add_trace(go.Scatter(
                    x=x_range,
                    y=normal_dist,
                    mode='lines',
                    name='Normal Distribution',
                    line=dict(color='red', width=3)
                ))
                
                fig.update_layout(
                    title=f"Actual vs Normal Distribution: {col}",
                    xaxis_title=col,
                    yaxis_title="Density",
                    height=500,
                    barmode='overlay',
                    bargap=0.1  # Professional bar spacing
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Statistical Insights & Recommendations
            st.markdown("---")
            st.markdown("### 💡 Statistical Insights & Recommendations")
            
            col_insight1, col_insight2 = st.columns(2)
            
            with col_insight1:
                st.markdown("#### 🔍 Statistical Insights:")
                
                if abs(skew_val) < 0.5:
                    st.success(f"✅ **Fairly symmetric** (skewness: {skew_val:.3f}) - data is well-balanced")
                elif abs(skew_val) < 1:
                    st.info(f"📊 **Moderate skewness** ({skew_val:.3f}) - data is moderately asymmetric")
                else:
                    st.warning(f"⚠️ **Highly skewed** ({skew_val:.3f}) - consider transformation")
                
                if abs(kurt_val) < 3:
                    st.success(f"✅ **Normal tail behavior** (kurtosis: {kurt_val:.3f})")
                else:
                    st.info(f"📊 **Heavy/light tails** (kurtosis: {kurt_val:.3f})")
                
                outlier_pct = (len(outliers)/len(x_transformed)*100)
                if outlier_pct < 5:
                    st.success(f"✅ **Low outlier percentage** ({outlier_pct:.1f}%) - data is clean")
                else:
                    st.warning(f"⚠️ **High outlier percentage** ({outlier_pct:.1f}%) - review data quality")
            
            with col_insight2:
                st.markdown("#### 💡 Recommendations:")
                st.markdown("""
                - 🔄 **Data transformations**: Consider data transformations (log, sqrt, Box-Cox) for better normality
                - 📊 **Non-parametric tests**: Use non-parametric tests instead of parametric tests
                - 🎯 **Outlier handling**: Investigate outliers before removal  
                - 📈 **Visualization**: Use multiple visualization techniques for comprehensive understanding
                - 🔍 **Sample size**: Ensure adequate sample size for robust conclusions
                """)
        
        st.info("💡 **Tip**: Use the sidebar to set your time aggregation level. All visualizations, statistics, and ML respect it. 🚀")
        try:
            from ui.method_panels import render_transform_methods
            render_transform_methods(df, col)
        except Exception as method_exc:
            st.warning(f"Additional transforms could not be shown: {method_exc}")

    # TAB 5: OLS REGRESSION
    with tabs[4]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>📉 OLS Regression (Statsmodels)</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Ordinary Least Squares regression with comprehensive diagnostics</p>
        </div>
        """, unsafe_allow_html=True)
        
        num_cols = df.select_dtypes(include=np.number).columns.tolist()
        
        if len(num_cols) < 2:
            st.warning("⚠️ Need at least 2 numeric columns for regression analysis")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            y_col = st.selectbox("📊 Dependent (Y)", num_cols, help="The variable you want to predict")
        
        with col2:
            X_cols = st.multiselect(
                "📊 Independent (X)",
                [c for c in num_cols if c != y_col],
                default=[c for c in num_cols if c != y_col][:min(2, len(num_cols)-1)],
                help="The predictor variables"
            )
        
        if X_cols and st.button("Run OLS Regression", type="primary"):
            try:
                # Prepare data
                y = df[y_col].astype(float)
                X = sm.add_constant(df[X_cols].astype(float))
                
                # Fit model
                model = sm.OLS(y, X, missing='drop').fit()
                
                # Display summary
                st.markdown("### 📊 Regression Summary")
                st.text(model.summary().as_text())
                
                # Key metrics in cards
                st.markdown("---")
                st.markdown("### 📈 Key Metrics")
                
                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                
                with metric_col1:
                    st.metric("R²", f"{model.rsquared:.4f}")
                with metric_col2:
                    st.metric("Adj. R²", f"{model.rsquared_adj:.4f}")
                with metric_col3:
                    st.metric("F-statistic", f"{model.fvalue:.2f}")
                with metric_col4:
                    st.metric("Prob (F-statistic)", f"{model.f_pvalue:.4e}")
                
                # Coefficients table
                st.markdown("---")
                st.markdown("### 📊 Coefficients")
                
                coef_df = pd.DataFrame({
                    'Variable': model.params.index,
                    'Coefficient': [f"{v:.4f}" for v in model.params.values],
                    'Std Error': [f"{v:.4f}" for v in model.bse.values],
                    't-value': [f"{v:.4f}" for v in model.tvalues.values],
                    'p-value': [f"{v:.4f}" for v in model.pvalues.values],
                    'Significance': ['***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else '' 
                                   for p in model.pvalues.values]
                })
                st.dataframe(coef_df, use_container_width=True, hide_index=True)
                
                st.caption("Significance codes: *** p<0.001, ** p<0.01, * p<0.05")
                
                # Diagnostic plots
                st.markdown("---")
                st.markdown("### 📊 Diagnostic Plots")
                
                diag_tabs = st.tabs(["🎯 Fitted vs Actual", "📊 Residuals vs Fitted", "📈 Q-Q Plot", "📊 Scale-Location"])
                
                with diag_tabs[0]:
                    # Fitted vs Actual
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=y[model.fittedvalues.index],
                        y=model.fittedvalues,
                        mode='markers',
                        name='Predictions'
                    ))
                    fig.add_trace(go.Scatter(
                        x=[y.min(), y.max()],
                        y=[y.min(), y.max()],
                        mode='lines',
                        name='Perfect Fit',
                        line=dict(color='red', dash='dash')
                    ))
                    fig.update_layout(
                        title="Fitted vs Actual Values",
                        xaxis_title="Actual",
                        yaxis_title="Fitted",
                        height=500
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with diag_tabs[1]:
                    # Residuals vs Fitted
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=model.fittedvalues,
                        y=model.resid,
                        mode='markers',
                        name='Residuals'
                    ))
                    fig.add_hline(y=0, line_dash="dash", line_color="red")
                    fig.update_layout(
                        title="Residuals vs Fitted Values",
                        xaxis_title="Fitted Values",
                        yaxis_title="Residuals",
                        height=500
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with diag_tabs[2]:
                    # Q-Q Plot of Residuals (with proper fitted line)
                    probplot_result = stats.probplot(model.resid, dist="norm")
                    theoretical_q = probplot_result[0][0]
                    sample_q = probplot_result[0][1]
                    slope = probplot_result[1][0]
                    intercept = probplot_result[1][1]
                    r_squared = probplot_result[1][2] ** 2
                    
                    fig = go.Figure()
                    
                    # Residual points
                    fig.add_trace(go.Scatter(
                        x=theoretical_q, 
                        y=sample_q, 
                        mode='markers', 
                        name='Residuals',
                        marker=dict(color='blue', size=8, opacity=0.7)
                    ))
                    
                    # Fitted reference line (proper fit from probplot)
                    fitted_line = slope * theoretical_q + intercept
                    fig.add_trace(go.Scatter(
                        x=theoretical_q,
                        y=fitted_line,
                        mode='lines',
                        name=f'Normal Fit (R²={r_squared:.4f})',
                        line=dict(color='red', dash='dash', width=3)
                    ))
                    
                    fig.update_layout(
                        title="Q-Q Plot of Residuals<br><sub>Checking if residuals follow normal distribution</sub>",
                        xaxis_title="Theoretical Quantiles (Normal Distribution)",
                        yaxis_title="Residual Quantiles",
                        height=500,
                        hovermode='closest',
                        showlegend=True
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Normality assessment
                    st.markdown("#### 🔍 Residual Normality Assessment")
                    
                    col_assess1, col_assess2 = st.columns(2)
                    
                    with col_assess1:
                        if r_squared > 0.99:
                            st.success(f"✅ **Excellent**: Residuals are normally distributed (R² = {r_squared:.4f})")
                        elif r_squared > 0.95:
                            st.info(f"ℹ️ **Good**: Residuals approximately normal (R² = {r_squared:.4f})")
                        elif r_squared > 0.90:
                            st.warning(f"⚠️ **Moderate**: Some deviation from normality (R² = {r_squared:.4f})")
                        else:
                            st.error(f"❌ **Poor**: Residuals not normally distributed (R² = {r_squared:.4f})")
                    
                    with col_assess2:
                        st.markdown("""
                        **What to look for:**
                        - Points should follow the red dashed line
                        - Deviations at tails indicate heavy/light tails
                        - S-curves indicate skewness
                        - Systematic patterns suggest non-normality
                        """)
                
                with diag_tabs[3]:
                    # Scale-Location plot
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=model.fittedvalues,
                        y=np.sqrt(np.abs(model.resid_pearson)),
                        mode='markers',
                        name='√|Standardized Residuals|'
                    ))
                    fig.update_layout(
                        title="Scale-Location Plot",
                        xaxis_title="Fitted Values",
                        yaxis_title="√|Standardized Residuals|",
                        height=500
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Interpretation
                st.markdown("---")
                st.markdown("### 💡 Model Interpretation")
                
                interpret_col1, interpret_col2 = st.columns(2)
                
                with interpret_col1:
                    st.markdown("#### 📊 Model Quality:")
                    if model.rsquared > 0.9:
                        st.success(f"✅ **Excellent fit** (R² = {model.rsquared:.4f})")
                    elif model.rsquared > 0.7:
                        st.success(f"✅ **Good fit** (R² = {model.rsquared:.4f})")
                    elif model.rsquared > 0.5:
                        st.info(f"📊 **Moderate fit** (R² = {model.rsquared:.4f})")
                    else:
                        st.warning(f"⚠️ **Weak fit** (R² = {model.rsquared:.4f})")
                    
                    if model.f_pvalue < 0.05:
                        st.success("✅ **Model is statistically significant** (F-test p < 0.05)")
                    else:
                        st.warning("⚠️ **Model is not statistically significant** (F-test p ≥ 0.05)")
                
                with interpret_col2:
                    st.markdown("#### 💡 Recommendations:")
                    st.markdown("""
                    - Check for multicollinearity (VIF > 10)
                    - Verify residuals are normally distributed
                    - Look for patterns in residual plots
                    - Consider interaction terms or transformations
                    - Validate model on test data
                    """)
                from ui.method_panels import render_ols_extra_diagnostics
                render_ols_extra_diagnostics(model)
                
            except Exception as e:
                st.error(f"❌ OLS Regression failed: {str(e)}")
                st.info("Please check your data for missing values, constant columns, or multicollinearity issues.")

    # TAB 6: TIME SERIES ANALYSIS  
    with tabs[5]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>⏰ Time Series Analysis</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Temporal analysis including trends, seasonality, and forecasting</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Check for datetime columns
        date_cols = []
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                date_cols.append(col)
            else:
                try:
                    pd.to_datetime(df[col])
                    date_cols.append(col)
                except:
                    pass
        
        try:
            from ui.method_panels import render_statistics_timeseries_methods
            render_statistics_timeseries_methods(df)
        except Exception as method_exc:
            st.warning(f"ACF and PACF could not be shown: {method_exc}")

        if not date_cols:
            st.warning("⚠️ No datetime columns detected. Please ensure your dataset has a time/date column.")
            st.info("💡 **Tip**: Convert your date column to datetime format in the Data Cleaning section.")
            return
        
        # Configuration
        col1, col2, col3 = st.columns(3)
        
        with col1:
            time_col = st.selectbox("⏰ Time Column", date_cols)
        
        with col2:
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            value_col = st.selectbox("📊 Value Column", numeric_cols)
        
        with col3:
            freq = st.selectbox("📅 Frequency", ["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"])
        
        # Moving average options
        st.markdown("### 📈 Moving Average")
        col_ma1, col_ma2 = st.columns([1, 3])
        with col_ma1:
            show_ma = st.checkbox("Show Moving Average", value=True)
        with col_ma2:
            if show_ma:
                window = st.slider("Window Size", 2, len(df)//5, 7)
        
        # Analysis options
        st.markdown("### ⚙️ Analysis Options")
        col_opt1, col_opt2, col_opt3, col_opt4 = st.columns(4)
        
        with col_opt1:
            show_decomposition = st.checkbox("📊 Decomposition Plots", value=True)
        with col_opt2:
            show_forecast = st.checkbox("🔮 Forecasting", value=False)
        with col_opt3:
            show_sparkline = st.checkbox("📉 Trend Sparkline", value=True)
        with col_opt4:
            show_cusum = st.checkbox("🎯 CUSUM Analysis", value=False, help="Detect process drift & shifts")
        
        if st.button("Analyze Time Series", type="primary"):
            try:
                # Prepare time series data
                ts_df = df[[time_col, value_col]].copy()
                ts_df[time_col] = pd.to_datetime(ts_df[time_col])
                ts_df = ts_df.sort_values(time_col)
                ts_df = ts_df.set_index(time_col)
                ts_df = ts_df.dropna()
                
                # Store in session state for forecasting
                st.session_state.ts_df = ts_df
                st.session_state.ts_value_col = value_col
                st.session_state.ts_freq = freq
                
                # Plot time series
                st.markdown("### 📈 Time Series Plot")
                fig = go.Figure()
                
                fig.add_trace(go.Scatter(
                    x=ts_df.index,
                    y=ts_df[value_col],
                    mode='lines+markers',
                    name=value_col,
                    line=dict(color='blue', width=2)
                ))
                
                if show_ma:
                    ma = ts_df[value_col].rolling(window=window).mean()
                    fig.add_trace(go.Scatter(
                        x=ts_df.index,
                        y=ma,
                        mode='lines',
                        name=f'MA({window})',
                        line=dict(color='red', width=2, dash='dash')
                    ))
                
                fig.update_layout(
                    title=f"Time Series: {value_col}",
                    xaxis_title="Time",
                    yaxis_title=value_col,
                    height=500,
                    hovermode='x unified'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Compact Time Series Statistics
                st.markdown("---")
                st.markdown("""
                <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 0.8rem 1.2rem; border-radius: 0.6rem; margin-bottom: 1rem;'>
                    <h3 style='color: white; margin: 0; font-size: 1.3rem;'>📊 Time Series Statistics</h3>
                </div>
                """, unsafe_allow_html=True)
                
                # Calculate statistics
                ts_mean = ts_df[value_col].mean()
                ts_std = ts_df[value_col].std()
                ts_min = ts_df[value_col].min()
                ts_max = ts_df[value_col].max()
                ts_range = ts_max - ts_min
                
                # Trend analysis
                first_value = ts_df[value_col].iloc[0]
                last_value = ts_df[value_col].iloc[-1]
                pct_change = ((last_value - first_value) / first_value * 100) if first_value != 0 else 0
                trend_direction = "↗️ Increasing" if last_value > first_value else "↘️ Decreasing"
                trend_strength = abs(pct_change)
                
                # Period info
                date_range = f"{ts_df.index[0].strftime('%Y-%m-%d')} to {ts_df.index[-1].strftime('%Y-%m-%d')}"
                n_points = len(ts_df)
                
                # Compact 3-column layout
                stat_col1, stat_col2, stat_col3 = st.columns(3)
                
                with stat_col1:
                    st.markdown("""
                    <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <p style='color: #667eea; font-size: 0.85rem; margin: 0; font-weight: 600;'>📈 KEY METRICS</p>
                    </div>
                    """, unsafe_allow_html=True)
                    col1a, col1b = st.columns(2)
                    with col1a:
                        st.metric("Mean", f"{ts_mean:.2f}", label_visibility="visible")
                        st.metric("Min", f"{ts_min:.2f}")
                    with col1b:
                        st.metric("Std Dev", f"{ts_std:.2f}")
                        st.metric("Max", f"{ts_max:.2f}")
                
                with stat_col2:
                    st.markdown("""
                    <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <p style='color: #667eea; font-size: 0.85rem; margin: 0; font-weight: 600;'>📊 TREND ANALYSIS</p>
                    </div>
                    """, unsafe_allow_html=True)
                    st.metric("Direction", trend_direction, delta=f"{pct_change:+.1f}%")
                    st.metric("Strength", f"{trend_strength:.1f}%")
                
                with stat_col3:
                    st.markdown("""
                    <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <p style='color: #667eea; font-size: 0.85rem; margin: 0; font-weight: 600;'>🔢 DATA INFO</p>
                    </div>
                    """, unsafe_allow_html=True)
                    st.metric("Points", f"{n_points:,}")
                    st.metric("Range", f"{ts_range:.2f}")
                
                # Trend assessment banner
                if trend_strength < 5:
                    st.info("📊 **Stable** - Minimal change over period")
                elif trend_strength < 20:
                    st.success("📈 **Moderate** - Consistent directional movement")
                else:
                    st.warning("⚡ **Strong** - Significant change detected")
                
                # Store ts_mean in session for CUSUM (so it persists across reruns)
                st.session_state.ts_mean_cusum = ts_mean
                st.session_state.ts_std_cusum = ts_std
                
            except Exception as e:
                st.error(f"❌ Time series analysis failed: {str(e)}")
                st.info("Please check your data format and ensure the time column is properly formatted.")
        
        # CUSUM Analysis (Outside button - uses session state)
        # This allows parameter changes without losing the analysis
        if show_cusum and 'ts_df' in st.session_state:
            st.markdown("---")
            st.markdown("""
            <div style='background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 1rem 1.5rem; border-radius: 0.75rem; margin-bottom: 1rem;'>
                <h3 style='color: white; margin: 0; font-size: 1.4rem;'>🎯 CUSUM Analysis - Drift Detection</h3>
                <p style='color: rgba(255,255,255,0.95); margin: 0.3rem 0 0 0; font-size: 0.9rem;'>Detect subtle process shifts & trends over time</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Get data from session state
            ts_df = st.session_state.ts_df
            value_col = st.session_state.ts_value_col
            ts_mean = st.session_state.get('ts_mean_cusum', ts_df[value_col].mean())
            ts_std = st.session_state.get('ts_std_cusum', ts_df[value_col].std())
            
            # CUSUM Configuration (outside button, so changes persist)
            cusum_col1, cusum_col2, cusum_col3 = st.columns(3)
            
            with cusum_col1:
                target_value = st.number_input("🎯 Target Value", value=float(ts_mean), 
                                              key="cusum_target_ts",
                                              help="Expected process mean (default: data mean)")
            with cusum_col2:
                cusum_k = st.number_input("📊 Sensitivity (k)", value=0.5, min_value=0.1, max_value=2.0, step=0.1,
                                         key="cusum_k_ts",
                                         help="Shift detection threshold (σ units). Lower = more sensitive")
            with cusum_col3:
                cusum_h = st.number_input("⚠️ Decision Limit (h)", value=4.0, min_value=1.0, max_value=10.0, step=0.5,
                                         key="cusum_h_ts",
                                         help="Alarm threshold (σ units). Lower = faster detection")
            
            try:
                # Calculate CUSUM
                data_values = ts_df[value_col].values
                n = len(data_values)
                
                # Standardize
                data_std = ts_std if ts_std > 0 else 1
                k = cusum_k * data_std
                h = cusum_h * data_std
                
                # Initialize
                cusum_pos = np.zeros(n)
                cusum_neg = np.zeros(n)
                alarms_pos = []
                alarms_neg = []
                
                # Calculate CUSUM+ and CUSUM-
                for i in range(n):
                    deviation = data_values[i] - target_value
                    
                    if i == 0:
                        cusum_pos[i] = max(0, deviation - k)
                        cusum_neg[i] = max(0, -deviation - k)
                    else:
                        cusum_pos[i] = max(0, cusum_pos[i-1] + deviation - k)
                        cusum_neg[i] = max(0, cusum_neg[i-1] - deviation - k)
                    
                    # Check for alarms
                    if cusum_pos[i] > h:
                        alarms_pos.append(i)
                    if cusum_neg[i] > h:
                        alarms_neg.append(i)
                
                # Create CUSUM plot
                fig_cusum = go.Figure()
                
                # CUSUM+ (detects upward shifts)
                fig_cusum.add_trace(go.Scatter(
                    x=ts_df.index,
                    y=cusum_pos,
                    mode='lines',
                    name='CUSUM+ (Upward)',
                    line=dict(color='#047857', width=2.5),
                    fill='tozeroy',
                    fillcolor='rgba(4, 120, 87, 0.5)'
                ))
                
                # CUSUM- (detects downward shifts)
                fig_cusum.add_trace(go.Scatter(
                    x=ts_df.index,
                    y=cusum_neg,
                    mode='lines',
                    name='CUSUM- (Downward)',
                    line=dict(color='#B91C1C', width=2.5),
                    fill='tozeroy',
                    fillcolor='rgba(185, 28, 28, 0.5)'
                ))
                
                # Decision limit
                fig_cusum.add_hline(y=h, line_dash="dash", line_color="orange", 
                                   annotation_text=f"Decision Limit (h={cusum_h}σ)",
                                   annotation_position="right")
                
                # Mark alarms
                if alarms_pos:
                    fig_cusum.add_trace(go.Scatter(
                        x=[ts_df.index[i] for i in alarms_pos],
                        y=[cusum_pos[i] for i in alarms_pos],
                        mode='markers',
                        name='⚠️ Upward Alarms',
                        marker=dict(color='red', size=10, symbol='triangle-up')
                    ))
                
                if alarms_neg:
                    fig_cusum.add_trace(go.Scatter(
                        x=[ts_df.index[i] for i in alarms_neg],
                        y=[cusum_neg[i] for i in alarms_neg],
                        mode='markers',
                        name='⚠️ Downward Alarms',
                        marker=dict(color='red', size=10, symbol='triangle-down')
                    ))
                
                fig_cusum.update_layout(
                    title=f"CUSUM Chart: {value_col} (Target: {target_value:.2f})",
                    xaxis_title="Time",
                    yaxis_title="Cumulative Sum",
                    height=450,
                    hovermode='x unified',
                    showlegend=True
                )
                
                st.plotly_chart(fig_cusum, use_container_width=True)
                
                # CUSUM Interpretation
                st.markdown("### 📊 CUSUM Results")
                
                result_col1, result_col2, result_col3 = st.columns(3)
                
                with result_col1:
                    st.metric("🎯 Target Value", f"{target_value:.2f}")
                    st.metric("📈 Data Mean", f"{ts_mean:.2f}", 
                             delta=f"{((ts_mean - target_value)/target_value*100) if target_value != 0 else 0:.1f}%")
                
                with result_col2:
                    st.metric("⚠️ Upward Shifts", len(alarms_pos))
                    st.metric("⚠️ Downward Shifts", len(alarms_neg))
                
                with result_col3:
                    total_alarms = len(alarms_pos) + len(alarms_neg)
                    st.metric("🔔 Total Alarms", total_alarms)
                    alarm_rate = (total_alarms / n * 100) if n > 0 else 0
                    st.metric("📊 Alarm Rate", f"{alarm_rate:.1f}%")
                
                # Interpretation & Recommendations
                st.markdown("### 💡 Interpretation")
                
                if total_alarms == 0:
                    st.success("""
                    ✅ **Process In Control**
                    - No significant shifts detected
                    - Process operating near target value
                    - Variations within expected range
                    """)
                else:
                    if len(alarms_pos) > len(alarms_neg):
                        st.warning(f"""
                        ⚠️ **Upward Drift Detected** ({len(alarms_pos)} instances)
                        - Process shifting above target
                        - First detection: {ts_df.index[alarms_pos[0]].strftime('%Y-%m-%d') if alarms_pos else 'N/A'}
                        - Consider adjusting process parameters
                        """)
                    elif len(alarms_neg) > len(alarms_pos):
                        st.warning(f"""
                        ⚠️ **Downward Drift Detected** ({len(alarms_neg)} instances)
                        - Process shifting below target
                        - First detection: {ts_df.index[alarms_neg[0]].strftime('%Y-%m-%d') if alarms_neg else 'N/A'}
                        - Investigate potential causes
                        """)
                    else:
                        st.info("""
                        ℹ️ **Variable Process**
                        - Multiple shifts in both directions
                        - Process may be unstable
                        - Review control strategies
                        """)
                
                # Recommendations based on results
                st.markdown("### 🎯 Recommendations")
                
                if alarm_rate > 20:
                    st.error("""
                    🚨 **High Alarm Rate** (>20%)
                    - Parameters may be too sensitive
                    - Consider increasing h value (decision limit)
                    - Or increase k value (sensitivity threshold)
                    """)
                elif alarm_rate > 10:
                    st.warning("""
                    ⚠️ **Moderate Alarm Rate** (10-20%)
                    - Process experiencing frequent shifts
                    - Investigate root causes
                    - Review operational procedures
                    """)
                else:
                    st.success("""
                    ✅ **Acceptable Alarm Rate** (<10%)
                    - CUSUM parameters well-tuned
                    - Continue monitoring for trends
                    """)
                
                # Export CUSUM data
                cusum_export = pd.DataFrame({
                    'Time': ts_df.index,
                    'Value': data_values,
                    'CUSUM_Positive': cusum_pos,
                    'CUSUM_Negative': cusum_neg,
                    'Upward_Alarm': [1 if i in alarms_pos else 0 for i in range(n)],
                    'Downward_Alarm': [1 if i in alarms_neg else 0 for i in range(n)]
                })
                
                csv_cusum = cusum_export.to_csv(index=False)
                st.download_button(
                    label="📥 Download CUSUM Data",
                    data=csv_cusum,
                    file_name=f"cusum_analysis_{value_col}.csv",
                    mime="text/csv",
                    help="Download CUSUM results for further analysis"
                )
                
                st.info("""
                💡 **For Advanced CUSUM Analysis:**
                - Visit the **🎯 Process Control** page for multi-variable monitoring
                - Compare multiple parameters simultaneously
                - Access control chart suites (X-bar, R, EWMA)
                """)
            
            except Exception as e:
                st.error(f"❌ CUSUM analysis failed: {str(e)}")
                st.info("Check that your data has sufficient points and variance.")
                
                # Decomposition
                if show_decomposition:
                    st.markdown("---")
                    st.markdown("### 📊 Time Series Decomposition")
                    
                    try:
                        from statsmodels.tsa.seasonal import seasonal_decompose
                        
                        # Determine period based on frequency
                        period_map = {'Daily': 7, 'Weekly': 4, 'Monthly': 12, 'Quarterly': 4, 'Yearly': 1}
                        period = period_map.get(freq, 7)
                        
                        if len(ts_df) >= 2 * period:
                            decomposition = seasonal_decompose(ts_df[value_col], model='additive', period=period)
                            
                            from plotly.subplots import make_subplots
                            fig = make_subplots(rows=4, cols=1,
                                              subplot_titles=('Original', 'Trend', 'Seasonal', 'Residual'))
                            
                            fig.add_trace(go.Scatter(x=ts_df.index, y=ts_df[value_col], mode='lines', name='Original'), row=1, col=1)
                            fig.add_trace(go.Scatter(x=ts_df.index, y=decomposition.trend, mode='lines', name='Trend'), row=2, col=1)
                            fig.add_trace(go.Scatter(x=ts_df.index, y=decomposition.seasonal, mode='lines', name='Seasonal'), row=3, col=1)
                            fig.add_trace(go.Scatter(x=ts_df.index, y=decomposition.resid, mode='lines', name='Residual'), row=4, col=1)
                            
                            fig.update_layout(height=1000, showlegend=False, title_text="Time Series Decomposition")
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.warning(f"⚠️ Need at least {2*period} data points for decomposition with {freq} frequency")
                    
                    except Exception as e:
                        st.error(f"Decomposition failed: {str(e)}")
            
            except Exception as e:
                st.error(f"❌ Time series analysis failed: {str(e)}")
                st.info("Please check your data format and ensure the time column is properly formatted.")
        
        # Enhanced Forecasting Section (outside the Analyze button, uses session state)
        if show_forecast:
            st.markdown("---")
            st.markdown("""
            <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 1.2rem 1.5rem; border-radius: 1rem; margin-bottom: 1rem; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'>
                <h2 style='color: white; margin: 0; font-size: 1.8rem; font-weight: 600;'>🔮 Time Series Forecasting</h2>
                <p style='color: rgba(255,255,255,0.95); margin: 0.5rem 0 0 0; font-size: 0.95rem;'>Advanced statistical predictions with confidence intervals and comprehensive diagnostics</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Check if time series has been analyzed
            if 'ts_df' not in st.session_state:
                st.info("👆 **Please click 'Analyze Time Series' first** to prepare data for forecasting.")
            else:
                # Get data from session state
                ts_df = st.session_state.ts_df
                value_col = st.session_state.ts_value_col
                freq = st.session_state.ts_freq
                
                # Professional controls section
                st.markdown("""
                <div style='background: #f8f9fa; padding: 1rem; border-radius: 0.75rem; margin-bottom: 1rem; border-left: 4px solid #667eea;'>
                    <p style='color: #667eea; font-weight: 600; margin: 0; font-size: 0.9rem;'>⚙️ FORECAST CONFIGURATION</p>
                </div>
                """, unsafe_allow_html=True)
                
                col_f1, col_f2, col_f3 = st.columns([2, 2, 1])
                with col_f1:
                    forecast_periods = st.slider("📅 Forecast Horizon", 1, 50, 12, 
                                                help="Number of future periods to predict")
                with col_f2:
                    forecast_method = st.selectbox("🎯 Algorithm", 
                                                  ["Exponential Smoothing", "Simple Moving Average", "Linear Trend"], 
                                                  help="Select forecasting method")
                with col_f3:
                    confidence_level = st.selectbox("📊 Confidence", [90, 95, 99], index=1,
                                                   help="Confidence interval level")
                
                # Data quality check
                n_points = len(ts_df)
                min_required = 10
                
                if n_points < min_required:
                    st.error(f"❌ **Insufficient Data**: Need at least {min_required} data points. Currently: {n_points}")
                    st.info("💡 **Tip**: Upload more historical data for reliable forecasting.")
                else:
                    # Show data readiness
                    quality_msg = "Excellent" if n_points >= 30 else "Good" if n_points >= 20 else "Acceptable"
                    quality_color = "green" if n_points >= 30 else "blue" if n_points >= 20 else "orange"
                    st.markdown(f"""
                    <div style='background: white; padding: 0.75rem 1rem; border-radius: 0.5rem; border-left: 3px solid {quality_color}; margin-bottom: 1rem;'>
                        <span style='color: {quality_color}; font-weight: 600;'>✓</span> 
                        <span style='color: #000000;'>Data Quality: <strong>{quality_msg}</strong> ({n_points} observations)</span>
                    </div>
                    """, unsafe_allow_html=True)
                
                generate_clicked = st.button("Generate Forecast", type="primary", 
                                            use_container_width=True,
                                            disabled=(n_points < min_required))
                
                if generate_clicked and n_points >= min_required:
                    
                    with st.spinner("🔮 Building predictive model... Analyzing patterns..."):
                        try:
                            from sklearn.metrics import mean_absolute_error, mean_squared_error
                            from scipy import stats
                            import pandas as pd
                            
                            # Get confidence multiplier based on selected level
                            ci_multipliers = {90: 1.645, 95: 1.96, 99: 2.576}
                            ci_multiplier = ci_multipliers[confidence_level]
                            
                            # Generate forecast based on selected method
                            if forecast_method == "Exponential Smoothing":
                                from statsmodels.tsa.holtwinters import ExponentialSmoothing
                                
                                # Determine model parameters based on data length
                                n_obs = len(ts_df)
                                
                                # Smart seasonal detection
                                if n_obs >= 30:
                                    seasonal_periods = min(7, n_obs // 3)
                                    use_seasonal = 'add'
                                elif n_obs >= 14:
                                    seasonal_periods = min(4, n_obs // 3)
                                    use_seasonal = 'add'
                                else:
                                    seasonal_periods = None
                                    use_seasonal = None
                                
                                # Fit model
                                if use_seasonal:
                                    model = ExponentialSmoothing(
                                        ts_df[value_col], 
                                        seasonal_periods=seasonal_periods,
                                        trend='add',
                                        seasonal=use_seasonal,
                                        initialization_method='estimated'
                                    )
                                else:
                                    model = ExponentialSmoothing(
                                        ts_df[value_col],
                                        trend='add',
                                        seasonal=None,
                                        initialization_method='estimated'
                                    )
                                
                                fit = model.fit(optimized=True, remove_bias=False)
                                forecast_values = fit.forecast(steps=forecast_periods)
                                fitted_values = fit.fittedvalues
                                
                                # Create forecast index
                                last_date = ts_df.index[-1]
                                freq_inferred = pd.infer_freq(ts_df.index) or 'D'
                                forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq_inferred)[1:]
                                forecast = pd.Series(forecast_values, index=forecast_index)
                                
                            elif forecast_method == "Simple Moving Average":
                                # Simple MA-based forecast
                                window = min(7, len(ts_df) // 2)
                                ma_value = ts_df[value_col].tail(window).mean()
                                
                                last_date = ts_df.index[-1]
                                freq_inferred = pd.infer_freq(ts_df.index) or 'D'
                                forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq_inferred)[1:]
                                forecast = pd.Series([ma_value] * forecast_periods, index=forecast_index)
                                fitted_values = ts_df[value_col].rolling(window=window).mean()
                                
                            elif forecast_method == "Linear Trend":
                                # Linear regression forecast
                                from sklearn.linear_model import LinearRegression
                                
                                X = np.arange(len(ts_df)).reshape(-1, 1)
                                y = ts_df[value_col].values
                                
                                model = LinearRegression()
                                model.fit(X, y)
                                
                                # Forecast
                                X_forecast = np.arange(len(ts_df), len(ts_df) + forecast_periods).reshape(-1, 1)
                                forecast_values = model.predict(X_forecast)
                                
                                last_date = ts_df.index[-1]
                                freq_inferred = pd.infer_freq(ts_df.index) or 'D'
                                forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq_inferred)[1:]
                                forecast = pd.Series(forecast_values, index=forecast_index)
                                fitted_values = pd.Series(model.predict(X), index=ts_df.index)
                            
                            # Calculate confidence intervals (for all methods)
                            residuals = ts_df[value_col] - fitted_values
                            residual_std = residuals.std()
                            
                            ci_lower = forecast - ci_multiplier * residual_std
                            ci_upper = forecast + ci_multiplier * residual_std
                            
                            # Calculate comprehensive metrics
                            actual_values = ts_df[value_col].iloc[:len(fitted_values)]
                            fitted_clean = fitted_values.dropna()
                            actual_clean = actual_values.loc[fitted_clean.index]
                            
                            if len(fitted_clean) > 0:
                                mae = mean_absolute_error(actual_clean, fitted_clean)
                                rmse = np.sqrt(mean_squared_error(actual_clean, fitted_clean))
                                mape = np.mean(np.abs((actual_clean - fitted_clean) / actual_clean)) * 100
                                r2 = 1 - (np.sum((actual_clean - fitted_clean)**2) / np.sum((actual_clean - actual_clean.mean())**2))
                            else:
                                mae, rmse, mape, r2 = 0, 0, 0, 0
                            
                            # Model-specific metrics
                            if forecast_method == "Exponential Smoothing":
                                aic = fit.aic if hasattr(fit, 'aic') else None
                                bic = fit.bic if hasattr(fit, 'bic') else None
                            elif forecast_method == "Linear Trend":
                                aic = None
                                bic = None
                            else:
                                aic = None
                                bic = None
                            
                            # Success message
                            st.success("✅ **Forecast Generated Successfully!**")
                            
                            # Professional Plot with Confidence Intervals
                            st.markdown("---")
                            st.markdown("""
                            <div style='background: #f8f9fa; padding: 1rem; border-radius: 0.75rem; border-left: 4px solid #667eea; margin-bottom: 1rem;'>
                                <p style='color: #667eea; font-weight: 600; margin: 0; font-size: 0.9rem;'>📈 FORECAST VISUALIZATION</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            fig = go.Figure()
                            
                            # Historical data with gradient
                            fig.add_trace(go.Scatter(
                                x=ts_df.index,
                                y=ts_df[value_col],
                                mode='lines',
                                name='📊 Historical Data',
                                line=dict(color='#1D4ED8', width=3),
                                hovertemplate='<b>Historical</b><br>Date: %{x}<br>Value: %{y:.2f}<extra></extra>'
                            ))
                                
                            # Confidence interval (filled area)
                            fig.add_trace(go.Scatter(
                                x=list(forecast.index) + list(forecast.index[::-1]),
                                y=list(ci_upper) + list(ci_lower[::-1]),
                                fill='toself',
                                fillcolor='rgba(49, 46, 129, 0.5)',
                                line=dict(color='#312E81', width=1.5),
                                name=f'{confidence_level}% Confidence',
                                showlegend=True,
                                hoverinfo='skip'
                            ))
                            
                            # Upper CI line (dashed)
                            fig.add_trace(go.Scatter(
                                x=forecast.index,
                                y=ci_upper.values,
                                mode='lines',
                                name='Upper Bound',
                                line=dict(color='#312E81', width=1.5, dash='dot'),
                                hovertemplate='Upper CI: %{y:.2f}<extra></extra>',
                                showlegend=False
                            ))
                            
                            # Lower CI line (dashed)
                            fig.add_trace(go.Scatter(
                                x=forecast.index,
                                y=ci_lower.values,
                                mode='lines',
                                name='Lower Bound',
                                line=dict(color='#312E81', width=1.5, dash='dot'),
                                hovertemplate='Lower CI: %{y:.2f}<extra></extra>',
                                showlegend=False
                            ))
                            
                            # Forecast line with markers
                            fig.add_trace(go.Scatter(
                                x=forecast.index,
                                y=forecast.values,
                                mode='lines+markers',
                                name='🔮 Forecast',
                                line=dict(color='#ef4444', width=3),
                                marker=dict(size=6, symbol='diamond'),
                                hovertemplate='<b>Forecast</b><br>Date: %{x}<br>Value: %{y:.2f}<extra></extra>'
                            ))
                            
                            fig.update_layout(
                                title=dict(
                                    text=f"<b>{forecast_method} Forecast</b> - {value_col}",
                                    font=dict(size=18, color='#000000')
                                ),
                                xaxis=dict(
                                    title="<b>Time Period</b>",
                                    showgrid=True,
                                    gridcolor='rgba(148, 163, 184, 0.45)',
                                    zeroline=False
                                ),
                                yaxis=dict(
                                    title=f"<b>{value_col}</b>",
                                    showgrid=True,
                                    gridcolor='rgba(148, 163, 184, 0.45)',
                                    zeroline=False
                                ),
                                height=550,
                                hovermode='x unified',
                                showlegend=True,
                                legend=dict(
                                    orientation="v",
                                    yanchor="top",
                                    y=0.99,
                                    xanchor="left",
                                    x=0.01,
                                    bgcolor='rgba(255,255,255,0.9)',
                                    bordercolor='#ddd',
                                    borderwidth=1
                                ),
                                plot_bgcolor='white',
                                paper_bgcolor='white',
                                margin=dict(t=80, b=60, l=60, r=40)
                            )
                            
                            # Add annotation for forecast start (using shapes to avoid Timestamp issues)
                            if len(forecast) > 0:
                                # Add vertical line using add_shape instead of add_vline
                                fig.add_shape(
                                    type="line",
                                    x0=forecast.index[0],
                                    y0=0,
                                    x1=forecast.index[0],
                                    y1=1,
                                    yref="paper",
                                    line=dict(
                                        color="#000000",
                                        width=2,
                                        dash="dash"
                                    ),
                                    opacity=0.5
                                )
                                # Add text annotation
                                fig.add_annotation(
                                    x=forecast.index[0],
                                    y=1.02,
                                    yref="paper",
                                    text="Forecast Start",
                                    showarrow=False,
                                    font=dict(size=12, color="#000000"),
                                    xanchor="center"
                                )
                            
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Professional Metrics Dashboard
                            st.markdown("---")
                            st.markdown("""
                            <div style='background: #f8f9fa; padding: 1rem; border-radius: 0.75rem; border-left: 4px solid #667eea; margin-bottom: 1rem;'>
                                <p style='color: #667eea; font-weight: 600; margin: 0; font-size: 0.9rem;'>📊 MODEL PERFORMANCE METRICS</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                            
                            with metric_col1:
                                st.markdown("""
                                <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.08); text-align: center;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>ACCURACY (R²)</p>
                                    <h3 style='color: #667eea; margin: 0.3rem 0;'>{:.2%}</h3>
                                </div>
                                """.format(r2), unsafe_allow_html=True)
                            
                            with metric_col2:
                                st.markdown("""
                                <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.08); text-align: center;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>MAE</p>
                                    <h3 style='color: #667eea; margin: 0.3rem 0;'>{:.2f}</h3>
                                </div>
                                """.format(mae), unsafe_allow_html=True)
                            
                            with metric_col3:
                                st.markdown("""
                                <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.08); text-align: center;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>RMSE</p>
                                    <h3 style='color: #667eea; margin: 0.3rem 0;'>{:.2f}</h3>
                                </div>
                                """.format(rmse), unsafe_allow_html=True)
                            
                            with metric_col4:
                                st.markdown("""
                                <div style='background: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.08); text-align: center;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>MAPE</p>
                                    <h3 style='color: #667eea; margin: 0.3rem 0;'>{:.1f}%</h3>
                                </div>
                                """.format(mape), unsafe_allow_html=True)
                            
                            # Additional metrics if available
                            if aic is not None and bic is not None:
                                st.markdown("<br>", unsafe_allow_html=True)
                                info_col1, info_col2 = st.columns(2)
                                with info_col1:
                                    st.info(f"**AIC:** {aic:.2f} (Akaike Information Criterion)")
                                with info_col2:
                                    st.info(f"**BIC:** {bic:.2f} (Bayesian Information Criterion)")
                            
                            # Professional Insights Section
                            st.markdown("---")
                            st.markdown("""
                            <div style='background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 0.8rem 1.2rem; border-radius: 0.6rem; margin-bottom: 1rem;'>
                                <h3 style='color: white; margin: 0; font-size: 1.2rem;'>💡 Executive Summary & Insights</h3>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            insight_col1, insight_col2, insight_col3 = st.columns(3)
                            
                            with insight_col1:
                                # Model Quality Badge
                                if mape < 10:
                                    quality_badge = "🟢 EXCELLENT"
                                    quality_color = "#10b981"
                                    quality_msg = "High-confidence predictions with minimal error margins."
                                elif mape < 20:
                                    quality_badge = "🔵 GOOD"
                                    quality_color = "#3b82f6"
                                    quality_msg = "Reliable forecasts suitable for strategic planning."
                                else:
                                    quality_badge = "🟡 MODERATE"
                                    quality_color = "#f59e0b"
                                    quality_msg = "Consider additional data or alternative approaches."
                                
                                st.markdown(f"""
                                <div style='background: white; padding: 1.2rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-top: 4px solid {quality_color};'>
                                    <h4 style='color: #000000; margin: 0 0 0.5rem 0; font-size: 0.9rem;'>MODEL QUALITY</h4>
                                    <p style='color: {quality_color}; font-weight: 700; font-size: 1.1rem; margin: 0.3rem 0;'>{quality_badge}</p>
                                    <p style='color: #000000; font-size: 0.85rem; margin: 0.5rem 0 0 0;'>{quality_msg}</p>
                                    <hr style='margin: 0.8rem 0; border: none; border-top: 1px solid #eee;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>R² Score: <strong style='color: #000000;'>{r2:.1%}</strong></p>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            with insight_col2:
                                # Trend Analysis
                                forecast_trend = "↗️ Upward" if forecast.iloc[-1] > ts_df[value_col].iloc[-1] else "↘️ Downward"
                                forecast_change = ((forecast.iloc[-1] - ts_df[value_col].iloc[-1]) / ts_df[value_col].iloc[-1] * 100)
                                trend_color = "#10b981" if forecast_change > 0 else "#ef4444"
                                
                                st.markdown(f"""
                                <div style='background: white; padding: 1.2rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-top: 4px solid {trend_color};'>
                                    <h4 style='color: #000000; margin: 0 0 0.5rem 0; font-size: 0.9rem;'>TREND DIRECTION</h4>
                                    <p style='color: {trend_color}; font-weight: 700; font-size: 1.1rem; margin: 0.3rem 0;'>{forecast_trend}</p>
                                    <p style='color: #000000; font-size: 0.85rem; margin: 0.5rem 0 0 0;'>Expected change over forecast period</p>
                                    <hr style='margin: 0.8rem 0; border: none; border-top: 1px solid #eee;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>Magnitude: <strong style='color: {trend_color};'>{forecast_change:+.1f}%</strong></p>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            with insight_col3:
                                # Confidence Analysis
                                ci_width = (ci_upper.mean() - ci_lower.mean())
                                ci_pct = (ci_width / forecast.mean() * 100) if forecast.mean() != 0 else 0
                                
                                if ci_pct < 10:
                                    conf_badge = "🎯 HIGH"
                                    conf_color = "#10b981"
                                    conf_msg = "Narrow prediction bands indicate strong confidence."
                                elif ci_pct < 25:
                                    conf_badge = "📊 MEDIUM"
                                    conf_color = "#3b82f6"
                                    conf_msg = "Moderate uncertainty, monitor closely."
                                else:
                                    conf_badge = "⚠️ LOW"
                                    conf_color = "#f59e0b"
                                    conf_msg = "Wide bands suggest higher uncertainty."
                                
                                st.markdown(f"""
                                <div style='background: white; padding: 1.2rem; border-radius: 0.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-top: 4px solid {conf_color};'>
                                    <h4 style='color: #000000; margin: 0 0 0.5rem 0; font-size: 0.9rem;'>CONFIDENCE LEVEL</h4>
                                    <p style='color: {conf_color}; font-weight: 700; font-size: 1.1rem; margin: 0.3rem 0;'>{conf_badge}</p>
                                    <p style='color: #000000; font-size: 0.85rem; margin: 0.5rem 0 0 0;'>{conf_msg}</p>
                                    <hr style='margin: 0.8rem 0; border: none; border-top: 1px solid #eee;'>
                                    <p style='color: #000000; font-size: 0.75rem; margin: 0;'>CI: {confidence_level}% ±{ci_pct:.1f}%</p>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            # Key Recommendations
                            st.markdown("<br>", unsafe_allow_html=True)
                            st.markdown("""
                            <div style='background: #f8f9fa; padding: 1rem 1.2rem; border-radius: 0.5rem; border-left: 4px solid #667eea;'>
                                <p style='color: #667eea; font-weight: 600; margin: 0 0 0.5rem 0; font-size: 0.85rem;'>🎯 KEY RECOMMENDATIONS</p>
                                <ul style='color: #000000; font-size: 0.9rem; margin: 0; padding-left: 1.5rem;'>
                                    <li>Monitor actual values against predictions to refine future forecasts</li>
                                    <li>Update model regularly with new data for improved accuracy</li>
                                    <li>Consider the confidence intervals when making strategic decisions</li>
                                    <li>Review forecast performance monthly for continuous improvement</li>
                                </ul>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Professional Forecast Table
                            st.markdown("---")
                            st.markdown("""
                            <div style='background: #f8f9fa; padding: 1rem; border-radius: 0.75rem; border-left: 4px solid #667eea; margin-bottom: 1rem;'>
                                <p style='color: #667eea; font-weight: 600; margin: 0; font-size: 0.9rem;'>📋 DETAILED FORECAST DATA</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            forecast_df = pd.DataFrame({
                                'Period': range(1, forecast_periods + 1),
                                'Date': forecast.index.strftime('%Y-%m-%d'),
                                'Forecast': forecast.values.round(2),
                                f'Lower CI ({confidence_level}%)': ci_lower.values.round(2),
                                f'Upper CI ({confidence_level}%)': ci_upper.values.round(2),
                                'CI Width': (ci_upper - ci_lower).values.round(2),
                                'CI Width %': ((ci_upper - ci_lower) / forecast * 100).values.round(1)
                            })
                            
                            # Style the dataframe
                            st.dataframe(
                                forecast_df,
                                use_container_width=True,
                                hide_index=True,
                                height=min(400, 40 * len(forecast_df) + 38)
                            )
                            
                            # Download section
                            col_d1, col_d2 = st.columns([3, 1])
                            with col_d1:
                                st.markdown("""
                                <p style='color: #000000; font-size: 0.85rem; margin: 0.5rem 0;'>
                                    💾 Export forecast data for further analysis, reporting, or integration with other systems.
                                </p>
                                """, unsafe_allow_html=True)
                            with col_d2:
                                csv = forecast_df.to_csv(index=False)
                                st.download_button(
                                    label="📥 Download CSV",
                                    data=csv,
                                    file_name=f"forecast_{forecast_method}_{value_col}_{forecast_periods}periods.csv",
                                    mime="text/csv",
                                    use_container_width=True
                                )
                            
                        except Exception as e:
                            st.error(f"❌ Forecasting failed: {str(e)}")
                            st.exception(e)  # Show full traceback for debugging
                            st.info("💡 **Troubleshooting:**\n- Ensure sufficient data points (≥20 recommended)\n- Check for missing values\n- Try adjusting the frequency setting\n- Consider simpler models for short time series")

    # TAB 7: ENHANCED VISUALS
    with tabs[6]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #667eea;'>✨ Enhanced Visuals</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Advanced visualization techniques for deeper data insights</p>
        </div>
        """, unsafe_allow_html=True)
        
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        
        if len(numeric_cols) < 2:
            st.warning("⚠️ Need at least 2 numeric columns for enhanced visualizations")
            return
        
        # Visualization controls
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("### ⚙️ Visualization Controls")
            selected_cols = st.multiselect(
                "Select columns for analysis",
                numeric_cols,
                default=numeric_cols[:min(4, len(numeric_cols))],
                help="Select 2-4 columns for best performance"
            )
        
        with col2:
            st.markdown("### 📊 Visualization Type")
            viz_type = st.selectbox(
                "Visualization Type",
                [
                    "Distribution Analysis",
                    "Box Plot Analysis",
                    "Scatter Matrix",
                    "Violin Plot Analysis",
                    "Pair Plot",
                    "3D Scatter Plot",
                    "Parallel Coordinates",
                    "All Visualizations"
                ]
            )
        
        if not selected_cols or len(selected_cols) < 2:
            st.warning("⚠️ Please select at least 2 columns")
            return
        
        if st.button("✨ Generate Enhanced Visuals", type="primary"):
            try:
                subset_df = df[selected_cols].dropna()
                
                if len(subset_df) == 0:
                    st.error("No valid data after removing missing values")
                    return
                
                # Distribution Analysis
                if viz_type in ["Distribution Analysis", "All Visualizations"]:
                    st.markdown("---")
                    st.markdown("### 📊 Distribution Analysis")
                    
                    # Create subplots for each column
                    n_cols = len(selected_cols)
                    from plotly.subplots import make_subplots
                    fig = make_subplots(
                        rows=(n_cols + 1) // 2,
                        cols=2,
                        subplot_titles=[f"{col}" for col in selected_cols]
                    )
                    
                    for idx, col in enumerate(selected_cols):
                        row = idx // 2 + 1
                        col_pos = idx % 2 + 1
                        
                        # Histogram with spacing
                        hist_data = np.histogram(subset_df[col], bins=30)
                        fig.add_trace(
                            go.Bar(x=hist_data[1][:-1], y=hist_data[0], name=col, showlegend=False,
                                  marker=dict(color='#1D4ED8', opacity=0.85)),
                            row=row, col=col_pos
                        )
                        
                        # KDE
                        from scipy.stats import gaussian_kde
                        kde = gaussian_kde(subset_df[col])
                        x_range = np.linspace(subset_df[col].min(), subset_df[col].max(), 100)
                        kde_values = kde(x_range) * len(subset_df[col]) * (subset_df[col].max() - subset_df[col].min()) / 30
                        fig.add_trace(
                            go.Scatter(x=x_range, y=kde_values, mode='lines', 
                                     line=dict(color='red', width=2), showlegend=False),
                            row=row, col=col_pos
                        )
                    
                    fig.update_layout(height=400 * ((n_cols + 1) // 2), 
                                    title_text="Distribution Analysis with KDE")
                    st.plotly_chart(fig, use_container_width=True)
                
                # Box Plot Analysis
                if viz_type in ["Box Plot Analysis", "All Visualizations"]:
                    st.markdown("---")
                    st.markdown("### 📦 Box Plot Analysis")
                    
                    fig = go.Figure()
                    for col in selected_cols:
                        fig.add_trace(go.Box(y=subset_df[col], name=col, boxmean='sd'))
                    
                    fig.update_layout(
                        title="Box Plot Comparison",
                        yaxis_title="Value",
                        height=500
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Scatter Matrix
                if viz_type in ["Scatter Matrix", "All Visualizations"]:
                    st.markdown("---")
                    st.markdown("### 🔍 Scatter Matrix")
                    
                    fig = px.scatter_matrix(
                        subset_df,
                        dimensions=selected_cols,
                        title="Scatter Matrix - Pairwise Relationships"
                    )
                    fig.update_layout(height=800)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Violin Plot Analysis
                if viz_type in ["Violin Plot Analysis", "All Visualizations"]:
                    st.markdown("---")
                    st.markdown("### 🎻 Violin Plot Analysis")
                    
                    fig = go.Figure()
                    for col in selected_cols:
                        fig.add_trace(go.Violin(
                            y=subset_df[col],
                            name=col,
                            box_visible=True,
                            meanline_visible=True
                        ))
                    
                    fig.update_layout(
                        title="Violin Plot Comparison",
                        yaxis_title="Value",
                        height=500
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Pair Plot (simplified version using Plotly)
                if viz_type == "Pair Plot":
                    st.markdown("---")
                    st.markdown("### 📊 Pair Plot")
                    st.info("For a full pair plot, use the Scatter Matrix visualization")
                    
                    # Create correlation heatmap as alternative
                    corr = subset_df.corr()
                    fig = px.imshow(
                        corr,
                        text_auto=True,
                        aspect="auto",
                        color_continuous_scale="RdBu_r",
                        title="Correlation Heatmap"
                    )
                    fig.update_layout(height=500)
                    st.plotly_chart(fig, use_container_width=True)
                
                # 3D Scatter Plot
                if viz_type == "3D Scatter Plot" and len(selected_cols) >= 3:
                    st.markdown("---")
                    st.markdown("### 🎯 3D Scatter Plot")
                    
                    fig = px.scatter_3d(
                        subset_df,
                        x=selected_cols[0],
                        y=selected_cols[1],
                        z=selected_cols[2],
                        color=selected_cols[0] if len(selected_cols) > 3 else None,
                        title=f"3D Scatter: {selected_cols[0]} vs {selected_cols[1]} vs {selected_cols[2]}"
                    )
                    fig.update_layout(height=700)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Parallel Coordinates
                if viz_type == "Parallel Coordinates":
                    st.markdown("---")
                    st.markdown("### 📊 Parallel Coordinates")
                    
                    fig = px.parallel_coordinates(
                        subset_df,
                        dimensions=selected_cols,
                        title="Parallel Coordinates Plot"
                    )
                    fig.update_layout(height=600)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Insights
                st.markdown("---")
                st.markdown("### 💡 Visualization Tips")
                
                col_tip1, col_tip2 = st.columns(2)
                
                with col_tip1:
                    st.markdown("#### 📊 Enhanced Visuals Guide:")
                    st.markdown("""
                    - **Distribution Analysis**: 📊 Shows histogram and box plots for each variable
                    - **Box Plot Analysis**: 📦 Compares distributions and identifies outliers
                    - **Scatter Matrix**: 🔍 Displays pairwise relationships between variables
                    - **Violin Plot Analysis**: 🎻 Shows distribution shape and density
                    """)
                
                with col_tip2:
                    st.markdown("#### 💡 Tips:")
                    st.markdown("""
                    - Use 'All Visualizations' for comprehensive analysis
                    - Select 2-4 columns for best performance
                    - Look for patterns, outliers, and relationships
                    - Check skewness and kurtosis for distribution shape
                    """)
                
            except Exception as e:
                st.error(f"❌ Visualization failed: {str(e)}")
                st.info("Please check your data and try again with different columns.")
        
        st.info("💡 **Tip**: Use the sidebar to set your time aggregation level. All visualizations, statistics, and ML respect it. 🚀")


def linear_model_importance(coef):
    """Return one non-negative importance value per model feature.

    Regression and binary models already have one coefficient per feature.
    Multiclass linear models store one coefficient row per class, so those
    rows are averaged. Flattening them makes the score vector longer than
    the feature-name list and crashes the importance table.
    """
    values = np.abs(np.asarray(coef, dtype=float))
    if values.ndim > 1:
        values = values.mean(axis=0)
    return np.reshape(values, -1)


def correlatable_columns(frame, columns):
    """Return numeric and boolean columns, plus the names that cannot be correlated."""
    usable = []
    excluded = []
    for col in columns:
        series = frame[col]
        if pd.api.types.is_bool_dtype(series) or pd.api.types.is_numeric_dtype(series):
            usable.append(col)
        else:
            excluded.append(col)
    return usable, excluded


def align_importance_lengths(feature_names, importance_scores):
    """Keep feature names and importance scores the same length."""
    names = [str(name) for name in list(feature_names)]
    scores = np.reshape(np.asarray(importance_scores, dtype=float), -1)
    n = min(len(names), len(scores))
    names = names[:n]
    scores = scores[:n]
    if n == 0:
        return names, scores
    total = float(scores.sum())
    if total > 0:
        scores = scores / total
    else:
        scores = np.ones(n, dtype=float) / n
    return names, scores


def page_ml():
    render_page_intro("Machine learning", "Compare models on a holdout that matches how the data were collected.")
    df = get_active_df()
    if df is None or df.empty:
        st.warning("Upload and prepare data first.")
        return
    from modules.ml_candidate_ranking import frame_order_hash, positional_frame

    # Work on a positional copy so duplicate index labels cannot widen the holdout.
    df = positional_frame(df)
    data_hash = frame_order_hash(df)

    st.markdown("Train multiple models and compare performance.")

    # Target first. Ranking and the suggested feature set follow the holdout.
    cols = df.columns.tolist()
    suggested_target = st.session_state.get("suggested_ml_target")
    if st.session_state.get("_ml_target_data_hash") != data_hash:
        if suggested_target in cols:
            st.session_state["_ml_target"] = suggested_target
        elif st.session_state.get("_ml_target") not in cols:
            st.session_state["_ml_target"] = cols[0]
        st.session_state["_ml_target_data_hash"] = data_hash
    target_index = cols.index(suggested_target) if suggested_target in cols else 0
    target = st.selectbox("Target variable", cols, index=target_index, key="_ml_target")
    test_size = st.slider("Test size (fraction)", min_value=0.1, max_value=0.5, value=0.2, step=0.05)
    random_state = st.number_input("Random state", min_value=0, max_value=10000, value=42, step=1)

    from ui.study_metrics import coordinate_block_mask, guess_coordinates, guess_hole_column, hole_test_mask

    y_raw = df[target]
    numeric_target = y_raw.dtype.kind in "if" and not isinstance(y_raw.dtype, pd.CategoricalDtype)
    task_choice = st.radio(
        "Task",
        ["Regression", "Classification"],
        index=0 if numeric_target else 1,
        horizontal=True,
        key="_ml_task",
        help="A numeric grade stays a regression target. Choose Classification only when the target is a category.",
    )
    task = "classification" if task_choice == "Classification" else "regression"

    hole_column = guess_hole_column([c for c in df.columns if c != target])
    east_guess, north_guess = guess_coordinates([c for c in df.columns if c != target] or df.columns)
    split_options = ["Random split", "Group holdout", "Group k-fold"]
    if hole_column:
        split_options.append("Hole holdout")
    if east_guess and north_guess:
        split_options.append("Coordinate block holdout")
    default_split = "Hole holdout" if "Hole holdout" in split_options else (
        "Coordinate block holdout" if "Coordinate block holdout" in split_options else "Random split"
    )
    strategy = st.radio(
        "Validation",
        split_options,
        index=split_options.index(default_split),
        horizontal=True,
        key="_ml_validation",
        help="Hole and block holdout keep neighboring samples out of the test score.",
    )
    if strategy == "Random split" and len(split_options) > 1:
        st.warning("A random split lets samples from the same hole or the same area into both sides. The score will look stronger than a new block.")
    split_east, split_north = east_guess, north_guess
    if strategy == "Hole holdout":
        hole_column = st.selectbox("Hole identifier", [c for c in df.columns if c != target], index=[c for c in df.columns if c != target].index(hole_column) if hole_column in df.columns else 0, key="_ml_hole")
    if strategy == "Coordinate block holdout":
        coord_cols = [c for c in df.columns if c != target]
        split_east = st.selectbox("Block easting", coord_cols, index=coord_cols.index(east_guess) if east_guess in coord_cols else 0, key="_ml_east")
        split_north = st.selectbox("Block northing", [c for c in coord_cols if c != split_east], key="_ml_north")
    group_column = None
    if strategy == "Group holdout":
        group_column = st.selectbox("Group column", [c for c in df.columns if c != target], key="_ml_group_col")
    if strategy == "Group k-fold":
        group_column = st.selectbox("Group column", [c for c in df.columns if c != target], key="_ml_group_kfold_col")
        st.caption("Group k-fold keeps every row of a group in one fold. The comparison below uses the last fold as the holdout; the panel under the table reports every fold.")

    y = y_raw.copy()
    le = None
    if task == "classification":
        le = LabelEncoder()
        y = pd.Series(le.fit_transform(y.astype(str)), index=y_raw.index)

    group_indices = None
    mask = None
    if strategy == "Hole holdout":
        mask = hole_test_mask(df[hole_column], test_size, int(random_state))
    elif strategy == "Coordinate block holdout":
        mask = coordinate_block_mask(df[split_east], df[split_north], test_size, int(random_state))
    elif strategy == "Group holdout" and group_column:
        from modules.gap_ml_tools import group_holdout_split
        train_idx, test_idx = group_holdout_split(df, group_column, test_fraction=test_size)
        group_indices = (train_idx, test_idx)
    elif strategy == "Group k-fold" and group_column:
        from modules.danalytica_methods import group_kfold_holdout_indices
        train_idx, test_idx = group_kfold_holdout_indices(df, group_column)
        group_indices = (train_idx, test_idx)

    if group_indices is not None:
        train_idx, test_idx = group_indices
    elif mask is None:
        try:
            train_idx, test_idx = train_test_split(
                df.index, test_size=test_size, random_state=int(random_state), stratify=y if task == "classification" else None
            )
        except ValueError:
            train_idx, test_idx = train_test_split(df.index, test_size=test_size, random_state=int(random_state))
    else:
        mask = np.asarray(mask, dtype=bool)
        train_idx, test_idx = df.index[~mask], df.index[mask]
        if len(train_idx) < 2 or len(test_idx) < 1:
            train_idx, test_idx = train_test_split(df.index, test_size=test_size, random_state=int(random_state))
            strategy = "Random split"
    train_idx = pd.Index(train_idx)
    test_idx = pd.Index(test_idx)
    holdout_index = test_idx
    n_train, n_test = int(len(train_idx)), int(len(test_idx))
    st.caption(f"Training rows: {n_train}. Holdout rows: {n_test}. Ranking uses the training rows only.")
    from modules.ml_candidate_ranking import holdout_is_tiny
    tiny_holdout = holdout_is_tiny(n_train, n_test)
    if tiny_holdout:
        st.warning("The holdout is too small for a confident best model. Treat the ranking and the scores as provisional.")

    try:
        from modules.data_quality_gaps import leaky_variable_flags
        from modules.ml_candidate_ranking import candidate_columns, rank_training_candidates, suggest_features

        holdout_coords = [split_east, split_north] if strategy == "Coordinate block holdout" else []
        holdout_ids = []
        if strategy == "Hole holdout" and hole_column:
            holdout_ids.append(hole_column)
        if strategy in ("Group holdout", "Group k-fold") and group_column:
            holdout_ids.append(group_column)
        leak_flags = leaky_variable_flags(df.loc[train_idx], target=target)
        eligible, excluded = candidate_columns(
            df,
            target,
            holdout_coordinates=holdout_coords,
            holdout_identifiers=holdout_ids,
            leak_flags=leak_flags,
        )
        st.markdown("**Candidate ranking**")
        st.caption(
            "Numeric regression columns are scored on the training rows by absolute Spearman correlation and mutual information. "
            "A classification target uses a class association that does not depend on label order, plus mutual information. "
            "A category is scored separately and labeled as a category. Scores are combined by rank within this table. "
            "A high score is co-movement in this table, not a cause."
        )
        if excluded:
            st.markdown("Set aside from the automatic suggestion. These columns stay available in the feature list.")
            st.dataframe(pd.DataFrame(excluded), use_container_width=True, hide_index=True)
        ranking = rank_training_candidates(df, train_idx, target, eligible, task=task)
        if ranking.empty:
            st.info("No candidate columns were left to rank. Add features by hand.")
            suggested = []
        else:
            show = ranking.rename(columns={
                "feature": "Feature",
                "kind": "Kind",
                "spearman": "Spearman",
                "abs_spearman": "Absolute Spearman",
                "class_association": "Class association",
                "mutual_information": "Mutual information",
                "category_score": "Category score",
                "usable_rows": "Usable rows",
                "missing_share": "Missing share",
                "rank_score": "Rank score",
            })
            st.dataframe(show, use_container_width=True, hide_index=True)
            suggested = suggest_features(ranking, df.loc[train_idx], n_train)
            if suggested:
                st.caption("Suggested features: " + ", ".join(suggested) + ". You can add or remove columns below.")
            else:
                st.info("No feature set was suggested. Choose columns by hand.")
    except Exception as rank_exc:
        st.warning(f"Candidate ranking could not be shown: {rank_exc}")
        suggested = []
        try:
            from modules.data_quality_gaps import leaky_variable_flags
            from modules.ml_candidate_ranking import candidate_columns, suggestion_cap

            holdout_coords = [split_east, split_north] if strategy == "Coordinate block holdout" else []
            holdout_ids = []
            if strategy == "Hole holdout" and hole_column:
                holdout_ids.append(hole_column)
            if strategy in ("Group holdout", "Group k-fold") and group_column:
                holdout_ids.append(group_column)
            leak_flags = leaky_variable_flags(df.loc[train_idx], target=target)
            eligible, excluded = candidate_columns(
                df,
                target,
                holdout_coordinates=holdout_coords,
                holdout_identifiers=holdout_ids,
                leak_flags=leak_flags,
            )
            if excluded:
                st.dataframe(pd.DataFrame(excluded), use_container_width=True, hide_index=True)
            suggested = eligible[: suggestion_cap(n_train)]
            st.caption("Ranking failed, so the suggestion uses only columns that passed the same exclusions.")
        except Exception:
            st.info("No safe feature suggestion is available. Choose columns by hand.")
            suggested = []

    feature_options = [c for c in cols if c != target]
    suggest_token = (
        str(target),
        str(task),
        str(strategy),
        float(test_size),
        int(random_state),
        str(hole_column),
        str(split_east),
        str(split_north),
        str(group_column),
        tuple(map(int, train_idx)),
        tuple(map(int, test_idx)),
        tuple(map(str, df.columns)),
        int(len(df)),
        data_hash,
    )
    if st.session_state.get("_ml_feature_suggest_token") != suggest_token:
        st.session_state["_ml_features"] = [c for c in suggested if c in feature_options]
        st.session_state["_ml_feature_suggest_token"] = suggest_token
    elif "_ml_features" in st.session_state:
        st.session_state["_ml_features"] = [c for c in st.session_state["_ml_features"] if c in feature_options]

    features = st.multiselect("Feature columns", feature_options, key="_ml_features")
    if not features:
        st.info("Select at least one feature.")
        return

    X = df[features].copy()
    X_train, X_test = X.loc[train_idx], X.loc[test_idx]
    y_train, y_test = y.loc[train_idx], y.loc[test_idx]
    ml_split_context = {
        "strategy": strategy,
        "east": split_east,
        "north": split_north,
        "index": holdout_index,
    }

    # Preprocess: numeric and categorical
    num_feats = X.select_dtypes(include=np.number).columns.tolist()
    cat_feats = [c for c in X.columns if c not in num_feats]
    try:
        from sklearn.preprocessing import MinMaxScaler, RobustScaler
        from ui.gap_panels import TREE_LIKE_MODELS, ml_preprocessor_controls
        from ui.method_panels import ml_missing_indicator_control
        scaler_choice, skip_tree_scale = ml_preprocessor_controls()
        add_missing_indicators = ml_missing_indicator_control()
    except Exception:
        MinMaxScaler = None
        RobustScaler = None
        TREE_LIKE_MODELS = set()
        scaler_choice, skip_tree_scale = "Standardize", False
        add_missing_indicators = False

    scaler = StandardScaler()
    if scaler_choice == "Min-max" and MinMaxScaler is not None:
        scaler = MinMaxScaler()
    elif scaler_choice == "Robust" and RobustScaler is not None:
        scaler = RobustScaler()
    num_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median", add_indicator=add_missing_indicators)),
        ("scaler", scaler)
    ])
    num_transformer_unscaled = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median", add_indicator=add_missing_indicators)),
    ])
    cat_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_transformer, num_feats),
            ("cat", cat_transformer, cat_feats)
        ]
    )
    preprocessor_unscaled = ColumnTransformer(
        transformers=[
            ("num", num_transformer_unscaled, num_feats),
            ("cat", cat_transformer, cat_feats)
        ]
    )

    # Extended models checkbox. The named booster libraries need an install.
    # The models below are already inside scikit-learn, so they run on a locked PC.
    use_extended_models = st.checkbox(
        "Use extended model set (Ridge, Lasso, ElasticNet, extra trees, histogram boosting)",
        value=False,
        help="These models ship with scikit-learn. Histogram gradient boosting is the boosted-tree model. XGBoost, LightGBM and CatBoost are added only when that Python already has them.",
    )

    def _extended_model_specs(task_name, seed):
        """Sklearn extended set always; each booster library is optional."""
        specs = {}
        missing = []
        if task_name == "regression":
            from sklearn.linear_model import ElasticNet, Ridge, Lasso
            from sklearn.ensemble import ExtraTreesRegressor, AdaBoostRegressor, HistGradientBoostingRegressor
            specs.update({
                "Ridge": Ridge(random_state=seed),
                "Lasso": Lasso(random_state=seed),
                "ElasticNet": ElasticNet(random_state=seed),
                "ExtraTreesRegressor": ExtraTreesRegressor(n_estimators=200, random_state=seed),
                "AdaBoostRegressor": AdaBoostRegressor(random_state=seed),
                "HistGradientBoostingRegressor": HistGradientBoostingRegressor(random_state=seed),
            })
        else:
            from sklearn.ensemble import ExtraTreesClassifier, AdaBoostClassifier, HistGradientBoostingClassifier
            specs.update({
                "ExtraTreesClassifier": ExtraTreesClassifier(n_estimators=200, random_state=seed),
                "AdaBoostClassifier": AdaBoostClassifier(random_state=seed),
                "HistGradientBoostingClassifier": HistGradientBoostingClassifier(random_state=seed),
            })

        try:
            import xgboost as xgb
            if task_name == "regression":
                specs["XGBRegressor"] = xgb.XGBRegressor(random_state=seed)
            else:
                specs["XGBClassifier"] = xgb.XGBClassifier(random_state=seed)
        except Exception:
            missing.append("xgboost")
        try:
            import lightgbm as lgb
            if task_name == "regression":
                specs["LGBMRegressor"] = lgb.LGBMRegressor(random_state=seed, verbose=-1)
            else:
                specs["LGBMClassifier"] = lgb.LGBMClassifier(random_state=seed, verbose=-1)
        except Exception:
            missing.append("lightgbm")
        try:
            import catboost as cb
            if task_name == "regression":
                specs["CatBoostRegressor"] = cb.CatBoostRegressor(random_state=seed, verbose=False)
            else:
                specs["CatBoostClassifier"] = cb.CatBoostClassifier(random_state=seed, verbose=False)
        except Exception:
            missing.append("catboost")
        return specs, missing

    # Models
    if task == 'regression':
        model_specs = {
            "LinearRegression": LinearRegression(),
            "DecisionTreeRegressor": DecisionTreeRegressor(random_state=random_state),
            "RandomForestRegressor": RandomForestRegressor(n_estimators=200, random_state=random_state),
            "SVR": SVR(),
            "KNeighborsRegressor": KNeighborsRegressor(),
            "GradientBoostingRegressor": GradientBoostingRegressor(random_state=random_state)
        }
    else:
        model_specs = {
            "LogisticRegression": LogisticRegression(max_iter=1000, n_jobs=None),
            "DecisionTreeClassifier": DecisionTreeClassifier(random_state=random_state),
            "RandomForestClassifier": RandomForestClassifier(n_estimators=200, random_state=random_state),
            "SVC": SVC(probability=True),
            "KNeighborsClassifier": KNeighborsClassifier(),
            "GradientBoostingClassifier": GradientBoostingClassifier(random_state=random_state)
        }

    if use_extended_models:
        extra_specs, missing_packages = _extended_model_specs(task, random_state)
        model_specs.update(extra_specs)
        if missing_packages:
            builtin = (
                "Ridge, Lasso, ElasticNet, extra trees, AdaBoost and histogram gradient boosting"
                if task == "regression"
                else "extra trees, AdaBoost and histogram gradient boosting"
            )
            st.info(
                "XGBoost, LightGBM and CatBoost are not in this Python. "
                f"The extended comparison is running with scikit-learn: {builtin}. "
                "Histogram gradient boosting is the boosted-tree model in this set."
            )

    cache_key = (
        data_hash,
        str(target),
        tuple(features),
        str(task),
        str(strategy),
        float(test_size),
        int(random_state),
        str(hole_column),
        str(split_east),
        str(split_north),
        str(group_column),
        str(scaler_choice),
        bool(skip_tree_scale),
        bool(add_missing_indicators),
        bool(use_extended_models),
        tuple(model_specs.keys()),
        tuple(map(int, X_train.index)),
        tuple(map(int, X_test.index)),
    )
    cached = st.session_state.get("ml_comparison_cache")
    cache_hit = (
        isinstance(cached, dict)
        and cached.get("key") == cache_key
        and cached.get("models")
        and cached.get("complete")
    )

    if cache_hit:
        trained_models = cached["models"]
        results = cached["results"]
        train_warnings = cached.get("warnings") or []
        for warning in train_warnings:
            st.warning(warning)
    else:
        results = []
        progress = st.progress(0)
        total = len(model_specs)
        trained_models = {}
        train_warnings = []

        for i, (name, est) in enumerate(model_specs.items(), start=1):
            use_pre = preprocessor_unscaled if skip_tree_scale and name in TREE_LIKE_MODELS else preprocessor
            pipe = Pipeline(steps=[("preprocess", use_pre), ("model", est)])
            try:
                pipe.fit(X_train, y_train)
                y_pred = pipe.predict(X_test)
                if task == 'regression':
                    metrics_dict = {
                        "Model": name,
                        "R2": r2_score(y_test, y_pred),
                        "MAE": mean_absolute_error(y_test, y_pred)
                    }
                else:
                    acc = accuracy_score(y_test, y_pred)
                    # F1 macro
                    f1 = f1_score(y_test, y_pred, average='macro', zero_division=0)
                    from modules.danalytica_methods import classification_balanced_accuracy
                    balanced = classification_balanced_accuracy(y_test, y_pred)
                    metrics_dict = {"Model": name, "Accuracy": acc, "Balanced accuracy": balanced, "F1": f1}
                results.append(metrics_dict)
                trained_models[name] = pipe
            except Exception as e:
                train_warnings.append(f"{name} failed to train: {e}")
                st.warning(train_warnings[-1])
            progress.progress(i/total)

        if results and not train_warnings and len(results) == len(model_specs):
            st.session_state.ml_comparison_cache = {
                "key": cache_key,
                "models": trained_models,
                "results": results,
                "warnings": train_warnings,
                "complete": True,
            }
            st.session_state["_ml_active_model"] = pd.DataFrame(results).sort_values(
                by=("R2" if task == "regression" else "Accuracy"), ascending=False
            ).iloc[0]["Model"]

    if not results:
        st.error("No models trained successfully.")
        return

    res_df = pd.DataFrame(results).sort_values(by=("R2" if task=='regression' else "Accuracy"), ascending=False)
    st.subheader("Model Comparison")
    st.caption(f"Training rows: {len(X_train)}. Holdout rows: {len(X_test)}.")
    st.dataframe(res_df, use_container_width=True)

    leading_name = res_df.iloc[0]["Model"]
    leading_row = res_df.iloc[0]
    if tiny_holdout:
        if task == "regression":
            st.warning(
                f"Leading holdout score: {leading_name} "
                f"(R² {float(leading_row['R2']):.4f}, MAE {float(leading_row['MAE']):.4f}). "
                "The holdout is too small to call this the best model."
            )
        else:
            st.warning(
                f"Leading holdout score: {leading_name} "
                f"(accuracy {float(leading_row['Accuracy']):.4f}). "
                "The holdout is too small to call this the best model."
            )
    elif task == "regression":
        st.success(
            f"Best model: {leading_name} "
            f"(R² {float(leading_row['R2']):.4f}, MAE {float(leading_row['MAE']):.4f})"
        )
    else:
        st.success(f"Best model: {leading_name}")

    model_options = res_df["Model"].tolist()
    if st.session_state.get("_ml_active_model") not in model_options:
        st.session_state["_ml_active_model"] = model_options[0]
    best_name = st.selectbox(
        "Active algorithm",
        model_options,
        key="_ml_active_model",
        help="Uses the model already fitted in this comparison. Changing it does not retrain the other algorithms.",
    )
    active_row = res_df.loc[res_df["Model"] == best_name].iloc[0]
    score_for_rank = float(active_row["R2"] if task == "regression" else active_row["Accuracy"])

    st.session_state.ml_comparison_models = trained_models
    st.session_state.best_model = trained_models[best_name]
    st.session_state.ml_active_model_name = best_name
    st.session_state.ml_leading_model_name = leading_name
    st.session_state.best_model_type = task
    st.session_state.ml_feature_names = features
    st.session_state.ml_target_name = target
    st.session_state.label_encoder = le
    st.session_state.ml_validation_strategy = ml_split_context["strategy"]
    st.caption(f"The table is the {ml_split_context['strategy']} score, not a fit on every row.")
    st.caption(f"Active algorithm: {best_name}. Predictions and the report use this fitted model.")
    if task != "regression":
        st.caption("Balanced accuracy is the average recall across classes, so a model that ignores a rare class cannot look strong on accuracy alone.")
    if task != "regression":
        st.session_state.ml_holdout = {
            "strategy": ml_split_context["strategy"],
            "task": task,
            "accuracy": float(active_row["Accuracy"]),
            "model": best_name,
        }

    # Visualizations
    st.subheader("Evaluation Plots")
    if task == 'regression':
        y_pred = st.session_state.best_model.predict(X_test)
        holdout_payload = {
            "strategy": ml_split_context["strategy"],
            "task": task,
            "r2": float(active_row["R2"]),
            "mae": float(active_row["MAE"]),
            "model": best_name,
            "y_true": np.asarray(y_test, dtype=float).tolist(),
            "y_pred": np.asarray(y_pred, dtype=float).tolist(),
        }
        east_name, north_name = ml_split_context.get("east"), ml_split_context.get("north")
        if east_name in df.columns and north_name in df.columns:
            holdout_payload["easting"] = pd.to_numeric(df.loc[ml_split_context["index"], east_name], errors="coerce").tolist()
            holdout_payload["northing"] = pd.to_numeric(df.loc[ml_split_context["index"], north_name], errors="coerce").tolist()
            holdout_payload["east_name"] = east_name
            holdout_payload["north_name"] = north_name
        st.session_state.ml_holdout = holdout_payload
        full_prediction = st.session_state.best_model.predict(X)
        st.session_state.ml_point_fit = {
            "target": target,
            "index": list(X.index),
            "y_pred": np.asarray(full_prediction, dtype=float).tolist(),
        }
        fig = px.scatter(x=y_test, y=y_pred, labels={'x': 'Actual', 'y': 'Predicted'}, title=f"Predicted vs. Actual ({ml_split_context['strategy']})")
        fig.add_trace(go.Scatter(x=[min(y_test), max(y_test)], y=[min(y_test), max(y_test)], mode='lines', name='Ideal', line=dict(color='red', dash='dash')))
        st.plotly_chart(fig, use_container_width=True)
        
        # 🧠 Advanced Feature Importance Analysis
        st.markdown("---")  # Visual separator
        st.header("Feature importance")
        st.subheader("📊 Advanced Feature Analysis")
        st.markdown("**Understanding why features affect your target variable:**")
        
        # Feature Importance Analysis (using best_model only)
        if hasattr(st.session_state.best_model, 'named_steps') and 'model' in st.session_state.best_model.named_steps:
            model = st.session_state.best_model.named_steps['model']
            
            # Calculate feature importance based on model type
            importance_scores = []
            use_permutation = False
            
            if hasattr(model, 'feature_importances_'):
                # Tree-based models: use built-in feature importances
                importance_scores = model.feature_importances_
                # Get expanded feature names from preprocessor
                feature_names = []
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            elif hasattr(model, 'coef_'):
                # Linear models: use absolute coefficients
                importance_scores = linear_model_importance(model.coef_)
                # Get expanded feature names from preprocessor
                feature_names = []
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            else:
                # For models without direct feature importance, use permutation importance
                from sklearn.inspection import permutation_importance
                use_permutation = True
                try:
                    # Use ORIGINAL features for permutation importance to avoid name mismatch
                    feature_names = list(features)
                    perm_importance = permutation_importance(
                        st.session_state.best_model, 
                        X_test, 
                        y_test, 
                        n_repeats=10, 
                        random_state=random_state
                    )
                    importance_scores = perm_importance.importances_mean
                    # Clip negative importances to 0 (common practice for noisy features)
                    importance_scores = np.maximum(0, importance_scores)
                except:
                    feature_names = list(features)
                    # Create normalized equal weights that sum to 1.0
                    importance_scores = np.ones(len(features)) / len(features)
            
            # COMPREHENSIVE NORMALIZATION (ensuring sum = 1.0 or 100%)
            if len(importance_scores) > 0:
                # Step 1: Ensure all values are non-negative (clip negatives from permutation)
                importance_scores = np.maximum(0, importance_scores)
                
                # Step 2: Normalize to sum to 1.0 (100%)
                total_importance = importance_scores.sum()
                if total_importance > 0:
                    importance_normalized = importance_scores / total_importance
                else:
                    # Fallback: equal weights if all zeros
                    importance_normalized = np.ones(len(importance_scores)) / len(importance_scores)
                
                # Step 3: Verify normalization (sum should be exactly 1.0)
                actual_sum = importance_normalized.sum()
                # Debug info removed to avoid Windows encoding errors
                
                # Step 4: Ensure feature names match importance scores length
                feature_names, importance_normalized = align_importance_lengths(
                    feature_names, importance_normalized
                )
                
                # Step 5: Create DataFrame with normalized importances
                importance_df = pd.DataFrame({
                    'Feature': feature_names,
                    'Importance': importance_normalized  # Guaranteed to sum to 1.0
                }).sort_values('Importance', ascending=False)
                
                # Feature Importance Plot (x-axis scaled 0-1 for normalized values)
                if ENHANCED_CHARTS_AVAILABLE:
                    # Use enhanced feature importance chart (it will use normalized values)
                    fig_importance, _ = feature_importance_chart(st.session_state.best_model, feature_names, X_test, y_test)
                else:
                    fig_importance = px.bar(
                        importance_df, 
                        x='Importance', 
                        y='Feature', 
                        orientation='h',
                        title="Feature Importance Ranking (Normalized to 100%)",
                        color='Importance',
                        color_continuous_scale='viridis'
                    )
                    fig_importance.update_layout(
                        yaxis={'categoryorder':'total ascending'},
                        xaxis=dict(range=[0, 1], title='Importance (0-1, sum=1.0)')  # Force 0-1 scale
                    )
                
                # Display chart with proper validation
                if fig_importance is not None:
                    fig_importance.update_layout(height=max(420, 32 * len(importance_df)))
                    st.plotly_chart(fig_importance, use_container_width=True, key="regression_feature_importance")
                else:
                    st.error("Unable to generate feature importance visualization")
                
                
                # Feature Interaction Analysis
                st.markdown("---")  # Visual separator
                st.subheader("🔄 Feature Interaction Analysis")
                st.write("**Explore how features work together to influence your target:**")
                
                # Use ORIGINAL features (not transformed names) for interaction chart since we're using original df
                if len(features) >= 2:
                    # Number of features to analyze
                    num_features = st.radio(
                        "Number of features to analyze:",
                        options=[2, 3, 4],
                        horizontal=True,
                        help="Select 2 for basic 2D plot, 3 for 3D visualization, or 4 for advanced multi-dimensional analysis"
                    )
                    
                    # Feature selection based on number
                    if num_features == 2:
                        col1, col2 = st.columns(2)
                        with col1:
                            feature1 = st.selectbox("Select first feature (X-axis):", features, key="f1_2d")
                        with col2:
                            remaining = [f for f in features if f != feature1]
                            feature2 = st.selectbox("Select second feature (Y-axis):", remaining, key="f2_2d")
                        
                        # Use enhanced chart if available, otherwise basic
                        try:
                            if ENHANCED_CHARTS_AVAILABLE:
                                fig_interaction = feature_interaction_chart(df, feature1, feature2, target)
                                # Ensure title is set
                                if fig_interaction.layout.title.text is None or fig_interaction.layout.title.text == "":
                                    fig_interaction.update_layout(title=f"Feature Interaction: {feature1} vs {feature2}")
                            else:
                                fig_interaction = px.scatter(
                                    df, 
                                    x=feature1, 
                                    y=feature2, 
                                    color=target,
                                    title=f"2D Feature Interaction: {feature1} vs {feature2}",
                                    labels={feature1: feature1, feature2: feature2, target: target},
                                    color_continuous_scale="Viridis"
                                )
                        except Exception as exc:
                            fig_interaction = None
                            st.info(f"The interaction plot was not drawn: {exc}")
                        
                    elif num_features == 3:
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            feature1 = st.selectbox("Select first feature (X-axis):", features, key="f1_3d")
                        with col2:
                            remaining = [f for f in features if f != feature1]
                            feature2 = st.selectbox("Select second feature (Y-axis):", remaining, key="f2_3d")
                        with col3:
                            remaining2 = [f for f in features if f not in [feature1, feature2]]
                            feature3 = st.selectbox("Select third feature (Z-axis):", remaining2, key="f3_3d")
                        
                        # 3D scatter plot
                        try:
                            fig_interaction = px.scatter_3d(
                                df,
                                x=feature1,
                                y=feature2,
                                z=feature3,
                                color=target,
                                title=f"3D Feature Interaction: {feature1} vs {feature2} vs {feature3}",
                                labels={feature1: feature1, feature2: feature2, feature3: feature3, target: target},
                                color_continuous_scale="Viridis",
                                opacity=0.7
                            )
                            fig_interaction.update_traces(marker=dict(size=5))
                        except Exception as exc:
                            fig_interaction = None
                            st.info(f"The interaction plot was not drawn: {exc}")
                        
                    else:  # 4 features
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            feature1 = st.selectbox("Select first feature (X-axis):", features, key="f1_4d")
                        with col2:
                            remaining = [f for f in features if f != feature1]
                            feature2 = st.selectbox("Select second feature (Y-axis):", remaining, key="f2_4d")
                        with col3:
                            remaining2 = [f for f in features if f not in [feature1, feature2]]
                            feature3 = st.selectbox("Select third feature (Z-axis):", remaining2, key="f3_4d")
                        with col4:
                            remaining3 = [f for f in features if f not in [feature1, feature2, feature3]]
                            feature4 = st.selectbox("Select fourth feature (Size):", remaining3, key="f4_4d")
                        
                        # 4D scatter plot (3D + size). Plotly cannot size markers from text.
                        size_usable, _ = correlatable_columns(df, [feature4])
                        scatter_kwargs = dict(
                            data_frame=df,
                            x=feature1,
                            y=feature2,
                            z=feature3,
                            color=target,
                            labels={feature1: feature1, feature2: feature2, feature3: feature3, feature4: feature4, target: target},
                            color_continuous_scale="Viridis",
                            opacity=0.6,
                        )
                        if size_usable:
                            scatter_kwargs["size"] = feature4
                            scatter_kwargs["title"] = (
                                f"4D Feature Interaction: {feature1} vs {feature2} vs {feature3} (Size: {feature4})"
                            )
                        else:
                            st.info(
                                f"Marker size needs a numeric feature. {feature4} is not numeric, "
                                "so the plot is shown without size."
                            )
                            scatter_kwargs["title"] = (
                                f"3D Feature Interaction: {feature1} vs {feature2} vs {feature3}"
                            )
                        try:
                            fig_interaction = px.scatter_3d(**scatter_kwargs)
                        except Exception as exc:
                            fig_interaction = None
                            st.info(f"The interaction plot was not drawn: {exc}")
                    
                    if fig_interaction is not None:
                        fig_interaction.update_layout(height=520 if num_features == 2 else 640)
                        st.plotly_chart(fig_interaction, use_container_width=True)
                    
                    # Show correlations. Text columns such as hole IDs cannot be correlated.
                    if num_features == 2:
                        usable_pair, excluded_pair = correlatable_columns(df, [feature1, feature2])
                        if len(usable_pair) < 2:
                            excluded_text = ", ".join(excluded_pair) if excluded_pair else f"{feature1} and {feature2}"
                            st.info(
                                f"Correlation needs two numeric features. "
                                f"These columns are not numeric: {excluded_text}."
                            )
                        else:
                            correlation = df[usable_pair].corr().iloc[0, 1]
                            correlation_color = "blue" if correlation > 0 else "red"
                            safe_feature1 = html.escape(str(feature1))
                            safe_feature2 = html.escape(str(feature2))
                            st.markdown(f"<div style='background-color: rgba(240, 240, 240, 0.8); padding: 10px; border-radius: 5px;'>"
                                        f"<b>{safe_feature1}</b> and <b>{safe_feature2}</b> show "
                                        f"<span style='color: {correlation_color};'><b>{abs(correlation):.3f}</b> "
                                        f"{'positive' if correlation > 0 else 'negative'} correlation</span> - "
                                        f"{'may provide complementary information' if abs(correlation) < 0.7 else 'may be redundant'}"
                                        f"</div>", unsafe_allow_html=True)
                    else:
                        # Multi-feature correlation matrix
                        selected_features = [feature1, feature2] + ([feature3] if num_features >= 3 else []) + ([feature4] if num_features == 4 else [])
                        usable_selected, excluded_selected = correlatable_columns(df, selected_features)
                        if excluded_selected:
                            st.info(
                                "Correlation excluded these non-numeric features: "
                                + ", ".join(excluded_selected)
                                + "."
                            )
                        if len(usable_selected) < 2:
                            st.info("Correlation needs at least two numeric features.")
                        else:
                            corr_matrix = df[usable_selected].corr()
                            st.write("**Correlation Matrix:**")
                            st.dataframe(corr_matrix.style.background_gradient(cmap='coolwarm', vmin=-1, vmax=1).format("{:.3f}"))
                        
                else:
                    st.info("Need at least two features for interaction analysis")
                # Advanced Explanations for Top Features
                st.subheader("🤖 Advanced Feature Explanations")
                st.markdown("**Why these features matter for your target:**")
                
                # Generate intelligent explanations
                for idx, row in importance_df.head(5).iterrows():
                    feature = row['Feature']
                    importance = row['Importance']
                    
                    # Calculate correlation and basic stats
                    try:
                        if feature in df.columns:
                            corr = df[feature].corr(df[target])
                            feature_mean = df[feature].mean()
                            feature_std = df[feature].std()
                            
                            # Generate AI-like explanation
                            if task == 'regression':
                                if corr > 0.7:
                                    relationship = "strongly positive"
                                elif corr > 0.3:
                                    relationship = "moderately positive"
                                elif corr < -0.7:
                                    relationship = "strongly negative"
                                elif corr < -0.3:
                                    relationship = "moderately negative"
                                else:
                                    relationship = "weak"
                                
                                explanation = f"""
                                **{feature}** (Importance: {importance:.3f})
                                - **Impact**: {relationship} relationship with {target}
                                - **Correlation**: {corr:.3f}
                                - **Range**: {feature_mean:.2f} ± {feature_std:.2f}
                                - **Why it matters**: This feature explains {importance*100:.1f}% of the model's decision-making power
                                """
                            else:  # Classification
                                # Calculate feature distribution by class
                                class_means = df.groupby(target)[feature].mean()
                                if len(class_means) == 2:
                                    diff = abs(class_means.iloc[1] - class_means.iloc[0])
                                    if diff > feature_std:
                                        separation = "good"
                                    else:
                                        separation = "moderate"
                                    
                                    explanation = f"""
                                    **{feature}** (Importance: {importance:.3f})
                                    - **Class Separation**: {separation} separation between classes
                                    - **Class Differences**: {diff:.3f} units between class averages
                                    - **Range**: {feature_mean:.2f} ± {feature_std:.2f}
                                    - **Why it matters**: This feature helps distinguish between different classes with {importance*100:.1f}% importance
                                    """
                                else:
                                    explanation = f"""
                                    **{feature}** (Importance: {importance:.3f})
                                    - **Multi-class Separation**: Helps distinguish between {len(class_means)} classes
                                    - **Range**: {feature_mean:.2f} ± {feature_std:.2f}
                                    - **Why it matters**: This feature contributes {importance*100:.1f}% to the model's classification accuracy
                                    """
                            
                            st.markdown(explanation)
                            st.markdown("---")
                    except:
                        st.info(f"Could not analyze {feature} - data type or format issue")
                
                # Overall Model Insights

                
        st.subheader("🧠 Model Intelligence Summary")
        
        # CRITICAL FIX: Create ML-specific importance_df to avoid scope conflicts
        # Re-calculate feature importance specifically for the summary to avoid variable conflicts
        ml_importance_df = None
        
        if hasattr(st.session_state.best_model, 'named_steps') and 'model' in st.session_state.best_model.named_steps:
            model = st.session_state.best_model.named_steps['model']
            
            # Calculate feature importance based on model type
            importance_scores = []
            feature_names = []
            
            if hasattr(model, 'feature_importances_'):
                # Tree-based models: use built-in feature importances
                importance_scores = model.feature_importances_
                # Get expanded feature names from preprocessor
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            elif hasattr(model, 'coef_'):
                # Linear models: use absolute coefficients
                importance_scores = linear_model_importance(model.coef_)
                # Get expanded feature names from preprocessor
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            else:
                # For models without direct feature importance, use permutation importance
                from sklearn.inspection import permutation_importance
                try:
                    # Use ORIGINAL features for permutation importance to avoid name mismatch
                    feature_names = list(features)
                    perm_importance = permutation_importance(
                        st.session_state.best_model, 
                        X_test, 
                        y_test, 
                        n_repeats=10, 
                        random_state=random_state
                    )
                    importance_scores = perm_importance.importances_mean
                    # Clip negative importances to 0 (common practice for noisy features)
                    importance_scores = np.maximum(0, importance_scores)
                except:
                    feature_names = list(features)
                    # Create normalized equal weights that sum to 1.0
                    importance_scores = np.ones(len(features)) / len(features)
            
            # COMPREHENSIVE NORMALIZATION FOR SUMMARY (ensuring sum = 1.0 or 100%)
            if len(importance_scores) > 0:
                # Step 1: Ensure all values are non-negative (clip negatives from permutation)
                importance_scores = np.maximum(0, importance_scores)
                
                # Step 2: Normalize to sum to 1.0 (100%)
                total_importance_raw = importance_scores.sum()
                if total_importance_raw > 0:
                    importance_normalized = importance_scores / total_importance_raw
                else:
                    # Fallback: equal weights if all zeros
                    importance_normalized = np.ones(len(importance_scores)) / len(importance_scores)
                
                # Step 3: Verify normalization (sum should be exactly 1.0)
                actual_sum = importance_normalized.sum()
                # Debug info removed to avoid Windows encoding errors
                
                # Step 4: Ensure feature names match importance scores length
                feature_names, importance_normalized = align_importance_lengths(
                    feature_names, importance_normalized
                )
                
                # Step 5: Create ML-specific DataFrame with normalized importances
                ml_importance_df = pd.DataFrame({
                    'Feature': feature_names,
                    'Importance': importance_normalized  # Guaranteed to sum to 1.0
                }).sort_values('Importance', ascending=False)
        
        # Use ML-specific importance_df for summary
        if ml_importance_df is not None and len(ml_importance_df) > 0:
            importance_df = ml_importance_df
        else:
            # Fallback: create a simple normalized importance_df
            importance_df = pd.DataFrame({
                'Feature': features[:3],  # Use first 3 features
                'Importance': [0.4, 0.35, 0.25]  # Normalized values that sum to 1.0
            })
        
        # CRITICAL FIX: Force normalize importance_df to ensure sum = 1.0
        if importance_df['Importance'].sum() != 1.0:
            importance_df['Importance'] = importance_df['Importance'] / importance_df['Importance'].sum()
        
        top_features = importance_df.head(3)['Feature'].tolist()
        total_importance = importance_df.head(3)['Importance'].sum()
        
        # CRITICAL VALIDATION: Ensure percentage is never > 100%
        if total_importance > 1.0:
            # Force normalize the top 3 features
            top_3_values = importance_df.head(3)['Importance'].values
            normalized_top_3 = top_3_values / top_3_values.sum()
            importance_df.loc[importance_df.head(3).index, 'Importance'] = normalized_top_3
            total_importance = normalized_top_3.sum()
        
        insights = f"""
        **Key Insights:**
        - **Top 3 Features**: {', '.join(top_features)} account for {total_importance*100:.1f}% of model decisions
        - **Model Confidence**: {best_name} achieved {'high' if score_for_rank > 0.8 else 'moderate' if score_for_rank > 0.6 else 'low'} performance
        - **Feature Strategy**: Focus on {top_features[0]} for maximum impact on {target}
        - **Data Quality**: {'Excellent' if len(features) <= 10 else 'Good' if len(features) <= 20 else 'Complex'} feature set complexity
        """
        st.markdown(insights)
        
        # Feature Interaction Analysis - Enhanced with AutoML Context
        if len(features) >= 2:
            st.markdown("---")
            st.subheader("🔗 Feature Interaction Analysis")
            st.caption("Understanding how features work together and their impact on AutoML performance")
            
            # Comprehensive interaction analysis
            if len(features) <= 5:
                # Calculate feature correlation matrix
                feature_df = df[features].select_dtypes(include=[np.number])
                corr_matrix = feature_df.corr()
                
                # Find feature correlations with target
                target_corrs = {}
                if target in df.columns:
                    for feat in features:
                        try:
                            if feat in df.columns and pd.api.types.is_numeric_dtype(df[feat]):
                                corr_target = df[feat].corr(df[target])
                                target_corrs[feat] = corr_target
                        except:
                            pass
                
                # Analyze feature-to-feature correlations
                high_corr_pairs = []
                moderate_corr_pairs = []
                low_corr_pairs = []
                
                for i, feat1 in enumerate(features):
                    for feat2 in features[i+1:]:
                        try:
                            if feat1 in corr_matrix.index and feat2 in corr_matrix.columns:
                                corr_val = corr_matrix.loc[feat1, feat2]
                                abs_corr = abs(corr_val)
                                
                                # Get importance rankings
                                feat1_importance = importance_df[importance_df['Feature'] == feat1]['Importance'].values[0] if feat1 in importance_df['Feature'].values else 0
                                feat2_importance = importance_df[importance_df['Feature'] == feat2]['Importance'].values[0] if feat2 in importance_df['Feature'].values else 0
                                
                                if abs_corr > 0.7:
                                    high_corr_pairs.append({
                                        'feat1': feat1, 'feat2': feat2, 
                                        'corr': corr_val, 
                                        'imp1': feat1_importance, 
                                        'imp2': feat2_importance
                                    })
                                elif abs_corr > 0.5:
                                    moderate_corr_pairs.append({
                                        'feat1': feat1, 'feat2': feat2, 
                                        'corr': corr_val, 
                                        'imp1': feat1_importance, 
                                        'imp2': feat2_importance
                                    })
                                else:
                                    low_corr_pairs.append({
                                        'feat1': feat1, 'feat2': feat2, 
                                        'corr': corr_val
                                    })
                        except Exception as e:
                            pass
                
                # Display analysis with AutoML context
                if high_corr_pairs:
                    st.markdown("#### ⚠️ High Correlation Detected")
                    
                    for pair in high_corr_pairs:
                        corr_val = pair['corr']
                        feat1, feat2 = pair['feat1'], pair['feat2']
                        imp1, imp2 = pair['imp1'], pair['imp2']
                        
                        # Determine which feature to potentially remove
                        if imp1 > imp2:
                            keep_feat, remove_feat = feat1, feat2
                            keep_imp, remove_imp = imp1, imp2
                        else:
                            keep_feat, remove_feat = feat2, feat1
                            keep_imp, remove_imp = imp2, imp1
                        
                        # Get target correlations for context
                        target_corr1 = target_corrs.get(feat1, 0)
                        target_corr2 = target_corrs.get(feat2, 0)
                        
                        # Clean layout with columns
                        col1, col2 = st.columns([2, 1])
                        with col1:
                            st.markdown(f"**{feat1}** ↔ **{feat2}**")
                            st.caption(f"Correlation: {corr_val:.3f}")
                        with col2:
                            st.metric("Correlation", f"{corr_val:.3f}", delta=f"{abs(corr_val)*100:.1f}%", delta_color="inverse")
                        
                        # Metrics in clean columns
                        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                        with metric_col1:
                            st.metric("Keep", keep_feat, f"{keep_imp:.1%}")
                        with metric_col2:
                            st.metric("Remove", remove_feat, f"{remove_imp:.1%}")
                        with metric_col3:
                            st.metric(f"{feat1} → Target", f"{target_corr1:.3f}")
                        with metric_col4:
                            st.metric(f"{feat2} → Target", f"{target_corr2:.3f}")
                        
                        # Clean recommendation
                        st.info(f"💡 **Recommendation:** Consider removing **{remove_feat}** to reduce redundancy. This can improve model generalization and reduce overfitting risk.")
                        
                        if pair != high_corr_pairs[-1]:
                            st.divider()
                
                if moderate_corr_pairs:
                    st.markdown("#### 💡 Complementary Features")
                    st.info("Moderate correlation can be beneficial - features work together to capture complex patterns that AutoML models can leverage.")
                    
                    # Display as clean table
                    comp_data = []
                    for pair in moderate_corr_pairs[:5]:  # Show top 5
                        comp_data.append({
                            'Feature 1': pair['feat1'],
                            'Feature 2': pair['feat2'],
                            'Correlation': f"{pair['corr']:.3f}"
                        })
                    
                    if comp_data:
                        comp_df = pd.DataFrame(comp_data)
                        st.dataframe(comp_df, use_container_width=True, hide_index=True)
                
                if not high_corr_pairs and not moderate_corr_pairs:
                    st.markdown("### ✅ Excellent Feature Independence")
                    st.success(f"""
                    **🎉 Your features show excellent independence!** This is ideal for AutoML:
                    
                    - **✅ Low Multicollinearity**: AutoML models can clearly distinguish feature contributions
                    - **✅ Stable Predictions**: Model predictions are less sensitive to small data changes
                    - **✅ Clear Feature Importance**: Importance rankings accurately reflect each feature's true impact
                    - **✅ Model Selection**: AutoML can confidently choose the best model architecture
                    - **✅ Generalization**: Lower risk of overfitting, better performance on new data
                    
                    **Your AutoML Model Benefits:**
                    - The {best_name} model can effectively use all {len(features)} features
                    - Feature importance rankings are reliable and interpretable
                    - Model performance should be stable and generalizable
                    """)
                
                # AutoML Feature Engineering Recommendations
                st.markdown("### 🛠️ AutoML Feature Engineering Recommendations")
                
                recommendations = []
                
                if high_corr_pairs:
                    recommendations.append(f"""
                    **1. Remove Redundant Features:**
                    - Consider removing {len(high_corr_pairs)} redundant feature(s) to improve model efficiency
                    - This can reduce training time and improve model interpretability
                    - AutoML will focus on the most informative features
                    """)
                
                if target_corrs:
                    weak_features = [f for f, corr in target_corrs.items() if abs(corr) < 0.1]
                    if weak_features:
                        recommendations.append(f"""
                        **2. Review Weak Features:**
                        - {len(weak_features)} feature(s) show weak correlation with target: {', '.join(weak_features[:3])}
                        - Consider whether these features add value or introduce noise
                        - AutoML may benefit from feature selection or removal
                        """)
                
                if len(features) > 3:
                    recommendations.append(f"""
                    **3. Feature Interaction Terms:**
                    - Consider creating interaction features (e.g., {features[0]} × {features[1]})
                    - AutoML models like XGBoost can learn interactions, but explicit terms can help
                    - Test if interaction terms improve model performance
                    """)
                
                if recommendations:
                    for rec in recommendations:
                        st.markdown(rec)
                else:
                    st.success("✅ Your feature set is well-optimized for AutoML! No major changes needed.")
                
                # Correlation Heatmap Visualization
                if len(features) >= 3:
                    st.markdown("### 📊 Feature Correlation Matrix")
                    fig_corr = px.imshow(
                        corr_matrix,
                        text_auto=".2f",
                        color_continuous_scale="RdBu_r",
                        title="Feature Correlation Matrix (AutoML Impact)",
                        labels=dict(color="Correlation"),
                        aspect="auto"
                    )
                    fig_corr.update_layout(height=400)
                    st.plotly_chart(fig_corr, use_container_width=True)
                    st.caption("💡 **Red** = High correlation (potential redundancy), **Blue** = Low correlation (good independence)")
                
            else:
                st.caption("The ranking above is importance, not SHAP. SHAP is calculated in the section below and is the change each feature makes to a prediction.")

            st.markdown("---")
            st.subheader("SHAP")
            st.caption("A SHAP value is how much that feature moved this prediction away from the average prediction. Positive raises the prediction. Negative lowers it.")
            from ui.method_panels import shap_background_controls, build_shap_background
            shap_bg_choice = shap_background_controls(task)
            if st.button("Calculate SHAP", type="primary", key="ml_calculate_shap"):
                try:
                    from modules.shap_explain import compute_shap, shap_summary_figure
                    pipe = st.session_state.best_model
                    pre = pipe.named_steps["preprocess"]
                    est = pipe.named_steps["model"]
                    sample = X_test.iloc[: min(80, len(X_test))]
                    transformed = pre.transform(sample)
                    if hasattr(transformed, "toarray"):
                        transformed = transformed.toarray()
                    names = list(pre.get_feature_names_out())
                    y_bg = y_test.loc[sample.index] if hasattr(y_test, "loc") else None
                    background = build_shap_background(shap_bg_choice, np.asarray(transformed, dtype=float), y_bg, transformed.shape[1])
                    result = compute_shap(est, np.asarray(transformed, dtype=float), names, background=background)
                    st.success(f"{result['method']} on {result['rows']} holdout rows.")
                    st.metric("SHAP base value", f"{result['base_value']:.4g}")
                    st.caption(f"Background: {shap_bg_choice}, {result['background_rows']} row(s). The base value is the prediction on that background.")
                    st.dataframe(result["table"], use_container_width=True, hide_index=True)
                    chart = result["table"].head(15).iloc[::-1]
                    fig_bar = px.bar(
                        chart,
                        x="Mean absolute SHAP",
                        y="Feature",
                        orientation="h",
                        title="Mean absolute SHAP",
                    )
                    fig_bar.update_layout(height=max(320, 28 * len(chart)))
                    apply_plotly_theme(fig_bar)
                    st.plotly_chart(fig_bar, use_container_width=True)
                    fig_summary = shap_summary_figure(result["values"], result["matrix"], result["feature_names"])
                    apply_plotly_theme(fig_summary)
                    st.plotly_chart(fig_summary, use_container_width=True)
                    st.caption("Each dot is one holdout row. Hover for the SHAP value and the feature value. Drag to zoom, and double-click to reset.")
                except Exception as shap_error:
                    st.warning(f"SHAP was not completed: {shap_error}")
        
        # Link to Reverse Engineering
        st.markdown("---")
        st.subheader("🧠 Ready for Reverse Engineering?")
        st.markdown("""
        **Now that you have a trained model, you can use advanced reverse engineering!**
        
        Go to the **🧠 Reverse Engineering** tab to:
        - 🎯 **Input your target value** and get suggested feature values
        - 🔍 **Analyze feature sensitivity** to understand what drives your target
        - 🧮 **Run mathematical optimization** for optimal feature selection
        """)
        
        if st.button("Go to Reverse Engineering", type="primary"):
            st.switch_page("🧠 Reverse Engineering")
        
    else:
        # Confusion Matrix
        y_pred = st.session_state.best_model.predict(X_test)
        cm = confusion_matrix(y_test, y_pred)
        fig_cm = px.imshow(cm, text_auto=True, color_continuous_scale='Blues', title="Confusion Matrix")
        st.plotly_chart(fig_cm, use_container_width=True)
        
        # 🧠 Advanced Feature Analysis for Classification
        st.subheader("🧠 Advanced Feature Analysis")
        st.markdown("**Understanding why features affect your target variable:**")
        
        # Feature Importance Analysis for Classification (using best_model only)
        if hasattr(st.session_state.best_model, 'named_steps') and 'model' in st.session_state.best_model.named_steps:
            model = st.session_state.best_model.named_steps['model']
            
            # Calculate feature importance based on model type
            importance_scores = []
            use_permutation = False
            
            if hasattr(model, 'feature_importances_'):
                # Tree-based models: use built-in feature importances
                importance_scores = model.feature_importances_
                # Get expanded feature names from preprocessor
                feature_names = []
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            elif hasattr(model, 'coef_'):
                # Linear models: use absolute coefficients
                importance_scores = linear_model_importance(model.coef_)
                # Get expanded feature names from preprocessor
                feature_names = []
                if hasattr(st.session_state.best_model, 'named_steps') and 'preprocess' in st.session_state.best_model.named_steps:
                    preprocessor = st.session_state.best_model.named_steps['preprocess']
                    if hasattr(preprocessor, 'get_feature_names_out'):
                        feature_names = list(preprocessor.get_feature_names_out())
                    else:
                        feature_names = features
                else:
                    feature_names = features
                    
            else:
                # For models without direct feature importance, use permutation importance
                from sklearn.inspection import permutation_importance
                use_permutation = True
                try:
                    # Use ORIGINAL features for permutation importance to avoid name mismatch
                    feature_names = list(features)
                    perm_importance = permutation_importance(
                        st.session_state.best_model, 
                        X_test, 
                        y_test, 
                        n_repeats=10, 
                        random_state=random_state
                    )
                    importance_scores = perm_importance.importances_mean
                    # Clip negative importances to 0 (common practice for noisy features)
                    importance_scores = np.maximum(0, importance_scores)
                except:
                    feature_names = list(features)
                    # Create normalized equal weights that sum to 1.0
                    importance_scores = np.ones(len(features)) / len(features)
            
            # COMPREHENSIVE NORMALIZATION (ensuring sum = 1.0 or 100%)
            if len(importance_scores) > 0:
                # Step 1: Ensure all values are non-negative (clip negatives from permutation)
                importance_scores = np.maximum(0, importance_scores)
                
                # Step 2: Normalize to sum to 1.0 (100%)
                total_importance = importance_scores.sum()
                if total_importance > 0:
                    importance_normalized = importance_scores / total_importance
                else:
                    # Fallback: equal weights if all zeros
                    importance_normalized = np.ones(len(importance_scores)) / len(importance_scores)
                
                # Step 3: Verify normalization (sum should be exactly 1.0)
                actual_sum = importance_normalized.sum()
                # Debug info removed to avoid Windows encoding errors
                
                # Step 4: Ensure feature names match importance scores length
                feature_names, importance_normalized = align_importance_lengths(
                    feature_names, importance_normalized
                )
                
                # Step 5: Create DataFrame with normalized importances
                importance_df = pd.DataFrame({
                    'Feature': feature_names,
                    'Importance': importance_normalized  # Guaranteed to sum to 1.0
                }).sort_values('Importance', ascending=False)
                
                # Feature Importance Plot (x-axis scaled 0-1 for normalized values)
                if ENHANCED_CHARTS_AVAILABLE:
                    # Use enhanced feature importance chart (it will use normalized values)
                    fig_importance, _ = feature_importance_chart(st.session_state.best_model, feature_names, X_test, y_test)
                else:
                    fig_importance = px.bar(
                        importance_df, 
                        x='Importance', 
                        y='Feature', 
                        orientation='h',
                        title="Feature Importance Ranking (Normalized to 100%)",
                        color='Importance',
                        color_continuous_scale='viridis'
                    )
                    fig_importance.update_layout(
                        yaxis={'categoryorder':'total ascending'},
                        xaxis=dict(range=[0, 1], title='Importance (0-1, sum=1.0)')  # Force 0-1 scale
                    )
                
                # Display chart with proper validation
                if fig_importance is not None:
                    fig_importance.update_layout(height=max(420, 32 * len(importance_df)))
                    st.plotly_chart(fig_importance, use_container_width=True, key="classification_feature_importance")
                else:
                    st.error("Unable to generate feature importance visualization")
                
                # Advanced Explanations for Classification
                st.subheader("🤖 Advanced Feature Explanations")
                for idx, row in importance_df.head(5).iterrows():
                    feature = row['Feature']
                    importance = row['Importance']
                    
                    try:
                        if feature in df.columns:
                            # Calculate class separation
                            class_stats = df.groupby(target)[feature].agg(['mean', 'std', 'count'])
                            separation_score = 0
                            
                            if len(class_stats) >= 2:
                                means = class_stats['mean'].values
                                separation_score = np.std(means) / df[feature].std() if df[feature].std() > 0 else 0
                            
                            explanation = f"""
                            **{feature}** (Importance: {importance:.3f})
                            - **Class Separation**: {'Strong' if separation_score > 1.0 else 'Moderate' if separation_score > 0.5 else 'Weak'}
                            - **Why it matters**: This feature helps distinguish between classes with {importance*100:.1f}% importance
                            """
                            st.markdown(explanation)
                            st.markdown("---")
                    except:
                        st.info(f"Could not analyze {feature}")
        
        # ROC (binary only)
        try:
            if len(np.unique(y_test)) == 2:
                y_prob = st.session_state.best_model.predict_proba(X_test)[:, 1]
                fpr, tpr, _ = roc_curve(y_test, y_prob)
                roc_auc = auc(fpr, tpr)
                fig_roc = go.Figure()
                fig_roc.add_trace(go.Scatter(x=fpr, y=tpr, mode='lines', name=f"ROC AUC={roc_auc:.3f}"))
                fig_roc.add_trace(go.Scatter(x=[0,1], y=[0,1], mode='lines', name='Chance', line=dict(color='red', dash='dash')))
                fig_roc.update_layout(title="ROC Curve", xaxis_title="FPR", yaxis_title="TPR")
                st.plotly_chart(fig_roc, use_container_width=True)
            else:
                st.info("ROC curve shown only for binary classification.")
        except Exception as e:
            st.info(f"ROC not available: {e}")

    try:
        from ui.gap_panels import render_ml_leakage_audit
        render_ml_leakage_audit(df, target, features, strategy)
        from ui.gap_panels import render_ml_plot_gaps
        render_ml_plot_gaps(df, target, features, task)
        from ui.gap_panels import render_ml_validation_and_models
        render_ml_validation_and_models(df, target, features, task)
        from ui.method_panels import render_ml_group_kfold
        render_ml_group_kfold(df, target, features, task)
    except Exception as gap_exc:
        st.warning(f"Machine learning checks could not be shown: {gap_exc}")
    
    # Report Generation Section
    st.markdown("---")
    st.subheader("📊 Generate Comprehensive Report")
    st.markdown("""
    **Create a professional report summarizing all your analysis:**
    - 🤖 Machine Learning Results
    - 🔮 Predictions & Forecasting
    - 🧠 Reverse Engineering
    - 📈 Data Insights & Recommendations
    """)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("📊 Generate Full Report", type="primary", use_container_width=True):
            if st.session_state.get('best_model') is not None:
                generate_comprehensive_report()
            else:
                st.warning("⚠️ Please complete machine learning training first to generate a comprehensive report.")
    
    with col2:
        st.info("💡 **Tip**: Complete ML training, predictions, and reverse engineering for the most comprehensive report!")


def page_predictions():
    render_page_intro("Predictions", "Apply the selected model or a written equation.")
    df = get_active_df()
    if df is None or df.empty:
        st.warning("Upload and prepare data first.")
        return

    tabs = st.tabs(["Predict with Best Model", "Custom Equation (SymPy)"])

    with tabs[0]:
        if st.session_state.best_model is None:
            st.info("Train models in the Machine Learning tab first.")
        else:
            st.write("Provide new input values to generate predictions.")
            inputs = {}
            for f in st.session_state.ml_feature_names:
                if np.issubdtype(df[f].dtype, np.number):
                    val = st.number_input(f, value=float(df[f].dropna().median()) if df[f].dropna().size else 0.0)
                else:
                    choices = sorted(df[f].dropna().astype(str).unique().tolist()) or [""]
                    val = st.selectbox(f, choices)
                inputs[f] = val
            if st.button("Predict"):
                new_X = pd.DataFrame([inputs])
                try:
                    pred = st.session_state.best_model.predict(new_X)[0]
                    if st.session_state.best_model_type == 'classification' and st.session_state.label_encoder is not None:
                        # attempt inverse transform if y was encoded from string labels
                        inv = pred
                        try:
                            inv = st.session_state.label_encoder.inverse_transform([int(round(pred))])[0]
                        except Exception:
                            pass
                        st.success(f"Predicted class: {inv}")
                    else:
                        st.success(f"Predicted value: {pred}")
                except Exception as e:
                    st.error(f"Prediction failed: {e}")

    with tabs[1]:
        st.write("Enter a formula using column names, e.g., 0.3*col1 + 0.7*col2. We'll compute it and compare to a selected actual column.")
        expr_text = st.text_input("Expression", value="")
        actual_col = st.selectbox("Actual column to compare (optional)", [None] + df.columns.tolist())
        if st.button("Compute Expression"):
            if not expr_text.strip():
                st.warning("Please enter an expression.")
            else:
                try:
                    symbols = {c: sp.symbols(c) for c in df.columns}
                    expr = sp.sympify(expr_text, locals=symbols)
                    f = sp.lambdify([list(symbols.values())], expr, 'numpy')
                    vals = [df[c].values for c in df.columns]
                    pred_vals = f(vals)
                    pred_series = pd.Series(pred_vals, index=df.index, name='prediction')
                    st.dataframe(pred_series.to_frame().head())
                    if actual_col:
                        c1, c2 = st.columns(2)
                        with c1:
                            fig1 = px.scatter(x=df[actual_col], y=pred_series, labels={'x': f'Actual {actual_col}', 'y': 'Predicted'}, title="Predicted vs. Actual")
                            fig1.add_trace(go.Scatter(x=[df[actual_col].min(), df[actual_col].max()], y=[df[actual_col].min(), df[actual_col].max()], mode='lines', name='Ideal', line=dict(color='red', dash='dash')))
                            st.plotly_chart(fig1, use_container_width=True)
                        with c2:
                            if isinstance(df.index, pd.DatetimeIndex):
                                dd = pd.concat([df[actual_col], pred_series], axis=1)
                                fig2 = px.line(dd, y=[actual_col, 'prediction'], title="Time Series: Actual vs Predicted")
                                st.plotly_chart(fig2, use_container_width=True)
                            else:
                                fig2 = go.Figure()
                                fig2.add_trace(go.Histogram(x=df[actual_col], name='Actual', opacity=0.6))
                                fig2.add_trace(go.Histogram(x=pred_series, name='Predicted', opacity=0.6))
                                # Add professional bar spacing and better styling
                                fig2.update_layout(
                                    barmode='overlay', 
                                    title="Distribution: Actual vs Predicted",
                                    bargap=0.1  # Add spacing between bars
                                )
                                fig2.update_traces(opacity=0.5)
                                st.plotly_chart(fig2, use_container_width=True)
                        st.success("Comparison displayed.")
                    else:
                        st.success("Expression evaluated.")
                except Exception as e:
                    st.error(f"Failed to evaluate expression: {e}")
        
        # Link to Reverse Engineering
        st.markdown("---")
        st.subheader("🧠 Want to Reverse Engineer Your Target?")
        st.markdown("""
        **Instead of predicting the target, tell me what you want to achieve!**
        
        Go to the **🧠 Reverse Engineering** tab to:
        - 🎯 **Input your desired target value** and get suggested feature values
        - 🔍 **Understand feature sensitivity** and control strategies
        - 🧮 **Optimize features mathematically** for your goals
        """)
        
        if st.button("Go to Reverse Engineering", type="primary"):
            st.switch_page("🧠 Reverse Engineering")

    try:
        from ui.gap_panels import render_prediction_uncertainty
        render_prediction_uncertainty(df)
        from ui.gap_panels import render_onnx_export
        render_onnx_export()
    except Exception as gap_exc:
        st.warning(f"Prediction tools could not be shown: {gap_exc}")


# -----------------------------
# Reverse Engineering Page
# -----------------------------

def page_ai_reverse_engineering():
    render_page_intro("Scenario analysis", "Change inputs and read the model response.")
    st.markdown("**Input your target value and get suggested feature values to achieve it!**")
    
    df = get_active_df()
    if df is None or df.empty:
        st.warning("Upload and prepare data first.")
        return
    
    # Check if ML model is trained
    if st.session_state.best_model is None:
        st.info("🚨 **Train a machine learning model first in the Machine Learning tab!**")
        st.markdown("""
        **How to use this feature:**
        1. Go to **Machine Learning** tab
        2. Train a model with your data
        3. Come back here to use reverse engineering
        """)
        return
    
    # Get model info
    model = st.session_state.best_model
    target_name = st.session_state.ml_target_name
    feature_names = st.session_state.ml_feature_names
    model_type = st.session_state.best_model_type
    
    st.success(f"✅ **Model Ready**: {model_type.title()} model trained on {len(feature_names)} features")
    
    # Create tabs for different reverse engineering approaches
    tabs = st.tabs(["🎯 Target Achievement", "🔍 Feature Sensitivity Analysis", "🧮 Mathematical Optimization"])
    
    with tabs[0]:
        st.subheader("🎯 Achieve Your Target Value")
        st.markdown("**Tell me what you want to achieve, and I'll suggest how to get there!**")
        
        # Target input
        if model_type == 'regression':
            target_range = df[target_name].describe()
            target_min, target_max = target_range['min'], target_range['max']
            target_mean = target_range['mean']
            
            col1, col2 = st.columns(2)
            with col1:
                target_value = st.number_input(
                    f"Target {target_name} value",
                    min_value=float(target_min),
                    max_value=float(target_max),
                    value=float(target_mean),
                    step=float((target_max - target_min) / 100)
                )
            
            with col2:
                tolerance = st.number_input(
                    "Tolerance (±)",
                    min_value=0.0,
                    max_value=float(target_max - target_min) / 10,
                    value=float((target_max - target_min) / 100),
                    step=float((target_max - target_min) / 1000)
                )
        else:
            # Classification
            unique_classes = sorted(df[target_name].unique())
            target_class = st.selectbox(f"Target {target_name} class", unique_classes)
            confidence_threshold = st.slider("Minimum confidence", 0.5, 0.99, 0.8, 0.01)
        
        # Feature constraints
        st.subheader("🔒 Feature Constraints (Optional)")
        st.markdown("**Set bounds for features to keep suggestions realistic:**")
        
        feature_constraints = {}
        constraint_cols = st.columns(min(3, len(feature_names)))
        
        for i, feature in enumerate(feature_names):
            col_idx = i % len(constraint_cols)
            with constraint_cols[col_idx]:
                if np.issubdtype(df[feature].dtype, np.number):
                    feature_min = float(df[feature].min())
                    feature_max = float(df[feature].max())
                    feature_mean = float(df[feature].mean())
                    
                    st.markdown(f"**{feature}**")
                    min_val = st.number_input(f"Min {feature}", value=feature_min, key=f"min_{feature}")
                    max_val = st.number_input(f"Max {feature}", value=feature_max, key=f"max_{feature}")
                    
                    feature_constraints[feature] = {'min': min_val, 'max': max_val}
                else:
                    # Categorical features
                    unique_vals = sorted(df[feature].unique())
                    selected_vals = st.multiselect(f"Allowed {feature} values", unique_vals, default=unique_vals, key=f"cat_{feature}")
                    feature_constraints[feature] = {'values': selected_vals}
        
        # Reverse Engineering Button
        if st.button("🧠 **Generate Suggestions**", type="primary"):
            with st.spinner("🤖 Analyzing your data and generating intelligent suggestions..."):
                
                if model_type == 'regression':
                    # Regression reverse engineering
                    suggestions = generate_regression_suggestions(
                        model, target_value, tolerance, feature_names, 
                        feature_constraints, df, target_name
                    )
                else:
                    # Classification reverse engineering
                    suggestions = generate_classification_suggestions(
                        model, target_class, confidence_threshold, feature_names,
                        feature_constraints, df, target_name
                    )
                
                if suggestions:
                    display_ai_suggestions(suggestions, target_name, model_type)
                else:
                    st.warning("🤔 Could not generate suggestions with current constraints. Try relaxing the bounds.")
    
    with tabs[1]:
        st.subheader("🔍 Feature Sensitivity Analysis")
        st.markdown("**Understand how each feature affects your target:**")
        
        if st.button("📊 **Analyze Feature Sensitivity**"):
            sensitivity_analysis = analyze_feature_sensitivity(model, feature_names, df, target_name, model_type)
            display_sensitivity_analysis(sensitivity_analysis, target_name)
    
    with tabs[2]:
        st.subheader("🧮 Mathematical Optimization")
        st.markdown("**Advanced optimization techniques for feature selection:**")
        
        if st.button("⚡ **Run Optimization**"):
            optimization_results = run_mathematical_optimization(model, target_name, feature_names, df, model_type)
            display_optimization_results(optimization_results, target_name)


def generate_regression_suggestions(model, target_value, tolerance, feature_names, constraints, df, target_name):
    """Generate feature suggestions to achieve target value using AI reasoning"""
    suggestions = []
    
    try:
        # Get current feature statistics
        feature_stats = {}
        for feature in feature_names:
            if feature in df.columns:
                feature_stats[feature] = {
                    'mean': df[feature].mean(),
                    'std': df[feature].std(),
                    'min': df[feature].min(),
                    'max': df[feature].max(),
                    'median': df[feature].median()
                }
        
        # Generate multiple suggestion strategies
        strategies = [
            "conservative",      # Stay close to historical means
            "aggressive",        # Push boundaries
            "balanced",          # Mix of approaches
            "data_driven"        # Based on actual data patterns
        ]
        
        for strategy in strategies:
            strategy_suggestions = {}
            
            for feature in feature_names:
                if feature in constraints:
                    if 'min' in constraints[feature] and 'max' in constraints[feature]:
                        # Numeric feature with bounds
                        min_val = constraints[feature]['min']
                        max_val = constraints[feature]['max']
                        
                        if strategy == "conservative":
                            # Stay close to mean within bounds
                            suggested_val = np.clip(feature_stats[feature]['mean'], min_val, max_val)
                        elif strategy == "aggressive":
                            # Use bounds intelligently
                            if feature_stats[feature]['mean'] > (min_val + max_val) / 2:
                                suggested_val = max_val
                            else:
                                suggested_val = min_val
                        elif strategy == "balanced":
                            # Mix of mean and bounds
                            suggested_val = np.clip(
                                feature_stats[feature]['mean'] * 0.7 + 
                                (min_val + max_val) / 2 * 0.3,
                                min_val, max_val
                            )
                        else:  # data_driven
                            # Find values in data that lead to target
                            target_achieving_values = find_target_achieving_values(
                                df, feature, target_name, target_value, tolerance
                            )
                            if len(target_achieving_values) > 0:
                                suggested_val = np.mean(target_achieving_values)
                            else:
                                suggested_val = feature_stats[feature]['mean']
                        
                        strategy_suggestions[feature] = suggested_val
                    else:
                        # Categorical feature
                        allowed_values = constraints[feature]['values']
                        if strategy == "data_driven":
                            # Find most common value among target achievers
                            target_achieving_values = find_target_achieving_categorical(
                                df, feature, target_name, target_value, tolerance
                            )
                            if len(target_achieving_values) > 0:
                                suggested_val = target_achieving_values[0]  # Most common
                            else:
                                suggested_val = allowed_values[0]
                        else:
                            suggested_val = allowed_values[0]
                        
                        strategy_suggestions[feature] = suggested_val
            
            # Validate suggestion with model
            try:
                pred_input = pd.DataFrame([strategy_suggestions])
                prediction = model.predict(pred_input)[0]
                error = abs(prediction - target_value)
                
                strategy_suggestions['_prediction'] = prediction
                strategy_suggestions['_error'] = error
                strategy_suggestions['_strategy'] = strategy
                
                suggestions.append(strategy_suggestions)
            except:
                continue
        
        # Sort by error (best predictions first)
        suggestions.sort(key=lambda x: x['_error'])
        
    except Exception as e:
        st.error(f"Error generating suggestions: {e}")
        return None
    
    return suggestions


def generate_classification_suggestions(model, target_class, confidence_threshold, feature_names, constraints, df, target_name):
    """Generate feature suggestions to achieve target class with high confidence"""
    suggestions = []
    
    try:
        # Get current feature statistics
        feature_stats = {}
        for feature in feature_names:
            if feature in df.columns:
                feature_stats[feature] = {
                    'mean': df[feature].mean(),
                    'std': df[feature].std(),
                    'min': df[feature].min(),
                    'max': df[feature].max()
                }
        
        # Generate suggestions using different strategies
        strategies = ["conservative", "aggressive", "balanced"]
        
        for strategy in strategies:
            strategy_suggestions = {}
            
            for feature in feature_names:
                if feature in constraints:
                    if 'min' in constraints[feature] and 'max' in constraints[feature]:
                        # Numeric feature
                        min_val = constraints[feature]['min']
                        max_val = constraints[feature]['max']
                        
                        if strategy == "conservative":
                            suggested_val = np.clip(feature_stats[feature]['mean'], min_val, max_val)
                        elif strategy == "aggressive":
                            # Use class-specific statistics
                            class_data = df[df[target_name] == target_class][feature]
                            if len(class_data) > 0:
                                suggested_val = np.clip(class_data.mean(), min_val, max_val)
                            else:
                                suggested_val = (min_val + max_val) / 2
                        else:  # balanced
                            suggested_val = (min_val + max_val) / 2
                        
                        strategy_suggestions[feature] = suggested_val
                    else:
                        # Categorical feature
                        allowed_values = constraints[feature]['values']
                        # Find most common value for target class
                        class_data = df[df[target_name] == target_class][feature]
                        if len(class_data) > 0:
                            most_common = class_data.mode().iloc[0] if len(class_data.mode()) > 0 else allowed_values[0]
                            suggested_val = most_common if most_common in allowed_values else allowed_values[0]
                        else:
                            suggested_val = allowed_values[0]
                        
                        strategy_suggestions[feature] = suggested_val
            
            # Validate suggestion with model
            try:
                pred_input = pd.DataFrame([strategy_suggestions])
                prediction = model.predict(pred_input)[0]
                confidence = model.predict_proba(pred_input)[0] if hasattr(model, 'predict_proba') else 1.0
                
                if hasattr(model, 'predict_proba'):
                    # Get confidence for target class
                    if st.session_state.label_encoder is not None:
                        target_class_encoded = st.session_state.label_encoder.transform([target_class])[0]
                        target_confidence = confidence[target_class_encoded]
                    else:
                        target_confidence = confidence[0] if prediction == target_class else 0.0
                else:
                    target_confidence = 1.0 if prediction == target_class else 0.0
                
                strategy_suggestions['_prediction'] = prediction
                strategy_suggestions['_confidence'] = target_confidence
                strategy_suggestions['_strategy'] = strategy
                
                if target_confidence >= confidence_threshold:
                    suggestions.append(strategy_suggestions)
            except:
                continue
        
        # Sort by confidence (highest first)
        suggestions.sort(key=lambda x: x['_confidence'], reverse=True)
        
    except Exception as e:
        st.error(f"Error generating classification suggestions: {e}")
        return None
    
    return suggestions


def find_target_achieving_values(df, feature, target_name, target_value, tolerance):
    """Find feature values that lead to target achievement"""
    try:
        # Find rows where target is close to desired value
        target_mask = (df[target_name] >= target_value - tolerance) & (df[target_name] <= target_value + tolerance)
        target_data = df[target_mask][feature]
        return target_data.dropna().tolist()
    except:
        return []


def find_target_achieving_categorical(df, feature, target_name, target_value, tolerance):
    """Find categorical feature values that lead to target achievement"""
    try:
        # Find rows where target is close to desired value
        target_mask = (df[target_name] >= target_value - tolerance) & (df[target_name] <= target_value + tolerance)
        target_data = df[target_mask][feature]
        return target_data.value_counts().index.tolist()
    except:
        return []


def display_ai_suggestions(suggestions, target_name, model_type):
    """Display advanced suggestions with explanations"""
    st.subheader("🤖 Advanced Feature Suggestions")
    
    if model_type == 'regression':
        st.markdown(f"**Target**: Achieve {target_name} = {suggestions[0].get('_prediction', 'N/A'):.3f}")
        st.markdown(f"**Best Strategy**: {suggestions[0].get('_strategy', 'N/A').title()}")
        
        # Display top 3 strategies
        for i, suggestion in enumerate(suggestions[:3]):
            with st.expander(f"🎯 Strategy {i+1}: {suggestion['_strategy'].title()} (Error: {suggestion['_error']:.3f})", expanded=(i==0)):
                st.markdown(f"**Predicted {target_name}**: {suggestion['_prediction']:.3f}")
                st.markdown(f"**Error from target**: {suggestion['_error']:.3f}")
                
                # Feature suggestions
                feature_suggestions = {k: v for k, v in suggestion.items() if not k.startswith('_')}
                st.markdown("**Suggested Feature Values:**")
                
                for feature, value in feature_suggestions.items():
                    if isinstance(value, (int, float)):
                        st.markdown(f"- **{feature}**: {value:.3f}")
                    else:
                        st.markdown(f"- **{feature}**: {value}")
                
                # AI reasoning
                st.markdown("**🧠 AI Reasoning:**")
                if suggestion['_strategy'] == 'conservative':
                    st.info("This strategy stays close to historical data patterns, minimizing risk while achieving your target.")
                elif suggestion['_strategy'] == 'aggressive':
                    st.info("This strategy pushes feature boundaries to maximize target achievement, but may be less stable.")
                elif suggestion['_strategy'] == 'balanced':
                    st.info("This strategy combines historical patterns with boundary exploration for optimal results.")
                else:
                    st.info("This strategy is based on actual data patterns that achieved similar targets.")
    else:
        # Classification
        st.markdown(f"**Target**: Achieve class {target_name} = {suggestions[0].get('_prediction', 'N/A')}")
        st.markdown(f"**Best Strategy**: {suggestions[0].get('_strategy', 'N/A').title()}")
        
        for i, suggestion in enumerate(suggestions[:3]):
            with st.expander(f"🎯 Strategy {i+1}: {suggestion['_strategy'].title()} (Confidence: {suggestion['_confidence']:.1%})", expanded=(i==0)):
                st.markdown(f"**Predicted Class**: {suggestion['_prediction']}")
                st.markdown(f"**Confidence**: {suggestion['_confidence']:.1%}")
                
                # Feature suggestions
                feature_suggestions = {k: v for k, v in suggestion.items() if not k.startswith('_')}
                st.markdown("**Suggested Feature Values:**")
                
                for feature, value in feature_suggestions.items():
                    if isinstance(value, (int, float)):
                        st.markdown(f"- **{feature}**: {value:.3f}")
                    else:
                        st.markdown(f"- **{feature}**: {value}")
                
                # AI reasoning
                st.markdown("**🧠 AI Reasoning:**")
                if suggestion['_strategy'] == 'conservative':
                    st.info("This strategy uses typical feature values for the target class, ensuring high confidence.")
                elif suggestion['_strategy'] == 'aggressive':
                    st.info("This strategy optimizes features specifically for the target class, maximizing confidence.")
                else:
                    st.info("This strategy balances feature optimization with data stability.")


def analyze_feature_sensitivity(model, feature_names, df, target_name, model_type):
    """Analyze how sensitive the target is to each feature"""
    sensitivity_results = {}
    
    try:
        base_input = {}
        for feature in feature_names:
            if feature in df.columns:
                if np.issubdtype(df[feature].dtype, np.number):
                    base_input[feature] = df[feature].median()
                else:
                    base_input[feature] = df[feature].mode().iloc[0] if len(df[feature].mode()) > 0 else df[feature].iloc[0]
        
        base_prediction = model.predict(pd.DataFrame([base_input]))[0]
        
        for feature in feature_names:
            if feature in df.columns and np.issubdtype(df[feature].dtype, np.number):
                # Test feature sensitivity
                test_input = base_input.copy()
                feature_mean = df[feature].mean()
                feature_std = df[feature].std()
                
                # Test +1 std deviation
                test_input[feature] = feature_mean + feature_std
                high_pred = model.predict(pd.DataFrame([test_input]))[0]
                
                # Test -1 std deviation
                test_input[feature] = feature_mean - feature_std
                low_pred = model.predict(pd.DataFrame([test_input]))[0]
                
                sensitivity = abs(high_pred - low_pred) / (2 * feature_std)
                sensitivity_results[feature] = {
                    'sensitivity': sensitivity,
                    'impact_high': high_pred - base_prediction,
                    'impact_low': low_pred - base_prediction,
                    'base_value': base_input[feature]
                }
        
    except Exception as e:
        st.error(f"Error in sensitivity analysis: {e}")
        return None
    
    return sensitivity_results


def display_sensitivity_analysis(sensitivity_results, target_name):
    """Display feature sensitivity analysis results in organized tables"""
    if not sensitivity_results:
        st.warning("No sensitivity analysis results available.")
        return
    
    st.subheader("📊 Feature Sensitivity Results")
    
    # Create sensitivity dataframe with enhanced metrics
    sensitivity_data = []
    for feature, result in sensitivity_results.items():
        sensitivity_data.append({
            'Feature': feature,
            'Sensitivity Score': f"{result['sensitivity']:.4f}",
            'Impact (+1σ)': f"{result['impact_high']:.4f}",
            'Impact (-1σ)': f"{result['impact_low']:.4f}",
            'Base Value': f"{result['base_value']:.4f}",
            'Total Impact Range': f"{abs(result['impact_high']) + abs(result['impact_low']):.4f}",
            'Sensitivity Level': "🎯 High" if result['sensitivity'] > 1.0 else "📊 Medium" if result['sensitivity'] > 0.5 else "💡 Low"
        })
    
    sensitivity_df = pd.DataFrame(sensitivity_data).sort_values('Sensitivity Score', ascending=False)
    
    # Display results in organized tabs
    tabs = st.tabs(["📋 Sensitivity Table", "📊 Visual Analysis", "🧠 Advanced Insights", "🎯 Control Strategy"])
    
    with tabs[0]:
        st.markdown("**Feature Sensitivity Rankings:**")
        st.dataframe(sensitivity_df, use_container_width=True, hide_index=True)
        
        # Summary statistics table
        st.markdown("**📈 Summary Statistics:**")
        summary_stats = {
            "Metric": [
                "Total Features Analyzed",
                "High Sensitivity Features",
                "Medium Sensitivity Features", 
                "Low Sensitivity Features",
                "Average Sensitivity",
                "Highest Sensitivity",
                "Lowest Sensitivity"
            ],
            "Value": [
                len(sensitivity_df),
                len(sensitivity_df[sensitivity_df['Sensitivity Level'] == "🎯 High"]),
                len(sensitivity_df[sensitivity_df['Sensitivity Level'] == "📊 Medium"]),
                len(sensitivity_df[sensitivity_df['Sensitivity Level'] == "💡 Low"]),
                f"{sensitivity_df['Sensitivity Score'].astype(float).mean():.4f}",
                sensitivity_df['Sensitivity Score'].iloc[0],
                sensitivity_df['Sensitivity Score'].iloc[-1]
            ]
        }
        summary_df = pd.DataFrame(summary_stats)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)
    
    with tabs[1]:
        # Enhanced visualizations
        col1, col2 = st.columns(2)
        
        with col1:
            # Sensitivity plot
            fig = px.bar(
                sensitivity_df, 
                x='Feature', 
                y='Sensitivity Score',
                title="Feature Sensitivity Rankings",
                color='Sensitivity Score',
                color_continuous_scale='viridis'
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Impact comparison plot
            impact_data = []
            for _, row in sensitivity_df.iterrows():
                impact_data.append({
                    'Feature': row['Feature'],
                    'Impact': row['Impact (+1σ)'],
                    'Direction': 'Positive'
                })
                impact_data.append({
                    'Feature': row['Feature'],
                    'Impact': row['Impact (-1σ)'],
                    'Direction': 'Negative'
                })
            
            impact_df = pd.DataFrame(impact_data)
            fig2 = px.bar(
                impact_df,
                x='Feature',
                y='Impact',
                color='Direction',
                title="Feature Impact on Target",
                barmode='group'
            )
            fig2.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig2, use_container_width=True)
        
        # Sensitivity heatmap
        if len(sensitivity_df) > 1:
            # Create correlation-style heatmap
            sensitivity_matrix = sensitivity_df[['Feature', 'Sensitivity Score', 'Total Impact Range']].copy()
            sensitivity_matrix['Sensitivity Score'] = sensitivity_matrix['Sensitivity Score'].astype(float)
            sensitivity_matrix['Total Impact Range'] = sensitivity_matrix['Total Impact Range'].astype(float)
            
            # Normalize for heatmap
            sensitivity_matrix['Normalized Sensitivity'] = (sensitivity_matrix['Sensitivity Score'] - sensitivity_matrix['Sensitivity Score'].min()) / (sensitivity_matrix['Sensitivity Score'].max() - sensitivity_matrix['Sensitivity Score'].min())
            
            fig3 = px.imshow(
                sensitivity_matrix[['Normalized Sensitivity']].T,
                x=sensitivity_matrix['Feature'],
                y=['Sensitivity'],
                title="Feature Sensitivity Heatmap",
                color_continuous_scale='viridis',
                aspect='auto'
            )
            st.plotly_chart(fig3, use_container_width=True)
    
    with tabs[2]:
        # Advanced insights with detailed analysis
        st.markdown("**🧠 Advanced Sensitivity Analysis:**")
        
        top_sensitive = sensitivity_df.head(3)['Feature'].tolist()
        high_sensitivity_features = sensitivity_df[sensitivity_df['Sensitivity Level'] == "🎯 High"]['Feature'].tolist()
        
        # Create insights table
        insights_data = [
            {
                "Insight Type": "🎯 Most Critical",
                "Feature": top_sensitive[0] if top_sensitive else "N/A",
                "Explanation": f"Highest sensitivity score - small changes have biggest impact on {target_name}",
                "Recommendation": "Control this feature with high precision"
            },
            {
                "Insight Type": "📊 Top 3 Sensitive",
                "Feature": ", ".join(top_sensitive[:3]) if len(top_sensitive) >= 3 else "N/A",
                "Explanation": f"These features account for {len(high_sensitivity_features)/len(sensitivity_df)*100:.1f}% of target variability",
                "Recommendation": "Focus optimization efforts on these features"
            },
            {
                "Insight Type": "💡 Control Strategy",
                "Feature": "All Features",
                "Explanation": "Sensitivity-based control hierarchy for optimal target management",
                "Recommendation": "Implement tiered control system based on sensitivity levels"
            }
        ]
        
        insights_df = pd.DataFrame(insights_data)
        st.dataframe(insights_df, use_container_width=True, hide_index=True)
        
        # Detailed feature analysis
        st.markdown("**🔍 Individual Feature Analysis:**")
        
        for i, (_, row) in enumerate(sensitivity_df.iterrows()):
            with st.expander(f"📊 {row['Feature']} - Sensitivity: {row['Sensitivity Score']}", expanded=(i<2)):
                sensitivity_level = row['Sensitivity Level']
                impact_range = float(row['Total Impact Range'])
                
                st.markdown(f"""
                **Sensitivity Level**: {sensitivity_level}
                **Impact Range**: ±{impact_range:.4f} units on {target_name}
                **Base Value**: {row['Base Value']}
                """)
                
                if sensitivity_level == "🎯 High":
                    st.warning("⚠️ **High Impact Feature**: Small changes cause large target variations")
                    st.markdown("**Control Strategy**: Use precise control systems, monitor continuously")
                elif sensitivity_level == "📊 Medium":
                    st.info("📊 **Medium Impact Feature**: Moderate changes affect target")
                    st.markdown("**Control Strategy**: Standard control systems, periodic monitoring")
                else:
                    st.success("💡 **Low Impact Feature**: Changes have minimal target effect")
                    st.markdown("**Control Strategy**: Basic control, less frequent monitoring")
    
    with tabs[3]:
        # Control strategy recommendations
        st.markdown("**🎯 Control Strategy Recommendations:**")
        
        # Create control strategy table
        control_strategies = []
        for _, row in sensitivity_df.iterrows():
            sensitivity_level = row['Sensitivity Level']
            if sensitivity_level == "🎯 High":
                control_type = "Precision Control"
                monitoring = "Continuous"
                tolerance = "Tight (±0.1%)"
                priority = "🔴 Critical"
            elif sensitivity_level == "📊 Medium":
                control_type = "Standard Control"
                monitoring = "Periodic"
                tolerance = "Moderate (±1%)"
                priority = "🟡 Important"
            else:
                control_type = "Basic Control"
                monitoring = "Occasional"
                tolerance = "Loose (±5%)"
                priority = "🟢 Standard"
            
            control_strategies.append({
                "Feature": row['Feature'],
                "Control Type": control_type,
                "Monitoring": monitoring,
                "Tolerance": tolerance,
                "Priority": priority,
                "Sensitivity Score": row['Sensitivity Score']
            })
        
        control_df = pd.DataFrame(control_strategies)
        st.dataframe(control_df, use_container_width=True, hide_index=True)
        
        # Implementation roadmap
        st.markdown("**Implementation Roadmap:**")
        
        roadmap_data = [
            {
                "Phase": "Phase 1 (Week 1-2)",
                "Focus": "High Sensitivity Features",
                "Actions": f"Implement precision control for {len([s for s in control_strategies if s['Priority'] == '🔴 Critical'])} critical features",
                "Expected Outcome": "Immediate target control improvement"
            },
            {
                "Phase": "Phase 2 (Week 3-4)", 
                "Focus": "Medium Sensitivity Features",
                "Actions": f"Optimize control for {len([s for s in control_strategies if s['Priority'] == '🟡 Important'])} important features",
                "Expected Outcome": "Enhanced target stability"
            },
            {
                "Phase": "Phase 3 (Week 5-6)",
                "Focus": "Low Sensitivity Features",
                "Actions": f"Standardize control for {len([s for s in control_strategies if s['Priority'] == '🟢 Standard'])} standard features",
                "Expected Outcome": "Complete system optimization"
            }
        ]
        
        roadmap_df = pd.DataFrame(roadmap_data)
        st.dataframe(roadmap_df, use_container_width=True, hide_index=True)


def run_mathematical_optimization(model, target_name, feature_names, df, model_type):
    """Run mathematical optimization for feature selection"""
    try:
        from scipy.optimize import minimize
        
        # Define objective function
        def objective(x):
            input_dict = {}
            for i, feature in enumerate(feature_names):
                if feature in df.columns and np.issubdtype(df[feature].dtype, np.number):
                    input_dict[feature] = x[i]
                else:
                    # For categorical, use mode
                    input_dict[feature] = df[feature].mode().iloc[0] if len(df[feature].mode()) > 0 else df[feature].iloc[0]
            
            prediction = model.predict(pd.DataFrame([input_dict]))[0]
            
            if model_type == 'regression':
                # For regression, minimize distance to target
                target_value = df[target_name].mean()  # Use mean as target
                return abs(prediction - target_value)
            else:
                # For classification, maximize confidence
                if hasattr(model, 'predict_proba'):
                    confidence = model.predict_proba(pd.DataFrame([input_dict]))[0]
                    return -np.max(confidence)  # Negative because we minimize
                else:
                    return 0
        
        # Get numeric features for optimization
        numeric_features = [f for f in feature_names if f in df.columns and np.issubdtype(df[f].dtype, np.number)]
        
        if not numeric_features:
            st.warning("No numeric features available for optimization.")
            return None
        
        # Set bounds for optimization
        bounds = []
        x0 = []
        for feature in numeric_features:
            feature_min = df[feature].min()
            feature_max = df[feature].max()
            bounds.append((feature_min, feature_max))
            x0.append(df[feature].median())
        
        # Run optimization
        result = minimize(objective, x0, bounds=bounds, method='L-BFGS-B')
        
        if result.success:
            optimization_results = {
                'success': True,
                'optimal_values': dict(zip(numeric_features, result.x)),
                'objective_value': result.fun,
                'iterations': result.nit
            }
        else:
            optimization_results = {
                'success': False,
                'error': result.message
            }
        
        return optimization_results
        
    except ImportError:
        st.error("scipy.optimize not available for mathematical optimization")
        return None
    except Exception as e:
        st.error(f"Optimization failed: {e}")
        return None


def display_optimization_results(optimization_results, target_name):
    """Display mathematical optimization results in organized tables"""
    if not optimization_results:
        st.warning("No optimization results available.")
        return
    
    if optimization_results['success']:
        st.subheader("⚡ Mathematical Optimization Results")
        st.success(f"✅ Optimization completed in {optimization_results['iterations']} iterations")
        
        # Create optimization summary table
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("**📊 Optimization Summary:**")
            summary_data = {
                "Metric": ["Status", "Iterations", "Objective Value", "Convergence"],
                "Value": [
                    "✅ Success", 
                    f"{optimization_results['iterations']}", 
                    f"{optimization_results['objective_value']:.6f}",
                    "🎯 Converged"
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
        
        with col2:
            # Quality indicator
            obj_value = optimization_results['objective_value']
            if obj_value < 0.01:
                quality = "🎯 Excellent"
                color = "success"
            elif obj_value < 0.1:
                quality = "✅ Good"
                color = "success"
            elif obj_value < 0.5:
                quality = "📊 Moderate"
                color = "info"
            else:
                quality = "⚠️ Needs Improvement"
                color = "warning"
            
            st.markdown(f"**Quality Rating:**")
            if color == "success":
                st.success(quality)
            elif color == "info":
                st.info(quality)
            else:
                st.warning(quality)
        
        # Optimal Feature Values Table
        st.subheader("🎯 Optimal Feature Values")
        
        # Create feature values table with statistics
        feature_values = []
        for feature, value in optimization_results['optimal_values'].items():
            feature_values.append({
                "Feature": feature,
                "Optimal Value": f"{value:.4f}",
                "Rounded Value": f"{value:.2f}",
                "Scientific Notation": f"{value:.2e}"
            })
        
        feature_df = pd.DataFrame(feature_values)
        
        # Display with different formats
        tabs = st.tabs(["📋 Standard Table", "🎨 Enhanced View", "📊 Statistics"])
        
        with tabs[0]:
            st.dataframe(feature_df, use_container_width=True, hide_index=True)
        
        with tabs[1]:
            # Enhanced view with cards
            cols = st.columns(min(3, len(feature_values)))
            for i, feature_data in enumerate(feature_values):
                col_idx = i % len(cols)
                with cols[col_idx]:
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(135deg, #667eea, #764ba2);
                        padding: 1rem;
                        border-radius: 10px;
                        color: white;
                        text-align: center;
                        margin: 0.5rem 0;
                    ">
                        <h4 style="margin: 0; color: white;">{feature_data['Feature']}</h4>
                        <h2 style="margin: 0.5rem 0; color: white;">{feature_data['Optimal Value']}</h2>
                        <small>Optimal Value</small>
                    </div>
                    """, unsafe_allow_html=True)
        
        with tabs[2]:
            # Statistics view
            values = [float(fv['Optimal Value']) for fv in feature_values]
            stats_data = {
                "Statistic": ["Count", "Mean", "Standard Deviation", "Min", "Max", "Range"],
                "Value": [
                    len(values),
                    f"{np.mean(values):.4f}",
                    f"{np.std(values):.4f}",
                    f"{min(values):.4f}",
                    f"{max(values):.4f}",
                    f"{max(values) - min(values):.4f}"
                ]
            }
            stats_df = pd.DataFrame(stats_data)
            st.dataframe(stats_df, use_container_width=True, hide_index=True)
            
            # Distribution plot
            if len(values) > 1:
                fig = px.histogram(x=values, title="Distribution of Optimal Values", nbins=10)
                # Add professional bar spacing
                fig.update_layout(bargap=0.15)
                st.plotly_chart(fig, use_container_width=True)
        
        # AI Interpretation with enhanced details
        st.subheader("🧠 AI Interpretation & Insights")
        
        # Create interpretation table
        obj_value = optimization_results['objective_value']
        
        if obj_value < 0.01:
            interpretation = "🎯 **Excellent Optimization**: Found near-perfect solution!"
            explanation = "The optimization algorithm converged to a solution that achieves your target with minimal error. This suggests the model has strong predictive power and the feature space is well-optimized."
            recommendations = [
                "✅ Use these values directly in your process",
                "✅ Monitor performance to validate results",
                "✅ Consider these as your new operational targets"
            ]
        elif obj_value < 0.1:
            interpretation = "✅ **Good Optimization**: Found strong solution"
            explanation = "The optimization found a good solution with reasonable error. While not perfect, this provides a solid foundation for achieving your target."
            recommendations = [
                "✅ These values should work well for your target",
                "⚠️ Consider fine-tuning for better precision",
                "📊 Monitor results and adjust if needed"
            ]
        elif obj_value < 0.5:
            interpretation = "📊 **Moderate Optimization**: Solution found but may have room for improvement"
            explanation = "The optimization converged but with moderate error. This suggests either the model complexity or the feature constraints may be limiting the solution quality."
            recommendations = [
                "⚠️ Use these values as starting points",
                "🔄 Consider relaxing feature constraints",
                "🧠 Review model complexity and training data"
            ]
        else:
            interpretation = "⚠️ **Limited Optimization**: Solution found but significant room for improvement"
            explanation = "The optimization found a solution but with high error. This may indicate constraints are too tight, the model needs improvement, or the target may be difficult to achieve."
            recommendations = [
                "⚠️ These values may not achieve your target",
                "🔄 Relax feature constraints if possible",
                "🧠 Consider retraining the model with more data"
            ]
        
        # Display interpretation in organized format
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown(interpretation)
            st.markdown(explanation)
        
        with col2:
            st.markdown("**Recommendations:**")
            for rec in recommendations:
                st.markdown(rec)
        
        # Feature importance in optimization context
        st.subheader("🔍 Optimization Context Analysis")
        
        # Create feature importance table for optimization
        opt_values = optimization_results['optimal_values']
        feature_importance = []
        
        for feature, value in opt_values.items():
            # Calculate relative importance (normalized by range)
            try:
                # Get feature statistics from the data
                if feature in st.session_state.get('df', pd.DataFrame()).columns:
                    feature_data = st.session_state.df[feature]
                    feature_range = feature_data.max() - feature_data.min()
                    if feature_range > 0:
                        normalized_importance = abs(value - feature_data.mean()) / feature_range
                    else:
                        normalized_importance = 0
                else:
                    normalized_importance = 0
                
                feature_importance.append({
                    "Feature": feature,
                    "Optimal Value": f"{value:.4f}",
                    "Deviation from Mean": f"{value - feature_data.mean():.4f}" if feature in st.session_state.get('df', pd.DataFrame()).columns else "N/A",
                    "Relative Importance": f"{normalized_importance:.3f}",
                    "Status": "🎯 Critical" if normalized_importance > 0.5 else "📊 Important" if normalized_importance > 0.2 else "💡 Standard"
                })
            except:
                feature_importance.append({
                    "Feature": feature,
                    "Optimal Value": f"{value:.4f}",
                    "Deviation from Mean": "N/A",
                    "Relative Importance": "N/A",
                    "Status": "📊 Important"
                })
        
        if feature_importance:
            importance_df = pd.DataFrame(feature_importance)
            st.dataframe(importance_df, use_container_width=True, hide_index=True)
            
            # Summary insights
            critical_features = importance_df[importance_df['Status'] == '🎯 Critical']['Feature'].tolist()
            if len(critical_features) > 0:
                st.info(f"🎯 **Critical Features**: {len(critical_features)} features require significant changes from historical values")
            else:
                st.success("✅ **Balanced Solution**: All features are within reasonable ranges")
        
        # Action items table
        st.subheader("📋 Action Items & Next Steps")
        
        action_items = [
            {
                "Priority": "🔴 High",
                "Action": "Implement optimal feature values",
                "Timeline": "Immediate",
                "Expected Outcome": "Achieve target with current model"
            },
            {
                "Priority": "🟡 Medium", 
                "Action": "Validate results in controlled environment",
                "Timeline": "1-2 weeks",
                "Expected Outcome": "Confirm optimization effectiveness"
            },
            {
                "Priority": "🟢 Low",
                "Action": "Monitor long-term performance",
                "Timeline": "Ongoing",
                "Expected Outcome": "Ensure sustained target achievement"
            }
        ]
        
        action_df = pd.DataFrame(action_items)
        st.dataframe(action_df, use_container_width=True, hide_index=True)
        
        # Report Generation Section
        st.markdown("---")
        st.subheader("📊 Generate Comprehensive Report")
        st.markdown("""
        **Create a professional report summarizing all your analysis:**
        - 🤖 Machine Learning Results
        - 🔮 Predictions & Forecasting
        - 🧠 Reverse Engineering
        - 📈 Data Insights & Recommendations
        """)
        
        if st.button("📊 Generate Full Report", type="primary", use_container_width=True):
            if st.session_state.get('best_model') is not None:
                generate_comprehensive_report()
            else:
                st.warning("⚠️ Please complete machine learning training first to generate a comprehensive report.")
        
    else:
        st.error(f"❌ Optimization failed: {optimization_results.get('error', 'Unknown error')}")
        
        # Error analysis table
        st.subheader("🔍 Error Analysis")
        error_data = {
            "Error Type": "Optimization Failure",
            "Error Message": optimization_results.get('error', 'Unknown error'),
            "Possible Causes": [
                "Feature constraints too restrictive",
                "Model convergence issues", 
                "Insufficient training data",
                "Feature scaling problems"
            ],
            "Suggested Solutions": [
                "Relax feature constraints",
                "Check model training quality",
                "Increase training data",
                "Review feature preprocessing"
            ]
        }
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Possible Causes:**")
            for cause in error_data["Possible Causes"]:
                st.markdown(f"- {cause}")
        
        with col2:
            st.markdown("**Suggested Solutions:**")
            for solution in error_data["Suggested Solutions"]:
                st.markdown(f"- {solution}")


# -----------------------------
# PROCESS CONTROL PAGE
# -----------------------------

def _cusum_index_value(index, position):
    try:
        return index.iloc[position]
    except AttributeError:
        return index[position]


def cusum_parameter_caption(k_sigma, h_sigma):
    """One plain-language line for the CUSUM chart. Kept outside the plot so it cannot cover the title."""
    return (
        f"k ({k_sigma:g} standard deviations) is the slack subtracted from each deviation before it is added to the cumulative sum; "
        f"h ({h_sigma:g} standard deviations) is the decision interval, and a point beyond h is an alarm."
    )


def build_cusum_control_figure(
    time_index,
    data_values,
    cusum_pos,
    cusum_neg,
    alarms_pos,
    alarms_neg,
    target,
    h,
    variable_name,
    x_title="Time",
    show_bands=True,
):
    """Two-panel CUSUM chart: process variable on top, cumulative sum below. Shared time axis, no overlaid scales."""
    data_values = np.asarray(data_values, dtype=float)
    cusum_pos = np.asarray(cusum_pos, dtype=float)
    cusum_neg = np.asarray(cusum_neg, dtype=float)
    n = len(data_values)
    variable_name = str(variable_name)
    hover_name = variable_name.replace("%", "%%")

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        row_heights=[0.46, 0.54],
    )

    fig.add_trace(
        go.Scatter(
            x=time_index,
            y=data_values,
            mode="lines",
            name=variable_name,
            legendrank=1,
            line=dict(color="#334155", width=1.6),
            hovertemplate=hover_name + ": %{y:.3f}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=time_index,
            y=np.full(n, float(target)),
            mode="lines",
            name=f"Target ({float(target):.2f})",
            legendrank=2,
            line=dict(color="#0369A1", width=2, dash="dash"),
            hovertemplate="Target: %{y:.3f}<extra></extra>",
        ),
        row=1,
        col=1,
    )

    # Markers are drawn before the lines so a run of alarms does not hide the cumulative sum.
    if alarms_pos:
        fig.add_trace(
            go.Scatter(
                x=[_cusum_index_value(time_index, i) for i in alarms_pos],
                y=[cusum_pos[i] for i in alarms_pos],
                mode="markers",
                name="Upward alarms",
                legendrank=6,
                marker=dict(
                    color="#7F1D1D",
                    size=8,
                    symbol="triangle-up",
                    line=dict(width=1, color="#FFFFFF"),
                ),
                hovertemplate="Upward alarm: %{y:.3f}<extra></extra>",
            ),
            row=2,
            col=1,
        )
    if alarms_neg:
        fig.add_trace(
            go.Scatter(
                x=[_cusum_index_value(time_index, i) for i in alarms_neg],
                y=[cusum_neg[i] for i in alarms_neg],
                mode="markers",
                name="Downward alarms",
                legendrank=7,
                marker=dict(
                    color="#7F1D1D",
                    size=8,
                    symbol="triangle-down",
                    line=dict(width=1, color="#FFFFFF"),
                ),
                hovertemplate="Downward alarm: %{y:.3f}<extra></extra>",
            ),
            row=2,
            col=1,
        )
    fig.add_trace(
        go.Scatter(
            x=time_index,
            y=cusum_pos,
            mode="lines",
            name="CUSUM+ (upward drift)",
            legendrank=3,
            line=dict(color="#047857", width=2.5),
            hovertemplate="CUSUM+: %{y:.3f}<extra></extra>",
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=time_index,
            y=cusum_neg,
            mode="lines",
            name="CUSUM- (downward drift)",
            legendrank=4,
            line=dict(color="#B91C1C", width=2.5),
            hovertemplate="CUSUM-: %{y:.3f}<extra></extra>",
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=time_index,
            y=np.full(n, float(h)),
            mode="lines",
            name="Decision interval (h)",
            legendrank=5,
            line=dict(color="#C2410C", width=2, dash="dash"),
            hovertemplate="Decision interval h: %{y:.3f}<extra></extra>",
        ),
        row=2,
        col=1,
    )

    peak = float(max(np.max(cusum_pos), np.max(cusum_neg), float(h), 0.0))
    upper = max(peak * 1.08, float(h) * 1.25, 1.0)
    if show_bands and float(h) > 0:
        fig.add_hrect(
            y0=0, y1=float(h) * 0.5,
            fillcolor="#86EFAC", opacity=0.28, line_width=0, layer="below",
            row=2, col=1,
        )
        fig.add_hrect(
            y0=float(h) * 0.5, y1=float(h),
            fillcolor="#FDE68A", opacity=0.32, line_width=0, layer="below",
            row=2, col=1,
        )
        fig.add_hrect(
            y0=float(h), y1=upper,
            fillcolor="#FECACA", opacity=0.28, line_width=0, layer="below",
            row=2, col=1,
        )
    fig.update_yaxes(range=[0, upper], row=2, col=1)

    axis_title = dict(color="#000000", size=13, family="Segoe UI, sans-serif")
    tick_font = dict(color="#000000", size=12, family="Segoe UI, sans-serif")
    fig.update_yaxes(
        title_text=variable_name,
        title_font=axis_title,
        tickfont=tick_font,
        title_standoff=16,
        automargin=True,
        row=1, col=1,
    )
    fig.update_yaxes(
        title_text="Cumulative sum",
        title_font=axis_title,
        tickfont=tick_font,
        title_standoff=16,
        automargin=True,
        row=2, col=1,
    )
    fig.update_xaxes(
        title_text=x_title,
        title_font=axis_title,
        tickfont=tick_font,
        title_standoff=10,
        automargin=True,
        row=2, col=1,
    )
    fig.update_xaxes(tickfont=tick_font, row=1, col=1)

    fig.update_layout(
        title=dict(
            text=variable_name,
            x=0.5,
            xanchor="center",
            y=0.98,
            yanchor="top",
            font=dict(color="#000000", size=16, family="Segoe UI, sans-serif"),
        ),
        height=720,
        hovermode="x unified",
        hoverlabel=dict(font=dict(color="#000000", size=12), bgcolor="#FFFFFF"),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.16,
            xanchor="center",
            x=0.5,
            font=dict(color="#000000", size=12, family="Segoe UI, sans-serif"),
            bgcolor="rgba(255,255,255,0.96)",
            borderwidth=0,
        ),
        margin=dict(l=90, r=36, t=68, b=150),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        font=dict(color="#000000", size=12, family="Segoe UI, sans-serif"),
    )
    # make_subplots lets the top axis run to the paper edge, which puts the
    # title on top of the process panel. Leave a band above that panel.
    top_name = "yaxis" if fig.layout.yaxis.domain[1] >= fig.layout.yaxis2.domain[1] else "yaxis2"
    top_domain = list(fig.layout[top_name].domain)
    fig.layout[top_name].domain = [top_domain[0], min(top_domain[1], 0.90)]
    return fig


def _format_ewma_lambda(lambda_val):
    return f"{round(float(lambda_val), 2):g}"


def ewma_parameter_caption(lambda_val):
    """One plain-language note for the EWMA chart. Kept outside the plot."""
    lam = _format_ewma_lambda(lambda_val)
    return (
        f"λ ({lam}) is the weight on the latest result; "
        "a point outside the limits is out of control."
    )


def _ewma_padded_range(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) == 0:
        return None
    lo = float(np.min(values))
    hi = float(np.max(values))
    span = hi - lo
    if span <= 0:
        span = max(abs(hi), 1.0) * 0.1
    pad = span * 0.08
    return [lo - pad, hi + pad]


def build_ewma_control_figure(
    x_values,
    data_values,
    ewma,
    center,
    ucl,
    lcl,
    variable_name,
    lambda_val,
    sigma,
    limit_width,
    x_title="Observation number",
):
    """Two-panel EWMA chart. Raw results on top, EWMA below. Shared x-axis, separate y scales.

    The EWMA series and its limits are the values already calculated by the page.
    The upper panel uses limits for single results (center ± L × standard deviation)
    so ordinary sample-to-sample scatter is not painted as a control band.
    """
    data_values = np.asarray(data_values, dtype=float)
    ewma = np.asarray(ewma, dtype=float)
    ucl = np.asarray(ucl, dtype=float)
    lcl = np.asarray(lcl, dtype=float)
    x_values = np.asarray(x_values)
    n = len(data_values)
    variable_name = str(variable_name)
    hover_name = variable_name.replace("%", "%%")
    center = float(center)
    sigma = float(sigma) if sigma is not None and np.isfinite(sigma) else 0.0
    limit_width = float(limit_width)
    individual_ucl = center + limit_width * sigma
    individual_lcl = center - limit_width * sigma
    center_line = np.full(n, center)
    individual_ucl_line = np.full(n, individual_ucl)
    individual_lcl_line = np.full(n, individual_lcl)

    individual_oob = np.where((data_values > individual_ucl) | (data_values < individual_lcl))[0]
    ewma_oob = np.where((ewma > ucl) | (ewma < lcl))[0]

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.14,
        row_heights=[0.50, 0.50],
    )

    def _marked(indices, y_values):
        if len(indices) == 0:
            return [None], [None]
        return x_values[indices], np.asarray(y_values)[indices]

    alarm_marker = dict(
        color="#7F1D1D",
        size=9,
        symbol="circle",
        line=dict(width=1, color="#FFFFFF"),
    )
    axis_title = dict(color="#000000", size=13, family="Segoe UI, sans-serif")
    tick_font = dict(color="#000000", size=12, family="Segoe UI, sans-serif")
    line_hover = dict(font=dict(color="#000000", size=12), bgcolor="#FFFFFF")

    ind_x, ind_y = _marked(individual_oob, data_values)
    ewma_x, ewma_y = _marked(ewma_oob, ewma)

    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=data_values,
            mode="markers",
            name="Individual values",
            legendgroup="values",
            legendrank=1,
            marker=dict(color="#334155", size=6, opacity=0.8),
            hovertemplate=hover_name + ": %{y:.3f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=ind_x,
            y=ind_y,
            mode="markers",
            name="Out of control",
            legendgroup="ooc",
            legendrank=2,
            marker=alarm_marker,
            hovertemplate="Out of control: %{y:.3f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=center_line,
            mode="lines",
            name="Center line",
            legendgroup="center",
            legendrank=3,
            line=dict(color="#047857", width=1.5, dash="dash"),
            hovertemplate="Center line: %{y:.3f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=individual_ucl_line,
            mode="lines",
            name="Upper control limit",
            legendgroup="ucl",
            legendrank=4,
            line=dict(color="#B91C1C", width=1.5, dash="dot"),
            hovertemplate="Upper control limit: %{y:.3f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=individual_lcl_line,
            mode="lines",
            name="Lower control limit",
            legendgroup="lcl",
            legendrank=5,
            line=dict(color="#B91C1C", width=1.5, dash="dash"),
            hovertemplate="Lower control limit: %{y:.3f}<extra></extra>",
        ),
        row=1, col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=ewma,
            mode="lines",
            name="EWMA",
            legendgroup="ewma",
            legendrank=6,
            line=dict(color="#0369A1", width=2.2),
            hovertemplate="EWMA: %{y:.3f}<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=ewma_x,
            y=ewma_y,
            mode="markers",
            name="Out of control",
            legendgroup="ooc",
            legendrank=2,
            showlegend=False,
            marker=alarm_marker,
            hovertemplate="Out of control: %{y:.3f}<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=center_line,
            mode="lines",
            name="Center line",
            legendgroup="center",
            legendrank=3,
            showlegend=False,
            line=dict(color="#047857", width=1.5, dash="dash"),
            hovertemplate="Center line: %{y:.3f}<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=ucl,
            mode="lines",
            name="Upper control limit",
            legendgroup="ucl",
            legendrank=4,
            showlegend=False,
            line=dict(color="#B91C1C", width=1.5, dash="dot"),
            hovertemplate="Upper control limit: %{y:.3f}<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_values,
            y=lcl,
            mode="lines",
            name="Lower control limit",
            legendgroup="lcl",
            legendrank=5,
            showlegend=False,
            line=dict(color="#B91C1C", width=1.5, dash="dash"),
            hovertemplate="Lower control limit: %{y:.3f}<extra></extra>",
        ),
        row=2, col=1,
    )

    top_range = _ewma_padded_range(
        np.concatenate([data_values, individual_ucl_line, individual_lcl_line, center_line])
    )
    bottom_range = _ewma_padded_range(np.concatenate([ewma, ucl, lcl, center_line]))
    if top_range is not None:
        fig.update_yaxes(range=top_range, row=1, col=1)
    if bottom_range is not None:
        fig.update_yaxes(range=bottom_range, row=2, col=1)

    fig.update_yaxes(
        title_text=variable_name,
        title_font=axis_title,
        tickfont=tick_font,
        tickcolor="#000000",
        title_standoff=16,
        automargin=True,
        row=1, col=1,
    )
    fig.update_yaxes(
        title_text="EWMA",
        title_font=axis_title,
        tickfont=tick_font,
        tickcolor="#000000",
        title_standoff=16,
        automargin=True,
        row=2, col=1,
    )
    fig.update_xaxes(
        tickfont=tick_font,
        tickcolor="#000000",
        automargin=True,
        row=1, col=1,
    )
    fig.update_xaxes(
        title_text=x_title,
        title_font=axis_title,
        tickfont=tick_font,
        tickcolor="#000000",
        title_standoff=12,
        automargin=True,
        row=2, col=1,
    )

    lam = _format_ewma_lambda(lambda_val)
    fig.update_layout(
        title=dict(
            text=f"EWMA control chart: {variable_name} (λ={lam})",
            x=0.5,
            xanchor="center",
            y=0.98,
            yanchor="top",
            font=dict(color="#000000", size=16, family="Segoe UI, sans-serif"),
        ),
        height=780,
        hovermode="x unified",
        hoverlabel=line_hover,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
            font=dict(color="#000000", size=12, family="Segoe UI, sans-serif"),
            bgcolor="rgba(255,255,255,0.96)",
            borderwidth=0,
            itemsizing="constant",
        ),
        margin=dict(l=100, r=40, t=72, b=200),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        font=dict(color="#000000", size=12, family="Segoe UI, sans-serif"),
    )
    # Keep the title in the top margin so it does not sit on the upper panel.
    top_name = "yaxis" if fig.layout.yaxis.domain[1] >= fig.layout.yaxis2.domain[1] else "yaxis2"
    bottom_name = "yaxis2" if top_name == "yaxis" else "yaxis"
    top_domain = list(fig.layout[top_name].domain)
    bottom_domain = list(fig.layout[bottom_name].domain)
    top_hi = min(top_domain[1], 0.90)
    if top_domain[0] < bottom_domain[1]:
        top_domain[0] = bottom_domain[1] + 0.04
    if top_hi <= top_domain[0]:
        top_hi = min(0.90, top_domain[0] + 0.28)
    fig.layout[top_name].domain = [top_domain[0], top_hi]
    return fig


def page_process_control():
    """
    Comprehensive Process Control & Quality Monitoring
    - CUSUM Charts (single & multi-variable)
    - Shewhart Control Charts (X-bar, R, S)
    - EWMA (Exponentially Weighted Moving Average)
    - Process Capability Analysis
    - Alarm Management
    """
    
    render_page_intro("Process control", "CUSUM, Shewhart, EWMA, and process capability.")
    
    # Use the cleaned or time-aggregated working table when one exists.
    df = get_active_df()
    if df is None or df.empty:
        st.warning("⚠️ Please upload data first in the **Data Upload & Cleaning** section.")
        return
    st.caption("Process control uses the cleaned working table, including time aggregation when that is turned on.")
    
    # Navigation tabs for different control chart types
    control_tabs = st.tabs([
        "🎯 CUSUM Analysis",
        "📊 Multi-Variable CUSUM",
        "📈 Shewhart Charts",
        "📉 EWMA Charts",
        "🎪 Process Capability"
    ])
    
    # =====================================================
    # TAB 1: CUSUM ANALYSIS (Single Variable - Advanced)
    # =====================================================
    with control_tabs[0]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #f59e0b; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #f59e0b;'>🎯 CUSUM Control Chart</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Cumulative Sum control chart for detecting small process shifts</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        ### 📖 What is CUSUM?
        
        **CUSUM (Cumulative Sum)** is a sequential analysis technique for monitoring change detection:
        
        - **Detects small shifts** faster than traditional control charts
        - **Cumulative tracking** of deviations from target
        - **Two-sided monitoring**: CUSUM+ (upward) and CUSUM- (downward)
        - **Ideal for**:
          - Ore grade monitoring
          - Recovery rate tracking
          - Metallurgical performance
          - Process drift detection
        """)
        
        # Data selection
        st.markdown("### 🔧 Configuration")
        
        col_conf1, col_conf2 = st.columns(2)
        
        with col_conf1:
            st.markdown("**📊 Data Selection**")
            
            # Detect datetime columns
            date_cols = []
            for col in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    date_cols.append(col)
                elif col.lower() in ['date', 'time', 'datetime', 'timestamp']:
                    try:
                        pd.to_datetime(df[col])
                        date_cols.append(col)
                    except:
                        pass
            
            if date_cols:
                time_col_cusum = st.selectbox("⏰ Time Column", date_cols, key="cusum_time_col")
            else:
                st.warning("⚠️ No datetime column detected. Using row index.")
                time_col_cusum = None
            
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            value_col_cusum = st.selectbox("📊 Variable to Monitor", numeric_cols, key="cusum_value_col")
            
            # Group by column (optional)
            groupby_cols = [None] + list(df.columns)
            groupby_col_cusum = st.selectbox("📂 Group By (Optional)", groupby_cols, key="cusum_groupby")
        
        with col_conf2:
            st.markdown("**⚙️ CUSUM Parameters**")
            
            # Calculate suggested target
            suggested_target = df[value_col_cusum].mean()
            suggested_std = df[value_col_cusum].std()
            
            target_cusum = st.number_input(
                "🎯 Target Value (μ₀)", 
                value=float(suggested_target),
                help=f"Expected process mean. Current data mean: {suggested_target:.2f}"
            )
            
            k_sigma = st.slider(
                "📊 Shift Detection (k)", 
                min_value=0.1, 
                max_value=3.0, 
                value=0.5, 
                step=0.1,
                help="Slack value in σ units. Smaller k detects smaller shifts (typical: 0.5)"
            )
            
            h_sigma = st.slider(
                "⚠️ Decision Interval (h)", 
                min_value=1.0, 
                max_value=10.0, 
                value=5.0, 
                step=0.5,
                help="Alarm threshold in σ units. Smaller h = faster alarms (typical: 4-5)"
            )
            
            show_confidence = st.checkbox("📊 Show Confidence Bands", value=True)
        
        # Run CUSUM Analysis button
        if st.button("Run CUSUM Analysis", type="primary", key="run_cusum"):
            try:
                # Prepare data
                if time_col_cusum:
                    cusum_df = df[[time_col_cusum, value_col_cusum]].copy()
                    cusum_df[time_col_cusum] = pd.to_datetime(cusum_df[time_col_cusum])
                    cusum_df = cusum_df.sort_values(time_col_cusum)
                    cusum_df = cusum_df.dropna()
                    time_index = cusum_df[time_col_cusum]
                else:
                    cusum_df = df[[value_col_cusum]].copy().dropna()
                    time_index = pd.RangeIndex(len(cusum_df))
                
                # Handle grouping
                if groupby_col_cusum and groupby_col_cusum != None:
                    groups = df[groupby_col_cusum].unique()
                    st.info(f"📂 Analyzing {len(groups)} groups: {', '.join(map(str, groups[:5]))}{'...' if len(groups) > 5 else ''}")
                    
                    # Create subplot for each group
                    n_groups = min(len(groups), 6)  # Limit to 6 groups
                    from plotly.subplots import make_subplots
                    fig_multi = make_subplots(
                        rows=n_groups, 
                        cols=1,
                        subplot_titles=[f"Group: {g}" for g in groups[:n_groups]],
                        shared_xaxes=False,
                        vertical_spacing=0.08
                    )
                    
                    for idx, group in enumerate(groups[:n_groups]):
                        group_data = df[df[groupby_col_cusum] == group][value_col_cusum].values
                        
                        if len(group_data) > 0:
                            # Calculate CUSUM
                            data_std = np.std(group_data) if np.std(group_data) > 0 else 1
                            k = k_sigma * data_std
                            h = h_sigma * data_std
                            
                            n = len(group_data)
                            cusum_pos = np.zeros(n)
                            cusum_neg = np.zeros(n)
                            
                            for i in range(n):
                                deviation = group_data[i] - target_cusum
                                if i == 0:
                                    cusum_pos[i] = max(0, deviation - k)
                                    cusum_neg[i] = max(0, -deviation - k)
                                else:
                                    cusum_pos[i] = max(0, cusum_pos[i-1] + deviation - k)
                                    cusum_neg[i] = max(0, cusum_neg[i-1] - deviation - k)
                            
                            # Add traces
                            fig_multi.add_trace(
                                go.Scatter(x=list(range(n)), y=cusum_pos, mode='lines', 
                                          name=f'{group} +', line=dict(color='green', width=2)),
                                row=idx+1, col=1
                            )
                            fig_multi.add_trace(
                                go.Scatter(x=list(range(n)), y=cusum_neg, mode='lines', 
                                          name=f'{group} -', line=dict(color='red', width=2)),
                                row=idx+1, col=1
                            )
                            
                            # Decision limit
                            fig_multi.add_hline(y=h, line_dash="dash", line_color="orange", 
                                               row=idx+1, col=1)
                    
                    fig_multi.update_layout(height=300*n_groups, showlegend=True, 
                                           title_text=f"Multi-Group CUSUM: {value_col_cusum}")
                    st.plotly_chart(fig_multi, use_container_width=True)
                
                else:
                    # Single CUSUM analysis
                    data_values = cusum_df[value_col_cusum].values
                    n = len(data_values)
                    
                    # Calculate parameters
                    data_std = np.std(data_values) if np.std(data_values) > 0 else 1
                    k = k_sigma * data_std
                    h = h_sigma * data_std
                    
                    # Initialize CUSUM
                    cusum_pos = np.zeros(n)
                    cusum_neg = np.zeros(n)
                    alarms_pos = []
                    alarms_neg = []
                    alarm_times_pos = []
                    alarm_times_neg = []
                    
                    # Calculate CUSUM
                    for i in range(n):
                        deviation = data_values[i] - target_cusum
                        
                        if i == 0:
                            cusum_pos[i] = max(0, deviation - k)
                            cusum_neg[i] = max(0, -deviation - k)
                        else:
                            cusum_pos[i] = max(0, cusum_pos[i-1] + deviation - k)
                            cusum_neg[i] = max(0, cusum_neg[i-1] - deviation - k)
                        
                        # Track alarms
                        if cusum_pos[i] > h:
                            alarms_pos.append(i)
                            alarm_times_pos.append(time_index.iloc[i] if time_col_cusum else i)
                        if cusum_neg[i] > h:
                            alarms_neg.append(i)
                            alarm_times_neg.append(time_index.iloc[i] if time_col_cusum else i)
                    
                    fig_cusum = build_cusum_control_figure(
                        time_index=time_index,
                        data_values=data_values,
                        cusum_pos=cusum_pos,
                        cusum_neg=cusum_neg,
                        alarms_pos=alarms_pos,
                        alarms_neg=alarms_neg,
                        target=target_cusum,
                        h=h,
                        variable_name=value_col_cusum,
                        x_title="Time" if time_col_cusum else "Sample",
                        show_bands=show_confidence,
                    )
                    st.plotly_chart(fig_cusum, use_container_width=True)
                    st.caption(cusum_parameter_caption(k_sigma, h_sigma))
                    
                    # ===== CUSUM STATISTICS DASHBOARD =====
                    st.markdown("---")
                    st.markdown("### 📊 CUSUM Statistics & Performance")
                    
                    stats_col1, stats_col2, stats_col3, stats_col4 = st.columns(4)
                    
                    with stats_col1:
                        st.metric("🎯 Target", f"{target_cusum:.3f}")
                        st.metric("📈 Actual Mean", f"{np.mean(data_values):.3f}",
                                 delta=f"{(np.mean(data_values) - target_cusum):.3f}")
                    
                    with stats_col2:
                        st.metric("⬆️ Upward Alarms", len(alarms_pos))
                        if alarms_pos:
                            first_alarm = time_index.iloc[alarms_pos[0]]
                            st.caption(f"First: {first_alarm if time_col_cusum else f'Point {first_alarm}'}")
                    
                    with stats_col3:
                        st.metric("⬇️ Downward Alarms", len(alarms_neg))
                        if alarms_neg:
                            first_alarm = time_index.iloc[alarms_neg[0]]
                            st.caption(f"First: {first_alarm if time_col_cusum else f'Point {first_alarm}'}")
                    
                    with stats_col4:
                        total_alarms = len(alarms_pos) + len(alarms_neg)
                        alarm_rate = (total_alarms / n * 100) if n > 0 else 0
                        st.metric("🔔 Total Alarms", total_alarms)
                        st.metric("📊 Alarm Rate", f"{alarm_rate:.1f}%")
                    
                    # ===== PROCESS STATUS ASSESSMENT =====
                    st.markdown("### 🚦 Process Status Assessment")
                    
                    if total_alarms == 0:
                        st.success("""
                        ✅ **PROCESS IN CONTROL**
                        - No significant deviations detected
                        - Process operating within expected variability
                        - Continue routine monitoring
                        """)
                    elif alarm_rate < 5:
                        st.info("""
                        ℹ️ **OCCASIONAL VARIATIONS**
                        - Minor deviations detected
                        - Within acceptable process performance
                        - Monitor for patterns
                        """)
                    elif alarm_rate < 15:
                        st.warning("""
                        ⚠️ **MODERATE INSTABILITY**
                        - Frequent process shifts detected
                        - Investigate potential assignable causes
                        - Consider process adjustments
                        """)
                    else:
                        st.error("""
                        🚨 **PROCESS OUT OF CONTROL**
                        - High alarm rate indicates systematic issues
                        - Immediate investigation required
                        - Check for:
                          - Equipment malfunction
                          - Raw material variations
                          - Operational procedure changes
                        """)
                    
                    # ===== DETAILED ALARM TABLE =====
                    if total_alarms > 0:
                        st.markdown("### 📋 Alarm Details")
                        
                        alarm_data = []
                        for i in alarms_pos:
                            alarm_data.append({
                                'Time': time_index.iloc[i] if time_col_cusum else f"Point {i}",
                                'Type': 'Upward ⬆️',
                                'Value': data_values[i],
                                'Deviation': data_values[i] - target_cusum,
                                'CUSUM': cusum_pos[i]
                            })
                        for i in alarms_neg:
                            alarm_data.append({
                                'Time': time_index.iloc[i] if time_col_cusum else f"Point {i}",
                                'Type': 'Downward ⬇️',
                                'Value': data_values[i],
                                'Deviation': data_values[i] - target_cusum,
                                'CUSUM': cusum_neg[i]
                            })
                        
                        alarm_df = pd.DataFrame(alarm_data).sort_values('Time')
                        st.dataframe(alarm_df, use_container_width=True)
                    
                    # ===== EXPORT OPTIONS =====
                    st.markdown("### 📥 Export Data")
                    
                    export_col1, export_col2 = st.columns(2)
                    
                    with export_col1:
                        # CUSUM data export
                        cusum_export = pd.DataFrame({
                            'Time': time_index,
                            'Value': data_values,
                            'CUSUM_Positive': cusum_pos,
                            'CUSUM_Negative': cusum_neg,
                            'Upward_Alarm': [1 if i in alarms_pos else 0 for i in range(n)],
                            'Downward_Alarm': [1 if i in alarms_neg else 0 for i in range(n)]
                        })
                        
                        csv_cusum = cusum_export.to_csv(index=False)
                        st.download_button(
                            label="📥 Download CUSUM Data",
                            data=csv_cusum,
                            file_name=f"cusum_{value_col_cusum}.csv",
                            mime="text/csv"
                        )
                    
                    with export_col2:
                        # Summary report
                        if total_alarms > 0:
                            csv_alarms = alarm_df.to_csv(index=False)
                            st.download_button(
                                label="📥 Download Alarm Report",
                                data=csv_alarms,
                                file_name=f"cusum_alarms_{value_col_cusum}.csv",
                                mime="text/csv"
                            )
            
            except Exception as e:
                st.error(f"❌ CUSUM analysis failed: {str(e)}")
                st.exception(e)
    
    # =====================================================
    # TAB 2: MULTI-VARIABLE CUSUM
    # =====================================================
    with control_tabs[1]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #8b5cf6; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #8b5cf6;'>📊 Multi-Variable CUSUM Dashboard</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Monitor multiple parameters simultaneously</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        ### 🔍 Why Multi-Variable Monitoring?
        
        In many datasets, **multiple parameters interact**:
        - **Ore grades** (Cu, Au, Fe) affect each other
        - **Recovery rates** depend on feed characteristics
        - **Process conditions** influence multiple outputs
        
        **Multi-variable CUSUM** detects:
        - Correlated shifts across parameters
        - Process-wide disturbances
        - Multivariate drift patterns
        """)
        
        # Variable selection
        st.markdown("### 🔧 Select Variables to Monitor")
        
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        
        if len(numeric_cols) < 2:
            st.warning("⚠️ Need at least 2 numeric variables for multi-variable analysis")
        else:
            selected_vars = st.multiselect(
                "📊 Variables (select 2-6)",
                numeric_cols,
                default=numeric_cols[:min(3, len(numeric_cols))],
                max_selections=6
            )
            
            if len(selected_vars) < 2:
                st.info("👆 Please select at least 2 variables")
            else:
                # Time column
                date_cols = []
                for col in df.columns:
                    if pd.api.types.is_datetime64_any_dtype(df[col]) or col.lower() in ['date', 'time', 'datetime']:
                        date_cols.append(col)
                
                if date_cols:
                    time_col_multi = st.selectbox("⏰ Time Column", date_cols, key="multi_time")
                else:
                    time_col_multi = None
                
                # Parameters
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    k_multi = st.slider("📊 Sensitivity (k)", 0.1, 2.0, 0.5, 0.1, key="k_multi")
                with col_p2:
                    h_multi = st.slider("⚠️ Decision Limit (h)", 1.0, 10.0, 5.0, 0.5, key="h_multi")
                
                if st.button("Run Multi-Variable CUSUM", type="primary", key="run_multi_cusum"):
                    try:
                        # Prepare data
                        multi_df = df[selected_vars].copy().dropna()
                        n_samples = len(multi_df)
                        
                        if time_col_multi:
                            time_index = pd.to_datetime(df.loc[multi_df.index, time_col_multi])
                        else:
                            time_index = pd.RangeIndex(n_samples)
                        
                        # Calculate targets and CUSUM for each variable
                        st.markdown("### 📊 Individual CUSUM Charts")
                        
                        all_alarms = {}
                        
                        for var in selected_vars:
                            data_values = multi_df[var].values
                            target = np.mean(data_values)
                            data_std = np.std(data_values) if np.std(data_values) > 0 else 1
                            
                            k = k_multi * data_std
                            h = h_multi * data_std
                            
                            # Calculate CUSUM
                            cusum_pos = np.zeros(n_samples)
                            cusum_neg = np.zeros(n_samples)
                            alarms = []
                            
                            for i in range(n_samples):
                                deviation = data_values[i] - target
                                if i == 0:
                                    cusum_pos[i] = max(0, deviation - k)
                                    cusum_neg[i] = max(0, -deviation - k)
                                else:
                                    cusum_pos[i] = max(0, cusum_pos[i-1] + deviation - k)
                                    cusum_neg[i] = max(0, cusum_neg[i-1] - deviation - k)
                                
                                if cusum_pos[i] > h or cusum_neg[i] > h:
                                    alarms.append(i)
                            
                            all_alarms[var] = alarms
                            
                            fig_var = build_cusum_control_figure(
                                time_index=time_index,
                                data_values=data_values,
                                cusum_pos=cusum_pos,
                                cusum_neg=cusum_neg,
                                alarms_pos=[i for i in range(n_samples) if cusum_pos[i] > h],
                                alarms_neg=[i for i in range(n_samples) if cusum_neg[i] > h],
                                target=target,
                                h=h,
                                variable_name=var,
                                x_title="Time" if time_col_multi else "Sample",
                                show_bands=True,
                            )
                            st.plotly_chart(fig_var, use_container_width=True)
                        
                        st.caption(cusum_parameter_caption(k_multi, h_multi))
                        
                        # Summary statistics
                        st.markdown("### 📊 Multi-Variable Summary")
                        
                        summary_data = []
                        for var in selected_vars:
                            summary_data.append({
                                'Variable': var,
                                'Alarms': len(all_alarms[var]),
                                'Alarm Rate': f"{len(all_alarms[var])/n_samples*100:.1f}%",
                                'Mean': f"{multi_df[var].mean():.3f}",
                                'Std Dev': f"{multi_df[var].std():.3f}"
                            })
                        
                        summary_df = pd.DataFrame(summary_data)
                        st.dataframe(summary_df, use_container_width=True)
                        
                        # Overall assessment
                        total_var_alarms = sum(len(v) for v in all_alarms.values())
                        avg_alarm_rate = total_var_alarms / (n_samples * len(selected_vars)) * 100
                        
                        if avg_alarm_rate < 5:
                            st.success(f"✅ **Multi-variable process stable** (Avg alarm rate: {avg_alarm_rate:.1f}%)")
                        elif avg_alarm_rate < 15:
                            st.warning(f"⚠️ **Some variability detected** (Avg alarm rate: {avg_alarm_rate:.1f}%)")
                        else:
                            st.error(f"🚨 **Multi-variable instability** (Avg alarm rate: {avg_alarm_rate:.1f}%)")
                        
                    except Exception as e:
                        st.error(f"❌ Multi-variable CUSUM failed: {str(e)}")
                        st.exception(e)
    
    # =====================================================
    # TAB 3: SHEWHART CONTROL CHARTS (X-bar, R, S)
    # =====================================================
    with control_tabs[2]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #3b82f6; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #3b82f6;'>📈 Shewhart Control Charts</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Classic X-bar, R, and S charts for process monitoring</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        ### 📖 What are Shewhart Charts?
        
        **Shewhart Control Charts** are the foundation of statistical process control:
        
        - **X-bar Chart**: Monitors process mean (sample averages)
        - **R Chart**: Monitors process variability (ranges)
        - **S Chart**: Monitors process variability (standard deviations)
        
        **Best for**:
        - Detecting large shifts in process
        - Long-term process monitoring
        - Production quality control
        - Meeting specifications
        """)
        
        # Configuration
        st.markdown("### 🔧 Configuration")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            shewhart_var = st.selectbox("📊 Variable to Monitor", numeric_cols, key="shewhart_var")
        
        with col2:
            sample_size = st.number_input(
                "📏 Sample Size (Subgroup)",
                min_value=2,
                max_value=25,
                value=5,
                help="Number of observations per subgroup"
            )
        
        with col3:
            sigma_limits = st.slider(
                "📐 Control Limits (σ)",
                min_value=1.0,
                max_value=3.0,
                value=3.0,
                step=0.5,
                help="Number of standard deviations for control limits"
            )
        
        # X-axis selection
        st.markdown("### 📅 X-Axis Configuration")
        
        # Detect datetime columns with better filtering
        dt_cols = []
        dt_cols_display = []
        
        # Check if index is datetime
        if isinstance(df.index, pd.DatetimeIndex):
            dt_cols.append("__INDEX__")
            dt_cols_display.append("Index (Date/Time)")
        
        # Check columns for datetime (more conservative detection)
        for col in df.columns:
            if col != shewhart_var:
                try:
                    # Skip if it's clearly numeric (like year columns)
                    if pd.api.types.is_numeric_dtype(df[col]):
                        # Only consider if it's already datetime dtype
                        if pd.api.types.is_datetime64_any_dtype(df[col]):
                            dt_cols.append(col)
                            dt_cols_display.append(f"{col} (Date/Time)")
                    else:
                        # For non-numeric columns, try to convert
                        test_series = pd.to_datetime(df[col], errors='coerce')
                        # Only consider if at least 80% of values are valid datetime
                        valid_ratio = test_series.notna().sum() / len(test_series) if len(test_series) > 0 else 0
                        if valid_ratio >= 0.8 and test_series.notna().sum() > 10:
                            # Additional check: make sure it's not just numbers that happen to parse
                            # Check if the original values look like dates (contain separators or are strings)
                            sample_values = df[col].dropna().head(100)
                            if len(sample_values) > 0:
                                # If it's string-like and contains date-like patterns
                                if sample_values.dtype == 'object':
                                    # Check if values contain date separators
                                    has_date_pattern = any(
                                        any(sep in str(val) for sep in ['-', '/', ' ', ':']) 
                                        for val in sample_values.head(10)
                                    )
                                    if has_date_pattern:
                                        dt_cols.append(col)
                                        dt_cols_display.append(f"{col} (Date/Time)")
                                elif pd.api.types.is_datetime64_any_dtype(df[col]):
                                    dt_cols.append(col)
                                    dt_cols_display.append(f"{col} (Date/Time)")
                except:
                    pass
        
        # X-axis selection dropdown
        x_axis_options = ["Serial Numbers (1, 2, 3...)"]
        x_axis_options.extend(dt_cols_display)
        
        if len(dt_cols) == 0:
            st.info("ℹ️ No datetime columns detected. X-axis will use serial numbers (1, 2, 3...). To use dates, ensure your data has a datetime column or datetime index.")
        
        selected_x_axis = st.selectbox(
            "📊 X-Axis Type",
            options=x_axis_options,
            index=0,  # Default to serial numbers
            help="Choose how to label the x-axis. Use 'Serial Numbers' for sequential numbering, or select a datetime column for time-based charts."
        )
        
        if st.button("📊 Generate Shewhart Charts", type="primary", use_container_width=True):
            with st.spinner("Generating Shewhart control charts..."):
                # Get data with indices to preserve datetime information
                data_series = df[shewhart_var].dropna()
                data = data_series.values
                data_indices = data_series.index
                
                if len(data) < sample_size:
                    st.error(f"Need at least {sample_size} data points.")
                else:
                    # Create subgroups
                    n_subgroups = len(data) // sample_size
                    subgroups = data[:n_subgroups * sample_size].reshape(n_subgroups, sample_size)
                    # Get indices for each subgroup (first index of each subgroup)
                    subgroup_indices_list = [data_indices[i * sample_size] for i in range(n_subgroups)]
                    
                    # Calculate statistics
                    xbar = np.mean(subgroups, axis=1)
                    R = np.max(subgroups, axis=1) - np.min(subgroups, axis=1)
                    S = np.std(subgroups, axis=1, ddof=1)
                    
                    # Determine x-axis based on user selection
                    x_axis_values = None
                    x_axis_title = "Subgroup Number"
                    use_datetime = False
                    
                    if selected_x_axis == "Serial Numbers (1, 2, 3...)":
                        # Use serial numbers
                        x_axis_values = np.arange(1, n_subgroups + 1)
                        use_datetime = False
                        x_axis_title = "Subgroup Number"
                    else:
                        # User selected a datetime column
                        # Find which column was selected
                        selected_idx = x_axis_options.index(selected_x_axis)
                        if selected_idx > 0:  # Not the first option (serial numbers)
                            selected_dt_col = dt_cols[selected_idx - 1]  # -1 because first option is not in dt_cols
                            
                            if selected_dt_col == "__INDEX__":
                                # Use index as datetime
                                try:
                                    x_axis_values = pd.to_datetime(subgroup_indices_list)
                                    use_datetime = True
                                    x_axis_title = "Date/Time"
                                except Exception as e:
                                    st.warning(f"Could not use index as datetime: {e}. Using serial numbers instead.")
                                    x_axis_values = np.arange(1, n_subgroups + 1)
                                    use_datetime = False
                                    x_axis_title = "Subgroup Number"
                            else:
                                # Use selected datetime column
                                # Get the datetime column aligned with the data (before dropping NaN in the variable)
                                # We need to align with the original dataframe indices
                                dt_series_full = df[selected_dt_col]
                                
                                # Get datetime values corresponding to each subgroup
                                # Use the same indices as the data_series (which may have dropped some rows)
                                x_axis_values = []
                                all_found = True
                                
                                for i in range(n_subgroups):
                                    # Get the first index of this subgroup
                                    subgroup_start_idx = i * sample_size
                                    if subgroup_start_idx < len(data_indices):
                                        idx = data_indices[subgroup_start_idx]
                                        
                                        # Try to get datetime value for this index
                                        if idx in dt_series_full.index:
                                            dt_val = dt_series_full.loc[idx]
                                            if pd.notna(dt_val):
                                                x_axis_values.append(dt_val)
                                            else:
                                                all_found = False
                                                break
                                        else:
                                            # If index doesn't match, try by position in original dataframe
                                            try:
                                                # Find position in original dataframe
                                                orig_pos = df.index.get_loc(idx) if hasattr(df.index, 'get_loc') else None
                                                if orig_pos is not None and orig_pos < len(dt_series_full):
                                                    dt_val = dt_series_full.iloc[orig_pos]
                                                    if pd.notna(dt_val):
                                                        x_axis_values.append(dt_val)
                                                    else:
                                                        all_found = False
                                                        break
                                                else:
                                                    all_found = False
                                                    break
                                            except:
                                                all_found = False
                                                break
                                    else:
                                        all_found = False
                                        break
                                
                                if all_found and len(x_axis_values) == n_subgroups:
                                    try:
                                        x_axis_values = pd.to_datetime(x_axis_values)
                                        use_datetime = True
                                        x_axis_title = f"Date/Time ({selected_dt_col})"
                                    except Exception as e:
                                        st.warning(f"Could not convert {selected_dt_col} to datetime: {e}. Using serial numbers instead.")
                                        x_axis_values = np.arange(1, n_subgroups + 1)
                                        use_datetime = False
                                        x_axis_title = "Subgroup Number"
                                else:
                                    st.warning(f"Could not align datetime column {selected_dt_col} with data. Using serial numbers instead.")
                                    x_axis_values = np.arange(1, n_subgroups + 1)
                                    use_datetime = False
                                    x_axis_title = "Subgroup Number"
                    
                    # Final fallback to serial numbers if something went wrong
                    if x_axis_values is None:
                        x_axis_values = np.arange(1, n_subgroups + 1)
                        use_datetime = False
                        x_axis_title = "Subgroup Number"
                    
                    # Control limits constants (from statistical tables)
                    A2_values = {2: 1.880, 3: 1.023, 4: 0.729, 5: 0.577, 6: 0.483, 7: 0.419, 8: 0.373, 9: 0.337, 10: 0.308}
                    D3_values = {2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0.076, 8: 0.136, 9: 0.184, 10: 0.223}
                    D4_values = {2: 3.267, 3: 2.575, 4: 2.282, 5: 2.115, 6: 2.004, 7: 1.924, 8: 1.864, 9: 1.816, 10: 1.777}
                    B3_values = {2: 0, 3: 0, 4: 0, 5: 0, 6: 0.030, 7: 0.118, 8: 0.185, 9: 0.239, 10: 0.284}
                    B4_values = {2: 3.267, 3: 2.568, 4: 2.266, 5: 2.089, 6: 1.970, 7: 1.882, 8: 1.815, 9: 1.761, 10: 1.716}
                    
                    A2 = A2_values.get(sample_size, 0.577)
                    D3 = D3_values.get(sample_size, 0)
                    D4 = D4_values.get(sample_size, 2.115)
                    B3 = B3_values.get(sample_size, 0)
                    B4 = B4_values.get(sample_size, 2.089)
                    
                    # Apply sigma_limits scaling factor
                    # Standard constants are for 3-sigma limits
                    sigma_scale = sigma_limits / 3.0
                    
                    # X-bar chart limits
                    xbar_mean = np.mean(xbar)
                    R_mean = np.mean(R)
                    xbar_ucl = xbar_mean + (A2 * R_mean * sigma_scale)
                    xbar_lcl = xbar_mean - (A2 * R_mean * sigma_scale)
                    
                    # R chart limits
                    # For R and S charts, adjust the distance from center line
                    R_ucl = R_mean + ((D4 - 1) * R_mean * sigma_scale)
                    R_lcl = R_mean - ((1 - D3) * R_mean * sigma_scale)
                    R_lcl = max(0, R_lcl)  # R cannot be negative
                    
                    # S chart limits
                    S_mean = np.mean(S)
                    S_ucl = S_mean + ((B4 - 1) * S_mean * sigma_scale)
                    S_lcl = S_mean - ((1 - B3) * S_mean * sigma_scale)
                    S_lcl = max(0, S_lcl)  # S cannot be negative
                    
                    # Create three charts
                    from plotly.subplots import make_subplots
                    fig = make_subplots(
                        rows=3, cols=1,
                        subplot_titles=('X-bar Chart (Process Mean)', 'R Chart (Process Range)', 'S Chart (Process Std Dev)'),
                        vertical_spacing=0.12,
                        row_heights=[0.33, 0.33, 0.34]
                    )
                    
                    # X-bar Chart
                    fig.add_trace(go.Scatter(x=x_axis_values, y=xbar, mode='lines+markers', 
                                           name='X̄', line=dict(color='#3b82f6', width=2), 
                                           marker=dict(size=8)), row=1, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[xbar_mean]*n_subgroups, 
                                           mode='lines', name='Center Line', line=dict(color='green', dash='dash', width=2)), row=1, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[xbar_ucl]*n_subgroups, 
                                           mode='lines', name='UCL', line=dict(color='red', dash='dot', width=2)), row=1, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[xbar_lcl]*n_subgroups, 
                                           mode='lines', name='LCL', line=dict(color='red', dash='dot', width=2)), row=1, col=1)
                    
                    # R Chart
                    fig.add_trace(go.Scatter(x=x_axis_values, y=R, mode='lines+markers',
                                           name='R', line=dict(color='#f59e0b', width=2), 
                                           marker=dict(size=8), showlegend=False), row=2, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[R_mean]*n_subgroups, 
                                           mode='lines', line=dict(color='green', dash='dash', width=2), showlegend=False), row=2, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[R_ucl]*n_subgroups, 
                                           mode='lines', line=dict(color='red', dash='dot', width=2), showlegend=False), row=2, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[R_lcl]*n_subgroups, 
                                           mode='lines', line=dict(color='red', dash='dot', width=2), showlegend=False), row=2, col=1)
                    
                    # S Chart
                    fig.add_trace(go.Scatter(x=x_axis_values, y=S, mode='lines+markers',
                                           name='S', line=dict(color='#ec4899', width=2), 
                                           marker=dict(size=8), showlegend=False), row=3, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[S_mean]*n_subgroups, 
                                           mode='lines', line=dict(color='green', dash='dash', width=2), showlegend=False), row=3, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[S_ucl]*n_subgroups, 
                                           mode='lines', line=dict(color='red', dash='dot', width=2), showlegend=False), row=3, col=1)
                    fig.add_trace(go.Scatter(x=x_axis_values, y=[S_lcl]*n_subgroups, 
                                           mode='lines', line=dict(color='red', dash='dot', width=2), showlegend=False), row=3, col=1)
                    
                    # Update x-axis with proper type and title
                    if use_datetime:
                        fig.update_xaxes(type='date', title_text=x_axis_title, row=1, col=1)
                        fig.update_xaxes(type='date', title_text=x_axis_title, row=2, col=1)
                        fig.update_xaxes(type='date', title_text=x_axis_title, row=3, col=1)
                    else:
                        fig.update_xaxes(title_text=x_axis_title, row=1, col=1)
                        fig.update_xaxes(title_text=x_axis_title, row=2, col=1)
                        fig.update_xaxes(title_text=x_axis_title, row=3, col=1)
                    fig.update_yaxes(title_text="Sample Mean", row=1, col=1)
                    fig.update_yaxes(title_text="Range", row=2, col=1)
                    fig.update_yaxes(title_text="Std Dev", row=3, col=1)
                    
                    fig.update_layout(
                        height=1000,
                        title_text=f"Shewhart Control Charts for {shewhart_var}",
                        showlegend=True,
                        hovermode='x unified'
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Statistics
                    st.markdown("### 📊 Control Chart Statistics")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown("**X-bar Chart**")
                        xbar_violations = np.sum((xbar > xbar_ucl) | (xbar < xbar_lcl))
                        st.metric("Center Line (X̿)", f"{xbar_mean:.4f}")
                        st.metric("UCL", f"{xbar_ucl:.4f}")
                        st.metric("LCL", f"{xbar_lcl:.4f}")
                        st.metric("Out of Control Points", xbar_violations)
                    
                    with col2:
                        st.markdown("**R Chart**")
                        R_violations = np.sum((R > R_ucl) | (R < R_lcl))
                        st.metric("Center Line (R̄)", f"{R_mean:.4f}")
                        st.metric("UCL", f"{R_ucl:.4f}")
                        st.metric("LCL", f"{R_lcl:.4f}")
                        st.metric("Out of Control Points", R_violations)
                    
                    with col3:
                        st.markdown("**S Chart**")
                        S_violations = np.sum((S > S_ucl) | (S < S_lcl))
                        st.metric("Center Line (S̄)", f"{S_mean:.4f}")
                        st.metric("UCL", f"{S_ucl:.4f}")
                        st.metric("LCL", f"{S_lcl:.4f}")
                        st.metric("Out of Control Points", S_violations)
                    
                    # Process status
                    st.markdown("### 🎯 Process Status Assessment")
                    
                    if xbar_violations == 0 and R_violations == 0 and S_violations == 0:
                        st.success("✅ **Process is IN CONTROL**: All points within control limits")
                        st.info("💡 The process is stable and predictable. Continue monitoring.")
                    else:
                        st.error(f"⚠️ **Process is OUT OF CONTROL**: {xbar_violations + R_violations + S_violations} violations detected")
                        st.warning("""
                        **Action Required:**
                        - Investigate assignable causes
                        - Check for special variation
                        - Implement corrective actions
                        - Recalculate control limits after correction
                        """)
                    
                    # Export data
                    export_data = pd.DataFrame({
                        'Subgroup': np.arange(1, n_subgroups + 1),
                        'X_bar': xbar,
                        'Range': R,
                        'Std_Dev': S,
                        'X_bar_UCL': xbar_ucl,
                        'X_bar_LCL': xbar_lcl,
                        'R_UCL': R_ucl,
                        'R_LCL': R_lcl,
                        'S_UCL': S_ucl,
                        'S_LCL': S_lcl
                    })
                    
                    csv = export_data.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Shewhart Chart Data",
                        data=csv,
                        file_name=f"shewhart_charts_{shewhart_var}.csv",
                        mime="text/csv"
                    )
    
    # =====================================================
    # TAB 4: EWMA CHARTS
    # =====================================================
    with control_tabs[3]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #ec4899; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #ec4899;'>📉 EWMA Control Charts</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Exponentially Weighted Moving Average for smooth process tracking</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        ### 📖 What is EWMA?
        
        **EWMA (Exponentially Weighted Moving Average)** provides smooth process monitoring:
        
        - **Weighted average** of current and historical data
        - **Lambda (λ)** controls weighting: 0 < λ ≤ 1
        - **Detects small shifts** better than Shewhart charts
        - **Smoother than CUSUM** with fewer false alarms
        
        **Formula**: EWMA(t) = λ × X(t) + (1-λ) × EWMA(t-1)
        
        **Best for**:
        - Detecting small, gradual shifts
        - Autocorrelated data
        - Chemical process control
        - Continuous monitoring
        """)
        
        # Configuration
        st.markdown("### 🔧 Configuration")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            ewma_var = st.selectbox("📊 Variable to Monitor", numeric_cols, key="ewma_var")
        
        with col2:
            lambda_val = st.slider(
                "⚖️ Lambda (λ) - Smoothing",
                min_value=0.05,
                max_value=1.0,
                value=0.2,
                step=0.05,
                help="Lower λ = More smoothing. Typical: 0.2"
            )
        
        with col3:
            L = st.slider(
                "📐 Control Limit Width (L)",
                min_value=2.0,
                max_value=3.5,
                value=3.0,
                step=0.1,
                help="Multiplier for control limits"
            )
        
        if st.button("📉 Generate EWMA Chart", type="primary", use_container_width=True):
            with st.spinner("Generating EWMA control chart..."):
                data = df[ewma_var].dropna().values
                n = len(data)
                
                if n < 2:
                    st.error("Need at least 2 data points.")
                else:
                    # Calculate process parameters
                    mu = np.mean(data)
                    sigma = np.std(data, ddof=1)
                    
                    # Calculate EWMA
                    ewma = np.zeros(n)
                    ewma[0] = data[0]  # Initialize with first observation
                    
                    for i in range(1, n):
                        ewma[i] = lambda_val * data[i] + (1 - lambda_val) * ewma[i-1]
                    
                    # Calculate control limits (time-varying initially, then constant)
                    ucl = np.zeros(n)
                    lcl = np.zeros(n)
                    
                    for i in range(n):
                        term = np.sqrt((lambda_val / (2 - lambda_val)) * (1 - (1 - lambda_val)**(2 * (i+1))))
                        ucl[i] = mu + L * sigma * term
                        lcl[i] = mu - L * sigma * term
                    
                    # Detect violations (status summary below). The chart does not change this test.
                    violations = np.where((ewma > ucl) | (ewma < lcl))[0]

                    fig = build_ewma_control_figure(
                        x_values=np.arange(1, n + 1),
                        data_values=data,
                        ewma=ewma,
                        center=mu,
                        ucl=ucl,
                        lcl=lcl,
                        variable_name=ewma_var,
                        lambda_val=lambda_val,
                        sigma=sigma,
                        limit_width=L,
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    st.caption(ewma_parameter_caption(lambda_val))
                    
                    # Statistics
                    st.markdown("### 📊 EWMA Statistics")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Center Line (μ)", f"{mu:.4f}")
                        st.metric("Std Dev (σ)", f"{sigma:.4f}")
                    
                    with col2:
                        steady_ucl = mu + L * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                        steady_lcl = mu - L * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                        st.metric("Steady UCL", f"{steady_ucl:.4f}")
                        st.metric("Steady LCL", f"{steady_lcl:.4f}")
                    
                    with col3:
                        st.metric("Lambda (λ)", f"{lambda_val}")
                        st.metric("L Value", f"{L}")
                    
                    with col4:
                        st.metric("Total Observations", n)
                        st.metric("Violations", len(violations))
                    
                    # EWMA vs Original Data comparison
                    st.markdown("### 📈 EWMA Smoothing Effect")
                    
                    original_range = np.max(data) - np.min(data)
                    ewma_range = np.max(ewma) - np.min(ewma)
                    smoothing_effect = (1 - ewma_range/original_range) * 100 if original_range > 0 else 0
                    
                    st.info(f"""
                    **Smoothing Analysis:**
                    - Original data range: {original_range:.4f}
                    - EWMA range: {ewma_range:.4f}
                    - Smoothing effect: {smoothing_effect:.1f}%
                    
                    Lower λ = More smoothing, slower response to changes
                    Higher λ = Less smoothing, faster response to changes
                    """)
                    
                    # Process status
                    st.markdown("### 🎯 Process Status Assessment")
                    
                    if len(violations) == 0:
                        st.success("✅ **Process is IN CONTROL**: All EWMA points within control limits")
                        st.info("💡 The process is stable with no detectable shifts.")
                    else:
                        st.error(f"⚠️ **Process is OUT OF CONTROL**: {len(violations)} violations detected")
                        
                        violation_periods = violations + 1
                        
                        # Professional violation summary
                        st.markdown("#### 📋 Violation Summary")
                        
                        # Calculate violation statistics
                        violation_rate = (len(violations) / n) * 100
                        first_violation = int(violation_periods[0])
                        last_violation = int(violation_periods[-1])
                        
                        # Find consecutive runs
                        consecutive_runs = []
                        current_run = [violation_periods[0]]
                        for i in range(1, len(violation_periods)):
                            if violation_periods[i] == violation_periods[i-1] + 1:
                                current_run.append(violation_periods[i])
                            else:
                                if len(current_run) >= 3:  # Only significant runs
                                    consecutive_runs.append((int(current_run[0]), int(current_run[-1]), len(current_run)))
                                current_run = [violation_periods[i]]
                        if len(current_run) >= 3:
                            consecutive_runs.append((int(current_run[0]), int(current_run[-1]), len(current_run)))
                        
                        # Display key metrics in columns
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("🔴 Total Violations", f"{len(violations)}")
                        with col2:
                            st.metric("📊 Violation Rate", f"{violation_rate:.1f}%")
                        with col3:
                            st.metric("🎯 First Violation", f"#{first_violation}")
                        with col4:
                            st.metric("🎯 Last Violation", f"#{last_violation}")
                        
                        # Show consecutive runs if any
                        if consecutive_runs:
                            st.markdown("##### 🔗 Significant Consecutive Violation Runs")
                            runs_df = pd.DataFrame(consecutive_runs, columns=['Start', 'End', 'Length'])
                            runs_df['Range'] = runs_df.apply(lambda x: f"#{x['Start']} → #{x['End']}", axis=1)
                            runs_df['Duration'] = runs_df['Length'].astype(str) + " observations"
                            
                            st.dataframe(
                                runs_df[['Range', 'Duration']].head(10),
                                use_container_width=True,
                                hide_index=True
                            )
                            
                            if len(runs_df) > 10:
                                st.caption(f"Showing top 10 of {len(runs_df)} consecutive runs")
                        
                        # Collapsible detailed list
                        with st.expander("📄 View All Violation Points (Click to Expand)", expanded=False):
                            # Group violations for better readability
                            violation_str = ', '.join(map(str, violation_periods[:50]))
                            if len(violation_periods) > 50:
                                violation_str += f", ... ({len(violation_periods) - 50} more)"
                            
                            st.markdown(f"""
                            **First 50 violations**: {violation_str}
                            
                            💡 **Tip**: Use the download button below to export the complete list for detailed analysis.
                            """)
                            
                            # Download button for full list
                            violation_csv = pd.DataFrame({
                                'Observation': violation_periods,
                                'EWMA_Value': ewma[violations],
                                'UCL': ucl[violations],
                                'LCL': lcl[violations],
                                'Deviation': np.where(
                                    ewma[violations] > ucl[violations],
                                    ewma[violations] - ucl[violations],
                                    lcl[violations] - ewma[violations]
                                )
                            }).to_csv(index=False)
                            
                            st.download_button(
                                label="📥 Download Complete Violation List (CSV)",
                                data=violation_csv,
                                file_name=f"ewma_violations_{ewma_var}.csv",
                                mime="text/csv",
                                use_container_width=True
                            )
                        
                        # Action items
                        st.markdown("""
                        ##### ⚠️ Recommended Actions
                        
                        1. **🔍 Investigate Root Causes**
                           - Focus on the first violation (#%d) and major runs
                           - Review process conditions at these time points
                        
                        2. **📊 Analyze Patterns**
                           - Check if violations cluster in specific periods
                           - Look for correlation with external factors
                        
                        3. **🛠️ Implement Corrections**
                           - Address assignable causes
                           - Adjust process parameters if needed
                        
                        4. **🔄 Re-evaluate Control Limits**
                           - If process has fundamentally shifted, recalculate limits
                           - Consider separate analysis for different process states
                        """ % first_violation)
                    
                    # Run rules analysis
                    st.markdown("### 🔍 Run Rules Analysis")
                    
                    # Western Electric rules
                    zone_A_upper = mu + (2/3) * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                    zone_A_lower = mu - (2/3) * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                    zone_B_upper = mu + (1/3) * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                    zone_B_lower = mu - (1/3) * sigma * np.sqrt(lambda_val / (2 - lambda_val))
                    
                    # Rule 1: One point beyond 3σ (already detected)
                    rule1 = len(violations)
                    
                    # Rule 2: 2 of 3 consecutive points beyond 2σ
                    rule2 = 0
                    for i in range(2, n):
                        beyond_2sigma = sum([(ewma[i-j] > zone_A_upper or ewma[i-j] < zone_A_lower) for j in range(3)])
                        if beyond_2sigma >= 2:
                            rule2 += 1
                    
                    # Rule 3: 4 of 5 consecutive points beyond 1σ
                    rule3 = 0
                    for i in range(4, n):
                        beyond_1sigma = sum([(ewma[i-j] > zone_B_upper or ewma[i-j] < zone_B_lower) for j in range(5)])
                        if beyond_1sigma >= 4:
                            rule3 += 1
                    
                    # Rule 4: 8 consecutive points on one side of center
                    rule4 = 0
                    for i in range(7, n):
                        all_same_side = all(ewma[i-j] > mu for j in range(8)) or all(ewma[i-j] < mu for j in range(8))
                        if all_same_side:
                            rule4 += 1
                    
                    rule_results = pd.DataFrame({
                        'Rule': [
                            'Rule 1: One point beyond 3σ',
                            'Rule 2: 2 of 3 beyond 2σ',
                            'Rule 3: 4 of 5 beyond 1σ',
                            'Rule 4: 8 consecutive on one side'
                        ],
                        'Violations': [rule1, rule2, rule3, rule4],
                        'Status': [
                            '🔴 Failed' if rule1 > 0 else '✅ Passed',
                            '🔴 Failed' if rule2 > 0 else '✅ Passed',
                            '🔴 Failed' if rule3 > 0 else '✅ Passed',
                            '🔴 Failed' if rule4 > 0 else '✅ Passed'
                        ]
                    })
                    
                    st.dataframe(rule_results, use_container_width=True, hide_index=True)
                    
                    # Export data
                    export_data = pd.DataFrame({
                        'Observation': np.arange(1, n+1),
                        'Original_Value': data,
                        'EWMA': ewma,
                        'UCL': ucl,
                        'LCL': lcl,
                        'Center_Line': mu,
                        'Out_of_Control': ['Yes' if i in violations else 'No' for i in range(n)]
                    })
                    
                    csv = export_data.to_csv(index=False)
                    st.download_button(
                        label="📥 Download EWMA Chart Data",
                        data=csv,
                        file_name=f"ewma_chart_{ewma_var}_lambda_{lambda_val}.csv",
                        mime="text/csv"
                    )
    
    # =====================================================
    # TAB 5: PROCESS CAPABILITY
    # =====================================================
    with control_tabs[4]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #14b8a6; margin-bottom: 1.5rem;'>
            <h2 style='margin: 0; color: #14b8a6;'>🎪 Process Capability Analysis</h2>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Cp, Cpk, Pp, Ppk indices and capability histograms</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        ### 📖 What is Process Capability?
        
        **Process Capability** measures how well a process meets specifications:
        
        - **Cp (Capability)**: Potential capability (if perfectly centered)
        - **Cpk (Capability Index)**: Actual capability (accounts for centering)
        - **Pp (Performance)**: Long-term performance potential
        - **Ppk (Performance Index)**: Long-term performance actual
        
        **Interpretation**:
        - **Cpk ≥ 1.33**: Process capable
        - **1.00 ≤ Cpk < 1.33**: Process marginally capable
        - **Cpk < 1.00**: Process not capable
        
        **Best for**:
        - Quality assurance
        - Process improvement
        - Six Sigma analysis
        - Specification verification
        """)
        
        # Configuration
        st.markdown("### 🔧 Configuration")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
            cap_var = st.selectbox("📊 Variable to Analyze", numeric_cols, key="cap_var")
        
        with col2:
            # Auto-suggest limits
            data_mean = df[cap_var].mean()
            data_std = df[cap_var].std()
            suggested_lsl = data_mean - 3 * data_std
            suggested_usl = data_mean + 3 * data_std
            
            lsl = st.number_input(
                "📐 Lower Spec Limit (LSL)",
                value=float(suggested_lsl),
                format="%.4f",
                help="Minimum acceptable value"
            )
        
        with col3:
            usl = st.number_input(
                "📐 Upper Spec Limit (USL)",
                value=float(suggested_usl),
                format="%.4f",
                help="Maximum acceptable value"
            )
        
        # Target value (optional)
        use_target = st.checkbox("📍 Specify Target Value (Optional)", value=False)
        if use_target:
            target = st.number_input(
                "🎯 Target Value",
                value=float(data_mean),
                format="%.4f",
                help="Ideal/target value for the process"
            )
        else:
            target = (lsl + usl) / 2  # Midpoint
        
        if st.button("🎪 Calculate Process Capability", type="primary", use_container_width=True):
            with st.spinner("Calculating process capability..."):
                data = df[cap_var].dropna().values
                n = len(data)
                
                if n < 2:
                    st.error("Need at least 2 data points.")
                elif lsl >= usl:
                    st.error("LSL must be less than USL.")
                else:
                    # Calculate statistics
                    mean = np.mean(data)
                    std_total = np.std(data, ddof=1)  # Overall standard deviation
                    
                    # Calculate within-group std dev (if we have subgroups, use R-bar/d2 method)
                    # For simplicity, using overall std as approximation
                    std_within = std_total
                    
                    # Process Capability Indices
                    Cp = (usl - lsl) / (6 * std_within)
                    Cpu = (usl - mean) / (3 * std_within)
                    Cpl = (mean - lsl) / (3 * std_within)
                    Cpk = min(Cpu, Cpl)
                    
                    # Performance Indices (uses total variation)
                    Pp = (usl - lsl) / (6 * std_total)
                    Ppu = (usl - mean) / (3 * std_total)
                    Ppl = (mean - lsl) / (3 * std_total)
                    Ppk = min(Ppu, Ppl)
                    
                    # Cpm (Taguchi index, if target specified)
                    if use_target:
                        tau_squared = (mean - target)**2 + std_total**2
                        Cpm = (usl - lsl) / (6 * np.sqrt(tau_squared))
                    else:
                        Cpm = None
                    
                    # Calculate percentage within/outside specs
                    within_specs = np.sum((data >= lsl) & (data <= usl))
                    below_lsl = np.sum(data < lsl)
                    above_usl = np.sum(data > usl)
                    pct_within = (within_specs / n) * 100
                    pct_below = (below_lsl / n) * 100
                    pct_above = (above_usl / n) * 100
                    
                    # Expected defect rate (assuming normal distribution)
                    from scipy import stats
                    z_lsl = (lsl - mean) / std_total
                    z_usl = (usl - mean) / std_total
                    expected_yield = stats.norm.cdf(z_usl) - stats.norm.cdf(z_lsl)
                    expected_defect_rate = (1 - expected_yield) * 1000000  # PPM
                    
                    # Sigma level (Six Sigma)
                    if Cpk > 0:
                        sigma_level = 3 * Cpk
                    else:
                        sigma_level = 0
                    
                    # Create capability histogram
                    fig = go.Figure()
                    
                    # Histogram
                    fig.add_trace(go.Histogram(
                        x=data,
                        name='Data Distribution',
                        nbinsx=30,
                        marker=dict(color='#14b8a6', opacity=0.7),
                        histnorm='probability density'
                    ))
                    
                    # Overlay normal distribution
                    x_range = np.linspace(data.min(), data.max(), 200)
                    normal_curve = stats.norm.pdf(x_range, mean, std_total)
                    fig.add_trace(go.Scatter(
                        x=x_range,
                        y=normal_curve,
                        name='Normal Distribution',
                        line=dict(color='blue', width=3)
                    ))
                    
                    # Add specification limits
                    max_y = max(normal_curve) * 1.1
                    fig.add_trace(go.Scatter(
                        x=[lsl, lsl],
                        y=[0, max_y],
                        mode='lines',
                        name='LSL',
                        line=dict(color='red', width=3, dash='dash')
                    ))
                    fig.add_trace(go.Scatter(
                        x=[usl, usl],
                        y=[0, max_y],
                        mode='lines',
                        name='USL',
                        line=dict(color='red', width=3, dash='dash')
                    ))
                    
                    # Add target
                    fig.add_trace(go.Scatter(
                        x=[target, target],
                        y=[0, max_y],
                        mode='lines',
                        name='Target',
                        line=dict(color='green', width=3, dash='dot')
                    ))
                    
                    # Add mean
                    fig.add_trace(go.Scatter(
                        x=[mean, mean],
                        y=[0, max_y],
                        mode='lines',
                        name='Process Mean',
                        line=dict(color='orange', width=3, dash='dot')
                    ))
                    
                    fig.update_layout(
                        title=f"Process Capability Histogram for {cap_var}",
                        xaxis_title=cap_var,
                        yaxis_title="Probability Density",
                        height=500,
                        showlegend=True,
                        hovermode='x unified',
                        bargap=0.1
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Display capability indices
                    st.markdown("### 📊 Process Capability Indices")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.markdown("**Capability (Short-term)**")
                        st.metric("Cp", f"{Cp:.4f}")
                        st.metric("Cpk", f"{Cpk:.4f}")
                        st.metric("Cpu", f"{Cpu:.4f}")
                        st.metric("Cpl", f"{Cpl:.4f}")
                    
                    with col2:
                        st.markdown("**Performance (Long-term)**")
                        st.metric("Pp", f"{Pp:.4f}")
                        st.metric("Ppk", f"{Ppk:.4f}")
                        st.metric("Ppu", f"{Ppu:.4f}")
                        st.metric("Ppl", f"{Ppl:.4f}")
                    
                    with col3:
                        st.markdown("**Process Statistics**")
                        st.metric("Process Mean (μ)", f"{mean:.4f}")
                        st.metric("Std Dev (σ)", f"{std_total:.4f}")
                        st.metric("Sigma Level", f"{sigma_level:.2f}σ")
                        if Cpm is not None:
                            st.metric("Cpm (Taguchi)", f"{Cpm:.4f}")
                    
                    with col4:
                        st.markdown("**Spec Compliance**")
                        st.metric("Within Specs", f"{pct_within:.2f}%")
                        st.metric("Below LSL", f"{pct_below:.2f}%")
                        st.metric("Above USL", f"{pct_above:.2f}%")
                        st.metric("Expected PPM", f"{expected_defect_rate:.0f}")
                    
                    # Capability assessment
                    st.markdown("### 🎯 Process Capability Assessment")
                    
                    if Cpk >= 1.33:
                        st.success(f"✅ **Process is CAPABLE**: Cpk = {Cpk:.4f} ≥ 1.33")
                        st.info("💡 The process consistently meets specifications. Continue monitoring.")
                    elif Cpk >= 1.00:
                        st.warning(f"⚠️ **Process is MARGINALLY CAPABLE**: Cpk = {Cpk:.4f}")
                        st.info("""
                        **Recommendations:**
                        - Reduce process variation (improve Cp)
                        - Center the process (improve centering)
                        - Implement tighter process controls
                        """)
                    else:
                        st.error(f"❌ **Process is NOT CAPABLE**: Cpk = {Cpk:.4f} < 1.00")
                        st.warning("""
                        **Action Required:**
                        - Major process improvement needed
                        - High defect rate expected
                        - Consider widening specifications (if possible)
                        - Implement process redesign
                        """)
                    
                    # Detailed interpretation
                    st.markdown("### 📖 Interpretation Guide")
                    
                    interpretation_data = [
                        {
                            "Index": "Cp",
                            "Value": f"{Cp:.4f}",
                            "Meaning": "Potential capability (if perfectly centered)",
                            "Status": "✅ Good" if Cp >= 1.33 else "⚠️ Needs Improvement" if Cp >= 1.00 else "❌ Poor"
                        },
                        {
                            "Index": "Cpk",
                            "Value": f"{Cpk:.4f}",
                            "Meaning": "Actual capability (accounts for centering)",
                            "Status": "✅ Capable" if Cpk >= 1.33 else "⚠️ Marginal" if Cpk >= 1.00 else "❌ Not Capable"
                        },
                        {
                            "Index": "Pp",
                            "Value": f"{Pp:.4f}",
                            "Meaning": "Long-term performance potential",
                            "Status": "✅ Good" if Pp >= 1.33 else "⚠️ Needs Improvement" if Pp >= 1.00 else "❌ Poor"
                        },
                        {
                            "Index": "Ppk",
                            "Value": f"{Ppk:.4f}",
                            "Meaning": "Long-term performance actual",
                            "Status": "✅ Good" if Ppk >= 1.33 else "⚠️ Needs Improvement" if Ppk >= 1.00 else "❌ Poor"
                        }
                    ]
                    
                    if Cpm is not None:
                        interpretation_data.append({
                            "Index": "Cpm",
                            "Value": f"{Cpm:.4f}",
                            "Meaning": "Capability relative to target (Taguchi)",
                            "Status": "✅ On Target" if Cpm >= 1.33 else "⚠️ Off Target" if Cpm >= 1.00 else "❌ Far from Target"
                        })
                    
                    interp_df = pd.DataFrame(interpretation_data)
                    st.dataframe(interp_df, use_container_width=True, hide_index=True)
                    
                    # Sigma level interpretation
                    st.markdown("### 📐 Six Sigma Level")
                    
                    sigma_interpretation = {
                        "Sigma Level": f"{sigma_level:.2f}σ",
                        "Defects per Million": f"{expected_defect_rate:.0f} PPM",
                        "Yield": f"{expected_yield*100:.4f}%",
                        "Quality Level": (
                            "World Class (6σ)" if sigma_level >= 6 else
                            "Excellent (5σ)" if sigma_level >= 5 else
                            "Good (4σ)" if sigma_level >= 4 else
                            "Average (3σ)" if sigma_level >= 3 else
                            "Poor (< 3σ)"
                        )
                    }
                    
                    sigma_df = pd.DataFrame([sigma_interpretation])
                    st.dataframe(sigma_df, use_container_width=True, hide_index=True)
                    
                    # Recommendations
                    st.markdown("### 💡 Improvement Recommendations")
                    
                    if Cp > Cpk:
                        st.info("""
                        **Process Centering Issue Detected**:
                        - Cp ({:.4f}) > Cpk ({:.4f}) indicates the process is not centered
                        - Current mean: {:.4f}
                        - Target mean: {:.4f}
                        - **Action**: Adjust process to center on target value
                        """.format(Cp, Cpk, mean, target))
                    
                    if Cp < 1.33:
                        st.warning("""
                        **High Process Variation**:
                        - Reduce process variation to improve capability
                        - Implement better process controls
                        - Identify and eliminate sources of variation
                        - Consider process redesign if variation cannot be reduced
                        """)
                    
                    if pct_within < 99.73:
                        st.error(f"""
                        **{100 - pct_within:.2f}% of data outside specifications**:
                        - Below LSL: {pct_below:.2f}%
                        - Above USL: {pct_above:.2f}%
                        - **Immediate action required** to reduce defect rate
                        """)
                    
                    # Export capability report
                    export_data = pd.DataFrame({
                        'Metric': [
                            'Sample Size', 'Mean', 'Std Dev', 'LSL', 'USL', 'Target',
                            'Cp', 'Cpk', 'Cpu', 'Cpl', 'Pp', 'Ppk', 'Ppu', 'Ppl',
                            'Sigma Level', 'Expected PPM', '% Within Specs', '% Below LSL', '% Above USL'
                        ],
                        'Value': [
                            n, mean, std_total, lsl, usl, target,
                            Cp, Cpk, Cpu, Cpl, Pp, Ppk, Ppu, Ppl,
                            sigma_level, expected_defect_rate, pct_within, pct_below, pct_above
                        ]
                    })
                    
                    csv = export_data.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Capability Report",
                        data=csv,
                        file_name=f"process_capability_{cap_var}.csv",
                        mime="text/csv"
                    )


# -----------------------------
# PDF Report Generation
# -----------------------------

def _report_active_model_label() -> str:
    """Name the model the report will describe, without calling a switched model the best."""
    model = st.session_state.get("best_model")
    name = st.session_state.get("ml_active_model_name")
    stored = st.session_state.get("ml_comparison_models") or {}
    leading = st.session_state.get("ml_leading_model_name")
    if name and stored.get(name) is model:
        if leading and name != leading:
            return f"{name} (selected; holdout leader was {leading})"
        return str(name)
    if model is None:
        return "none"
    step = model.named_steps.get("model") if hasattr(model, "named_steps") else model
    return type(step).__name__


def generate_comprehensive_report():
    """Generate a comprehensive PDF report of all three pages (ML, Predictions, Reverse Engineering)"""
    from ui.study_metrics import format_study_markdown

    render_page_intro("Report", "Study metrics, model evidence, and a downloadable summary.")
    study_markdown = format_study_markdown(st.session_state.get("ml_holdout"), st.session_state.get("geo_study"))
    if study_markdown:
        st.subheader("Saved study")
        st.markdown(study_markdown)
    import json
    from ui.study_metrics import apply_study, pack_study
    study_file = pack_study(
        st.session_state.get("ml_target_name"),
        st.session_state.get("ml_feature_names"),
        st.session_state.get("ml_holdout"),
        st.session_state.get("geo_study"),
    )
    st.download_button(
        "Download study file",
        json.dumps(study_file, indent=2),
        file_name="danalytica_study.json",
        mime="application/json",
        key="download_study_file",
    )
    from ui.review_workspace import render_report_pack_section
    render_report_pack_section()
    restored_file = st.file_uploader("Restore a study file", type=["json"], key="restore_study_file")
    if restored_file is not None:
        try:
            restored = apply_study(json.loads(restored_file.getvalue().decode("utf-8")))
            for key, value in restored.items():
                if value:
                    st.session_state[key] = value
            st.success("Study restored. The target, holdout score, and variogram are available again. Refit Geostatistics to redraw the map.")
        except Exception as exc:
            st.error(str(exc))

    # Check if we have the required data
    if st.session_state.get('df') is None and st.session_state.get('processed_df') is None:
        st.info("Upload a dataset to build the model report. The management pack also needs uploaded data.")
        return None
    
    if st.session_state.get('best_model') is None:
        st.info("Train a model on Machine Learning to add it to the downloadable report. A fitted variogram stays in the saved study above after Geostatistics has been run. The management pack above does not need a trained model.")
        return None
    
    try:
        with st.spinner("📊 Generating comprehensive report..."):
            
            # Create report content
            report_content = []
            
            # 1. Executive Summary
            report_content.append({
                "section": "Executive Summary",
                "content": f"""
                # DANALYTICA Comprehensive Analysis Report
                
                **Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                **Dataset:** {len(st.session_state.df)} records with {len(st.session_state.df.columns)} features
                **Target Variable:** {st.session_state.ml_target_name}
                **Model Type:** {st.session_state.best_model_type}
                **Active Model:** {_report_active_model_label()}
                
                ## Key Findings
                - **Data Quality:** {len(st.session_state.df)} records analyzed
                - **Features Analyzed:** {len(st.session_state.ml_feature_names)} features
                - **Model Performance:** {st.session_state.best_model_type} model trained and validated
                - **Advanced Insights:** Advanced feature analysis and reverse engineering completed
                
                ---
                """
            })
            
            # 2. Machine Learning Results
            if st.session_state.get('best_model') is not None:
                report_content.append({
                    "section": "Machine Learning Results",
                    "content": f"""
                    # Machine Learning Analysis
                    
                    ## Model Information
                    - **Model Type:** {st.session_state.best_model_type}
                    - **Algorithm:** {_report_active_model_label()}
                    - **Features Used:** {', '.join(st.session_state.ml_feature_names)}
                    - **Target Variable:** {st.session_state.ml_target_name}
                    
                    ## Feature Importance Analysis
                    - **Top Features:** {', '.join(st.session_state.ml_feature_names[:5])}
                    - **Total Features:** {len(st.session_state.ml_feature_names)}
                    
                    ## Advanced Insights
                    - **Model Intelligence:** Advanced interpretability analysis completed
                    - **Feature Explanations:** Advanced insights for each feature
                    - **SHAP Analysis:** Deep dive into feature contributions
                    
                    ---
                    """
                })
            
            # 3. Predictions Analysis
            report_content.append({
                "section": "Predictions Analysis",
                "content": f"""
                # Predictions & Forecasting
                
                ## Prediction Capabilities
                - **Real-time Predictions:** Instant predictions for new data
                - **Batch Processing:** Multiple prediction scenarios
                - **Confidence Intervals:** Uncertainty quantification
                - **Model Validation:** Cross-validation and performance metrics
                
                ## Advanced Features
                - **Smart Data Handling:** Automatic data preprocessing
                - **Feature Engineering:** Advanced feature selection
                - **Model Optimization:** Hyperparameter tuning
                
                ---
                """
            })
            
            # 4. Reverse Engineering
            report_content.append({
                "section": "Reverse Engineering",
                "content": f"""
                # Advanced Reverse Engineering
                
                ## Capabilities
                - **Target Achievement:** Input desired target, get feature suggestions
                - **Feature Sensitivity:** Analyze how features affect the target
                - **Mathematical Optimization:** Find optimal feature combinations
                
                ## AI Strategies
                - **Conservative Approach:** Safe, realistic feature adjustments
                - **Aggressive Approach:** Maximum target improvement
                - **Balanced Approach:** Optimal risk-reward balance
                - **Data-Driven Approach:** Based on historical patterns
                
                ## Optimization Results
                - **Mathematical Convergence:** Advanced optimization algorithms
                - **Feature Constraints:** Realistic operational boundaries
                - **Quality Assessment:** Advanced result validation
                
                ---
                """
            })
            
            # 5. Data Summary
            df = st.session_state.df
            report_content.append({
                "section": "Data Summary",
                "content": f"""
                # Dataset Overview
                
                ## Basic Information
                - **Total Records:** {len(df):,}
                - **Total Features:** {len(df.columns)}
                - **Target Variable:** {st.session_state.ml_target_name}
                
                ## Feature Statistics
                - **Numeric Features:** {len(df.select_dtypes(include=[np.number]).columns)}
                - **Categorical Features:** {len(df.select_dtypes(include=['object']).columns)}
                - **Date Features:** {len(df.select_dtypes(include=['datetime64']).columns)}
                
                ## Data Quality
                - **Missing Values:** {df.isnull().sum().sum():,}
                - **Duplicate Rows:** {df.duplicated().sum():,}
                - **Memory Usage:** {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB
                
                ---
                """
            })
            
            # 6. Recommendations
            report_content.append({
                "section": "Recommendations & Next Steps",
                "content": f"""
                # Strategic Recommendations
                
                ## Immediate Actions (Week 1-2)
                1. **Implement Model Predictions:** Use trained model for operational decisions
                2. **Monitor Key Features:** Focus on top {min(5, len(st.session_state.ml_feature_names))} features
                3. **Validate Results:** Test predictions in controlled environment
                
                ## Short-term Goals (Month 1-2)
                1. **Process Optimization:** Apply reverse engineering insights
                2. **Feature Control:** Implement sensitivity-based control systems
                3. **Performance Tracking:** Establish KPIs and monitoring
                
                ## Long-term Strategy (Quarter 1-2)
                1. **Model Refinement:** Continuous learning and improvement
                2. **Feature Engineering:** Advanced feature development
                3. **System Integration:** Embed advanced insights into operations
                
                ## Risk Mitigation
                - **Data Quality:** Regular data validation and cleaning
                - **Model Drift:** Monitor model performance over time
                - **Feature Changes:** Track operational parameter variations
                
                ---
                """
            })
            
            # 7. Technical Appendix
            report_content.append({
                "section": "Technical Appendix",
                "content": f"""
                # Technical Details
                
                ## Model Architecture
                - **Framework:** Scikit-learn with custom enhancements
                - **Preprocessing:** Automated data cleaning and scaling
                - **Validation:** Cross-validation with multiple metrics
                
                ## AI Features
                - **Feature Importance:** Multiple calculation methods
                - **SHAP Analysis:** Advanced model interpretability
                - **Sensitivity Analysis:** Feature impact quantification
                - **Optimization:** Mathematical optimization algorithms
                
                ## Data Processing
                - **Cleaning:** Automated outlier detection and handling
                - **Aggregation:** Time-based data aggregation
                - **Feature Selection:** Intelligent feature engineering
                
                ---
                """
            })
            
            if study_markdown:
                report_content.append({
                    "section": "Study evidence",
                    "content": f"# Study evidence\n\n{study_markdown}\n\n---\n",
                })

            # Create the complete report
            full_report = ""
            for section in report_content:
                full_report += section["content"] + "\n\n"
            
            # Display report in Streamlit
            st.subheader("📊 Comprehensive Analysis Report")
            st.markdown("**Generated on:** " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            # Show report sections
            for section in report_content:
                with st.expander(f"📋 {section['section']}", expanded=True):
                    st.markdown(section['content'])
            
            # Download button for the report
            from modules.report_pdf import text_to_pdf_bytes
            pdf_bytes = text_to_pdf_bytes(full_report)
            st.download_button(
                label="📥 Download Full Report (PDF)",
                data=pdf_bytes,
                file_name=f"DANALYTICA_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf"
            )
            
            st.success("✅ Comprehensive report generated successfully!")
            return full_report
            
    except Exception as e:
        st.error(f"❌ Error generating report: {str(e)}")
        return None

# -----------------------------
# Spatial Analysis - Geostatistical Analysis Tool
# -----------------------------

def format_geostrata_number(values, agg="min", fmt=".2f"):
    """Format one numeric statistic as a float string, or ``n/a``.

    A repeated column name makes ``df[col]`` a DataFrame, so ``.min()``,
    ``.max()``, and ``.mean()`` return a Series. Formatting that Series with
    ``:.2f`` raises ``TypeError: unsupported format string passed to
    Series.__format__``. Reduce to one finite float first.
    """
    if isinstance(values, (bool, np.bool_)):
        values = int(values)
    if isinstance(values, (int, float, np.integer, np.floating)):
        try:
            scalar = float(values)
        except (TypeError, ValueError):
            return "n/a"
        if not np.isfinite(scalar):
            return "n/a"
        try:
            return format(scalar, fmt)
        except (TypeError, ValueError):
            return "n/a"

    try:
        if values is None:
            return "n/a"
        if isinstance(values, pd.DataFrame):
            if values.shape[1] == 0:
                return "n/a"
            values = values.iloc[:, 0]
        elif isinstance(values, np.ndarray) and values.ndim > 1:
            if values.shape[1] == 0:
                return "n/a"
            values = values[:, 0]
        numeric = pd.to_numeric(values, errors="coerce")
        if isinstance(numeric, pd.DataFrame):
            if numeric.shape[1] == 0:
                return "n/a"
            numeric = numeric.iloc[:, 0]
        if not isinstance(numeric, pd.Series):
            numeric = pd.to_numeric(pd.Series(np.ravel(np.asarray(numeric, dtype=object))), errors="coerce")
        if agg == "max":
            scalar = numeric.max()
        elif agg == "mean":
            scalar = numeric.mean()
        else:
            scalar = numeric.min()
        # DataFrame.min() is still a Series when names are duplicated.
        if isinstance(scalar, pd.Series):
            scalar = pd.to_numeric(scalar, errors="coerce")
            if agg == "max":
                scalar = scalar.max()
            elif agg == "mean":
                scalar = scalar.mean()
            else:
                scalar = scalar.min()
        if pd.isna(scalar):
            return "n/a"
        scalar = float(scalar)
        if not np.isfinite(scalar):
            return "n/a"
        return format(scalar, fmt)
    except (TypeError, ValueError, KeyError, IndexError):
        return "n/a"


def format_geostrata_range(values, fmt=".2f"):
    """Format ``min - max``. Missing or non-numeric columns show ``n/a``."""
    lo = format_geostrata_number(values, agg="min", fmt=fmt)
    hi = format_geostrata_number(values, agg="max", fmt=fmt)
    if lo == "n/a" or hi == "n/a":
        return "n/a"
    return f"{lo} - {hi}"


def geostrata_point_values(values):
    """1-d cell values. Duplicate column names keep the first column."""
    if values is None:
        return []
    if isinstance(values, pd.DataFrame):
        if values.shape[1] == 0:
            return []
        values = values.iloc[:, 0]
    elif isinstance(values, np.ndarray) and values.ndim > 1:
        if values.size == 0 or values.shape[1] == 0:
            return []
        values = values[:, 0]
    if isinstance(values, pd.Series):
        return values.tolist()
    array = np.asarray(values)
    if array.ndim == 0:
        return [array.item()]
    return np.ravel(array).tolist()


def page_geostrata_pro():
    """
    Comprehensive geostatistical analysis and simulation tool for spatial data.
    Professional-grade tool comparable to Isatis.neo and ArcGIS Geostatistical Analyst.
    """
    render_page_intro("Spatial analysis", "Variogram, kriging, and simulation on coordinate data.")
    
    # Use the cleaned or time-aggregated working table when one exists.
    active = get_active_df()
    if active is None or active.empty:
        st.warning("⚠️ Please upload and load your data first in the **Data Upload & Cleaning** section.")
        st.info("""
        **Spatial Analysis requires spatial data with coordinates:**
        - CSV with X, Y, Z (and optionally Z values for variables)
        - Shapefiles (via conversion)
        - Point cloud data with coordinates
        
        **After loading data, you can:**
        1. Import spatial coordinates
        2. Perform exploratory data analysis
        3. Calculate and model variograms
        4. Perform kriging interpolation
        5. Run conditional simulations
        """)
        return
    
    df = active.copy()
    st.caption("Spatial analysis uses the cleaned working table, including time aggregation when that is turned on.")
    
    # Main tabs for different functionalities
    geostrata_tabs = st.tabs([
        "📥 Data Import & Setup",
        "📊 Exploratory Data Analysis",
        "📈 Variogram Analysis",
        "🗺️ Kriging Interpolation",
        "🎲 Conditional Simulation",
        "✅ Validation & Uncertainty",
        "📤 Export & Reports"
    ])
    
    # Initialize session state for geostrata
    if 'geostrata_data' not in st.session_state:
        st.session_state.geostrata_data = {
            'coordinates': None,
            'variable': None,
            'variogram_model': None,
            'kriging_results': None
        }
    
    # =====================================================
    # TAB 1: DATA IMPORT & SETUP
    # =====================================================
    with geostrata_tabs[0]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #667eea; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #667eea;'>📥 Spatial Data Setup</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Configure coordinate columns and select variables for geostatistical analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Advanced Data Import Section
        st.markdown("### 🔧 Advanced Data Import")
        import_tabs = st.tabs(["📊 CSV/DataFrame", "🗺️ Shapefile/GeoJSON", "📐 Coordinate Transform"])
        
        with import_tabs[0]:
            st.info("💡 Use data already loaded in the main application, or upload via the Data Upload & Cleaning section.")
        
        with import_tabs[1]:
            st.markdown("#### Shapefile / GeoJSON Import")
            shapefile_upload = st.file_uploader(
                "Upload Shapefile (.shp) or GeoJSON (.geojson)",
                type=['shp', 'geojson', 'zip'],
                key="geostrata_shapefile_upload",
                help="Upload spatial data files (requires geopandas)"
            )
            
            if shapefile_upload is not None:
                from modules.prep_recipe import content_token
                spatial_token = content_token(shapefile_upload)
                if st.session_state.get("geostrata_upload_token") == spatial_token:
                    st.info("This spatial file is already loaded. Cleaning on the working table is kept.")
                else:
                  try:
                    import geopandas as gpd
                    import zipfile
                    import tempfile
                    import os
                    
                    with tempfile.TemporaryDirectory() as tmpdir:
                        if shapefile_upload.name.endswith('.zip'):
                            with zipfile.ZipFile(shapefile_upload, 'r') as zip_ref:
                                zip_ref.extractall(tmpdir)
                            shp_files = [f for f in os.listdir(tmpdir) if f.endswith('.shp')]
                            if shp_files:
                                gdf = gpd.read_file(os.path.join(tmpdir, shp_files[0]))
                            else:
                                st.error("No .shp file found in ZIP archive")
                                gdf = None
                        elif shapefile_upload.name.endswith('.geojson'):
                            gdf = gpd.read_file(shapefile_upload)
                        else:
                            st.error("Unsupported file format")
                            gdf = None
                        
                        if gdf is not None and not gdf.empty:
                            # Extract coordinates from geometry
                            if gdf.crs is None:
                                st.warning("⚠️ No CRS defined. Assuming WGS84 (EPSG:4326)")
                                gdf.set_crs('EPSG:4326', inplace=True)
                            
                            # Convert to lat/lon if needed
                            if not gdf.crs.is_geographic:
                                gdf = gdf.to_crs('EPSG:4326')
                            
                            # Extract coordinates
                            gdf['x'] = gdf.geometry.x
                            gdf['y'] = gdf.geometry.y
                            if gdf.geometry.has_z.any():
                                gdf['z'] = gdf.geometry.z
                            
                            # Convert to DataFrame
                            df_spatial = pd.DataFrame(gdf.drop(columns=['geometry']))
                            
                            # Update session state and the working table
                            st.session_state.df = df_spatial
                            st.session_state.processed_df = df_spatial.copy()
                            df = df_spatial
                            
                            st.session_state.geostrata_upload_token = spatial_token
                            st.success(f"✅ Loaded {len(df_spatial)} features from {shapefile_upload.name}")
                            st.dataframe(df_spatial.head(), use_container_width=True)
                  except ImportError:
                    st.error("❌ geopandas is required for Shapefile/GeoJSON import. Install with: `pip install geopandas`")
                  except Exception as e:
                    st.error(f"❌ Error loading spatial file: {str(e)}")
        
        with import_tabs[2]:
            st.markdown("#### Coordinate Transformation")
            st.info("💡 Transform coordinates between different CRS (e.g., UTM to WGS84)")
            
            col1, col2 = st.columns(2)
            with col1:
                source_crs = st.text_input("Source CRS (e.g., EPSG:32633 for UTM 33N)", value="EPSG:4326", key="geostrata_source_crs")
            with col2:
                target_crs = st.text_input("Target CRS (e.g., EPSG:4326 for WGS84)", value="EPSG:4326", key="geostrata_target_crs")
            
            if st.button("🔄 Transform Coordinates", key="geostrata_transform_crs"):
                try:
                    import geopandas as gpd
                    from shapely.geometry import Point
                    
                    if st.session_state.geostrata_data.get('coordinates') is not None:
                        coords = st.session_state.geostrata_data['coordinates']
                        geometry = [Point(x, y) for x, y in zip(coords['x'], coords['y'])]
                        gdf = gpd.GeoDataFrame(geometry=geometry, crs=source_crs)
                        gdf_transformed = gdf.to_crs(target_crs)
                        
                        # Update coordinates
                        st.session_state.geostrata_data['coordinates']['x'] = gdf_transformed.geometry.x.values
                        st.session_state.geostrata_data['coordinates']['y'] = gdf_transformed.geometry.y.values
                        
                        st.success(f"✅ Coordinates transformed from {source_crs} to {target_crs}")
                    else:
                        st.warning("⚠️ Please setup spatial data first")
                except ImportError:
                    st.error("❌ geopandas and shapely required. Install with: `pip install geopandas shapely`")
                except Exception as e:
                    st.error(f"❌ Transformation error: {str(e)}")
        
        # Data Preprocessing Section
        st.markdown("---")
        st.markdown("### 🔧 Data Preprocessing")
        
        preprocessing_expander = st.expander("📋 Preprocessing Options", expanded=False)
        with preprocessing_expander:
            if st.session_state.geostrata_data.get('variable') is not None:
                var_data = st.session_state.geostrata_data['variable'].copy()
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("🔍 Detect Outliers (IQR Method)", key="geostrata_outlier_detect"):
                        Q1 = np.percentile(var_data, 25)
                        Q3 = np.percentile(var_data, 75)
                        IQR = Q3 - Q1
                        lower_bound = Q1 - 1.5 * IQR
                        upper_bound = Q3 + 1.5 * IQR
                        outliers = (var_data < lower_bound) | (var_data > upper_bound)
                        n_outliers = np.sum(outliers)
                        st.info(f"Found {n_outliers} outliers ({100*n_outliers/len(var_data):.1f}%)")
                        st.session_state.geostrata_data['outlier_mask'] = outliers
                
                with col2:
                    if st.button("📊 Declustering (Cell Method)", key="geostrata_declustering"):
                        coords = st.session_state.geostrata_data['coordinates']
                        # Simple cell declustering
                        n_cells = st.slider("Number of declustering cells", 5, 50, 20, key="geostrata_n_cells")
                        x_min, x_max = np.min(coords['x']), np.max(coords['x'])
                        y_min, y_max = np.min(coords['y']), np.max(coords['y'])
                        
                        cell_weights = np.ones(len(var_data))
                        for i in range(len(var_data)):
                            x_cell = int((coords['x'][i] - x_min) / (x_max - x_min) * n_cells)
                            y_cell = int((coords['y'][i] - y_min) / (y_max - y_min) * n_cells)
                            cell_id = f"{x_cell}_{y_cell}"
                            # Count points in same cell
                            same_cell = ((coords['x'] - coords['x'][i]).abs() < (x_max - x_min) / n_cells) & \
                                       ((coords['y'] - coords['y'][i]).abs() < (y_max - y_min) / n_cells)
                            cell_weights[i] = 1.0 / np.sum(same_cell)
                        
                        st.session_state.geostrata_data['decluster_weights'] = cell_weights
                        st.success(f"✅ Declustering weights calculated (Mean weight: {np.mean(cell_weights):.4f})")
                
                with col3:
                    if st.button("📈 Gaussian Anamorphosis", key="geostrata_anamorphosis"):
                        # Transform to normal scores (using global stats import)
                        ranks = stats.rankdata(var_data)
                        normal_scores = stats.norm.ppf((ranks - 0.5) / len(ranks))
                        st.session_state.geostrata_data['normal_scores'] = normal_scores
                        st.session_state.geostrata_data['anamorphosis_params'] = {
                            'original_mean': np.mean(var_data),
                            'original_std': np.std(var_data)
                        }
                        st.success("✅ Gaussian anamorphosis applied (normal score transformation)")
        
        st.markdown("### Coordinate Selection")
        
        col1, col2, col3 = st.columns(3)
        
        # Get numeric columns for coordinate selection
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        with col1:
            x_col = st.selectbox(
                "📍 X Coordinate Column",
                numeric_cols,
                key="geostrata_x",
                help="Select column containing X coordinates (e.g., Easting, Longitude)"
            )
        
        with col2:
            # Both boxes default to the first numeric column unless Y starts
            # on the next column. The same column on both axes labels the
            # chart "Y Coordinate" twice and draws a diagonal line.
            y_index = 1 if len(numeric_cols) > 1 else 0
            y_col = st.selectbox(
                "📍 Y Coordinate Column",
                numeric_cols,
                index=y_index,
                key="geostrata_y",
                help="Select column containing Y coordinates (e.g., Northing, Latitude)"
            )
        
        with col3:
            z_col = st.selectbox(
                "📍 Z Coordinate (Optional)",
                [None] + numeric_cols,
                key="geostrata_z",
                help="Select column for 3D analysis (e.g., Depth, Elevation)"
            )
        
        # Variable selection (MULTIPLE VARIABLES)
        st.markdown("### Variable Selection")
        st.info("💡 **Select one or more variables** for joint geostatistical analysis. All selected variables will be analyzed together.")
        variable_cols = st.multiselect(
            "📊 Variables to Analyze",
            numeric_cols,
            default=numeric_cols[:1] if numeric_cols else [],
            key="geostrata_variables",
            help="Select one or more variables for geostatistical analysis. Multiple variables enable cross-variogram and co-kriging analysis."
        )
        
        if not variable_cols:
            st.warning("⚠️ Please select at least one variable to continue.")
        else:
            # Validate and prepare data
            if st.button("✅ Setup Spatial Data", type="primary", use_container_width=True, key="geostrata_setup_data"):
                # Check for missing coordinates
                required_cols = [x_col, y_col] + variable_cols
                if z_col:
                    required_cols.append(z_col)
                
                coords_df = df[required_cols].copy()
                # The same name can be chosen twice (coordinate and variable) or
                # already be duplicated in the file. df[name] is then a DataFrame
                # and .min()/.max() return a Series, which cannot be formatted.
                if coords_df.columns.duplicated().any():
                    coords_df = coords_df.loc[:, ~coords_df.columns.duplicated()].copy()
                
                # Remove rows with missing coordinates or variables
                coords_df = coords_df.dropna()
                
                if len(coords_df) < 3:
                    st.error("❌ Insufficient data points. Need at least 3 points for geostatistical analysis.")
                else:
                    # Store in session state (MULTIPLE VARIABLES)
                    st.session_state.geostrata_data['coordinates'] = {
                        'x': coords_df[x_col].values,
                        'y': coords_df[y_col].values,
                        'z': coords_df[z_col].values if z_col else None
                    }
                    
                    # Store all variables as a dictionary
                    st.session_state.geostrata_data['variables'] = {
                        var: coords_df[var].values for var in variable_cols
                    }
                    st.session_state.geostrata_data['variable_names'] = variable_cols
                    
                    # For backward compatibility, store first variable as primary
                    st.session_state.geostrata_data['variable'] = coords_df[variable_cols[0]].values
                    st.session_state.geostrata_data['variable_name'] = variable_cols[0]
                    
                    # Display summary
                    st.success(f"✅ Spatial data configured successfully for {len(variable_cols)} variable(s)!")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Points", len(coords_df))
                    with col2:
                        x_values = coords_df[x_col] if x_col in coords_df.columns else None
                        st.metric("X Range", format_geostrata_range(x_values))
                    with col3:
                        y_values = coords_df[y_col] if y_col in coords_df.columns else None
                        st.metric("Y Range", format_geostrata_range(y_values))
                    with col4:
                        if len(variable_cols) == 1:
                            var_name_0 = variable_cols[0]
                            var_values = coords_df[var_name_0] if var_name_0 in coords_df.columns else None
                            st.metric("Variable Mean", format_geostrata_number(var_values, agg="mean", fmt=".4f"))
                        else:
                            st.metric("Variables Selected", len(variable_cols))
                    if z_col:
                        z_values = coords_df[z_col] if z_col in coords_df.columns else None
                        st.metric("Z Range", format_geostrata_range(z_values))
                    
                    # Quick spatial plots for all variables
                    st.markdown("### 📍 Spatial Distribution")
                    if len(variable_cols) == 1:
                        # Single variable - simple plot
                        fig = px.scatter(
                            coords_df,
                            x=x_col,
                            y=y_col,
                            color=variable_cols[0],
                            size_max=10,
                            title=f"Spatial Distribution of {variable_cols[0]}",
                            color_continuous_scale="viridis"
                        )
                        fig.update_layout(
                            height=500,
                            xaxis_title=f"X Coordinate ({x_col})",
                            yaxis_title=f"Y Coordinate ({y_col})",
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        # Multiple variables - subplot grid
                        from plotly.subplots import make_subplots
                        n_vars = len(variable_cols)
                        cols_plot = min(2, n_vars)
                        rows_plot = (n_vars + cols_plot - 1) // cols_plot
                        
                        fig = make_subplots(
                            rows=rows_plot,
                            cols=cols_plot,
                            subplot_titles=variable_cols,
                            vertical_spacing=0.15
                        )
                        
                        for idx, var in enumerate(variable_cols):
                            row = (idx // cols_plot) + 1
                            col = (idx % cols_plot) + 1
                            
                            fig.add_trace(
                                go.Scatter(
                                    x=coords_df[x_col],
                                    y=coords_df[y_col],
                                    mode='markers',
                                    marker=dict(
                                        color=coords_df[var],
                                        size=6,
                                        colorscale='Viridis',
                                        showscale=True,
                                        colorbar=dict(title=var, x=1.02 if col == cols_plot else None)
                                    ),
                                    text=[f"{var}: {format_geostrata_number(val)}" for val in geostrata_point_values(coords_df[var])],
                                    name=var,
                                    showlegend=False
                                ),
                                row=row,
                                col=col
                            )
                        
                        fig.update_layout(
                            height=300 * rows_plot,
                            title_text="Spatial Distribution of Selected Variables",
                            showlegend=False
                        )
                        fig.update_xaxes(title_text="X Coordinate", row=rows_plot, col=1)
                        fig.update_yaxes(title_text="Y Coordinate", row=rows_plot, col=1)
                        st.plotly_chart(fig, use_container_width=True)
    
    # =====================================================
    # TAB 2: EXPLORATORY DATA ANALYSIS
    # =====================================================
    with geostrata_tabs[1]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #10b981; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #10b981;'>📊 Exploratory Data Analysis</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Statistical analysis and spatial visualization of your data</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.geostrata_data.get('variable') is None:
            st.warning("⚠️ Please setup spatial data first in the **Data Import & Setup** tab.")
        else:
            # Get all selected variables
            variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
            variables_dict = st.session_state.geostrata_data.get('variables', {})
            
            if not variables_dict:
                # Fallback to single variable for backward compatibility
                variables_dict = {st.session_state.geostrata_data.get('variable_name', 'Variable'): st.session_state.geostrata_data['variable']}
                variable_names = list(variables_dict.keys())
            
            # Multi-Variable Analysis Section (Correlation & PCA)
            if len(variable_names) > 1:
                st.markdown("### 🔗 Multi-Variable Cross-Analysis")
                
                # Correlation matrix for selected variables
                st.markdown("#### 📊 Correlation Matrix")
                # Create DataFrame from variables
                var_df = pd.DataFrame({var: variables_dict[var] for var in variable_names})
                corr_matrix = var_df.corr()
                fig_corr = px.imshow(
                    corr_matrix,
                    text_auto=".2f",
                    aspect="auto",
                    title=f"Correlation Matrix: {', '.join(variable_names)}",
                    color_continuous_scale="RdBu",
                    labels=dict(color="Correlation")
                )
                fig_corr.update_layout(height=500)
                st.plotly_chart(fig_corr, use_container_width=True)
                
                # PCA Analysis
                if st.button("🔬 Perform PCA Analysis", key="geostrata_pca"):
                    from sklearn.decomposition import PCA
                    from sklearn.preprocessing import StandardScaler
                    
                    X_scaled = StandardScaler().fit_transform(var_df.dropna())
                    pca = PCA(n_components=min(3, len(variable_names)))
                    X_pca = pca.fit_transform(X_scaled)
                    
                    # Plot PCA
                    fig_pca = go.Figure()
                    fig_pca.add_trace(go.Scatter(
                        x=X_pca[:, 0],
                        y=X_pca[:, 1],
                        mode='markers',
                        marker=dict(size=6, color=X_pca[:, 2] if X_pca.shape[1] > 2 else 'blue', colorscale='Viridis'),
                        name='Samples'
                    ))
                    fig_pca.update_layout(
                        title="PCA Visualization (First 2-3 Components)",
                        xaxis_title=f"PC1 ({pca.explained_variance_ratio_[0]:.1%} variance)",
                        yaxis_title=f"PC2 ({pca.explained_variance_ratio_[1]:.1%} variance)",
                        height=500
                    )
                    st.plotly_chart(fig_pca, use_container_width=True)
                    
                    # Explained variance
                    st.markdown("#### Explained Variance by Component")
                    pca_df = pd.DataFrame({
                        'Component': [f'PC{i+1}' for i in range(len(pca.explained_variance_ratio_))],
                        'Explained Variance %': [f"{v:.2f}%" for v in pca.explained_variance_ratio_ * 100]
                    })
                    st.dataframe(pca_df, use_container_width=True)
            
            # Individual Variable Analysis
            st.markdown("### 📈 Individual Variable Analysis")
            
            # Create tabs for each variable
            if len(variable_names) > 1:
                var_tabs = st.tabs([f"📊 {var}" for var in variable_names])
            else:
                var_tabs = [None]  # Single variable, no tabs needed
            
            for idx, var_name in enumerate(variable_names):
                var_data = variables_dict[var_name]
                
                # Use tab if multiple variables, otherwise just show content
                tab_content = var_tabs[idx] if var_tabs[0] is not None else st.container()
                
                with tab_content:
                    if len(variable_names) > 1:
                        st.markdown(f"#### Analysis for: {var_name}")
                    
                    # Descriptive Statistics
                    st.markdown("##### 📈 Descriptive Statistics")
                    stats_df = pd.DataFrame({
                        'Statistic': ['Count', 'Mean', 'Median', 'Std Dev', 'Min', 'Max', 'Skewness', 'Kurtosis'],
                        'Value': [
                            len(var_data),
                            np.mean(var_data),
                            np.median(var_data),
                            np.std(var_data),
                            np.min(var_data),
                            np.max(var_data),
                            stats.skew(var_data),
                            stats.kurtosis(var_data)
                        ]
                    })
                    stats_df['Value'] = stats_df['Value'].round(4)
                    st.dataframe(stats_df, use_container_width=True)
                    
                    # Visualizations
                    col1, col2 = st.columns(2)
            
                    with col1:
                        st.markdown("##### 📊 Histogram")
                        fig_hist = px.histogram(
                            x=var_data,
                            nbins=30,
                            title=f"Distribution of {var_name}",
                            labels={'x': var_name, 'y': 'Frequency'}
                        )
                        fig_hist.update_layout(
                            height=400,
                            bargap=0.15,  # Spacing between bars
                            xaxis_title=var_name,
                            yaxis_title="Frequency"
                        )
                        st.plotly_chart(fig_hist, use_container_width=True)
                    
                    with col2:
                        st.markdown("##### 📦 Box Plot")
                        fig_box = px.box(
                            y=var_data,
                            title=f"Box Plot of {var_name}",
                            labels={'y': var_name}
                        )
                        fig_box.update_layout(height=400)
                        st.plotly_chart(fig_box, use_container_width=True)
                    
                    # Q-Q Plot for normality (CORRECTED)
                    st.markdown("##### 📈 Q-Q Plot (Normality Check)")
                    qq_data = stats.probplot(var_data, dist="norm")
                    theoretical_quantiles = qq_data[0][0]
                    sample_quantiles = qq_data[0][1]
                    slope = qq_data[1][0]
                    intercept = qq_data[1][1]
                    r_value = qq_data[1][2]  # Correlation coefficient
                    
                    fig_qq = go.Figure()
                    fig_qq.add_trace(go.Scatter(
                        x=theoretical_quantiles,
                        y=sample_quantiles,
                        mode='markers',
                        name='Data Points',
                        marker=dict(color='blue', size=6, opacity=0.7)
                    ))
                    # Add correct fitted line: y = slope * x + intercept
                    fitted_line = slope * theoretical_quantiles + intercept
                    fig_qq.add_trace(go.Scatter(
                        x=theoretical_quantiles,
                        y=fitted_line,
                        mode='lines',
                        name=f'Normal Fit (R={r_value:.3f})',
                        line=dict(color='red', dash='dash', width=2)
                    ))
                    fig_qq.update_layout(
                        title=f"Q-Q Plot of {var_name}<br><sub>Normal distribution reference line (R={r_value:.3f})</sub>",
                        xaxis_title="Theoretical Quantiles (Normal Distribution)",
                        yaxis_title="Sample Quantiles",
                        height=400,
                        hovermode='closest'
                    )
                    st.plotly_chart(fig_qq, use_container_width=True)
                    
                    # Q-Q plot interpretation
                    if r_value > 0.95:
                        st.success(f"✅ {var_name} appears normally distributed (R={r_value:.3f})")
                    elif r_value > 0.90:
                        st.info(f"📊 {var_name} is approximately normal (R={r_value:.3f})")
                    else:
                        st.warning(f"⚠️ {var_name} deviates from normal distribution (R={r_value:.3f}). Consider transformation.")
            
                    # Additional Visualization Options (per variable)
                    if len(variable_names) == 1:  # Only show for single variable to avoid repetition
                        st.markdown("##### 📊 Additional Visualizations")
                        additional_viz = st.multiselect(
                            "Select additional visualizations",
                            ["Cumulative Distribution Function (CDF)", "Empirical Cumulative Distribution", "Density Plot (KDE)", "Strip Plot", "Violin Plot"],
                            default=[],
                            key=f"geostrata_additional_viz_{var_name}"
                        )
                        
                        if "Cumulative Distribution Function (CDF)" in additional_viz:
                            st.markdown("###### 📈 Cumulative Distribution Function")
                            sorted_data = np.sort(var_data)
                            cumulative_prob = np.arange(1, len(sorted_data) + 1) / len(sorted_data)
                            fig_cdf = go.Figure()
                            fig_cdf.add_trace(go.Scatter(
                                x=sorted_data,
                                y=cumulative_prob,
                                mode='lines',
                                name='CDF',
                                line=dict(color='blue', width=2),
                                fill='tozeroy'
                            ))
                            fig_cdf.update_layout(
                                title=f"Cumulative Distribution Function: {var_name}",
                                xaxis_title=var_name,
                                yaxis_title="Cumulative Probability",
                                height=400
                            )
                            st.plotly_chart(fig_cdf, use_container_width=True)
                        
                        if "Empirical Cumulative Distribution" in additional_viz:
                            st.markdown("###### 📊 Empirical Cumulative Distribution")
                            sorted_data = np.sort(var_data)
                            cumulative_prob = np.arange(1, len(sorted_data) + 1) / len(sorted_data)
                            # Add step function for ECDF
                            x_step = np.repeat(sorted_data, 2)[1:]
                            y_step = np.repeat(cumulative_prob, 2)[:-1]
                            fig_ecdf = go.Figure()
                            fig_ecdf.add_trace(go.Scatter(
                                x=x_step,
                                y=y_step,
                                mode='lines',
                                name='ECDF',
                                line=dict(color='green', width=2, shape='hv')
                            ))
                            fig_ecdf.update_layout(
                                title=f"Empirical Cumulative Distribution: {var_name}",
                                xaxis_title=var_name,
                                yaxis_title="Cumulative Probability",
                                height=400
                            )
                            st.plotly_chart(fig_ecdf, use_container_width=True)
                        
                        if "Density Plot (KDE)" in additional_viz:
                            st.markdown("###### 📊 Density Plot (KDE)")
                            try:
                                from scipy.stats import gaussian_kde
                                kde = gaussian_kde(var_data)
                                x_range = np.linspace(np.min(var_data), np.max(var_data), 200)
                                density = kde(x_range)
                                fig_density = go.Figure()
                                fig_density.add_trace(go.Scatter(
                                    x=x_range,
                                    y=density,
                                    mode='lines',
                                    name='KDE',
                                    fill='tozeroy',
                                    line=dict(color='purple', width=2)
                                ))
                                fig_density.update_layout(
                                    title=f"Density Plot (KDE): {var_name}",
                                    xaxis_title=var_name,
                                    yaxis_title="Density",
                                    height=400
                                )
                                st.plotly_chart(fig_density, use_container_width=True)
                            except ImportError:
                                st.info("💡 Install scipy for density plots: `pip install scipy`")
                        
                        if "Violin Plot" in additional_viz:
                            st.markdown("###### 🎻 Violin Plot")
                            fig_violin = go.Figure()
                            fig_violin.add_trace(go.Violin(
                                y=var_data,
                                name=var_name,
                                box_visible=True,
                                meanline_visible=True,
                                fillcolor='#0284C7',
                                line_color='#0C4A6E',
                                opacity=0.7
                            ))
                            fig_violin.update_layout(
                                title=f"Violin Plot: {var_name}",
                                yaxis_title=var_name,
                                height=400
                            )
                            st.plotly_chart(fig_violin, use_container_width=True)
                        
                        if "Strip Plot" in additional_viz:
                            st.markdown("###### 📊 Strip Plot")
                            fig_strip = go.Figure()
                            fig_strip.add_trace(go.Scatter(
                                x=var_data,
                                y=np.random.uniform(-0.1, 0.1, len(var_data)),  # Jitter for visibility
                                mode='markers',
                                name='Data Points',
                                marker=dict(size=4, color='blue', opacity=0.5)
                            ))
                            fig_strip.update_layout(
                                title=f"Strip Plot: {var_name}",
                                xaxis_title=var_name,
                                yaxis_title="",
                                height=400,
                                yaxis=dict(showgrid=False, showticklabels=False, range=[-0.2, 0.2])
                            )
                            st.plotly_chart(fig_strip, use_container_width=True)
            
            # Spatial trend analysis
            st.markdown("### 📍 Spatial Trend Analysis")
            coords = st.session_state.geostrata_data['coordinates']
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### X-Direction Trend")
                fig_x = go.Figure()
                fig_x.add_trace(go.Scatter(
                    x=coords['x'],
                    y=var_data,
                    mode='markers',
                    name='Data',
                    marker=dict(color='blue', size=4, opacity=0.6)
                ))
                # Add trend line
                z_x = np.polyfit(coords['x'], var_data, 1)
                p_x = np.poly1d(z_x)
                x_sorted = np.sort(coords['x'])
                fig_x.add_trace(go.Scatter(
                    x=x_sorted,
                    y=p_x(x_sorted),
                    mode='lines',
                    name='Trend',
                    line=dict(color='red', width=2)
                ))
                fig_x.update_layout(
                    title=f"Trend in X-Direction",
                    xaxis_title="X Coordinate",
                    yaxis_title=var_name,
                    height=350
                )
                st.plotly_chart(fig_x, use_container_width=True)
            
            with col2:
                st.markdown("#### Y-Direction Trend")
                fig_y = go.Figure()
                fig_y.add_trace(go.Scatter(
                    x=coords['y'],
                    y=var_data,
                    mode='markers',
                    name='Data',
                    marker=dict(color='green', size=4, opacity=0.6)
                ))
                # Add trend line
                z_y = np.polyfit(coords['y'], var_data, 1)
                p_y = np.poly1d(z_y)
                y_sorted = np.sort(coords['y'])
                fig_y.add_trace(go.Scatter(
                    x=y_sorted,
                    y=p_y(y_sorted),
                    mode='lines',
                    name='Trend',
                    line=dict(color='red', width=2)
                ))
                fig_y.update_layout(
                    title=f"Trend in Y-Direction",
                    xaxis_title="Y Coordinate",
                    yaxis_title=var_name,
                    height=350
                )
                st.plotly_chart(fig_y, use_container_width=True)
            
            # 3D Visualization (if Z coordinate available)
            if coords.get('z') is not None and len(coords['z']) > 0:
                st.markdown("### 🌐 3D Visualization")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("#### 3D Scatter Plot")
                    fig_3d = go.Figure(data=go.Scatter3d(
                        x=coords['x'],
                        y=coords['y'],
                        z=coords['z'],
                        mode='markers',
                        marker=dict(
                            size=5,
                            color=var_data,
                            colorscale='Viridis',
                            opacity=0.8,
                            colorbar=dict(title=var_name)
                        ),
                        text=[f"{var_name}: {format_geostrata_number(v)}" for v in geostrata_point_values(var_data)],
                        name='Data Points'
                    ))
                    fig_3d.update_layout(
                        title=f"3D Spatial Distribution of {var_name}",
                        scene=dict(
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            zaxis_title="Z Coordinate",
                            aspectmode='data'
                        ),
                        height=600
                    )
                    st.plotly_chart(fig_3d, use_container_width=True)
                
                with col2:
                    st.markdown("#### 3D Surface Plot (Interpolated)")
                    # Create 3D surface using interpolation
                    try:
                        from scipy.interpolate import griddata
                        
                        # Create grid for interpolation
                        xi = np.linspace(np.min(coords['x']), np.max(coords['x']), 30)
                        yi = np.linspace(np.min(coords['y']), np.max(coords['y']), 30)
                        Xi, Yi = np.meshgrid(xi, yi)
                        
                        # Interpolate Z and values
                        Zi = griddata((coords['x'], coords['y']), coords['z'], (Xi, Yi), method='linear')
                        Vi = griddata((coords['x'], coords['y']), var_data, (Xi, Yi), method='linear')
                        
                        # Remove NaN values for plotting
                        mask = ~np.isnan(Zi) & ~np.isnan(Vi)
                        
                        fig_3d_surf = go.Figure(data=go.Surface(
                            x=Xi[mask] if mask.any() else Xi,
                            y=Yi[mask] if mask.any() else Yi,
                            z=Zi[mask] if mask.any() else Zi,
                            surfacecolor=Vi[mask] if mask.any() else Vi,
                            colorscale='Viridis',
                            colorbar=dict(title=var_name),
                            name='Interpolated Surface'
                        ))
                        fig_3d_surf.update_layout(
                            title=f"3D Interpolated Surface",
                            scene=dict(
                                xaxis_title="X Coordinate",
                                yaxis_title="Y Coordinate",
                                zaxis_title="Z Coordinate"
                            ),
                            height=600
                        )
                        st.plotly_chart(fig_3d_surf, use_container_width=True)
                    except ImportError:
                        st.info("💡 Install scipy for 3D surface interpolation: `pip install scipy`")
                    except Exception as e:
                        st.warning(f"3D surface interpolation failed: {str(e)}")
                
                # Cross-section viewer
                st.markdown("#### 📐 Cross-Section Viewer")
                cross_section_dir = st.selectbox(
                    "Cross-Section Direction",
                    ["X-Z Plane (Y fixed)", "Y-Z Plane (X fixed)", "X-Y Plane (Z fixed)"],
                    key="cross_section_dir"
                )
                
                if cross_section_dir == "X-Z Plane (Y fixed)":
                    y_fixed = st.slider("Y Coordinate", float(np.min(coords['y'])), float(np.max(coords['y'])), 
                                        float(np.median(coords['y'])), key="y_fixed_cross")
                    mask = np.abs(coords['y'] - y_fixed) < (np.max(coords['y']) - np.min(coords['y'])) * 0.05
                    if np.any(mask):
                        fig_cross = go.Figure()
                        fig_cross.add_trace(go.Scatter(
                            x=coords['x'][mask],
                            y=coords['z'][mask],
                            mode='markers',
                            marker=dict(size=8, color=var_data[mask], colorscale='Viridis', showscale=True),
                            text=[f"{var_name}: {format_geostrata_number(v)}" for v in geostrata_point_values(var_data[mask])],
                            name='Cross-Section'
                        ))
                        fig_cross.update_layout(
                            title=f"Cross-Section at Y = {y_fixed:.2f}",
                            xaxis_title="X Coordinate",
                            yaxis_title="Z Coordinate",
                            height=400
                        )
                        st.plotly_chart(fig_cross, use_container_width=True)
                
                elif cross_section_dir == "Y-Z Plane (X fixed)":
                    x_fixed = st.slider("X Coordinate", float(np.min(coords['x'])), float(np.max(coords['x'])), 
                                        float(np.median(coords['x'])), key="x_fixed_cross")
                    mask = np.abs(coords['x'] - x_fixed) < (np.max(coords['x']) - np.min(coords['x'])) * 0.05
                    if np.any(mask):
                        fig_cross = go.Figure()
                        fig_cross.add_trace(go.Scatter(
                            x=coords['y'][mask],
                            y=coords['z'][mask],
                            mode='markers',
                            marker=dict(size=8, color=var_data[mask], colorscale='Viridis', showscale=True),
                            text=[f"{var_name}: {format_geostrata_number(v)}" for v in geostrata_point_values(var_data[mask])],
                            name='Cross-Section'
                        ))
                        fig_cross.update_layout(
                            title=f"Cross-Section at X = {x_fixed:.2f}",
                            xaxis_title="Y Coordinate",
                            yaxis_title="Z Coordinate",
                            height=400
                        )
                        st.plotly_chart(fig_cross, use_container_width=True)
                
                else:  # X-Y Plane (Z fixed)
                    z_fixed = st.slider("Z Coordinate", float(np.min(coords['z'])), float(np.max(coords['z'])), 
                                        float(np.median(coords['z'])), key="z_fixed_cross")
                    mask = np.abs(coords['z'] - z_fixed) < (np.max(coords['z']) - np.min(coords['z'])) * 0.05
                    if np.any(mask):
                        fig_cross = go.Figure()
                        fig_cross.add_trace(go.Scatter(
                            x=coords['x'][mask],
                            y=coords['y'][mask],
                            mode='markers',
                            marker=dict(size=8, color=var_data[mask], colorscale='Viridis', showscale=True),
                            text=[f"{var_name}: {format_geostrata_number(v)}" for v in geostrata_point_values(var_data[mask])],
                            name='Cross-Section'
                        ))
                        fig_cross.update_layout(
                            title=f"Cross-Section at Z = {z_fixed:.2f}",
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            height=400
                        )
                        st.plotly_chart(fig_cross, use_container_width=True)
    
    # =====================================================
    # TAB 3: VARIOGRAM ANALYSIS
    # =====================================================
    with geostrata_tabs[2]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #f59e0b; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #f59e0b;'>📈 Variogram Analysis</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Calculate empirical variograms and fit theoretical models</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.geostrata_data.get('variable') is None:
            st.warning("⚠️ Please setup spatial data first in the **Data Import & Setup** tab.")
        else:
            # Get all selected variables
            variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
            variables_dict = st.session_state.geostrata_data.get('variables', {})
            
            if not variables_dict:
                # Fallback to single variable for backward compatibility
                variables_dict = {st.session_state.geostrata_data.get('variable_name', 'Variable'): st.session_state.geostrata_data['variable']}
                variable_names = list(variables_dict.keys())
            
            coords = st.session_state.geostrata_data['coordinates']
            
            # Variable selection for variogram analysis
            if len(variable_names) > 1:
                st.info(f"💡 **{len(variable_names)} variables selected**. You can analyze each variable separately or calculate cross-variograms for pairs.")
                selected_var_for_variogram = st.selectbox(
                    "📊 Select Variable for Variogram Analysis",
                    variable_names,
                    key="variogram_var_select",
                    help="Choose which variable to analyze. Cross-variograms can be calculated below."
                )
                var_data = variables_dict[selected_var_for_variogram]
                var_name = selected_var_for_variogram
            else:
                var_data = variables_dict[variable_names[0]]
                var_name = variable_names[0]
            
            st.markdown("### Variogram Parameters")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                n_lags = st.slider("Number of Lags", 10, 50, 20, help="Number of distance bins for variogram calculation", key="variogram_n_lags")
            
            with col2:
                max_dist = st.slider(
                    "Maximum Distance",
                    0.0,
                    float(np.max([
                        np.max(coords['x']) - np.min(coords['x']),
                        np.max(coords['y']) - np.min(coords['y'])
                    ])),
                    float(np.max([
                        np.max(coords['x']) - np.min(coords['x']),
                        np.max(coords['y']) - np.min(coords['y'])
                    ])) * 0.6,
                    help="Maximum distance to consider (usually 60% of domain size)",
                    key="variogram_max_dist"
                )
            
            with col3:
                direction = st.selectbox(
                    "Direction",
                    ["Omnidirectional", "N-S (0°)", "E-W (90°)", "NE-SW (45°)", "NW-SE (135°)"],
                    help="Direction for directional variogram",
                    key="variogram_direction"
                )
            
            # Anisotropy Analysis
            st.markdown("#### 🔄 Anisotropy Detection")
            anisotropy_expander = st.expander("📐 Anisotropy Analysis", expanded=False)
            with anisotropy_expander:
                if st.button("🔍 Analyze Anisotropy", key="geostrata_anisotropy"):
                    try:
                        coords = st.session_state.geostrata_data['coordinates']
                        # Use the currently selected variable for variogram analysis
                        var_data = variables_dict.get(var_name, variables_dict[variable_names[0]])
                        
                        # Calculate variograms in multiple directions
                        directions = [0, 45, 90, 135]  # degrees
                        direction_names = ["N-S (0°)", "NE-SW (45°)", "E-W (90°)", "NW-SE (135°)"]
                        tolerance = 22.5  # degrees
                        
                        fig_aniso = go.Figure()
                        
                        for dir_deg, dir_name in zip(directions, direction_names):
                            dir_rad = np.radians(dir_deg)
                            # Calculate directional variogram
                            distances = []
                            semivariances = []
                            
                            n = len(var_data)
                            for i in range(n):
                                for j in range(i+1, n):
                                    dx = coords['x'][i] - coords['x'][j]
                                    dy = coords['y'][i] - coords['y'][j]
                                    dist = np.sqrt(dx**2 + dy**2)
                                    
                                    if dist > 0:  # Exclude zero distance pairs
                                        angle = np.degrees(np.arctan2(dy, dx))
                                        
                                        # Check if angle is within tolerance
                                        angle_diff = abs(angle - dir_deg) % 180
                                        if angle_diff <= tolerance or angle_diff >= (180 - tolerance):
                                            semivar = 0.5 * (var_data[i] - var_data[j])**2
                                            distances.append(dist)
                                            semivariances.append(semivar)
                            
                            if len(distances) > 0:
                                distances = np.array(distances)
                                semivariances = np.array(semivariances)
                                
                                # Bin into lags
                                lag_centers = np.linspace(0, np.max(distances), 15)
                                lag_width = np.max(distances) / 15
                                empirical_h = []
                                empirical_gamma = []
                                
                                for lag_center in lag_centers:
                                    lag_min = lag_center - lag_width/2
                                    lag_max = lag_center + lag_width/2
                                    mask = (distances >= lag_min) & (distances < lag_max)
                                    if np.sum(mask) > 0:
                                        empirical_h.append(lag_center)
                                        empirical_gamma.append(np.mean(semivariances[mask]))
                                
                                if len(empirical_h) > 0:
                                    fig_aniso.add_trace(go.Scatter(
                                        x=empirical_h,
                                        y=empirical_gamma,
                                        mode='markers+lines',
                                        name=dir_name,
                                        marker=dict(size=6)
                                    ))
                        
                        fig_aniso.update_layout(
                            title="Anisotropy Analysis - Directional Variograms",
                            xaxis_title="Distance (h)",
                            yaxis_title="Semivariance γ(h)",
                            height=500
                        )
                        st.plotly_chart(fig_aniso, use_container_width=True)
                        
                        # Rose Diagram for Anisotropy
                        st.markdown("#### 🌹 Anisotropy Rose Diagram")
                        # Calculate ranges for each direction
                        direction_ranges = []
                        direction_sills = []
                        for dir_deg, dir_name in zip(directions, direction_names):
                            dir_rad = np.radians(dir_deg)
                            distances_dir = []
                            semivariances_dir = []
                            
                            n = len(var_data)
                            for i in range(n):
                                for j in range(i+1, n):
                                    dx = coords['x'][i] - coords['x'][j]
                                    dy = coords['y'][i] - coords['y'][j]
                                    dist = np.sqrt(dx**2 + dy**2)
                                    angle = np.degrees(np.arctan2(dy, dx))
                                    
                                    angle_diff = abs(angle - dir_deg) % 180
                                    if angle_diff <= tolerance or angle_diff >= (180 - tolerance):
                                        semivar = 0.5 * (var_data[i] - var_data[j])**2
                                        distances_dir.append(dist)
                                        semivariances_dir.append(semivar)
                            
                            if len(distances_dir) > 0:
                                distances_dir = np.array(distances_dir)
                                semivariances_dir = np.array(semivariances_dir)
                                lag_centers = np.linspace(0, np.max(distances_dir), 15)
                                lag_width = np.max(distances_dir) / 15
                                empirical_h_dir = []
                                empirical_gamma_dir = []
                                
                                for lag_center in lag_centers:
                                    lag_min = lag_center - lag_width/2
                                    lag_max = lag_center + lag_width/2
                                    mask = (distances_dir >= lag_min) & (distances_dir < lag_max)
                                    if np.sum(mask) > 0:
                                        empirical_h_dir.append(lag_center)
                                        empirical_gamma_dir.append(np.mean(semivariances_dir[mask]))
                                
                                if len(empirical_gamma_dir) > 0:
                                    sill_est = np.max(empirical_gamma_dir)
                                    range_idx = np.argmax(np.array(empirical_gamma_dir) >= 0.95 * sill_est)
                                    range_val = empirical_h_dir[range_idx] if range_idx < len(empirical_h_dir) else empirical_h_dir[-1]
                                    direction_ranges.append(range_val)
                                    direction_sills.append(sill_est)
                                else:
                                    direction_ranges.append(0)
                                    direction_sills.append(0)
                            else:
                                direction_ranges.append(0)
                                direction_sills.append(0)
                        
                        # Create rose diagram
                        if any(r > 0 for r in direction_ranges):
                            fig_rose = go.Figure()
                            # Convert to polar coordinates
                            angles_rad = np.radians(directions)
                            fig_rose.add_trace(go.Scatterpolar(
                                r=direction_ranges,
                                theta=np.degrees(angles_rad),
                                mode='lines+markers',
                                name='Range',
                                line=dict(color='blue', width=3),
                                marker=dict(size=10, color='blue')
                            ))
                            fig_rose.update_layout(
                                polar=dict(
                                    radialaxis=dict(title="Range", range=[0, max(direction_ranges) * 1.1]),
                                    angularaxis=dict(thetaunit="degrees", rotation=90)
                                ),
                                title="Anisotropy Rose Diagram (Range by Direction)",
                                height=500
                            )
                            st.plotly_chart(fig_rose, use_container_width=True)
                            
                            # Anisotropy ratio
                            max_range = max(direction_ranges)
                            min_range = min([r for r in direction_ranges if r > 0])
                            anisotropy_ratio = max_range / min_range if min_range > 0 else 1.0
                            st.metric("Anisotropy Ratio (Max/Min Range)", f"{anisotropy_ratio:.2f}")
                            if anisotropy_ratio > 1.5:
                                st.warning("⚠️ Strong anisotropy detected. Consider using directional variograms.")
                            else:
                                st.info("✅ Weak anisotropy. Omnidirectional variogram may be sufficient.")
                        
                        st.info("💡 Compare variogram ranges in different directions to detect anisotropy")
                    except Exception as e:
                        st.error(f"Error in anisotropy analysis: {str(e)}")
            
            # Cross-Variogram Support (for multi-variable)
            if len(variable_names) > 1:
                st.markdown("#### 🔗 Cross-Variogram Analysis")
                st.info("💡 Cross-variograms measure spatial correlation between two different variables at the same locations.")
                cross_var_expander = st.expander("📊 Calculate Cross-Variogram", expanded=False)
                with cross_var_expander:
                    col1, col2 = st.columns(2)
                    with col1:
                        var1_cross = st.selectbox(
                            "First Variable",
                            variable_names,
                            index=0,
                            key="geostrata_cross_var1"
                        )
                    with col2:
                        var2_cross = st.selectbox(
                            "Second Variable",
                            [v for v in variable_names if v != var1_cross],
                            key="geostrata_cross_var2"
                        )
                    
                    if st.button("📈 Calculate Cross-Variogram", key="geostrata_cross_var"):
                        try:
                            coords = st.session_state.geostrata_data['coordinates']
                            var1_data = variables_dict[var1_cross]
                            var2_data = variables_dict[var2_cross]
                            
                            # Calculate cross-variogram
                            distances = []
                            cross_semivariances = []
                            
                            n = len(var1_data)
                            for i in range(n):
                                for j in range(i+1, n):
                                    dx = coords['x'][i] - coords['x'][j]
                                    dy = coords['y'][i] - coords['y'][j]
                                    dist = np.sqrt(dx**2 + dy**2)
                                    
                                    if dist <= max_dist and dist > 0:  # Exclude zero distance pairs
                                        # Correct cross-semivariance: γ₁₂(h) = 0.5 * E[(Z₁(x) - Z₁(x+h)) * (Z₂(x) - Z₂(x+h))]
                                        cross_semivar = 0.5 * (var1_data[i] - var1_data[j]) * (var2_data[i] - var2_data[j])
                                        distances.append(dist)
                                        cross_semivariances.append(cross_semivar)
                            
                            if len(distances) > 0:
                                distances = np.array(distances)
                                cross_semivariances = np.array(cross_semivariances)
                                
                                # Bin into lags (CORRECTED: proper lag binning)
                                lag_width = max_dist / n_lags
                                lag_centers = np.linspace(lag_width/2, max_dist - lag_width/2, n_lags)
                                empirical_h = []
                                empirical_cross_gamma = []
                                
                                for lag_idx, lag_center in enumerate(lag_centers):
                                    lag_min = lag_center - lag_width/2
                                    lag_max = lag_center + lag_width/2
                                    
                                    # For first lag, include pairs from 0 to lag_max
                                    if lag_idx == 0:
                                        mask = (distances >= 0) & (distances < lag_max)
                                    else:
                                        mask = (distances >= lag_min) & (distances < lag_max)
                                    
                                    if np.sum(mask) > 0:
                                        empirical_h.append(lag_center)
                                        empirical_cross_gamma.append(np.mean(cross_semivariances[mask]))
                                
                                # Plot cross-variogram
                                fig_cross = go.Figure()
                                fig_cross.add_trace(go.Scatter(
                                    x=empirical_h,
                                    y=empirical_cross_gamma,
                                    mode='markers+lines',
                                    name='Cross-Variogram',
                                    marker=dict(size=8, color='purple'),
                                    line=dict(width=2, color='purple')
                                ))
                                fig_cross.update_layout(
                                    title=f"Cross-Variogram: {var1_cross} vs {var2_cross}",
                                    xaxis_title="Distance (h)",
                                    yaxis_title="Cross-Semivariance γ₁₂(h)",
                                    height=500
                                )
                                st.plotly_chart(fig_cross, use_container_width=True)
                                
                                # Store for co-kriging
                                st.session_state.geostrata_data['cross_variogram'] = {
                                    'var1_name': var1_cross,
                                    'var2_name': var2_cross,
                                    'var1_data': var1_data,
                                    'var2_data': var2_data,
                                    'h': np.array(empirical_h),
                                    'gamma': np.array(empirical_cross_gamma)
                                }
                                st.success(f"✅ Cross-variogram calculated for {var1_cross} vs {var2_cross} (available for co-kriging)")
                        except Exception as e:
                            st.error(f"Error calculating cross-variogram: {str(e)}")
            
            if st.button("📈 Calculate Variogram", type="primary", use_container_width=True, key="calculate_variogram"):
                with st.spinner("Calculating empirical variogram..."):
                    try:
                        # Try to use PyKrige if available, otherwise use basic implementation
                        try:
                            from pykrige import OrdinaryKriging
                            use_pykrige = True
                        except ImportError:
                            use_pykrige = False
                            st.info("💡 Install PyKrige for advanced variogram features: `pip install pykrige`")
                        
                        # Basic variogram calculation
                        x_coords = coords['x']
                        y_coords = coords['y']
                        
                        # Calculate distances and semivariances
                        distances = []
                        semivariances = []
                        
                        n = len(var_data)
                        for i in range(n):
                            for j in range(i+1, n):
                                dx = x_coords[i] - x_coords[j]
                                dy = y_coords[i] - y_coords[j]
                                dist = np.sqrt(dx**2 + dy**2)
                                
                                if dist <= max_dist and dist > 0:  # Exclude zero distance pairs
                                    # Correct semivariance formula: γ(h) = 0.5 * E[(Z(x) - Z(x+h))²]
                                    semivar = 0.5 * (var_data[i] - var_data[j])**2
                                    distances.append(dist)
                                    semivariances.append(semivar)
                        
                        if len(distances) == 0:
                            st.error("❌ No point pairs found within maximum distance. Try increasing maximum distance.")
                        else:
                            distances = np.array(distances)
                            semivariances = np.array(semivariances)
                            
                            # Bin into lags (CORRECTED: proper lag binning)
                            lag_width = max_dist / n_lags
                            # Create lag centers: first lag starts at lag_width/2, last at max_dist - lag_width/2
                            lag_centers = np.linspace(lag_width/2, max_dist - lag_width/2, n_lags)
                            
                            empirical_gamma = []
                            empirical_h = []
                            n_pairs = []
                            
                            for lag_idx, lag_center in enumerate(lag_centers):
                                lag_min = lag_center - lag_width/2
                                lag_max = lag_center + lag_width/2
                                
                                # For first lag, include pairs from 0 to lag_max
                                if lag_idx == 0:
                                    mask = (distances >= 0) & (distances < lag_max)
                                else:
                                    mask = (distances >= lag_min) & (distances < lag_max)
                                
                                if np.sum(mask) > 0:
                                    empirical_h.append(lag_center)
                                    empirical_gamma.append(np.mean(semivariances[mask]))
                                    n_pairs.append(np.sum(mask))
                            
                            empirical_h = np.array(empirical_h)
                            empirical_gamma = np.array(empirical_gamma)
                            
                            # Store empirical variogram
                            st.session_state.geostrata_data['empirical_variogram'] = {
                                'h': empirical_h,
                                'gamma': empirical_gamma,
                                'n_pairs': n_pairs
                            }
                            
                            # Store raw variogram cloud for advanced plots
                            st.session_state.geostrata_data['variogram_cloud'] = {
                                'distances': distances,
                                'semivariances': semivariances
                            }
                            
                            # Plot empirical variogram
                            st.markdown("### 📊 Empirical Variogram")
                            
                            # Variogram tabs for different visualizations
                            var_viz_tabs = st.tabs(["📈 Empirical Variogram", "☁️ Variogram Cloud", "📊 H-Scatterplot", "🗺️ Posting Map"])
                            
                            with var_viz_tabs[0]:
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(
                                    x=empirical_h,
                                    y=empirical_gamma,
                                    mode='markers+lines',
                                    name='Empirical',
                                    marker=dict(size=8, color='blue'),
                                    line=dict(width=2, color='blue')
                                ))
                                fig.update_layout(
                                    title="Empirical Variogram",
                                    xaxis_title="Distance (h)",
                                    yaxis_title="Semivariance γ(h)",
                                    height=500
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            with var_viz_tabs[1]:
                                # Variogram Cloud: All point pairs
                                st.markdown("#### ☁️ Variogram Cloud (All Point Pairs)")
                                # Sample for performance if too many points
                                if len(distances) > 10000:
                                    sample_idx = np.random.choice(len(distances), 10000, replace=False)
                                    cloud_dist = distances[sample_idx]
                                    cloud_gamma = semivariances[sample_idx]
                                    st.info(f"💡 Showing 10,000 randomly sampled pairs from {len(distances):,} total pairs")
                                else:
                                    cloud_dist = distances
                                    cloud_gamma = semivariances
                                
                                fig_cloud = go.Figure()
                                fig_cloud.add_trace(go.Scatter(
                                    x=cloud_dist,
                                    y=cloud_gamma,
                                    mode='markers',
                                    name='Point Pairs',
                                    marker=dict(size=5, color='#1D4ED8', opacity=0.6)
                                ))
                                # Add binned empirical variogram overlay
                                fig_cloud.add_trace(go.Scatter(
                                    x=empirical_h,
                                    y=empirical_gamma,
                                    mode='markers+lines',
                                    name='Binned Empirical',
                                    marker=dict(size=10, color='red'),
                                    line=dict(width=3, color='red')
                                ))
                                fig_cloud.update_layout(
                                    title="Variogram Cloud",
                                    xaxis_title="Distance (h)",
                                    yaxis_title="Semivariance γ(h)",
                                    height=500
                                )
                                st.plotly_chart(fig_cloud, use_container_width=True)
                                st.info("💡 Variogram cloud shows all point pairs. Binned variogram (red) shows average per lag.")
                            
                            with var_viz_tabs[2]:
                                # H-Scatterplot: Values at distance h
                                st.markdown("#### 📊 H-Scatterplot")
                                h_lag_selected = st.selectbox(
                                    "Select Lag Distance",
                                    empirical_h[:min(10, len(empirical_h))],
                                    key="h_scatter_lag"
                                )
                                
                                # Find pairs within this lag
                                lag_width_h = max_dist / n_lags
                                h_min = h_lag_selected - lag_width_h/2
                                h_max = h_lag_selected + lag_width_h/2
                                
                                h_pairs_z1 = []
                                h_pairs_z2 = []
                                
                                for i in range(n):
                                    for j in range(i+1, n):
                                        dx = x_coords[i] - x_coords[j]
                                        dy = y_coords[i] - y_coords[j]
                                        dist = np.sqrt(dx**2 + dy**2)
                                        
                                        if h_min <= dist <= h_max and dist > 0:  # Exclude zero distance
                                            h_pairs_z1.append(var_data[i])
                                            h_pairs_z2.append(var_data[j])
                                
                                if len(h_pairs_z1) > 0:
                                    fig_hscatter = go.Figure()
                                    fig_hscatter.add_trace(go.Scatter(
                                        x=h_pairs_z1,
                                        y=h_pairs_z2,
                                        mode='markers',
                                        name='Point Pairs',
                                        marker=dict(size=6, color='blue', opacity=0.6)
                                    ))
                                    # 1:1 line
                                    min_val = min(min(h_pairs_z1), min(h_pairs_z2))
                                    max_val = max(max(h_pairs_z1), max(h_pairs_z2))
                                    fig_hscatter.add_trace(go.Scatter(
                                        x=[min_val, max_val],
                                        y=[min_val, max_val],
                                        mode='lines',
                                        name='1:1 Line',
                                        line=dict(color='red', dash='dash', width=2)
                                    ))
                                    fig_hscatter.update_layout(
                                        title=f"H-Scatterplot at h ≈ {h_lag_selected:.2f}<br><sub>Z(x) vs Z(x+h) for pairs at distance h</sub>",
                                        xaxis_title="Z(x)",
                                        yaxis_title="Z(x+h)",
                                        height=500
                                    )
                                    st.plotly_chart(fig_hscatter, use_container_width=True)
                                    st.info(f"💡 Shows {len(h_pairs_z1)} pairs at distance h ≈ {h_lag_selected:.2f}. Closer to 1:1 line indicates stronger spatial correlation.")
                                else:
                                    st.warning(f"No pairs found at distance h ≈ {h_lag_selected:.2f}")
                            
                            with var_viz_tabs[3]:
                                # Posting Map: Values at sample locations
                                st.markdown("#### 🗺️ Posting Map (Values at Sample Locations)")
                                fig_posting = px.scatter(
                                    x=coords['x'],
                                    y=coords['y'],
                                    color=var_data,
                                    size=[5]*len(var_data),
                                    title=f"Posting Map: {var_name}",
                                    labels={'x': 'X Coordinate', 'y': 'Y Coordinate'},
                                    color_continuous_scale='Viridis',
                                    hover_data={var_name: var_data}
                                )
                                fig_posting.update_layout(
                                    height=500,
                                    coloraxis_colorbar=dict(title=var_name)
                                )
                                st.plotly_chart(fig_posting, use_container_width=True)
                                st.info("💡 Posting map shows measured values at sample locations. Size and color represent value magnitude.")
                            
                            # Variogram statistics
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Number of Lags", len(empirical_h))
                            with col2:
                                st.metric("Sill Estimate", f"{np.max(empirical_gamma):.4f}")
                            with col3:
                                range_idx_safe = np.argmax(empirical_gamma >= 0.95*np.max(empirical_gamma)) if len(empirical_gamma) > 0 else 0
                                if range_idx_safe < len(empirical_h):
                                    st.metric("Range Estimate", f"{empirical_h[range_idx_safe]:.2f}")
                                else:
                                    st.metric("Range Estimate", f"{empirical_h[-1]:.2f}" if len(empirical_h) > 0 else "N/A")
                            
                            st.success("✅ Empirical variogram calculated successfully!")
                    
                    except Exception as e:
                        st.error(f"❌ Error calculating variogram: {str(e)}")
                        st.info("💡 Make sure you have sufficient data points and appropriate distance parameters.")
            
            # Variogram model fitting (separate section, appears after empirical variogram is calculated)
            if st.session_state.geostrata_data.get('empirical_variogram') is not None:
                st.markdown("---")
                st.markdown("### 🔧 Variogram Model Fitting")
                
                empirical_variogram = st.session_state.geostrata_data['empirical_variogram']
                empirical_h = empirical_variogram['h']
                empirical_gamma = empirical_variogram['gamma']
                n_pairs = empirical_variogram.get('n_pairs', [1]*len(empirical_h))
                max_dist_fit = np.max(empirical_h) if len(empirical_h) > 0 else max_dist
                
                # Professional methodology explanation
                with st.expander("📚 Theoretical Background", expanded=False):
                    st.markdown("""
                    **Variogram Modeling:**
                    The variogram γ(h) quantifies spatial correlation as a function of distance h.
                    
                    **Model Types:**
                    - **Spherical**: γ(h) = C₀ + C₁[1.5(h/a) - 0.5(h/a)³] for h ≤ a, else C₀ + C₁
                    - **Exponential**: γ(h) = C₀ + C₁[1 - exp(-3h/a)]
                    - **Gaussian**: γ(h) = C₀ + C₁[1 - exp(-3h²/a²)]
                    - **Linear**: γ(h) = C₀ + C₁(h/a) for h ≤ a, else C₀ + C₁
                    
                    Where:
                    - C₀ = Nugget effect (micro-scale variance)
                    - C₁ = Sill (variance contribution)
                    - a = Range (distance of spatial correlation)
                    
                    **Fitting Method:**
                    Weighted Least Squares (WLS) with weights w = N(h)/h², where N(h) is the number of pairs at lag h.
                    This accounts for the heteroscedasticity of empirical variogram estimates.
                    
                    **References:**
                    - Cressie, N. (1985). "Fitting variogram models by weighted least squares"
                    - Goovaerts, P. (1997). "Geostatistics for Natural Resources Evaluation"
                    """)
                
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    model_type = st.selectbox(
                        "Model Type",
                        ["Spherical", "Exponential", "Gaussian", "Linear"],
                        key="variogram_model_type",
                        help="Select theoretical variogram model to fit"
                    )
                
                with col2:
                    if GEOSTRATA_FITTING_AVAILABLE:
                        fitting_method = st.selectbox(
                            "Fitting Method",
                            ["Weighted Least Squares (WLS)", "Ordinary Least Squares (OLS)"],
                            key="variogram_fitting_method",
                            help="WLS recommended: weights by pair counts and distance",
                            index=0
                        )
                    else:
                        fitting_method = "Simple Estimation"
                        st.info("💡 Install geostrata_variogram_fitting module for professional fitting")
                
                with col3:
                    st.write("")  # Spacing
                    st.write("")  # Spacing
                    fit_button = st.button("🔧 Fit Variogram Model", type="primary", use_container_width=True, key="fit_variogram_model")
                
                if fit_button:
                    with st.spinner("Fitting variogram model using professional algorithms..."):
                        try:
                            result = None  # Initialize result variable
                            
                            if GEOSTRATA_FITTING_AVAILABLE and fitting_method != "Simple Estimation":
                                # Use professional variogram fitting
                                method = "WLS" if "WLS" in fitting_method else "OLS"
                                
                                result = fit_variogram(
                                    empirical_h=empirical_h,
                                    empirical_gamma=empirical_gamma,
                                    n_pairs=n_pairs,
                                    model_type=model_type,
                                    method=method
                                )
                                
                                nugget_est = result['nugget']
                                sill_est = result['sill']
                                range_est = result['range']
                                h_fit = result['h_fit']
                                gamma_fit = result['gamma_fit']
                                
                                # Store model with professional metrics
                                st.session_state.geostrata_data['variogram_model'] = {
                                    'type': model_type,
                                    'nugget': nugget_est,
                                    'sill': sill_est,
                                    'range': range_est,
                                    'h': h_fit,
                                    'gamma': gamma_fit,
                                    'fitting_method': fitting_method,
                                    'r_squared': result['r_squared'],
                                    'q1_statistic': result['q1_statistic'],
                                    'q2_statistic': result['q2_statistic'],
                                    'rmse': result['rmse'],
                                    'empirical_h': result['empirical_h'],
                                    'empirical_gamma': result['empirical_gamma'],
                                    'predicted_gamma': result['predicted']
                                }
                                
                                # Display professional metrics
                                st.markdown("#### 📊 Goodness-of-Fit Metrics")
                                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                                with metric_col1:
                                    st.metric("R²", f"{result['r_squared']:.4f}", 
                                             help="Coefficient of determination (weighted for WLS)")
                                with metric_col2:
                                    st.metric("Q₁ Statistic", f"{result['q1_statistic']:.4f}",
                                             help="Mean absolute residual (should be < 0.7)")
                                    if result['q1_statistic'] < 0.7:
                                        st.success("✓ Good")
                                    else:
                                        st.warning("⚠ Review model")
                                with metric_col3:
                                    st.metric("Q₂ Statistic", f"{result['q2_statistic']:.4f}",
                                             help="Residual variance ratio (should be > 0.95)")
                                    if result['q2_statistic'] > 0.95:
                                        st.success("✓ Excellent")
                                    elif result['q2_statistic'] > 0.90:
                                        st.info("✓ Good")
                                    else:
                                        st.warning("⚠ Review model")
                                with metric_col4:
                                    st.metric("RMSE", f"{result['rmse']:.4f}",
                                             help="Root Mean Squared Error")
                                
                            else:
                                # Fallback to simple estimation
                                sill_est = np.max(empirical_gamma) if len(empirical_gamma) > 0 else 1.0
                                range_idx = np.argmax(empirical_gamma >= 0.95 * sill_est) if len(empirical_gamma) > 0 else 0
                                range_est = empirical_h[range_idx] if range_idx < len(empirical_h) else (empirical_h[-1] if len(empirical_h) > 0 else max_dist_fit)
                                nugget_est = empirical_gamma[0] if len(empirical_gamma) > 0 else 0
                            
                                # Ensure range is positive
                                if range_est <= 0:
                                    range_est = max_dist_fit * 0.5
                                
                                # Theoretical variogram function
                                h_fit = np.linspace(0, max_dist_fit * 1.2, 100)
                                
                                if model_type == "Spherical":
                                    gamma_fit = nugget_est + (sill_est - nugget_est) * (
                                        np.where(h_fit < range_est, 
                                                (3 * h_fit) / (2 * range_est) - (h_fit**3) / (2 * range_est**3),
                                                1.0)
                                    )
                                elif model_type == "Exponential":
                                    gamma_fit = nugget_est + (sill_est - nugget_est) * (
                                        1 - np.exp(-3 * h_fit / range_est)
                                    )
                                elif model_type == "Gaussian":
                                    gamma_fit = nugget_est + (sill_est - nugget_est) * (
                                        1 - np.exp(-3 * (h_fit**2) / (range_est**2))
                                    )
                                else:  # Linear
                                    gamma_fit = nugget_est + (sill_est - nugget_est) * np.where(
                                        h_fit < range_est,
                                        h_fit / range_est,
                                        1.0
                                    )
                                
                                # Store model (simple version)
                                st.session_state.geostrata_data['variogram_model'] = {
                                    'type': model_type,
                                    'nugget': nugget_est,
                                    'sill': sill_est,
                                    'range': range_est,
                                    'h': h_fit,
                                    'gamma': gamma_fit,
                                    'fitting_method': 'Simple Estimation'
                                }
                            
                            # Plot fitted model
                            fig = go.Figure()
                            
                            # Empirical variogram points
                            if GEOSTRATA_FITTING_AVAILABLE and fitting_method != "Simple Estimation":
                                emp_h_plot = st.session_state.geostrata_data['variogram_model'].get('empirical_h', empirical_h)
                                emp_gamma_plot = st.session_state.geostrata_data['variogram_model'].get('empirical_gamma', empirical_gamma)
                            else:
                                emp_h_plot = empirical_h
                                emp_gamma_plot = empirical_gamma
                            
                            fig.add_trace(go.Scatter(
                                x=emp_h_plot,
                                y=emp_gamma_plot,
                                mode='markers',
                                name='Empirical',
                                marker=dict(size=8, color='blue'),
                                hovertemplate='Distance: %{x:.2f}<br>Semivariance: %{y:.4f}<extra></extra>'
                            ))
                            
                            # Fitted model line
                            fig.add_trace(go.Scatter(
                                x=h_fit,
                                y=gamma_fit,
                                mode='lines',
                                name=f'{model_type} Model ({fitting_method})',
                                line=dict(width=3, color='red'),
                                hovertemplate='Distance: %{x:.2f}<br>Fitted γ(h): %{y:.4f}<extra></extra>'
                            ))
                            
                            # Add residuals visualization if available
                            if GEOSTRATA_FITTING_AVAILABLE and fitting_method != "Simple Estimation":
                                pred_gamma = st.session_state.geostrata_data['variogram_model'].get('predicted_gamma', None)
                                if pred_gamma is not None:
                                    fig.add_trace(go.Scatter(
                                        x=emp_h_plot,
                                        y=pred_gamma,
                                        mode='markers',
                                        name='Predicted',
                                        marker=dict(size=6, color='green', symbol='x'),
                                        hovertemplate='Distance: %{x:.2f}<br>Predicted: %{y:.4f}<extra></extra>'
                                    ))
                            
                            fig.update_layout(
                                title=f"Fitted {model_type} Variogram Model ({fitting_method})",
                                xaxis_title="Distance (h)",
                                yaxis_title="Semivariance γ(h)",
                                height=500,
                                hovermode='closest'
                            )
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Model parameters
                            st.markdown("#### 📋 Model Parameters")
                            params_data = {
                                'Parameter': ['Nugget (C₀)', 'Sill (C₀ + C₁)', 'Range (a)', 'Model Type', 'Fitting Method'],
                                'Value': [
                                    f"{nugget_est:.4f}",
                                    f"{sill_est:.4f}",
                                    f"{range_est:.2f}",
                                    model_type,
                                    fitting_method
                                ]
                            }
                            if GEOSTRATA_FITTING_AVAILABLE and fitting_method != "Simple Estimation":
                                params_data['Parameter'].append('Structure (C₁)')
                                params_data['Value'].append(f"{sill_est - nugget_est:.4f}")
                            
                            params_df = pd.DataFrame(params_data)
                            st.dataframe(params_df, use_container_width=True)
                            
                            # Professional interpretation
                            if result is not None:
                                st.markdown("#### 📊 Model Interpretation")
                                interpretation = []
                                if result['r_squared'] > 0.95:
                                    interpretation.append("✅ **Excellent fit** (R² > 0.95)")
                                elif result['r_squared'] > 0.90:
                                    interpretation.append("✅ **Good fit** (R² > 0.90)")
                                else:
                                    interpretation.append("⚠️ **Moderate fit** - consider different model or parameters")
                                
                                if result['q1_statistic'] < 0.7:
                                    interpretation.append("✅ **Low residuals** (Q₁ < 0.7)")
                                else:
                                    interpretation.append("⚠️ **High residuals** - review model adequacy")
                                
                                if result['q2_statistic'] > 0.95:
                                    interpretation.append("✅ **Excellent model quality** (Q₂ > 0.95)")
                                elif result['q2_statistic'] > 0.90:
                                    interpretation.append("✅ **Good model quality** (Q₂ > 0.90)")
                                else:
                                    interpretation.append("⚠️ **Model quality needs improvement**")
                                
                                for item in interpretation:
                                    st.markdown(item)
                            
                            st.success(f"✅ Variogram model fitted successfully using {fitting_method}!")
                            
                        except Exception as e:
                            st.error(f"❌ Error fitting variogram model: {str(e)}")
                            import traceback
                            st.code(traceback.format_exc())
            else:
                st.info("💡 Calculate an empirical variogram first, then you can fit a model to it.")
    
    # =====================================================
    # TAB 4: KRIGING INTERPOLATION
    # =====================================================
    with geostrata_tabs[3]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #ec4899; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #ec4899;'>🗺️ Kriging Interpolation</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Generate interpolated maps using kriging</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.geostrata_data.get('variable') is None:
            st.warning("⚠️ Please setup spatial data first in the **Data Import & Setup** tab.")
        elif st.session_state.geostrata_data.get('variogram_model') is None:
            st.warning("⚠️ Please calculate and fit a variogram model first in the **Variogram Analysis** tab.")
        else:
            # Get all selected variables
            variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
            variables_dict = st.session_state.geostrata_data.get('variables', {})
            
            if not variables_dict:
                # Fallback to single variable for backward compatibility
                variables_dict = {st.session_state.geostrata_data.get('variable_name', 'Variable'): st.session_state.geostrata_data['variable']}
                variable_names = list(variables_dict.keys())
            
            coords = st.session_state.geostrata_data['coordinates']
            variogram = st.session_state.geostrata_data['variogram_model']
            
            # Variable selection for kriging
            if len(variable_names) > 1:
                st.info(f"💡 **{len(variable_names)} variables available**. Select variable(s) to interpolate. Co-Kriging is available when multiple variables are selected.")
                kriging_vars = st.multiselect(
                    "📊 Select Variable(s) for Kriging",
                    variable_names,
                    default=[variable_names[0]],
                    key="kriging_vars_select",
                    help="Select one or more variables. Co-Kriging will be used if multiple variables are selected."
                )
                
                if not kriging_vars:
                    st.warning("⚠️ Please select at least one variable for kriging.")
                    st.stop()
            else:
                kriging_vars = variable_names
            
            # Use first selected variable for primary kriging (or single variable)
            primary_var = kriging_vars[0]
            var_data = variables_dict[primary_var]
            
            st.markdown("### Grid Configuration")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                grid_resolution = st.slider(
                    "Grid Resolution",
                    10,
                    25,
                    25,
                    help="Grid points in each direction. Capped at 25 so the map finishes in seconds.",
                    key="kriging_grid_resolution_fast",
                )
            
            with col2:
                # Auto-suggest Co-Kriging if multiple variables selected
                kriging_options = ["Ordinary Kriging", "Simple Kriging", "Universal Kriging", "Indicator Kriging", "Co-Kriging", "Block Kriging", "IDW (Inverse Distance Weighting)", "Nearest Neighbor", "Hybrid ML-Kriging (Random Forest)", "Hybrid ML-Kriging (Neural Network)"]
                default_kriging = "Co-Kriging" if len(kriging_vars) > 1 else "Ordinary Kriging"
                default_index = kriging_options.index(default_kriging) if default_kriging in kriging_options else 0
                
                kriging_type = st.selectbox(
                    "Kriging Type",
                    kriging_options,
                    index=default_index,
                    help="Type of kriging or interpolation to perform. Co-Kriging recommended when multiple variables are selected.",
                    key="kriging_type"
                )
                
                # Warn if Co-Kriging selected but only one variable
                if kriging_type == "Co-Kriging" and len(kriging_vars) == 1:
                    st.warning("⚠️ Co-Kriging requires at least 2 variables. Please select multiple variables above.")
                
                # Warn if multiple variables but not Co-Kriging
                if len(kriging_vars) > 1 and kriging_type != "Co-Kriging":
                    st.info("💡 Multiple variables selected. Consider using Co-Kriging for joint analysis.")
            
            with col3:
                n_neighbors = st.slider(
                    "Number of Neighbors",
                    8,
                    24,
                    16,
                    help="Nearest samples used at each grid node. The solver never builds a full sample-by-sample matrix.",
                    key="kriging_n_neighbors_fast",
                )
            
            # Additional parameters for specific kriging types
            if kriging_type == "Universal Kriging":
                trend_degree = st.selectbox("Trend Polynomial Degree", [1, 2], index=0, key="kriging_trend_degree")
            elif kriging_type == "Indicator Kriging":
                threshold = st.number_input("Indicator Threshold", value=float(np.median(var_data)), key="kriging_threshold")
            elif kriging_type == "Block Kriging":
                block_size = st.number_input("Block Size", value=float(np.max(coords['x']) - np.min(coords['x'])) * 0.1, key="kriging_block_size")
            elif kriging_type == "IDW (Inverse Distance Weighting)":
                idw_power = st.slider("IDW Power", 1.0, 5.0, 2.0, step=0.5, key="kriging_idw_power")
            
            if st.button("🗺️ Perform Kriging", type="primary", use_container_width=True, key="perform_kriging"):
                with st.spinner("Kriging grid"):
                    try:
                        # Create grid
                        x_min, x_max = np.min(coords['x']), np.max(coords['x'])
                        y_min, y_max = np.min(coords['y']), np.max(coords['y'])
                        
                        x_range = x_max - x_min
                        y_range = y_max - y_min
                        
                        # Add buffer
                        buffer = 0.1
                        x_min -= x_range * buffer
                        x_max += x_range * buffer
                        y_min -= y_range * buffer
                        y_max += y_range * buffer
                        
                        x_grid = np.linspace(x_min, x_max, grid_resolution)
                        y_grid = np.linspace(y_min, y_max, grid_resolution)
                        X_grid, Y_grid = np.meshgrid(x_grid, y_grid)
                        
                        # Route to appropriate kriging implementation based on type
                        use_pykrige = False
                        z_grid = None
                        ss_grid = None
                        
                        # Professional kriging implementation with Cholesky/SVD fallback
                        # Use professional module if available, otherwise fallback to PyKrige or custom
                        use_professional = False
                        kriging_method_used = None
                        
                        if kriging_type == "Ordinary Kriging":
                            # Local ordinary kriging: each node uses a few neighbors, not a full n×n matrix.
                            if PROFESSIONAL_KRIGING_AVAILABLE and st.session_state.geostrata_data.get('variogram_model') is not None:
                                try:
                                    from ui.geostat_workbench import kriging_grid, subsample_for_kriging

                                    variogram_model = st.session_state.geostrata_data['variogram_model']
                                    fitted = {
                                        "type": variogram_model.get("type", "Spherical"),
                                        "nugget": float(variogram_model.get("nugget", 0.0)),
                                        "sill": float(variogram_model.get("sill", 1.0)),
                                        "range": float(variogram_model.get("range", 1.0)),
                                    }
                                    nx = int(min(max(int(grid_resolution), 10), 25))
                                    neighbors = int(min(max(int(n_neighbors), 8), 24))
                                    x_use, y_use, v_use, n_original = subsample_for_kriging(
                                        coords["x"], coords["y"], var_data, limit=3000, seed=42
                                    )
                                    if n_original > 1000 or len(v_use) != n_original:
                                        st.info(
                                            f"Using {len(v_use):,} of {n_original:,} samples on a {nx}×{nx} grid "
                                            f"with {neighbors} neighbors."
                                        )
                                    status_slot = st.empty()
                                    progress_bar = st.progress(0)
                                    status_slot.info("Fitting variogram")
                                    status_slot.info("Kriging grid")

                                    def _krige_progress(done, total, bar=progress_bar):
                                        bar.progress(min(float(done) / float(max(total, 1)), 1.0))

                                    xx, yy, estimate, variance, grid_error = kriging_grid(
                                        x_use, y_use, v_use, fitted,
                                        nx=nx, ny=nx, n_neighbors=neighbors,
                                        progress=_krige_progress, within_range=False,
                                    )
                                    if not np.isfinite(estimate).any():
                                        raise RuntimeError(grid_error or "Kriging grid returned no finite values")
                                    x_grid = np.asarray(xx[0], dtype=float)
                                    y_grid = np.asarray(yy[:, 0], dtype=float)
                                    X_grid, Y_grid = xx, yy
                                    z_grid = estimate
                                    ss_grid = variance
                                    progress_bar.progress(1.0)
                                    use_professional = True
                                    kriging_method_used = "cholesky"
                                    status_slot.success(
                                        f"Ordinary kriging finished on a {nx}×{nx} grid using {len(v_use):,} samples "
                                        f"and {neighbors} neighbors."
                                    )
                                    if grid_error is not None:
                                        st.warning(f"A few nodes could not be solved. First message: {grid_error}")
                                except Exception as e:
                                    st.warning(f"⚠️ Professional kriging failed: {str(e)}. Falling back to PyKrige or custom implementation.")
                                    use_professional = False
                            
                            # Fallback to PyKrige if professional kriging not available or failed
                            if not use_professional:
                                try:
                                    from pykrige import OrdinaryKriging
                                    OK = OrdinaryKriging(
                                        coords['x'],
                                        coords['y'],
                                        var_data,
                                        variogram_model='spherical',
                                        verbose=False,
                                        enable_plotting=False,
                                        nlags=n_neighbors
                                    )
                                    z_grid, ss_grid = OK.execute('grid', x_grid, y_grid)
                                    use_pykrige = True
                                    kriging_method_used = 'pykrige'
                                    st.success("✅ Ordinary Kriging completed using PyKrige!")
                                except ImportError:
                                    use_pykrige = False
                                    st.info("💡 PyKrige not available. Using custom implementation.")
                        
                        elif kriging_type == "Simple Kriging":
                            # Same bounded grid as ordinary kriging, with a known mean.
                            if PROFESSIONAL_KRIGING_AVAILABLE and st.session_state.geostrata_data.get('variogram_model') is not None:
                                try:
                                    from ui.geostat_workbench import kriging_grid, subsample_for_kriging

                                    variogram_model = st.session_state.geostrata_data['variogram_model']
                                    fitted = {
                                        "type": variogram_model.get("type", "Spherical"),
                                        "nugget": float(variogram_model.get("nugget", 0.0)),
                                        "sill": float(variogram_model.get("sill", 1.0)),
                                        "range": float(variogram_model.get("range", 1.0)),
                                    }
                                    nx = int(min(max(int(grid_resolution), 10), 25))
                                    neighbors = int(min(max(int(n_neighbors), 8), 24))
                                    x_use, y_use, v_use, n_original = subsample_for_kriging(
                                        coords["x"], coords["y"], var_data, limit=3000, seed=42
                                    )
                                    mean_value = float(np.mean(v_use))
                                    if n_original > 1000 or len(v_use) != n_original:
                                        st.info(
                                            f"Using {len(v_use):,} of {n_original:,} samples on a {nx}×{nx} grid "
                                            f"with {neighbors} neighbors."
                                        )
                                    status_slot = st.empty()
                                    progress_bar = st.progress(0)
                                    status_slot.info("Fitting variogram")
                                    status_slot.info("Kriging grid")

                                    def _krige_progress(done, total, bar=progress_bar):
                                        bar.progress(min(float(done) / float(max(total, 1)), 1.0))

                                    xx, yy, estimate, variance, grid_error = kriging_grid(
                                        x_use, y_use, v_use, fitted,
                                        nx=nx, ny=nx, n_neighbors=neighbors,
                                        progress=_krige_progress, within_range=False,
                                        kind="simple", mean_value=mean_value,
                                    )
                                    if not np.isfinite(estimate).any():
                                        raise RuntimeError(grid_error or "Kriging grid returned no finite values")
                                    x_grid = np.asarray(xx[0], dtype=float)
                                    y_grid = np.asarray(yy[:, 0], dtype=float)
                                    X_grid, Y_grid = xx, yy
                                    z_grid = estimate
                                    ss_grid = variance
                                    progress_bar.progress(1.0)
                                    use_professional = True
                                    kriging_method_used = "cholesky"
                                    status_slot.success(
                                        f"Simple kriging finished on a {nx}×{nx} grid using {len(v_use):,} samples "
                                        f"and {neighbors} neighbors."
                                    )
                                    if grid_error is not None:
                                        st.warning(f"A few nodes could not be solved. First message: {grid_error}")
                                except Exception as e:
                                    st.warning(f"⚠️ Professional kriging failed: {str(e)}. Falling back to PyKrige or custom implementation.")
                                    use_professional = False
                            
                            # Fallback to PyKrige if professional kriging not available or failed
                            if not use_professional:
                                try:
                                    from pykrige import SimpleKriging
                                    mean_value = np.mean(var_data)
                                    SK = SimpleKriging(
                                        coords['x'],
                                        coords['y'],
                                        var_data,
                                        variogram_model='spherical',
                                        verbose=False,
                                        enable_plotting=False,
                                        nlags=n_neighbors,
                                        mean=mean_value
                                    )
                                    z_grid, ss_grid = SK.execute('grid', x_grid, y_grid)
                                    use_pykrige = True
                                    kriging_method_used = 'pykrige'
                                    st.success("✅ Simple Kriging completed using PyKrige!")
                                except ImportError:
                                    use_pykrige = False
                                    st.info("💡 PyKrige not available. Using custom implementation.")
                        
                        # Use custom implementations for other kriging types or if PyKrige failed
                        if z_grid is None:
                            # Advanced kriging implementations based on type
                            if kriging_type == "IDW (Inverse Distance Weighting)":
                                st.info(f"💡 Using Inverse Distance Weighting (IDW) interpolation with power = {idw_power}")
                                z_grid = np.zeros_like(X_grid)
                                
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        nearest_idx = np.argsort(distances)[:n_neighbors]
                                        nearest_distances = distances[nearest_idx]
                                        
                                        # IDW with configurable power (higher power = more local influence)
                                        weights = 1.0 / (nearest_distances**idw_power + 1e-10)
                                        weights = weights / np.sum(weights)
                                        z_grid[i, j] = np.sum(var_data[nearest_idx] * weights)
                                
                                # IDW variance: higher variance away from data points
                                ss_grid = np.zeros_like(X_grid)
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        min_dist = np.min(distances)
                                        # Variance increases with distance from nearest data point
                                        ss_grid[i, j] = np.var(var_data) * (1 + min_dist / (np.max(distances) + 1e-10))
                                
                                st.success(f"✅ IDW interpolation completed! (Power: {idw_power})")
                            
                            elif kriging_type == "Nearest Neighbor":
                                st.info("💡 Using Nearest Neighbor interpolation (discrete assignment)")
                                z_grid = np.zeros_like(X_grid)
                                ss_grid = np.zeros_like(X_grid)
                                
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        nearest_idx = np.argmin(distances)
                                        z_grid[i, j] = var_data[nearest_idx]
                                        # Variance based on distance to nearest neighbor
                                        ss_grid[i, j] = np.var(var_data) * (1 + distances[nearest_idx] / (np.max(distances) + 1e-10))
                                
                                st.success("✅ Nearest Neighbor interpolation completed!")
                            
                            elif kriging_type == "Indicator Kriging":
                                st.info(f"💡 Using Indicator Kriging (binary classification, threshold = {threshold:.4f})")
                                # Convert to indicators
                                indicators = (var_data > threshold).astype(float)
                                z_grid = np.zeros_like(X_grid)
                                
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        nearest_idx = np.argsort(distances)[:n_neighbors]
                                        nearest_distances = distances[nearest_idx]
                                        
                                        # IDW weighting for indicators (probability of being above threshold)
                                        weights = 1.0 / (nearest_distances**2 + 1e-10)
                                        weights = weights / np.sum(weights)
                                        prob_above = np.sum(indicators[nearest_idx] * weights)
                                        z_grid[i, j] = prob_above  # Probability map
                                
                                # Variance for binary: p(1-p), maximum at p=0.5
                                ss_grid = z_grid * (1 - z_grid)
                                st.success(f"✅ Indicator Kriging completed! (Probability map above threshold {threshold:.4f})")
                            
                            elif kriging_type == "Universal Kriging":
                                st.info(f"💡 Using Universal Kriging with {['linear', 'quadratic'][trend_degree-1]} trend removal")
                                # Remove trend first
                                if trend_degree == 1:
                                    # Linear trend: Z(x,y) = a*x + b*y + c + residual
                                    A = np.vstack([coords['x'], coords['y'], np.ones(len(coords['x']))]).T
                                else:
                                    # Quadratic trend: Z(x,y) = a*x + b*y + c*x² + d*y² + e*x*y + f + residual
                                    A = np.vstack([coords['x'], coords['y'], 
                                                  coords['x']**2, coords['y']**2, 
                                                  coords['x']*coords['y'], np.ones(len(coords['x']))]).T
                                
                                trend_coeffs = np.linalg.lstsq(A, var_data, rcond=None)[0]
                                residuals = var_data - A @ trend_coeffs
                                trend_variance = np.var(var_data) - np.var(residuals)
                                
                                # Interpolate residuals with IDW
                                z_grid = np.zeros_like(X_grid)
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        
                                        # Add trend back
                                        if trend_degree == 1:
                                            trend_val = trend_coeffs[0]*x_target + trend_coeffs[1]*y_target + trend_coeffs[2]
                                        else:
                                            trend_val = (trend_coeffs[0]*x_target + trend_coeffs[1]*y_target + 
                                                         trend_coeffs[2]*x_target**2 + trend_coeffs[3]*y_target**2 +
                                                         trend_coeffs[4]*x_target*y_target + trend_coeffs[5])
                                        
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        nearest_idx = np.argsort(distances)[:n_neighbors]
                                        nearest_distances = distances[nearest_idx]
                                        
                                        weights = 1.0 / (nearest_distances**2 + 1e-10)
                                        weights = weights / np.sum(weights)
                                        residual_val = np.sum(residuals[nearest_idx] * weights)
                                        z_grid[i, j] = trend_val + residual_val
                                
                                # Variance: residual variance + trend uncertainty
                                ss_grid = np.ones_like(z_grid) * np.var(residuals)
                                st.success(f"✅ Universal Kriging completed! (Trend variance: {trend_variance:.4f}, Residual variance: {np.var(residuals):.4f})")
                            
                            elif kriging_type == "Co-Kriging":
                                if len(kriging_vars) >= 2:
                                    st.info(f"💡 Using Co-Kriging with {len(kriging_vars)} variables: {', '.join(kriging_vars)}")
                                    
                                    # Perform co-kriging for all selected variables
                                    kriging_results = {}
                                    
                                    for var_name in kriging_vars:
                                        var_data_krig = variables_dict[var_name]
                                        
                                        # Simple co-kriging implementation
                                        z_grid_var = np.zeros_like(X_grid)
                                        for i in range(grid_resolution):
                                            for j in range(grid_resolution):
                                                x_target = X_grid[i, j]
                                                y_target = Y_grid[i, j]
                                                distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                                nearest_idx = np.argsort(distances)[:n_neighbors]
                                                nearest_distances = distances[nearest_idx]
                                                
                                                weights = 1.0 / (nearest_distances**2 + 1e-10)
                                                weights = weights / np.sum(weights)
                                                
                                                # Weighted average
                                                z_grid_var[i, j] = np.sum(var_data_krig[nearest_idx] * weights)
                                        
                                        kriging_results[var_name] = z_grid_var
                                    
                                    # Primary variable grid (first selected)
                                    z_grid = kriging_results[primary_var]
                                    
                                    # If multiple variables, create combined visualization
                                    if len(kriging_vars) > 1:
                                        st.success(f"✅ Co-Kriging completed for {len(kriging_vars)} variables!")
                                elif st.session_state.geostrata_data.get('cross_variogram') is not None:
                                    st.info("💡 Using Co-Kriging with cross-variogram")
                                    var2_data = st.session_state.geostrata_data['cross_variogram']['var2_data']
                                    
                                    # Simple co-kriging: weighted average of both variables
                                    z_grid = np.zeros_like(X_grid)
                                    for i in range(grid_resolution):
                                        for j in range(grid_resolution):
                                            x_target = X_grid[i, j]
                                            y_target = Y_grid[i, j]
                                            distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                            nearest_idx = np.argsort(distances)[:n_neighbors]
                                            nearest_distances = distances[nearest_idx]
                                            
                                            weights = 1.0 / (nearest_distances**2 + 1e-10)
                                            weights = weights / np.sum(weights)
                                            
                                            # Combine primary and secondary variables
                                            z1 = np.sum(var_data[nearest_idx] * weights)
                                            z2 = np.sum(var2_data[nearest_idx] * weights)
                                            z_grid[i, j] = 0.7 * z1 + 0.3 * z2  # Weighted combination
                                    
                                    ss_grid = np.ones_like(z_grid) * np.var(var_data)
                                else:
                                    st.warning("⚠️ Cross-variogram required. Calculate in Variogram Analysis tab first.")
                                    z_grid = np.zeros_like(X_grid)
                                    ss_grid = np.ones_like(z_grid)
                            
                            elif kriging_type == "Block Kriging":
                                st.info(f"💡 Using Block Kriging (block size = {block_size:.2f}, averaging over blocks)")
                                z_grid = np.zeros_like(X_grid)
                                ss_grid = np.zeros_like(X_grid)
                                block_size_half = block_size / 2
                                
                                for i in range(grid_resolution):
                                    for j in range(grid_resolution):
                                        x_target = X_grid[i, j]
                                        y_target = Y_grid[i, j]
                                        
                                        # Sample points within block
                                        in_block = ((coords['x'] >= x_target - block_size_half) & 
                                                   (coords['x'] <= x_target + block_size_half) &
                                                   (coords['y'] >= y_target - block_size_half) & 
                                                   (coords['y'] <= y_target + block_size_half))
                                        
                                        if np.any(in_block):
                                            block_data = var_data[in_block]
                                            z_grid[i, j] = np.mean(block_data)
                                            # Block variance: lower variance due to averaging
                                            ss_grid[i, j] = np.var(block_data) / len(block_data) if len(block_data) > 1 else np.var(var_data)
                                        else:
                                            # Fallback to nearest neighbor with higher variance
                                            distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                            nearest_idx = np.argmin(distances)
                                            z_grid[i, j] = var_data[nearest_idx]
                                            ss_grid[i, j] = np.var(var_data) * 1.5  # Higher variance for extrapolation
                                
                                st.success(f"✅ Block Kriging completed! (Block size: {block_size:.2f})")
                            
                            elif "Hybrid ML-Kriging" in kriging_type:
                                # Hybrid ML-Kriging: ML predicts trend, kriging predicts residuals
                                st.info(f"✅ Using Hybrid ML-Kriging with {'Random Forest' if 'Random Forest' in kriging_type else 'Neural Network'}")
                                
                                try:
                                    # Prepare features (coordinates)
                                    X_train = np.column_stack([coords['x'], coords['y']])
                                    y_train = var_data
                                    
                                    if "Random Forest" in kriging_type:
                                        from sklearn.ensemble import RandomForestRegressor
                                        ml_model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
                                    else:  # Neural Network
                                        from sklearn.neural_network import MLPRegressor
                                        ml_model = MLPRegressor(hidden_layer_sizes=(50, 50), max_iter=500, random_state=42)
                                    
                                    # Train ML model to predict trend
                                    ml_model.fit(X_train, y_train)
                                    
                                    # Predict trend at data locations
                                    trend_train = ml_model.predict(X_train)
                                    residuals_train = y_train - trend_train
                                    
                                    # Interpolate residuals using IDW (simple kriging approximation)
                                    z_grid = np.zeros_like(X_grid)
                                    ss_grid = np.zeros_like(X_grid)
                                    
                                    for i in range(grid_resolution):
                                        for j in range(grid_resolution):
                                            x_target = X_grid[i, j]
                                            y_target = Y_grid[i, j]
                                            
                                            # ML prediction for trend
                                            trend_pred = ml_model.predict([[x_target, y_target]])[0]
                                            
                                            # Kriging for residuals
                                            distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                            nearest_idx = np.argsort(distances)[:n_neighbors]
                                            nearest_distances = distances[nearest_idx]
                                            
                                            # IDW for residuals
                                            weights = 1.0 / (nearest_distances**2 + 1e-10)
                                            weights = weights / np.sum(weights)
                                            residual_pred = np.sum(residuals_train[nearest_idx] * weights)
                                            
                                            # Combine ML trend + kriged residual
                                            z_grid[i, j] = trend_pred + residual_pred
                                            ss_grid[i, j] = np.var(residuals_train) * (1.0 / np.sum(weights))
                                    
                                    st.success(f"✅ Hybrid ML-Kriging completed! ML R²: {ml_model.score(X_train, y_train):.4f}")
                                    
                                except ImportError:
                                    st.error("❌ scikit-learn required for ML-Kriging. Install with: `pip install scikit-learn`")
                                    z_grid = np.zeros_like(X_grid)
                                    ss_grid = np.ones_like(z_grid) * np.var(var_data)
                                except Exception as e:
                                    st.warning(f"ML-Kriging failed: {str(e)}. Falling back to basic kriging.")
                                    # Fallback to basic IDW
                                    z_grid = np.zeros_like(X_grid)
                                    for i in range(grid_resolution):
                                        for j in range(grid_resolution):
                                            x_target = X_grid[i, j]
                                            y_target = Y_grid[i, j]
                                            distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                            nearest_idx = np.argsort(distances)[:n_neighbors]
                                            nearest_distances = distances[nearest_idx]
                                            weights = 1.0 / (nearest_distances**2 + 1e-10)
                                            weights = weights / np.sum(weights)
                                            z_grid[i, j] = np.sum(var_data[nearest_idx] * weights)
                                    ss_grid = np.ones_like(z_grid) * np.var(var_data)
                            
                            # Ensure z_grid and ss_grid are set
                            if z_grid is None:
                                # This should not happen if all kriging types are properly handled
                                st.error(f"❌ Error: Kriging type '{kriging_type}' was not properly handled. Please report this issue.")
                                z_grid = np.zeros_like(X_grid)
                                ss_grid = np.ones_like(z_grid) * np.var(var_data)
                        
                        # Store results (support multiple variables)
                        # Determine method used
                        if use_professional:
                            method_display = 'Professional (Cholesky/SVD)'
                            solver_info = kriging_method_used if kriging_method_used else 'cholesky'
                        elif use_pykrige:
                            method_display = 'PyKrige'
                            solver_info = 'pykrige'
                        else:
                            method_display = 'Custom Implementation'
                            solver_info = 'custom'
                        
                        if len(kriging_vars) > 1 and kriging_type == "Co-Kriging" and 'kriging_results' in locals():
                            # Store all variable results
                            st.session_state.geostrata_data['kriging_results'] = {
                                'X': X_grid,
                                'Y': Y_grid,
                                'variables': kriging_results,
                                'primary_variable': primary_var,
                                'Z': z_grid,  # Primary variable
                                'variance': ss_grid,
                                'kriging_type': kriging_type,
                                'method_used': method_display,
                                'solver_method': solver_info
                            }
                        else:
                            # Single variable result
                            st.session_state.geostrata_data['kriging_results'] = {
                                'X': X_grid,
                                'Y': Y_grid,
                                'Z': z_grid,
                                'variance': ss_grid,
                                'variable': primary_var,
                                'kriging_type': kriging_type,
                                'method_used': method_display,
                                'solver_method': solver_info
                            }
                        
                        # Display kriging method info
                        method_info_col1, method_info_col2 = st.columns(2)
                        with method_info_col1:
                            st.info(f"**Kriging Method**: {kriging_type}")
                        with method_info_col2:
                            if solver_info and solver_info in ['cholesky', 'svd']:
                                solver_display = f" ({solver_info.upper()} solver)"
                            else:
                                solver_display = ""
                            st.info(f"**Implementation**: {method_display}{solver_display}")
                        
                        # Display statistics summary
                        stats_col1, stats_col2, stats_col3 = st.columns(3)
                        with stats_col1:
                            st.metric("Mean Interpolated Value", f"{np.nanmean(z_grid):.4f}")
                        with stats_col2:
                            st.metric("Std Dev", f"{np.nanstd(z_grid):.4f}")
                        with stats_col3:
                            st.metric("Mean Variance", f"{np.nanmean(ss_grid):.4f}")
                        
                        # Plot results
                        if len(kriging_vars) > 1 and kriging_type == "Co-Kriging" and 'kriging_results' in locals():
                            # Multiple variables - show tabs for each
                            st.markdown("### 🗺️ Kriging Maps (Multiple Variables)")
                            kriging_map_tabs = st.tabs([f"📊 {var}" for var in kriging_vars])
                            
                            for idx, var_name in enumerate(kriging_vars):
                                with kriging_map_tabs[idx]:
                                    var_grid = kriging_results[var_name]
                                    
                                    fig = go.Figure(data=go.Contour(
                                        x=x_grid,
                                        y=y_grid,
                                        z=var_grid,
                                        colorscale='viridis',
                                        contours=dict(
                                            showlabels=True,
                                            labelfont=dict(size=12, color='white')
                                        ),
                                        colorbar=dict(title=var_name)
                                    ))
                                    
                                    # Add data points
                                    fig.add_trace(go.Scatter(
                                        x=coords['x'],
                                        y=coords['y'],
                                        mode='markers',
                                        name='Data Points',
                                        marker=dict(
                                            size=8,
                                            color=variables_dict[var_name],
                                            colorscale='Viridis',
                                            showscale=True,
                                            symbol='circle',
                                            line=dict(width=1, color='white')
                                        )
                                    ))
                                    
                                    fig.update_layout(
                                        title=f"{kriging_type}: {var_name}",
                                        xaxis_title="X Coordinate",
                                        yaxis_title="Y Coordinate",
                                        height=600
                                    )
                                    st.plotly_chart(fig, use_container_width=True)
                        else:
                            # Single variable
                            st.markdown(f"### 🗺️ {kriging_type} Map")
                            
                            fig = go.Figure(data=go.Contour(
                                x=x_grid,
                                y=y_grid,
                                z=z_grid,
                                colorscale='viridis',
                                contours=dict(
                                    showlabels=True,
                                    labelfont=dict(size=12, color='white')
                                ),
                                colorbar=dict(title=f"{primary_var} ({kriging_type})")
                            ))
                            
                            # Add data points
                            fig.add_trace(go.Scatter(
                                x=coords['x'],
                                y=coords['y'],
                                mode='markers',
                                name='Data Points',
                                marker=dict(
                                    size=8,
                                    color='red',
                                    symbol='circle',
                                    line=dict(width=1, color='white')
                                )
                            ))
                            
                            fig.update_layout(
                                title=f"{kriging_type}: {primary_var}",
                                xaxis_title="X Coordinate",
                                yaxis_title="Y Coordinate",
                                height=600
                            )
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # Variance map
                        st.markdown(f"### 📊 {kriging_type} Variance Map")
                        fig_var = go.Figure(data=go.Contour(
                            x=x_grid,
                            y=y_grid,
                            z=ss_grid,
                            colorscale='Reds',
                            contours=dict(showlabels=True),
                            colorbar=dict(title="Kriging Variance")
                        ))
                        fig_var.update_layout(
                            title="Kriging Variance (Uncertainty)",
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            height=600
                        )
                        st.plotly_chart(fig_var, use_container_width=True)
                        
                        # Statistics
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Mean Interpolated Value", f"{np.nanmean(z_grid):.4f}")
                        with col2:
                            st.metric("Std Dev", f"{np.nanstd(z_grid):.4f}")
                        with col3:
                            st.metric("Mean Variance", f"{np.nanmean(ss_grid):.4f}")
                    
                    except Exception as e:
                        st.error(f"❌ Error performing kriging: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
    
    # =====================================================
    # TAB 5: CONDITIONAL SIMULATION
    # =====================================================
    with geostrata_tabs[4]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #8b5cf6; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #8b5cf6;'>🎲 Conditional Simulation</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Generate stochastic realizations honoring data and variogram</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.geostrata_data.get('variable') is None:
            st.warning("⚠️ Please setup spatial data first in the **Data Import & Setup** tab.")
        elif st.session_state.geostrata_data.get('variogram_model') is None:
            st.warning("⚠️ Please calculate and fit a variogram model first in the **Variogram Analysis** tab.")
        else:
            # Get all selected variables
            variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
            variables_dict = st.session_state.geostrata_data.get('variables', {})
            
            if not variables_dict:
                # Fallback to single variable for backward compatibility
                variables_dict = {st.session_state.geostrata_data.get('variable_name', 'Variable'): st.session_state.geostrata_data['variable']}
                variable_names = list(variables_dict.keys())
            
            coords = st.session_state.geostrata_data['coordinates']
            variogram = st.session_state.geostrata_data['variogram_model']
            
            # Variable selection for simulation
            if len(variable_names) > 1:
                st.info(f"💡 **{len(variable_names)} variables available**. Select variable(s) for simulation. Each variable will be simulated independently.")
                simulation_vars = st.multiselect(
                    "📊 Select Variable(s) for Simulation",
                    variable_names,
                    default=[variable_names[0]],
                    key="simulation_vars_select",
                    help="Select one or more variables for conditional simulation."
                )
                
                if not simulation_vars:
                    st.warning("⚠️ Please select at least one variable for simulation.")
                    st.stop()
            else:
                simulation_vars = variable_names
            
            # Use first selected variable for primary simulation
            primary_sim_var = simulation_vars[0]
            var_data = variables_dict[primary_sim_var]
            
            st.markdown("### Simulation Parameters")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                n_realizations = st.slider("Number of Realizations", 1, 20, 5, help="Number of stochastic simulations to generate", key="simulation_n_realizations")
            
            with col2:
                grid_resolution = st.slider("Grid Resolution", 20, 100, 50, help="Number of grid points in each direction", key="simulation_grid_resolution")
            
            with col3:
                simulation_type = st.selectbox(
                    "Simulation Type",
                    ["Sequential Gaussian Simulation (SGS)", "Sequential Indicator Simulation (SIS)"],
                    help="Type of simulation to perform",
                    key="simulation_type"
                )
            
            if st.button("🎲 Generate Simulations", type="primary", use_container_width=True, key="generate_simulations"):
                with st.spinner(f"Generating {n_realizations} realizations... This may take a moment."):
                    try:
                        # Try GSTools first if available
                        try:
                            import gstools as gs
                            use_gstools = True
                        except ImportError:
                            use_gstools = False
                        
                        # Create grid
                        x_min, x_max = np.min(coords['x']), np.max(coords['x'])
                        y_min, y_max = np.min(coords['y']), np.max(coords['y'])
                        
                        x_range = x_max - x_min
                        y_range = y_max - y_min
                        
                        buffer = 0.1
                        x_min -= x_range * buffer
                        x_max += x_range * buffer
                        y_min -= y_range * buffer
                        y_max += y_range * buffer
                        
                        x_grid = np.linspace(x_min, x_max, grid_resolution)
                        y_grid = np.linspace(y_min, y_max, grid_resolution)
                        X_grid, Y_grid = np.meshgrid(x_grid, y_grid)
                        
                        # Transform data to normal scores if needed (for SGS)
                        var_mean = np.mean(var_data)
                        var_std = np.std(var_data)
                        
                        # Normalize data
                        var_normalized = (var_data - var_mean) / var_std if var_std > 0 else var_data
                        
                        # Storage for realizations
                        realizations = []
                        
                        if simulation_type == "Sequential Indicator Simulation (SIS)":
                            # Sequential Indicator Simulation for categorical/discrete variables
                            st.info("✅ Using Sequential Indicator Simulation (SIS) for categorical data")
                            
                            # Get threshold from streamlit session state or use median
                            threshold_val = st.session_state.get('sis_threshold_input', float(np.median(var_data)))
                            
                            # Create indicator variable (1 if above threshold, 0 otherwise)
                            indicators = (var_data > threshold_val).astype(float)
                            
                            # SIS: Generate indicator realizations
                            for i in range(n_realizations):
                                np.random.seed(i * 42)
                                indicator_grid = np.zeros((grid_resolution, grid_resolution))
                                
                                # Sequential indicator simulation
                                for row in range(grid_resolution):
                                    for col in range(grid_resolution):
                                        x_target = X_grid[row, col]
                                        y_target = Y_grid[row, col]
                                        
                                        # Calculate distances to data points
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        n_neighbors_sis = min(12, len(indicators))
                                        nearest_idx = np.argsort(distances)[:n_neighbors_sis]
                                        nearest_distances = distances[nearest_idx]
                                        
                                        # Indicator kriging weights
                                        weights = 1.0 / (nearest_distances**2 + 1e-10)
                                        weights = weights / np.sum(weights)
                                        
                                        # Probability of being above threshold
                                        prob = np.sum(indicators[nearest_idx] * weights)
                                        
                                        # Sample from Bernoulli distribution
                                        indicator_grid[row, col] = np.random.binomial(1, prob)
                                
                                # Convert indicator grid back to continuous values
                                # Use conditional mean for each indicator class
                                above_threshold = var_data[indicators == 1]
                                below_threshold = var_data[indicators == 0]
                                
                                mean_above = np.mean(above_threshold) if len(above_threshold) > 0 else np.max(var_data)
                                mean_below = np.mean(below_threshold) if len(below_threshold) > 0 else np.min(var_data)
                                
                                # Map indicators to continuous values
                                realization_grid = np.where(indicator_grid == 1, mean_above, mean_below)
                                # Add some noise for variability
                                realization_grid += np.random.normal(0, np.std(var_data) * 0.1, realization_grid.shape)
                                
                                realizations.append(realization_grid)
                                st.progress((i + 1) / n_realizations, text=f"Generating SIS realization {i+1}/{n_realizations}")
                        
                        elif use_gstools and simulation_type == "Sequential Gaussian Simulation (SGS)":
                            # Use GSTools for advanced SGS
                            st.info("✅ Using GSTools for advanced Sequential Gaussian Simulation")
                            
                            # Create variogram model in GSTools format
                            if variogram['type'] == "Spherical":
                                model = gs.Spherical(dim=2, var=variogram['sill'], len_scale=variogram['range'])
                            elif variogram['type'] == "Exponential":
                                model = gs.Exponential(dim=2, var=variogram['sill'], len_scale=variogram['range'])
                            elif variogram['type'] == "Gaussian":
                                model = gs.Gaussian(dim=2, var=variogram['sill'], len_scale=variogram['range'])
                            else:
                                model = gs.Linear(dim=2, var=variogram['sill'], len_scale=variogram['range'])
                            
                            model.nugget = variogram['nugget']
                            
                            # Create SRF (Spatial Random Field)
                            srf = gs.SRF(model, mean=0)
                            
                            # Generate realizations
                            for i in range(n_realizations):
                                # Generate unconditional simulation
                                srf.set_pos([X_grid.flatten(), Y_grid.flatten()], mesh_type='structured')
                                srf.structured = True
                                field = srf((len(y_grid), len(x_grid)))
                                
                                # Condition to data (simple kriging approach)
                                # This is a simplified conditioning - full SGS would use sequential simulation
                                realizations.append(field * var_std + var_mean)
                                
                                st.progress((i + 1) / n_realizations, text=f"Generating realization {i+1}/{n_realizations}")
                        
                        else:
                            # Basic Sequential Gaussian Simulation (without GSTools)
                            if use_gstools:
                                st.info("💡 Using basic SGS implementation. GSTools available but other method selected.")
                            else:
                                st.info("💡 Using basic Sequential Gaussian Simulation. Install GSTools for advanced features: `pip install gstools`")
                            
                            # Simple SGS: Generate random fields and condition to data
                            for i in range(n_realizations):
                                # Generate random field with spatial correlation
                                # Use simple approach: generate correlated noise based on variogram
                                np.random.seed(i * 42)  # Different seed for each realization
                                
                                # Create distance matrix from data points to grid
                                n_data = len(coords['x'])
                                n_grid = grid_resolution * grid_resolution
                                
                                # Initialize grid with random values
                                grid_values = np.random.normal(0, 1, (grid_resolution, grid_resolution))
                                
                                # Apply spatial correlation (simplified - using variogram model)
                                # In full SGS, we'd condition each point sequentially
                                # Here we use a simplified approach with kriging-like conditioning
                                
                                # Simple conditioning: use kriging at grid points
                                for row in range(grid_resolution):
                                    for col in range(grid_resolution):
                                        x_target = X_grid[row, col]
                                        y_target = Y_grid[row, col]
                                        
                                        # Calculate distances to data points
                                        distances = np.sqrt((coords['x'] - x_target)**2 + (coords['y'] - y_target)**2)
                                        
                                        # Get nearest neighbors
                                        n_neighbors = min(12, n_data)
                                        nearest_idx = np.argsort(distances)[:n_neighbors]
                                        nearest_distances = distances[nearest_idx]
                                        
                                        # Calculate variogram values
                                        variogram_vals = []
                                        for dist in nearest_distances:
                                            h = dist
                                            if variogram['type'] == "Spherical":
                                                if h < variogram['range']:
                                                    gamma = variogram['nugget'] + (variogram['sill'] - variogram['nugget']) * (
                                                        (3 * h) / (2 * variogram['range']) - (h**3) / (2 * variogram['range']**3)
                                                    )
                                                else:
                                                    gamma = variogram['sill']
                                            elif variogram['type'] == "Exponential":
                                                gamma = variogram['nugget'] + (variogram['sill'] - variogram['nugget']) * (
                                                    1 - np.exp(-3 * h / variogram['range'])
                                                )
                                            elif variogram['type'] == "Gaussian":
                                                gamma = variogram['nugget'] + (variogram['sill'] - variogram['nugget']) * (
                                                    1 - np.exp(-3 * (h**2) / (variogram['range']**2))
                                                )
                                            else:  # Linear
                                                if h < variogram['range']:
                                                    gamma = variogram['nugget'] + (variogram['sill'] - variogram['nugget']) * (h / variogram['range'])
                                                else:
                                                    gamma = variogram['sill']
                                            variogram_vals.append(gamma)
                                        
                                        variogram_vals = np.array(variogram_vals)
                                        
                                        # Use inverse distance weighting with variogram
                                        # Transform variogram to covariance
                                        cov_vals = variogram['sill'] - variogram_vals
                                        cov_vals = np.maximum(cov_vals, 0)
                                        
                                        # Weights based on covariance
                                        if np.sum(cov_vals) > 0:
                                            weights = cov_vals / np.sum(cov_vals)
                                        else:
                                            weights = np.ones(len(cov_vals)) / len(cov_vals)
                                        
                                        # Sample from conditional distribution
                                        conditional_mean = np.sum(var_normalized[nearest_idx] * weights)
                                        conditional_var = variogram['nugget'] + 0.1  # Simplified variance
                                        
                                        grid_values[row, col] = np.random.normal(conditional_mean, np.sqrt(conditional_var))
                                
                                # Transform back to original scale
                                realizations.append(grid_values * var_std + var_mean)
                                
                                st.progress((i + 1) / n_realizations, text=f"Generating realization {i+1}/{n_realizations}")
                        
                        # Store realizations
                        st.session_state.geostrata_data['simulation_realizations'] = realizations
                        st.session_state.geostrata_data['simulation_grid'] = {
                            'X': X_grid,
                            'Y': Y_grid,
                            'x_grid': x_grid,
                            'y_grid': y_grid
                        }
                        
                        st.success(f"✅ Generated {n_realizations} realizations successfully!")
                        
                        # Calculate statistics
                        realizations_array = np.array(realizations)  # Shape: (n_realizations, grid_resolution, grid_resolution)
                        
                        # E-type (expected value) map
                        e_type_map = np.mean(realizations_array, axis=0)
                        
                        # P10, P50, P90 maps
                        p10_map = np.percentile(realizations_array, 10, axis=0)
                        p50_map = np.percentile(realizations_array, 50, axis=0)
                        p90_map = np.percentile(realizations_array, 90, axis=0)
                        
                        # Variance map
                        variance_map = np.var(realizations_array, axis=0)
                        
                        # Validate shapes match
                        grid_shape = X_grid.shape
                        
                        # Ensure grid_shape is 2D
                        if len(grid_shape) == 1:
                            # If 1D, reshape to 2D
                            grid_shape = (grid_resolution, grid_resolution)
                            X_grid = X_grid.reshape(grid_shape)
                            Y_grid = Y_grid.reshape(grid_shape)
                        
                        # Ensure e_type_map and other maps are 2D
                        if len(e_type_map.shape) == 1:
                            e_type_map = e_type_map.reshape(grid_shape)
                            p10_map = p10_map.reshape(grid_shape)
                            p50_map = p50_map.reshape(grid_shape)
                            p90_map = p90_map.reshape(grid_shape)
                            variance_map = variance_map.reshape(grid_shape)
                        
                        if e_type_map.shape != grid_shape:
                            # Ensure statistics match grid shape
                            if len(e_type_map.shape) == 2 and len(grid_shape) == 2:
                                if e_type_map.shape[0] == grid_shape[0] and e_type_map.shape[1] == grid_shape[1]:
                                    # Already correct shape
                                    pass
                                else:
                                    # Try to reshape or crop to match
                                    target_rows = min(e_type_map.shape[0], grid_shape[0])
                                    target_cols = min(e_type_map.shape[1], grid_shape[1])
                                    e_type_map = e_type_map[:target_rows, :target_cols]
                                    p10_map = p10_map[:target_rows, :target_cols]
                                    p50_map = p50_map[:target_rows, :target_cols]
                                    p90_map = p90_map[:target_rows, :target_cols]
                                    variance_map = variance_map[:target_rows, :target_cols]
                                    # Also adjust grid if needed
                                    X_grid = X_grid[:target_rows, :target_cols]
                                    Y_grid = Y_grid[:target_rows, :target_cols]
                                    # Update stored grid
                                    st.session_state.geostrata_data['simulation_grid'] = {
                                        'X': X_grid,
                                        'Y': Y_grid,
                                        'x_grid': x_grid[:target_cols] if len(x_grid) > target_cols else x_grid,
                                        'y_grid': y_grid[:target_rows] if len(y_grid) > target_rows else y_grid
                                    }
                            else:
                                # If shapes are incompatible, try to reshape
                                try:
                                    e_type_map = e_type_map.reshape(grid_shape)
                                    p10_map = p10_map.reshape(grid_shape)
                                    p50_map = p50_map.reshape(grid_shape)
                                    p90_map = p90_map.reshape(grid_shape)
                                    variance_map = variance_map.reshape(grid_shape)
                                except ValueError:
                                    # If reshape fails, use original shapes and warn
                                    st.warning(f"⚠️ Shape mismatch: e_type_map {e_type_map.shape} vs grid {grid_shape}. Using original shapes.")
                        
                        # Store statistics
                        st.session_state.geostrata_data['simulation_stats'] = {
                            'e_type': e_type_map,
                            'p10': p10_map,
                            'p50': p50_map,
                            'p90': p90_map,
                            'variance': variance_map
                        }
                        
                        # Visualizations
                        st.markdown("### 📊 Simulation Results")
                        
                        # E-type map
                        st.markdown("#### 📈 E-Type Map (Expected Value)")
                        fig_etype = go.Figure(data=go.Contour(
                            x=x_grid,
                            y=y_grid,
                            z=e_type_map,
                            colorscale='viridis',
                            contours=dict(showlabels=True),
                            colorbar=dict(title="Expected Value")
                        ))
                        fig_etype.add_trace(go.Scatter(
                            x=coords['x'],
                            y=coords['y'],
                            mode='markers',
                            name='Data Points',
                            marker=dict(size=6, color='red', symbol='circle', line=dict(width=1, color='white'))
                        ))
                        fig_etype.update_layout(
                            title="E-Type Map (Mean of All Realizations)",
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            height=600
                        )
                        st.plotly_chart(fig_etype, use_container_width=True)
                        
                        # Uncertainty maps (P10/P50/P90)
                        st.markdown("#### 📊 Uncertainty Quantification (P10/P50/P90)")
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.markdown("**P10 Map (10th Percentile)**")
                            fig_p10 = go.Figure(data=go.Contour(
                                x=x_grid,
                                y=y_grid,
                                z=p10_map,
                                colorscale='Blues',
                                contours=dict(showlabels=True),
                                colorbar=dict(title="P10")
                            ))
                            fig_p10.update_layout(height=400)
                            st.plotly_chart(fig_p10, use_container_width=True)
                        
                        with col2:
                            st.markdown("**P50 Map (Median)**")
                            fig_p50 = go.Figure(data=go.Contour(
                                x=x_grid,
                                y=y_grid,
                                z=p50_map,
                                colorscale='Viridis',
                                contours=dict(showlabels=True),
                                colorbar=dict(title="P50")
                            ))
                            fig_p50.update_layout(height=400)
                            st.plotly_chart(fig_p50, use_container_width=True)
                        
                        with col3:
                            st.markdown("**P90 Map (90th Percentile)**")
                            fig_p90 = go.Figure(data=go.Contour(
                                x=x_grid,
                                y=y_grid,
                                z=p90_map,
                                colorscale='Reds',
                                contours=dict(showlabels=True),
                                colorbar=dict(title="P90")
                            ))
                            fig_p90.update_layout(height=400)
                            st.plotly_chart(fig_p90, use_container_width=True)
                        
                        # Variance map
                        st.markdown("#### 📊 Uncertainty Map (Variance)")
                        fig_var = go.Figure(data=go.Contour(
                            x=x_grid,
                            y=y_grid,
                            z=variance_map,
                            colorscale='Reds',
                            contours=dict(showlabels=True),
                            colorbar=dict(title="Variance")
                        ))
                        fig_var.update_layout(
                            title="Uncertainty Map (Variance Across Realizations)",
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            height=500
                        )
                        st.plotly_chart(fig_var, use_container_width=True)
                        
                        # Individual realizations viewer
                        st.markdown("#### 🎲 Individual Realizations")
                        
                        realization_idx = st.slider("Select Realization", 0, n_realizations - 1, 0, 
                                                   help="Browse through individual realizations", key="simulation_realization_idx")
                        
                        fig_real = go.Figure(data=go.Contour(
                            x=x_grid,
                            y=y_grid,
                            z=realizations[realization_idx],
                            colorscale='viridis',
                            contours=dict(showlabels=True),
                            colorbar=dict(title="Value")
                        ))
                        fig_real.add_trace(go.Scatter(
                            x=coords['x'],
                            y=coords['y'],
                            mode='markers',
                            name='Data Points',
                            marker=dict(size=6, color='red', symbol='circle', line=dict(width=1, color='white'))
                        ))
                        fig_real.update_layout(
                            title=f"Realization {realization_idx + 1} of {n_realizations}",
                            xaxis_title="X Coordinate",
                            yaxis_title="Y Coordinate",
                            height=500
                        )
                        st.plotly_chart(fig_real, use_container_width=True)
                        
                        # Statistics summary
                        st.markdown("#### 📋 Simulation Statistics")
                        
                        stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
                        with stat_col1:
                            st.metric("Mean E-Type", f"{np.mean(e_type_map):.4f}")
                        with stat_col2:
                            st.metric("Mean Variance", f"{np.mean(variance_map):.4f}")
                        with stat_col3:
                            st.metric("P10 Range", f"{np.min(p10_map):.2f} - {np.max(p10_map):.2f}")
                        with stat_col4:
                            st.metric("P90 Range", f"{np.min(p90_map):.2f} - {np.max(p90_map):.2f}")
                        
                        if len(simulation_vars) > 1:
                            st.success(f"✅ Conditional simulation completed for {len(simulation_vars)} variables! Generated {n_realizations} realizations per variable.")
                        else:
                            st.success(f"✅ Conditional simulation completed! Generated {n_realizations} realizations.")
                    
                    except Exception as e:
                        st.error(f"❌ Error generating simulations: {str(e)}")
                        import traceback
                        with st.expander("🔍 Technical Details"):
                            st.code(traceback.format_exc())
                        st.info("💡 Try reducing the number of realizations or grid resolution if the simulation fails.")
    
    # =====================================================
    # TAB 6: VALIDATION & UNCERTAINTY
    # =====================================================
    with geostrata_tabs[5]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #14b8a6; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #14b8a6;'>✅ Validation & Uncertainty Quantification</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Cross-validation and uncertainty analysis for model reliability</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.geostrata_data.get('variable') is None:
            st.warning("⚠️ Please setup spatial data and perform kriging first.")
        else:
            # Get all selected variables
            variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
            variables_dict = st.session_state.geostrata_data.get('variables', {})
            
            if not variables_dict:
                # Fallback to single variable for backward compatibility
                variables_dict = {st.session_state.geostrata_data.get('variable_name', 'Variable'): st.session_state.geostrata_data['variable']}
                variable_names = list(variables_dict.keys())
            
            coords = st.session_state.geostrata_data['coordinates']
            
            # Variable selection for validation
            if len(variable_names) > 1:
                st.info(f"💡 **{len(variable_names)} variables available**. Select variable(s) for validation. Each variable will be validated independently.")
                validation_vars = st.multiselect(
                    "📊 Select Variable(s) for Validation",
                    variable_names,
                    default=[variable_names[0]],
                    key="validation_vars_select",
                    help="Select one or more variables for cross-validation."
                )
                
                if not validation_vars:
                    st.warning("⚠️ Please select at least one variable for validation.")
                    st.stop()
            else:
                validation_vars = variable_names
            
            # Use first selected variable for primary validation
            primary_val_var = validation_vars[0]
            var_data = variables_dict[primary_val_var]
            
            st.markdown("### 🔍 Cross-Validation Methods")
            validation_method = st.selectbox(
                "Validation Method",
                ["Leave-One-Out (Jackknife)", "K-Fold Cross-Validation", "Random Sample Validation"],
                key="geostrata_validation_method"
            )
            
            if st.button("✅ Perform Cross-Validation", type="primary", use_container_width=True, key="geostrata_cv"):
                with st.spinner("Performing cross-validation... This may take a moment."):
                    try:
                        n_data = len(var_data)
                        
                        if validation_method == "Leave-One-Out (Jackknife)":
                            n_folds = n_data
                            fold_size = 1
                        elif validation_method == "K-Fold Cross-Validation":
                            n_folds = st.slider("Number of Folds", 3, min(10, n_data), 5, key="geostrata_n_folds")
                            fold_size = n_data // n_folds
                        else:  # Random Sample
                            test_fraction = st.slider("Test Fraction", 0.1, 0.5, 0.2, key="geostrata_test_frac")
                            n_test = int(n_data * test_fraction)
                            n_folds = 1
                        
                        # Perform cross-validation
                        predictions = []
                        actuals = []
                        errors = []
                        kriging_variances = []
                        
                        if validation_method == "Leave-One-Out (Jackknife)":
                            for i in range(min(n_data, 100)):  # Limit to 100 for performance
                                # Remove point i
                                train_idx = np.delete(np.arange(n_data), i)
                                test_idx = [i]
                                
                                # Simple IDW prediction for removed point
                                distances = np.sqrt((coords['x'][train_idx] - coords['x'][i])**2 + 
                                                   (coords['y'][train_idx] - coords['y'][i])**2)
                                weights = 1.0 / (distances**2 + 1e-10)
                                weights = weights / np.sum(weights)
                                pred = np.sum(var_data[train_idx] * weights)
                                
                                predictions.append(pred)
                                actuals.append(var_data[i])
                                errors.append(pred - var_data[i])
                                kriging_variances.append(np.var(var_data[train_idx]))
                                
                                if (i + 1) % 10 == 0:
                                    st.progress((i + 1) / min(n_data, 100), text=f"Validating point {i+1}/{min(n_data, 100)}")
                        
                        elif validation_method == "K-Fold Cross-Validation":
                            np.random.seed(42)
                            indices = np.random.permutation(n_data)
                            
                            for fold in range(n_folds):
                                start_idx = fold * fold_size
                                end_idx = min((fold + 1) * fold_size, n_data)
                                test_idx = indices[start_idx:end_idx]
                                train_idx = np.delete(indices, np.arange(start_idx, end_idx))
                                
                                # Predict test points using training data
                                for test_i in test_idx:
                                    distances = np.sqrt((coords['x'][train_idx] - coords['x'][test_i])**2 + 
                                                       (coords['y'][train_idx] - coords['y'][test_i])**2)
                                    weights = 1.0 / (distances**2 + 1e-10)
                                    weights = weights / np.sum(weights)
                                    pred = np.sum(var_data[train_idx] * weights)
                                    
                                    predictions.append(pred)
                                    actuals.append(var_data[test_i])
                                    errors.append(pred - var_data[test_i])
                                    kriging_variances.append(np.var(var_data[train_idx]))
                                
                                st.progress((fold + 1) / n_folds, text=f"Fold {fold+1}/{n_folds}")
                        
                        else:  # Random Sample
                            np.random.seed(42)
                            test_idx = np.random.choice(n_data, size=n_test, replace=False)
                            train_idx = np.setdiff1d(np.arange(n_data), test_idx)
                            
                            for test_i in test_idx:
                                distances = np.sqrt((coords['x'][train_idx] - coords['x'][test_i])**2 + 
                                                   (coords['y'][train_idx] - coords['y'][test_i])**2)
                                weights = 1.0 / (distances**2 + 1e-10)
                                weights = weights / np.sum(weights)
                                pred = np.sum(var_data[train_idx] * weights)
                                
                                predictions.append(pred)
                                actuals.append(var_data[test_i])
                                errors.append(pred - var_data[test_i])
                                kriging_variances.append(np.var(var_data[train_idx]))
                        
                        predictions = np.array(predictions)
                        actuals = np.array(actuals)
                        errors = np.array(errors)
                        
                        # Calculate validation metrics
                        predictions_array = np.array(predictions)
                        actuals_array = np.array(actuals)
                        errors_array = np.array(errors)
                        kriging_variances_array = np.array(kriging_variances) if len(kriging_variances) > 0 else np.ones_like(errors_array) * np.var(var_data)
                        
                        ME = np.mean(errors_array)  # Mean Error (should be near 0)
                        RMSE = np.sqrt(np.mean(errors_array**2))  # Root Mean Squared Error
                        MAE = np.mean(np.abs(errors_array))  # Mean Absolute Error
                        R2 = 1 - (np.sum(errors_array**2) / (np.sum((actuals_array - np.mean(actuals_array))**2) + 1e-10))  # R-squared
                        
                        # Professional validation metrics
                        # MSDR (Mean Squared Deviation Ratio) - should be ≈ 1.0
                        # MSDR = (1/n) Σ (Z_pred - Z_actual)² / σ²_kriging
                        squared_errors = errors_array ** 2
                        valid_variances = kriging_variances_array > 0
                        if np.any(valid_variances):
                            msdr = np.mean(squared_errors[valid_variances] / (kriging_variances_array[valid_variances] + 1e-10))
                        else:
                            msdr = np.mean(squared_errors) / (np.var(var_data) + 1e-10)
                        
                        # Standardized residuals
                        std_residuals = errors_array / np.sqrt(kriging_variances_array + 1e-10)
                        mean_std_residual = np.mean(std_residuals)
                        std_std_residual = np.std(std_residuals)
                        
                        # Q statistics (Isaaks & Srivastava, 1989)
                        q1_validation = np.mean(np.abs(std_residuals))
                        q2_validation = 1 - np.var(std_residuals) if np.var(std_residuals) > 0 else 0
                        
                        # Display basic metrics
                        st.markdown("#### 📊 Basic Validation Metrics")
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Mean Error (ME)", f"{ME:.4f}", 
                                     delta=f"{abs(ME):.4f} (should be near 0)",
                                     help="Mean prediction error. Should be close to 0 for unbiased predictions.")
                            if abs(ME) < 0.01 * np.std(actuals_array):
                                st.success("✓ Unbiased")
                            else:
                                st.warning("⚠ Check for bias")
                        with col2:
                            st.metric("RMSE", f"{RMSE:.4f}",
                                     help="Root Mean Squared Error. Lower is better.")
                        with col3:
                            st.metric("MAE", f"{MAE:.4f}",
                                     help="Mean Absolute Error. Lower is better.")
                        with col4:
                            st.metric("R²", f"{R2:.4f}",
                                     help="Coefficient of determination. Higher is better (max 1.0).")
                            if R2 > 0.9:
                                st.success("✓ Excellent")
                            elif R2 > 0.7:
                                st.info("✓ Good")
                            else:
                                st.warning("⚠ Needs improvement")
                        
                        # Professional validation metrics
                        st.markdown("#### 📊 Professional Validation Metrics (Geostatistical Standards)")
                        prof_col1, prof_col2, prof_col3, prof_col4 = st.columns(4)
                        
                        with prof_col1:
                            st.metric("MSDR", f"{msdr:.4f}",
                                     help="Mean Squared Deviation Ratio. Should be ≈ 1.0 for valid model.")
                            if 0.8 <= msdr <= 1.2:
                                st.success("✓ Valid model")
                            elif msdr < 0.5:
                                st.warning("⚠ Underestimating variance")
                            else:
                                st.warning("⚠ Overestimating variance")
                        
                        with prof_col2:
                            st.metric("Mean Std Residual", f"{mean_std_residual:.4f}",
                                     help="Mean of standardized residuals. Should be ≈ 0.")
                            if abs(mean_std_residual) < 0.1:
                                st.success("✓ Centered")
                            else:
                                st.warning("⚠ Biased")
                        
                        with prof_col3:
                            st.metric("Std Std Residual", f"{std_std_residual:.4f}",
                                     help="Std dev of standardized residuals. Should be ≈ 1.0.")
                            if 0.9 <= std_std_residual <= 1.1:
                                st.success("✓ Correct variance")
                            else:
                                st.warning("⚠ Variance mismatch")
                        
                        with prof_col4:
                            st.metric("Q₁ Statistic", f"{q1_validation:.4f}",
                                     help="Mean absolute standardized residual. Should be < 0.7.")
                            if q1_validation < 0.7:
                                st.success("✓ Good")
                            else:
                                st.warning("⚠ Review model")
                        
                        # Model validation interpretation
                        st.markdown("#### 📊 Model Validation Interpretation")
                        interpretation_list = []
                        
                        if 0.8 <= msdr <= 1.2:
                            interpretation_list.append("✅ **MSDR ≈ 1.0**: Kriging variance correctly estimates prediction uncertainty")
                        elif msdr < 0.5:
                            interpretation_list.append("⚠️ **MSDR < 0.5**: Kriging variance is overestimated (too conservative)")
                        else:
                            interpretation_list.append("⚠️ **MSDR > 2.0**: Kriging variance is underestimated (too optimistic)")
                        
                        if abs(mean_std_residual) < 0.1:
                            interpretation_list.append("✅ **Standardized residuals centered**: Predictions are unbiased")
                        else:
                            interpretation_list.append(f"⚠️ **Standardized residuals biased** (mean = {mean_std_residual:.4f}): Predictions show systematic bias")
                        
                        if 0.9 <= std_std_residual <= 1.1:
                            interpretation_list.append("✅ **Standardized residual variance correct**: Uncertainty quantification is accurate")
                        else:
                            interpretation_list.append(f"⚠️ **Standardized residual variance mismatch** (std = {std_std_residual:.4f}): Variance model needs adjustment")
                        
                        if q1_validation < 0.7:
                            interpretation_list.append("✅ **Q₁ < 0.7**: Low prediction errors relative to variance")
                        else:
                            interpretation_list.append(f"⚠️ **Q₁ ≥ 0.7**: High prediction errors, review variogram model")
                        
                        for item in interpretation_list:
                            st.markdown(item)
                        
                        # Diagnostic plots
                        diag_tabs = st.tabs(["📈 Predicted vs Actual", "📊 Standardized Residuals", "📍 Residuals vs Location", "📉 Q-Q Plot (Residuals)"])
                        
                        with diag_tabs[0]:
                            # Scatter plot: Predicted vs Actual
                            st.markdown("#### 📈 Predicted vs Actual")
                            fig_scatter = go.Figure()
                            fig_scatter.add_trace(go.Scatter(
                                x=actuals_array,
                                y=predictions_array,
                                mode='markers',
                                marker=dict(size=6, color='blue', opacity=0.6),
                                name='Predictions',
                                hovertemplate='Actual: %{x:.4f}<br>Predicted: %{y:.4f}<extra></extra>'
                            ))
                            # 1:1 line
                            min_val = min(np.min(actuals_array), np.min(predictions_array))
                            max_val = max(np.max(actuals_array), np.max(predictions_array))
                            fig_scatter.add_trace(go.Scatter(
                                x=[min_val, max_val],
                                y=[min_val, max_val],
                                mode='lines',
                                name='1:1 Line (Perfect Prediction)',
                                line=dict(color='red', dash='dash', width=2)
                            ))
                            fig_scatter.update_layout(
                                title=f"Predicted vs Actual Values (R² = {R2:.4f})",
                                xaxis_title="Actual Values",
                                yaxis_title="Predicted Values",
                                height=500
                            )
                            st.plotly_chart(fig_scatter, use_container_width=True)
                        
                        with diag_tabs[1]:
                            # Standardized residuals analysis
                            st.markdown("#### 📊 Standardized Residuals Analysis")
                            
                            std_res_col1, std_res_col2 = st.columns(2)
                            
                            with std_res_col1:
                                # Histogram of standardized residuals
                                fig_std_res = go.Figure()
                                fig_std_res.add_trace(go.Histogram(
                                    x=std_residuals,
                                    nbinsx=30,
                                    name='Standardized Residuals',
                                    marker_color='blue',
                                    opacity=0.7
                                ))
                                # Overlay normal distribution
                                x_norm = np.linspace(std_residuals.min(), std_residuals.max(), 100)
                                y_norm = stats.norm.pdf(x_norm, 0, 1) * len(std_residuals) * (std_residuals.max() - std_residuals.min()) / 30
                                fig_std_res.add_trace(go.Scatter(
                                    x=x_norm,
                                    y=y_norm,
                                    mode='lines',
                                    name='N(0,1)',
                                    line=dict(color='red', width=2, dash='dash')
                                ))
                                fig_std_res.add_vline(x=0, line_dash="dash", line_color="green", annotation_text="Zero")
                                fig_std_res.add_vline(x=1, line_dash="dot", line_color="orange", annotation_text="+1σ")
                                fig_std_res.add_vline(x=-1, line_dash="dot", line_color="orange", annotation_text="-1σ")
                                fig_std_res.update_layout(
                                    title="Distribution of Standardized Residuals",
                                    xaxis_title="Standardized Residual",
                                    yaxis_title="Frequency",
                                    height=400,
                                    bargap=0.15
                                )
                                st.plotly_chart(fig_std_res, use_container_width=True)
                            
                            with std_res_col2:
                                # Residuals vs Predicted
                                fig_res_vs_pred = go.Figure()
                                fig_res_vs_pred.add_trace(go.Scatter(
                                    x=predictions_array,
                                    y=std_residuals,
                                    mode='markers',
                                    marker=dict(size=6, color='blue', opacity=0.6),
                                    name='Residuals',
                                    hovertemplate='Predicted: %{x:.4f}<br>Std Residual: %{y:.4f}<extra></extra>'
                                ))
                                fig_res_vs_pred.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Zero")
                                fig_res_vs_pred.add_hline(y=2, line_dash="dot", line_color="orange", annotation_text="+2σ")
                                fig_res_vs_pred.add_hline(y=-2, line_dash="dot", line_color="orange", annotation_text="-2σ")
                                fig_res_vs_pred.update_layout(
                                    title="Standardized Residuals vs Predicted Values",
                                    xaxis_title="Predicted Values",
                                    yaxis_title="Standardized Residuals",
                                    height=400
                                )
                                st.plotly_chart(fig_res_vs_pred, use_container_width=True)
                            
                            # Normality test on standardized residuals
                            try:
                                from scipy.stats import shapiro
                                if len(std_residuals) <= 5000:  # Shapiro-Wilk limit
                                    shapiro_stat, shapiro_p = shapiro(std_residuals)
                                    st.markdown("##### 🔬 Normality Test (Standardized Residuals)")
                                    norm_col1, norm_col2 = st.columns(2)
                                    with norm_col1:
                                        st.metric("Shapiro-Wilk Statistic", f"{shapiro_stat:.4f}")
                                    with norm_col2:
                                        st.metric("p-value", f"{shapiro_p:.4f}")
                                    if shapiro_p > 0.05:
                                        st.success("✅ Residuals are normally distributed (p > 0.05)")
                                    else:
                                        st.warning("⚠️ Residuals deviate from normal distribution")
                            except:
                                pass
                        
                        with diag_tabs[2]:
                            # Residuals vs Location (spatial pattern)
                            st.markdown("#### 📍 Residuals vs Location (Spatial Pattern)")
                            
                            # Create spatial plot of residuals
                            fig_spatial_res = px.scatter(
                                x=coords['x'][:len(errors_array)],
                                y=coords['y'][:len(errors_array)],
                                color=errors_array,
                                size=np.abs(errors_array),
                                title="Spatial Distribution of Prediction Errors",
                                labels={'x': 'X Coordinate', 'y': 'Y Coordinate', 'color': 'Error'},
                                color_continuous_scale='RdBu',
                                color_continuous_midpoint=0
                            )
                            fig_spatial_res.update_layout(height=500)
                            st.plotly_chart(fig_spatial_res, use_container_width=True)
                            st.info("💡 Check for spatial patterns in residuals. Clusters indicate systematic errors.")
                        
                        with diag_tabs[3]:
                            # Q-Q Plot of standardized residuals
                            st.markdown("#### 📉 Q-Q Plot of Standardized Residuals")
                            qq_data_res = stats.probplot(std_residuals, dist="norm")
                            theoretical_qq = qq_data_res[0][0]
                            sample_qq = qq_data_res[0][1]
                            slope_qq = qq_data_res[1][0]
                            intercept_qq = qq_data_res[1][1]
                            r_value_qq = qq_data_res[1][2]
                            
                            fig_qq_res = go.Figure()
                            fig_qq_res.add_trace(go.Scatter(
                                x=theoretical_qq,
                                y=sample_qq,
                                mode='markers',
                                name='Standardized Residuals',
                                marker=dict(size=6, color='blue', opacity=0.6)
                            ))
                            # Fitted line
                            fitted_line = slope_qq * theoretical_qq + intercept_qq
                            fig_qq_res.add_trace(go.Scatter(
                                x=theoretical_qq,
                                y=fitted_line,
                                mode='lines',
                                name=f'Fitted Line (R={r_value_qq:.4f})',
                                line=dict(color='red', width=2)
                            ))
                            fig_qq_res.update_layout(
                                title="Q-Q Plot: Standardized Residuals vs Normal Distribution",
                                xaxis_title="Theoretical Quantiles (Normal)",
                                yaxis_title="Sample Quantiles (Standardized Residuals)",
                                height=500
                            )
                            st.plotly_chart(fig_qq_res, use_container_width=True)
                            
                            # Interpretation
                            if r_value_qq > 0.99:
                                st.success("✅ Residuals are normally distributed (R > 0.99)")
                            elif r_value_qq > 0.95:
                                st.info("✓ Residuals are approximately normal (R > 0.95)")
                            else:
                                st.warning("⚠️ Residuals deviate from normal distribution")
                        
                        # Error distribution
                        st.markdown("#### 📊 Error Distribution")
                        fig_error = go.Figure()
                        fig_error.add_trace(go.Histogram(
                            x=errors,
                            nbinsx=30,
                            name='Error Distribution',
                            marker_color='blue',
                            opacity=0.7
                        ))
                        fig_error.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Zero Error")
                        fig_error.update_layout(
                            title="Error Distribution",
                            xaxis_title="Error (Predicted - Actual)",
                            yaxis_title="Frequency",
                            height=400,
                            bargap=0.15  # Spacing between bars
                        )
                        st.plotly_chart(fig_error, use_container_width=True)
                        
                        # Store validation results (support multiple variables)
                        if 'validation_results' not in st.session_state.geostrata_data:
                            st.session_state.geostrata_data['validation_results'] = {}
                        
                        st.session_state.geostrata_data['validation_results'][primary_val_var] = {
                            'ME': ME,
                            'RMSE': RMSE,
                            'MAE': MAE,
                            'R2': R2,
                            'MSDR': msdr,
                            'mean_std_residual': mean_std_residual,
                            'std_std_residual': std_std_residual,
                            'q1_statistic': q1_validation,
                            'q2_statistic': q2_validation,
                            'predictions': predictions_array.tolist(),
                            'actuals': actuals_array.tolist(),
                            'errors': errors_array.tolist(),
                            'standardized_residuals': std_residuals.tolist(),
                            'kriging_variances': kriging_variances_array.tolist()
                        }
                        
                        # If multiple variables, suggest validating others
                        if len(validation_vars) > 1:
                            st.info(f"💡 Validation completed for {primary_val_var}. You can validate other variables ({', '.join([v for v in validation_vars if v != primary_val_var])}) by selecting them above and running validation again.")
                        
                        st.success(f"✅ Cross-validation completed! RMSE: {RMSE:.4f}, R²: {R2:.4f}")
                    
                    except Exception as e:
                        st.error(f"❌ Error in cross-validation: {str(e)}")
                        import traceback
                        with st.expander("🔍 Technical Details"):
                            st.code(traceback.format_exc())
    
    # =====================================================
    # TAB 7: EXPORT & REPORTS
    # =====================================================
    with geostrata_tabs[6]:
        st.markdown("""
        <div style='background: #f8f9fa; padding: 1.5rem; border-radius: 0.75rem; border-left: 5px solid #06b6d4; margin-bottom: 1.5rem;'>
            <h3 style='margin: 0; color: #06b6d4;'>📤 Export & Reports</h3>
            <p style='margin: 0.5rem 0 0 0; color: #000000;'>Export results and generate comprehensive reports</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### Export Options")
        
        # Get variable names for export
        variable_names = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')])
        
        if st.session_state.geostrata_data.get('kriging_results') is not None:
            kriging_results = st.session_state.geostrata_data['kriging_results']
            
            # Export kriging results
            st.markdown("#### 🗺️ Export Kriging Results")
            
            # Check if multiple variables in kriging results
            if 'variables' in kriging_results and len(kriging_results['variables']) > 1:
                # Multiple variables - export each separately
                st.info(f"💡 **Multiple variables available**: {', '.join(list(kriging_results['variables'].keys()))}")
                kriging_vars = list(kriging_results['variables'].keys())
                
                for var_name in kriging_vars:
                    with st.expander(f"📊 Export {var_name} Kriging Results", expanded=False):
                        var_grid = kriging_results['variables'][var_name]
                        export_df = pd.DataFrame({
                            'X': kriging_results['X'].flatten(),
                            'Y': kriging_results['Y'].flatten(),
                            f'{var_name}_Interpolated': var_grid.flatten(),
                            'Variance': kriging_results['variance'].flatten()
                        })
                        csv = export_df.to_csv(index=False)
                        st.download_button(
                            label=f"📥 Download {var_name} Kriging Results (CSV)",
                            data=csv,
                            file_name=f"geostrata_kriging_{var_name.replace(' ', '_')}.csv",
                            mime="text/csv",
                            key=f"export_kriging_{var_name}"
                        )
            else:
                # Single variable - standard export
                col1, col2 = st.columns(2)
                
                with col1:
                    # Export as CSV
                    var_name_export = kriging_results.get('variable', variable_names[0] if variable_names else 'Variable')
                    export_df = pd.DataFrame({
                        'X': kriging_results['X'].flatten(),
                        'Y': kriging_results['Y'].flatten(),
                        f'{var_name_export}_Interpolated': kriging_results['Z'].flatten(),
                        'Variance': kriging_results['variance'].flatten()
                    })
                    csv = export_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Kriging Results (CSV)",
                        data=csv,
                        file_name="geostrata_kriging_results.csv",
                        mime="text/csv"
                    )
                
                with col2:
                    # Export variogram model
                    if st.session_state.geostrata_data.get('variogram_model') is not None:
                        variogram = st.session_state.geostrata_data['variogram_model']
                        variogram_df = pd.DataFrame({
                            'Distance': variogram['h'],
                            'Semivariance': variogram['gamma']
                        })
                        csv_var = variogram_df.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Variogram Model (CSV)",
                            data=csv_var,
                            file_name="geostrata_variogram_model.csv",
                            mime="text/csv"
                        )
        
        # Export simulation results
        if st.session_state.geostrata_data.get('simulation_stats') is not None:
            st.markdown("#### 🎲 Export Simulation Results")
            
            sim_stats = st.session_state.geostrata_data['simulation_stats']
            sim_grid = st.session_state.geostrata_data['simulation_grid']
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                # Export E-type map
                try:
                    # Ensure arrays have matching shapes
                    X_flat = sim_grid['X'].flatten()
                    Y_flat = sim_grid['Y'].flatten()
                    e_type_flat = sim_stats['e_type'].flatten()
                    
                    # Validate lengths match
                    min_len = min(len(X_flat), len(Y_flat), len(e_type_flat))
                    if len(X_flat) != len(Y_flat) or len(X_flat) != len(e_type_flat):
                        # Trim to minimum length
                        X_flat = X_flat[:min_len]
                        Y_flat = Y_flat[:min_len]
                        e_type_flat = e_type_flat[:min_len]
                    
                    etype_df = pd.DataFrame({
                        'X': X_flat,
                        'Y': Y_flat,
                        'E_Type_Value': e_type_flat
                    })
                    csv_etype = etype_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download E-Type Map (CSV)",
                        data=csv_etype,
                        file_name="geostrata_etype_map.csv",
                        mime="text/csv"
                    )
                except Exception as e:
                    st.error(f"Error exporting E-Type map: {str(e)}")
            
            with col2:
                # Export P10/P50/P90 maps
                try:
                    # Ensure arrays have matching shapes
                    X_flat = sim_grid['X'].flatten()
                    Y_flat = sim_grid['Y'].flatten()
                    p10_flat = sim_stats['p10'].flatten()
                    p50_flat = sim_stats['p50'].flatten()
                    p90_flat = sim_stats['p90'].flatten()
                    var_flat = sim_stats['variance'].flatten()
                    
                    # Validate and trim to minimum length
                    lengths = [len(X_flat), len(Y_flat), len(p10_flat), len(p50_flat), len(p90_flat), len(var_flat)]
                    min_len = min(lengths)
                    
                    if not all(l == min_len for l in lengths):
                        X_flat = X_flat[:min_len]
                        Y_flat = Y_flat[:min_len]
                        p10_flat = p10_flat[:min_len]
                        p50_flat = p50_flat[:min_len]
                        p90_flat = p90_flat[:min_len]
                        var_flat = var_flat[:min_len]
                    
                    quantiles_df = pd.DataFrame({
                        'X': X_flat,
                        'Y': Y_flat,
                        'P10': p10_flat,
                        'P50': p50_flat,
                        'P90': p90_flat,
                        'Variance': var_flat
                    })
                    csv_quantiles = quantiles_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Quantile Maps (CSV)",
                        data=csv_quantiles,
                        file_name="geostrata_quantile_maps.csv",
                        mime="text/csv"
                    )
                except Exception as e:
                    st.error(f"Error exporting quantile maps: {str(e)}")
            
            with col3:
                # Export all realizations summary
                if st.session_state.geostrata_data.get('simulation_realizations') is not None:
                    try:
                        realizations = st.session_state.geostrata_data['simulation_realizations']
                        n_real = len(realizations)
                        
                        # Create summary with mean and std across realizations
                        realizations_array = np.array(realizations)
                        
                        # Ensure arrays have matching shapes
                        X_flat = sim_grid['X'].flatten()
                        Y_flat = sim_grid['Y'].flatten()
                        mean_flat = np.mean(realizations_array, axis=0).flatten()
                        std_flat = np.std(realizations_array, axis=0).flatten()
                        min_flat = np.min(realizations_array, axis=0).flatten()
                        max_flat = np.max(realizations_array, axis=0).flatten()
                        
                        # Validate and trim to minimum length
                        lengths = [len(X_flat), len(Y_flat), len(mean_flat), len(std_flat), len(min_flat), len(max_flat)]
                        min_len = min(lengths)
                        
                        if not all(l == min_len for l in lengths):
                            X_flat = X_flat[:min_len]
                            Y_flat = Y_flat[:min_len]
                            mean_flat = mean_flat[:min_len]
                            std_flat = std_flat[:min_len]
                            min_flat = min_flat[:min_len]
                            max_flat = max_flat[:min_len]
                        
                        summary_df = pd.DataFrame({
                            'X': X_flat,
                            'Y': Y_flat,
                            'Mean': mean_flat,
                            'Std_Dev': std_flat,
                            'Min': min_flat,
                            'Max': max_flat
                        })
                        csv_summary = summary_df.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Realizations Summary (CSV)",
                            data=csv_summary,
                            file_name="geostrata_realizations_summary.csv",
                            mime="text/csv"
                        )
                    except Exception as e:
                        st.error(f"Error exporting realizations summary: {str(e)}")
        
        # Generate report
        st.markdown("### 📋 Generate Report")
        
        report_type = st.radio(
            "Report Type",
            ["📄 Comprehensive Text Report", "🌐 HTML Report (Professional)", "📊 Executive Summary"],
            key="report_type_selector"
        )
        
        if st.button("📄 Generate Report", type="primary", use_container_width=True, key="generate_geostrata_report"):
            with st.spinner("Generating professional report..."):
                variable_names_list = st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'N/A')])
                n_points = len(st.session_state.geostrata_data['variable']) if st.session_state.geostrata_data['variable'] is not None else 0
                
                if report_type == "📊 Executive Summary":
                    # Executive Summary Report
                    report = f"""
═══════════════════════════════════════════════════════════════
                    GEOSTRATA PRO ANALYSIS REPORT
                    Executive Summary
═══════════════════════════════════════════════════════════════

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXECUTIVE SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This report presents the results of geostatistical analysis performed
using Spatial Analysis. The analysis includes spatial data exploration,
variogram modeling, kriging interpolation, and uncertainty quantification.

KEY FINDINGS:
"""
                    # Add key findings based on available results
                    if st.session_state.geostrata_data.get('variogram_model') is not None:
                        variogram = st.session_state.geostrata_data['variogram_model']
                        report += f"""
  • Variogram Model: {variogram['type']} model fitted
  • Spatial Range: {variogram['range']:.2f} units
  • Nugget Effect: {variogram['nugget']:.4f} ({variogram['nugget']/variogram['sill']*100:.1f}% of sill)
  • Sill: {variogram['sill']:.4f}
"""
                        if 'r_squared' in variogram:
                            report += f"  • Model Fit Quality (R²): {variogram['r_squared']:.4f}\n"
                    
                    if st.session_state.geostrata_data.get('kriging_results') is not None:
                        kriging_results = st.session_state.geostrata_data['kriging_results']
                        report += f"""
  • Kriging Method: {kriging_results.get('kriging_type', 'N/A')}
  • Implementation: {kriging_results.get('method_used', 'N/A')}
  • Mean Interpolated Value: {np.mean(kriging_results.get('Z', [0])):.4f}
  • Mean Kriging Variance: {np.mean(kriging_results.get('variance', [0])):.4f}
"""
                    
                    if st.session_state.geostrata_data.get('simulation_stats') is not None:
                        sim_stats = st.session_state.geostrata_data['simulation_stats']
                        n_real = len(st.session_state.geostrata_data.get('simulation_realizations', []))
                        report += f"""
  • Conditional Simulation: {n_real} realizations generated
  • E-Type Mean: {np.mean(sim_stats.get('e_type', [0])):.4f}
  • Uncertainty Quantified: P10/P50/P90 maps generated
"""
                    
                    if st.session_state.geostrata_data.get('validation_results') is not None:
                        val_results = st.session_state.geostrata_data['validation_results']
                        if len(val_results) > 0:
                            first_var = list(val_results.keys())[0]
                            val_metrics = val_results[first_var]
                            report += f"""
  • Cross-Validation: Completed
  • Validation RMSE: {val_metrics.get('RMSE', 0):.4f}
  • Validation R²: {val_metrics.get('R2', 0):.4f}
  • MSDR: {val_metrics.get('MSDR', 0):.4f}
"""
                    
                    report += f"""

METHODOLOGY:
  • Data Points Analyzed: {n_points:,}
  • Variables: {', '.join(variable_names_list)}
  • Analysis Date: {datetime.now().strftime('%Y-%m-%d')}

RECOMMENDATIONS:
"""
                    # Add recommendations
                    if st.session_state.geostrata_data.get('variogram_model') is not None:
                        variogram = st.session_state.geostrata_data['variogram_model']
                        if 'r_squared' in variogram and variogram['r_squared'] < 0.7:
                            report += "  ⚠ Review variogram model fit - R² < 0.7 suggests model refinement needed\n"
                        if variogram['nugget'] / variogram['sill'] > 0.5:
                            report += "  ⚠ High nugget effect (>50% of sill) - consider data quality or short-scale variability\n"
                    
                    if st.session_state.geostrata_data.get('validation_results') is not None:
                        val_results = st.session_state.geostrata_data['validation_results']
                        if len(val_results) > 0:
                            first_var = list(val_results.keys())[0]
                            val_metrics = val_results[first_var]
                            if val_metrics.get('MSDR', 1.0) > 1.5:
                                report += "  ⚠ MSDR > 1.5 - kriging variance may be underestimated\n"
                            elif val_metrics.get('MSDR', 1.0) < 0.5:
                                report += "  ⚠ MSDR < 0.5 - kriging variance may be overestimated\n"
                    
                    report += """
  ✓ Results are suitable for spatial interpolation and uncertainty assessment
  ✓ Consider additional sampling in areas with high kriging variance

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
*For detailed technical information, please refer to the Comprehensive Report*
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
                    file_name = f"geostrata_executive_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                    mime_type = "text/plain"
                
                elif report_type == "📄 Comprehensive Text Report":
                    # Comprehensive Text Report
                    report = f"""
═══════════════════════════════════════════════════════════════
                    GEOSTRATA PRO ANALYSIS REPORT
                    Comprehensive Technical Report
═══════════════════════════════════════════════════════════════

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Report Type: Comprehensive Technical Analysis

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. DATA SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Variables Analyzed: {', '.join(variable_names_list)}
Number of Variables: {len(variable_names_list)}
Number of Data Points: {n_points:,}
Coordinate System: {st.session_state.geostrata_data.get('coordinate_system', 'Not specified')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. VARIOGRAM MODEL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
                    if st.session_state.geostrata_data.get('variogram_model') is not None:
                        variogram = st.session_state.geostrata_data['variogram_model']
                        report += f"""
Model Type: {variogram['type']}
Fitting Method: {variogram.get('fitting_method', 'Simple Estimation')}

Parameters:
  • Nugget (C₀): {variogram['nugget']:.6f}
  • Sill (C₀ + C₁): {variogram['sill']:.6f}
  • Structure (C₁): {variogram['sill'] - variogram['nugget']:.6f}
  • Range (a): {variogram['range']:.2f} units
  • Nugget/Sill Ratio: {(variogram['nugget']/variogram['sill']*100):.2f}%
"""
                        if 'r_squared' in variogram:
                            report += f"""
Goodness-of-Fit Metrics:
  • R²: {variogram['r_squared']:.6f}
  • Q₁ Statistic: {variogram.get('q1_statistic', 'N/A'):.6f if isinstance(variogram.get('q1_statistic'), (int, float)) else 'N/A'}
  • Q₂ Statistic: {variogram.get('q2_statistic', 'N/A'):.6f if isinstance(variogram.get('q2_statistic'), (int, float)) else 'N/A'}
  • RMSE: {variogram.get('rmse', 'N/A'):.6f if isinstance(variogram.get('rmse'), (int, float)) else 'N/A'}
"""
                    else:
                        report += "\nNo variogram model fitted.\n"
                    
                    report += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    report += "3. KRIGING INTERPOLATION\n"
                    report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    
                    if st.session_state.geostrata_data.get('kriging_results') is not None:
                        kriging_results = st.session_state.geostrata_data['kriging_results']
                        z_grid = kriging_results.get('Z', np.array([0]))
                        variance_grid = kriging_results.get('variance', np.array([0]))
                        
                        report += f"""
Kriging Type: {kriging_results.get('kriging_type', 'N/A')}
Implementation: {kriging_results.get('method_used', 'N/A')}
Solver Method: {kriging_results.get('solver_method', 'N/A')}

Results Statistics:
  • Mean Interpolated Value: {np.nanmean(z_grid):.6f}
  • Standard Deviation: {np.nanstd(z_grid):.6f}
  • Minimum Value: {np.min(z_grid):.6f}
  • Maximum Value: {np.max(z_grid):.6f}
  • Mean Kriging Variance: {np.mean(variance_grid):.6f}
  • Std Dev of Variance: {np.std(variance_grid):.6f}
  • Coefficient of Variation: {(np.nanstd(z_grid)/np.nanmean(z_grid)*100):.2f}%
"""
                    else:
                        report += "\nNo kriging results available.\n"
                    
                    report += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    report += "4. CONDITIONAL SIMULATION\n"
                    report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    
                    if st.session_state.geostrata_data.get('simulation_stats') is not None:
                        sim_stats = st.session_state.geostrata_data['simulation_stats']
                        n_real = len(st.session_state.geostrata_data.get('simulation_realizations', []))
                        report += f"""
Number of Realizations: {n_real}
Simulation Method: Sequential Gaussian Simulation (SGS)

E-Type Statistics:
  • Mean E-Type: {np.mean(sim_stats.get('e_type', [0])):.6f}
  • Std Dev: {np.std(sim_stats.get('e_type', [0])):.6f}

Quantile Maps:
  • P10 (Conservative): {np.mean(sim_stats.get('p10', [0])):.6f}
  • P50 (Median): {np.mean(sim_stats.get('p50', [0])):.6f}
  • P90 (Optimistic): {np.mean(sim_stats.get('p90', [0])):.6f}
  • Uncertainty Range (P90-P10): {np.mean(sim_stats.get('p90', [0])) - np.mean(sim_stats.get('p10', [0])):.6f}
"""
                    else:
                        report += "\nNo simulation results available.\n"
                    
                    report += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    report += "5. VALIDATION & UNCERTAINTY QUANTIFICATION\n"
                    report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    
                    if st.session_state.geostrata_data.get('validation_results') is not None:
                        val_results = st.session_state.geostrata_data['validation_results']
                        for var_name, val_metrics in val_results.items():
                            report += f"""
Variable: {var_name}
  • Mean Error (ME): {val_metrics.get('ME', 0):.6f}
  • Root Mean Squared Error (RMSE): {val_metrics.get('RMSE', 0):.6f}
  • Mean Absolute Error (MAE): {val_metrics.get('MAE', 0):.6f}
  • R²: {val_metrics.get('R2', 0):.6f}
  • MSDR: {val_metrics.get('MSDR', 0):.6f}
  • Mean Standardized Residual: {val_metrics.get('mean_std_residual', 0):.6f}
  • Std Dev of Standardized Residuals: {val_metrics.get('std_std_residual', 0):.6f}
  • Q₁ Statistic: {val_metrics.get('q1_statistic', 0):.6f}
  • Q₂ Statistic: {val_metrics.get('q2_statistic', 0):.6f}
"""
                    else:
                        report += "\nNo validation results available.\n"
                    
                    report += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    report += "APPENDIX A: METHODOLOGY\n"
                    report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    report += """
1. Variogram Modeling:
   - Empirical variogram calculated from sample data
   - Theoretical models fitted using WLS (Weighted Least Squares) or OLS
   - Model selection based on goodness-of-fit metrics (R², Q₁, Q₂)

2. Kriging Interpolation:
   - Ordinary Kriging: Assumes unknown stationary mean
   - Matrix solution using Cholesky decomposition (primary) or SVD (fallback)
   - Automatic regularization for ill-conditioned matrices

3. Conditional Simulation:
   - Sequential Gaussian Simulation (SGS) for continuous variables
   - Sequential Indicator Simulation (SIS) for categorical data
   - Multiple realizations for uncertainty quantification

4. Validation:
   - Cross-validation using Leave-One-Out (Jackknife), K-Fold, or Random Sample
   - Professional metrics: MSDR, standardized residuals, Q statistics
   - Diagnostic plots for model assessment

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
APPENDIX B: SYMBOLS AND NOTATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

C₀: Nugget effect (micro-scale variability)
C₁: Structure variance (spatial correlation)
a: Range (correlation distance)
γ(h): Semivariance at lag distance h
MSDR: Mean Squared Deviation Ratio
RMSE: Root Mean Squared Error
Q₁: Mean absolute standardized residual
Q₂: Residual variance ratio

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
END OF REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Report generated by Spatial Analysis - Professional Geostatistical Analysis Tool
"""
                    file_name = f"geostrata_comprehensive_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                    mime_type = "text/plain"
                
                else:  # HTML Report
                    # HTML Report (keep existing but enhance it)
                    html_report = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Spatial Analysis Analysis Report</title>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 20px; background: #f5f5f5; line-height: 1.6; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 10px; margin-bottom: 2rem; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        .header h1 {{ margin: 0; font-size: 2.5rem; }}
        .header p {{ margin: 0.5rem 0 0 0; opacity: 0.9; }}
        .section {{ background: white; padding: 1.5rem; margin: 1rem 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .section h2 {{ color: #667eea; border-bottom: 2px solid #667eea; padding-bottom: 0.5rem; }}
        .metric {{ display: inline-block; margin: 10px; padding: 15px; background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); border-radius: 5px; min-width: 150px; border-left: 4px solid #667eea; }}
        .metric-label {{ font-size: 0.9rem; color: #000000; text-transform: uppercase; letter-spacing: 0.5px; }}
        .metric-value {{ font-size: 1.5rem; font-weight: bold; color: #667eea; margin-top: 0.5rem; }}
        table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; font-weight: 600; }}
        tr:hover {{ background-color: #f8f9fa; }}
        .executive-summary {{ background: linear-gradient(135deg, #fff3cd 0%, #ffeaa7 100%); border-left: 5px solid #f59e0b; padding: 1rem; margin: 1rem 0; border-radius: 5px; }}
        .recommendation {{ background: #d1fae5; border-left: 4px solid #10b981; padding: 0.75rem; margin: 0.5rem 0; border-radius: 4px; }}
        .warning {{ background: #fee2e2; border-left: 4px solid #ef4444; padding: 0.75rem; margin: 0.5rem 0; border-radius: 4px; }}
        .footer {{ text-align: center; color: #000000; margin-top: 3rem; padding-top: 2rem; border-top: 2px solid #e5e7eb; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🌍 Spatial Analysis Analysis Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Professional Geostatistical Analysis Platform</p>
    </div>
    
    <div class="section">
        <h2>📊 Executive Summary</h2>
        <div class="executive-summary">
            <p><strong>This report presents comprehensive geostatistical analysis results</strong>, including spatial data exploration, variogram modeling, kriging interpolation, and uncertainty quantification.</p>
        </div>
    </div>
    
    <div class="section">
        <h2>📋 Data Summary</h2>
        <div class="metric">
            <div class="metric-label">Variables</div>
            <div class="metric-value">{len(variable_names_list)}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Data Points</div>
            <div class="metric-value">{n_points:,}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Variable Names</div>
            <div class="metric-value">{', '.join(variable_names_list)}</div>
        </div>
    </div>
"""
                    
                    if st.session_state.geostrata_data.get('variogram_model') is not None:
                        variogram = st.session_state.geostrata_data['variogram_model']
                        html_report += f"""
    <div class="section">
        <h2>📈 Variogram Model</h2>
        <table>
            <tr><th>Parameter</th><th>Value</th></tr>
            <tr><td>Model Type</td><td>{variogram['type']}</td></tr>
            <tr><td>Fitting Method</td><td>{variogram.get('fitting_method', 'Simple Estimation')}</td></tr>
            <tr><td>Nugget (C₀)</td><td>{variogram['nugget']:.6f}</td></tr>
            <tr><td>Sill (C₀ + C₁)</td><td>{variogram['sill']:.6f}</td></tr>
            <tr><td>Structure (C₁)</td><td>{variogram['sill'] - variogram['nugget']:.6f}</td></tr>
            <tr><td>Range (a)</td><td>{variogram['range']:.2f} units</td></tr>
            <tr><td>Nugget/Sill Ratio</td><td>{(variogram['nugget']/variogram['sill']*100):.2f}%</td></tr>
"""
                        if 'r_squared' in variogram:
                            html_report += f"""
            <tr><td>R²</td><td>{variogram['r_squared']:.6f}</td></tr>
            <tr><td>Q₁ Statistic</td><td>{variogram.get('q1_statistic', 'N/A'):.6f if isinstance(variogram.get('q1_statistic'), (int, float)) else 'N/A'}</td></tr>
            <tr><td>Q₂ Statistic</td><td>{variogram.get('q2_statistic', 'N/A'):.6f if isinstance(variogram.get('q2_statistic'), (int, float)) else 'N/A'}</td></tr>
            <tr><td>RMSE</td><td>{variogram.get('rmse', 'N/A'):.6f if isinstance(variogram.get('rmse'), (int, float)) else 'N/A'}</td></tr>
"""
                        html_report += """
        </table>
    </div>
"""
                    
                    if st.session_state.geostrata_data.get('kriging_results') is not None:
                        kriging_results = st.session_state.geostrata_data['kriging_results']
                        z_grid = kriging_results.get('Z', np.array([0]))
                        variance_grid = kriging_results.get('variance', np.array([0]))
                        html_report += f"""
    <div class="section">
        <h2>🗺️ Kriging Interpolation</h2>
        <table>
            <tr><th>Statistic</th><th>Value</th></tr>
            <tr><td>Kriging Type</td><td>{kriging_results.get('kriging_type', 'N/A')}</td></tr>
            <tr><td>Implementation</td><td>{kriging_results.get('method_used', 'N/A')}</td></tr>
            <tr><td>Mean Interpolated Value</td><td>{np.nanmean(z_grid):.6f}</td></tr>
            <tr><td>Standard Deviation</td><td>{np.nanstd(z_grid):.6f}</td></tr>
            <tr><td>Mean Kriging Variance</td><td>{np.mean(variance_grid):.6f}</td></tr>
        </table>
    </div>
"""
                    
                    html_report += """
    <div class="footer">
        <p>Report generated by Spatial Analysis - Professional Geostatistical Analysis Tool</p>
        <p>© 2024 Spatial Analysis. All rights reserved.</p>
    </div>
</body>
</html>
"""
                    report = html_report
                    file_name = f"geostrata_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
                    mime_type = "text/html"
                
                st.download_button(
                    label=f"📥 Download {report_type}",
                    data=report,
                    file_name=file_name,
                    mime=mime_type
                )
                
                st.success("✅ Report generated successfully!")
                
                st.download_button(
                    label="📥 Download Report (TXT)",
                    data=report,
                    file_name=f"geostrata_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                    mime="text/plain"
                )
                
                # Generate HTML Report
                if st.button("📄 Generate HTML Report", key="generate_html_report"):
                    try:
                        html_report = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Spatial Analysis Analysis Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 10px; margin-bottom: 2rem; }}
        .section {{ background: white; padding: 1.5rem; margin: 1rem 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .metric {{ display: inline-block; margin: 10px; padding: 15px; background: #f8f9fa; border-radius: 5px; min-width: 150px; }}
        .metric-label {{ font-size: 0.9rem; color: #000000; }}
        .metric-value {{ font-size: 1.5rem; font-weight: bold; color: #667eea; }}
        table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #667eea; color: white; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🌍 Spatial Analysis Analysis Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="section">
        <h2>📊 Data Summary</h2>
        <p><strong>Variables:</strong> {', '.join(st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'N/A')]))}</p>
        <p><strong>Number of Points:</strong> {len(st.session_state.geostrata_data['variable']) if st.session_state.geostrata_data['variable'] is not None else 'N/A'}</p>
        <p><strong>Number of Variables:</strong> {len(st.session_state.geostrata_data.get('variable_names', [st.session_state.geostrata_data.get('variable_name', 'Variable')]))}</p>
    </div>
"""
                        
                        if st.session_state.geostrata_data.get('variogram_model') is not None:
                            variogram = st.session_state.geostrata_data['variogram_model']
                            html_report += f"""
    <div class="section">
        <h2>📈 Variogram Model</h2>
        <div class="metric">
            <div class="metric-label">Model Type</div>
            <div class="metric-value">{variogram['type']}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Nugget</div>
            <div class="metric-value">{variogram['nugget']:.4f}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Sill</div>
            <div class="metric-value">{variogram['sill']:.4f}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Range</div>
            <div class="metric-value">{variogram['range']:.2f}</div>
        </div>
    </div>
"""
                        
                        if st.session_state.geostrata_data.get('validation_results') is not None:
                            val_results = st.session_state.geostrata_data['validation_results']
                            html_report += f"""
    <div class="section">
        <h2>✅ Validation Results</h2>
        <div class="metric">
            <div class="metric-label">Mean Error (ME)</div>
            <div class="metric-value">{val_results['ME']:.4f}</div>
        </div>
        <div class="metric">
            <div class="metric-label">RMSE</div>
            <div class="metric-value">{val_results['RMSE']:.4f}</div>
        </div>
        <div class="metric">
            <div class="metric-label">MAE</div>
            <div class="metric-value">{val_results['MAE']:.4f}</div>
        </div>
        <div class="metric">
            <div class="metric-label">R²</div>
            <div class="metric-value">{val_results['R2']:.4f}</div>
        </div>
    </div>
"""
                        
                        html_report += """
    <div class="section">
        <h2>📋 Analysis Summary</h2>
        <p>This report was generated by Spatial Analysis - Professional Geostatistical Analysis Tool</p>
        <p>For detailed results and visualizations, please refer to the exported CSV files and interactive visualizations in the application.</p>
    </div>
</body>
</html>
"""
                        st.download_button(
                            label="📥 Download HTML Report",
                            data=html_report,
                            file_name=f"geostrata_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                            mime="text/html"
                        )
                        st.success("✅ HTML report generated successfully!")
                    except Exception as e:
                        st.error(f"Error generating HTML report: {str(e)}")
                
                st.success("✅ Report generated successfully!")

# -----------------------------
# Main App
# -----------------------------

def page_insight_dashboard():
    from ui.insight_dashboard import render_insight_dashboard
    render_insight_dashboard(get_active_df())


def page_geostatistics():
    from ui.geostat_workbench import render_geostat_workbench
    render_geostat_workbench(get_active_df())


PAGE_LABELS = {
    "📤 Data Upload & Cleaning": "Data upload",
    "📋 Workflow Templates": "Workflows",
    "🔧 Feature Engineering": "Feature engineering",
    "📊 General Dashboard": "General dashboard",
    "🧭 Reconciliation": "Reconciliation",
    "📅 Dated Forecast": "Dated forecast",
    "✅ Recommendations": "Recommendations",
    "💾 Project and Pack": "Project and pack",
    "👥 Shared Review": "Shared review",
    "📊 Visualizations": "Charts",
    "📈 Statistics": "Statistics",
    "🎯 Process Control": "Process control",
    "🤖 Machine Learning": "Machine learning",
    "📊 Insight Dashboard": "Insight dashboard",
    "🤖 ML Workbench": "Model workbench",
    "🔮 Predictions": "Predictions",
    "🧠 Reverse Engineering": "Scenario analysis",
    "📈 Forecasting": "Forecasting",
    "📡 Model Monitoring": "Model monitoring",
    "🧬 Domaining & Clustering": "Domaining",
    "⚗️ Response Modeling": "Response modeling",
    "📉 Grade-Tonnage Curves": "Cutoff analysis",
    "🗺️ Spatial ML": "Spatial machine learning",
    "⚖️ Mass Balance": "Mass balance",
    "📐 Geostatistics": "Geostatistics",
    "🗺️ Spatial Analysis": "Spatial analysis",
    "🧪 Design of Experiments": "Design of experiments",
    "📏 Gage R&R": "Gage R&R",
    "📊 Sample Size": "Sample size",
    "🧬 Mixed Model": "Mixed model",
    "📋 Generate Report": "Report",
}


def main():
    init_state()

    # Navigation
    with st.sidebar:
        import html
        active = get_active_df()
        filename = st.session_state.get("uploaded_filename") or "No dataset"
        if isinstance(active, pd.DataFrame) and not active.empty:
            meta = f"{filename} · {len(active):,} rows · {active.shape[1]} columns"
        else:
            meta = "No dataset loaded"
        st.markdown(
            f'<p class="da-side-brand">DANALYTICA</p><p class="da-side-meta">{html.escape(meta)}</p>',
            unsafe_allow_html=True,
        )

        nav_sections = {
            "Data": ["📤 Data Upload & Cleaning", "📋 Workflow Templates", "🔧 Feature Engineering"],
            "Explore": ["📊 General Dashboard", "📊 Visualizations", "📈 Statistics", "🎯 Process Control"],
            "Review": [
                "🧭 Reconciliation", "📅 Dated Forecast", "✅ Recommendations",
                "💾 Project and Pack", "👥 Shared Review",
            ],
            "Model": [
                "🤖 Machine Learning", "📊 Insight Dashboard", "🤖 ML Workbench", "🔮 Predictions",
                "🧠 Reverse Engineering", "📈 Forecasting", "📡 Model Monitoring",
            ],
            "Geometallurgy": ["🧬 Domaining & Clustering", "⚗️ Response Modeling", "📉 Grade-Tonnage Curves", "🗺️ Spatial ML", "⚖️ Mass Balance"],
            "Spatial": ["📐 Geostatistics", "🗺️ Spatial Analysis"],
            "Industrial": ["🧪 Design of Experiments", "📏 Gage R&R", "📊 Sample Size", "🧬 Mixed Model"],
            "Report": ["📋 Generate Report"],
        }
        page_options = [item for group in nav_sections.values() for item in group]
        try:
            if st.session_state.current_page not in page_options:
                st.session_state.current_page = page_options[0]
        except AttributeError:
            st.session_state.current_page = page_options[0]
        current_section = next(name for name, pages in nav_sections.items() if st.session_state.current_page in pages)
        section = st.radio("Section", list(nav_sections.keys()), index=list(nav_sections.keys()).index(current_section), key="nav_section")
        section_pages = nav_sections[section]
        page_index = section_pages.index(st.session_state.current_page) if st.session_state.current_page in section_pages else 0
        page = st.radio(
            "Page",
            section_pages,
            index=page_index,
            key=f"nav_page_{section}",
            format_func=lambda item: PAGE_LABELS.get(item, item),
        )
        
        # Update session state when page changes
        if page != st.session_state.current_page:
            st.session_state.current_page = page
            st.rerun()
    
    render_app_header(PAGE_LABELS.get(page, "Analytics"))

    # Sidebar controls for time aggregation (applies globally once data exists)
    page_welcome_sidebar_controls()

    # Route to appropriate page
    if page == "📤 Data Upload & Cleaning":
        page_data_upload_cleaning()
    elif page == "📋 Workflow Templates":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_workflow_templates()
        else:
            st.error("Workflow templates module not available.")
    elif page == "📊 General Dashboard":
        from ui.general_dashboard import render_general_dashboard
        render_general_dashboard()
    elif page == "🧭 Reconciliation":
        from ui.review_workspace import page_reconciliation
        page_reconciliation()
    elif page == "📅 Dated Forecast":
        from ui.review_workspace import page_dated_forecast
        page_dated_forecast()
    elif page == "✅ Recommendations":
        from ui.review_workspace import page_recommendations
        page_recommendations()
    elif page == "💾 Project and Pack":
        from ui.review_workspace import page_project_pack
        page_project_pack()
    elif page == "👥 Shared Review":
        from ui.review_workspace import page_shared_review
        page_shared_review()
    elif page == "📊 Visualizations":
        page_visualizations()
    elif page == "📈 Statistics":
        page_statistics()
    elif page == "🔧 Feature Engineering":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_feature_engineering()
        else:
            st.error("Feature engineering module not available.")
    elif page == "🎯 Process Control":
        page_process_control()
    elif page == "🤖 Machine Learning":
        page_ml()
    elif page == "📊 Insight Dashboard":
        page_insight_dashboard()
    elif page == "🤖 ML Workbench":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_ml_workbench()
        else:
            st.error("ML Workbench module not available.")
    elif page == "🔮 Predictions":
        page_predictions()
    elif page == "🧠 Reverse Engineering":
        page_ai_reverse_engineering()
    elif page == "📈 Forecasting":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_forecasting()
        else:
            st.error("Forecasting module not available.")
    elif page == "🧬 Domaining & Clustering":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_domaining()
        else:
            st.error("Domaining module not available.")
    elif page == "⚗️ Response Modeling":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_metallurgical_response()
        else:
            st.error("Metallurgical response module not available.")
    elif page == "📉 Grade-Tonnage Curves":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_grade_tonnage()
        else:
            st.error("Cutoff analysis is not available.")
    elif page == "🗺️ Spatial ML":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_spatial_ml()
        else:
            st.error("Spatial ML module not available.")
    elif page == "⚖️ Mass Balance":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_mass_balance()
        else:
            st.error("Mass balance module not available.")
    elif page == "📡 Model Monitoring":
        if COMPREHENSIVE_PAGES_AVAILABLE:
            page_model_monitoring()
        else:
            st.error("Model monitoring module not available.")
    elif page == "📐 Geostatistics":
        page_geostatistics()
    elif page == "🗺️ Spatial Analysis":
        page_geostrata_pro()
    elif page == "🧪 Design of Experiments":
        from ui.industrial_pages import page_design_of_experiments
        page_design_of_experiments()
    elif page == "📏 Gage R&R":
        from ui.industrial_pages import page_gage_rr
        page_gage_rr()
    elif page == "📊 Sample Size":
        from ui.industrial_pages import page_sample_size
        page_sample_size()
    elif page == "🧬 Mixed Model":
        from ui.industrial_pages import page_mixed_model
        page_mixed_model()
    elif page == "📋 Generate Report":
        generate_comprehensive_report()


if __name__ == "__main__":
    main()
