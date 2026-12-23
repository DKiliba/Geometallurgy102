# 🔋 DANALYTICA - Manual Deployment Guide
## Step-by-Step Instructions for Server: 46.101.81.65

Follow these steps **in order**. Copy and paste each command exactly as shown.

---

## ⚠️ **BEFORE YOU START - Prerequisites**

### **Check DNS Configuration:**

1. Make sure this DNS record exists:
   ```
   Type: A
   Host: enhanced
   Value: 46.101.81.65
   TTL: Automatic
   ```

2. Verify DNS is working (from your PC):
   ```bash
   nslookup enhanced.localhost
   ```
   Should return: `46.101.81.65` ✅

3. If DNS not configured yet:
   - Go to your domain registrar (Namecheap, Cloudflare, etc.)
   - Add the A record above
   - Wait 5-10 minutes for propagation

---

## 📤 **STEP 1: Upload Files to Server**

### **Open PowerShell on your Windows PC:**

Press `Win + X` → Select "Windows PowerShell" or "Terminal"

### **Navigate to project directory:**

```powershell
cd C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101
```

### **Upload files one by one:**

Copy and paste each command (press Enter after each):

```powershell
# Upload main Streamlit file
scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/
```

Wait for it to complete, then:

```powershell
# Upload Flask app
scp app.py root@46.101.81.65:/var/www/geometrixpro/
```

```powershell
# Upload config
scp config.py root@46.101.81.65:/var/www/geometrixpro/
```

```powershell
# Upload dashboard template
scp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
```

```powershell
# Upload Nginx configuration
scp nginx_production_complete.conf root@46.101.81.65:/tmp/
```

```powershell
# Upload Streamlit config
scp .streamlit\config_production.toml root@46.101.81.65:/var/www/geometrixpro/.streamlit/config.toml
```

```powershell
# Upload deployment script
scp deploy_production.sh root@46.101.81.65:/tmp/
```

### **Verify all uploads completed:**

You should see "100%" for each file. If any failed, run that command again.

✅ **Step 1 Complete!** All files uploaded to server.

---

## 🔌 **STEP 2: Connect to Server**

```powershell
ssh root@46.101.81.65
```

**Enter your password when prompted.**

You should now see a command prompt like:
```
root@geometrixpro:~#
```

✅ **Step 2 Complete!** Connected to server.

---

## 📁 **STEP 3: Navigate to Project Directory**

```bash
cd /var/www/geometrixpro
```

Verify you're in the right place:

```bash
pwd
```

Should output: `/var/www/geometrixpro`

List files to verify uploads:

```bash
ls -lh
```

You should see:
- `Geometallurgy101_enhanced.py`
- `app.py`
- `config.py`
- And other files

✅ **Step 3 Complete!** In project directory.

---

## 💾 **STEP 4: Create Backup**

**Important!** Always backup before making changes:

```bash
# Create backup directory
BACKUP_DIR="backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR
```

```bash
# Backup existing files
cp Geometallurgy101_enhanced.py $BACKUP_DIR/ 2>/dev/null || echo "No existing file"
cp app.py $BACKUP_DIR/ 2>/dev/null || true
cp config.py $BACKUP_DIR/ 2>/dev/null || true
cp templates/dashboard.html $BACKUP_DIR/ 2>/dev/null || true
```

```bash
# List backups to verify
ls -lh $BACKUP_DIR/
```

✅ **Step 4 Complete!** Backup created.

---

## ✅ **STEP 5: Verify Python Syntax**

Make sure the Streamlit file has no errors:

```bash
python3 -m py_compile Geometallurgy101_enhanced.py
```

If successful, you'll see no output (which is good!).

If there's an error, it will show here. **STOP and fix the error before continuing.**

```bash
echo "Syntax check: $?"
```

Should output: `Syntax check: 0` ✅

✅ **Step 5 Complete!** No syntax errors.

---

## ⚙️ **STEP 6: Update Nginx Configuration**

