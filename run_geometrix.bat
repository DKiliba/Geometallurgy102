@echo off
title DANALYTICA Launcher
color 0b

echo ===============================================
echo  DANALYTICA Enterprise Platform Launcher
echo ===============================================
echo.

echo [1] Full Platform (Web + Dashboard)
echo [2] Web Portal Only
echo [3] Dashboard Only
echo [4] Exit
echo.

set /p choice="Enter your choice (1-4): "

if "%choice%"=="1" (
    python main.py --mode both
) else if "%choice%"=="2" (
    python main.py --mode web
) else if "%choice%"=="3" (
    python main.py --mode dashboard
) else if "%choice%"=="4" (
    echo Exiting...
    exit /b 0
) else (
    echo Invalid choice. Please try again.
    pause
    cls
    call "%~f0"
    exit /b 0
)

echo.
echo Press Ctrl+C to stop the application
echo.
