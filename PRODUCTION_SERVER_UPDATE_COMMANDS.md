# Production Server Update Commands - File Upload Size Fix

## Your Server Details
- **Server IP**: 46.101.81.65
- **Website**: http://localhost:5000
- **SSH Access**: root@46.101.81.65

---

## 🔴 CRITICAL: Run These Commands on Your Production Server

### Step 1: Connect to Your Server
```bash
ssh root@46.101.81.65
```

### Step 2: Navigate to Your Project Directory
```bash
cd /var/www/geometrixpro
# OR if your project is in a different location:
# cd /root/Geometallurgy101
# OR
# cd /home/geometrixpro/Geometallurgy101
```

### Step 3: Create Streamlit Configuration Directory
```bash
mkdir -p .streamlit
```

### Step 4: Create Streamlit Config File
```bash
cat > .streamlit/config.toml << 'EOF'
# Streamlit Configuration File
# This file configures the Streamlit server for DANALYTICA

[server]
# Maximum upload size in MB (default is 200MB)
# Set to 200 to allow files up to 200MB
maxUploadSize = 200

# Maximum message size in MB (for WebSocket communication)
maxMessageSize = 200

# Port for the Streamlit server
port = 8501

# Enable CORS (Cross-Origin Resource Sharing)
enableCORS = false

# Run in headless mode (no browser auto-opens)
headless = true

# Address to bind to (0.0.0.0 allows external connections)
address = "0.0.0.0"

[browser]
# Don't automatically open browser when starting
gatherUsageStats = false
serverAddress = "localhost"
serverPort = 8501

[theme]
# Theme settings (can be customized)
primaryColor = "#FF4B4B"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#262730"
textColor = "#FAFAFA"
font = "sans serif"

[runner]
# Faster re-run times
fastReruns = true

# Prevent automatic script reruns on file changes
magicEnabled = true
EOF
```

### Step 5: Update app.py with New Streamlit Launch Parameters
```bash
# Backup your current app.py first
cp app.py app.py.backup.$(date +%Y%m%d_%H%M%S)

# Find the line number where Streamlit is launched
grep -n "streamlit.*run.*--server.port" app.py
```

**Now edit app.py manually using nano or vim:**
```bash
nano app.py
```

**Find this section (around line 887-896):**
```python
process = subprocess.Popen(
    [python_path, "-m", "streamlit", "run", streamlit_file, 
     "--server.port", "8501", 
     "--server.headless", "true",
     "--server.address", "0.0.0.0"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=app_dir
)
```

**Replace it with:**
```python
process = subprocess.Popen(
    [python_path, "-m", "streamlit", "run", streamlit_file, 
     "--server.port", "8501", 
     "--server.headless", "true",
     "--server.address", "0.0.0.0",
     "--server.maxUploadSize", "200",
     "--server.maxMessageSize", "200"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=app_dir
)
```

**Save and exit** (Ctrl+O, Enter, Ctrl+X for nano)

### Step 6: Update Nginx Configuration
```bash
# Backup current Nginx config
cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup.$(date +%Y%m%d_%H%M%S)

# Edit Nginx configuration
nano /etc/nginx/sites-available/geometrixpro
```

**Add this line in BOTH server blocks** (after the security headers, before the location blocks):
```nginx
# File Upload Size Limit (set to 200MB to match Streamlit)
client_max_body_size 200M;
```

**Example placement for Flask app server block:**
```nginx
server {
    listen 443 ssl;
    server_name localhost:5000;
    
    # SSL Certificate
    ssl_certificate /etc/letsencrypt/live/localhost:5000/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/localhost:5000/privkey.pem;
    
    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # File Upload Size Limit (ADD THIS LINE)
    client_max_body_size 200M;
    
    # Flask App Proxy
    location / {
        proxy_pass http://127.0.0.1:5000;
        ...
    }
}
```

**Example placement for Streamlit tool server block:**
```nginx
server {
    listen 443 ssl;
    server_name localhost:8501;
    
    # SSL Certificate
    ssl_certificate /etc/letsencrypt/live/localhost:8501/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/localhost:8501/privkey.pem;
    
    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # File Upload Size Limit (ADD THIS LINE)
    client_max_body_size 200M;
    
    # Streamlit Proxy
    location / {
        proxy_pass http://127.0.0.1:8501;
        ...
    }
}
```

**Save and exit** (Ctrl+O, Enter, Ctrl+X for nano)

### Step 7: Test Nginx Configuration
```bash
nginx -t
```

**Expected output:**
```
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

### Step 8: Reload Nginx
```bash
systemctl reload nginx
# OR
service nginx reload
```

### Step 9: Restart Your Flask Application

**If using systemd service:**
```bash
systemctl restart geometrixpro
# Check status
systemctl status geometrixpro
```

**If using PM2:**
```bash
pm2 restart geometrixpro
# OR restart all
pm2 restart all
# Check status
pm2 status
```

**If running manually:**
```bash
# Kill existing processes
pkill -f "python.*app.py"
pkill -f "streamlit run"

# Start Flask app in the background
cd /var/www/geometrixpro
nohup python3 app.py > logs/app.log 2>&1 &
```

### Step 10: Verify Everything is Running
```bash
# Check if Flask is running on port 5000
netstat -tulpn | grep :5000

# Check Nginx status
systemctl status nginx

# Check application logs
tail -f logs/app.log
# OR for systemd service
journalctl -u geometrixpro -f
```

---

## ✅ Verification Steps

After completing all steps above:

1. **Open your website**: http://localhost:5000
2. **Login to your account**
3. **Click "Launch Tool"**
4. **Try uploading a file larger than 1MB** (test with 2-10MB file first)
5. **The upload should now work!**

---

## 🔍 Troubleshooting

### If Upload Still Fails:

**Check Nginx Error Logs:**
```bash
tail -50 /var/log/nginx/error.log
```

**Check Flask App Logs:**
```bash
tail -50 logs/app.log
# OR
journalctl -u geometrixpro -n 50
```

**Check if Streamlit is running:**
```bash
ps aux | grep streamlit
netstat -tulpn | grep :8501
```

**Test upload size directly with curl:**
```bash
# Create a 5MB test file
dd if=/dev/zero of=test5mb.csv bs=1M count=5

# Try uploading (replace with your actual endpoint)
curl -X POST -F "file=@test5mb.csv" http://localhost:8501
```

**Restart everything:**
```bash
systemctl restart nginx
systemctl restart geometrixpro
pkill -f streamlit
```

---

## 📝 Quick Reference

**Check configuration:**
```bash
cat .streamlit/config.toml
grep -A 5 "client_max_body_size" /etc/nginx/sites-available/geometrixpro
grep -A 10 "subprocess.Popen" app.py | grep -A 5 streamlit
```

**View logs:**
```bash
# Nginx access log
tail -f /var/log/nginx/access.log

# Nginx error log
tail -f /var/log/nginx/error.log

# Flask app log
tail -f logs/app.log
```

---

## 🎯 Summary

You need to update **THREE** things on your production server:
1. ✅ Create `.streamlit/config.toml` with `maxUploadSize = 200`
2. ✅ Update `app.py` to add `--server.maxUploadSize=200` and `--server.maxMessageSize=200`
3. ✅ Update Nginx config with `client_max_body_size 200M`

Then restart Nginx and your Flask application.

