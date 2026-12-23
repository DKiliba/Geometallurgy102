# DANALYTICA Website Running Guide

This guide explains how to run the DANALYTICA website and ensure it stays running.

## Quick Start

To start the website quickly, run:

```
.\run_website.bat
```

This will launch the Flask application directly, which provides the most reliable operation.

## Alternative Methods

### Using main.py (with watchdog)

If you want to use the main.py launcher with automatic restart capability:

```
.\run_with_watchdog.bat
```

This will start the application with the watchdog monitor that automatically restarts the application if it crashes or becomes unresponsive.

### Using main.py (simple mode)

For a basic launch without watchdog monitoring:

```
.\run_app.bat
```

## Troubleshooting

If the website fails to start:

1. Check if any Python processes are already running:
   ```
   Get-Process python -ErrorAction SilentlyContinue
   ```

2. If needed, stop existing Python processes:
   ```
   taskkill /f /im python.exe
   ```

3. Check the logs for errors:
   ```
   type logs\app_events.log
   ```

4. Make sure the database files are not corrupted:
   ```
   python main.py --repair-db
   ```

5. If all else fails, try running app.py directly:
   ```
   python app.py
   ```

## Important Notes

- The direct app.py method is the most reliable way to run the website
- Always use `.\` before batch file names in PowerShell
- The website runs on port 5000 by default
- The Geometallurgy101 tool runs on port 8501
- The tool will automatically stop when users logout
