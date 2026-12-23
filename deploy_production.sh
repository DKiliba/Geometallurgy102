#!/bin/bash

##############################################################################
# GeoMetrix Pro - Automated Production Deployment Script
# This script automates the deployment of both Original and Enhanced tools
# with professional domain-based routing
##############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="/var/www/geometrixpro"
BACKUP_DIR="$PROJECT_DIR/backup_$(date +%Y%m%d_%H%M%S)"
NGINX_CONFIG="/etc/nginx/sites-available/geometrixpro"

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_header() {
    echo ""
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    echo ""
}

# Check if running as root or with sudo
if [[ $EUID -ne 0 ]]; then
   print_error "This script must be run as root or with sudo"
   exit 1
fi

print_header "🔋 GeoMetrix Pro - Production Deployment Starting..."

# Step 1: Verify prerequisites
print_header "Step 1: Verifying Prerequisites"

# Check if project directory exists
if [ ! -d "$PROJECT_DIR" ]; then
    print_error "Project directory $PROJECT_DIR does not exist!"
    exit 1
fi
print_success "Project directory found"

# Check if required commands exist
commands=("nginx" "systemctl" "certbot" "python3" "streamlit" "gunicorn")
for cmd in "${commands[@]}"; do
    if command -v $cmd &> /dev/null; then
        print_success "$cmd is installed"
    else
        print_error "$cmd is not installed. Please install it first."
        exit 1
    fi
done

# Step 2: Create backup
print_header "Step 2: Creating Backup"

mkdir -p "$BACKUP_DIR"
print_info "Backup directory: $BACKUP_DIR"

cd "$PROJECT_DIR"

# Backup files
files_to_backup=("Geometallurgy101_enhanced.py" "app.py" "config.py" "templates/dashboard.html")
for file in "${files_to_backup[@]}"; do
    if [ -f "$file" ]; then
        cp "$file" "$BACKUP_DIR/"
        print_success "Backed up: $file"
    else
        print_warning "File not found (will be created): $file"
    fi
done

# Backup Nginx config
if [ -f "$NGINX_CONFIG" ]; then
    cp "$NGINX_CONFIG" "$BACKUP_DIR/nginx_config.conf"
    print_success "Backed up Nginx configuration"
fi

# Step 3: Verify Python syntax of Streamlit file
print_header "Step 3: Verifying Python Syntax"

if [ -f "$PROJECT_DIR/Geometallurgy101_enhanced.py" ]; then
    if python3 -m py_compile "$PROJECT_DIR/Geometallurgy101_enhanced.py"; then
        print_success "Streamlit file syntax is valid"
    else
        print_error "Streamlit file has syntax errors!"
        exit 1
    fi
else
    print_error "Geometallurgy101_enhanced.py not found!"
    exit 1
fi

# Step 4: Check DNS configuration
print_header "Step 4: Checking DNS Configuration"

domains=("geometrixpro.com" "app.geometrixpro.com" "tool.geometrixpro.com" "enhanced.geometrixpro.com")
for domain in "${domains[@]}"; do
    if nslookup "$domain" > /dev/null 2>&1; then
        print_success "$domain resolves correctly"
    else
        print_warning "$domain does not resolve (check DNS settings)"
    fi
done

# Step 5: Stop existing services
print_header "Step 5: Stopping Existing Services"

services=("streamlit-original" "streamlit-enhanced" "geometrixpro")
for service in "${services[@]}"; do
    if systemctl is-active --quiet "$service"; then
        systemctl stop "$service"
        print_success "Stopped $service"
    else
        print_info "$service is not running"
    fi
done

# Kill any stray streamlit processes
pkill -f streamlit || true
print_success "Killed any stray Streamlit processes"

sleep 3

# Step 6: Create systemd service files
print_header "Step 6: Creating/Updating Systemd Services"

# Original Tool Service (Port 8501)
cat > /etc/systemd/system/streamlit-original.service <<'EOF'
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
print_success "Created streamlit-original.service"

# Enhanced Tool Service (Port 8502)
cat > /etc/systemd/system/streamlit-enhanced.service <<'EOF'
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
print_success "Created streamlit-enhanced.service"

# Flask App Service
cat > /etc/systemd/system/geometrixpro.service <<'EOF'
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
print_success "Created geometrixpro.service"

# Step 7: Update Nginx configuration
print_header "Step 7: Updating Nginx Configuration"

if [ -f "/tmp/nginx_production_complete.conf" ]; then
    cp /tmp/nginx_production_complete.conf "$NGINX_CONFIG"
    print_success "Copied new Nginx configuration"
else
    print_warning "Nginx config not found in /tmp. Please copy nginx_production_complete.conf manually"
fi

