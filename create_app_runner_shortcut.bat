@echo off
echo Creating DANALYTICA App Runner shortcut...

:: Get the current directory
set CURRENT_DIR=%~dp0
set APP_RUNNER_PATH=%CURRENT_DIR%app_runner.py

:: Create a shortcut on the desktop
echo Creating shortcut on the desktop...

:: Create a temporary VBScript to create the shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%TEMP%\CreateShortcut.vbs"
echo sLinkFile = oWS.SpecialFolders("Desktop") ^& "\DANALYTICA Runner.lnk" >> "%TEMP%\CreateShortcut.vbs"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%TEMP%\CreateShortcut.vbs"
echo oLink.TargetPath = "%CURRENT_DIR%run_app_runner.bat" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.WorkingDirectory = "%CURRENT_DIR%" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Description = "Start DANALYTICA Runner" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,27" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.WindowStyle = 7 >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Save >> "%TEMP%\CreateShortcut.vbs"

:: Run the VBScript
cscript //nologo "%TEMP%\CreateShortcut.vbs"
del "%TEMP%\CreateShortcut.vbs"

:: Add to startup folder
echo Creating shortcut in the startup folder...

:: Create a temporary VBScript to create the startup shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%TEMP%\CreateStartupShortcut.vbs"
echo sLinkFile = oWS.SpecialFolders("Startup") ^& "\DANALYTICA Runner.lnk" >> "%TEMP%\CreateStartupShortcut.vbs"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.TargetPath = "%CURRENT_DIR%run_app_runner.bat" >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.WorkingDirectory = "%CURRENT_DIR%" >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.Description = "Start DANALYTICA Runner" >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,27" >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.WindowStyle = 7 >> "%TEMP%\CreateStartupShortcut.vbs"
echo oLink.Save >> "%TEMP%\CreateStartupShortcut.vbs"

:: Run the VBScript
cscript //nologo "%TEMP%\CreateStartupShortcut.vbs"
del "%TEMP%\CreateStartupShortcut.vbs"

echo Shortcuts created successfully!
echo A shortcut has been added to your desktop and startup folder.
echo The application will start automatically when you log in to Windows.

pause
