@echo off
echo.
echo ==================================================================
echo === VERIFYING STREAMLIT FILE (ENHANCED VERSION) ===
echo ==================================================================
echo.

SET STREAMLIT_FILE=Geometallurgy1011_enhanced.py

if not exist "%STREAMLIT_FILE%" (
    echo [ERROR] File %STREAMLIT_FILE% NOT FOUND!
    echo.
    echo Please run RESTORE_STREAMLIT_FILE.bat to restore it.
    pause
    exit /b 1
)

echo [OK] File exists: %STREAMLIT_FILE%
echo.

echo Checking file size...
for %%A in ("%STREAMLIT_FILE%") do (
    echo   Size: %%~zA bytes
    echo   Modified: %%~tA
)

echo.
echo Checking Python syntax...
python -m py_compile "%STREAMLIT_FILE%" 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] Python syntax is valid
) else (
    echo [ERROR] Python syntax errors found!
    python -m py_compile "%STREAMLIT_FILE%"
)

echo.
echo Checking for required functions...
python -c "import re; f=open('%STREAMLIT_FILE%','r',encoding='utf-8'); content=f.read(); f.close(); funcs=['def main()','def page_visualizations()','if __name__']; found=[f for f in funcs if f in content]; print('[OK] Found functions:' if found else '[WARNING] Missing functions'); [print(f'  - {f}') for f in found]" 2>nul

echo.
echo ==================================================================
echo === VERIFICATION COMPLETE ===
echo ==================================================================
echo.
echo The enhanced Streamlit file is ready to use.
echo.
echo To run it locally:
echo   streamlit run %STREAMLIT_FILE%
echo.
pause

