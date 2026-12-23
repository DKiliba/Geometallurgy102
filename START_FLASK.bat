@echo off
REM =================================================================
REM Start Flask Service and Fix Common Issues
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   STARTING FLASK SERVICE
echo ================================================================
echo.

echo [1/5] Fixing permissions...
plink root@46.101.81.65 "sudo chown -R www-data:www-data /var/www/geometrixpro && sudo chmod 755 /var/www/geometrixpro && sudo chmod 644 /var/www/geometrixpro/*.py && echo 'Permissions fixed'"

echo.
echo [2/5] Checking for port conflicts...
plink root@46.101.81.65 "sudo lsof -i :5000 | grep -v COMMAND || echo 'Port 5000 is free'"

echo.
echo [3/5] Testing Python syntax...
plink root@46.101.81.65 "cd /var/www/geometrixpro && python3 -m py_compile app.py && echo 'Syntax OK' || echo 'SYNTAX ERROR - Check logs!'"

echo.
echo [4/5] Starting Flask service...
plink root@46.101.81.65 "sudo systemctl start geometrixpro && sudo systemctl enable geometrixpro && echo 'Flask service started'"

echo.
echo [5/5] Checking status...
plink root@46.101.81.65 "sudo systemctl status geometrixpro --no-pager | head -15"

echo.
echo [6/5] Testing Flask...
plink root@46.101.81.65 "curl -s http://127.0.0.1:5000 | head -5 || echo 'Flask not responding!'"

echo.
echo ================================================================
echo   FLASK SERVICE STARTED
echo ================================================================
echo.
echo If you see errors above, check the logs:
echo   ssh root@46.101.81.65
echo   sudo journalctl -u geometrixpro -n 50
echo.
pause

