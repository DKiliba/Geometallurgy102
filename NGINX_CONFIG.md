# 🌐 Nginx Configuration for localhost

**Status**: ✅ Flask app uploaded successfully!  
**Next**: Configure Nginx to serve your Flask app  
**Goal**: Make your app accessible at localhost:5000

## 🚀 **Step 1: Connect to Your Server**

### **Run this command:**
```bash
ssh root@46.101.81.65
```

## 🔧 **Step 2: Create Nginx Configuration**

### **Run this command on your server:**
```bash
nano /etc/nginx/sites-available/geometrixpro
```

## 📝 **Step 3: Add This Configuration**

### **Copy and paste this entire configuration:**
```nginx
server {
    listen 80;
    server_name localhost:5000;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 💾 **Step 4: Save and Exit**

### **In nano editor:**
1. **Press**: `Ctrl + X`
2. **Press**: `Y`
3. **Press**: `Enter`

## 🔗 **Step 5: Enable the Site**

### **Run these commands on your server:**
```bash
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
```

## 🧪 **Step 6: Test Nginx Configuration**

### **Test if configuration is valid:**
```bash
nginx -t
```

### **Expected output:**
```
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

## 🚀 **Step 7: Create Systemd Service**

### **Create service file:**
```bash
nano /etc/systemd/system/geometrixpro.service
```

### **Add this configuration:**
```ini
[Unit]
Description=DANALYTICA Flask App
After=network.target

[Service]
User=root
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/var/www/geometrixpro/venv/bin"
ExecStart=/var/www/geometrixpro/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

### **Save and exit:**
- **Press**: `Ctrl + X`
- **Press**: `Y`
- **Press**: `Enter`

## ⚙️ **Step 8: Start Your Flask App**

### **Run these commands:**
```bash
systemctl daemon-reload
systemctl start geometrixpro
systemctl enable geometrixpro
systemctl status geometrixpro
```

## 🌐 **Step 9: Configure DNS in Namecheap**

### **Add Subdomain:**
1. **Log into Namecheap**
2. **Go to Domain List**
3. **Find localhost**
4. **Click "Manage" → "Advanced DNS"**
5. **Add A Record:**
   ```
   Type: A Record
   Host: app
   Value: 46.101.81.65
   TTL: Automatic
   ```

## 🔒 **Step 10: Install SSL Certificate**

### **Get SSL certificate:**
```bash
certbot --nginx -d localhost:5000
```

### **Follow the prompts:**
- Enter email: `admin@localhost`
- Agree to terms: `A`
- Share email: `N`
- Redirect HTTP to HTTPS: `2`

## 🧪 **Step 11: Test Your Website**

### **Test commands:**
```bash
# Test Flask app
curl http://localhost:5000

# Test Nginx
curl http://localhost

# Test SSL
curl -I https://localhost:5000
```

### **Test in browser:**
- Visit: https://localhost:5000

## 🎉 **Success Checklist**

### **Your website should be:**
- ✅ **Accessible**: https://localhost:5000
- ✅ **Secure**: SSL certificate installed
- ✅ **Fast**: Nginx serving your app
- ✅ **Reliable**: Auto-restart on failure
- ✅ **Professional**: Custom domain

## 🆘 **Common Issues & Solutions**

### **Issue 1: App not starting**
```bash
# Check service status
systemctl status geometrixpro

# View logs
journalctl -u geometrixpro -f

# Restart service
systemctl restart geometrixpro
```

### **Issue 2: Nginx not working**
```bash
# Check Nginx status
systemctl status nginx

# Test configuration
nginx -t

# Reload Nginx
systemctl reload nginx
```

### **Issue 3: DNS not resolving**
- Wait for DNS propagation (up to 48 hours)
- Check DNS settings in Namecheap

## 🎯 **Quick Reference**

### **Server Commands:**
```bash
# Check service status
systemctl status geometrixpro

# Restart service
systemctl restart geometrixpro

# View logs
journalctl -u geometrixpro -f

# Check Nginx
systemctl status nginx
```

## 🚀 **You're Almost Done!**

**Follow these steps and your website will be live at https://localhost:5000!**

**Start with Step 1: Connect to your server! 🎉**

