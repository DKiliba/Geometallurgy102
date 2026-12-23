@echo off
REM ============================================
REM DANALYTICA - Master Deployment Script
REM ============================================
setlocal enabledelayedexpansion

:MENU
cls
echo.
echo ============================================
echo   DANALYTICA - Deployment Menu
echo ============================================
echo.
echo   1. Start App Locally (No Config Needed!)
echo   2. Local Deployment (Backup + Restart)
echo   3. Fix Connection Error
echo   4. Deploy to Server (FTP/SFTP/SCP) - Needs Server Info
echo   5. Deploy with WinSCP - Needs Server Info
echo   6. Backup Files Only
echo   7. Restart Application Only
echo   8. Exit
echo.
set /p choice="Select option (1-8): "

if "%choice%"=="1" goto START_APP
if "%choice%"=="2" goto LOCAL_DEPLOY
if "%choice%"=="3" goto FIX_CONNECTION
if "%choice%"=="4" goto SERVER_DEPLOY
if "%choice%"=="5" goto WINSCP_DEPLOY
if "%choice%"=="6" goto BACKUP_ONLY
if "%choice%"=="7" goto RESTART_ONLY
if "%choice%"=="8" goto END
goto MENU

:START_APP
cls
echo.
echo ============================================
echo   Starting Application (No Config Needed)
echo ============================================
echo.
call START_APP.bat
goto MENU

:LOCAL_DEPLOY
cls
echo.
echo ============================================
echo   Local Deployment (Backup + Restart)
echo ============================================
echo.
call DEPLOY_LOCAL_ONLY.bat
goto MENU

:FIX_CONNECTION
cls
echo.
echo ============================================
echo   Fix Connection Error
echo ============================================
echo.
call FIX_CONNECTION_ERROR.bat
goto MENU

:SERVER_DEPLOY
cls
echo.
echo ============================================
echo   Server Deployment
echo ============================================
echo.
echo Before running, make sure you've edited:
echo   - deploy_to_server.bat
echo   - Set SERVER_HOST, SERVER_USER, SERVER_PASSWORD, SERVER_PATH
echo.
pause
call deploy_to_server.bat
goto MENU

:WINSCP_DEPLOY
cls
echo.
echo ============================================
echo   WinSCP Deployment
echo ============================================
echo.
echo Before running, make sure you've edited:
echo   - deploy_with_winscp.bat
echo   - Set SERVER_HOST, SERVER_USER, SERVER_PASSWORD, SERVER_PATH
echo.
pause
call deploy_with_winscp.bat
goto MENU

:BACKUP_ONLY
cls
echo.
echo ============================================
echo   Backup Files Only
echo ============================================
echo.
if not exist "backups" mkdir backups

set "timestamp=%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "timestamp=!timestamp: =0!"

for %%f in (app.py Geometallurgy1011_enhanced.py production_config.py) do (
    if exist "%%f" (
        copy "%%f" "backups\%%f.backup_!timestamp!" >nul 2>&1
        if !errorlevel!==0 (
            echo   [OK] Backed up: %%f
        ) else (
            echo   [ERROR] Failed to backup: %%f
        )
    ) else (
        echo   [WARN] File not found: %%f
    )
)

echo.
echo Backup complete! Files saved to: backups\
echo.
pause
goto MENU

:RESTART_ONLY
cls
echo.
echo ============================================
echo   Restart Application
echo ============================================
echo.
echo Stopping existing processes...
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
echo Starting Flask application...
if exist "app.py" (
    start "DANALYTICA Flask" cmd /k "python app.py"
    timeout /t 3 /nobreak >nul
    echo   [OK] Flask application started
    echo.
    echo   Application running at: http://localhost:5000
) else (
    echo   [ERROR] app.py not found!
)

echo.
pause
goto MENU

:END
echo.
echo Exiting...
exit /b 0

