#!/bin/bash
##############################################################################
# GeoMetrix Pro - Deploy to YOUR Production Server
# Server: 46.101.81.65
# Customized deployment script with your actual server IP
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "  🔋 GeoMetrix Pro - Deploying to 46.101.81.65"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Your server IP
SERVER_IP="46.101.81.65"
SERVER_USER="root"
SERVER_PATH="/var/www/geometrixpro"

# Check if we're on Windows (PowerShell/Git Bash) or Linux
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    echo "✓ Detected Windows environment"
    PROJECT_DIR="C:/Users/KILIBA/OneDrive/Desktop/cursor/Geometallurgy101"
else
    echo "✓ Detected Linux/Mac environment"
    PROJECT_DIR="$(pwd)"
fi

echo ""
echo "📂 Project directory: $PROJECT_DIR"
echo "🌐 Target server: $SERVER_IP"
echo "📁 Server path: $SERVER_PATH"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Step 1: Upload files
echo "📤 Step 1: Uploading files to server..."
echo ""

scp "$PROJECT_DIR/Geometallurgy101_enhanced.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
scp "$PROJECT_DIR/app.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
scp "$PROJECT_DIR/config.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
scp "$PROJECT_DIR/templates/dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
scp "$PROJECT_DIR/nginx_production_complete.conf" $SERVER_USER@$SERVER_IP:/tmp/
scp "$PROJECT_DIR/.streamlit/config_production.toml" $SERVER_USER@$SERVER_IP:$SERVER_PATH/.streamlit/config.toml
scp "$PROJECT_DIR/deploy_production.sh" $SERVER_USER@$SERVER_IP:/tmp/

echo ""
echo "✅ Files uploaded successfully!"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Step 2: Run deployment on server
echo "🚀 Step 2: Running deployment script on server..."
echo ""

ssh $SERVER_USER@$SERVER_IP << 'ENDSSH'
    # Make script executable
    chmod +x /tmp/deploy_production.sh
    
    # Run deployment
    /tmp/deploy_production.sh
ENDSSH

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "🎉 Deployment Complete!"
echo ""
echo "📋 Next Steps:"
echo "   1. SSH into server: ssh root@46.101.81.65"
echo "   2. Get SSL certificate: sudo certbot --nginx -d enhanced.geometrixpro.com"
echo "   3. Test URLs in browser:"
echo "      • https://app.geometrixpro.com"
echo "      • https://tool.geometrixpro.com"
echo "      • https://enhanced.geometrixpro.com ⚡"
echo ""
echo "════════════════════════════════════════════════════════════════"

