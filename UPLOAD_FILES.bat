@echo off
REM =================================================================
REM Upload New Files to Server
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   UPLOADING FILES TO SERVER
echo ================================================================
echo.

cd /d "%~dp0"

echo Current directory: %CD%
echo.
echo Uploading files to: root@46.101.81.65:/var/www/geometrixpro
echo.

echo [1/7] Uploading app.py...
pscp app.py root@46.101.81.65:/var/www/geometrixpro/
if errorlevel 1 (
    echo ERROR: Failed to upload app.py
    pause
    exit /b 1
)

echo [2/7] Uploading Geometallurgy1011_enhanced.py...
pscp Geometallurgy1011_enhanced.py root@46.101.81.65:/var/www/geometrixpro/
if errorlevel 1 (
    echo ERROR: Failed to upload Geometallurgy1011_enhanced.py
    pause
    exit /b 1
)

echo [3/7] Uploading templates/base.html...
pscp templates\base.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 (
    echo ERROR: Failed to upload templates/base.html
    pause
    exit /b 1
)

echo [4/7] Uploading templates/dashboard.html...
pscp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 (
    echo ERROR: Failed to upload templates/dashboard.html
    pause
    exit /b 1
)

echo [5/7] Uploading templates/index.html...
pscp templates\index.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 (
    echo ERROR: Failed to upload templates/index.html
    pause
    exit /b 1
)

echo [6/7] Uploading templates/profile.html...
pscp templates\profile.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 (
    echo ERROR: Failed to upload templates/profile.html
    pause
    exit /b 1
)

echo [7/7] Uploading templates/admin_dashboard.html...
if exist templates\admin_dashboard.html (
    pscp templates\admin_dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 (
        echo WARNING: Failed to upload templates/admin_dashboard.html (may not exist)
    )
) else (
    echo SKIP: templates/admin_dashboard.html not found (optional file)
)

echo.
echo ================================================================
echo   ALL FILES UPLOADED SUCCESSFULLY!
echo ================================================================
echo.
echo Next steps:
echo   1. Set permissions (run SET_PERMISSIONS.bat)
echo   2. Restart services (run RESTART_SERVICES.bat)
echo   3. Or do it manually via SSH
echo.
pause