Copy the new Nginx config:

```bash
sudo cp /tmp/nginx_production_complete.conf /etc/nginx/sites-available/geometrixpro
```

Test the configuration:

```bash
sudo nginx -t
```

Should output:
```
nginx: the configuration file /etc/nginx/conf.d/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/conf.d/nginx.conf test is successful
```

✅ If test passes, continue. ❌ If test fails, **STOP** and check the error message.

Enable the site:

```bash
sudo ln -sf /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
```

✅ **Step 6 Complete!** Nginx configured.

---

## 🔧 **STEP 7: Create Systemd Services**

### **Service 1: Original Tool (Port 8501)**

```bash
sudo tee /etc/systemd/system/streamlit-original.service > /dev/null <<'EOF'
[Unit]
Description=DANALYTICA - Original Tool (Port 8501)
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/streamlit run Geometallurgy101_enhanced.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

Press Enter. Should output nothing (which is good).

### **Service 2: Enhanced Tool (Port 8502) - NEW!**

```bash
sudo tee /etc/systemd/system/streamlit-enhanced.service > /dev/null <<'EOF'
[Unit]
Description=DANALYTICA - Enhanced Tool (Port 8502)
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/streamlit run Geometallurgy101_enhanced.py --server.port 8502 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

### **Service 3: Flask App**

```bash
sudo tee /etc/systemd/system/geometrixpro.service > /dev/null <<'EOF'
[Unit]
Description=DANALYTICA Flask Application
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
Environment="FLASK_ENV=production"
ExecStart=/usr/local/bin/gunicorn --workers 4 --bind 127.0.0.1:5000 app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

✅ **Step 7 Complete!** All services created.

---

## 🔐 **STEP 8: Set Permissions**

Make sure files have correct ownership:

```bash
sudo chown -R www-data:www-data /var/www/geometrixpro
```

```bash
sudo chmod -R 755 /var/www/geometrixpro
```

✅ **Step 8 Complete!** Permissions set.

---

## 🚀 **STEP 9: Enable and Start Services**

Reload systemd to recognize new services:

```bash
sudo systemctl daemon-reload
```

Enable services (start on boot):

```bash
sudo systemctl enable streamlit-original
sudo systemctl enable streamlit-enhanced
sudo systemctl enable geometrixpro
sudo systemctl enable nginx
```

Should see "Created symlink..." messages for each.

Stop any old services first:

```bash
sudo systemctl stop streamlit-original 2>/dev/null || true
sudo systemctl stop streamlit-enhanced 2>/dev/null || true
sudo systemctl stop geometrixpro 2>/dev/null || true
```

Wait a moment:

```bash
sleep 3
```

Start all services:

```bash
sudo systemctl start streamlit-original
```

```bash
sudo systemctl start streamlit-enhanced
```

```bash
sudo systemctl start geometrixpro
```

```bash
sudo systemctl reload nginx
```

✅ **Step 9 Complete!** All services started.

---

## ✅ **STEP 10: Verify Services Are Running**

Check each service status:

### **Check Original Tool:**

```bash
sudo systemctl status streamlit-original --no-pager
```

Look for: **`Active: active (running)`** in green ✅

Press `q` to exit if needed.

### **Check Enhanced Tool:**

```bash
sudo systemctl status streamlit-enhanced --no-pager
```

Look for: **`Active: active (running)`** in green ✅

### **Check Flask App:**

```bash
sudo systemctl status geometrixpro --no-pager
```

Look for: **`Active: active (running)`** in green ✅

### **Check Nginx:**

```bash
sudo systemctl status nginx --no-pager
```

Look for: **`Active: active (running)`** in green ✅

**If any service shows "failed" or "inactive":**

View the error log:
```bash
sudo journalctl -u streamlit-enhanced -n 50
```

✅ **Step 10 Complete!** All services running.

---

## 🧪 **STEP 11: Test Local Connectivity**

Test each service on localhost (still on the server):

```bash
curl -I http://localhost:5000
```

Should see: `HTTP/1.1 200 OK` or `HTTP/1.1 302 FOUND` ✅

```bash
curl -I http://localhost:8501
```

Should see: `HTTP/1.1 200 OK` ✅

```bash
curl -I http://localhost:8502
```

Should see: `HTTP/1.1 200 OK` ✅

If you see "Connection refused", the service isn't running yet. Wait 10 seconds and try again.

✅ **Step 11 Complete!** Services responding locally.

---

## 🔐 **STEP 12: Get SSL Certificate (First Time Only)**

Check if certificate already exists:

```bash
sudo certbot certificates | grep enhanced
```

**If you see "enhanced.localhost" → SKIP to Step 13**

**If NOT found, obtain certificate:**

```bash
sudo certbot --nginx -d enhanced.localhost
```

Follow the prompts:

1. **Enter email address:** `admin@localhost`
2. **Agree to terms of service:** `Y`
3. **Share email with EFF (optional):** `Y` or `N` (your choice)
4. **Redirect HTTP to HTTPS:** Select `2` (Yes)

Should see: "Successfully received certificate"

Verify all certificates:

```bash
sudo certbot certificates
```

Should see:
- localhost ✅
- localhost:5000 ✅
- localhost:8501 ✅
- enhanced.localhost ✅ (NEW!)

✅ **Step 12 Complete!** SSL certificate obtained.

---

## 🌐 **STEP 13: Test Production URLs**

**Now test from YOUR BROWSER (not on server):**

Open your web browser and visit:

### **Test 1: Main Dashboard**
```
https://localhost:5000
```

Should see: Login page or dashboard ✅

### **Test 2: Original Tool**
```
https://localhost:8501
```

Should see: Streamlit app loading ✅

### **Test 3: Enhanced Tool (NEW!)**
```
https://enhanced.localhost
```

Should see: Streamlit app loading ✅

**Check for:**
- ✅ HTTPS (padlock icon in browser)
- ✅ No port numbers in URL
- ✅ Page loads without errors
- ✅ No "insecure" warnings

✅ **Step 13 Complete!** All URLs working!

---

## 📱 **STEP 14: Test Mobile Responsiveness**

### **Test on your phone:**

1. Open browser on your phone
2. Visit: `https://enhanced.localhost`
3. Check:
   - ✅ Page fits screen (no horizontal scrolling)
   - ✅ Touch interactions work smoothly
   - ✅ Buttons are easy to tap
   - ✅ Charts display correctly

