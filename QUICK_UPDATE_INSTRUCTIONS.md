# 🚀 Quick Website Update Instructions

## Files Modified (Upload These)

1. **Geometallurgy101_enhanced.py** - Added Combo Plot feature
2. **templates/base.html** - Fixed static header
3. **templates/dashboard.html** - Removed AI references
4. **templates/index.html** - Updated branding
5. **templates/profile.html** - Removed AI references
6. **templates/admin_dashboard.html** - Updated branding

---

## 🎯 Quick Update Methods

### Method 1: Using FileZilla (Easiest)

1. **Open FileZilla**
   - Host: `sftp://your-domain.com` or `sftp://your-server-ip`
   - Username: Your server username
   - Password: Your server password
   - Port: 22

2. **Navigate to your website folder**
   - Usually: `/var/www/your-app/` or `/home/username/your-app/`

3. **Backup first!**
   - Right-click `templates` folder → Download (backup)
   - Right-click `Geometallurgy101_enhanced.py` → Download (backup)

4. **Upload new files**
   - Drag `Geometallurgy101_enhanced.py` from local → server root
   - Drag all files from local `templates/` → server `templates/`
   - Replace when prompted

5. **Restart your app** (SSH into server)
   ```bash
   sudo systemctl restart your-app-name
   ```

---

### Method 2: Using SSH/SCP (Command Line)

**On Windows (PowerShell or Git Bash):**

```bash
# Set your server details
$SERVER = "your-domain.com"
$USER = "your-username"
$PATH = "/var/www/your-app"

# Upload files
scp Geometallurgy101_enhanced.py ${USER}@${SERVER}:${PATH}/
scp templates/base.html ${USER}@${SERVER}:${PATH}/templates/
scp templates/dashboard.html ${USER}@${SERVER}:${PATH}/templates/
scp templates/index.html ${USER}@${SERVER}:${PATH}/templates/
scp templates/profile.html ${USER}@${SERVER}:${PATH}/templates/
scp templates/admin_dashboard.html ${USER}@${SERVER}:${PATH}/templates/

# SSH and restart
ssh ${USER}@${SERVER}
cd ${PATH}
sudo systemctl restart your-app-name
```

**On Linux/Mac:**

```bash
# Set variables
SERVER="your-domain.com"
USER="your-username"
PATH="/var/www/your-app"

# Upload files
scp Geometallurgy101_enhanced.py $USER@$SERVER:$PATH/
scp templates/base.html $USER@$SERVER:$PATH/templates/
scp templates/dashboard.html $USER@$SERVER:$PATH/templates/
scp templates/index.html $USER@$SERVER:$PATH/templates/
scp templates/profile.html $USER@$SERVER:$PATH/templates/
scp templates/admin_dashboard.html $USER@$SERVER:$PATH/templates/

# SSH and restart
ssh $USER@$SERVER
cd $PATH
sudo systemctl restart your-app-name
```

---

### Method 3: Using the Provided Scripts

**For Windows:**
1. Edit `update_website.bat`
2. Update SERVER_IP, SERVER_USER, SERVER_PATH
3. Double-click to run

**For Linux/Mac:**
1. Edit `update_website.sh`
2. Update SERVER_IP, SERVER_USER, SERVER_PATH
3. Run: `chmod +x update_website.sh && ./update_website.sh`

---

## ✅ After Uploading

1. **Clear browser cache** (Ctrl+Shift+Delete or Cmd+Shift+Delete)
2. **Test your website:**
   - ✅ Header should be fixed at top (doesn't scroll)
   - ✅ Header spans full width
   - ✅ Combo Plot appears in Visualizations
   - ✅ No "AI" text anywhere
   - ✅ All pages show "DANALYTICA" branding

3. **Check server logs** if something doesn't work:
   ```bash
   sudo journalctl -u your-app-name -f
   ```

---

## 🆘 Troubleshooting

**Header not fixed?**
- Clear browser cache
- Check `templates/base.html` was uploaded correctly
- Verify CSS is loading

**Combo Plot not showing?**
- Check `Geometallurgy101_enhanced.py` was uploaded
- Restart Streamlit tool if using separate tool
- Check application logs

**Styles broken?**
- Verify all template files uploaded
- Check file permissions: `chmod 644 templates/*.html`
- Clear browser cache

---

## 📝 Server Details Needed

Before uploading, you need:
- ✅ Server IP or domain name
- ✅ SSH/FTP username
- ✅ SSH/FTP password (or SSH key)
- ✅ Path to your application folder
- ✅ Application service name (for restart)

---

**Need help?** Check the full guide in `DEPLOYMENT_UPDATE_GUIDE.md`

