@echo off
SETLOCAL

SET STREAMLIT_FILE=Geometallurgy1011_enhanced.py
SET BACKUP_DIR=backups
SET SERVER_IP=46.101.81.65
SET REMOTE_PATH=/var/www/geometrixpro/

echo.
echo ==================================================================
echo === RESTORING STREAMLIT FILE (ENHANCED VERSION) ===
echo ==================================================================
echo.

echo Checking local file...
if not exist "%STREAMLIT_FILE%" (
    echo ERROR: Local file %STREAMLIT_FILE% not found!
    echo.
    echo Attempting to download from server...
    echo.
    
    echo 1. Creating backup directory...
    if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"
    
    echo 2. Downloading from server...
    scp root@%SERVER_IP%:%REMOTE_PATH%%STREAMLIT_FILE% .\
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: Failed to download from server.
        echo Please check server connection and file path.
        pause
        exit /b 1
    )
    echo File downloaded successfully from server.
) else (
    echo Local file %STREAMLIT_FILE% exists.
    echo.
    echo Creating backup...
    if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"
    copy "%STREAMLIT_FILE%" "%BACKUP_DIR%\%STREAMLIT_FILE%.backup_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%" >nul
    echo Backup created in %BACKUP_DIR%\ directory.
)

echo.
echo 3. Verifying file integrity...
python -c "import sys; f=open('%STREAMLIT_FILE%','r',encoding='utf-8'); lines=f.readlines(); f.close(); print(f'File has {len(lines)} lines'); print('✓ File is readable')" 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Could not verify file integrity with Python.
)

echo.
echo 4. File information:
for %%A in ("%STREAMLIT_FILE%") do (
    echo   Name: %%~nxA
    echo   Size: %%~zA bytes
    echo   Path: %%~fA
)

echo.
echo ==================================================================
echo === RESTORATION COMPLETE ===
echo ==================================================================
echo.
echo The Streamlit file (%STREAMLIT_FILE%) is ready to use.
echo.
echo To test locally, run:
echo   streamlit run %STREAMLIT_FILE%
echo.
pause

