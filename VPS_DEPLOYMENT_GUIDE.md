# 🚀 VPS Deployment Guide for localhost

**Situation**: WordPress hosting doesn't support Python  
**Solution**: Deploy Flask app on VPS with subdomain  
**Cost**: $5/month additional  
**Result**: Professional setup with minimal cost

## 🎯 **Your Deployment Strategy**

### **Domain Structure:**
- **Main website**: `localhost` (WordPress - marketing/landing)
- **Flask application**: `localhost:5000` (VPS - your Flask app)
- **API**: `api.localhost` (VPS - API endpoints)

### **Why This Works:**
- ✅ **Uses existing WordPress hosting** for main website
- ✅ **Professional subdomain** for Flask application
- ✅ **Minimal additional cost** ($5/month)
- ✅ **Easy to maintain** and scale
- ✅ **Best of both worlds**

## 🏪 **VPS Provider Options**

### **Option 1: DigitalOcean (RECOMMENDED)**
- **Cost**: $5/month
- **Specs**: 1GB RAM, 1 CPU, 25GB SSD
- **Features**: Easy setup, good documentation
- **Website**: digitalocean.com

### **Option 2: Linode**
- **Cost**: $5/month
- **Specs**: 1GB RAM, 1 CPU, 25GB SSD
- **Features**: Reliable, good performance
- **Website**: linode.com

### **Option 3: Vultr**
- **Cost**: $5/month
- **Specs**: 1GB RAM, 1 CPU, 25GB SSD
- **Features**: Fast setup, global locations
- **Website**: vultr.com

### **Option 4: AWS EC2 (Free Tier)**
- **Cost**: $0/month (first year)
- **Specs**: 1GB RAM, 1 CPU, 30GB SSD
- **Features**: Free for 12 months
- **Website**: aws.amazon.com

## 🚀 **Step-by-Step Deployment**

### **Step 1: Create VPS (10 minutes)**
1. **Sign up** with DigitalOcean (or preferred provider)
2. **Create droplet** (VPS instance)
3. **Choose Ubuntu 22.04** (latest LTS)
4. **Select $5/month plan**
5. **Add SSH key** for secure access

### **Step 2: Configure VPS (15 minutes)**
```bash
# Connect to your VPS
ssh root@YOUR_VPS_IP

# Update system
apt update && apt upgrade -y

# Install Python and pip
apt install python3 python3-pip python3-venv -y

# Install Nginx
apt install nginx -y

# Install SSL certificate tool
apt install certbot python3-certbot-nginx -y
```

### **Step 3: Deploy Flask App (20 minutes)**
```bash
# Create application directory
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro

# Upload your Flask app (use SCP or Git)
# scp -r /path/to/your/app root@YOUR_VPS_IP:/var/www/geometrixpro/

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Test your application
python app.py
```

### **Step 4: Configure Nginx (10 minutes)**
```bash
# Create Nginx configuration
nano /etc/nginx/sites-available/geometrixpro

# Add this configuration:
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

# Enable site
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx
```

### **Step 5: Install SSL Certificate (5 minutes)**
```bash
# Get SSL certificate
certbot --nginx -d localhost:5000

# Test auto-renewal
certbot renew --dry-run
```

### **Step 6: Configure DNS (5 minutes)**
1. **Log into Namecheap**
2. **Go to DNS management**
3. **Add A record**:
   ```
   Type: A Record
   Host: app
   Value: YOUR_VPS_IP
   TTL: Automatic
   ```

## 🔧 **Production Configuration**

### **Update Your Flask App:**
```python
# In your app.py, update these settings:
app.config['DOMAIN_NAME'] = 'localhost:5000'
app.config['SITE_URL'] = 'https://localhost:5000'
app.config['ADMIN_EMAIL'] = 'admin@localhost'
app.config['SUPPORT_EMAIL'] = 'support@localhost'
```

### **Environment Variables:**
```bash
# Create .env file on VPS
DOMAIN_NAME=localhost:5000
SITE_URL=https://localhost:5000
ADMIN_EMAIL=admin@localhost
SUPPORT_EMAIL=support@localhost
BUSINESS_EMAIL=payments@localhost
NO_REPLY_EMAIL=noreply@localhost
```

## 🎯 **Alternative: Free PaaS Options**

### **Option 1: Railway (RECOMMENDED)**
- **Cost**: FREE (with limits)
- **Setup**: Connect GitHub repository
- **Domain**: railway.app subdomain
- **Custom domain**: $5/month

### **Option 2: Render**
- **Cost**: FREE (with limits)
- **Setup**: Connect GitHub repository
- **Domain**: render.com subdomain
- **Custom domain**: $7/month

### **Option 3: Heroku**
- **Cost**: $7/month (no free tier)
- **Setup**: Git deployment
- **Domain**: herokuapp.com subdomain
- **Custom domain**: Included

## 💰 **Cost Comparison**

### **VPS Option:**
- **DigitalOcean**: $5/month
- **Total additional cost**: $5/month
- **Full control**: Yes
- **Custom domain**: Yes

### **PaaS Option:**
- **Railway**: $0/month (free tier)
- **Total additional cost**: $0/month
- **Full control**: Limited
- **Custom domain**: $5/month

### **Recommended: VPS ($5/month)**
- **Best value** for money
- **Full control** over server
- **Easy to scale** and maintain
- **Professional setup**

## 🧪 **Testing Your Setup**

### **Test Checklist:**
- [ ] **VPS created** and accessible
- [ ] **Flask app** deployed and running
- [ ] **Nginx** configured and working
- [ ] **SSL certificate** installed
- [ ] **DNS** pointing to VPS
- [ ] **Subdomain** accessible
- [ ] **HTTPS** working
- [ ] **All functionality** tested

### **Test Commands:**
```bash
# Test VPS access
ssh root@YOUR_VPS_IP

# Test Flask app
curl http://localhost:5000

# Test subdomain
curl https://localhost:5000

# Test SSL
openssl s_client -connect localhost:5000:443
```

## 🎉 **Final Result**

### **Your Professional Setup:**
- **Main website**: localhost (WordPress)
- **Flask application**: localhost:5000 (VPS)
- **SSL certificates**: Both domains secured
- **Email**: admin@localhost
- **Total cost**: $5/month additional

### **Benefits:**
- ✅ **Professional domain structure**
- ✅ **WordPress for marketing**
- ✅ **Flask for application**
- ✅ **Minimal additional cost**
- ✅ **Easy to maintain**
- ✅ **Scalable solution**

## 🚀 **Ready to Deploy?**

1. **Choose VPS provider** (DigitalOcean recommended)
2. **Create VPS instance** ($5/month)
3. **Deploy Flask app** to VPS
4. **Configure subdomain** in Namecheap
5. **Install SSL certificate**
6. **Test everything**

**Your professional website is just $5/month away! 🎉**
