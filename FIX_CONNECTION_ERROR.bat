@echo off
REM ============================================
REM Fix Connection Error (ERR_CONNECTION_RESET)
REM ============================================
setlocal enabledelayedexpansion

echo.
echo ============================================
echo   Fixing Connection Error
echo ============================================
echo.
echo This will:
echo   1. Kill all Python/Flask processes
echo   2. Clear ports 5000 and 8501
echo   3. Check for common issues
echo   4. Restart the application
echo.
pause

REM Step 1: Kill all Python processes
echo.
echo [1/5] Killing all Python processes...
taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM pythonw.exe >nul 2>&1
taskkill /F /IM streamlit.exe >nul 2>&1
timeout /t 2 /nobreak >nul
echo   [OK] Processes killed

REM Step 2: Clear ports
echo.
echo [2/5] Clearing ports 5000 and 8501...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000" 2^>nul') do (
    echo   Killing process on port 5000: PID %%a
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" 2^>nul') do (
    echo   Killing process on port 8501: PID %%a
    taskkill /F /PID %%a >nul 2>&1
)
timeout /t 2 /nobreak >nul
echo   [OK] Ports cleared

REM Step 3: Check if files exist
echo.
echo [3/5] Checking required files...
if not exist "app.py" (
    echo   [ERROR] app.py not found!
    echo   Make sure you're in the correct directory.
    pause
    exit /b 1
)
if not exist "Geometallurgy1011_enhanced.py" (
    echo   [WARN] Geometallurgy1011_enhanced.py not found!
)
echo   [OK] Files found

REM Step 4: Check Python
echo.
echo [4/5] Checking Python installation...
python --version >nul 2>&1
if !errorlevel! neq 0 (
    echo   [ERROR] Python not found in PATH!
    echo   Please install Python or add it to PATH.
    pause
    exit /b 1
)
python --version
echo   [OK] Python is available

REM Step 5: Check dependencies
echo.
echo [5/5] Checking critical dependencies...
python -c "import flask" >nul 2>&1
if !errorlevel! neq 0 (
    echo   [ERROR] Flask not installed!
    echo   Installing Flask...
    pip install flask >nul 2>&1
)

python -c "import streamlit" >nul 2>&1
if !errorlevel! neq 0 (
    echo   [WARN] Streamlit not installed!
    echo   Installing Streamlit...
    pip install streamlit >nul 2>&1
)

echo   [OK] Dependencies checked

REM Start the app
echo.
echo ============================================
echo   Starting Application
echo ============================================
echo.
echo Starting Flask on http://localhost:5000
echo.
start "DANALYTICA Flask" cmd /k "python app.py"

REM Wait for Flask to start
echo Waiting for Flask to start (5 seconds)...
timeout /t 5 /nobreak >nul

REM Test connection
echo.
echo Testing connection...
curl -s http://localhost:5000 >nul 2>&1
if !errorlevel!==0 (
    echo   [OK] Connection successful!
    echo.
    echo Opening browser...
    start http://localhost:5000 >nul 2>&1
) else (
    echo   [WARN] Connection test failed, but Flask might still be starting...
    echo   Please wait a few more seconds and try:
    echo   http://localhost:5000
    echo.
    echo Opening browser anyway...
    timeout /t 2 /nobreak >nul
    start http://localhost:5000 >nul 2>&1
)

echo.
echo ============================================
echo   Fix Complete!
echo ============================================
echo.
echo If you still see connection errors:
echo   1. Check the Flask window for error messages
echo   2. Make sure Windows Firewall allows Python
echo   3. Try running as Administrator
echo   4. Check if antivirus is blocking the connection
echo.
pause

