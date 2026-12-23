# 🚀 Server Commands for 46.101.81.65

**Your Droplet IP**: 46.101.81.65  
**Next Step**: Connect and deploy your Flask app

## 🔧 **Step 1: Connect to Your Server**

### **Open Terminal/Command Prompt:**
```bash
ssh root@46.101.81.65
```

### **Enter your password when prompted**
You should see: `root@your-droplet-name:~#`

## 🛠️ **Step 2: Install Required Software**

### **Update System:**
```bash
apt update && apt upgrade -y
```

### **Install Python and Dependencies:**
```bash
apt install python3 python3-pip python3-venv -y
```

### **Install Nginx (Web Server):**
```bash
apt install nginx -y
systemctl start nginx
systemctl enable nginx
```

### **Install SSL Certificate Tool:**
```bash
apt install certbot python3-certbot-nginx -y
```

### **Install Git:**
```bash
apt install git -y
```

## 📁 **Step 3: Deploy Your Flask App**

### **Create App Directory:**
```bash
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro
```

### **Upload Your Flask App:**
```bash
# Option 1: Upload from your local computer (run this from your local machine)
scp -r C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101 root@46.101.81.65:/var/www/geometrixpro/

# Option 2: Create files directly on server
nano app.py
# Copy your app.py content here
```

### **Set Up Python Environment:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog
```

### **Test Your App:**
```bash
# Run your Flask app to test
python app.py

# You should see: Running on http://127.0.0.1:5000
# Press Ctrl+C to stop
```

## 🌐 **Step 4: Configure Nginx**

### **Create Nginx Configuration:**
```bash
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

## 🔒 **Step 5: Install SSL Certificate**

### **Get SSL Certificate:**
```bash
certbot --nginx -d localhost:5000
```

### **Follow the prompts:**
- Enter your email address
- Agree to terms (A)
- Choose whether to share email with EFF (N)
- Select redirect option (2)

## 🌐 **Step 6: Configure DNS in Namecheap**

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

## 🚀 **Step 7: Start Your Application**

### **Create Systemd Service:**
```bash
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

## 🧪 **Step 8: Test Everything**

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

### **Your Website Will Be Available At:**
- **Main website**: localhost (WordPress)
- **Flask app**: https://localhost:5000
- **SSL**: Secured with Let's Encrypt
- **Email**: admin@localhost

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

**Your professional website is ready to launch! 🚀**


