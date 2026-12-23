# Quick Guide: Upload Fixed Tool to Website

## Option 1: Use the Automated Script (Recommended)

1. **Run the batch script:**
   ```batch
   UPLOAD_FIXED_TOOL.bat
   ```

2. **Enter your SSH password when prompted**

3. **The script will:**
   - Stop any running tool processes
   - Backup the old file
   - Upload the fixed file
   - Set correct permissions
   - Verify the upload

## Option 2: Manual Upload via PowerShell

Open PowerShell and run these commands:

```powershell
# Set variables
$SERVER_IP = "46.101.81.65"
$REMOTE_PATH = "/var/www/geometrixpro/"
$TOOL_FILE = "Geometallurgy101_enhanced.py"
$LOCAL_PATH = "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101\$TOOL_FILE"

# Stop running processes
ssh root@$SERVER_IP "lsof -ti:8502 | xargs kill -9 2>/dev/null"

# Backup old file
ssh root@$SERVER_IP "sudo mv ${REMOTE_PATH}${TOOL_FILE} ${REMOTE_PATH}${TOOL_FILE}.bak_$(date +%Y%m%d_%H%M%S) 2>/dev/null || true"

# Upload fixed file
scp "$LOCAL_PATH" root@$SERVER_IP:"${REMOTE_PATH}"

# Set permissions
ssh root@$SERVER_IP "sudo chown www-data:www-data ${REMOTE_PATH}${TOOL_FILE}"
ssh root@$SERVER_IP "sudo chmod 644 ${REMOTE_PATH}${TOOL_FILE}"

# Verify
ssh root@$SERVER_IP "ls -l ${REMOTE_PATH}${TOOL_FILE}"
```

## Option 3: Using FileZilla (SFTP)

1. **Connect to server:**
   - Host: `46.101.81.65`
   - Username: `root`
   - Protocol: SFTP
   - Port: 22

2. **Navigate to:** `/var/www/geometrixpro/`

3. **Upload:** `Geometallurgy101_enhanced.py`

4. **Set permissions:**
   - Right-click the file → File permissions
   - Set to: `644`
   - Owner: `www-data`

## After Upload

1. **Go to your website:** https://localhost:5000/login

2. **Login and launch the tool**

3. **The fixed file will be used automatically**

4. **If you want to restart Flask service (optional):**
   ```bash
   ssh root@46.101.81.65 "sudo systemctl restart geometrixpro"
   ```

## What Was Fixed

- ✅ Fixed syntax error at line 1979 (Combo Plot section)
- ✅ Fixed all indentation errors throughout the file
- ✅ Fixed nested if/elif blocks
- ✅ File now compiles successfully

The errors you were seeing when running the tool on your website should now be resolved!

