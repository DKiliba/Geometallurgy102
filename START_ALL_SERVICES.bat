@echo off
REM DANALYTICA - Start All Services Locally
REM This script starts Flask + both Streamlit tools

echo ================================================================
echo   Starting DANALYTICA - All Services
echo ================================================================
echo.

cd /d C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101

echo Starting Flask App (Port 5000)...
start /B python app.py

echo Waiting for Flask to start...
timeout /t 5 /nobreak >nul

echo.
echo Starting Original Tool (Port 8501)...
start /B python -m streamlit run Geometallurgy1011_enhanced.py --server.port 8501 --server.headless true --server.address 0.0.0.0

echo.
echo Starting Enhanced Tool (Port 8502)...
start /B python -m streamlit run Geometallurgy1011_enhanced.py --server.port 8502 --server.headless true --server.address 0.0.0.0

echo.
echo Waiting for Streamlit tools to start...
timeout /t 10 /nobreak >nul

echo.
echo ================================================================
echo   ALL SERVICES STARTED!
echo ================================================================
echo.
echo   Flask Dashboard:  http://localhost:5000
echo   Original Tool:    http://localhost:8501
echo   Enhanced Tool:    http://localhost:8502
echo.
echo ================================================================
echo.

echo Opening dashboard in browser...
start http://localhost:5000

echo.
echo Press any key to stop all services...
pause >nul

echo.
echo Stopping all services...
taskkill /F /IM python.exe /T >nul 2>&1

echo.
echo All services stopped.
echo.
pause