# Test Nginx configuration
if nginx -t; then
    print_success "Nginx configuration is valid"
else
    print_error "Nginx configuration test failed!"
    print_info "Restoring backup..."
    cp "$BACKUP_DIR/nginx_config.conf" "$NGINX_CONFIG"
    nginx -t
    exit 1
fi

# Step 8: Set proper permissions
print_header "Step 8: Setting Permissions"

chown -R www-data:www-data "$PROJECT_DIR"
chmod -R 755 "$PROJECT_DIR"
print_success "Set correct permissions"

# Step 9: Reload systemd and enable services
print_header "Step 9: Enabling Services"

systemctl daemon-reload
print_success "Reloaded systemd"

for service in "streamlit-original" "streamlit-enhanced" "geometrixpro" "nginx"; do
    systemctl enable "$service"
    print_success "Enabled $service"
done

# Step 10: Start all services
print_header "Step 10: Starting All Services"

systemctl start streamlit-original
print_success "Started Original Tool (Port 8501)"

systemctl start streamlit-enhanced
print_success "Started Enhanced Tool (Port 8502)"

systemctl start geometrixpro
print_success "Started Flask App (Port 5000)"

systemctl reload nginx
print_success "Reloaded Nginx"

sleep 5

# Step 11: Verify services are running
print_header "Step 11: Verifying Services"

all_services_ok=true

for service in "streamlit-original" "streamlit-enhanced" "geometrixpro" "nginx"; do
    if systemctl is-active --quiet "$service"; then
        print_success "$service is running"
    else
        print_error "$service failed to start!"
        systemctl status "$service" --no-pager
        all_services_ok=false
    fi
done

# Step 12: Test local connectivity
print_header "Step 12: Testing Local Connectivity"

# Test Original Tool
if curl -s -o /dev/null -w "%{http_code}" http://localhost:8501 | grep -q "200"; then
    print_success "Original Tool (8501) is responding"
else
    print_warning "Original Tool (8501) not responding yet (may still be starting)"
fi

# Test Enhanced Tool
if curl -s -o /dev/null -w "%{http_code}" http://localhost:8502 | grep -q "200"; then
    print_success "Enhanced Tool (8502) is responding"
else
    print_warning "Enhanced Tool (8502) not responding yet (may still be starting)"
fi

# Test Flask App
if curl -s -o /dev/null -w "%{http_code}" http://localhost:5000 | grep -E "200|302" > /dev/null; then
    print_success "Flask App (5000) is responding"
else
    print_warning "Flask App (5000) not responding yet (may still be starting)"
fi

# Step 13: SSL Certificate Check
print_header "Step 13: Checking SSL Certificates"

print_info "Checking if SSL certificate exists for enhanced.geometrixpro.com..."
if certbot certificates | grep -q "enhanced.geometrixpro.com"; then
    print_success "SSL certificate exists for enhanced.geometrixpro.com"
else
    print_warning "SSL certificate not found for enhanced.geometrixpro.com"
    print_info "Run this command to obtain SSL certificate:"
    echo ""
    echo "  sudo certbot --nginx -d enhanced.geometrixpro.com"
    echo ""
fi

# Final Summary
print_header "🎉 Deployment Summary"

if [ "$all_services_ok" = true ]; then
    print_success "All services are running successfully!"
    echo ""
    print_info "Production URLs:"
    echo "  🌐 Main Dashboard: https://app.geometrixpro.com"
    echo "  ⚙️  Original Tool:  https://tool.geometrixpro.com"
    echo "  ⚡ Enhanced Tool:  https://enhanced.geometrixpro.com"
    echo ""
    print_info "Local URLs (for testing):"
    echo "  Flask App:      http://localhost:5000"
    echo "  Original Tool:  http://localhost:8501"
    echo "  Enhanced Tool:  http://localhost:8502"
    echo ""
    print_success "Deployment completed successfully!"
    echo ""
    print_info "Next steps:"
    echo "  1. Test all URLs in your browser"
    echo "  2. Obtain SSL certificate if not done: sudo certbot --nginx -d enhanced.geometrixpro.com"
    echo "  3. Monitor logs: sudo journalctl -u streamlit-enhanced -f"
    echo ""
    print_info "Backup location: $BACKUP_DIR"
else
    print_error "Some services failed to start!"
    print_info "Check service status:"
    echo "  sudo systemctl status streamlit-original"
    echo "  sudo systemctl status streamlit-enhanced"
    echo "  sudo systemctl status geometrixpro"
    echo ""
    print_info "Check logs:"
    echo "  sudo journalctl -u streamlit-enhanced -n 50"
    echo ""
    print_info "Backup location (for rollback): $BACKUP_DIR"
fi

print_header "Deployment Script Finished"