✅ **Step 14 Complete!** Mobile version working!

---

## 📊 **STEP 15: Test Full Functionality**

### **Login Test:**

1. Go to: `https://localhost:5000`
2. Login with your credentials
3. Verify dashboard loads ✅

### **Tool Launch Test:**

1. Click "Launch Enhanced Tool" button
2. Should redirect to: `https://enhanced.localhost`
3. Verify tool loads ✅

### **File Upload Test:**

1. In enhanced tool, upload a small CSV file
2. Verify upload completes ✅
3. Verify data displays ✅

✅ **Step 15 Complete!** Everything works!

---

## 📋 **STEP 16: Monitor Logs (Optional)**

View real-time logs to ensure everything is running smoothly:

### **Enhanced Tool Logs:**

```bash
sudo journalctl -u streamlit-enhanced -f
```

Press `Ctrl + C` to stop viewing logs.

### **Flask App Logs:**

```bash
sudo journalctl -u geometrixpro -f
```

Press `Ctrl + C` to stop.

### **Nginx Logs:**

```bash
sudo tail -f /var/log/nginx/error.log
```

Press `Ctrl + C` to stop.

**Look for errors.** If you see errors, investigate and fix.

✅ **Step 16 Complete!** Logs checked.

---

## 🎉 **DEPLOYMENT COMPLETE!**

### **✅ Your Production URLs:**

