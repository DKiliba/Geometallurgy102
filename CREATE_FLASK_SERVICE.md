# 🔧 Create Flask App Service

**Problem**: Flask app service not created  
**Error**: Unit geometrixpro.service could not be found  
**Solution**: Create systemd service for your Flask app

## 🎯 **Why This Happened:**

### **The Issue:**
- ❌ **Service not created**: systemd service doesn't exist
- ❌ **Flask app not running**: No service to start it
- ❌ **Nginx serving default**: Because Flask app isn't running
- ❌ **Port 5000 empty**: Nothing listening on Flask port

## 🚀 **Fix Steps:**

### **Step 1: Create Systemd Service File**
```bash
nano /etc/systemd/system/geometrixpro.service
```

### **Step 2: Add Service Configuration**
Copy and paste this entire configuration:
```ini
[Unit]
Description=DANALYTICA Flask App
After=network.target

[Service]
User=root
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/var/www/geometrixpro/venv/bin"
ExecStart=/var/www/geometrixpro/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

### **Step 3: Save and Exit**
- **Press**: `Ctrl + X`
- **Press**: `Y`
- **Press**: `Enter`

### **Step 4: Reload Systemd**
```bash
systemctl daemon-reload
```

### **Step 5: Start the Service**
```bash
systemctl start geometrixpro
```

### **Step 6: Enable Auto-Start**
```bash
systemctl enable geometrixpro
```

### **Step 7: Check Status**
```bash
systemctl status geometrixpro
```

### **Expected result:**
- **Status**: active (running)
- **No errors**: Service started successfully

## 🧪 **Test Flask App:**

### **Test locally:**
```bash
curl http://localhost:5000
```

### **Expected result:**
- **HTML content**: From your Flask app
- **No errors**: Should work without issues

### **Test Nginx:**
```bash
curl http://localhost
```

### **Expected result:**
- **Same content**: As Flask app (not default Nginx page)
- **Proxy working**: Nginx forwarding to Flask

## 🔧 **Configure Nginx (If Not Done):**

### **Create Nginx configuration:**
```bash
nano /etc/nginx/sites-available/geometrixpro
```

### **Add this configuration:**
```nginx
server {
    listen 80;
    server_name localhost:5000;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### **Save and exit:**
- **Press**: `Ctrl + X`
- **Press**: `Y`
- **Press**: `Enter`

### **Enable the site:**
```bash
# Create symbolic link
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/

# Remove default site
rm -f /etc/nginx/sites-enabled/default

# Test configuration
nginx -t

# Reload Nginx
systemctl reload nginx
```

## 🎯 **Complete Status Check:**

### **Run this command:**
```bash
echo "=== Flask App Status ==="
systemctl status geometrixpro --no-pager
echo "=== Test Flask App ==="
curl -s http://localhost:5000 | head -5
echo "=== Test Nginx ==="
curl -s http://localhost | head -5
echo "=== Nginx Sites ==="
ls -la /etc/nginx/sites-enabled/
```

## 🆘 **Common Issues & Solutions:**

### **Issue 1: Service Won't Start**
**Symptoms:**
- `systemctl start geometrixpro` fails
- Service status shows failed

**Solutions:**
```bash
# Check logs
journalctl -u geometrixpro -f

# Check if Flask app exists
ls -la /var/www/geometrixpro/

# Check if virtual environment exists
ls -la /var/www/geometrixpro/venv/

# Test Flask app manually
cd /var/www/geometrixpro
source venv/bin/activate
python app.py
```

### **Issue 2: Permission Errors**
**Symptoms:**
- Service fails to start
- Permission denied errors

**Solutions:**
```bash
# Check file permissions
ls -la /var/www/geometrixpro/

# Fix permissions if needed
chmod +x /var/www/geometrixpro/app.py
chown -R root:root /var/www/geometrixpro/
```

### **Issue 3: Python Environment Issues**
**Symptoms:**
- Service fails to start
- Python not found errors

**Solutions:**
```bash
# Check virtual environment
ls -la /var/www/geometrixpro/venv/bin/

# Recreate virtual environment
cd /var/www/geometrixpro
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 🎉 **After Service is Created:**

### **Your Flask app should be:**
- ✅ **Running**: `systemctl status geometrixpro` shows active
- ✅ **Accessible**: `curl http://localhost:5000` returns HTML
- ✅ **Auto-start**: Enabled to start on boot
- ✅ **Reliable**: Auto-restart on failure

### **Your website should be:**
- ✅ **Accessible**: http://46.101.81.65 (shows Flask app)
- ✅ **Fast**: Nginx serving efficiently
- ✅ **Ready for DNS**: Once DNS propagates

## 🚀 **Next Steps After Fix:**

### **1. Test with IP:**
**Visit**: http://46.101.81.65
**Expected**: Your Flask app (not default Nginx page)

### **2. Wait for DNS:**
**Test**: `nslookup localhost:5000`
**Expected**: Returns 46.101.81.65

### **3. Install SSL:**
```bash
certbot --nginx -d localhost:5000
```

### **4. Test domain:**
**Visit**: https://localhost:5000
**Expected**: Your Flask app with HTTPS

## 🎯 **You're Almost There!**

**The issue is missing systemd service - this is easy to fix!**

**Create the service file and start your Flask app!**

**Let me know what you see when you test the Flask app! 🚀**

