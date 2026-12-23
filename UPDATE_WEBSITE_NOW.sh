#!/bin/bash
##############################################################################
# GeoMetrix Pro - Quick Website Update
# Server: 46.101.81.65
# Updates: Combo Plot, Fixed Header, Removed AI References
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "  🔄 GeoMetrix Pro - Updating Website"
echo "  Server: 46.101.81.65"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Server Configuration
SERVER_IP="46.101.81.65"
SERVER_USER="root"
SERVER_PATH="/var/www/geometrixpro"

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
echo "  ✓ templates/admin_dashboard.html (Updated branding)"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Update cancelled"
    exit 1
fi

echo ""
echo "📤 Step 1: Creating backup on server..."
echo ""

# Create backup on server
ssh $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && mkdir -p backups && cp -r templates backups/templates_backup_\$(date +%Y%m%d_%H%M%S) && cp Geometallurgy101_enhanced.py backups/Geometallurgy101_enhanced.py.backup_\$(date +%Y%m%d_%H%M%S) && echo '✅ Backup created'"

echo ""
echo "📤 Step 2: Uploading modified files..."
echo ""

# Upload files
scp "$PROJECT_DIR/Geometallurgy101_enhanced.py" $SERVER_USER@$SERVER_IP:$SERVER_PATH/
scp "$PROJECT_DIR/templates/base.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
scp "$PROJECT_DIR/templates/dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
scp "$PROJECT_DIR/templates/index.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
scp "$PROJECT_DIR/templates/profile.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/
scp "$PROJECT_DIR/templates/admin_dashboard.html" $SERVER_USER@$SERVER_IP:$SERVER_PATH/templates/

echo ""
echo "✅ Files uploaded successfully!"
echo ""
echo "🔧 Step 3: Setting permissions..."
echo ""

# Set permissions
ssh $SERVER_USER@$SERVER_IP "cd $SERVER_PATH && chmod 644 Geometallurgy101_enhanced.py && chmod 644 templates/*.html && chown -R www-data:www-data templates/ Geometallurgy101_enhanced.py 2>/dev/null || chown -R root:root templates/ Geometallurgy101_enhanced.py"

echo "✅ Permissions set!"
echo ""
echo "🔄 Step 4: Restarting services..."
echo ""

# Restart services
ssh $SERVER_USER@$SERVER_IP "sudo systemctl restart geometrixpro 2>/dev/null && echo '✅ Flask app restarted' || echo '⚠️  Flask app restart - check manually'; sudo systemctl restart streamlit-original 2>/dev/null && echo '✅ Original tool restarted' || echo '⚠️  Original tool - check manually'; sudo systemctl restart streamlit-enhanced 2>/dev/null && echo '✅ Enhanced tool restarted' || echo '⚠️  Enhanced tool - check manually'; sudo systemctl reload nginx 2>/dev/null && echo '✅ Nginx reloaded' || echo '⚠️  Nginx - check manually'"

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
echo "   2. Visit: https://app.geometrixpro.com"
echo "   3. Check header is fixed at top"
echo "   4. Test Combo Plot in Visualizations section"
echo "   5. Verify no 'AI' text appears"
echo ""
echo "📊 Check service status:"
echo "   ssh root@46.101.81.65"
echo "   sudo systemctl status geometrixpro"
echo "   sudo systemctl status streamlit-original"
echo "   sudo systemctl status streamlit-enhanced"
echo ""
echo "════════════════════════════════════════════════════════════════"

