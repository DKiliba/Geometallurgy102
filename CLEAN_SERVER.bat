@echo off
REM =================================================================
REM Fresh Website Deployment Script for Windows
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   FRESH WEBSITE DEPLOYMENT - CLEAN SERVER
echo ================================================================
echo.
echo This script will:
echo   1. Backup existing files
echo   2. Stop all services
echo   3. Remove old files
echo   4. Prepare for fresh upload
echo.
echo Press Ctrl+C to cancel, or
pause

echo.
echo [1/4] Creating backup...
plink root@46.101.81.65 "mkdir -p /root/backup_$(date +%%Y%%m%%d_%%H%%M%%S) && cp -r /var/www/geometrixpro /root/backup_$(date +%%Y%%m%%d_%%H%%M%%S)/ && echo 'Backup completed'"

echo.
echo [2/4] Stopping services...
plink root@46.101.81.65 "sudo systemctl stop geometrixpro streamlit-original streamlit-enhanced nginx && echo 'Services stopped'"

echo.
echo [3/4] Removing old files...
plink root@46.101.81.65 "cd /var/www/geometrixpro && rm -f *.py templates/*.html static/* uploads/* && rm -rf __pycache__ && echo 'Old files removed'"

echo.
echo [4/4] Setting up directories...
plink root@46.101.81.65 "cd /var/www/geometrixpro && mkdir -p templates static uploads && echo 'Directories ready'"

echo.
echo ================================================================
echo   SERVER CLEANED - READY FOR FRESH UPLOAD
echo ================================================================
echo.
echo Next steps:
echo   1. Upload new files using FileZilla or SCP
echo   2. Run SET_PERMISSIONS.bat (if you have it)
echo   3. Run RESTART_SERVICES.bat (if you have it)
echo   4. Or manually set permissions and restart services
echo.
pause

