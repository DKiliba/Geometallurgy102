# 🚀 DANALYTICA v2.0 - Website Deployment Guide

## ✅ What's Updated

Your Flask website has been updated to launch the **mobile-responsive, touch-optimized** Streamlit app:

- ✅ **Mobile-Responsive Design** - Works perfectly on phones, tablets, and desktops
- ✅ **Touch-Optimized** - All buttons, tabs, and inputs are touch-friendly
- ✅ **Big Tech UI/UX** - Professional styling (OpenAI/Meta/Grok quality)
- ✅ **PWA-Ready** - Users can install it like a native app
- ✅ **Session Persistence** - Data doesn't disappear on refresh
- ✅ **Advanced Analytics** - Forecasting, statistics, time series, ML models

---

## 📁 Files Updated

1. **`app.py`** - Flask application (updated to launch enhanced Streamlit)
2. **`Geometallurgy101_enhanced.py`** - Mobile-responsive Streamlit app
3. **`requirements.txt`** - All dependencies organized and documented

---

## 🖥️ Local Testing (Before Deployment)

### Step 1: Stop Any Running Processes
```bash
# Windows PowerShell
Get-Process streamlit -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.Path -like "*flask*"} | Stop-Process -Force
```

### Step 2: Install/Update Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run Flask Locally
```bash
# Development mode
python app.py

# OR with environment variables
set FLASK_APP=app.py
set FLASK_ENV=development
flask run
```

### Step 4: Test the Tool
1. Open browser: `http://localhost:5000`
2. Login to your account
3. Click "Launch Tool" button
4. Verify Streamlit opens at `http://localhost:8501`
5. **Test on mobile**: Open DevTools (Ctrl+Shift+I) → Toggle device toolbar → Test on different devices

---

## 🌐 Deployment Options

### **Option 1: Cloud Platform (Recommended)**

#### **A. Heroku (Easiest for Flask + Streamlit)**

**Cost:** $7-25/month (Eco/Basic Dynos)

**Steps:**

1. **Create `Procfile` in your project root:**
```bash
web: gunicorn app:app --timeout 120
```

2. **Create `runtime.txt`:**
```
python-3.11.5
```

3. **Deploy:**
```bash
# Install Heroku CLI
# Windows: Download from https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Create app
heroku create geometrix-pro

# Add buildpacks
heroku buildpacks:add heroku/python

# Deploy
git add .
git commit -m "Deploy DANALYTICA v2.0 with mobile support"
git push heroku master

# Open your app
heroku open
```

4. **Set environment variables:**
```bash
heroku config:set FLASK_SECRET_KEY=your-secret-key-here
heroku config:set DATABASE_URL=your-database-url
```

---

#### **B. DigitalOcean App Platform**

**Cost:** $5-12/month (Basic/Professional)

**Steps:**

