@echo off
REM ============================================
REM DANALYTICA - Quick Local Deployment
REM ============================================
setlocal enabledelayedexpansion

echo.
echo ============================================
echo   DANALYTICA - Quick Local Deployment
echo ============================================
echo.

REM ============================================
REM BACKUP OLD FILES
REM ============================================
echo [1/4] Creating backups...
if not exist "backups" mkdir backups

set "timestamp=%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "timestamp=!timestamp: =0!"

for %%f in (app.py Geometallurgy1011_enhanced.py production_config.py) do (
    if exist "%%f" (
        copy "%%f" "backups\%%f.backup_!timestamp!" >nul 2>&1
        if !errorlevel!==0 (
            echo   [OK] Backed up: %%f
        )
    )
)

REM Keep only last 5 backups
for /f "skip=5 delims=" %%f in ('dir /b /o-d backups\*.backup_* 2^>nul') do (
    del "backups\%%f" >nul 2>&1
)

echo.
echo [2/4] Stopping existing processes...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *app.py*" >nul 2>&1
taskkill /F /IM streamlit.exe >nul 2>&1
netstat -ano | findstr ":5000" >nul 2>&1
if !errorlevel!==0 (
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000"') do (
        taskkill /F /PID %%a >nul 2>&1
    )
)
netstat -ano | findstr ":8501" >nul 2>&1
if !errorlevel!==0 (
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501"') do (
        taskkill /F /PID %%a >nul 2>&1
    )
)
timeout /t 2 /nobreak >nul
echo   [OK] Processes stopped

echo.
echo [3/4] Verifying files exist...
set "missing=0"
for %%f in (app.py Geometallurgy1011_enhanced.py) do (
    if exist "%%f" (
        echo   [OK] %%f
    ) else (
        echo   [ERROR] Missing: %%f
        set "missing=1"
    )
)

if !missing!==1 (
    echo.
    echo [ERROR] Required files are missing!
    pause
    exit /b 1
)

echo.
echo [4/4] Starting application...
echo.
echo Starting Flask application on http://localhost:5000
start "DANALYTICA Flask" cmd /k "python app.py"
timeout /t 3 /nobreak >nul

echo.
echo ============================================
echo   DEPLOYMENT COMPLETE!
echo ============================================
echo.
echo Application should be running at:
echo   - Flask Dashboard: http://localhost:5000
echo   - Streamlit Tool: http://localhost:8501 (when launched from dashboard)
echo.
echo Press any key to exit...
pause >nul

