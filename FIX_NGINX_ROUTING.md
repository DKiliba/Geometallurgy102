# 🔧 Fix: localhost:5000 Showing Streamlit Instead of Flask

## Problem
`localhost:5000` is showing Streamlit directly instead of Flask login page.

**Root Cause:** Nginx configuration is routing `localhost:5000` to Streamlit (port 8501) instead of Flask (port 5000).

---

## ✅ Solution: Fix Nginx Configuration

### Step 1: Connect to Server
```powershell
ssh root@46.101.81.65
```

### Step 2: Backup Current Config
```bash
# Backup existing config
sudo cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup
```

### Step 3: Check Current Config
```bash
# View current config
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 10 "server_name localhost:5000"
```

### Step 4: Fix the Configuration

Edit the Nginx config:
```bash
sudo nano /etc/nginx/sites-available/geometrixpro
```

**Find the section for `localhost:5000` and make sure it looks like this:**

```nginx
# Main Flask Application
server {
    listen 80;
    server_name localhost:5000;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name localhost:5000;
    
    # SSL Certificate
    ssl_certificate /etc/letsencrypt/live/localhost:5000/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/localhost:5000/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;
    
    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Flask App Proxy - THIS MUST BE PORT 5000!
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Static files
    location /static {
        alias /var/www/geometrixpro/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # Uploads
    location /uploads {
        alias /var/www/geometrixpro/uploads;
        expires 7d;
    }
}
```

**IMPORTANT:** The `proxy_pass` line MUST be `http://127.0.0.1:5000` (Flask), NOT `8501` (Streamlit)!

### Step 5: Test Nginx Configuration
```bash
# Test config for errors
sudo nginx -t
```

If it says "syntax is ok", proceed. If there are errors, fix them.

### Step 6: Reload Nginx
```bash
# Reload Nginx with new config
sudo systemctl reload nginx
```

### Step 7: Ensure Flask is Running
```bash
# Check Flask service
sudo systemctl status geometrixpro

# If not running, start it
sudo systemctl start geometrixpro
sudo systemctl enable geometrixpro
```

### Step 8: Verify Port 5000 is Active
```bash
# Check if Flask is listening on port 5000
sudo netstat -tlnp | grep 5000
# OR
sudo ss -tlnp | grep 5000

# Test Flask directly
curl http://127.0.0.1:5000
```

---

## 🚀 Quick Fix (One Command)

If you want to quickly fix just the proxy_pass line:

```bash
# Fix localhost:5000 to route to Flask (port 5000)
sudo sed -i 's|proxy_pass http://127.0.0.1:8501;|proxy_pass http://127.0.0.1:5000;|g' /etc/nginx/sites-available/geometrixpro

# But ONLY if it's in the localhost:5000 section!
# Better to edit manually to be sure
```

Then:
```bash
sudo nginx -t
sudo systemctl reload nginx
sudo systemctl start geometrixpro
```

---

## ✅ Verification

After fixing:

1. **Check Nginx config:**
   ```bash
   sudo grep -A 5 "server_name localhost:5000" /etc/nginx/sites-available/geometrixpro | grep proxy_pass
   ```
   Should show: `proxy_pass http://127.0.0.1:5000;`

2. **Check Flask is running:**
   ```bash
   sudo systemctl status geometrixpro
   ```

3. **Test locally:**
   ```bash
   curl http://127.0.0.1:5000
   ```
   Should return HTML (login page), not Streamlit.

4. **Visit website:**
   - Go to: `https://localhost:5000`
   - Should see: **Flask login page** (not Streamlit)

---

## 📋 Correct Routing

After fix, routing should be:

- ✅ `localhost:5000` → Flask (port 5000) → Login Page
- ✅ `localhost:8501` → Streamlit (port 8501) → Tool (only after launch)

---

## 🐛 If Still Not Working

### Check Nginx Error Logs
```bash
sudo tail -f /var/log/nginx/error.log
```

### Check Nginx Access Logs
```bash
sudo tail -f /var/log/nginx/access.log
```

### Verify Flask is Actually Running
```bash
# Check process
ps aux | grep "python.*app.py"

# Check port
sudo lsof -i :5000
```

### Restore Backup if Needed
```bash
sudo cp /etc/nginx/sites-available/geometrixpro.backup /etc/nginx/sites-available/geometrixpro
sudo nginx -t
sudo systemctl reload nginx
```

---

**After these steps, `localhost:5000` should show Flask login page!** 🎉

