@echo off
REM Build a Python environment for THIS computer.
REM A copied .venv from another PC is ignored, because it stores that PC's Python path.
setlocal
cd /d "%~dp0"

set "PYLAUNCHER="
where py >nul 2>&1 && set "PYLAUNCHER=py -3"
if not defined PYLAUNCHER (
    where python >nul 2>&1 && set "PYLAUNCHER=python"
)
if not defined PYLAUNCHER (
    echo.
    echo Python was not found on this computer.
    echo Install Python 3.10 or newer from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH", then run this file again.
    echo.
    exit /b 1
)

set "NEED_INSTALL=0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo This folder's .venv was made on another computer. Rebuilding it here...
        rmdir /s /q ".venv"
        set "NEED_INSTALL=1"
    )
) else (
    set "NEED_INSTALL=1"
)

if "%NEED_INSTALL%"=="1" (
    echo Creating a Python environment in this folder...
    %PYLAUNCHER% -m venv .venv
    if errorlevel 1 (
        echo Could not create .venv with: %PYLAUNCHER%
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages. This can take several minutes the first time...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo Package install failed.
        exit /b 1
    )
)

exit /b 0
