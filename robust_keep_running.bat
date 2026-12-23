@echo off
echo Starting DANALYTICA Watchdog...
echo This script will keep the application running and restart it if it crashes.
echo Press Ctrl+C to stop.

:: Create logs directory if it doesn't exist
if not exist logs mkdir logs

:: Log file path
set LOGFILE=logs\watchdog.log

:: Write to log file
echo [%date% %time%] Watchdog started >> %LOGFILE%

:: Kill any existing processes
echo Killing any existing Python processes...
taskkill /f /im python.exe /fi "WINDOWTITLE eq simple_app.py" 2>nul
taskkill /f /im pythonw.exe /fi "WINDOWTITLE eq simple_app.py" 2>nul
taskkill /f /im streamlit.exe 2>nul
timeout /t 2 /nobreak > nul

:loop
:: Check if the application is already running
netstat -ano | findstr :5000 > nul
if %errorLevel% equ 0 (
    echo [%date% %time%] Application already running on port 5000 >> %LOGFILE%
    echo Application already running on port 5000. Monitoring...
) else (
    echo [%date% %time%] Starting DANALYTICA application... >> %LOGFILE%
    echo Starting DANALYTICA application...
    start /B python simple_app.py > logs\app_output.log 2>&1
    timeout /t 5 /nobreak > nul
    
    :: Verify the application started
    netstat -ano | findstr :5000 > nul
    if %errorLevel% equ 0 (
        echo [%date% %time%] Application started successfully >> %LOGFILE%
        echo Application started successfully!
    ) else (
        echo [%date% %time%] Failed to start application >> %LOGFILE%
        echo Failed to start application. Retrying...
    )
)

:: Monitor the application
echo Monitoring application... (Press Ctrl+C to stop)
timeout /t 30 /nobreak > nul
goto loop
