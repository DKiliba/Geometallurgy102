# 🚀 Deploy Your Flask App - Next Steps

**Status**: ✅ Server setup complete!  
**Next**: Deploy your Flask application  
**Goal**: Get your website live at localhost:5000

## 🎯 **Step 1: Create App Directory (On Server)**

### **Run these commands on your server:**
```bash
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro
```

### **What it does:**
- Creates directory for your Flask app
- Changes to that directory

## 🐍 **Step 2: Set Up Python Environment (On Server)**

### **Run these commands on your server:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### **What it does:**
- Creates virtual environment
- Activates virtual environment

### **Expected output:**
```
(venv) root@your-droplet-name:/var/www/geometrixpro#
```

## 📦 **Step 3: Install Python Dependencies (On Server)**

### **Run this command on your server:**
```bash
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog
```

### **What it installs:**
- All Python packages your Flask app needs

## 📁 **Step 4: Upload Your Flask App (From Local Computer)**

### **Open a NEW terminal window on your local computer:**
```bash
scp -r . root@46.101.81.65:/var/www/geometrixpro/
```

### **What it does:**
- Uploads your entire Flask app to the server
- Copies all files from your local directory

## ⚙️ **Step 5: Configure Nginx (On Server)**

### **Create Nginx configuration:**
```bash
nano /etc/nginx/sites-available/geometrixpro
```

### **Add this configuration:**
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

### **Save and exit:**
- **Press**: `Ctrl + X`
- **Press**: `Y`
- **Press**: `Enter`

### **Enable the site:**
```bash
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
```

## 🚀 **Step 6: Create Systemd Service (On Server)**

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

### **Start the service:**
```bash
systemctl daemon-reload
systemctl start geometrixpro
systemctl enable geometrixpro
systemctl status geometrixpro
```

## 🌐 **Step 7: Configure DNS in Namecheap**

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

### **Wait for DNS propagation:**
- **Time**: 5-30 minutes
- **Test**: `nslookup localhost:5000`

## 🔒 **Step 8: Install SSL Certificate (On Server)**

### **Get SSL certificate:**
```bash
certbot --nginx -d localhost:5000
```

### **Follow the prompts:**
- Enter email: `admin@localhost`
- Agree to terms: `A`
- Share email: `N`
- Redirect HTTP to HTTPS: `2`

## 🧪 **Step 9: Test Your Website**

### **Test commands:**
```bash
# Test Flask app
curl http://localhost:5000

# Test Nginx
curl http://localhost

# Test SSL
curl -I https://localhost:5000

# Test DNS
nslookup localhost:5000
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

### **Local Commands:**
```bash
# Upload files
scp -r . root@46.101.81.65:/var/www/geometrixpro/

# Connect to server
ssh root@46.101.81.65
```

## 🚀 **You're Almost Done!**

**Follow these steps and your website will be live at https://localhost:5000!**

**Start with Step 1: Create app directory on your server! 🎉**


