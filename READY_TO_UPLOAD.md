# 🚀 Ready to Upload - Server: 46.101.81.65

## Quick Update Commands

### For Windows (PowerShell or Git Bash):

```bash
# Set variables
$SERVER = "46.101.81.65"
$USER = "root"
$PATH = "/var/www/geometrixpro"
$LOCAL = "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

# Upload files
scp "$LOCAL\Geometallurgy101_enhanced.py" ${USER}@${SERVER}:${PATH}/
scp "$LOCAL\templates\base.html" ${USER}@${SERVER}:${PATH}/templates/
scp "$LOCAL\templates\dashboard.html" ${USER}@${SERVER}:${PATH}/templates/
scp "$LOCAL\templates\index.html" ${USER}@${SERVER}:${PATH}/templates/
scp "$LOCAL\templates\profile.html" ${USER}@${SERVER}:${PATH}/templates/
scp "$LOCAL\templates\admin_dashboard.html" ${USER}@${SERVER}:${PATH}/templates/

# Restart services
ssh ${USER}@${SERVER} "sudo systemctl restart geometrixpro && sudo systemctl restart streamlit-original && sudo systemctl restart streamlit-enhanced && sudo systemctl reload nginx"
```

### For Linux/Mac:

```bash
# Set variables
SERVER="46.101.81.65"
USER="root"
PATH="/var/www/geometrixpro"
LOCAL="$(pwd)"

# Upload files
scp "$LOCAL/Geometallurgy101_enhanced.py" $USER@$SERVER:$PATH/
scp "$LOCAL/templates/base.html" $USER@$SERVER:$PATH/templates/
scp "$LOCAL/templates/dashboard.html" $USER@$SERVER:$PATH/templates/
scp "$LOCAL/templates/index.html" $USER@$SERVER:$PATH/templates/
scp "$LOCAL/templates/profile.html" $USER@$SERVER:$PATH/templates/
scp "$LOCAL/templates/admin_dashboard.html" $USER@$SERVER:$PATH/templates/

# Restart services
ssh $USER@$SERVER "sudo systemctl restart geometrixpro && sudo systemctl restart streamlit-original && sudo systemctl restart streamlit-enhanced && sudo systemctl reload nginx"
```

### Or Use the Scripts:

**Windows:** Double-click `UPDATE_WEBSITE_NOW.bat`

**Linux/Mac:** 
```bash
chmod +x UPDATE_WEBSITE_NOW.sh
./UPDATE_WEBSITE_NOW.sh
```

---

## Files Being Uploaded

1. ✅ `Geometallurgy101_enhanced.py` → `/var/www/geometrixpro/`
2. ✅ `templates/base.html` → `/var/www/geometrixpro/templates/`
3. ✅ `templates/dashboard.html` → `/var/www/geometrixpro/templates/`
4. ✅ `templates/index.html` → `/var/www/geometrixpro/templates/`
5. ✅ `templates/profile.html` → `/var/www/geometrixpro/templates/`
6. ✅ `templates/admin_dashboard.html` → `/var/www/geometrixpro/templates/`

---

## After Uploading

1. **Clear browser cache** (Ctrl+Shift+Delete)
2. **Visit your website:** https://localhost:5000
3. **Verify:**
   - ✅ Header is fixed at top (doesn't scroll)
   - ✅ Header spans full width
   - ✅ Combo Plot appears in Visualizations
   - ✅ No "AI" text anywhere
   - ✅ All pages show "DANALYTICA" branding

---

## Troubleshooting

**If upload fails:**
- Check SSH connection: `ssh root@46.101.81.65`
- Verify server path: `/var/www/geometrixpro`
- Check file permissions

**If services don't restart:**
```bash
ssh root@46.101.81.65
sudo systemctl status geometrixpro
sudo systemctl status streamlit-original
sudo systemctl status streamlit-enhanced
```

**Check logs:**
```bash
ssh root@46.101.81.65
sudo journalctl -u geometrixpro -f
sudo journalctl -u streamlit-enhanced -f
```

---

**Ready to go!** 🚀

