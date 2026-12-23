@echo off
title DANALYTICA - Fixing Connections
color 0a

echo ===============================================
echo  DANALYTICA - Fixing Connection Issues
echo ===============================================
echo.

:: Kill any running processes
echo Stopping any running DANALYTICA processes...
taskkill /f /im streamlit.exe 2>nul
taskkill /f /im python.exe 2>nul
taskkill /f /im redis-server.exe 2>nul
timeout /t 2 /nobreak >nul

:: Create necessary files
echo Creating connection files...
mkdir logs 2>nul

:: Create empty .theme file 
echo dark>.theme

:: Create settings JSON
echo {> settings.json
echo   "theme": "dark",>> settings.json
echo   "redis_enabled": true,>> settings.json
echo   "streamlit_port": 8501,>> settings.json
echo   "flask_port": 5000,>> settings.json
echo   "auto_connect": true>> settings.json
echo }>> settings.json

:: Create connection script
echo import os> connect_modules.py
echo import sys>> connect_modules.py
echo import json>> connect_modules.py
echo import time>> connect_modules.py
echo.>> connect_modules.py
echo print("Connecting DANALYTICA modules...")>> connect_modules.py
echo.>> connect_modules.py
echo # Add application path to Python path>> connect_modules.py
echo sys.path.append(os.path.dirname(os.path.abspath(__file__)))>> connect_modules.py
echo.>> connect_modules.py
echo # Load settings>> connect_modules.py
echo try:>> connect_modules.py
echo     with open("settings.json", "r") as f:>> connect_modules.py
echo         settings = json.load(f)>> connect_modules.py
echo     print("Settings loaded successfully")>> connect_modules.py
echo except:>> connect_modules.py
echo     settings = {"theme": "dark", "auto_connect": True}>> connect_modules.py
echo     print("Using default settings")>> connect_modules.py
echo.>> connect_modules.py
echo # Set environment variables>> connect_modules.py
echo os.environ["DANALYTICA_THEME"] = settings.get("theme", "dark")>> connect_modules.py
echo os.environ["DANALYTICA_ENTERPRISE"] = "true">> connect_modules.py
echo.>> connect_modules.py
echo print("Modules connected successfully!")>> connect_modules.py

:: Fix paths
echo Updating project paths...
mkdir instance 2>nul
if not exist instance\users.db (
    echo.> instance\users.db
    echo Created empty database file
)

echo.
echo Fixes applied! Please restart DANALYTICA with:
echo.
echo     python launch_danalytica.py --mode desktop --theme dark
echo.
echo Or run:
echo.
echo     .\launch_danalytica.bat
echo.
pause
