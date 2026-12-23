# 🪟 Manual Website Update Guide for Windows

## Server Details
- **Server IP:** 46.101.81.65
- **Username:** root
- **Server Path:** /var/www/geometrixpro

---

## Method 1: Using FileZilla (Easiest - GUI)

### Step 1: Download FileZilla (if you don't have it)
1. Go to: https://filezilla-project.org/download.php?type=client
2. Download and install FileZilla Client

### Step 2: Connect to Your Server
1. Open FileZilla
2. Click **File** → **Site Manager** (or press Ctrl+S)
3. Click **New Site**
4. Enter these details:
   - **Host:** `sftp://46.101.81.65` (or just `46.101.81.65`)
   - **Protocol:** SFTP - SSH File Transfer Protocol
   - **Logon Type:** Normal
   - **User:** `root`
   - **Password:** (enter your server password)
   - **Port:** 22
5. Click **Connect**

### Step 3: Navigate to Your Website Folder
1. In the **Remote site** (right side), navigate to: `/var/www/geometrixpro`
2. You should see folders like `templates`, `.streamlit`, etc.

### Step 4: Backup Existing Files (IMPORTANT!)
1. Right-click on `templates` folder → **Download** → Save to your Desktop as backup
2. Right-click on `Geometallurgy101_enhanced.py` → **Download** → Save to Desktop as backup

### Step 5: Upload New Files
1. In the **Local site** (left side), navigate to:
   `C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101`

2. Upload these files (drag from left to right):
   - Drag `Geometallurgy101_enhanced.py` → `/var/www/geometrixpro/`
   - Drag `templates/base.html` → `/var/www/geometrixpro/templates/`
   - Drag `templates/dashboard.html` → `/var/www/geometrixpro/templates/`
   - Drag `templates/index.html` → `/var/www/geometrixpro/templates/`
   - Drag `templates/profile.html` → `/var/www/geometrixpro/templates/`
   - Drag `templates/admin_dashboard.html` → `/var/www/geometrixpro/templates/`

3. When prompted to **Overwrite**, click **Yes** or **Yes to All**

### Step 6: Restart Your Application
1. Open **Command Prompt** or **PowerShell**
2. Type:
   ```bash
   ssh root@46.101.81.65
   ```
3. Enter your password when prompted
4. Once connected, run:
   ```bash
   sudo systemctl restart geometrixpro
   sudo systemctl restart streamlit-original
   sudo systemctl restart streamlit-enhanced
   sudo systemctl reload nginx
   ```
5. Type `exit` to disconnect

---

## Method 2: Using PowerShell (Command Line)

### Step 1: Open PowerShell
- Press `Windows Key + X`
- Select **Windows PowerShell** or **Terminal**

### Step 2: Navigate to Your Project Folder
```powershell
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"
```

### Step 3: Upload Files One by One
Copy and paste each command (you'll be asked for password each time):

```powershell
# Upload main file
scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/

# Upload template files
scp templates\base.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\index.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\profile.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\admin_dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
```

### Step 4: Restart Services
```powershell
ssh root@46.101.81.65 "sudo systemctl restart geometrixpro && sudo systemctl restart streamlit-original && sudo systemctl restart streamlit-enhanced && sudo systemctl reload nginx"
```

---

## Method 3: Using WinSCP (Alternative GUI)

### Step 1: Download WinSCP
1. Go to: https://winscp.net/eng/download.php
2. Download and install WinSCP

### Step 2: Connect
1. Open WinSCP
2. Enter:
   - **File protocol:** SFTP
   - **Host name:** `46.101.81.65`
   - **User name:** `root`
   - **Password:** (your server password)
   - **Port:** 22
3. Click **Login**

### Step 3: Upload Files
1. Left side: Navigate to your local project folder
2. Right side: Navigate to `/var/www/geometrixpro`
3. Drag and drop files (same as FileZilla method)

---

## ✅ After Uploading - Verification Steps

### 1. Clear Browser Cache
- Press `Ctrl + Shift + Delete`
- Select "Cached images and files"
- Click **Clear data**

### 2. Test Your Website
Visit: **https://localhost:5000**

Check:
- ✅ Header is fixed at top (doesn't scroll with page)
- ✅ Header spans full width
- ✅ Go to Visualizations → Select "Combo Plot"
- ✅ No "AI" text appears anywhere
- ✅ All pages show "DANALYTICA" branding

### 3. Check Service Status (if needed)
```powershell
ssh root@46.101.81.65 "sudo systemctl status geometrixpro"
```

---

## 🆘 Troubleshooting

### "Permission denied" error?
```powershell
ssh root@46.101.81.65 "cd /var/www/geometrixpro && chmod 644 Geometallurgy101_enhanced.py && chmod 644 templates/*.html"
```

### Can't connect via SSH?
- Check if you have SSH client installed (Windows 10+ has it built-in)
- Try using PuTTY: https://www.putty.org/

### Files uploaded but changes not showing?
1. Clear browser cache
2. Try incognito/private browsing
3. Check if services restarted:
   ```powershell
   ssh root@46.101.81.65 "sudo systemctl status geometrixpro"
   ```

### Need to check logs?
```powershell
ssh root@46.101.81.65 "sudo journalctl -u geometrixpro -n 50"
```

---

## 📋 Quick Checklist

- [ ] Connected to server (46.101.81.65)
- [ ] Backed up existing files
- [ ] Uploaded Geometallurgy101_enhanced.py
- [ ] Uploaded templates/base.html
- [ ] Uploaded templates/dashboard.html
- [ ] Uploaded templates/index.html
- [ ] Uploaded templates/profile.html
- [ ] Uploaded templates/admin_dashboard.html
- [ ] Restarted services
- [ ] Cleared browser cache
- [ ] Tested website

---

**Need help?** Check the logs or contact support.

