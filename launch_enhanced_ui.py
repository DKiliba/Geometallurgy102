#!/usr/bin/env python3
"""
Enhanced GeoMetrix Pro Launcher
Launches the Streamlit app with enhanced UI/UX
"""

import subprocess
import sys
import os
import webbrowser
import time
from pathlib import Path

def main():
    """Launch the enhanced GeoMetrix Pro application"""
    print("🚀 Launching GeoMetrix Pro with Enhanced UI...")
    print("=" * 50)
    
    # Check if streamlit is installed
    try:
        import streamlit
        print("✅ Streamlit is available")
    except ImportError:
        print("❌ Streamlit not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "streamlit"])
        print("✅ Streamlit installed successfully")
    
    # Set environment variable for light theme
    os.environ["GEOMETRIX_THEME"] = "light"
    
    # Get the directory of this script
    script_dir = Path(__file__).parent
    app_file = script_dir / "Geometallurgy101.py"
    
    if not app_file.exists():
        print(f"❌ App file not found: {app_file}")
        return
    
    print(f"📱 Starting app: {app_file}")
    print("🌐 The app will open in your default browser")
    print("💡 Press Ctrl+C to stop the app")
    print("=" * 50)
    
    try:
        # Launch Streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(app_file),
            "--server.port", "8501",
            "--server.address", "localhost",
            "--browser.gatherUsageStats", "false",
            "--theme.base", "light"
        ])
    except KeyboardInterrupt:
        print("\n👋 App stopped by user")
    except Exception as e:
        print(f"❌ Error launching app: {e}")

if __name__ == "__main__":
    main()
