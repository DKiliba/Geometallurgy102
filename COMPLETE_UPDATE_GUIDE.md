# ✅ COMPLETE File Upload Size Fix - 200MB Support

## 🎯 What Was Fixed

Your DANALYTICA application can now handle file uploads up to **200MB** (increased from 1MB).

---

## 💻 FOR LOCAL SERVER (Windows - http://localhost:5000)

### ✅ What I've Done (Already Complete):
1. ✅ Updated `app.py` with `--server.maxUploadSize=200` and `--server.maxMessageSize=200`
2. ✅ Created `.streamlit/config.toml` with 200MB upload limit
3. ✅ Started the server with new configuration

### 🚀 To Use Your Local Server:

**Option 1: Use the Restart Script**
```batch
RESTART_LOCAL_SERVER.bat
```

**Option 2: Manual Restart**
```batch
# Stop all processes
taskkill /F /IM python.exe
taskkill /F /IM streamlit.exe

# Start Flask app
python app.py
```

**Then:**
1. Open browser: `http://localhost:5000`
2. Login to your account
3. Click "Launch Tool"
4. Try uploading a file > 1MB (up to 200MB)

---

## 🌐 FOR PRODUCTION SERVER (localhost:5000)

**Server Details:**
- IP: `46.101.81.65`
- SSH: `root@46.101.81.65`
- Website: `http://localhost:5000`

### 📋 Commands to Run on Production Server

**Copy this entire block and paste it into your SSH terminal:**

```bash
# Connect to your server
ssh root@46.101.81.65

# Navigate to your project directory (adjust path if needed)
cd /var/www/geometrixpro
# If not found, try: cd /root/Geometallurgy101
# or: cd /home/geometrixpro/Geometallurgy101

# Create Streamlit config directory
mkdir -p .streamlit

# Create Streamlit config file with 200MB limit
cat > .streamlit/config.toml << 'EOF'
[server]
maxUploadSize = 200
maxMessageSize = 200
port = 8501
headless = true
address = "0.0.0.0"
enableCORS = false

[browser]
gatherUsageStats = false
serverAddress = "localhost"
serverPort = 8501

[theme]
primaryColor = "#FF4B4B"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#262730"
textColor = "#FAFAFA"
font = "sans serif"

[runner]
fastReruns = true
magicEnabled = true
EOF

# Backup and update Nginx configuration
sudo cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup.$(date +%Y%m%d_%H%M%S)

# Add client_max_body_size to Nginx config
# You need to edit manually - open the file:
sudo nano /etc/nginx/sites-available/geometrixpro
```

**In the Nginx file, add this line in BOTH server blocks (after security headers):**
```nginx
client_max_body_size 200M;
```

**After editing, save (Ctrl+O, Enter, Ctrl+X) and continue:**

```bash
# Test Nginx configuration
sudo nginx -t

# If test passes, reload Nginx
sudo systemctl reload nginx

# Backup app.py
cp app.py app.py.backup.$(date +%Y%m%d_%H%M%S)

# Update app.py - open the file
nano app.py
```

**In app.py, find the subprocess.Popen section (around line 887-896) and update it to:**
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

**After editing, save and restart your Flask app:**

```bash
# For systemd service:
sudo systemctl restart geometrixpro
sudo systemctl status geometrixpro

# OR for PM2:
pm2 restart geometrixpro
pm2 status

# OR if running manually:
pkill -f "python.*app.py"
pkill -f "streamlit run"
nohup python3 app.py > logs/app.log 2>&1 &

# Verify everything is running
netstat -tulpn | grep :5000
netstat -tulpn | grep :8501
```

---

## ✅ Verification Checklist

### For Local Server:
- [ ] Flask app running on port 5000
- [ ] Can access `http://localhost:5000`
- [ ] Can login successfully
- [ ] Can launch Streamlit tool
- [ ] Can upload files > 1MB (test with 2-5MB first)

### For Production Server:
- [ ] SSH connection successful
- [ ] `.streamlit/config.toml` created
- [ ] Nginx config updated with `client_max_body_size 200M`
- [ ] `app.py` updated with upload size parameters
- [ ] Nginx test passed (`nginx -t`)
- [ ] Nginx reloaded successfully
- [ ] Flask app restarted
- [ ] Can access `http://localhost:5000`
- [ ] Can login successfully
- [ ] Can launch tool
- [ ] Can upload files > 1MB

---

## 🔍 Testing the Fix

1. **Prepare a test file:**
   - Download or create a CSV file between 2-10MB
   - Make sure it's a valid CSV format

2. **Test the upload:**
   - Login to your website
   - Click "Launch Tool" button
   - Wait for tool to load
   - Click the file upload button
   - Select your test file (> 1MB)
   - Upload should complete successfully

3. **If upload fails, check:**
   - Browser console for errors (F12 → Console)
   - Server logs (see troubleshooting below)
   - File format is valid CSV
   - File size is under 200MB

---

## 🐛 Troubleshooting

### Check Local Server Logs:
```batch
# View recent Python errors
type logs\app.log

# Check if processes are running
netstat -ano | findstr :5000
netstat -ano | findstr :8501
```

### Check Production Server Logs:
```bash
# Nginx error log
sudo tail -50 /var/log/nginx/error.log

# Flask app log
tail -50 logs/app.log
# OR for systemd:
journalctl -u geometrixpro -n 50 --no-pager

# Check running processes
ps aux | grep python
ps aux | grep streamlit
```

### Common Issues:

**1. "413 Request Entity Too Large"**
- Nginx `client_max_body_size` not set
- Solution: Add `client_max_body_size 200M;` to Nginx config

**2. "Uploaded file exceeds maximum size"**
- Streamlit config not loaded
- Solution: Verify `.streamlit/config.toml` exists and has correct settings

**3. Port already in use**
- Old processes still running
- Solution: Kill all Python and Streamlit processes, restart

**4. Tool doesn't launch**
- Streamlit file not found or crashed
- Solution: Check `Geometallurgy101_dark.py` exists, check logs

---

## 📝 Quick Command Reference

### Local (Windows):
```batch
# Restart everything
RESTART_LOCAL_SERVER.bat

# Check what's running
netstat -ano | findstr :5000
netstat -ano | findstr :8501

# Stop everything
taskkill /F /IM python.exe
taskkill /F /IM streamlit.exe
```

### Production (Linux):
```bash
# Check configuration
cat .streamlit/config.toml
grep "client_max_body_size" /etc/nginx/sites-available/geometrixpro

# Restart services
sudo systemctl restart nginx
sudo systemctl restart geometrixpro

# View logs
tail -f logs/app.log
tail -f /var/log/nginx/error.log

# Check ports
netstat -tulpn | grep :5000
netstat -tulpn | grep :8501
```

---

## 📚 Additional Resources

- **Detailed Production Commands**: See `PRODUCTION_SERVER_UPDATE_COMMANDS.md`
- **Original Fix Documentation**: See `FILE_UPLOAD_SIZE_FIX.md`
- **Nginx Configuration**: See `nginx_geometrixpro_complete.conf`

---

## ✨ Summary

**Local Server**: ✅ Ready to use (already restarted with new config)
**Production Server**: ⏳ Requires manual update (follow commands above)

**Maximum upload size**: 200MB
**Recommended file size**: Under 50MB for optimal performance

Once you complete the production server update, both your local and production servers will support file uploads up to 200MB! 🎉

