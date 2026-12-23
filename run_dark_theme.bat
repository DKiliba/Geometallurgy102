@echo off
echo ========================================
echo    DANALYTICA - Dark Theme Edition
echo ========================================
echo.
echo Starting DANALYTICA with professional dark blue styling...
echo.

:: Set environment variables for dark theme
set "STREAMLIT_THEME=dark"
set "DANALYTICA_THEME=dark"

:: Launch the application directly
streamlit run Geometallurgy101_enhanced.py

pause