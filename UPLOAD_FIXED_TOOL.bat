@echo off
SET SERVER_IP=46.101.81.65
SET REMOTE_PATH=/var/www/geometrixpro/
SET TOOL_FILE=Geometallurgy1011_enhanced.py
SET LOCAL_TOOL_PATH=C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101\%TOOL_FILE%

echo.
echo ==================================================================
echo === UPLOADING FIXED DANALYTICA PRO TOOL TO SERVER ===
echo ==================================================================
echo.

echo 1. Stopping any running Streamlit processes on port 8502 on the server...
ssh root@%SERVER_IP% "lsof -ti:8502 | xargs kill -9 2>/dev/null"
echo Waiting 2 seconds...
timeout /t 2 /nobreak >nul
echo.

echo 2. Backing up existing tool file on the server...
ssh root@%SERVER_IP% "sudo mv %REMOTE_PATH%%TOOL_FILE% %REMOTE_PATH%%TOOL_FILE%.bak_$(date +%%Y%%m%%d_%%H%%M%%S) 2>/dev/null || true"
echo.

echo 3. Uploading fixed tool file: %TOOL_FILE% to %SERVER_IP%:%REMOTE_PATH%
scp "%LOCAL_TOOL_PATH%" root@%SERVER_IP%:%REMOTE_PATH%
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to upload %TOOL_FILE%. Exiting.
    pause
    exit /b %ERRORLEVEL%
)
echo.

echo 4. Setting permissions for the new tool file on the server...
ssh root@%SERVER_IP% "sudo chown www-data:www-data %REMOTE_PATH%%TOOL_FILE%"
ssh root@%SERVER_IP% "sudo chmod 644 %REMOTE_PATH%%TOOL_FILE%"
echo.

echo 5. Verifying file upload and permissions...
ssh root@%SERVER_IP% "ls -l %REMOTE_PATH%%TOOL_FILE%"
echo.

echo ==================================================================
echo === UPLOAD COMPLETE ===
echo ==================================================================
echo.
echo IMPORTANT: The tool file has been uploaded. The errors should now be fixed.
echo.
echo The tool will automatically use the new file when you launch it from the dashboard.
echo.
echo If you want to restart the Flask service to ensure everything is fresh:
echo ssh root@%SERVER_IP% "sudo systemctl restart geometrixpro"
echo.
pause

