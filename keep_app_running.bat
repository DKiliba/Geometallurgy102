@echo off
echo Starting DANALYTICA Watchdog...
echo This script will keep the application running and restart it if it crashes.

:loop
echo [%date% %time%] Starting DANALYTICA application...
start /B /wait python simple_app.py
echo [%date% %time%] Application stopped or crashed. Restarting in 5 seconds...
timeout /t 5 /nobreak
goto loop
