@echo off
echo Installing DANALYTICA as a Windows service...

:: Check for admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo This script requires administrator privileges.
    echo Please right-click and select "Run as administrator".
    pause
    exit /b 1
)

:: Install required Python packages
echo Installing required Python packages...
pip install pywin32 --quiet

:: Create the service script
echo Creating service script...
echo import win32serviceutil, win32service, win32event, servicemanager, os, sys, subprocess, time > geometrix_main_service.py
echo. >> geometrix_main_service.py
echo class DANALYTICAMainService(win32serviceutil.ServiceFramework): >> geometrix_main_service.py
echo     _svc_name_ = "DANALYTICAProMainService" >> geometrix_main_service.py
echo     _svc_display_name_ = "DANALYTICA Main Service" >> geometrix_main_service.py
echo     _svc_description_ = "Runs the DANALYTICA application with watchdog enabled" >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo     def __init__(self, args): >> geometrix_main_service.py
echo         win32serviceutil.ServiceFramework.__init__(self, args) >> geometrix_main_service.py
echo         self.stop_event = win32event.CreateEvent(None, 0, 0, None) >> geometrix_main_service.py
echo         self.process = None >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo     def SvcStop(self): >> geometrix_main_service.py
echo         self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING) >> geometrix_main_service.py
echo         win32event.SetEvent(self.stop_event) >> geometrix_main_service.py
echo         if self.process: >> geometrix_main_service.py
echo             self.process.terminate() >> geometrix_main_service.py
echo         os.system("taskkill /f /im python.exe /fi \"WINDOWTITLE eq *Flask*\" 2>nul") >> geometrix_main_service.py
echo         os.system("taskkill /f /im streamlit.exe 2>nul") >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo     def SvcDoRun(self): >> geometrix_main_service.py
echo         servicemanager.LogMsg( >> geometrix_main_service.py
echo             servicemanager.EVENTLOG_INFORMATION_TYPE, >> geometrix_main_service.py
echo             servicemanager.PYS_SERVICE_STARTED, >> geometrix_main_service.py
echo             (self._svc_name_, '') >> geometrix_main_service.py
echo         ) >> geometrix_main_service.py
echo         self.main() >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo     def main(self): >> geometrix_main_service.py
echo         # Change to the script directory >> geometrix_main_service.py
echo         os.chdir(os.path.dirname(os.path.abspath(__file__))) >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo         # Start the main.py script with watchdog enabled >> geometrix_main_service.py
echo         self.process = subprocess.Popen( >> geometrix_main_service.py
echo             [sys.executable, 'main.py', '--watchdog', '--mode', 'web'], >> geometrix_main_service.py
echo             creationflags=subprocess.CREATE_NO_WINDOW >> geometrix_main_service.py
echo         ) >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo         # Wait for the service to be stopped >> geometrix_main_service.py
echo         while True: >> geometrix_main_service.py
echo             if win32event.WaitForSingleObject(self.stop_event, 5000) == win32event.WAIT_OBJECT_0: >> geometrix_main_service.py
echo                 break >> geometrix_main_service.py
echo             # Check if the process is still running >> geometrix_main_service.py
echo             if self.process and self.process.poll() is not None: >> geometrix_main_service.py
echo                 # Process has terminated, restart it >> geometrix_main_service.py
echo                 self.process = subprocess.Popen( >> geometrix_main_service.py
echo                     [sys.executable, 'main.py', '--watchdog', '--mode', 'web'], >> geometrix_main_service.py
echo                     creationflags=subprocess.CREATE_NO_WINDOW >> geometrix_main_service.py
echo                 ) >> geometrix_main_service.py
echo. >> geometrix_main_service.py
echo if __name__ == '__main__': >> geometrix_main_service.py
echo     if len(sys.argv) == 1: >> geometrix_main_service.py
echo         servicemanager.Initialize() >> geometrix_main_service.py
echo         servicemanager.PrepareToHostSingle(DANALYTICAMainService) >> geometrix_main_service.py
echo         servicemanager.StartServiceCtrlDispatcher() >> geometrix_main_service.py
echo     else: >> geometrix_main_service.py
echo         win32serviceutil.HandleCommandLine(DANALYTICAMainService) >> geometrix_main_service.py

:: Install the service
echo Installing the service...
python geometrix_main_service.py install

if %errorLevel% equ 0 (
    echo Service installed successfully!
    echo Starting the service...
    net start DANALYTICAProMainService
    
    if %errorLevel% equ 0 (
        echo Service started successfully!
        echo The DANALYTICA application is now running as a Windows service.
        echo You can manage it in the Windows Services management console.
        echo Service name: DANALYTICAProMainService
    ) else (
        echo Failed to start the service. Please check the logs.
    )
) else (
    echo Failed to install the service. Please check if you have administrator privileges.
)

pause
