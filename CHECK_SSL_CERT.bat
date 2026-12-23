@echo off
REM =================================================================
REM Check SSL Certificate Status
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   CHECKING SSL CERTIFICATE
echo ================================================================
echo.

echo [1/3] Checking if certificate exists...
plink root@46.101.81.65 "sudo ls -la /etc/letsencrypt/live/localhost:5000/ 2>&1 || echo 'Certificate directory not found'"

echo.
echo [2/3] Checking certificate details...
plink root@46.101.81.65 "sudo certbot certificates 2>&1 | grep -A 5 'localhost:5000' || echo 'Certificate not found in certbot list'"

echo.
echo [3/3] Checking Nginx SSL config...
plink root@46.101.81.65 "sudo grep -A 3 'ssl_certificate' /etc/nginx/sites-available/geometrixpro | head -6"

echo.
echo ================================================================
echo   DIAGNOSIS COMPLETE
echo ================================================================
echo.
echo If certificate is missing, run:
echo   ssh root@46.101.81.65
echo   sudo certbot --nginx -d localhost:5000
echo.
pause

