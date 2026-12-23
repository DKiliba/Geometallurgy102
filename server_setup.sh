#!/bin/bash
# Automated Server Setup Script for Geometrix Pro
# Run this script on your DigitalOcean server

echo "🚀 Starting Geometrix Pro Server Setup..."

# Update system
echo "📦 Updating system packages..."
apt update && apt upgrade -y

# Install Python and dependencies
echo "🐍 Installing Python and dependencies..."
apt install python3 python3-pip python3-venv -y

# Install Nginx
echo "🌐 Installing Nginx..."
apt install nginx -y
systemctl start nginx
systemctl enable nginx

# Install SSL certificate tool
echo "🔒 Installing SSL certificate tool..."
apt install certbot python3-certbot-nginx -y

# Install Git
echo "📁 Installing Git..."
apt install git -y

# Create app directory
echo "📂 Creating app directory..."
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro

# Set up Python environment
echo "🐍 Setting up Python environment..."
python3 -m venv venv
source venv/bin/activate

# Install Flask dependencies
echo "📦 Installing Flask dependencies..."
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog

# Create Nginx configuration
echo "🌐 Creating Nginx configuration..."
cat > /etc/nginx/sites-available/geometrixpro << 'EOF'
server {
    listen 80;
    server_name app.geometrixpro.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

# Enable the site
echo "🔗 Enabling Nginx site..."
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# Test Nginx configuration
echo "🧪 Testing Nginx configuration..."
nginx -t

# Reload Nginx
echo "🔄 Reloading Nginx..."
systemctl reload nginx

# Create systemd service
echo "⚙️ Creating systemd service..."
cat > /etc/systemd/system/geometrixpro.service << 'EOF'
[Unit]
Description=Geometrix Pro Flask App
After=network.target

[Service]
User=root
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/var/www/geometrixpro/venv/bin"
ExecStart=/var/www/geometrixpro/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
echo "🔄 Reloading systemd..."
systemctl daemon-reload

echo "✅ Server setup complete!"
echo "🌐 Your server is ready for deployment!"
echo ""
echo "Next steps:"
echo "1. Upload your Flask app files"
echo "2. Start the service: systemctl start geometrixpro"
echo "3. Configure DNS in Namecheap"
echo "4. Install SSL certificate: certbot --nginx -d app.geometrixpro.com"
