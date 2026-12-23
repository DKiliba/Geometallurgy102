@echo off
echo ========================================
echo    Geometallurgy101 Web Portal
echo ========================================
echo.
echo Starting the web application...
echo.
echo This will:
echo 1. Install required packages (if needed)
echo 2. Start the web server
echo 3. Open your browser automatically
echo.
echo Press any key to continue...
pause >nul

echo.
echo Installing required packages...
pip install -r requirements.txt

echo.
echo Starting web application...
python app.py

echo.
echo Press any key to exit...
pause >nul
