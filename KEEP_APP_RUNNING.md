# DANALYTICA - Keeping the Application Running

This document explains the different methods available to keep the DANALYTICA application running reliably.

## Option 1: Keep App Running Script

The `keep_app_running.bat` script will continuously monitor the application and restart it if it crashes.

**How to use:**
1. Double-click `keep_app_running.bat`
2. A command window will open showing the application status
3. Keep this window open to maintain the watchdog functionality

This is the simplest solution but requires keeping a command window open.

## Option 2: Background Start Script

The `start_app_background.bat` script will start the application in the background without showing a command window.

**How to use:**
1. Double-click `start_app_background.bat`
2. The application will start in the background
3. To stop the application, use Task Manager to end the Python process

This is good for manual starts but doesn't provide automatic restart if the application crashes.

## Option 3: Scheduled Task (Recommended)

The `create_scheduled_task.bat` script will create a Windows scheduled task that checks if the application is running every 5 minutes and starts it if it's not.

**How to use:**
1. Right-click `create_scheduled_task.bat` and select "Run as administrator"
2. Follow the prompts to create the scheduled task
3. The application will now be checked every 5 minutes and restarted if not running

This is the recommended solution as it works in the background and ensures the application is always running.

## Option 4: Windows Service (Advanced)

The `install_as_service.bat` script will install the application as a Windows service using NSSM (Non-Sucking Service Manager).

**Prerequisites:**
- Download NSSM from https://nssm.cc/download
- Extract nssm.exe to the same directory as this script or add it to your PATH

**How to use:**
1. Right-click `install_as_service.bat` and select "Run as administrator"
2. Follow the prompts to install the service
3. Start the service using `net start DANALYTICAPro` or the Windows Services management console

This is the most robust solution but requires installing additional software (NSSM).

## Troubleshooting

If the application still doesn't run:

1. Check if Python is installed and in your PATH
2. Check if all required Python packages are installed (`pip install -r requirements.txt`)
3. Check if port 5000 is already in use by another application
4. Check the logs in the `logs` directory for error messages

## Manual Start

If all else fails, you can always start the application manually:

```
python simple_app.py
```

This will start the application in the foreground with all console output visible.
