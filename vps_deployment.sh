#!/bin/bash
# VPS Deployment Script for geometrixpro.com

echo "🚀 Setting up VPS for geometrixpro.com..."

# Update system
apt update && apt upgrade -y

# Install Python and pip
apt install python3 python3-pip python3-venv -y

# Install Nginx
apt install nginx -y

# Install SSL certificate tool
apt install certbot python3-certbot-nginx -y

# Create application directory
mkdir -p /var/www/geometrixpro
cd /var/www/geometrixpro

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure Nginx
cat > /etc/nginx/sites-available/geometrixpro << EOF
server {
    listen 80;
    server_name app.geometrixpro.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Enable site
ln -s /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx

# Get SSL certificate
certbot --nginx -d app.geometrixpro.com

echo "✅ VPS setup complete!"
echo "🌐 Your Flask app will be available at: https://app.geometrixpro.com"
