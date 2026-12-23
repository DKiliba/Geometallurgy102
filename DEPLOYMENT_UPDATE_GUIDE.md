# 🚀 Deployment Update Guide - DANALYTICA

## 📋 Overview
This guide will help you update your production website with the latest localhost changes while preserving all features, including the 200MB file upload capability.

---

## ✅ Files to Update on Server

### **Primary Files (MUST UPDATE)**
1. **`app.py`** - Main Flask application
   - ✅ Updated browser auto-open logic (disabled by default)
   - ✅ File upload size: 200MB
   - ✅ Streamlit launch with upload size parameters
   - ✅ Enhanced hypothesis testing API
   - ✅ Error handling for file uploads

2. **`Geometallurgy101_enhanced.py`** - Streamlit analytics tool
   - ✅ Enhanced hypothesis testing (two-column tests, correlation tests)
   - ✅ Shewhart charts with datetime/serial number x-axis support
   - ✅ 3D visualization improvements
   - ✅ Automatic plot updates
   - ✅ All existing features preserved

### **Configuration Files (UPDATE IF EXISTS)**
3. **`production_config.py`** - Production configuration
   - ✅ Updated MAX_CONTENT_LENGTH to 200MB
   - ✅ Updated MAX_FORM_MEMORY_SIZE to 200MB

4. **`.streamlit/config.toml`** (if exists on server)
   - Should contain: `maxUploadSize = 200` and `maxMessageSize = 200`

5. **Nginx Configuration** (if using Nginx)
   - Ensure: `client_max_body_size 200M;` in both server blocks

---

## 🔧 Pre-Deployment Checklist

### **Before Uploading Files:**

1. **Backup Current Server Files** ⚠️
   ```bash
   # On your server, create backups
   cp app.py app.py.backup_$(date +%Y%m%d)
   cp Geometallurgy101_enhanced.py Geometallurgy101_enhanced.py.backup_$(date +%Y%m%d)
   ```

2. **Verify Local Files Are Working** ✅
   - Test locally: `python app.py`
   - Verify file uploads work (test with file > 1MB)
   - Check all features are functional

3. **Check File Upload Configuration** ✅
   - ✅ `app.py` has `MAX_CONTENT_LENGTH = 200MB`
   - ✅ Streamlit launch includes `--server.maxUploadSize 200`
   - ✅ `production_config.py` has `MAX_CONTENT_LENGTH = 200MB`

---

## 📤 Deployment Steps

### **Step 1: Upload Files to Server**

**Method A: Using FTP/SFTP (FileZilla, WinSCP, etc.)**
1. Connect to your server
2. Navigate to your application directory
3. Upload these files:
   - `app.py` → Replace existing `app.py`
   - `Geometallurgy101_enhanced.py` → Replace existing file
   - `production_config.py` → Replace if exists

**Method B: Using Git (if using version control)**
```bash
# On your local machine
git add app.py Geometallurgy101_enhanced.py production_config.py
git commit -m "Update: Enhanced features + 200MB upload support"
git push origin main

# On server
git pull origin main
```

**Method C: Using SCP (from local machine)**
```bash
scp app.py user@your-server:/path/to/app/
scp Geometallurgy101_enhanced.py user@your-server:/path/to/app/
scp production_config.py user@your-server:/path/to/app/
```

---

### **Step 2: Verify File Upload Size Configuration**

**On your server, check these settings:**

#### **A. Flask Configuration (`app.py`)**
Verify these lines exist (around line 30-32):
```python
app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_LENGTH', 200 * 1024 * 1024))  # 200 MB
app.config['MAX_FORM_MEMORY_SIZE'] = int(os.environ.get('MAX_FORM_MEMORY_SIZE', 200 * 1024 * 1024))  # 200 MB
```

#### **B. Streamlit Launch Commands (`app.py`)**
Verify Streamlit launch includes upload size parameters (around line 914-920):
```python
process = subprocess.Popen(
    [python_path, "-m", "streamlit", "run", streamlit_file, 
     "--server.port", "8501", 
     "--server.headless", "true",
     "--server.address", "0.0.0.0",
     "--server.enableXsrfProtection", "false",
     "--server.maxUploadSize", "200",      # ✅ Must be present
     "--server.maxMessageSize", "200"],    # ✅ Must be present
    ...
)
```

#### **C. Production Config (`production_config.py`)**
Verify (around line 72-73):
```python
MAX_CONTENT_LENGTH = 200 * 1024 * 1024  # 200MB
MAX_FORM_MEMORY_SIZE = 200 * 1024 * 1024  # 200MB
```

#### **D. Nginx Configuration (if using Nginx)**
Check your Nginx config file (usually `/etc/nginx/sites-available/geometrixpro`):
```nginx
# In BOTH server blocks (Flask and Streamlit)
client_max_body_size 200M;
```

