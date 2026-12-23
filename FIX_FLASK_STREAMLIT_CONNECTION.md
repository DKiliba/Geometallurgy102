# 🔧 Fix: Flask Login Page Not Showing (Streamlit Showing Instead)

## Problem
You're seeing Streamlit directly instead of the Flask login page. The Flask app should be the entry point.

## Root Cause
- Flask service (`geometrixpro`) might not be running
- Wrong URL being accessed
- Services not started in correct order

---

## ✅ Solution: Check and Fix Services

### Step 1: Connect to Your Server
```powershell
ssh root@46.101.81.65
```

### Step 2: Check Service Status
Run these commands to see what's running:

```bash
# Check Flask service
sudo systemctl status geometrixpro

# Check Streamlit services
sudo systemctl status streamlit-original
sudo systemctl status streamlit-enhanced

# Check Nginx
sudo systemctl status nginx
```

### Step 3: Check Which Ports Are Active
```bash
# See what's listening on ports 5000 (Flask) and 8501 (Streamlit)
sudo netstat -tlnp | grep -E ':(5000|8501|8502)'
# OR
sudo ss -tlnp | grep -E ':(5000|8501|8502)'
```

### Step 4: Start Flask Service (If Not Running)
```bash
# Start Flask app
sudo systemctl start geometrixpro

# Enable it to start on boot
sudo systemctl enable geometrixpro

# Check status again
sudo systemctl status geometrixpro
```

### Step 5: Check Nginx Configuration
```bash
# View current Nginx config
sudo cat /etc/nginx/sites-available/geometrixpro

# Test Nginx config
sudo nginx -t

# Reload Nginx if config is OK
sudo systemctl reload nginx
```

### Step 6: Verify Flask App is Running on Port 5000
```bash
# Test Flask directly
curl http://127.0.0.1:5000

# Should return HTML (login page), not error
```

---

## 🌐 URL Configuration

**Correct URLs:**
- **Flask Login/Dashboard:** `https://localhost:5000` or `http://46.101.81.65`
- **Streamlit Tool:** `https://localhost:8501` (only after launching from dashboard)

**If you're seeing Streamlit directly:**
- You might be accessing `localhost:8501` instead of `localhost:5000`
- Or Flask service is not running

---

## 🔄 Complete Service Restart (Recommended)

Run this complete restart sequence:

```bash
# Stop all services
sudo systemctl stop geometrixpro
sudo systemctl stop streamlit-original
sudo systemctl stop streamlit-enhanced
sudo systemctl stop nginx

# Wait 2 seconds
sleep 2

# Start Flask first (main app)
sudo systemctl start geometrixpro
sleep 2

# Start Nginx (web server)
sudo systemctl start nginx
sleep 2

# Streamlit services will start when user clicks "Launch Tool" from dashboard
# Don't start them manually - Flask launches them on demand

# Check all statuses
sudo systemctl status geometrixpro
sudo systemctl status nginx
```

---

## 📋 Expected Flow

1. **User visits:** `https://localhost:5000` or `http://46.101.81.65`
2. **Nginx routes to:** Flask app on port 5000
3. **Flask shows:** Login page (`/login` route)
4. **After login:** Dashboard (`/dashboard` route)
5. **User clicks:** "Launch Tool" button
6. **Flask launches:** Streamlit on port 8501
7. **User redirected to:** `https://localhost:8501` (Streamlit)

---

## 🐛 Troubleshooting

### Issue: Flask service won't start
```bash
# Check logs
sudo journalctl -u geometrixpro -n 50

# Check if app.py exists
ls -la /var/www/geometrixpro/app.py

# Check Python path
which python3
```

### Issue: Port 5000 already in use
```bash
# Find what's using port 5000
sudo lsof -i :5000
# OR
sudo fuser 5000/tcp

# Kill the process if needed
sudo kill -9 <PID>
```

### Issue: Nginx shows wrong page
```bash
# Check Nginx error logs
sudo tail -f /var/log/nginx/error.log

# Check Nginx access logs
sudo tail -f /var/log/nginx/access.log

# Verify proxy_pass in config
sudo grep -A 5 "location /" /etc/nginx/sites-available/geometrixpro
```

---

## ✅ Verification Checklist

After fixing, verify:

- [ ] Flask service is running: `sudo systemctl status geometrixpro`
- [ ] Port 5000 is listening: `sudo netstat -tlnp | grep 5000`
- [ ] Visiting `http://46.101.81.65` shows Flask login page
- [ ] Nginx is running: `sudo systemctl status nginx`
- [ ] Nginx config is valid: `sudo nginx -t`
- [ ] No errors in logs: `sudo journalctl -u geometrixpro -n 20`

---

## 🚀 Quick Fix Command (Copy-Paste)

Run this complete fix:

```bash
ssh root@46.101.81.65 "sudo systemctl stop streamlit-original streamlit-enhanced; sudo systemctl restart geometrixpro; sudo systemctl restart nginx; sudo systemctl status geometrixpro"
```

---

**After running these steps, your Flask login page should appear first!** 🎉

