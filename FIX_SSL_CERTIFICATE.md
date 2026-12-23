# 🔒 Fix SSL Certificate Error (ERR_CERT_COMMON_NAME_INVALID)

## Problem
SSL certificate doesn't match `localhost:5000` domain.

---

## ✅ Quick Fix Options

### Option 1: Check Current Certificate
```bash
ssh root@46.101.81.65

# Check if certificate exists
sudo ls -la /etc/letsencrypt/live/localhost:5000/

# Check certificate details
sudo openssl x509 -in /etc/letsencrypt/live/localhost:5000/fullchain.pem -text -noout | grep -A 2 "Subject:"
```

### Option 2: Test HTTP First (Verify Site Works)
Try accessing via HTTP to verify the site works:
- Visit: `http://localhost:5000` (not HTTPS)
- Or: `http://46.101.81.65`

If HTTP works, the issue is only SSL certificate.

### Option 3: Renew/Fix SSL Certificate

**If certificate exists but is wrong:**
```bash
# Renew certificate
sudo certbot renew --dry-run

# If dry-run works, renew for real
sudo certbot renew

# Reload Nginx
sudo systemctl reload nginx
```

**If certificate doesn't exist:**
```bash
# Install certificate for localhost:5000
sudo certbot --nginx -d localhost:5000

# Follow prompts
# Reload Nginx
sudo systemctl reload nginx
```

### Option 4: Check Nginx SSL Configuration
```bash
# Check SSL config in Nginx
sudo grep -A 5 "ssl_certificate" /etc/nginx/sites-available/geometrixpro | head -10

# Verify paths are correct
sudo ls -la /etc/letsencrypt/live/localhost:5000/fullchain.pem
sudo ls -la /etc/letsencrypt/live/localhost:5000/privkey.pem
```

---

## 🔍 Diagnostic Steps

### Step 1: Check Certificate Status
```bash
sudo certbot certificates
```

This shows all certificates and their status.

### Step 2: Check Certificate Validity
```bash
# Check certificate expiry
sudo openssl x509 -in /etc/letsencrypt/live/localhost:5000/fullchain.pem -noout -dates

# Check certificate domain
sudo openssl x509 -in /etc/letsencrypt/live/localhost:5000/fullchain.pem -noout -text | grep "DNS:"
```

### Step 3: Verify Nginx SSL Config
```bash
# Check SSL certificate paths in Nginx config
sudo cat /etc/nginx/sites-available/geometrixpro | grep -A 3 "ssl_certificate"
```

Should show:
```nginx
ssl_certificate /etc/letsencrypt/live/localhost:5000/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/localhost:5000/privkey.pem;
```

---

## 🚀 Complete SSL Fix

If certificate is missing or wrong:

```bash
# 1. Stop Nginx temporarily
sudo systemctl stop nginx

# 2. Get new certificate
sudo certbot certonly --standalone -d localhost:5000

# 3. Start Nginx
sudo systemctl start nginx

# 4. Verify certificate
sudo certbot certificates

# 5. Test Nginx config
sudo nginx -t

# 6. Reload Nginx
sudo systemctl reload nginx
```

---

## 📋 Quick Test (Bypass SSL)

To verify the site works (ignore SSL error):

1. **In Chrome:** Click "Advanced" → "Proceed to localhost:5000 (unsafe)"
2. **Or use HTTP:** Visit `http://localhost:5000` (if HTTP is enabled)

This will confirm the site is working, just SSL needs fixing.

---

## ✅ Verification

After fixing SSL:

1. Visit: `https://localhost:5000`
2. Should see: **Green padlock** (not red warning)
3. Should see: **Flask login page**

---

## 🔧 Alternative: Use HTTP Temporarily

If you need the site working immediately while fixing SSL:

```bash
# Edit Nginx config to allow HTTP
sudo nano /etc/nginx/sites-available/geometrixpro
```

Comment out or remove the HTTPS redirect, allow HTTP access.

---

**Run the diagnostic commands first to see what's wrong with the certificate!** 🔍

