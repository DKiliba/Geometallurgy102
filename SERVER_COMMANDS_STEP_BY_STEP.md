# 🚀 Server Commands - Step by Step

**Status**: ✅ Connected to server (46.101.81.65)  
**Next**: Run setup commands on your server

## 🎯 **Step 1: Update System**

### **Run this command on your server:**
```bash
apt update && apt upgrade -y
```

### **What it does:**
- Updates package lists
- Upgrades installed packages
- Takes 2-5 minutes

### **Expected output:**
```
Hit:1 http://mirrors.digitalocean.com/ubuntu jammy InRelease
Get:2 http://mirrors.digitalocean.com/ubuntu jammy-updates InRelease
...
Reading package lists... Done
Building dependency tree... Done
Reading state information... Done
```

## 🛠️ **Step 2: Install Required Software**

### **Run this command on your server:**
```bash
apt install python3 python3-pip python3-venv nginx certbot python3-certbot-nginx git -y
```

### **What it installs:**
- **python3**: Python programming language
- **python3-pip**: Package installer for Python
- **python3-venv**: Virtual environment tool
- **nginx**: Web server
- **certbot**: SSL certificate tool
- **python3-certbot-nginx**: Nginx plugin for Certbot
- **git**: Version control system

### **Expected output:**
```
Reading package lists... Done
Building dependency tree... Done
Reading state information... Done
The following NEW packages will be installed:
  python3 python3-pip python3-venv nginx certbot...
```

## 🌐 **Step 3: Start Nginx**

### **Run these commands on your server:**
```bash
systemctl start nginx
systemctl enable nginx
```

### **What it does:**
- **start nginx**: Starts the web server
- **enable nginx**: Makes it start automatically on boot

### **Check if Nginx is running:**
```bash
systemctl status nginx
```

### **Expected output:**
```
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)
     Active: active (running) since...
```

## 📁 **Step 4: Create App Directory**

### **Run these commands on your server:**
```bash
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro
```

### **What it does:**
- Creates directory for your Flask app
- Changes to that directory

## 🐍 **Step 5: Set Up Python Environment**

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

## 📦 **Step 6: Install Python Dependencies**

### **Run this command on your server:**
```bash
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog
```

### **What it installs:**
- All the Python packages your Flask app needs

### **Expected output:**
```
Collecting Flask
  Downloading Flask-2.3.3-py3-none-any.whl (96 kB)
...
Successfully installed Flask-2.3.3 Flask-SQLAlchemy-3.0.5 ...
```

## 🌐 **Step 7: Configure Nginx**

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

## 🚀 **Step 8: Upload Your Flask App**

### **From your local computer (new terminal window):**
```bash
scp -r . root@46.101.81.65:/var/www/geometrixpro/
```

### **What it does:**
- Uploads your entire Flask app to the server

## ⚙️ **Step 9: Create Systemd Service**

### **Run these commands on your server:**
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

## 🧪 **Step 10: Test Your App**

### **Run these commands on your server:**
```bash
# Test Flask app
curl http://localhost:5000

# Test Nginx
curl http://localhost

# Check service status
systemctl status geometrixpro
```

## 🎯 **Next Steps:**

### **1. Configure DNS in Namecheap:**
- Add A record: `app → 46.101.81.65`

### **2. Install SSL Certificate:**
```bash
certbot --nginx -d localhost:5000
```

### **3. Test Your Website:**
- Visit: https://localhost:5000

## 🎉 **Success Indicators:**

### **You'll know it's working when:**
- ✅ All commands run without errors
- ✅ Nginx status shows "active (running)"
- ✅ Flask service status shows "active (running)"
- ✅ curl commands return HTML content
- ✅ Website loads in browser

## 🆘 **Need Help?**

### **Common Commands:**
```bash
# Check service status
systemctl status geometrixpro

# View logs
journalctl -u geometrixpro -f

# Restart service
systemctl restart geometrixpro

# Check Nginx status
systemctl status nginx
```

**Run these commands step by step on your server! 🚀**
