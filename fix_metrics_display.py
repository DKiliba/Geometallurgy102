"""
Fix the metrics display issue in GeoMetrix Pro

This script fixes the issue where HTML code for metrics cards is displayed
as raw text instead of being properly rendered in the application.
"""

import os
import sys
import streamlit as st

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def add_font_awesome():
    """Add Font Awesome to the page to ensure icons work"""
    st.markdown("""
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    """, unsafe_allow_html=True)

def fix_metric_cards():
    """Create proper metric cards that will render correctly"""
    # Add basic CSS for metric cards
    st.markdown("""
    <style>
    .metric-card {
        background-color: #1e293b;
        border-radius: 8px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        border: 1px solid #334155;
        margin-bottom: 1rem;
    }
    
    .metric-card.blue {
        background: linear-gradient(135deg, #1e3a8a, #3b82f6);
        border: none;
    }
    
    .metric-card.purple {
        background: linear-gradient(135deg, #581c87, #8b5cf6);
        border: none;
    }
    
    .metric-card.green {
        background: linear-gradient(135deg, #065f46, #10b981);
        border: none;
    }
    
    .metric-card.orange {
        background: linear-gradient(135deg, #7c2d12, #f97316);
        border: none;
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
        color: rgba(255, 255, 255, 0.9);
    }
    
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
    </style>
    """, unsafe_allow_html=True)
    
    # Add Font Awesome for icons
    add_font_awesome()
    
    # Create row of metrics using proper HTML/CSS
    st.markdown("""
    <div style="display: flex; gap: 1rem; margin-bottom: 1.5rem;">
        <div class="metric-card blue">
            <div class="icon-container">
                <i class="fas fa-chart-line icon"></i>
            </div>
            <div class="metric-value">15+</div>
            <div class="metric-label">Analysis Tools</div>
        </div>
        
        <div class="metric-card purple">
            <div class="icon-container">
                <i class="fas fa-robot icon"></i>
            </div>
            <div class="metric-value">5+</div>
            <div class="metric-label">AI Models</div>
        </div>
        
        <div class="metric-card green">
            <div class="icon-container">
                <i class="fas fa-chart-pie icon"></i>
            </div>
            <div class="metric-value">20+</div>
            <div class="metric-label">Chart Types</div>
        </div>
        
        <div class="metric-card orange">
            <div class="icon-container">
                <i class="fas fa-lightbulb icon"></i>
            </div>
            <div class="metric-value">100%</div>
            <div class="metric-label">Data Insights</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def modify_streamlit_enhancements():
    """Create a modified version of the streamlit_enhancements.py file"""
    # Make a backup if it doesn't exist yet
    if os.path.exists("streamlit_enhancements.py") and not os.path.exists("streamlit_enhancements.py.bak"):
        os.rename("streamlit_enhancements.py", "streamlit_enhancements.py.bak")
    
    # Write the fixed version
    with open("streamlit_enhancements.py", "w") as f:
        f.write("""import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
import seaborn as sns
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller, acf, pacf
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.arima.model import ARIMA
from scipy import stats
import statsmodels.api as sm
from sklearn.inspection import permutation_importance
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

# Enhanced styling for a more professional appearance
def apply_professional_styling():
    # Check if dark theme is enabled
    import os
    theme = os.environ.get("GEOMETRIX_THEME", "light")
    
    if theme == "dark":
        # Dark blue professional theme
        st.markdown('''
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
            
            /* Custom Metric Cards */
            .metric-card {
                background-color: var(--background-card);
                border-radius: 8px;
                padding: 1.5rem;
                text-align: center;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
                border: 1px solid var(--border-color);
                margin-bottom: 1rem;
            }
            
            .metric-card.blue {
                background: linear-gradient(135deg, #1e3a8a, #3b82f6);
                border: none;
            }
            
            .metric-card.purple {
                background: linear-gradient(135deg, #581c87, #8b5cf6);
                border: none;
            }
            
            .metric-card.green {
                background: linear-gradient(135deg, #065f46, #10b981);
                border: none;
            }
            
            .metric-card.orange {
                background: linear-gradient(135deg, #7c2d12, #f97316);
                border: none;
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
                color: rgba(255, 255, 255, 0.9);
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
        </style>
        
        <!-- Add Font Awesome for icons -->
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
        ''', unsafe_allow_html=True)
    else:
        # Light modern professional theme
        st.markdown('''
        <style>
            /* Include your light theme CSS here */
            /* Custom Metric Cards for light theme */
            .metric-card {
                background-color: white;
                border-radius: 8px;
                padding: 1.5rem;
                text-align: center;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                margin-bottom: 1rem;
            }
            
            .metric-card.blue {
                background: linear-gradient(135deg, #1e40af, #3b82f6);
                border: none;
            }
            
            .metric-card.purple {
                background: linear-gradient(135deg, #6b21a8, #8b5cf6);
                border: none;
            }
            
            .metric-card.green {
                background: linear-gradient(135deg, #047857, #10b981);
                border: none;
            }
            
            .metric-card.orange {
                background: linear-gradient(135deg, #b45309, #f59e0b);
                border: none;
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
                color: rgba(255, 255, 255, 0.9);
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
        </style>
        
        <!-- Add Font Awesome for icons -->
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
        ''', unsafe_allow_html=True)

# Function to create a professional dashboard header
def create_dashboard_header():
    """Create a professional dashboard header with metrics"""
    # Check if dark theme is enabled
    import os
    theme = os.environ.get("GEOMETRIX_THEME", "light")
    
    # Logo HTML
    logo_html = """
    <svg width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="40" height="40" rx="8" fill="url(#paint0_linear)"/>
        <path d="M11 29V11H15.5L20 20L24.5 11H29V29H24.5V17.5L20 26.5L15.5 17.5V29H11Z" fill="white"/>
        <defs>
            <linearGradient id="paint0_linear" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
                <stop stop-color="#1E3A8A"/>
                <stop offset="1" stop-color="#3B82F6"/>
            </linearGradient>
        </defs>
    </svg>
    """
    
    # Create header with logo
    st.markdown(f"""
    <div style="background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%); padding: 2rem; border-radius: 0.5rem; margin-bottom: 2rem; color: white;">
        <div style="display: flex; align-items: center; margin-bottom: 1rem;">
            <div style="margin-right: 1rem;">{logo_html}</div>
            <div>
                <h1 style="margin: 0; font-weight: 700; font-size: 2rem;">GeoMetrix Pro</h1>
                <p style="margin: 0; opacity: 0.8;">Advanced Geometallurgical Analytics Platform</p>
            </div>
            <div style="margin-left: auto; display: flex; align-items: center;">
                <div style="margin-right: 20px; font-size: 0.9rem;">
                    <span style="opacity: 0.8;">Enterprise Edition</span> <span style="background: rgba(255,255,255,0.2); padding: 2px 8px; border-radius: 10px; font-size: 0.8rem;">PRO</span>
                </div>
                <div>
                    <i class="fas fa-user-circle" style="font-size: 1.8rem;"></i>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Create custom metrics row with gradient backgrounds
    st.markdown("""
    <div style="display: flex; gap: 1rem; margin-bottom: 1.5rem;">
        <div class="metric-card blue">
            <div class="icon-container">
                <i class="fas fa-chart-line icon"></i>
            </div>
            <div class="metric-value">15+</div>
            <div class="metric-label">Analysis Tools</div>
        </div>
        
        <div class="metric-card purple">
            <div class="icon-container">
                <i class="fas fa-robot icon"></i>
            </div>
            <div class="metric-value">5+</div>
            <div class="metric-label">AI Models</div>
        </div>
        
        <div class="metric-card green">
            <div class="icon-container">
                <i class="fas fa-chart-pie icon"></i>
            </div>
            <div class="metric-value">20+</div>
            <div class="metric-label">Chart Types</div>
        </div>
        
        <div class="metric-card orange">
            <div class="icon-container">
                <i class="fas fa-lightbulb icon"></i>
            </div>
            <div class="metric-value">100%</div>
            <div class="metric-label">Data Insights</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
        """)
    
    print("✅ streamlit_enhancements.py file has been updated.")

if __name__ == "__main__":
    print("Fixing GeoMetrix Pro metrics display issue...")
    modify_streamlit_enhancements()
    print("✅ Fix complete! Now restart the application with:")
    print("   python main.py --mode dashboard --theme dark")
