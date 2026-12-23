@echo off
REM ===================================================================
REM DANALYTICA - Quick Website Update (Windows)
REM Server: 46.101.81.65
REM Updates: Combo Plot, Fixed Header, Removed AI References
REM ===================================================================

echo ================================================================
echo   DANALYTICA - Updating Website
echo   Server: 46.101.81.65
echo ================================================================
echo.

REM Configuration
set SERVER_IP=46.101.81.65
set SERVER_USER=root
set SERVER_PATH=/var/www/geometrixpro
set PROJECT_DIR=C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101

echo Project directory: %PROJECT_DIR%
echo Target server: %SERVER_IP%
echo Server path: %SERVER_PATH%
echo.
echo Files to upload:
echo   Geometallurgy1011_enhanced.py (Combo Plot feature)
echo   templates\base.html (Fixed header)
echo   templates\dashboard.html (Removed AI references)
echo   templates\index.html (Updated branding)
echo   templates\profile.html (Removed AI references)
echo   templates\admin_dashboard.html (Updated branding)
echo.
pause

echo.
echo Step 1: Creating backup on server...
echo.

REM Create backup
plink -ssh %SERVER_USER%@%SERVER_IP% "cd %SERVER_PATH% && mkdir -p backups && cp -r templates backups/templates_backup_$(date +%%Y%%m%%d_%%H%%M%%S) && cp Geometallurgy1011_enhanced.py backups/Geometallurgy1011_enhanced.py.backup_$(date +%%Y%%m%%d_%%H%%M%%S) && echo Backup created"

echo.
echo Step 2: Uploading modified files...
echo.

REM Upload files using PSCP (PuTTY SCP)
pscp "%PROJECT_DIR%\Geometallurgy1011_enhanced.py" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/
pscp "%PROJECT_DIR%\templates\base.html" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/templates/
pscp "%PROJECT_DIR%\templates\dashboard.html" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/templates/
pscp "%PROJECT_DIR%\templates\index.html" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/templates/
pscp "%PROJECT_DIR%\templates\profile.html" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/templates/
pscp "%PROJECT_DIR%\templates\admin_dashboard.html" %SERVER_USER%@%SERVER_IP%:%SERVER_PATH%/templates/

echo.
echo Files uploaded successfully!
echo.
echo Step 3: Setting permissions...
echo.

REM Set permissions
plink -ssh %SERVER_USER%@%SERVER_IP% "cd %SERVER_PATH% && chmod 644 Geometallurgy1011_enhanced.py && chmod 644 templates/*.html"

echo Permissions set!
echo.
echo Step 4: Restarting services...
echo.

REM Restart services
plink -ssh %SERVER_USER%@%SERVER_IP% "sudo systemctl restart geometrixpro && echo Flask app restarted || echo Check Flask app manually; sudo systemctl restart streamlit-original && echo Original tool restarted || echo Check original tool manually; sudo systemctl restart streamlit-enhanced && echo Enhanced tool restarted || echo Check enhanced tool manually; sudo systemctl reload nginx && echo Nginx reloaded || echo Check Nginx manually"

echo.
echo ================================================================
echo.
echo Update Complete!
echo.
echo What was updated:
echo   Fixed static header (full-width, fixed position)
echo   Added Combo Plot feature to visualizations
echo   Removed all AI references (replaced with DANALYTICA)
echo.
echo Test your website:
echo   1. Clear browser cache (Ctrl+Shift+Delete)
echo   2. Visit: https://localhost:5000
echo   3. Check header is fixed at top
echo   4. Test Combo Plot in Visualizations section
echo   5. Verify no 'AI' text appears
echo.
echo ================================================================
pause

