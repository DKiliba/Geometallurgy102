# 🔧 Fix Internal Server Error (500 Error)

## Status
✅ **SSL is working** - Certificate error resolved  
✅ **Nginx routing works** - Reaching Flask  
❌ **Flask application error** - Internal server error on `/login`

---

## ✅ Step-by-Step Fix

### Step 1: Check Flask Application Logs
```bash
ssh root@46.101.81.65

# Check Flask/Gunicorn logs
sudo journalctl -u geometrixpro -n 50 --no-pager

# Or check Gunicorn error logs
sudo tail -50 /var/log/gunicorn/error.log
# Or
sudo tail -50 /var/www/geometrixpro/gunicorn_error.log
```

### Step 2: Check Flask Application Files
```bash
# Verify app.py exists and is readable
ls -la /var/www/geometrixpro/app.py

# Check file permissions
sudo chown www-data:www-data /var/www/geometrixpro/app.py
sudo chmod 644 /var/www/geometrixpro/app.py
```

### Step 3: Check for Missing Dependencies
```bash
# Test if Flask can import app.py
cd /var/www/geometrixpro
python3 -c "import app; print('OK')"
```

If this fails, check the error message.

### Step 4: Check Database Connection
```bash
# Check if database file exists
ls -la /var/www/geometrixpro/users.db

# Check permissions
sudo chown www-data:www-data /var/www/geometrixpro/users.db
sudo chmod 644 /var/www/geometrixpro/users.db
```

### Step 5: Check Template Files
```bash
# Verify templates exist
ls -la /var/www/geometrixpro/templates/

# Check login.html exists
ls -la /var/www/geometrixpro/templates/login.html
```

### Step 6: Check Python Dependencies
```bash
# Test if required packages are installed
python3 -c "import flask; import flask_sqlalchemy; import flask_login; print('All imports OK')"
```

---

## 🔍 Common Issues & Fixes

### Issue 1: Missing Template File
**Symptom:** `TemplateNotFound: login.html`  
**Fix:**
```bash
# Check if login.html exists
ls -la /var/www/geometrixpro/templates/login.html

# If missing, you may need to create it or check app.py template path
```

### Issue 2: Database Permission Error
**Symptom:** `Permission denied` on database file  
**Fix:**
```bash
sudo chown www-data:www-data /var/www/geometrixpro/users.db
sudo chmod 644 /var/www/geometrixpro/users.db
```

### Issue 3: Missing Python Package
**Symptom:** `ModuleNotFoundError: No module named 'X'`  
**Fix:**
```bash
pip3 install flask flask-sqlalchemy flask-login flask-mail flask-cors
```

### Issue 4: Import Error in app.py
**Symptom:** `ImportError` or `SyntaxError`  
**Fix:**
```bash
# Test syntax
python3 -m py_compile /var/www/geometrixpro/app.py

# If error, fix the syntax issue
```

### Issue 5: Static Files Missing
**Symptom:** Static files not found  
**Fix:**
```bash
# Check static directory
ls -la /var/www/geometrixpro/static/

# Create if missing
mkdir -p /var/www/geometrixpro/static
sudo chown -R www-data:www-data /var/www/geometrixpro/static
```

---

## 🚀 Quick Diagnostic

Run this to see the actual error:

```bash
ssh root@46.101.81.65 "sudo journalctl -u geometrixpro -n 100 --no-pager | tail -50"
```

This will show the actual Python error causing the 500 error.

---

## 📋 Verification Checklist

After fixing:
- [ ] Flask logs show no errors
- [ ] `python3 -c "import app"` works
- [ ] Template files exist
- [ ] Database file has correct permissions
- [ ] All Python packages installed
- [ ] Website shows login page (not 500 error)

---

**Check the Flask logs first to see the actual error message!** 🔍

