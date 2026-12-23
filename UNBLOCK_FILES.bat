@echo off
echo ========================================
echo UNBLOCK FILES - Fix Windows Blocking
echo ========================================
echo.

echo [1/3] Unblocking app.py...
powershell -Command "Unblock-File -Path 'app.py' -ErrorAction SilentlyContinue"
if %errorlevel% equ 0 (
    echo    ✓ app.py unblocked
) else (
    echo    ! Could not unblock app.py (may not be blocked)
)

echo.
echo [2/3] Unblocking Geometallurgy1011_enhanced.py...
powershell -Command "Unblock-File -Path 'Geometallurgy1011_enhanced.py' -ErrorAction SilentlyContinue"
if %errorlevel% equ 0 (
    echo    ✓ Geometallurgy1011_enhanced.py unblocked
) else (
    echo    ! Could not unblock Geometallurgy1011_enhanced.py (may not be blocked)
)

echo.
echo [3/3] Removing Zone.Identifier (if exists)...
powershell -Command "Remove-Item 'app.py:Zone.Identifier' -ErrorAction SilentlyContinue; Remove-Item 'Geometallurgy1011_enhanced.py:Zone.Identifier' -ErrorAction SilentlyContinue"
echo    ✓ Zone identifiers removed (if they existed)

echo.
echo ========================================
echo UNBLOCKING COMPLETE
echo ========================================
echo.
echo If files are still blocked, try:
echo   1. Right-click file → Properties → Unblock (if available)
echo   2. Contact IT to whitelist these files
echo   3. Run USE_WORKING_FILES.bat to launch app.py or the Streamlit tool
echo.
pause





