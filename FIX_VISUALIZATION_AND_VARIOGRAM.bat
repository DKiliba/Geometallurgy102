@echo off
REM ============================================================================
REM FIX VISUALIZATION AND UPLOAD VARIOGRAM MODULE
REM ============================================================================
REM This script uploads the missing variogram module and fixes visualization
REM ============================================================================

set SERVER=root@46.101.81.65
set SERVER_PATH=/var/www/geometrixpro

echo.
echo ============================================================================
echo FIX VISUALIZATION AND UPLOAD VARIOGRAM MODULE
echo ============================================================================
echo.

echo [STEP 1] Checking if variogram module exists locally...
if exist geostrata_variogram_fitting.py (
    echo [OK] Variogram module found locally
) else (
    echo [ERROR] Variogram module not found! Please ensure geostrata_variogram_fitting.py exists.
    pause
    exit /b 1
)
echo.

echo [STEP 2] Uploading variogram module to server...
scp geostrata_variogram_fitting.py %SERVER%:%SERVER_PATH%/
if %ERRORLEVEL% EQU 0 (
    echo [OK] Variogram module uploaded successfully
) else (
    echo [ERROR] Upload failed!
    pause
    exit /b 1
)
echo.

echo [STEP 3] Setting permissions for variogram module...
ssh %SERVER% "chown www-data:www-data %SERVER_PATH%/geostrata_variogram_fitting.py && chmod 644 %SERVER_PATH%/geostrata_variogram_fitting.py"
echo [OK] Permissions set
echo.

echo [STEP 4] Checking for other missing modules...
if exist geostrata_professional_kriging.py (
    echo [INFO] Found kriging module, uploading...
    scp geostrata_professional_kriging.py %SERVER%:%SERVER_PATH%/
    ssh %SERVER% "chown www-data:www-data %SERVER_PATH%/geostrata_professional_kriging.py && chmod 644 %SERVER_PATH%/geostrata_professional_kriging.py"
    echo [OK] Kriging module uploaded
)
echo.

echo [STEP 5] Verifying files on server...
ssh %SERVER% "ls -lh %SERVER_PATH%/geostrata_*.py"
echo.

echo ============================================================================
echo SUCCESS - Modules uploaded!
echo ============================================================================
echo.
echo Next steps:
echo 1. Restart Flask service: ssh %SERVER% "sudo systemctl restart geometrixpro"
echo 2. Refresh the tool page in your browser
echo 3. The variogram warning should be gone
echo 4. Visualizations should display correctly
echo.
pause

