# 🔧 Fix Nginx Conflict - Multiple Configs for localhost:5000

## Problem Found
You have **multiple Nginx configs** defining `localhost:5000`:
- ✅ `/etc/nginx/sites-available/geometrixpro` (enabled) - Should route to Flask
- ❌ `/etc/nginx/sites-available/streamlit-subdomains` (enabled) - Probably routing to Streamlit!
- ❌ `/etc/nginx/sites-available/geo` (not enabled, but exists)

**The conflict is causing Nginx to route to the wrong service!**

---

## ✅ Solution: Check and Fix

### Step 1: Check What streamlit-subdomains is Routing To
```bash
sudo cat /etc/nginx/sites-available/streamlit-subdomains | grep -A 15 "server_name localhost:5000"
```

**If it shows `proxy_pass http://127.0.0.1:8501` or `8502` → That's the problem!**

### Step 2: Check What geometrixpro is Routing To
```bash
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 15 "server_name localhost:5000"
```

**Should show:** `proxy_pass http://127.0.0.1:5000;`

### Step 3: Fix the Conflict

**Option A: Disable streamlit-subdomains (Recommended)**

```bash
# Disable the conflicting config
sudo rm /etc/nginx/sites-enabled/streamlit-subdomains

# Test Nginx config
sudo nginx -t

# Reload Nginx
sudo systemctl reload nginx
```

**Option B: Remove localhost:5000 from streamlit-subdomains**

```bash
# Edit the file
sudo nano /etc/nginx/sites-available/streamlit-subdomains
```

Find and **comment out or remove** the sections with `server_name localhost:5000;`

Then:
```bash
sudo nginx -t
sudo systemctl reload nginx
```

### Step 4: Verify Only One Config Handles localhost:5000
```bash
# Check enabled configs
ls -la /etc/nginx/sites-enabled/

# Verify only geometrixpro handles localhost:5000
sudo grep "server_name localhost:5000" /etc/nginx/sites-enabled/*
```

**Should only show:** `/etc/nginx/sites-enabled/geometrixpro`

### Step 5: Verify Routing is Correct
```bash
# Check what port localhost:5000 routes to
sudo grep -A 10 "server_name localhost:5000" /etc/nginx/sites-available/geometrixpro | grep proxy_pass
```

**Must show:** `proxy_pass http://127.0.0.1:5000;`

### Step 6: Test
```bash
# Test Flask
curl http://127.0.0.1:5000 | head -5

# Reload Nginx
sudo systemctl reload nginx

# Check error log
sudo tail -5 /var/log/nginx/error.log
```

---

## 🚀 Quick Fix (One Command)

Run this to disable the conflicting config:

```bash
sudo rm /etc/nginx/sites-enabled/streamlit-subdomains && sudo nginx -t && sudo systemctl reload nginx && echo "Conflict fixed! Check: sudo grep 'server_name localhost:5000' /etc/nginx/sites-enabled/*"
```

---

## 📋 Verification Checklist

After fixing:
- [ ] Only `geometrixpro` config is enabled for `localhost:5000`
- [ ] `streamlit-subdomains` is disabled (or doesn't have `localhost:5000`)
- [ ] `localhost:5000` routes to port `5000` (Flask)
- [ ] `nginx -t` shows no warnings
- [ ] Website shows Flask login page (not 502)

---

**Run the check commands and disable the conflicting config!** 🔧

