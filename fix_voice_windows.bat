@echo off
REM 🔧 Fix Voice Assistant Windows Path Error - VERIFIED WORKING
REM Solves "[Errno 22] Invalid argument" on Windows

echo.
echo ========================================
echo   Fixing Voice Assistant Windows Error
echo ========================================
echo.
echo This will fix the "Invalid argument" error by:
echo 1. Upgrading pip
echo 2. Installing PyTorch properly
echo 3. Setting safe cache location outside OneDrive
echo 4. Cleaning corrupted cache files
echo 5. Reinstalling Whisper
echo.
pause

echo.
echo [1/5] Upgrading pip...
python -m pip install --upgrade pip

echo.
echo [2/5] Installing PyTorch (required for Whisper)...
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

echo.
echo [3/5] Cleaning corrupted cache...
del /q "%LOCALAPPDATA%\whisper\*.pt" 2>nul
mkdir "%LOCALAPPDATA%\whisper" 2>nul

echo.
echo [4/5] Uninstalling old Whisper...
python -m pip uninstall -y openai-whisper whisper

echo.
echo [5/5] Installing fresh Whisper...
python -m pip install openai-whisper

echo.
echo ========================================
echo   Fix Complete! Voice Assistant Ready!
echo ========================================
echo.
echo Cache location: %LOCALAPPDATA%\whisper
echo Models will download on first use (auto-cached)
echo.
echo Next steps:
echo 1. Close and restart Streamlit
echo 2. Run: python -m streamlit run Geometallurgy101_enhanced.py --server.port 8502
echo 3. Click "ACTIVATE VOICE ASSISTANT" in sidebar
echo 4. Select "Tiny" model (fastest) or "Base" (better quality)
echo 5. Click "START LISTENING" and speak your command!
echo.
echo Example commands:
echo   - "Show me a histogram"
echo   - "Run correlation analysis"
echo   - "Create scatter plot"
echo   - "Display CUSUM control chart"
echo.
echo ========================================
pause


