# 🔧 Fix 502 Bad Gateway - Flask is Running!

## Status
✅ **Flask is running** on port 5000  
❌ **Nginx can't connect** to Flask (502 error)

This is an **Nginx configuration issue**.

---

## ✅ Quick Fix Steps

### Step 1: Test Flask Directly
```bash
ssh root@46.101.81.65
curl http://127.0.0.1:5000
```

If this returns HTML, Flask is working. The problem is Nginx.

### Step 2: Check Nginx Configuration
```bash
# Check what localhost:5000 is routing to
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 10 "server_name localhost:5000" | grep -A 5 "location /"
```

**Should show:** `proxy_pass http://127.0.0.1:5000;`

### Step 3: Check Nginx Status
```bash
sudo systemctl status nginx
sudo nginx -t
```

### Step 4: Check Nginx Error Logs
```bash
sudo tail -f /var/log/nginx/error.log
```

### Step 5: Fix Nginx Config (if wrong)

Edit the config:
```bash
sudo nano /etc/nginx/sites-available/geometrixpro
```

Find the section for `localhost:5000` and make sure:
```nginx
location / {
    proxy_pass http://127.0.0.1:5000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_redirect off;
}
```

### Step 6: Test and Reload Nginx
```bash
sudo nginx -t
sudo systemctl reload nginx
```

---

## 🔍 Diagnostic Commands

Run these to diagnose:

```bash
# 1. Test Flask directly
curl http://127.0.0.1:5000

# 2. Check Nginx config
sudo nginx -t

# 3. Check Nginx error logs
sudo tail -20 /var/log/nginx/error.log

# 4. Check proxy_pass setting
sudo grep -A 5 "server_name localhost:5000" /etc/nginx/sites-available/geometrixpro | grep proxy_pass

# 5. Check if Nginx is running
sudo systemctl status nginx
```

---

## 🚀 One-Command Fix

If Nginx config is correct but still not working:

```bash
sudo systemctl restart nginx && sudo systemctl status nginx
```

---

## 📋 Common Issues

### Issue 1: Wrong proxy_pass
**Symptom:** Nginx routing to wrong port  
**Fix:** Change `proxy_pass http://127.0.0.1:8501;` to `proxy_pass http://127.0.0.1:5000;`

### Issue 2: Nginx not running
**Symptom:** Service stopped  
**Fix:** `sudo systemctl start nginx`

### Issue 3: Config syntax error
**Symptom:** `nginx -t` fails  
**Fix:** Fix syntax errors in config file

### Issue 4: SELinux/AppArmor blocking
**Symptom:** Nginx can't connect to Flask  
**Fix:** Check firewall/security settings

---

**Run the diagnostic commands and share the results!** 🔍

