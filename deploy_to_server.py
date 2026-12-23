#!/usr/bin/env python3
"""
Automated Deployment Script for Geometrix Pro
This script will help you deploy your Flask app to DigitalOcean
"""

import subprocess
import os
import sys
from pathlib import Path

def run_command(command, description):
    """Run a command and show the result"""
    print(f"\n🔧 {description}")
    print(f"Running: {command}")
    print("-" * 50)
    
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Success: {description}")
            if result.stdout:
                print(result.stdout)
        else:
            print(f"❌ Error: {description}")
            if result.stderr:
                print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def upload_files_to_server():
    """Upload files to the server"""
    print("📁 UPLOADING FILES TO SERVER")
    print("=" * 40)
    
    # Get current directory
    current_dir = os.getcwd()
    server_ip = "46.101.81.65"
    
    print(f"Current directory: {current_dir}")
    print(f"Server IP: {server_ip}")
    
    # Create upload command
    upload_command = f'scp -r "{current_dir}" root@{server_ip}:/var/www/geometrixpro/'
    
    print(f"\n🚀 Upload command:")
    print(f"{upload_command}")
    
    print(f"\n📋 To upload your files, run this command in your terminal:")
    print(f"scp -r \"{current_dir}\" root@46.101.81.65:/var/www/geometrixpro/")
    
    return True

def generate_server_setup_script():
    """Generate a script to run on the server"""
    script_content = '''#!/bin/bash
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
'''
    
    with open('server_setup.sh', 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    print("✅ Created server_setup.sh script")
    return True

def main():
    """Main deployment function"""
    print("🚀 GEOMETRIX PRO - AUTOMATED DEPLOYMENT")
    print("=" * 50)
    print("Server IP: 46.101.81.65")
    print("Domain: app.geometrixpro.com")
    print("=" * 50)
    
    # Generate server setup script
    generate_server_setup_script()
    
    # Show upload instructions
    upload_files_to_server()
    
    print("\n🎯 DEPLOYMENT STEPS:")
    print("=" * 30)
    
    steps = [
        "1. Connect to your server: ssh root@46.101.81.65",
        "2. Upload the setup script: scp server_setup.sh root@46.101.81.65:/root/",
        "3. Run the setup script: bash server_setup.sh",
        "4. Upload your Flask app: scp -r . root@46.101.81.65:/var/www/geometrixpro/",
        "5. Start your app: systemctl start geometrixpro",
        "6. Configure DNS in Namecheap: app → 46.101.81.65",
        "7. Install SSL: certbot --nginx -d app.geometrixpro.com"
    ]
    
    for step in steps:
        print(f"   {step}")
    
    print(f"\n📁 FILES CREATED:")
    print(f"   • server_setup.sh - Run this on your server")
    print(f"   • deploy_to_server.py - This script")
    
    print(f"\n✅ Ready to deploy!")
    print(f"🚀 Follow the steps above to get your website live!")

if __name__ == "__main__":
    main()


