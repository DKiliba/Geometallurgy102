@echo off
REM Install FFmpeg for Windows (Required for Whisper Voice Assistant)

echo ========================================
echo   Installing FFmpeg for Windows
echo ========================================
echo.
echo FFmpeg is required for audio processing in Whisper.
echo This script will download and install FFmpeg automatically.
echo.
pause

REM Check if winget is available (Windows Package Manager)
where winget >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [1/2] Installing FFmpeg using winget...
    winget install --id Gyan.FFmpeg -e --silent
    goto :check_install
)

REM Try chocolatey
where choco >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [1/2] Installing FFmpeg using Chocolatey...
    choco install ffmpeg -y
    goto :check_install
)

REM Manual download method
echo [1/2] Downloading FFmpeg portable version...
echo This will download FFmpeg to your Downloads folder.
echo.

REM Create temp directory
set DOWNLOAD_DIR=%USERPROFILE%\Downloads\ffmpeg
mkdir "%DOWNLOAD_DIR%" 2>nul

echo Downloading FFmpeg...
echo Please download FFmpeg manually from:
echo https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip
echo.
echo After downloading:
echo 1. Extract the ZIP file
echo 2. Copy ffmpeg.exe from the 'bin' folder
echo 3. Place it in: C:\Windows\System32\
echo    (or any folder in your PATH)
echo.
start https://www.gyan.dev/ffmpeg/builds/
echo.
echo Opening download page in your browser...
pause
goto :end

:check_install
echo.
echo [2/2] Verifying FFmpeg installation...
ffmpeg -version >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo   FFmpeg installed successfully!
    echo ========================================
    echo.
    echo You can now use the voice assistant!
    echo Close this window and restart Streamlit.
    echo.
) else (
    echo.
    echo ========================================
    echo   FFmpeg installation failed
    echo ========================================
    echo.
    echo Please install FFmpeg manually:
    echo 1. Download from: https://www.gyan.dev/ffmpeg/builds/
    echo 2. Extract and add to PATH
    echo 3. Restart your terminal
    echo.
)

:end
pause

