@echo off
REM =================================================================
REM Check Nginx Configuration for localhost:5000
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   CHECKING NGINX CONFIGURATION
echo ================================================================
echo.

echo [1/3] Checking what localhost:5000 routes to...
plink root@46.101.81.65 "sudo grep -A 15 'server_name localhost:5000' /etc/nginx/sites-available/geometrixpro | grep -A 10 'location /'"

echo.
echo [2/3] Testing Flask directly...
plink root@46.101.81.65 "curl -s http://127.0.0.1:5000 | head -5"

echo.
echo [3/3] Checking for duplicate server blocks...
plink root@46.101.81.65 "sudo grep -n 'server_name localhost:5000' /etc/nginx/sites-available/geometrixpro"

echo.
echo ================================================================
echo   DIAGNOSIS COMPLETE
echo ================================================================
echo.
pause

