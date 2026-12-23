# 🚀 DANALYTICA - Deployment Scripts

This directory contains batch files for deploying DANALYTICA to your server.

## 📁 Available Scripts

### 1. **DEPLOY.bat** (Master Script - Recommended)
Interactive menu for all deployment operations.
- Run this first to see all options
- Easy to use menu system

### 2. **deploy_quick.bat** (Local Deployment)
For testing locally or on the same machine.
- ✅ Backs up existing files
- ✅ Stops running processes
- ✅ Restarts Flask application
- ✅ No server configuration needed

**Usage:**
```batch
deploy_quick.bat
```

### 3. **deploy_to_server.bat** (Server Deployment)
Deploy files to remote server using FTP, SFTP, or SCP.

**Before running:**
1. Edit the script and set these variables:
   ```batch
   set "SERVER_HOST=your-server-ip-or-domain.com"
   set "SERVER_USER=your-username"
   set "SERVER_PASSWORD=your-password"
   set "SERVER_PATH=/path/to/your/app"
   set "DEPLOY_METHOD=scp"  REM Options: ftp, sftp, scp, local
   ```

2. Choose deployment method:
   - **scp** (Recommended) - Requires OpenSSH
   - **sftp** - Requires SFTP client
   - **ftp** - Basic FTP
   - **local** - Local deployment only

**Usage:**
```batch
deploy_to_server.bat
```

### 4. **deploy_with_winscp.bat** (WinSCP Deployment)
Deploy using WinSCP (GUI-based file transfer).

**Requirements:**
- WinSCP installed (download from https://winscp.net)

**Before running:**
1. Edit the script and set configuration:
   ```batch
   set "SERVER_HOST=your-server-ip-or-domain.com"
   set "SERVER_USER=your-username"
   set "SERVER_PASSWORD=your-password"
   set "SERVER_PATH=/path/to/your/app"
   set "WINSCP_PATH=C:\Program Files\WinSCP\WinSCP.com"
   ```

**Usage:**
```batch
deploy_with_winscp.bat
```

---

## 🎯 Quick Start

### For Local Testing:
```batch
DEPLOY.bat
# Select option 1: Quick Local Deployment
```

### For Server Deployment:
1. **First time setup:**
   - Edit `deploy_to_server.bat` or `deploy_with_winscp.bat`
   - Set your server credentials

2. **Run deployment:**
   ```batch
   DEPLOY.bat
   # Select option 2 or 3
   ```

---

## 📋 What Gets Deployed

The scripts deploy these files:
- ✅ `app.py` - Main Flask application
- ✅ `Geometallurgy101_enhanced.py` - Streamlit analytics tool
- ✅ `production_config.py` - Production configuration (if exists)

---

## 🔧 Features

### Automatic Backups
- Old files are automatically backed up before replacement
- Backups are timestamped: `filename.backup_YYYYMMDD_HHMMSS`
- Keeps last 5 backups (older ones are removed)

### Process Management
- Automatically stops existing Flask/Streamlit processes
- Clears ports 5000 and 8501
- Restarts application cleanly

### Error Handling
- Checks if files exist before deployment
- Verifies upload success
- Provides clear error messages

---

## ⚙️ Configuration

### Server Credentials
Edit the deployment script and set:
```batch
set "SERVER_HOST=your-server.com"
set "SERVER_USER=username"
set "SERVER_PASSWORD=password"
set "SERVER_PATH=/var/www/geometrix"
```

### Deployment Method
For `deploy_to_server.bat`, choose:
```batch
set "DEPLOY_METHOD=scp"  REM Best for Linux servers
```

---

## 🔍 Troubleshooting

### "SCP not found"
**Solution:** Install OpenSSH
- Windows: Settings > Apps > Optional Features > OpenSSH Client
- Or use WinSCP method instead

### "Connection refused" or "Permission denied"
**Solutions:**
- Check server credentials
- Verify server is accessible (ping test)
- Check firewall settings
- Ensure user has write permissions

### "File not found"
**Solution:**
- Make sure you're running the script from the project directory
- Verify files exist: `dir app.py Geometallurgy101_enhanced.py`

### "Port already in use"
**Solution:**
- The script automatically kills processes on ports 5000 and 8501
- If issues persist, manually stop:
  ```batch
  taskkill /F /IM python.exe
  netstat -ano | findstr ":5000"
  ```

---

## 📝 Manual Deployment Steps

If scripts don't work, deploy manually:

1. **Backup on server:**
   ```bash
   ssh user@server
   cd /path/to/app
   cp app.py app.py.backup
   cp Geometallurgy101_enhanced.py Geometallurgy101_enhanced.py.backup
   ```

2. **Upload files:**
   ```bash
   scp app.py user@server:/path/to/app/
   scp Geometallurgy101_enhanced.py user@server:/path/to/app/
   scp production_config.py user@server:/path/to/app/
   ```

3. **Restart services:**
   ```bash
   ssh user@server
   sudo systemctl restart geometrix-pro
   # OR
   pkill -f "python.*app.py"
   cd /path/to/app
   nohup python app.py > app.log 2>&1 &
   ```

---

## ✅ Post-Deployment Checklist

After deployment, verify:

- [ ] Files uploaded successfully
- [ ] Flask application running (check http://server:5000)
- [ ] File upload works (> 1MB files)
- [ ] New features visible (hypothesis testing, Shewhart charts)
- [ ] No errors in server logs

---

## 📞 Support

If you encounter issues:
1. Check server logs: `tail -f /var/log/your-app.log`
2. Verify file permissions on server
3. Test connectivity: `ping your-server.com`
4. Check deployment logs (WinSCP creates `winscp_upload.log`)

---

**Last Updated:** 2025
**Version:** Latest with 200MB upload support

