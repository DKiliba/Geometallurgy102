#!/usr/bin/env python3
"""
Windows Service for GeoMetrix Pro
This script creates a Windows service that runs the GeoMetrix Pro application.
It will automatically restart the application if it crashes.

To install the service:
1. Open an admin command prompt
2. Run: python geometrix_service.py install
3. Run: net start GeoMetrixProService

To uninstall the service:
1. Run: net stop GeoMetrixProService
2. Run: python geometrix_service.py remove
"""

import os
import sys
import time
import socket
import logging
import subprocess
import win32serviceutil
import win32service
import win32event
import servicemanager
import threading

# Setup logging
log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, 'geometrix_service.log')

logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class GeoMetrixService(win32serviceutil.ServiceFramework):
    _svc_name_ = "GeoMetrixProService"
    _svc_display_name_ = "GeoMetrix Pro Web Application"
    _svc_description_ = "Runs the GeoMetrix Pro Flask web application and ensures it stays running"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.process = None
        self.is_alive = True

    def SvcStop(self):
        logging.info('Service stop requested')
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.stop_event)
        self.is_alive = False
        self.stop_application()

    def SvcDoRun(self):
        logging.info('Service starting')
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        self.main()

    def is_port_in_use(self, port):
        """Check if a port is in use"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0

    def start_application(self):
        """Start the GeoMetrix Pro application"""
        try:
            logging.info('Starting GeoMetrix Pro application')
            
            # Get the directory of this script
            script_dir = os.path.dirname(os.path.abspath(__file__))
            
            # Change to the script directory
            os.chdir(script_dir)
            
            # Kill any existing processes
            self.stop_application()
            
            # Start the application
            self.process = subprocess.Popen(
                [sys.executable, 'simple_app.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            logging.info(f'Application started with PID {self.process.pid}')
            
            # Wait for the application to start
            time.sleep(5)
            
            # Check if the application is running
            if self.is_port_in_use(5000):
                logging.info('Application is running on port 5000')
                return True
            else:
                logging.error('Application failed to start on port 5000')
                return False
                
        except Exception as e:
            logging.error(f'Error starting application: {str(e)}')
            return False

    def stop_application(self):
        """Stop the GeoMetrix Pro application"""
        try:
            # First try to gracefully terminate the process
            if self.process:
                logging.info(f'Terminating process {self.process.pid}')
                self.process.terminate()
                self.process.wait(timeout=5)
                self.process = None
            
            # Kill any remaining Python processes running simple_app.py
            logging.info('Killing any remaining Python processes')
            subprocess.call('taskkill /f /im python.exe /fi "WINDOWTITLE eq simple_app.py" 2>nul', shell=True)
            subprocess.call('taskkill /f /im pythonw.exe /fi "WINDOWTITLE eq simple_app.py" 2>nul', shell=True)
            
            # Also kill any Streamlit processes
            logging.info('Killing any Streamlit processes')
            subprocess.call('taskkill /f /im streamlit.exe 2>nul', shell=True)
            
            # Wait for processes to terminate
            time.sleep(2)
            
            return True
        except Exception as e:
            logging.error(f'Error stopping application: {str(e)}')
            return False

    def monitor_application(self):
        """Monitor the application and restart it if it crashes"""
        while self.is_alive:
            # Check if the application is running
            if not self.is_port_in_use(5000):
                logging.warning('Application is not running on port 5000, restarting...')
                self.start_application()
            
            # Check if the process is still running
            if self.process and self.process.poll() is not None:
                logging.warning(f'Process {self.process.pid} has terminated, restarting...')
                self.start_application()
            
            # Wait before checking again
            time.sleep(30)

    def main(self):
        """Main service function"""
        # Start the application
        self.start_application()
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=self.monitor_application)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        # Wait for service stop signal
        while True:
            rc = win32event.WaitForSingleObject(self.stop_event, 5000)
            if rc == win32event.WAIT_OBJECT_0:
                # Stop was signaled
                break
        
        # Clean up
        self.stop_application()
        logging.info('Service stopped')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(GeoMetrixService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(GeoMetrixService)
