# 📤 Upload Missing Template Files

## Problem
**Error:** `TemplateNotFound: login.html` and `TemplateNotFound: register.html`

The template files are missing on the server. During fresh deployment, only some templates were uploaded.

---

## ✅ Quick Fix

### Option 1: Use Batch Script (Easiest)
Double-click: **`UPLOAD_ALL_TEMPLATES.bat`**

This will upload all template files automatically.

### Option 2: Manual Upload with PowerShell

Run these commands:

```powershell
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

# Upload critical templates first
scp templates\login.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\register.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\forgot_password.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\reset_password.html root@46.101.81.65:/var/www/geometrixpro/templates/

# Upload other templates
scp templates\pricing.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\consultation.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\subscription_management.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\upgrade_subscription.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\payment_status.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\tool_embedded.html root@46.101.81.65:/var/www/geometrixpro/templates/
scp templates\scheduled_tasks.html root@46.101.81.65:/var/www/geometrixpro/templates/
```

### Option 3: Use FileZilla

1. Connect to `46.101.81.65` (root)
2. Navigate to:
   - **Local:** `C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101\templates`
   - **Remote:** `/var/www/geometrixpro/templates`
3. Upload all `.html` files

---

## 🔧 After Uploading

### Set Permissions
```bash
ssh root@46.101.81.65
sudo chown -R www-data:www-data /var/www/geometrixpro/templates
sudo chmod 644 /var/www/geometrixpro/templates/*.html
```

### Restart Flask (if needed)
```bash
sudo systemctl restart geometrixpro
```

### Verify Files Uploaded
```bash
ls -la /var/www/geometrixpro/templates/
```

Should show all template files including:
- ✅ login.html
- ✅ register.html
- ✅ dashboard.html
- ✅ base.html
- ✅ index.html
- ✅ profile.html
- And all others...

---

## 📋 Required Template Files

**Critical (must have):**
- ✅ login.html
- ✅ register.html
- ✅ base.html
- ✅ dashboard.html
- ✅ index.html
- ✅ profile.html

**Important:**
- forgot_password.html
- reset_password.html
- admin_dashboard.html

**Optional:**
- pricing.html
- consultation.html
- subscription_management.html
- upgrade_subscription.html
- payment_status.html
- tool_embedded.html
- scheduled_tasks.html

---

## ✅ Verification

After uploading:

1. **Check files exist:**
   ```bash
   ssh root@46.101.81.65 "ls -la /var/www/geometrixpro/templates/ | grep html"
   ```

2. **Test website:**
   - Visit: `https://localhost:5000/login`
   - Should see: Login page (not 500 error)

3. **Check logs:**
   ```bash
   ssh root@46.101.81.65 "sudo journalctl -u geometrixpro -n 10 --no-pager"
   ```
   Should show no `TemplateNotFound` errors.

---

**Run the batch script or upload manually, then test your website!** 🎉

