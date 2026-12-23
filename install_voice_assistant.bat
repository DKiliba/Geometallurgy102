@echo off
REM 🎤 DANALYTICA - AI Voice Assistant Installer
REM Automated installation for Windows

echo.
echo ========================================
echo   DANALYTICA Voice Assistant Setup
echo ========================================
echo.
echo This will install OpenAI Whisper and voice control components.
echo Installation time: 5-10 minutes (depending on internet speed)
echo.
pause

echo.
echo [1/4] Upgrading pip...
python -m pip install --upgrade pip

echo.
echo [2/4] Installing core voice packages...
pip install openai-whisper sounddevice soundfile

echo.
echo [3/4] Installing PyTorch (for Whisper)...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

echo.
echo [4/4] Installing optional packages (TTS, audio formats)...
pip install pyttsx3 librosa

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Run: python -m streamlit run Geometallurgy101_enhanced.py --server.port 8502
echo 2. Open the app in your browser
echo 3. Look for "Voice Assistant" in the sidebar
echo 4. Click "Activate Voice Assistant" and choose model quality
echo 5. Grant microphone permission when asked
echo 6. Start speaking commands!
echo.
echo For detailed instructions, see: INSTALL_VOICE_ASSISTANT.md
echo.
pause


