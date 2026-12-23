@echo off
SET SERVER_IP=46.101.81.65
SET REMOTE_PATH=/var/www/geometrixpro/
SET TOOL_FILE=Geometallurgy1011_enhanced.py
SET LOCAL_TOOL_PATH=C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101\%TOOL_FILE%

echo.
echo ==================================================================
echo === REPLACING SERVER FILE WITH WORKING LOCALHOST VERSION ===
echo ==================================================================
echo.

echo 1. Stopping any running Streamlit processes on port 8502 on the server...
ssh root@%SERVER_IP% "lsof -ti:8502 | xargs kill -9 2>/dev/null || true"
echo Waiting 2 seconds...
timeout /t 2 /nobreak >nul
echo.

echo 2. Backing up existing tool file on the server...
ssh root@%SERVER_IP% "sudo mv %REMOTE_PATH%%TOOL_FILE% %REMOTE_PATH%%TOOL_FILE%.backup_$(date +%%Y%%m%%d_%%H%%M%%S) 2>/dev/null || true"
echo.

echo 3. Removing old file from server (if exists)...
ssh root@%SERVER_IP% "sudo rm -f %REMOTE_PATH%%TOOL_FILE%"
echo.

echo 4. Uploading working localhost version: %TOOL_FILE% to %SERVER_IP%:%REMOTE_PATH%
scp "%LOCAL_TOOL_PATH%" root@%SERVER_IP%:%REMOTE_PATH%
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to upload %TOOL_FILE%. Exiting.
    pause
    exit /b %ERRORLEVEL%
)
echo.

echo 5. Setting permissions for the new tool file on the server...
ssh root@%SERVER_IP% "sudo chown www-data:www-data %REMOTE_PATH%%TOOL_FILE%"
ssh root@%SERVER_IP% "sudo chmod 644 %REMOTE_PATH%%TOOL_FILE%"
echo.

echo 6. Verifying file upload and permissions...
ssh root@%SERVER_IP% "ls -lh %REMOTE_PATH%%TOOL_FILE%"
echo.

echo 7. Verifying file size matches local version...
for %%A in ("%LOCAL_TOOL_PATH%") do set LOCAL_SIZE=%%~zA
echo Local file size: %LOCAL_SIZE% bytes
ssh root@%SERVER_IP% "stat -c '%%s' %REMOTE_PATH%%TOOL_FILE%"
echo.

echo ==================================================================
echo === REPLACEMENT COMPLETE ===
echo ==================================================================
echo.
echo IMPORTANT: The working localhost version has been uploaded to the server.
echo.
echo Next steps:
echo 1. Restart the Flask service: ssh root@%SERVER_IP% "sudo systemctl restart geometrixpro"
echo 2. Go to https://localhost:5000/login, login, and launch the tool.
echo 3. Test the visualizations to confirm they work correctly.
echo.
pause

