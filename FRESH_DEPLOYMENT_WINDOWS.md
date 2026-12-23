# 🚀 Fresh Website Deployment - Complete Guide for Windows

## Overview
This guide will help you:
1. **Backup** existing files (safety first!)
2. **Remove** old files from server
3. **Upload** new modified files
4. **Restart** all services
5. **Verify** everything works

---

## ⚠️ IMPORTANT: Backup First!

Before removing anything, let's backup your current files.

### Step 1: Connect to Server
```powershell
ssh root@46.101.81.65
```

### Step 2: Create Backup Folder
```bash
# Create backup directory with timestamp
mkdir -p /root/backup_$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/root/backup_$(date +%Y%m%d_%H%M%S)"
echo "Backup directory: $BACKUP_DIR"

# Backup current files
cp -r /var/www/geometrixpro $BACKUP_DIR/
echo "Backup completed: $BACKUP_DIR"
```

---

## 🗑️ Step 2: Remove Old Files

### Option A: Remove Everything (Fresh Start)
```bash
# Stop all services first
sudo systemctl stop geometrixpro
sudo systemctl stop streamlit-original
sudo systemctl stop streamlit-enhanced
sudo systemctl stop nginx

# Remove old files (keep directory structure)
cd /var/www/geometrixpro
rm -rf *.py
rm -rf templates/*.html
rm -rf static/*
rm -rf uploads/*
rm -rf __pycache__
rm -rf *.db-journal

# Keep these directories
mkdir -p templates
mkdir -p static
mkdir -p uploads

echo "Old files removed. Ready for fresh upload."
```

### Option B: Remove Specific Files Only
```bash
# Remove only the files we're replacing
cd /var/www/geometrixpro
rm -f Geometallurgy101_enhanced.py
rm -f app.py
rm -f templates/base.html
rm -f templates/dashboard.html
rm -f templates/index.html
rm -f templates/profile.html
rm -f templates/admin_dashboard.html

echo "Specific files removed."
```

---

## 📤 Step 3: Upload New Files

### Method 1: Using FileZilla (Recommended)

1. **Open FileZilla**
2. **Connect to:** `46.101.81.65` (username: `root`)
3. **Navigate:**
   - **Left (Local):** `C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101`
   - **Right (Remote):** `/var/www/geometrixpro`

4. **Upload these files:**
   - `app.py` → `/var/www/geometrixpro/`
   - `Geometallurgy101_enhanced.py` → `/var/www/geometrixpro/`
   - `templates/base.html` → `/var/www/geometrixpro/templates/`
   - `templates/dashboard.html` → `/var/www/geometrixpro/templates/`
   - `templates/index.html` → `/var/www/geometrixpro/templates/`
   - `templates/profile.html` → `/var/www/geometrixpro/templates/`
   - `templates/admin_dashboard.html` → `/var/www/geometrixpro/templates/` (if exists)

5. **When prompted:** Click "Yes" or "Yes to All" to overwrite

### Method 2: Using PowerShell (SCP)

Open PowerShell and run:

```powershell
# Navigate to project folder
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

# Upload main files
scp app.py root@46.101.81.65:/var/www/geometrixpro/
scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/

# Upload templates
scp templates\base.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\index.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\profile.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\admin_dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
```

---

## 🔧 Step 4: Set Permissions

After uploading, set correct permissions:

```bash
ssh root@46.101.81.65

# Set ownership
sudo chown -R www-data:www-data /var/www/geometrixpro

# Set permissions
sudo chmod 755 /var/www/geometrixpro
sudo chmod 644 /var/www/geometrixpro/*.py
sudo chmod 644 /var/www/geometrixpro/templates/*.html
sudo chmod 755 /var/www/geometrixpro/static
sudo chmod 755 /var/www/geometrixpro/uploads
```

---

## 🚀 Step 5: Restart Services

```bash
# Restart Flask service
sudo systemctl restart geometrixpro
sudo systemctl enable geometrixpro

# Check status
sudo systemctl status geometrixpro

# Restart Nginx
sudo systemctl restart nginx

# Check Nginx status
sudo systemctl status nginx

# Test Nginx config
sudo nginx -t
```

---

## ✅ Step 6: Verify Everything Works

### Check Services
```bash
# Check Flask is running
sudo systemctl status geometrixpro

# Check ports
sudo netstat -tlnp | grep -E ':(5000|8501|8502)'

# Test Flask directly
curl http://127.0.0.1:5000
```

### Test Website
1. **Clear browser cache:** `Ctrl + Shift + Delete`
2. **Visit:** `https://localhost:5000`
3. **Expected:** Flask login page (not 502 error, not Streamlit)
4. **After login:** Dashboard should show only Enhanced tool

---

## 🔍 Troubleshooting

### Issue: Flask won't start
```bash
# Check logs
sudo journalctl -u geometrixpro -n 50

# Check if app.py exists
ls -la /var/www/geometrixpro/app.py

# Check Python
which python3
python3 --version
```

### Issue: Permission errors
```bash
# Fix permissions
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod -R 755 /var/www/geometrixpro
```

### Issue: 502 Bad Gateway
```bash
# Check Flask is running
sudo systemctl status geometrixpro

# Start Flask if not running
sudo systemctl start geometrixpro

# Check port 5000
sudo netstat -tlnp | grep 5000
```

### Issue: Wrong page showing
```bash
# Check Nginx config
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 5 "server_name localhost:5000" | grep proxy_pass

# Should show: proxy_pass http://127.0.0.1:5000;
# If it shows 8501, fix it (see FIX_NGINX_ROUTING.md)
```

---

## 📋 Quick Checklist

- [ ] Backup created
- [ ] Old files removed
- [ ] New files uploaded
- [ ] Permissions set
- [ ] Flask service restarted
- [ ] Nginx restarted
- [ ] Services running (check status)
- [ ] Website accessible
- [ ] Login page shows
- [ ] Dashboard shows only Enhanced tool

---

## 🎯 One-Command Fresh Start (Advanced)

**⚠️ WARNING: This removes files without backup!**

```bash
ssh root@46.101.81.65 "cd /var/www/geometrixpro && sudo systemctl stop geometrixpro streamlit-original streamlit-enhanced nginx && rm -f *.py templates/*.html && sudo systemctl start geometrixpro nginx && echo 'Files removed. Ready for upload.'"
```

Then upload files using FileZilla or SCP.

---

## 📝 Files to Upload

**Required Files:**
- ✅ `app.py`
- ✅ `Geometallurgy101_enhanced.py`
- ✅ `templates/base.html`
- ✅ `templates/dashboard.html`
- ✅ `templates/index.html`
- ✅ `templates/profile.html`
- ✅ `templates/admin_dashboard.html` (if exists)

**Optional (if you have them):**
- `requirements.txt`
- `config.py`
- Other template files

---

**After completing these steps, your website will be fresh and ready!** 🎉

