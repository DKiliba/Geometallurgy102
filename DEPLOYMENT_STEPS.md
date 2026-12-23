# 🚀 Deployment Steps - Your Droplet is Ready!

**Status**: ✅ Droplet created successfully  
**Next**: Deploy your Flask app  
**Time**: 30 minutes  
**Result**: Professional website at localhost:5000

## 🎯 **Step 1: Get Your Server Information**

### **From DigitalOcean Dashboard:**
1. **Find your droplet** in the dashboard
2. **Copy the IP address** (e.g., 123.456.789.012)
3. **Save the password** you used during creation

## 🔧 **Step 2: Connect to Your Server**

### **Open Terminal/Command Prompt:**
```bash
# Connect to your droplet
ssh root@YOUR_SERVER_IP

# Enter your password when prompted
# You should see: root@your-droplet-name:~#
```

### **If Connection Fails:**
- **Check firewall**: DigitalOcean should allow SSH by default
- **Verify IP**: Make sure you copied the correct IP
- **Try again**: Sometimes takes a minute to become available

## 🛠️ **Step 3: Install Required Software**

### **Update System:**
```bash
# Update package lists
apt update

# Upgrade installed packages
apt upgrade -y
```

### **Install Python and Dependencies:**
```bash
# Install Python, pip, and virtual environment
apt install python3 python3-pip python3-venv -y

# Install Nginx (web server)
apt install nginx -y

# Install SSL certificate tool
apt install certbot python3-certbot-nginx -y

# Install Git (for code deployment)
apt install git -y
```

### **Start Services:**
```bash
# Start and enable Nginx
systemctl start nginx
systemctl enable nginx

# Check if Nginx is running
systemctl status nginx
```

## 📁 **Step 4: Deploy Your Flask App**

### **Create App Directory:**
```bash
# Create directory for your app
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro
```

### **Upload Your Flask App:**
```bash
# Option 1: Upload from your local computer
# Use SCP to upload your files
# scp -r /path/to/your/app root@YOUR_SERVER_IP:/var/www/geometrixpro/

# Option 2: Clone from Git (if you have it on GitHub)
# git clone https://github.com/yourusername/geometrixpro.git .

# Option 3: Create files directly on server
# nano app.py
# (Copy your app.py content)
```

### **Set Up Python Environment:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# If requirements.txt doesn't exist, install manually:
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog
```

### **Test Your App:**
```bash
# Run your Flask app to test
python app.py

# You should see: Running on http://127.0.0.1:5000
# Press Ctrl+C to stop
```

## 🌐 **Step 5: Configure Nginx**

### **Create Nginx Configuration:**
```bash
# Create configuration file
nano /etc/nginx/sites-available/geometrixpro
```

### **Add This Configuration:**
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

### **Enable the Site:**
```bash
# Create symbolic link
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/

# Remove default site
rm /etc/nginx/sites-enabled/default

# Test Nginx configuration
nginx -t

# Reload Nginx
systemctl reload nginx
```

## 🔒 **Step 6: Install SSL Certificate**

### **Get SSL Certificate:**
```bash
# Install SSL certificate
certbot --nginx -d localhost:5000

# Follow the prompts:
# - Enter your email address
# - Agree to terms
# - Choose whether to share email with EFF
# - Select redirect option (recommended: 2)
```

### **Test SSL:**
```bash
# Test certificate renewal
certbot renew --dry-run

# Check if SSL is working
curl -I https://localhost:5000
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
   Value: YOUR_DROPLET_IP
   TTL: Automatic
   ```

### **Wait for DNS Propagation:**
- **Time**: 5-30 minutes
- **Test**: `nslookup localhost:5000`

## 🚀 **Step 8: Start Your Application**

### **Create Systemd Service:**
```bash
# Create service file
nano /etc/systemd/system/geometrixpro.service
```

### **Add Service Configuration:**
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

### **Start the Service:**
```bash
# Reload systemd
systemctl daemon-reload

# Start the service
systemctl start geometrixpro

# Enable auto-start
systemctl enable geometrixpro

# Check status
systemctl status geometrixpro
```

## 🧪 **Step 9: Test Everything**

### **Test Checklist:**
- [ ] **Server accessible**: SSH connection works
- [ ] **Flask app running**: Service status shows active
- [ ] **Nginx working**: Configuration test passes
- [ ] **SSL certificate**: HTTPS redirects work
- [ ] **DNS propagation**: Subdomain resolves
- [ ] **Website accessible**: https://localhost:5000 loads

### **Test Commands:**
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

## 🎉 **Success!**

### **Your Professional Setup:**
- **Main website**: localhost (WordPress)
- **Flask app**: localhost:5000 (DigitalOcean)
- **SSL certificates**: Both domains secured
- **Email**: admin@localhost
- **Total cost**: $5/month additional

### **What You've Accomplished:**
- ✅ **Professional domain structure**
- ✅ **Secure HTTPS connection**
- ✅ **Scalable VPS hosting**
- ✅ **Automated SSL renewal**
- ✅ **Production-ready setup**

## 🆘 **Need Help?**

### **Common Issues:**
- **Can't connect**: Check firewall and IP
- **App not loading**: Check service status
- **SSL not working**: Verify DNS propagation
- **Permission errors**: Check file ownership

### **Useful Commands:**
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

**Your professional website is ready to launch! 🚀**
