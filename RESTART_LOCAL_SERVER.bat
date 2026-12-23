@echo off
echo ========================================
echo  Restarting DANALYTICA with 200MB Upload Support
echo ========================================
echo.

echo Step 1: Stopping all Python and Streamlit processes...
taskkill /F /IM python.exe 2>nul
taskkill /F /IM pythonw.exe 2>nul
taskkill /F /IM streamlit.exe 2>nul
timeout /t 2 >nul

echo Step 2: Clearing ports...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8501') do taskkill /F /PID %%a 2>nul
timeout /t 2 >nul

echo Step 3: Starting Flask application...
echo.
echo Website will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
python app.py