1. Push code to GitHub
2. Go to [DigitalOcean App Platform](https://cloud.digitalocean.com/apps)
3. Click "Create App"
4. Connect your GitHub repository
5. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Run Command:** `gunicorn app:app --bind 0.0.0.0:8080`
   - **Environment Variables:** Add your secrets
6. Deploy!

---

#### **C. AWS Elastic Beanstalk**

**Cost:** ~$15-30/month (t3.small instance)

**Steps:**

1. **Install EB CLI:**
```bash
pip install awsebcli
```

2. **Initialize:**
```bash
eb init -p python-3.11 geometrix-pro
```

3. **Create environment:**
```bash
eb create geometrix-pro-env
```

4. **Deploy:**
```bash
eb deploy
```

5. **Open app:**
```bash
eb open
```

---

#### **D. Render.com (Free Tier Available!)**

**Cost:** FREE for basic, $7/month for Pro

**Steps:**

1. Push code to GitHub
2. Go to [Render.com](https://render.com)
3. Click "New" → "Web Service"
4. Connect GitHub repo
5. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment:** Python 3
6. Add environment variables
7. Deploy!

---

### **Option 2: VPS (Virtual Private Server)**

#### **A. DigitalOcean Droplet**

**Cost:** $6-12/month

**Steps:**

1. **Create Droplet:**
   - Ubuntu 22.04 LTS
   - At least 2GB RAM
   - SSH access

2. **SSH into server:**
```bash
ssh root@your-server-ip
```

3. **Install dependencies:**
```bash
# Update system
apt update && apt upgrade -y

# Install Python & pip
apt install python3 python3-pip python3-venv nginx -y

# Install supervisor (for process management)
apt install supervisor -y
```

4. **Upload your code:**
```bash
# On your local machine
scp -r C:/Users/KILIBA/OneDrive/Desktop/cursor/Geometallurgy101 root@your-server-ip:/var/www/
```

5. **Set up virtual environment:**
```bash
cd /var/www/Geometallurgy101
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

6. **Configure Supervisor:**

Create `/etc/supervisor/conf.d/geometrix.conf`:
```ini
[program:geometrix-flask]
directory=/var/www/Geometallurgy101
command=/var/www/Geometallurgy101/venv/bin/gunicorn app:app --bind 0.0.0.0:5000 --workers 4
autostart=true
autorestart=true
stderr_logfile=/var/log/geometrix/flask.err.log
stdout_logfile=/var/log/geometrix/flask.out.log

[program:geometrix-streamlit]
directory=/var/www/Geometallurgy101
command=/var/www/Geometallurgy101/venv/bin/streamlit run Geometallurgy101_enhanced.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
autostart=true
autorestart=true
stderr_logfile=/var/log/geometrix/streamlit.err.log
stdout_logfile=/var/log/geometrix/streamlit.out.log
```

7. **Create log directory:**
```bash
mkdir -p /var/log/geometrix
```

8. **Start services:**
```bash
supervisorctl reread
supervisorctl update
supervisorctl start geometrix-flask
supervisorctl start geometrix-streamlit
```

9. **Configure Nginx:**

Create `/etc/nginx/sites-available/geometrix`:
```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    # Flask app
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Streamlit app
    location /tool {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }

    # WebSocket support for Streamlit
    location /_stcore/stream {
        proxy_pass http://127.0.0.1:8501/_stcore/stream;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
```

10. **Enable site:**
```bash
ln -s /etc/nginx/sites-available/geometrix /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

11. **Set up SSL (HTTPS):**
```bash
apt install certbot python3-certbot-nginx -y
certbot --nginx -d your-domain.com -d www.your-domain.com
```

---

### **Option 3: Docker (Most Professional)**

#### **Create `Dockerfile`:**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose ports
EXPOSE 5000 8501

# Start both Flask and Streamlit
CMD ["sh", "-c", "gunicorn app:app --bind 0.0.0.0:5000 & streamlit run Geometallurgy101_enhanced.py --server.port 8501 --server.address 0.0.0.0 --server.headless true"]
```

#### **Create `docker-compose.yml`:**

```yaml
version: '3.8'

services:
  geometrix:
    build: .
    ports:
      - "5000:5000"
      - "8501:8501"
    environment:
      - FLASK_SECRET_KEY=${FLASK_SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
    restart: unless-stopped
    volumes:
      - ./data:/app/data
```

#### **Deploy:**

```bash
# Build
docker-compose build

# Run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## 🔒 Security Checklist

Before deploying to production:

- [ ] Set strong `SECRET_KEY` in Flask config
- [ ] Use environment variables for sensitive data
- [ ] Enable HTTPS/SSL certificate
- [ ] Set up database backups
- [ ] Configure firewall rules
- [ ] Update all dependencies to latest secure versions
- [ ] Add rate limiting to prevent abuse
- [ ] Set up monitoring and error tracking (Sentry, LogRocket)
- [ ] Create automated backups
- [ ] Test on mobile devices (iOS, Android)

---

## 📊 Monitoring & Analytics

### **Add Google Analytics:**

In your Flask templates, add:
```html
<!-- Google Analytics -->
<script async src="https://www.googletagmanager.com/gtag/js?id=YOUR-GA-ID"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'YOUR-GA-ID');
</script>
```

### **Server Monitoring:**

- **Uptime monitoring:** UptimeRobot (free)
- **Performance monitoring:** New Relic, Datadog
- **Error tracking:** Sentry (free tier available)
- **Log management:** Papertrail, Loggly

---

## 💰 Monetization Integration

### **Add Stripe Payment:**

```python
# In your Flask app
import stripe

stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

@app.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': 'DANALYTICA - Professional Plan',
                    },
                    'unit_amount': 4900,  # $49.00
                    'recurring': {
                        'interval': 'month',
                    },
                },
                'quantity': 1,
            }],
            mode='subscription',
            success_url=url_for('success', _external=True),
            cancel_url=url_for('cancel', _external=True),
        )
        return jsonify({'id': checkout_session.id})
    except Exception as e:
        return jsonify(error=str(e)), 403
```

---

## 🎯 Custom Domain Setup

1. **Buy domain:** Namecheap, GoDaddy, Google Domains ($12-15/year)
2. **Point to your server:**
   - **A Record:** `@` → Your server IP
   - **A Record:** `www` → Your server IP
3. **Wait for DNS propagation:** 1-24 hours
4. **Set up SSL:** Use Let's Encrypt (free)

---

## 📱 Make it a PWA (Progressive Web App)

Add to your Flask template:

```html
<!-- manifest.json -->
<link rel="manifest" href="/static/manifest.json">
<meta name="theme-color" content="#2563eb">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
```

Create `static/manifest.json`:
```json
{
  "name": "DANALYTICA",
  "short_name": "DANALYTICA",
  "description": "Professional Geometallurgy Analytics Platform",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#2563eb",
  "icons": [
    {
      "src": "/static/icon-192.png",
      "sizes": "192x192",
      "type": "image/png"
    },
    {
      "src": "/static/icon-512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ]
}
```

---

## 🚀 Quick Start Commands

### **Local Development:**
```bash
python app.py
```

### **Production (Gunicorn):**
```bash
gunicorn app:app --workers 4 --bind 0.0.0.0:5000
```

### **Check Streamlit:**
```bash
streamlit run Geometallurgy101_enhanced.py --server.port 8501
```

---

## 📞 Support & Troubleshooting

### **Common Issues:**

**1. Streamlit won't start:**
```bash
# Kill existing processes
pkill -f streamlit
# Clear cache
streamlit cache clear
# Restart
streamlit run Geometallurgy101_enhanced.py
```

**2. Port already in use:**
```bash
# Windows
netstat -ano | findstr :8501
taskkill /PID <PID> /F

# Linux
lsof -ti:8501 | xargs kill -9
```

**3. Dependencies missing:**
```bash
pip install -r requirements.txt --upgrade
```

---

## ✅ Deployment Checklist

- [ ] All dependencies installed
- [ ] Environment variables set
- [ ] Database configured
- [ ] SSL certificate installed
- [ ] Domain pointing to server
- [ ] Firewall configured
- [ ] Backup system in place
- [ ] Monitoring set up
- [ ] Error tracking enabled
- [ ] Mobile responsiveness tested
- [ ] Payment integration tested (if applicable)
- [ ] User authentication working
- [ ] Email notifications working

---

## 🎉 You're Ready!

Your DANALYTICA v2.0 website is now updated with:
- ✅ Mobile-responsive design
- ✅ Touch optimization
- ✅ Professional UI/UX
- ✅ Ready for deployment

Choose your deployment option above and launch your premium analytics platform to the world! 🚀

---

**Need Help?**
- Deploy locally first to test
- Start with free tier (Render.com or Heroku)
- Scale up as you get users
- Monitor performance and optimize

Good luck! 💪
