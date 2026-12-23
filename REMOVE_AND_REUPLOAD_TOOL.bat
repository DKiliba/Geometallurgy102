@echo off
REM ============================================================================
REM REMOVE AND RE-UPLOAD TOOL FILES - Fresh Deployment
REM ============================================================================
REM This script removes tool files from server and re-uploads them fresh
REM ============================================================================

set SERVER=root@46.101.81.65
set SERVER_PATH=/var/www/geometrixpro

echo.
echo ============================================================================
echo REMOVE AND RE-UPLOAD TOOL FILES
echo ============================================================================
echo.

echo [STEP 1] Stopping any running tool processes...
ssh %SERVER% "lsof -ti:8501 | xargs kill -9 2>/dev/null; lsof -ti:8502 | xargs kill -9 2>/dev/null; sleep 2"
echo [OK] Processes stopped
echo.

echo [STEP 2] Backing up existing tool file on server...
ssh %SERVER% "cd %SERVER_PATH% && if exist Geometallurgy1011_enhanced.py (copy Geometallurgy1011_enhanced.py Geometallurgy1011_enhanced.py.backup.%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%)"
echo [OK] Backup created
echo.

echo [STEP 3] Removing existing tool file from server...
ssh %SERVER% "cd %SERVER_PATH% && rm -f Geometallurgy1011_enhanced.py"
echo [OK] Old file removed
echo.

echo [STEP 4] Uploading fresh tool file...
scp Geometallurgy1011_enhanced.py %SERVER%:%SERVER_PATH%/
if %ERRORLEVEL% EQU 0 (
    echo [OK] File uploaded successfully
) else (
    echo [ERROR] Upload failed!
    pause
    exit /b 1
)
echo.

echo [STEP 5] Setting file permissions...
ssh %SERVER% "chown www-data:www-data %SERVER_PATH%/Geometallurgy1011_enhanced.py && chmod 644 %SERVER_PATH%/Geometallurgy1011_enhanced.py"
echo [OK] Permissions set
echo.

echo [STEP 6] Verifying file on server...
ssh %SERVER% "ls -lh %SERVER_PATH%/Geometallurgy1011_enhanced.py"
echo.

echo ============================================================================
echo SUCCESS - Tool file re-uploaded!
echo ============================================================================
echo.
echo Next steps:
echo 1. Restart Flask service: ssh %SERVER% "sudo systemctl restart geometrixpro"
echo 2. Test the tool by logging into the dashboard
echo 3. Launch the tool from the dashboard
echo.
pause

