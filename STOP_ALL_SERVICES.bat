@echo off
REM DANALYTICA - Stop All Services

echo ================================================================
echo   Stopping All DANALYTICA Services
echo ================================================================
echo.

echo Killing all Python processes...
taskkill /F /IM python.exe /T >nul 2>&1

if %errorlevel% equ 0 (
    echo.
    echo ✅ All services stopped successfully!
) else (
    echo.
    echo No Python processes were running.
)

echo.
echo ================================================================
echo   Services Stopped
echo ================================================================
echo.
pause

