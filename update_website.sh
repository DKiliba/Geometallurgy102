#!/bin/bash
##############################################################################
# Quick Update Script - Upload Modified Files Only
# Updates: Combo Plot, Fixed Header, Removed AI References
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "  🔄 GeoMetrix Pro - Quick Website Update"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Configuration - UPDATE THESE WITH YOUR SERVER DETAILS
SERVER_IP="your-server-ip-or-domain.com"
SERVER_USER="your-username"
SERVER_PATH="/var/www/geometrixpro"  # Update with your actual path
SSH_KEY=""  # Optional: path to SSH key (e.g., "~/.ssh/id_rsa")

# Detect project directory
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    PROJECT_DIR="C:/Users/KILIBA/OneDrive/Desktop/cursor/Geometallurgy101"
else
    PROJECT_DIR="$(pwd)"
fi

echo "📂 Project directory: $PROJECT_DIR"
echo "🌐 Target server: $SERVER_IP"
echo "📁 Server path: $SERVER_PATH"
echo ""
echo "Files to upload:"
echo "  ✓ Geometallurgy101_enhanced.py (Combo Plot feature)"
echo "  ✓ templates/base.html (Fixed header)"
echo "  ✓ templates/dashboard.html (Removed AI references)"
echo "  ✓ templates/index.html (Updated branding)"
echo "  ✓ templates/profile.html (Removed AI references)"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Deployment cancelled"
    exit 1
fi

echo ""
echo "📤 Step 1: Creating backup on server..."
echo ""

# Create backup on server
if [ -z "$SSH_KEY" ]; then
    ssh $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && mkdir -p backups && cp -r templates backups/templates_backup_\$(date +%Y%m%d_%H%M%S) && cp Geometallurgy101_enhanced.py backups/Geometallurgy101_enhanced.py.backup_\$(date +%Y%m%d_%H%M%S)"
else
    ssh -i $SSH_KEY $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && mkdir -p backups && cp -r templates backups/templates_backup_\$(date +%Y%m%d_%H%M%S) && cp Geometallurgy101_enhanced.py backups/Geometallurgy101_enhanced.py.backup_\$(date +%Y%m%d_%H%M%S)"
fi

echo "✅ Backup created!"
echo ""
echo "📤 Step 2: Uploading modified files..."
echo ""

# Upload files
if [ -z "$SSH_KEY" ]; then
    scp "$PROJECT_DIR/Geometallurgy101_enhanced.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
    scp "$PROJECT_DIR/templates/base.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp "$PROJECT_DIR/templates/dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp "$PROJECT_DIR/templates/index.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp "$PROJECT_DIR/templates/profile.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp "$PROJECT_DIR/templates/admin_dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
else
    scp -i $SSH_KEY "$PROJECT_DIR/Geometallurgy101_enhanced.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
    scp -i $SSH_KEY "$PROJECT_DIR/templates/base.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp -i $SSH_KEY "$PROJECT_DIR/templates/dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp -i $SSH_KEY "$PROJECT_DIR/templates/index.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp -i $SSH_KEY "$PROJECT_DIR/templates/profile.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
    scp -i $SSH_KEY "$PROJECT_DIR/templates/admin_dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
fi

echo ""
echo "✅ Files uploaded successfully!"
echo ""
echo "🔧 Step 3: Setting permissions..."
echo ""

# Set permissions
if [ -z "$SSH_KEY" ]; then
    ssh $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && chmod 644 Geometallurgy101_enhanced.py && chmod 644 templates/*.html && chown -R www-data:www-data templates/ Geometallurgy101_enhanced.py 2>/dev/null || chown -R \$USER:\$USER templates/ Geometallurgy101_enhanced.py"
else
    ssh -i $SSH_KEY $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && chmod 644 Geometallurgy101_enhanced.py && chmod 644 templates/*.html && chown -R www-data:www-data templates/ Geometallurgy101_enhanced.py 2>/dev/null || chown -R \$USER:\$USER templates/ Geometallurgy101_enhanced.py"
fi

echo "✅ Permissions set!"
echo ""
echo "🔄 Step 4: Restarting application..."
echo ""

# Restart application (try different service names)
if [ -z "$SSH_KEY" ]; then
    ssh $SERVER_USER@$SERVER_IP "sudo systemctl restart geometrixpro 2>/dev/null || sudo systemctl restart gunicorn 2>/dev/null || sudo systemctl restart flask-app 2>/dev/null || echo '⚠️  Please restart your application manually'"
else
    ssh -i $SSH_KEY $SERVER_USER@$SERVER_IP "sudo systemctl restart geometrixpro 2>/dev/null || sudo systemctl restart gunicorn 2>/dev/null || sudo systemctl restart flask-app 2>/dev/null || echo '⚠️  Please restart your application manually'"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "🎉 Update Complete!"
echo ""
echo "📋 What was updated:"
echo "   ✅ Fixed static header (full-width, fixed position)"
echo "   ✅ Added Combo Plot feature to visualizations"
echo "   ✅ Removed all AI references (replaced with GeoMetrix Pro)"
echo ""
echo "🧪 Test your website:"
echo "   1. Clear browser cache (Ctrl+Shift+Delete)"
echo "   2. Visit your domain"
echo "   3. Check header is fixed at top"
echo "   4. Test Combo Plot in Visualizations section"
echo "   5. Verify no 'AI' text appears"
echo ""
echo "════════════════════════════════════════════════════════════════"

