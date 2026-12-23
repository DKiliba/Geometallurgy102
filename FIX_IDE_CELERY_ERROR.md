# Fix "No module named 'celery'" Error in IDE

## Problem
The IDE (Cursor/VS Code) is showing `ModuleNotFoundError: No module named 'celery'` even though celery is installed.

## Root Cause
The IDE is using a different Python interpreter than the one where celery is installed.

## Solution

### Step 1: Verify Celery is Installed
Run this command in your terminal:
```bash
python test_celery_import.py
```

If it shows "SUCCESS", celery is installed correctly.

### Step 2: Configure IDE Python Interpreter

**In Cursor/VS Code:**

1. Press `Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac)
2. Type: `Python: Select Interpreter`
3. Choose: `C:\Users\KILIBA\AppData\Local\Programs\Python\Python313\python.exe`
4. **Restart the IDE** (close and reopen Cursor)

### Step 3: Verify Configuration Files

I've created these configuration files for you:
- `.vscode/settings.json` - IDE Python interpreter settings
- `pyrightconfig.json` - Type checker configuration

These should automatically configure the IDE to use the correct Python interpreter.

### Step 4: Reload Window

After changing the interpreter:
1. Press `Ctrl+Shift+P`
2. Type: `Developer: Reload Window`
3. Press Enter

### Step 5: Test Again

Open `app.py` and check if the celery import error is gone.

## Alternative: Manual Python Path

If the above doesn't work, you can manually add the Python path:

1. Open `.vscode/settings.json`
2. Ensure it contains:
```json
{
    "python.defaultInterpreterPath": "C:\\Users\\KILIBA\\AppData\\Local\\Programs\\Python\\Python313\\python.exe"
}
```

## Verification

Run this to verify celery is accessible:
```bash
python -c "import celery; print('Celery version:', celery.__version__)"
```

Expected output: `Celery version: 5.5.3`

## Still Having Issues?

1. **Check Python version in IDE:**
   - Look at the bottom-right corner of Cursor
   - It should show: `Python 3.13.1`
   - Click it to change interpreter

2. **Clear IDE cache:**
   - Close Cursor
   - Delete `.vscode` folder (if issues persist)
   - Reopen Cursor

3. **Reinstall celery in the correct environment:**
   ```bash
   python -m pip install --force-reinstall celery
   ```

## Quick Test Script

Run `python test_celery_import.py` to verify everything is working.

