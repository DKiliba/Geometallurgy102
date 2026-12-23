@echo off
REM ============================================
REM DANALYTICA - Server Deployment Script
REM ============================================
setlocal enabledelayedexpansion

echo.
echo ============================================
echo   DANALYTICA - Server Deployment
echo ============================================
echo.

REM ============================================
REM CONFIGURATION - EDIT THESE VALUES
REM ============================================
set "SERVER_HOST=your-server-ip-or-domain.com"
set "SERVER_USER=your-username"
set "SERVER_PASSWORD=your-password"
set "SERVER_PATH=/path/to/your/app"
set "SSH_KEY_PATH=C:\Users\%USERNAME%\.ssh\id_rsa"

REM Deployment method: "ftp", "sftp", "scp", or "local"
set "DEPLOY_METHOD=scp"

REM ============================================
REM FILES TO DEPLOY
REM ============================================
set "FILES_TO_DEPLOY=app.py Geometallurgy1011_enhanced.py production_config.py"

REM ============================================
REM BACKUP OLD FILES
REM ============================================
echo [1/5] Creating backups of old files...
echo.

if "%DEPLOY_METHOD%"=="local" (
    echo Creating local backups...
    if not exist "backups" mkdir backups
    for %%f in (%FILES_TO_DEPLOY%) do (
        if exist "%%f" (
            set "backup_name=backups\%%f.backup_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
            set "backup_name=!backup_name: =0!"
            copy "%%f" "!backup_name!" >nul 2>&1
            if !errorlevel!==0 (
                echo   [OK] Backed up: %%f
            ) else (
                echo   [WARN] Could not backup: %%f
            )
        )
    )
) else (
    echo Backups will be created on server during deployment...
)

echo.
echo [2/5] Uploading files to server...
echo.

REM ============================================
REM UPLOAD FILES BASED ON METHOD
REM ============================================
if "%DEPLOY_METHOD%"=="ftp" (
    echo Using FTP to upload files...
    echo open %SERVER_HOST%> ftp_script.txt
    echo %SERVER_USER%>> ftp_script.txt
    echo %SERVER_PASSWORD%>> ftp_script.txt
    echo cd %SERVER_PATH%>> ftp_script.txt
    echo binary>> ftp_script.txt
    for %%f in (%FILES_TO_DEPLOY%) do (
        if exist "%%f" (
            echo put %%f>> ftp_script.txt
            echo   Uploading: %%f
        )
    )
    echo quit>> ftp_script.txt
    ftp -s:ftp_script.txt
    del ftp_script.txt >nul 2>&1
    
) else if "%DEPLOY_METHOD%"=="sftp" (
    echo Using SFTP to upload files...
    echo open %SERVER_HOST%> sftp_script.txt
    echo %SERVER_USER%>> sftp_script.txt
    echo %SERVER_PASSWORD%>> sftp_script.txt
    echo cd %SERVER_PATH%>> sftp_script.txt
    for %%f in (%FILES_TO_DEPLOY%) do (
        if exist "%%f" (
            echo put %%f>> sftp_script.txt
            echo   Uploading: %%f
        )
    )
    echo quit>> sftp_script.txt
    sftp -b sftp_script.txt %SERVER_USER%@%SERVER_HOST%
    del sftp_script.txt >nul 2>&1
    
) else if "%DEPLOY_METHOD%"=="scp" (
    echo Using SCP to upload files...
    REM Check if psftp or scp is available
    where scp >nul 2>&1
    if !errorlevel!==0 (
        for %%f in (%FILES_TO_DEPLOY%) do (
            if exist "%%f" (
                echo   Uploading: %%f
                if exist "%SSH_KEY_PATH%" (
                    scp -i "%SSH_KEY_PATH%" "%%f" %SERVER_USER%@%SERVER_HOST%:%SERVER_PATH%/
                ) else (
                    scp "%%f" %SERVER_USER%@%SERVER_HOST%:%SERVER_PATH%/
                )
                if !errorlevel!==0 (
                    echo   [OK] Uploaded: %%f
                ) else (
                    echo   [ERROR] Failed to upload: %%f
                )
            ) else (
                echo   [WARN] File not found: %%f
            )
        )
    ) else (
        echo [ERROR] SCP not found. Please install OpenSSH or use WinSCP.
        echo.
        echo Alternative: Use WinSCP with the following command:
        echo   winscp.com /command "open sftp://%SERVER_USER%@%SERVER_HOST%/" "cd %SERVER_PATH%" "put app.py" "put Geometallurgy1011_enhanced.py" "put production_config.py" "exit"
        pause
        exit /b 1
    )
    
) else if "%DEPLOY_METHOD%"=="local" (
    echo [INFO] Local deployment mode - files are already in place.
    echo        Make sure you're in the correct directory.
    
) else (
    echo [ERROR] Invalid deployment method: %DEPLOY_METHOD%
    echo        Valid methods: ftp, sftp, scp, local
    pause
    exit /b 1
)

echo.
echo [3/5] Removing old backup files (keeping last 5)...
echo.

if "%DEPLOY_METHOD%"=="local" (
    REM Keep only last 5 backups
    for /f "delims=" %%f in ('dir /b /o-d backups\*.backup_* 2^>nul ^| more +5') do (
        del "backups\%%f" >nul 2>&1
        echo   Removed old backup: %%f
    )
) else (
    echo [INFO] Old backup cleanup should be done on server.
    echo        SSH into server and run:
    echo        cd %SERVER_PATH%
    echo        ls -t *.backup_* ^| tail -n +6 ^| xargs rm -f
)

echo.
echo [4/5] Restarting services on server...
echo.

if "%DEPLOY_METHOD%"=="local" (
    echo Stopping existing processes...
    taskkill /F /IM python.exe /FI "WINDOWTITLE eq *app.py*" >nul 2>&1
    taskkill /F /IM streamlit.exe >nul 2>&1
    timeout /t 2 /nobreak >nul
    
    echo Starting Flask application...
    start "DANALYTICA Flask" cmd /k "python app.py"
    timeout /t 3 /nobreak >nul
    echo   [OK] Flask application started
    
) else (
    echo [INFO] To restart services on server, SSH in and run:
    echo.
    echo   # Stop services
    echo   sudo systemctl stop geometrix-pro
    echo   # OR
    echo   pkill -f "python.*app.py"
    echo   pkill -f "streamlit run"
    echo.
    echo   # Start services
    echo   sudo systemctl start geometrix-pro
    echo   # OR
    echo   cd %SERVER_PATH%
    echo   nohup python app.py ^> app.log 2^>^&1 ^&
    echo.
    echo   # Check status
    echo   sudo systemctl status geometrix-pro
    echo   # OR
    echo   ps aux ^| grep python
)

echo.
echo [5/5] Deployment Summary
echo.
echo ============================================
echo   DEPLOYMENT COMPLETE!
echo ============================================
echo.
echo Files deployed:
for %%f in (%FILES_TO_DEPLOY%) do (
    if exist "%%f" (
        echo   [OK] %%f
    ) else (
        echo   [MISSING] %%f
    )
)
echo.
echo Next steps:
echo   1. Verify files are on server
echo   2. Restart Flask/Streamlit services
echo   3. Test file upload functionality
echo   4. Check logs for any errors
echo.
echo ============================================
pause

