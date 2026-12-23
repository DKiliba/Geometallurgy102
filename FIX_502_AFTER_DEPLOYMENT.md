# 🔧 Fix 502 Bad Gateway After Fresh Deployment

## Problem
After uploading new files, you're getting **502 Bad Gateway**. This means Flask service isn't running or can't start.

---

## ✅ Quick Fix Steps

### Step 1: Connect to Server
```powershell
ssh root@46.101.81.65
```

### Step 2: Check Flask Service Status
```bash
sudo systemctl status geometrixpro
```

**If it says "inactive" or "failed":**

### Step 3: Check Logs (Find the Error)
```bash
sudo journalctl -u geometrixpro -n 50 --no-pager
```

This will show you **why** Flask isn't starting. Common issues:
- Missing dependencies
- Syntax errors in app.py
- Wrong Python path
- Permission issues
- Missing files

### Step 4: Check if Files Exist
```bash
ls -la /var/www/geometrixpro/app.py
ls -la /var/www/geometrixpro/Geometallurgy101_enhanced.py
ls -la /var/www/geometrixpro/templates/
```

### Step 5: Test Python Syntax
```bash
cd /var/www/geometrixpro
python3 -m py_compile app.py
```

If there are syntax errors, fix them and re-upload.

### Step 6: Check Python Path
```bash
which python3
python3 --version
```

### Step 7: Try Starting Flask Manually
```bash
cd /var/www/geometrixpro
python3 app.py
```

This will show errors immediately. Press `Ctrl+C` to stop.

### Step 8: Fix Common Issues

**If missing dependencies:**
```bash
pip3 install flask flask-sqlalchemy flask-login flask-mail flask-cors
```

**If permission issues:**
```bash
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod 644 /var/www/geometrixpro/app.py
```

**If port 5000 is in use:**
```bash
sudo lsof -i :5000
sudo kill -9 <PID>
```

### Step 9: Start Flask Service
```bash
sudo systemctl start geometrixpro
sudo systemctl enable geometrixpro
sudo systemctl status geometrixpro
```

### Step 10: Test Flask Directly
```bash
curl http://127.0.0.1:5000
```

Should return HTML (login page), not an error.

### Step 11: Reload Nginx
```bash
sudo systemctl reload nginx
```

---

## 🔍 Common Errors & Solutions

### Error: "ModuleNotFoundError"
**Solution:**
```bash
pip3 install <missing-module>
```

### Error: "Permission denied"
**Solution:**
```bash
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod 755 /var/www/geometrixpro
```

### Error: "Address already in use"
**Solution:**
```bash
sudo lsof -i :5000
sudo kill -9 <PID>
sudo systemctl start geometrixpro
```

### Error: "File not found"
**Solution:**
- Check if files were uploaded correctly
- Verify file paths in app.py
- Re-upload missing files

### Error: "SyntaxError"
**Solution:**
- Check the log output for line number
- Fix syntax error in app.py
- Re-upload fixed file

---

## 🚀 One-Command Diagnostic

Run this to see everything at once:
```bash
ssh root@46.101.81.65 "echo '=== SERVICE STATUS ===' && sudo systemctl status geometrixpro --no-pager | head -15 && echo '' && echo '=== RECENT LOGS ===' && sudo journalctl -u geometrixpro -n 20 --no-pager && echo '' && echo '=== PORT CHECK ===' && sudo netstat -tlnp | grep 5000 && echo '' && echo '=== FILE CHECK ===' && ls -la /var/www/geometrixpro/app.py"
```

---

## ✅ Verification Checklist

After fixing:
- [ ] Flask service status shows "active (running)"
- [ ] No errors in logs
- [ ] Port 5000 is listening
- [ ] `curl http://127.0.0.1:5000` returns HTML
- [ ] Nginx is running
- [ ] Website shows login page (not 502)

---

## 📋 Quick Fix Script

If you want to try a complete restart:

```bash
# Stop everything
sudo systemctl stop geometrixpro nginx

# Fix permissions
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod 755 /var/www/geometrixpro
sudo chmod 644 /var/www/geometrixpro/*.py

# Start Flask
sudo systemctl start geometrixpro
sleep 3

# Check status
sudo systemctl status geometrixpro

# Start Nginx
sudo systemctl start nginx

# Test
curl http://127.0.0.1:5000
```

---

**Run the diagnostic steps above and share the error message from the logs!** 🔍

