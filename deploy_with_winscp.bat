@echo off
REM ============================================
REM DANALYTICA - Deployment with WinSCP
REM ============================================
setlocal enabledelayedexpansion

echo.
echo ============================================
echo   DANALYTICA - WinSCP Deployment
echo ============================================
echo.

REM ============================================
REM CONFIGURATION - EDIT THESE VALUES
REM ============================================
set "SERVER_HOST=your-server-ip-or-domain.com"
set "SERVER_USER=your-username"
set "SERVER_PASSWORD=your-password"
set "SERVER_PATH=/path/to/your/app"
set "WINSCP_PATH=C:\Program Files\WinSCP\WinSCP.com"

REM ============================================
REM CHECK IF WINSCP EXISTS
REM ============================================
if not exist "%WINSCP_PATH%" (
    echo [ERROR] WinSCP not found at: %WINSCP_PATH%
    echo.
    echo Please install WinSCP or update WINSCP_PATH in this script.
    echo Download from: https://winscp.net/eng/download.php
    echo.
    pause
    exit /b 1
)

echo [1/4] Creating backup script for server...
(
    echo cd %SERVER_PATH%
    echo # Backup existing files
    echo call cp app.py app.py.backup_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%
    echo call cp Geometallurgy1011_enhanced.py Geometallurgy1011_enhanced.py.backup_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%
    echo call cp production_config.py production_config.py.backup_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2% 2^>nul
    echo # Remove old backups (keep last 5)
    echo call ls -t *.backup_* ^| tail -n +6 ^| xargs rm -f 2^>nul
) > winscp_backup.txt

echo [2/4] Creating upload script...
(
    echo open sftp://%SERVER_USER%:%SERVER_PASSWORD%@%SERVER_HOST%/
    echo cd %SERVER_PATH%
    echo # Execute backup script
    echo call bash winscp_backup.txt
    echo # Upload new files
    echo put app.py
    echo put Geometallurgy1011_enhanced.py
    echo put production_config.py
    echo # Set permissions
    echo chmod 644 app.py
    echo chmod 644 Geometallurgy1011_enhanced.py
    echo chmod 644 production_config.py
    echo # Restart services (uncomment if you want auto-restart)
    REM echo call sudo systemctl restart geometrix-pro
    echo exit
) > winscp_upload.txt

echo [3/4] Uploading files to server...
"%WINSCP_PATH%" /script=winscp_upload.txt /log=winscp_upload.log

if !errorlevel!==0 (
    echo   [OK] Files uploaded successfully!
) else (
    echo   [ERROR] Upload failed. Check winscp_upload.log for details.
    pause
    exit /b 1
)

echo.
echo [4/4] Cleaning up...
del winscp_backup.txt >nul 2>&1
del winscp_upload.txt >nul 2>&1

echo.
echo ============================================
echo   DEPLOYMENT COMPLETE!
echo ============================================
echo.
echo Files uploaded:
echo   - app.py
echo   - Geometallurgy1011_enhanced.py
echo   - production_config.py
echo.
echo Next steps:
echo   1. SSH into server: %SERVER_USER%@%SERVER_HOST%
echo   2. Restart services:
echo      sudo systemctl restart geometrix-pro
echo      # OR
echo      pkill -f "python.*app.py" ^&^& cd %SERVER_PATH% ^&^& nohup python app.py ^> app.log 2^>^&1 ^&
echo   3. Verify deployment:
echo      Check http://%SERVER_HOST%:5000
echo.
echo ============================================
pause

