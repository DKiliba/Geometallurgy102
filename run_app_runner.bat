@echo off
echo Starting DANALYTICA Application Runner...

:: Create logs directory if it doesn't exist
if not exist logs mkdir logs

:: Start the application runner in the background
start /B pythonw app_runner.py > logs\runner_start.log 2>&1

echo Application runner started in the background.
echo The application will be monitored and restarted if it crashes.
echo Check logs\app_runner.log for status updates.
