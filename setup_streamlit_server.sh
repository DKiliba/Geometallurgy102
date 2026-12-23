#!/bin/bash
# Complete Streamlit Setup Script for Server
# Run this on your DigitalOcean server

set -e  # Exit on error

echo "🚀 GeoMetrix Pro - Streamlit Tool Setup"
echo "========================================"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}❌ Please run as root (use sudo)${NC}"
    exit 1
fi

echo -e "${YELLOW}Step 1: Stopping any existing Streamlit processes...${NC}"
pkill -9 -f "streamlit run" 2>/dev/null || true
fuser -k 8501/tcp 2>/dev/null || true
sleep 2
echo -e "${GREEN}✅ Done${NC}"
echo ""

echo -e "${YELLOW}Step 2: Backing up current Nginx config...${NC}"
if [ -f /etc/nginx/sites-available/geometrixpro ]; then
    cp /etc/nginx/sites-available/geometrixpro /etc/nginx/sites-available/geometrixpro.backup.$(date +%Y%m%d_%H%M%S)
    echo -e "${GREEN}✅ Backup created${NC}"
else
    echo -e "${YELLOW}⚠️  No existing config found${NC}"
fi
echo ""

echo -e "${YELLOW}Step 3: Creating new Nginx configuration...${NC}"
cat > /etc/nginx/sites-available/geometrixpro << 'ENDOFNGINX'
# Flask App
server {
    listen 80;
    server_name app.geometrixpro.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name app.geometrixpro.com;
    
    ssl_certificate /etc/letsencrypt/live/app.geometrixpro.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.geometrixpro.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }
}

# Streamlit Tool (HTTP only - SSL will be added by Certbot)
server {
    listen 80;
    server_name tool.geometrixpro.com;
    
    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_buffering off;
    }
}
ENDOFNGINX

echo -e "${GREEN}✅ Nginx config created${NC}"
echo ""

echo -e "${YELLOW}Step 4: Testing Nginx configuration...${NC}"
if nginx -t; then
    echo -e "${GREEN}✅ Nginx config is valid${NC}"
else
    echo -e "${RED}❌ Nginx config has errors. Restoring backup...${NC}"
    cp /etc/nginx/sites-available/geometrixpro.backup.$(date +%Y%m%d)* /etc/nginx/sites-available/geometrixpro 2>/dev/null || true
    exit 1
fi
echo ""

echo -e "${YELLOW}Step 5: Reloading Nginx...${NC}"
systemctl reload nginx
echo -e "${GREEN}✅ Nginx reloaded${NC}"
echo ""

echo -e "${YELLOW}Step 6: Restarting Flask app...${NC}"
systemctl restart geometrixpro
sleep 3
if systemctl is-active --quiet geometrixpro; then
    echo -e "${GREEN}✅ Flask app is running${NC}"
else
    echo -e "${RED}❌ Flask app failed to start${NC}"
    echo "Check logs with: journalctl -u geometrixpro -n 50"
fi
echo ""

echo "========================================"
echo -e "${GREEN}🎉 Setup Complete!${NC}"
echo "========================================"
echo ""
echo "📋 Next Steps:"
echo ""
echo "1. Add DNS record in Namecheap:"
echo "   Type: A Record"
echo "   Host: tool"
echo "   Value: $(curl -s ifconfig.me)"
echo ""
echo "2. Wait 10 minutes for DNS to propagate"
echo ""
echo "3. Install SSL certificate:"
echo "   certbot --nginx -d tool.geometrixpro.com"
echo ""
echo "4. Test your sites:"
echo "   https://app.geometrixpro.com"
echo "   https://tool.geometrixpro.com (after DNS + SSL)"
echo ""
echo "📊 Status:"
echo "   Flask: $(systemctl is-active geometrixpro)"
echo "   Nginx: $(systemctl is-active nginx)"
echo ""
echo "🔍 View logs:"
echo "   journalctl -u geometrixpro -f"
echo ""

