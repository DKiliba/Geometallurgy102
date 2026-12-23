# 🔧 Fix 502 Bad Gateway Error

## Problem
**502 Bad Gateway** = Nginx is running, but Flask app (port 5000) is not responding.

---

## ✅ Solution: Start Flask Service

### Step 1: Connect to Server
```powershell
ssh root@46.101.81.65
```

### Step 2: Check Flask Service Status
```bash
sudo systemctl status geometrixpro
```

**If it says "inactive" or "failed":**

### Step 3: Start Flask Service
```bash
# Start the service
sudo systemctl start geometrixpro

# Enable it to start on boot
sudo systemctl enable geometrixpro

# Check status again
sudo systemctl status geometrixpro
```

### Step 4: Check if Flask is Listening on Port 5000
```bash
# Check if port 5000 is active
sudo netstat -tlnp | grep 5000
# OR
sudo ss -tlnp | grep 5000

# Test Flask directly
curl http://127.0.0.1:5000
```

### Step 5: If Flask Won't Start - Check Logs
```bash
# View recent logs
sudo journalctl -u geometrixpro -n 50 --no-pager

# View logs in real-time
sudo journalctl -u geometrixpro -f
```

---

## 🔍 Common Issues & Fixes

### Issue 1: Flask Service Not Found
```bash
# Check if service file exists
ls -la /etc/systemd/system/geometrixpro.service

# If missing, you may need to create it (see below)
```

### Issue 2: Python/App Path Issues
```bash
# Check if app.py exists
ls -la /var/www/geometrixpro/app.py

# Check Python version
python3 --version
which python3
```

### Issue 3: Port Already in Use
```bash
# Find what's using port 5000
sudo lsof -i :5000
# OR
sudo fuser 5000/tcp

# Kill the process if needed
sudo kill -9 <PID>
```

### Issue 4: Permission Issues
```bash
# Check file permissions
ls -la /var/www/geometrixpro/app.py

# Fix permissions if needed
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod 755 /var/www/geometrixpro
sudo chmod 644 /var/www/geometrixpro/app.py
```

---

## 🚀 Quick Fix (One Command)

Run this in PowerShell:
```powershell
ssh root@46.101.81.65 "sudo systemctl start geometrixpro && sudo systemctl enable geometrixpro && sudo systemctl status geometrixpro"
```

---

## 📋 Complete Service Restart

If the quick fix doesn't work, do a complete restart:

```bash
# Stop everything
sudo systemctl stop geometrixpro
sudo systemctl stop streamlit-original
sudo systemctl stop streamlit-enhanced

# Wait
sleep 2

# Start Flask
sudo systemctl start geometrixpro
sleep 3

# Check status
sudo systemctl status geometrixpro

# Test
curl http://127.0.0.1:5000

# Reload Nginx
sudo systemctl reload nginx
```

---

## 🔧 If Service File is Missing

If `geometrixpro.service` doesn't exist, create it:

```bash
sudo nano /etc/systemd/system/geometrixpro.service
```

Add this content:
```ini
[Unit]
Description=DANALYTICA Flask Application
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/python3 /var/www/geometrixpro/app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl start geometrixpro
sudo systemctl enable geometrixpro
```

---

## ✅ Verification

After fixing, verify:

1. **Service is running:**
   ```bash
   sudo systemctl status geometrixpro
   ```
   Should show: `Active: active (running)`

2. **Port 5000 is listening:**
   ```bash
   sudo netstat -tlnp | grep 5000
   ```
   Should show: `0.0.0.0:5000` or `127.0.0.1:5000`

3. **Flask responds:**
   ```bash
   curl http://127.0.0.1:5000
   ```
   Should return HTML (not error)

4. **Website works:**
   - Visit: `https://localhost:5000`
   - Should see login page (not 502 error)

---

## 🐛 Still Getting 502?

Check Nginx error logs:
```bash
sudo tail -f /var/log/nginx/error.log
```

Check Nginx config:
```bash
sudo nginx -t
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 5 "proxy_pass"
```

Should show: `proxy_pass http://127.0.0.1:5000;`

---

**After running these steps, the 502 error should be fixed!** 🎉

