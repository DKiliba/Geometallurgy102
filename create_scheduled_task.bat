@echo off
echo Creating scheduled task to keep DANALYTICA running...

:: Check for admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo This script requires administrator privileges.
    echo Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: Get the current directory
set CURRENT_DIR=%~dp0
set SCRIPT_PATH=%CURRENT_DIR%check_and_start_app.py

:: Create the scheduled task
echo Creating scheduled task...
schtasks /Create /SC MINUTE /MO 5 /TN "DANALYTICAProWatchdog" /TR "python '%SCRIPT_PATH%'" /F

if %errorLevel% equ 0 (
    echo Scheduled task created successfully!
    echo The application will be checked every 5 minutes and restarted if not running.
) else (
    echo Failed to create scheduled task.
    echo Please try running this script as administrator.
)

pause
