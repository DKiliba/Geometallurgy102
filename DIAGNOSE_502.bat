@echo off
REM =================================================================
REM Diagnose 502 Bad Gateway Error
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   DIAGNOSING 502 BAD GATEWAY ERROR
echo ================================================================
echo.

echo [1/4] Checking Flask service status...
plink root@46.101.81.65 "sudo systemctl status geometrixpro --no-pager | head -15"

echo.
echo [2/4] Checking recent logs...
plink root@46.101.81.65 "sudo journalctl -u geometrixpro -n 30 --no-pager"

echo.
echo [3/4] Checking if port 5000 is listening...
plink root@46.101.81.65 "sudo netstat -tlnp | grep 5000 || echo 'Port 5000 is NOT listening!'"

echo.
echo [4/4] Checking if app.py exists...
plink root@46.101.81.65 "ls -la /var/www/geometrixpro/app.py || echo 'app.py NOT FOUND!'"

echo.
echo ================================================================
echo   DIAGNOSIS COMPLETE
echo ================================================================
echo.
echo Check the output above for errors.
echo Common issues:
echo   - Service not running: Run START_FLASK.bat
echo   - Syntax errors: Fix app.py and re-upload
echo   - Missing dependencies: Install with pip3
echo   - Permission errors: Run SET_PERMISSIONS.bat
echo.
pause

