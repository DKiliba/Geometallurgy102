@echo off
echo ========================================
echo DANALYTICA - Quick Launcher
echo ========================================
echo.
echo Canonical files:
echo   - app.py                      (Flask portal)
echo   - Geometallurgy1011_enhanced.py (Streamlit analytics tool)
echo.

if not exist "app.py" (
    echo ERROR: app.py not found!
    pause
    exit /b 1
)

if not exist "Geometallurgy1011_enhanced.py" (
    echo ERROR: Geometallurgy1011_enhanced.py not found!
    pause
    exit /b 1
)

echo Choose an option:
echo   1. Run app.py (Flask portal)
echo   2. Run Geometallurgy1011_enhanced.py (Streamlit tool)
echo   3. Exit
echo.
set /p choice="Enter choice (1-3): "

call "%~dp0ensure_local_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)

if "%choice%"=="1" (
    echo.
    echo Starting Flask app...
    ".venv\Scripts\python.exe" "%~dp0app.py"
) else if "%choice%"=="2" (
    echo.
    echo Starting Streamlit app...
    ".venv\Scripts\python.exe" -m streamlit run "%~dp0danalytica_analytics.py" --server.port 8501
) else (
    echo Exiting...
    exit /b 0
)

pause
