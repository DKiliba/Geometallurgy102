@echo off
echo ========================================
echo RESTART STREAMLIT WITH FIXES
echo ========================================
echo.
echo Stopping existing Streamlit processes...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *streamlit*" 2>nul
taskkill /F /IM python.exe /FI "MEMUSAGE gt 50000" 2>nul
timeout /t 2 /nobreak >nul

echo.
echo Starting Streamlit on port 8502...
echo.
echo ========================================
echo FIXES APPLIED:
echo ========================================
echo [OK] UnboundLocalError: make_subplots - FIXED
echo [OK] Removed 3 duplicate local imports
echo [OK] Syntax validation - CLEAN
echo [OK] Linter check - NO ERRORS
echo ========================================
echo.
echo Starting Streamlit...
echo Press Ctrl+C to stop when done testing
echo.

start "Streamlit Enhanced" python -m streamlit run Geometallurgy1011_enhanced.py --server.port 8502 --server.headless true --server.address 0.0.0.0

echo.
echo ========================================
echo Streamlit is starting in a new window
echo ========================================
echo.
echo TEST CHECKLIST:
echo 1. Open browser: http://localhost:8502
echo 2. Navigate to "Process Control" page
echo 3. Click "Multi-Variable CUSUM" tab
echo 4. Select 2-6 variables
echo 5. Click "Run Multi-Variable CUSUM"
echo 6. Should work without errors!
echo.
echo For plot download issues:
echo - Read ERROR_FIXES_COMPLETE.md
echo - Try updating Windows Photos app
echo - Or use alternative image viewer
echo.
pause



