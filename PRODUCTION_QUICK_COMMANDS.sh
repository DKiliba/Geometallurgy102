#!/bin/bash
##############################################################################
# GeoMetrix Pro - Production Deployment Quick Reference
# Copy-paste these commands for quick deployment
##############################################################################

# ═══════════════════════════════════════════════════════════════════════════
# FROM YOUR LOCAL MACHINE (Windows/PowerShell or Linux/Mac)
# ═══════════════════════════════════════════════════════════════════════════

# 1. Navigate to your project directory
cd "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

# 2. Upload files to production server (replace YOUR_SERVER_IP)
scp Geometallurgy101_enhanced.py root@YOUR_SERVER_IP:/var/www/geometrixpro/
scp app.py root@YOUR_SERVER_IP:/var/www/geometrixpro/
scp config.py root@YOUR_SERVER_IP:/var/www/geometrixpro/
scp templates/dashboard.html root@YOUR_SERVER_IP:/var/www/geometrixpro/templates/
scp nginx_production_complete.conf root@YOUR_SERVER_IP:/tmp/
scp .streamlit/config_production.toml root@YOUR_SERVER_IP:/var/www/geometrixpro/.streamlit/config.toml
scp deploy_production.sh root@YOUR_SERVER_IP:/tmp/

# 3. SSH into your server
ssh root@YOUR_SERVER_IP

# ═══════════════════════════════════════════════════════════════════════════
# ON PRODUCTION SERVER (After SSH)
# ═══════════════════════════════════════════════════════════════════════════

# 4. Navigate to project directory
cd /var/www/geometrixpro

# 5. Make deployment script executable
chmod +x /tmp/deploy_production.sh

# 6. Run automated deployment script
sudo /tmp/deploy_production.sh

# ═══════════════════════════════════════════════════════════════════════════
# MANUAL DEPLOYMENT (If you prefer step-by-step)
# ═══════════════════════════════════════════════════════════════════════════

# Create backup
BACKUP_DIR="backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR
cp Geometallurgy101_enhanced.py $BACKUP_DIR/ 2>/dev/null || echo "No existing file"
cp app.py $BACKUP_DIR/
cp config.py $BACKUP_DIR/
cp templates/dashboard.html $BACKUP_DIR/

# Verify Python syntax
python3 -m py_compile Geometallurgy101_enhanced.py

# Update Nginx config
sudo cp /tmp/nginx_production_complete.conf /etc/nginx/sites-available/geometrixpro
sudo nginx -t
sudo ln -sf /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-enabled/

# Create systemd service for Original Tool (8501)
sudo tee /etc/systemd/system/streamlit-original.service > /dev/null <<'EOF'
[Unit]
Description=GeoMetrix Pro - Original Tool (Port 8501)
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/streamlit run Geometallurgy101_enhanced.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Create systemd service for Enhanced Tool (8502)
sudo tee /etc/systemd/system/streamlit-enhanced.service > /dev/null <<'EOF'
[Unit]
Description=GeoMetrix Pro - Enhanced Tool (Port 8502)
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/streamlit run Geometallurgy101_enhanced.py --server.port 8502 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Create systemd service for Flask App
sudo tee /etc/systemd/system/geometrixpro.service > /dev/null <<'EOF'
[Unit]
Description=GeoMetrix Pro Flask Application
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/geometrixpro
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
Environment="FLASK_ENV=production"
ExecStart=/usr/local/bin/gunicorn --workers 4 --bind 127.0.0.1:5000 app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Set permissions
sudo chown -R www-data:www-data /var/www/geometrixpro
sudo chmod -R 755 /var/www/geometrixpro

# Enable and start services
sudo systemctl daemon-reload
sudo systemctl enable streamlit-original streamlit-enhanced geometrixpro nginx
sudo systemctl start streamlit-original streamlit-enhanced geometrixpro
sudo systemctl reload nginx

# Check status
sudo systemctl status streamlit-original --no-pager
sudo systemctl status streamlit-enhanced --no-pager
sudo systemctl status geometrixpro --no-pager

# ═══════════════════════════════════════════════════════════════════════════
# SSL CERTIFICATE SETUP (One-time only for new subdomain)
# ═══════════════════════════════════════════════════════════════════════════

# Install Certbot (if not installed)
sudo apt update
sudo apt install certbot python3-certbot-nginx -y

# Obtain SSL certificate for enhanced subdomain
sudo certbot --nginx -d enhanced.geometrixpro.com

# Verify certificates
sudo certbot certificates

# Auto-renewal test
sudo certbot renew --dry-run

# ═══════════════════════════════════════════════════════════════════════════
# TESTING & VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════

# Test local connectivity
curl -I http://localhost:5000     # Flask App
curl -I http://localhost:8501     # Original Tool
curl -I http://localhost:8502     # Enhanced Tool

# Check DNS resolution
nslookup enhanced.geometrixpro.com

# Test production URLs (from browser or curl)
curl -I https://app.geometrixpro.com
curl -I https://tool.geometrixpro.com
curl -I https://enhanced.geometrixpro.com

