@echo off
REM DANALYTICA - Quick Upload to Server
REM Server: 46.101.81.65

echo ================================================================
echo   Uploading DANALYTICA to Server 46.101.81.65
echo ================================================================
echo.

cd /d C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101

echo Uploading main application files...
scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/
scp app.py root@46.101.81.65:/var/www/geometrixpro/
scp config.py root@46.101.81.65:/var/www/geometrixpro/

echo.
echo Uploading templates...
scp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/

echo.
echo Uploading configuration files...
scp nginx_production_complete.conf root@46.101.81.65:/tmp/
scp .streamlit\config_production.toml root@46.101.81.65:/var/www/geometrixpro/.streamlit/config.toml
scp deploy_production.sh root@46.101.81.65:/tmp/

echo.
echo ================================================================
echo   All files uploaded successfully!
echo ================================================================
echo.
echo Next steps:
echo   1. SSH into server: ssh root@46.101.81.65
echo   2. Run: chmod +x /tmp/deploy_production.sh
echo   3. Run: sudo /tmp/deploy_production.sh
echo.
echo ================================================================
pause

