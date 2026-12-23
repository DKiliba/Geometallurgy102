# DANALYTICA - Permanent Running Solution

This document explains how to keep the DANALYTICA application running permanently, even after system restarts or application crashes.

## Recommended Solution: App Runner

The App Runner is a Python script that monitors the application and restarts it if it crashes. It's the most reliable solution for keeping the application running permanently.

### Option 1: Desktop & Startup Shortcut (EASIEST)

1. Double-click `create_app_runner_shortcut.bat`
2. This will create shortcuts on your desktop and in your Windows startup folder
3. The application will start automatically when you log in to Windows
4. You can also start it manually by clicking the desktop shortcut

### Option 2: Run App Runner Directly

1. Double-click `run_app_runner.bat`
2. The App Runner will start in the background
3. It will monitor the application and restart it if it crashes

### Option 3: Windows Service (MOST RELIABLE)

Running as a Windows service is the most reliable way to keep the application running permanently. The service will start automatically when Windows starts, even before any user logs in.

1. Right-click `install_service.bat` and select "Run as administrator"
2. Follow the prompts to install and start the service

To uninstall the service:
1. Right-click `uninstall_service.bat` and select "Run as administrator"

## Troubleshooting

If the application still doesn't run:

1. **Check logs:** Look in the `logs` directory for error messages
   - `app_runner.log` - App Runner logs
   - `app_output.log` - Application output
   - `geometrix_service.log` - Service logs

2. **Check port conflicts:** Make sure no other application is using port 5000
   ```
   netstat -ano | findstr :5000
   ```

3. **Kill existing processes:** If the application is stuck, kill all Python processes
   ```
   taskkill /f /im python.exe
   taskkill /f /im pythonw.exe
   taskkill /f /im streamlit.exe
   ```

4. **Check dependencies:** Make sure all required Python packages are installed
   ```
   pip install -r requirements.txt
   ```

## How It Works

The permanent solution works by:

1. Monitoring the application process to see if it's still running
2. Checking if port 5000 is still accessible
3. Restarting the application if it crashes or becomes unresponsive
4. Creating log files for troubleshooting
5. Starting automatically with Windows (if using the service or startup shortcut)

This ensures that the application is always running and available, even after system restarts or application crashes.
