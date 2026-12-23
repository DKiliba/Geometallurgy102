@echo off
echo 🚀 Launching DANALYTICA with Enhanced UI...
echo ==================================================
echo.

REM Set environment variable for light theme
set DANALYTICA_THEME=light

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python first.
    pause
    exit /b 1
)

REM Check if Streamlit is installed
python -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo 📦 Installing Streamlit...
    python -m pip install streamlit
)

echo ✅ Starting DANALYTICA with Enhanced UI...
echo 🌐 The app will open in your default browser
echo 💡 Press Ctrl+C to stop the app
echo ==================================================
echo.

REM Launch the enhanced app
python launch_enhanced_ui.py

pause
