@echo off
title DANALYTICA - Installing Dependencies
color 0a

echo ===============================================
echo  DANALYTICA - Installing Dependencies
echo ===============================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo Installing core dependencies...
pip install --upgrade pip
pip install wheel setuptools

echo.
echo Installing pre-compiled packages first...
pip install numpy pandas matplotlib scikit-learn streamlit flask flask-login flask-sqlalchemy werkzeug

echo.
echo Installing remaining dependencies...
pip install -r requirements.txt --no-deps

echo.
echo Creating empty .theme file with dark theme...
echo dark>.theme

echo.
echo Dependencies installed successfully!
echo You can now run launch_danalytica.bat
pause