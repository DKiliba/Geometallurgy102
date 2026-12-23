@echo off
echo ============================================================
echo    DANALYTICA PRO - DEVELOPMENT SERVER
echo ============================================================
echo.
echo Starting development server with auto-reload...
echo The server will automatically restart when you make changes!
echo.
echo Server will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
echo ============================================================
echo.

REM Set environment variables for development
set FLASK_ENV=development
set FLASK_DEBUG=1

REM Start the development server
python dev_launcher.py

pause