# ═══════════════════════════════════════════════════════════════════════════
# MONITORING & LOGS
# ═══════════════════════════════════════════════════════════════════════════

# View logs (real-time)
sudo journalctl -u streamlit-original -f     # Original Tool logs
sudo journalctl -u streamlit-enhanced -f     # Enhanced Tool logs
sudo journalctl -u geometrixpro -f           # Flask App logs
sudo tail -f /var/log/nginx/error.log        # Nginx error logs
sudo tail -f /var/log/nginx/access.log       # Nginx access logs

# View last 50 log lines
sudo journalctl -u streamlit-enhanced -n 50 --no-pager

# ═══════════════════════════════════════════════════════════════════════════
# RESTART SERVICES (When updating code)
# ═══════════════════════════════════════════════════════════════════════════

# Restart individual service
sudo systemctl restart streamlit-enhanced

# Restart all services
sudo systemctl restart streamlit-original streamlit-enhanced geometrixpro nginx

# Stop all services
sudo systemctl stop streamlit-original streamlit-enhanced geometrixpro

# ═══════════════════════════════════════════════════════════════════════════
# TROUBLESHOOTING
# ═══════════════════════════════════════════════════════════════════════════

# Check service status
sudo systemctl status streamlit-enhanced --no-pager

# Check if port is in use
sudo netstat -tulpn | grep 8502
sudo lsof -i :8502

# Kill process on port
sudo fuser -k 8502/tcp

# Test Nginx configuration
sudo nginx -t

# Reload Nginx without downtime
sudo systemctl reload nginx

# Check disk space
df -h

# Check memory usage
free -h

# Check running processes
ps aux | grep streamlit

# ═══════════════════════════════════════════════════════════════════════════
# ROLLBACK (If something goes wrong)
# ═══════════════════════════════════════════════════════════════════════════

cd /var/www/geometrixpro

# List backups
ls -d backup_*/

# Restore from backup (replace TIMESTAMP)
BACKUP_DIR="backup_TIMESTAMP"
cp $BACKUP_DIR/Geometallurgy101_enhanced.py .
cp $BACKUP_DIR/app.py .
cp $BACKUP_DIR/config.py .
cp $BACKUP_DIR/dashboard.html templates/

# Restart services
sudo systemctl restart streamlit-original streamlit-enhanced geometrixpro nginx

# ═══════════════════════════════════════════════════════════════════════════
# ENVIRONMENT VARIABLES (.env file)
# ═══════════════════════════════════════════════════════════════════════════

# Edit .env file
sudo nano /var/www/geometrixpro/.env

# Add these lines:
cat > /var/www/geometrixpro/.env <<'EOF'
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your-super-secret-key-change-this
DOMAIN_NAME=geometrixpro.com
SITE_URL=https://geometrixpro.com
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=admin@geometrixpro.com
MAIL_PASSWORD=your-email-password
SUPPORT_EMAIL=admin@geometrixpro.com
ADMIN_EMAIL=admin@geometrixpro.com
BUSINESS_EMAIL=admin@geometrixpro.com
DATABASE_URL=sqlite:///users.db
EOF

# Set correct permissions
sudo chmod 600 /var/www/geometrixpro/.env
sudo chown www-data:www-data /var/www/geometrixpro/.env

# ═══════════════════════════════════════════════════════════════════════════
# FIREWALL (If using UFW)
# ═══════════════════════════════════════════════════════════════════════════

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow SSH (IMPORTANT - don't lock yourself out!)
sudo ufw allow 22/tcp

# Enable firewall
sudo ufw enable

# Check status
sudo ufw status

# ═══════════════════════════════════════════════════════════════════════════
# PRODUCTION URLS (After Deployment)
# ═══════════════════════════════════════════════════════════════════════════

# Test these URLs in your browser:
# 🌐 Main Dashboard: https://app.geometrixpro.com
# ⚙️  Original Tool:  https://tool.geometrixpro.com
# ⚡ Enhanced Tool:  https://enhanced.geometrixpro.com

# ═══════════════════════════════════════════════════════════════════════════
# PERFORMANCE OPTIMIZATION (Optional)
# ═══════════════════════════════════════════════════════════════════════════

# Enable Nginx gzip compression (already in config)
# Increase Gunicorn workers for Flask (already set to 4)
# Monitor resource usage
htop

# ═══════════════════════════════════════════════════════════════════════════
# SECURITY HARDENING (Recommended)
# ═══════════════════════════════════════════════════════════════════════════

# Disable root SSH login (after setting up sudo user)
# sudo nano /etc/ssh/sshd_config
# Set: PermitRootLogin no
# sudo systemctl restart sshd

# Keep system updated
sudo apt update && sudo apt upgrade -y

# Install fail2ban for brute force protection
sudo apt install fail2ban -y
sudo systemctl enable fail2ban
sudo systemctl start fail2ban

##############################################################################
# END OF QUICK COMMANDS
##############################################################################

