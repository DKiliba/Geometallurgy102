@echo off

setlocal

title DANALYTICA

cd /d "%~dp0"



echo.

echo ============================================

echo   Starting DANALYTICA

echo ============================================

echo.



call "%~dp0ensure_local_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)



REM Clear ports

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000" 2^>nul') do taskkill /F /PID %%a >nul 2>&1

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" 2^>nul') do taskkill /F /PID %%a >nul 2>&1



set DANALYTICA_STANDALONE=1



echo Opening DANALYTICA at http://localhost:5000

echo Keep this window open while using the app.

echo After login, click "Launch Analytics Tool" on the dashboard.

echo.



start "" http://localhost:5000

".venv\Scripts\python.exe" danalytica_launcher.py



pause

