"""
Custom Theme for GeoMetrix Pro
This file contains the custom styling to match the professional dark blue theme
"""

import streamlit as st

def apply_custom_theme():
    """Apply the professional dark blue theme to match the screenshot"""
    
    # Custom CSS with dark blue theme
    st.markdown("""
    <style>
        /* Main Theme Colors */
        :root {
            --background-dark: #0f172a;
            --background-card: #1e293b;
            --text-primary: #f8fafc;
            --text-secondary: #cbd5e1;
            --accent-blue: #2563eb;
            --accent-purple: #7c3aed;
            --accent-green: #10b981;
            --accent-orange: #f97316;
            --accent-red: #ef4444;
            --border-color: #334155;
        }
        
        /* Main Background */
        .stApp {
            background-color: var(--background-dark);
            color: var(--text-primary);
        }
        
        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: var(--background-dark);
            border-right: 1px solid var(--border-color);
        }
        
        /* Headers */
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-primary) !important;
            font-weight: 600 !important;
        }
        
        /* Metric Cards */
        div[data-testid="stMetric"] {
            background-color: var(--background-card);
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            margin-bottom: 1rem;
        }
        
        div[data-testid="stMetric"] > div {
            justify-content: center;
        }
        
        div[data-testid="stMetric"] label {
            color: var(--text-secondary) !important;
            font-size: 0.875rem !important;
            font-weight: 500 !important;
        }
        
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: var(--text-primary) !important;
            font-size: 1.875rem !important;
            font-weight: 700 !important;
        }
        
        /* Cards */
        div.stCard, div[data-testid="stBlock"] {
            background-color: var(--background-card);
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            border: 1px solid var(--border-color);
        }
        
        /* Dataframe */
        .dataframe {
            background-color: var(--background-card) !important;
            color: var(--text-primary) !important;
        }
        
        .dataframe th {
            background-color: rgba(37, 99, 235, 0.1) !important;
            color: var(--text-primary) !important;
            font-weight: 600 !important;
        }
        
        .dataframe td {
            color: var(--text-secondary) !important;
        }
        
        /* Buttons */
        button[kind="primary"] {
            background-color: var(--accent-blue) !important;
            color: white !important;
        }
        
        button[kind="secondary"] {
            border: 1px solid var(--accent-blue) !important;
            color: var(--accent-blue) !important;
        }
        
        /* Inputs */
        input, textarea, select, .stSelectbox, .stMultiselect {
            background-color: var(--background-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-color) !important;
        }
        
        /* Tabs */
        div[data-baseweb="tab-list"] {
            background-color: var(--background-card) !important;
            border-radius: 8px;
        }
        
        button[data-baseweb="tab"] {
            color: var(--text-secondary) !important;
        }
        
        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--text-primary) !important;
            background-color: rgba(37, 99, 235, 0.1) !important;
        }
        
        /* Custom Metric Cards */
        .metric-card {
            background-color: var(--background-card);
            border-radius: 8px;
            padding: 1.5rem;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            border: 1px solid var(--border-color);
            margin-bottom: 1rem;
        }
        
        .metric-card.blue {
            background: linear-gradient(135deg, #1e3a8a, #3b82f6);
        }
        
        .metric-card.purple {
            background: linear-gradient(135deg, #581c87, #8b5cf6);
        }
        
        .metric-card.green {
            background: linear-gradient(135deg, #065f46, #10b981);
        }
        
        .metric-card.orange {
            background: linear-gradient(135deg, #7c2d12, #f97316);
        }
        
        .metric-value {
            font-size: 2.25rem;
            font-weight: 700;
            color: white;
            margin-bottom: 0.5rem;
        }
        
        .metric-label {
            font-size: 0.875rem;
            font-weight: 500;
            color: rgba(255, 255, 255, 0.8);
        }
        
        /* Icons */
        .icon-container {
            display: flex;
            justify-content: center;
            align-items: center;
            margin-bottom: 0.75rem;
        }
        
        .icon {
            font-size: 1.5rem;
            color: white;
        }
        
        /* Data Quality Analysis Section */
        .data-quality-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
        }
        
        /* Data Preview Section */
        .data-preview-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
            margin-top: 2rem;
        }
        
        /* Column Types Section */
        .column-types-container {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
            margin-top: 1.5rem;
        }
        
        .column-type-item {
            display: flex;
            justify-content: space-between;
            padding: 0.5rem 0;
            border-bottom: 1px solid var(--border-color);
        }
    </style>
    """, unsafe_allow_html=True)

