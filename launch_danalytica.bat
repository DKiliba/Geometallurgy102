@echo off
title DANALYTICA Enterprise Launcher
color 0b

echo ===============================================
echo  DANALYTICA Enterprise Platform Launcher
echo ===============================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

:: Install requirements if needed
if not exist venv\Lib\site-packages\flask (
    echo Installing dependencies...
    call install_dependencies.bat
    if %errorlevel% neq 0 (
        echo WARNING: Some dependencies may not have been installed correctly
    ) else (
        echo Dependencies installed successfully
    )
)

:: Check for theme preference
set THEME=dark
if exist .theme (
    set /p THEME=<.theme
)

echo.
echo Starting DANALYTICA Enterprise Platform...
echo Theme: %THEME%
echo.
echo [1] Full Platform (Web + Dashboard)
echo [2] Web Portal Only
echo [3] Dashboard Only
echo [4] Change Theme (%THEME%)
echo [5] Exit
echo.

set /p choice="Enter your choice (1-5): "

if "%choice%"=="1" (
    python launch_danalytica.py --mode both --theme %THEME%
) else if "%choice%"=="2" (
    python launch_danalytica.py --mode web --theme %THEME%
) else if "%choice%"=="3" (
    python launch_danalytica.py --mode desktop --theme %THEME%
) else if "%choice%"=="4" (
    if "%THEME%"=="dark" (
        echo light>.theme
    ) else (
        echo dark>.theme
    )
    echo Theme updated. Restarting...
    timeout /t 1 >nul
    start "" "%~f0"
    exit /b 0
) else if "%choice%"=="5" (
    echo Exiting...
    exit /b 0
) else (
    echo Invalid choice. Please try again.
    pause
    cls
    call "%~f0"
    exit /b 0
)

:: Deactivate the virtual environment when done
call venv\Scripts\deactivate.bat

echo.
echo DANALYTICA has been stopped.
echo Thanks for using DANALYTICA Enterprise Platform!
echo.
pause
 