# 🔧 Website Not Live - Troubleshooting Guide

**Issue**: Website not loading at https://localhost:5000  
**Goal**: Diagnose and fix the problem  
**Time**: 10-30 minutes

## 🔍 **Step 1: Test DNS Resolution**

### **Run this command on your local computer:**
```bash
nslookup localhost:5000
```

### **Expected result:**
```
Name:    localhost:5000
Address:  46.101.81.65
```

### **If DNS not working:**
- **Wait**: 5-30 minutes for DNS propagation
- **Check**: Namecheap DNS settings
- **Verify**: A record is correct (app → 46.101.81.65)

## 🔧 **Step 2: Check Server Status**

### **Connect to your server:**
```bash
ssh root@46.101.81.65
```

### **Check Flask app status:**
```bash
systemctl status geometrixpro
```

### **Check Nginx status:**
```bash
systemctl status nginx
```

### **Expected results:**
- **Flask app**: active (running)
- **Nginx**: active (running)

## 🧪 **Step 3: Test Locally on Server**

### **Test Flask app:**
```bash
curl http://localhost:5000
```

### **Test Nginx:**
```bash
curl http://localhost
```

### **Expected results:**
- **Both commands**: Should return HTML content
- **No errors**: Should work without issues

## 🆘 **Common Issues & Solutions**

### **Issue 1: DNS Not Propagated**
**Symptoms:**
- `nslookup` returns no results
- Website shows "This site can't be reached"

**Solutions:**
```bash
# Wait for DNS propagation (5-30 minutes)
# Check DNS settings in Namecheap
# Verify A record: app → 46.101.81.65
```

### **Issue 2: Flask App Not Running**
**Symptoms:**
- `systemctl status geometrixpro` shows inactive
- `curl http://localhost:5000` fails

**Solutions:**
```bash
# Start Flask app
systemctl start geometrixpro

# Enable auto-start
systemctl enable geometrixpro

# Check logs
journalctl -u geometrixpro -f

# Restart if needed
systemctl restart geometrixpro
```

### **Issue 3: Nginx Not Running**
**Symptoms:**
- `systemctl status nginx` shows inactive
- `curl http://localhost` fails

**Solutions:**
```bash
# Start Nginx
systemctl start nginx

# Enable auto-start
systemctl enable nginx

# Check logs
journalctl -u nginx -f

# Restart if needed
systemctl restart nginx
```

### **Issue 4: Nginx Not Configured**
**Symptoms:**
- Nginx running but not serving Flask app
- `curl http://localhost` returns default Nginx page

**Solutions:**
```bash
# Check Nginx configuration
nginx -t

# Reload Nginx
systemctl reload nginx

# Check if site is enabled
ls -la /etc/nginx/sites-enabled/

# Enable site if needed
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
```

### **Issue 5: SSL Certificate Not Installed**
**Symptoms:**
- HTTP works but HTTPS doesn't
- Browser shows "Not secure"

**Solutions:**
```bash
# Install SSL certificate
certbot --nginx -d localhost:5000

# Follow prompts:
# - Enter email: admin@localhost
# - Agree to terms: A
# - Share email: N
# - Redirect HTTP to HTTPS: 2
```

## 🔧 **Quick Fix Commands**

### **Restart everything:**
```bash
# Connect to server
ssh root@46.101.81.65

# Restart services
systemctl restart geometrixpro
systemctl restart nginx

# Check status
systemctl status geometrixpro
systemctl status nginx
```

### **Check logs:**
```bash
# Flask app logs
journalctl -u geometrixpro -f

# Nginx logs
journalctl -u nginx -f

# System logs
journalctl -f
```

### **Test locally:**
```bash
# Test Flask app
curl http://localhost:5000

# Test Nginx
curl http://localhost

# Test SSL
curl -I https://localhost:5000
```

## 🎯 **Diagnostic Checklist**

### **DNS Tests:**
- [ ] **DNS resolution**: `nslookup localhost:5000`
- [ ] **Returns correct IP**: 46.101.81.65
- [ ] **DNS propagation**: Wait 5-30 minutes

### **Server Tests:**
- [ ] **Flask app running**: `systemctl status geometrixpro`
- [ ] **Nginx running**: `systemctl status nginx`
- [ ] **Local Flask test**: `curl http://localhost:5000`
- [ ] **Local Nginx test**: `curl http://localhost`

### **Configuration Tests:**
- [ ] **Nginx config**: `nginx -t`
- [ ] **Site enabled**: `ls -la /etc/nginx/sites-enabled/`
- [ ] **SSL certificate**: `certbot certificates`

## 🚀 **Quick Status Check**

### **Run this command on your server:**
```bash
echo "=== Flask App Status ==="
systemctl status geometrixpro --no-pager
echo "=== Nginx Status ==="
systemctl status nginx --no-pager
echo "=== Test Flask App ==="
curl -s http://localhost:5000 | head -5
echo "=== Test Nginx ==="
curl -s http://localhost | head -5
echo "=== Test SSL ==="
curl -I https://localhost:5000 2>/dev/null | head -1
```

## 🎯 **Most Common Issues**

### **1. DNS Not Propagated (Most Common)**
- **Solution**: Wait 5-30 minutes
- **Test**: `nslookup localhost:5000`

### **2. Flask App Not Running**
- **Solution**: `systemctl start geometrixpro`
- **Test**: `curl http://localhost:5000`

### **3. Nginx Not Configured**
- **Solution**: Check Nginx configuration
- **Test**: `curl http://localhost`

### **4. SSL Certificate Missing**
- **Solution**: `certbot --nginx -d localhost:5000`
- **Test**: `curl -I https://localhost:5000`

## 🎉 **After Fixing Issues**

### **Your website should be:**
- ✅ **Accessible**: https://localhost:5000
- ✅ **Secure**: HTTPS with SSL certificate
- ✅ **Fast**: Nginx serving efficiently
- ✅ **Reliable**: Auto-restart on failure

## 🚀 **Let's Fix This!**

**Start with Step 1: Test DNS resolution**
```bash
nslookup localhost:5000
```

**Let me know what you see and I'll help you fix the specific issue! 🔧**

