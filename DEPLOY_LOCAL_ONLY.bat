@echo off
REM ============================================
REM DANALYTICA - Local Deployment Only
REM No server information needed!
REM ============================================
setlocal enabledelayedexpansion

echo.
echo ============================================
echo   Local Deployment (No Server Needed)
echo ============================================
echo.
echo This script will:
echo   1. Backup your current files
echo   2. Stop running processes
echo   3. Restart the application locally
echo.
echo NO SERVER INFORMATION REQUIRED!
echo.
pause

REM Create backups
echo.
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

REM Clean old backups (keep last 5)
for /f "skip=5 delims=" %%f in ('dir /b /o-d backups\*.backup_* 2^>nul') do (
    del "backups\%%f" >nul 2>&1
)

REM Stop processes
echo.
echo [2/4] Stopping existing processes...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *app.py*" >nul 2>&1
taskkill /F /IM streamlit.exe >nul 2>&1

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

timeout /t 2 /nobreak >nul
echo   [OK] Processes stopped

REM Verify files
echo.
echo [3/4] Verifying files...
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

REM Start app
echo.
echo [4/4] Starting application...
echo.
start "DANALYTICA Flask" cmd /k "python app.py"
timeout /t 3 /nobreak >nul

echo   [OK] Application started
echo.
echo ============================================
echo   DEPLOYMENT COMPLETE!
echo ============================================
echo.
echo Your application is running at:
echo   http://localhost:5000
echo.
echo If you see connection errors:
echo   1. Wait a few seconds for Flask to start
echo   2. Check the Flask window for error messages
echo   3. Make sure no firewall is blocking port 5000
echo.
pause

