# 📁 FileZilla Setup for Windows - Step by Step

## Quick Setup Guide

### 1. Download FileZilla
- Visit: https://filezilla-project.org/download.php?type=client
- Download **FileZilla Client** (not Server)
- Install it

### 2. Connect to Your Server

**Connection Settings:**
```
Host: 46.101.81.65
Protocol: SFTP - SSH File Transfer Protocol
Port: 22
Logon Type: Normal
User: root
Password: [Your server password]
```

**Steps:**
1. Open FileZilla
2. Click **File** → **Site Manager** (or press `Ctrl+S`)
3. Click **New Site** button
4. Name it: "DANALYTICA Server"
5. Fill in the connection details above
6. Click **Connect**

### 3. Navigate to Your Website

**On the RIGHT side (Remote site):**
- Navigate to: `/var/www/geometrixpro`
- You should see: `templates` folder, `Geometallurgy101_enhanced.py`, etc.

**On the LEFT side (Local site):**
- Navigate to: `C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101`

### 4. Upload Files

**Files to Upload:**
1. `Geometallurgy101_enhanced.py` → Drag to `/var/www/geometrixpro/`
2. `templates/base.html` → Drag to `/var/www/geometrixpro/templates/`
3. `templates/dashboard.html` → Drag to `/var/www/geometrixpro/templates/`
4. `templates/index.html` → Drag to `/var/www/geometrixpro/templates/`
5. `templates/profile.html` → Drag to `/var/www/geometrixpro/templates/`
6. `templates/admin_dashboard.html` → Drag to `/var/www/geometrixpro/templates/`

**How to Upload:**
- Simply **drag and drop** files from LEFT (local) to RIGHT (server)
- When asked to overwrite, click **Yes** or **Yes to All**

### 5. Restart Services

After uploading, you need to restart your application:

**Option A: Using FileZilla**
1. Right-click in the remote site area
2. Select **Execute command...**
3. Enter: `sudo systemctl restart geometrixpro && sudo systemctl restart streamlit-original && sudo systemctl restart streamlit-enhanced && sudo systemctl reload nginx`

**Option B: Using PowerShell**
1. Open PowerShell
2. Type: `ssh root@46.101.81.65`
3. Enter password
4. Run: `sudo systemctl restart geometrixpro && sudo systemctl restart streamlit-original && sudo systemctl restart streamlit-enhanced && sudo systemctl reload nginx`
5. Type: `exit`

### 6. Test Your Website

1. Clear browser cache: `Ctrl + Shift + Delete`
2. Visit: https://localhost:5000
3. Verify changes are live!

---

## Visual Guide

```
FileZilla Window Layout:

┌─────────────────────────────────────────────────────┐
│  Local site (LEFT)    │  Remote site (RIGHT)       │
│  Your Computer         │  Server (46.101.81.65)    │
├────────────────────────┼────────────────────────────┤
│  Geometallurgy101      │  /var/www/geometrixpro    │
│    ├─ templates/       │    ├─ templates/           │
│    │  ├─ base.html     │    │  ├─ base.html         │
│    │  ├─ dashboard.html│    │  ├─ dashboard.html    │
│    │  └─ ...           │    │  └─ ...               │
│    └─ Geometallurgy... │    └─ Geometallurgy...     │
│                        │                            │
│  ← DRAG FROM HERE      │  → TO HERE                 │
└────────────────────────┴────────────────────────────┘
```

---

## Troubleshooting

**Can't connect?**
- Check your password is correct
- Verify server IP: 46.101.81.65
- Make sure you're using SFTP (not FTP)

**Upload fails?**
- Check file permissions on server
- Make sure you're connected as `root` user
- Verify the path `/var/www/geometrixpro` exists

**Files uploaded but not working?**
- Restart services (Step 5)
- Clear browser cache
- Check server logs

---

**That's it!** FileZilla makes it easy to upload files visually. 🎉

