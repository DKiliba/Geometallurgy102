@echo off
echo Installing DANALYTICA as a Windows service...

:: Check for admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo This script requires administrator privileges.
    echo Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: Install required Python packages
echo Installing required Python packages...
pip install pywin32 --quiet

:: Install the service
echo Installing the service...
python geometrix_service.py install

if %errorLevel% equ 0 (
    echo Service installed successfully!
    echo Starting the service...
    net start DANALYTICAProService
    
    if %errorLevel% equ 0 (
        echo Service started successfully!
        echo The DANALYTICA application is now running as a Windows service.
        echo You can manage it in the Windows Services management console.
        echo Service name: DANALYTICAProService
    ) else (
        echo Failed to start the service. Please check the logs in logs\geometrix_service.log
    )
) else (
    echo Failed to install the service. Please check if you have administrator privileges.
)

pause
