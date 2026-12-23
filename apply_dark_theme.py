#!/usr/bin/env python3
"""
Dark Theme Injector for GeoMetrix Pro
This script directly injects dark theme CSS into Geometallurgy101.py
"""

import os
import sys
import shutil

# Dark theme CSS
DARK_THEME_CSS = """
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
        background-color: var(--background-dark) !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: var(--background-dark) !important;
        border-right: 1px solid var(--border-color) !important;
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: var(--text-primary) !important;
        font-weight: 600 !important;
    }
    
    /* Cards and containers */
    .stCard, div[data-testid="stDecoration"] {
        background-color: var(--background-card) !important;
        border-radius: 0.5rem;
        border: 1px solid var(--border-color);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
    }
    
    /* Buttons */
    .stButton > button {
        background-color: var(--accent-blue) !important;
        color: white !important;
        border-radius: 0.375rem;
        font-weight: 600;
        transition: all 0.2s ease;
        border: none !important;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
    }
    
    /* Metrics */
    [data-testid="stMetric"] {
        background-color: var(--background-card) !important;
        border: 1px solid var(--border-color);
        border-radius: 0.5rem;
        padding: 1rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
    }
    
    [data-testid="stMetric"] > div {
        justify-content: center;
    }
    
    [data-testid="stMetricLabel"] {
        font-size: 0.875rem;
        font-weight: 600;
        color: var(--text-secondary) !important;
    }
    
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--text-primary) !important;
    }
    
    /* Dataframes */
    .stDataFrame {
        border: 1px solid var(--border-color);
        border-radius: 0.5rem;
        overflow: hidden;
    }
    
    .stDataFrame [data-testid="stTable"] {
        border-collapse: separate;
        border-spacing: 0;
        color: var(--text-primary) !important;
    }
    
    .stDataFrame thead tr th {
        background-color: rgba(37, 99, 235, 0.1) !important;
        color: var(--text-primary) !important;
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.05em;
        padding: 0.75rem 1rem;
        border-bottom: 1px solid var(--border-color);
    }
    
    .stDataFrame tbody tr {
        background-color: var(--background-card) !important;
        color: var(--text-secondary) !important;
    }
    
    .stDataFrame tbody tr:nth-child(even) {
        background-color: rgba(30, 41, 59, 0.7) !important;
    }
    
    .stDataFrame tbody tr:hover {
        background-color: rgba(37, 99, 235, 0.1) !important;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background-color: var(--background-card) !important;
        border-radius: 0.5rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 0.375rem 0.375rem 0 0;
        padding: 0.5rem 1rem;
        font-weight: 600;
        color: var(--text-secondary) !important;
    }
    
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        color: var(--text-primary) !important;
        background-color: rgba(37, 99, 235, 0.1) !important;
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        font-weight: 600;
        color: var(--text-primary) !important;
        background-color: var(--background-card) !important;
        border: 1px solid var(--border-color);
        border-radius: 0.375rem;
    }
    
    /* Alerts */
    .stAlert {
        border-radius: 0.375rem;
        border-width: 1px;
        background-color: var(--background-card) !important;
        color: var(--text-primary) !important;
    }
    
    /* Inputs */
    input, textarea, select, .stSelectbox, .stMultiselect {
        background-color: var(--background-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }
</style>

<!-- Add Font Awesome for icons -->
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
"""

def inject_dark_theme():
    """Inject dark theme CSS into Geometallurgy101.py"""
    
    # Check if original file exists
    if not os.path.exists("Geometallurgy101.py"):
        print("❌ Error: Geometallurgy101.py not found.")
        return False
    
    # Create a backup
    backup_file = "Geometallurgy101_backup.py"
    if not os.path.exists(backup_file):
        shutil.copy("Geometallurgy101.py", backup_file)
        print(f"✅ Created backup: {backup_file}")
    
    # Create dark theme version
    dark_theme_file = "Geometallurgy101_dark.py"
    
    # Read the original file
    with open("Geometallurgy101.py", 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find the position to inject the dark theme CSS
    # Look for st.set_page_config
    config_pos = content.find("st.set_page_config")
    if config_pos == -1:
        print("❌ Error: Could not find st.set_page_config in the file.")
        return False
    
    # Find the end of the st.set_page_config statement
    config_end = content.find(")", config_pos)
    if config_end == -1:
        print("❌ Error: Could not find the end of st.set_page_config.")
        return False
    
    # Inject dark theme CSS after st.set_page_config
    new_content = content[:config_end+1] + "\n\n# Apply dark theme\nst.markdown('''" + DARK_THEME_CSS + "''', unsafe_allow_html=True)\n" + content[config_end+1:]
    
    # Write the new content to the dark theme file
    with open(dark_theme_file, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print(f"✅ Created dark theme version: {dark_theme_file}")
    return True

def main():
    """Main function"""
    print("🌙 GeoMetrix Pro Dark Theme Injector")
    print("-----------------------------------")
    
    if inject_dark_theme():
        print("\n✅ Dark theme successfully injected!")
        print("\nTo run the dark theme version:")
        print("  streamlit run Geometallurgy101_dark.py")
    else:
        print("\n❌ Failed to inject dark theme.")

if __name__ == "__main__":
    main()
