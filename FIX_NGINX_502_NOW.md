# 🔧 Fix 502 Bad Gateway - Nginx Configuration Issue

## Problem Identified
- ✅ Flask is running on port 5000
- ⚠️ Nginx has conflicting server name warnings
- ❌ Need to check what `localhost:5000` is routing to

---

## ✅ Step-by-Step Fix

### Step 1: Check Current Nginx Config
```powershell
ssh root@46.101.81.65
```

Then run:
```bash
# See what localhost:5000 routes to
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 20 "server_name localhost:5000"
```

**Look for:** `proxy_pass http://127.0.0.1:XXXX;`

### Step 2: Check for Duplicate Configs
```bash
# Check if there are multiple config files
ls -la /etc/nginx/sites-enabled/

# Check for duplicates
sudo grep -n "server_name localhost:5000" /etc/nginx/sites-available/*
```

### Step 3: Fix the Configuration

**Option A: If proxy_pass is wrong (shows 8501 instead of 5000):**

```bash
sudo nano /etc/nginx/sites-available/geometrixpro
```

Find the section for `localhost:5000` and change:
```nginx
location / {
    proxy_pass http://127.0.0.1:5000;  # ← Must be 5000, not 8501!
    ...
}
```

**Option B: If there are duplicate server blocks:**

Remove duplicates or disable conflicting configs:
```bash
# List enabled sites
ls -la /etc/nginx/sites-enabled/

# Disable duplicates (if any)
sudo rm /etc/nginx/sites-enabled/geometrixpro.duplicate
```

### Step 4: Test and Reload
```bash
# Test config
sudo nginx -t

# If OK, reload
sudo systemctl reload nginx

# Or restart
sudo systemctl restart nginx
```

### Step 5: Verify
```bash
# Test Flask directly
curl http://127.0.0.1:5000

# Check Nginx error log
sudo tail -5 /var/log/nginx/error.log
```

---

## 🚀 Quick Fix Script

Run this complete fix:

```bash
ssh root@46.101.81.65

# Backup config
sudo cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup

# Check current routing
echo "=== Current proxy_pass for localhost:5000 ==="
sudo grep -A 10 "server_name localhost:5000" /etc/nginx/sites-available/geometrixpro | grep proxy_pass

# Fix if needed (change 8501 to 5000)
sudo sed -i 's|proxy_pass http://127.0.0.1:8501;|proxy_pass http://127.0.0.1:5000;|g' /etc/nginx/sites-available/geometrixpro

# But ONLY in the localhost:5000 section!
# Better to edit manually with nano

# Test and reload
sudo nginx -t
sudo systemctl reload nginx

# Verify
curl http://127.0.0.1:5000 | head -5
```

---

## 🔍 What to Check

1. **What port is localhost:5000 routing to?**
   - Should be: `5000` (Flask)
   - If it's: `8501` or `8502` → That's the problem!

2. **Are there duplicate server blocks?**
   - Check: `/etc/nginx/sites-enabled/`
   - Remove duplicates

3. **Is Nginx reading the right config?**
   - Check: `sudo nginx -T | grep "server_name localhost:5000"`

---

## 📋 Expected Configuration

For `localhost:5000`, the config should look like:

```nginx
server {
    listen 443 ssl;
    server_name localhost:5000;
    
    # SSL certificates...
    
    location / {
        proxy_pass http://127.0.0.1:5000;  # ← Flask port
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }
}
```

---

**Run the check command and share what `proxy_pass` shows!** 🔍

