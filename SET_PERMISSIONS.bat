@echo off
REM =================================================================
REM Set File Permissions on Server
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   SETTING FILE PERMISSIONS
echo ================================================================
echo.

echo Setting ownership and permissions...
plink root@46.101.81.65 "sudo chown -R www-data:www-data /var/www/geometrixpro && sudo chmod 755 /var/www/geometrixpro && sudo chmod 644 /var/www/geometrixpro/*.py && sudo chmod 644 /var/www/geometrixpro/templates/*.html && sudo chmod 755 /var/www/geometrixpro/static && sudo chmod 755 /var/www/geometrixpro/uploads && echo 'Permissions set successfully'"

echo.
echo ================================================================
echo   PERMISSIONS SET!
echo ================================================================
echo.
pause

