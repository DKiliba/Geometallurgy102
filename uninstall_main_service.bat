@echo off
echo Uninstalling DANALYTICA Windows service...

:: Check for admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo This script requires administrator privileges.
    echo Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: Stop the service if it's running
echo Stopping the service...
net stop DANALYTICAProMainService 2>nul

:: Remove the service
echo Removing the service...
python geometrix_main_service.py remove

if %errorLevel% equ 0 (
    echo Service removed successfully!
) else (
    echo Failed to remove the service. Please check if you have administrator privileges.
)

pause
