# 🚀 Complete Streamlit Tool Setup Guide

## 📋 Overview
This guide will help you set up the Streamlit tool to work alongside your Flask app on your server.

---

## 🎯 **Step 1: Upload Fixed Files**

### On Your LOCAL Computer:

```bash
# Navigate to project directory
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

# Upload fixed app.py
scp app.py root@46.101.81.65:/var/www/geometrixpro/

# Upload Nginx config
scp nginx_geometrixpro_complete.conf root@46.101.81.65:/tmp/
```

---

## 🔧 **Step 2: Configure Nginx on Server**

### Connect to Server:
```bash
ssh root@46.101.81.65
```

### Backup Current Config:
```bash
cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup
```

### Replace with New Config:
```bash
# Copy the new config
cp /tmp/nginx_geometrixpro_complete.conf /etc/nginx/sites-available/geometrixpro

# Test Nginx configuration
nginx -t
```

### If Test Passes:
```bash
# Reload Nginx
systemctl reload nginx
```

### If Test Fails:
```bash
# Restore backup
cp /etc/nginx/sites-available/geometrixpro.backup /etc/nginx/sites-available/geometrixpro

# Check error
nginx -t
```

---

## 🌐 **Step 3: Add DNS Record (Namecheap)**

### Login to Namecheap → Manage Domain → Advanced DNS

Add this new record:

| Type     | Host  | Value         | TTL       |
|----------|-------|---------------|-----------|
| A Record | tool  | 46.101.81.65  | Automatic |

**Result:** `localhost:8501` → `46.101.81.65`

### Wait 5-10 minutes for DNS propagation

---

## 🔒 **Step 4: Install SSL Certificate**

### After DNS propagates, run:

```bash
# Install SSL for Streamlit subdomain
certbot --nginx -d localhost:8501

# Follow prompts:
# - Enter your email
# - Agree to terms
# - Choose: Redirect HTTP to HTTPS (option 2)
```

### Test SSL:
```bash
curl -I https://localhost:8501
```

---

## 🔄 **Step 5: Restart All Services**

```bash
# Restart Flask app
systemctl restart geometrixpro

# Check Flask status
systemctl status geometrixpro

# Reload Nginx
systemctl reload nginx

# Check Nginx status
systemctl status nginx
```

---

## 🧪 **Step 6: Test the Setup**

### Test 1: Flask App
```bash
curl -I https://localhost:5000
```
**Expected:** `200 OK`

### Test 2: Streamlit Port
```bash
curl -I http://localhost:8501
```
**Expected:** Connection or `404` (it's not running yet - that's OK)

### Test 3: DNS Resolution
```bash
nslookup localhost:8501
```
**Expected:** `46.101.81.65`

---

## 🎉 **Step 7: Launch Tool from Website**

1. **Login** to your website: `https://localhost:5000`
   - Username: `admin`
   - Password: use the existing account password, or reset it if needed

2. **Click "Launch Tool"** button in dashboard

3. **You should be redirected to**: `https://localhost:8501`

4. **Streamlit app should load!**

---

## 🐛 **Troubleshooting**

### Problem: "Port 8501 in use"

**Solution:**
```bash
# Kill any process on port 8501
fuser -k 8501/tcp

# Kill all Streamlit processes
pkill -9 -f "streamlit run"

# Wait 10 seconds, then try launching again
```

### Problem: "502 Bad Gateway" on localhost:8501

**Solution:**
```bash
# Check if Streamlit is running
ps aux | grep streamlit

# If not running, try launching from Flask dashboard
# Or manually start it:
cd /var/www/geometrixpro
source venv/bin/activate
streamlit run Geometallurgy101.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
```

### Problem: SSL Certificate Error

**Solution:**
```bash
# Check certificates
certbot certificates

# Renew if needed
certbot renew

# Reload Nginx
systemctl reload nginx
```

### Problem: DNS not resolving

**Solution:**
- Wait 10-15 minutes for DNS propagation
- Check Namecheap DNS settings
- Use online DNS checker: https://dnschecker.org

---

## 📊 **Architecture Overview**

```
User Browser
    ↓
Nginx (Port 80/443)
    ↓
    ├─→ localhost:5000 → Flask (Port 5000)
    └─→ localhost:8501 → Streamlit (Port 8501)
```

---

## 🔑 **Key Files & Locations**

| File | Location |
|------|----------|
| Flask App | `/var/www/geometrixpro/app.py` |
| Streamlit App | `/var/www/geometrixpro/Geometallurgy101.py` |
| Nginx Config | `/etc/nginx/sites-available/geometrixpro` |
| SSL Certs | `/etc/letsencrypt/live/` |
| Flask Service | `/etc/systemd/system/geometrixpro.service` |

---

## 📝 **Useful Commands**

```bash
# Check Flask logs
journalctl -u geometrixpro -f

# Check Nginx logs
tail -f /var/log/nginx/error.log
tail -f /var/log/nginx/access.log

# Restart Flask
systemctl restart geometrixpro

# Reload Nginx
systemctl reload nginx

# Kill Streamlit
pkill -9 -f "streamlit run"
fuser -k 8501/tcp

# Check what's running on port 8501
lsof -i :8501
```

---

## ✅ **Success Checklist**

- [ ] Fixed app.py uploaded to server
- [ ] Nginx config updated and tested
- [ ] DNS record added (localhost:8501)
- [ ] SSL certificate installed
- [ ] Flask app restarted
- [ ] Can login to Flask app
- [ ] Can launch Streamlit tool
- [ ] Streamlit opens at localhost:8501

---

## 🎓 **Next Steps**

After setup is complete:

1. **Customize Streamlit app** with your branding
2. **Add authentication** to Streamlit (optional)
3. **Monitor performance** and resource usage
4. **Set up automatic backups**
5. **Configure auto-restart** for Streamlit if it crashes

---

## 📞 **Need Help?**

Check these in order:
1. Flask logs: `journalctl -u geometrixpro -f`
2. Nginx logs: `tail -f /var/log/nginx/error.log`
3. Streamlit process: `ps aux | grep streamlit`
4. Port status: `lsof -i :8501`

---

**Good luck! 🚀**

