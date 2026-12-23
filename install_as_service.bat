@echo off
echo This script will install DANALYTICA as a Windows service

:: Check for admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo This script requires administrator privileges.
    echo Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: Create a service using NSSM (Non-Sucking Service Manager)
:: You need to download NSSM first: https://nssm.cc/download
echo Checking if NSSM is installed...

where nssm >nul 2>&1
if %errorLevel% neq 0 (
    echo NSSM is not installed or not in PATH.
    echo Please download NSSM from https://nssm.cc/download and add it to your PATH.
    echo Or you can place nssm.exe in the same directory as this script.
    pause
    exit /b 1
)

:: Get the current directory
set CURRENT_DIR=%~dp0
set APP_PATH=%CURRENT_DIR%simple_app.py

:: Install the service
echo Installing DANALYTICA as a service...
nssm install DANALYTICAPro "python" "%APP_PATH%"
nssm set DANALYTICAPro DisplayName "DANALYTICA Web Application"
nssm set DANALYTICAPro Description "DANALYTICA Flask web application service"
nssm set DANALYTICAPro AppDirectory "%CURRENT_DIR%"
nssm set DANALYTICAPro AppStdout "%CURRENT_DIR%logs\service_output.log"
nssm set DANALYTICAPro AppStderr "%CURRENT_DIR%logs\service_error.log"
nssm set DANALYTICAPro Start SERVICE_AUTO_START
nssm set DANALYTICAPro AppRestartDelay 10000
nssm set DANALYTICAPro AppExit Default Restart

echo Service installed successfully!
echo You can start the service by running: net start DANALYTICAPro
echo Or by using the Windows Services management console.

pause