def create_custom_metric(label, value, icon, color="blue"):
    """Create a custom metric card with icon"""
    html = f"""
    <div class="metric-card {color}">
        <div class="icon-container">
            <i class="fas {icon} icon"></i>
        </div>
        <div class="metric-value">{value}</div>
        <div class="metric-label">{label}</div>
    </div>
    """
    return html

def create_metrics_row(metrics_data):
    """Create a row of custom metrics"""
    cols = st.columns(len(metrics_data))
    
    for i, (label, value, icon, color) in enumerate(metrics_data):
        with cols[i]:
            st.markdown(create_custom_metric(label, value, icon, color), unsafe_allow_html=True)

def create_data_quality_header():
    """Create the Data Quality Analysis header with buttons"""
    st.markdown("""
    <div class="data-quality-header">
        <h3 style="margin: 0;">
            <i class="fas fa-chart-bar" style="margin-right: 0.5rem;"></i>
            Data Quality Analysis
        </h3>
        <div>
            <button style="background-color: #2563eb; border: none; color: white; padding: 0.5rem 1rem; border-radius: 0.375rem; margin-right: 0.5rem;">
                <i class="fas fa-eye" style="margin-right: 0.5rem;"></i>
                Hide Preview
            </button>
            <button style="background-color: #ef4444; border: none; color: white; padding: 0.5rem 1rem; border-radius: 0.375rem;">
                <i class="fas fa-trash" style="margin-right: 0.5rem;"></i>
                Reset Data
            </button>
        </div>
    </div>
    """, unsafe_allow_html=True)

def create_data_preview_header():
    """Create the Data Preview header with dropdown"""
    st.markdown("""
    <div class="data-preview-header">
        <h3 style="margin: 0;">
            <i class="fas fa-table" style="margin-right: 0.5rem;"></i>
            Data Preview
        </h3>
        <div>
            <span style="margin-right: 0.5rem; color: #cbd5e1;">Show rows:</span>
            <select style="background-color: #1e293b; color: #f8fafc; border: 1px solid #334155; padding: 0.25rem 0.5rem; border-radius: 0.375rem;">
                <option>10</option>
                <option>25</option>
                <option>50</option>
                <option>100</option>
            </select>
        </div>
    </div>
    """, unsafe_allow_html=True)

def create_column_types_section(column_types):
    """Create the Column Types section"""
    st.markdown("<h4>Column Types</h4>", unsafe_allow_html=True)
    
    cols = st.columns(3)
    
    with cols[0]:
        for name, count in column_types.items():
            st.markdown(f"""
            <div class="column-type-item">
                <span>{name}:</span>
                <span>{count}</span>
            </div>
            """, unsafe_allow_html=True)
    
    with cols[1]:
        st.markdown("""
        <h5>Data Issues</h5>
        <div class="column-type-item">
            <span>Missing values:</span>
            <span style="color: #10b981;">0</span>
        </div>
        <div class="column-type-item">
            <span>Duplicate rows:</span>
            <span style="color: #10b981;">0</span>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[2]:
        st.markdown("""
        <h5>Memory Usage</h5>
        <div class="column-type-item">
            <span>Estimated size:</span>
            <span>0.21 MB</span>
        </div>
        """, unsafe_allow_html=True)
