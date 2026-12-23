"""
Module connection handler for GeoMetrix Pro

This script ensures all modules are properly connected and that Font Awesome icons are loaded
"""

import os
import sys
import streamlit as st

# Add module search paths
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load settings
try:
    import json
    settings_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
    if os.path.exists(settings_file):
        with open(settings_file, "r") as f:
            settings = json.load(f)
            # Set environment variables from settings
            for key, value in settings.items():
                if isinstance(value, str):
                    os.environ[f"GEOMETRIX_{key.upper()}"] = value
except Exception as e:
    print(f"Note: Error loading settings: {str(e)}")

print("Connecting GeoMetrix Pro modules...")

# Add Font Awesome link to ensure icons work
def add_font_awesome():
    """Add Font Awesome CSS to ensure icons render correctly"""
    if 'font_awesome_loaded' not in st.session_state:
        st.markdown("""
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
        """, unsafe_allow_html=True)
        st.session_state.font_awesome_loaded = True