@echo off
echo.
echo ==================================================================
echo === FIXING FLASK-STREAMLIT CONNECTION ===
echo ==================================================================
echo.

echo 1. Stopping all existing Streamlit processes...
taskkill /F /IM streamlit.exe 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq streamlit*" 2>nul
timeout /t 2 /nobreak >nul

echo 2. Checking if port 8501 is free...
netstat -ano | findstr ":8501" >nul
if %ERRORLEVEL% EQU 0 (
    echo    WARNING: Port 8501 is still in use!
    echo    Finding process using port 8501...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501"') do (
        echo    Killing process %%a...
        taskkill /F /PID %%a 2>nul
    )
    timeout /t 2 /nobreak >nul
) else (
    echo    Port 8501 is free
)

echo.
echo 3. Verifying Streamlit file exists...
if exist "Geometallurgy1011_enhanced.py" (
    echo    File exists: Geometallurgy1011_enhanced.py
    for %%A in ("Geometallurgy1011_enhanced.py") do echo    Size: %%~zA bytes
) else (
    echo    ERROR: Geometallurgy1011_enhanced.py not found!
    pause
    exit /b 1
)

echo.
echo 4. Testing Python syntax...
python -m py_compile Geometallurgy1011_enhanced.py 2>nul
if %ERRORLEVEL% EQU 0 (
    echo    Syntax is valid
) else (
    echo    WARNING: Syntax errors found!
    python -m py_compile Geometallurgy1011_enhanced.py
)

echo.
echo ==================================================================
echo === FIX COMPLETE ===
echo ==================================================================
echo.
echo Next steps:
echo 1. Start Flask: python app.py
echo 2. Go to http://localhost:5000/login
echo 3. Login and click "Launch Tool"
echo.
echo The Streamlit app should now launch successfully!
echo.
pause

