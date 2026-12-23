@echo off
REM =================================================================
REM Restart All Services on Server
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   RESTARTING SERVICES
echo ================================================================
echo.

echo [1/3] Restarting Flask service...
plink root@46.101.81.65 "sudo systemctl restart geometrixpro && sudo systemctl enable geometrixpro && echo 'Flask service restarted'"

echo.
echo [2/3] Checking Flask status...
plink root@46.101.81.65 "sudo systemctl status geometrixpro --no-pager | head -10"

echo.
echo [3/3] Restarting Nginx...
plink root@46.101.81.65 "sudo systemctl restart nginx && sudo nginx -t && echo 'Nginx restarted'"

echo.
echo ================================================================
echo   SERVICES RESTARTED!
echo ================================================================
echo.
echo Next steps:
echo   1. Visit: https://localhost:5000
echo   2. Clear browser cache (Ctrl+Shift+Delete)
echo   3. Verify login page shows
echo.
pause