If missing, add it:
```bash
sudo nano /etc/nginx/sites-available/geometrixpro
# Add: client_max_body_size 200M; in both server blocks
sudo nginx -t  # Test configuration
sudo systemctl reload nginx  # Reload Nginx
```

---

### **Step 3: Restart Services**

**On your server:**

```bash
# Stop current services
sudo systemctl stop geometrix-pro  # or your service name
# OR
pkill -f "python.*app.py"
pkill -f "streamlit run"

# Start services again
sudo systemctl start geometrix-pro  # or your service name
# OR
cd /path/to/your/app
python app.py  # or however you normally start it
```

**If using systemd service:**
```bash
sudo systemctl restart geometrix-pro
sudo systemctl status geometrix-pro  # Check status
```

---

### **Step 4: Verify Deployment**

**Test these features:**

1. **File Upload (> 1MB)**
   - Go to your website
   - Try uploading a file larger than 1MB
   - Should work without 413 errors

2. **Hypothesis Testing**
   - Navigate to Statistics → Hypothesis Testing
   - Check for new options:
     - "Paired t-test (Two Columns)"
     - "Independent t-test (Two Columns)"
     - "Pearson Correlation"
     - "Spearman Correlation"

3. **Shewhart Charts**
   - Go to Process Control → Shewhart Charts
   - Check X-Axis Type dropdown
   - Should show datetime options if available

4. **Browser Auto-Open**
   - Should be disabled by default (no multiple tabs)
   - Can enable with `AUTO_OPEN_BROWSER=True` environment variable

---

## 🔍 Troubleshooting

### **Issue: File uploads still fail (> 1MB)**

**Check:**
1. ✅ Nginx `client_max_body_size` is set to 200M
2. ✅ Flask `MAX_CONTENT_LENGTH` is 200MB
3. ✅ Streamlit launch includes `--server.maxUploadSize 200`
4. ✅ Restart all services after changes

**Solution:**
```bash
# Check Nginx config
sudo nginx -t

# Check if services are running
ps aux | grep python
ps aux | grep streamlit

# Restart everything
sudo systemctl restart nginx
sudo systemctl restart geometrix-pro  # or your service
```

### **Issue: Features not showing**

**Solution:**
1. Clear browser cache (Ctrl+F5 or Cmd+Shift+R)
2. Check server logs for errors
3. Verify files were uploaded correctly
4. Ensure services restarted after file upload

### **Issue: Multiple browser tabs opening**

**Solution:**
- This is now disabled by default
- If you want to enable it, set environment variable:
  ```bash
  export AUTO_OPEN_BROWSER=True
  ```

---

## 📝 Summary of Changes

### **What Was Updated:**

1. ✅ **Browser Auto-Open**: Disabled by default to prevent multiple tabs
2. ✅ **File Upload Size**: Set to 200MB in all configurations
3. ✅ **Hypothesis Testing**: Added two-column tests and correlation tests
4. ✅ **Shewhart Charts**: Added datetime/serial number x-axis support
5. ✅ **Error Handling**: Added proper error handlers for file uploads
6. ✅ **Streamlit Launch**: Added upload size parameters to all launch commands

### **What Was Preserved:**

✅ All existing features
✅ 200MB file upload capability
✅ All ML models and analytics
✅ All visualization features
✅ All authentication and payment features
✅ Database structure and user data

---

## 🎯 Quick Deployment Commands

**For Linux/VPS Server:**

```bash
# 1. Backup current files
cp app.py app.py.backup_$(date +%Y%m%d_%H%M%S)
cp Geometallurgy101_enhanced.py Geometallurgy101_enhanced.py.backup_$(date +%Y%m%d_%H%M%S)

# 2. Upload new files (using your method: scp, git, ftp, etc.)

# 3. Verify upload size config
grep -n "MAX_CONTENT_LENGTH" app.py
grep -n "maxUploadSize" app.py

# 4. Restart services
sudo systemctl restart geometrix-pro
# OR
pkill -f "python.*app.py" && cd /path/to/app && nohup python app.py > app.log 2>&1 &

# 5. Check Nginx (if using)
sudo nginx -t && sudo systemctl reload nginx
```

---

## ✅ Post-Deployment Verification

After deployment, verify:

- [ ] Website loads correctly
- [ ] Login/authentication works
- [ ] File upload works (> 1MB files)
- [ ] Hypothesis testing shows new options
- [ ] Shewhart charts work with datetime/serial numbers
- [ ] No browser tabs open automatically
- [ ] All existing features still work

---

## 📞 Support

If you encounter issues:
1. Check server logs: `tail -f /var/log/your-app.log`
2. Check Nginx logs: `sudo tail -f /var/log/nginx/error.log`
3. Verify file permissions: `ls -la app.py Geometallurgy101_enhanced.py`
4. Check Python version: `python --version` (should match localhost)

---

**Last Updated:** $(date)
**Version:** Latest with all localhost enhancements
