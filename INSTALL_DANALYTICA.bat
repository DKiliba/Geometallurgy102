@echo off
setlocal enabledelayedexpansion
title DANALYTICA Installer

echo.
echo ============================================
echo   DANALYTICA - Desktop Installer
echo   Support: danfordkiliba@gmail.com
echo ============================================
echo.

cd /d "%~dp0"

echo [1/5] Checking Python 3.10+...
python --version 2>nul | findstr /R "3\.1[0-9] 3\.[2-9][0-9]" >nul
if errorlevel 1 (
    echo ERROR: Python 3.10+ required. Or use the standalone DANALYTICA_Setup_Standalone.exe
    pause
    exit /b 1
)
echo   OK

echo [2/5] Creating virtual environment for this computer...
call "%~dp0ensure_local_python.bat"
if errorlevel 1 (
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat

echo [3/5] Installing dependencies...
python -m pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
if errorlevel 1 ( echo ERROR: pip install failed & pause & exit /b 1 )

echo [4/5] Initializing database...
if not exist "instance" mkdir instance
python init_db.py 2>nul

echo [5/5] Creating desktop shortcut...
set "SHORTCUT=%USERPROFILE%\Desktop\DANALYTICA.lnk"
set "TARGET=%~dp0START_DANALYTICA.bat"
set "ICON=%~dp0assets\danalytica.ico"
powershell -NoProfile -Command "$ws=New-Object -ComObject WScript.Shell; $s=$ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath='%TARGET%'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%ICON%'; $s.Description='DANALYTICA Analytics'; $s.Save()" 2>nul

echo.
echo Installed! Double-click DANALYTICA on your Desktop.
pause