```
Main Dashboard:  https://localhost:5000
Original Tool:   https://localhost:8501
Enhanced Tool:   https://enhanced.localhost  ⚡
```

### **✅ What Was Deployed:**

- Flask application (Port 5000)
- Original Streamlit tool (Port 8501)
- Enhanced Streamlit tool (Port 8502) ⚡ NEW!
- Nginx reverse proxy with domain routing
- SSL certificates (HTTPS)
- Systemd services (auto-restart)

### **✅ Key Features:**

- No port numbers in URLs (professional!)
- Mobile-responsive design
- Time-based analytics
- 200MB file uploads
- HTTPS security
- Auto-restart on failure

---

## 🔄 **FUTURE UPDATES**

When you want to update code later:

1. **Upload new files:**
   ```powershell
   scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/
   ```

2. **SSH into server:**
   ```bash
   ssh root@46.101.81.65
   ```

3. **Restart services:**
   ```bash
   sudo systemctl restart streamlit-enhanced geometrixpro
   ```

4. **Test URLs in browser**

---

## 🚨 **TROUBLESHOOTING**

### **Problem: Service won't start**

```bash
# View detailed error logs
sudo journalctl -u streamlit-enhanced -n 50 --no-pager

# Check if port is already in use
sudo lsof -i :8502

# Kill process on port if needed
sudo fuser -k 8502/tcp

# Restart service
sudo systemctl restart streamlit-enhanced
```

### **Problem: URL returns 502 Bad Gateway**

```bash
# Check if service is running
sudo systemctl status streamlit-enhanced

# Restart all services
sudo systemctl restart streamlit-original streamlit-enhanced geometrixpro nginx
```

### **Problem: SSL certificate not working**

```bash
# Check certificates
sudo certbot certificates

# Renew if needed
sudo certbot renew

# Reload Nginx
sudo systemctl reload nginx
```

### **Problem: Need to rollback**

```bash
cd /var/www/geometrixpro

# List backups
ls -d backup_*/

# Restore (replace TIMESTAMP with actual)
BACKUP_DIR="backup_TIMESTAMP"
cp $BACKUP_DIR/* .

# Restart services
sudo systemctl restart streamlit-original streamlit-enhanced geometrixpro
```

---

## 📞 **GET HELP**

If you're stuck:

1. **Check service logs:**
   ```bash
   sudo journalctl -u streamlit-enhanced -n 100
   ```

2. **Check Nginx logs:**
   ```bash
   sudo tail -100 /var/log/nginx/error.log
   ```

3. **Contact support:**
   - 📧 Email: admin@localhost
   - 📱 Phone: +27731464259

---

## 📊 **USEFUL COMMANDS**

### **Service Management:**

```bash
# Check status
sudo systemctl status streamlit-enhanced

# Start service
sudo systemctl start streamlit-enhanced

# Stop service
sudo systemctl stop streamlit-enhanced

# Restart service
sudo systemctl restart streamlit-enhanced

# View logs
sudo journalctl -u streamlit-enhanced -f
```

### **Nginx:**

```bash
# Test config
sudo nginx -t

# Reload (no downtime)
sudo systemctl reload nginx

# Restart
sudo systemctl restart nginx

# View error log
sudo tail -f /var/log/nginx/error.log
```

### **Server Info:**

```bash
# Check disk space
df -h

# Check memory
free -h

# Check running processes
ps aux | grep streamlit

# Check open ports
sudo netstat -tulpn | grep LISTEN
```

---

## 🎊 **CONGRATULATIONS!**

You've successfully deployed DANALYTICA to production!

Your website is now live with:
- ✅ Professional domain routing
- ✅ Mobile-responsive design
- ✅ HTTPS security
- ✅ Two analytics tools
- ✅ Enterprise features

**Your site is ready to beat the competition!** 🚀

---

**Deployment Date:** _______________  
**Server IP:** 46.101.81.65  
**Status:** ✅ PRODUCTION LIVE  
**Deployed By:** _______________

