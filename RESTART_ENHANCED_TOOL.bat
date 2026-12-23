@echo off
REM ============================================================================
REM RESTART ENHANCED TOOL - Fresh Reload
REM ============================================================================
REM This script stops the enhanced tool and prepares for a fresh restart
REM The tool will still require Flask login before access
REM ============================================================================

echo.
echo ============================================================================
echo RESTARTING ENHANCED TOOL - Fresh Reload
echo ============================================================================
echo.

echo [STEP 1] Stopping any running Enhanced Tool processes (port 8502)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8502') do (
    echo Killing process %%a...
    taskkill /f /pid %%a >nul 2>&1
)
timeout /t 2 /nobreak >nul
echo [OK] Enhanced Tool stopped
echo.

echo [STEP 2] Checking for other Streamlit processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8501') do (
    echo Found process on port 8501: %%a
)
echo.

echo ============================================================================
echo READY FOR FRESH RESTART
echo ============================================================================
echo.
echo Next steps:
echo 1. Login to Flask dashboard: http://localhost:5000/login
echo 2. Click "Launch Tool" button in the dashboard
echo 3. The enhanced tool will start fresh on port 8502
echo.
echo The tool will maintain the Flask login requirement - users must login
echo via Flask first, then access the tool through the dashboard.
echo.
pause

