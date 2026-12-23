#!/bin/bash
# ============================================================================
# RESTART ENHANCED TOOL ON SERVER - Fresh Reload
# ============================================================================
# This script stops the enhanced tool on the server and prepares for restart
# The tool will still require Flask login before access
# ============================================================================

echo ""
echo "============================================================================"
echo "RESTARTING ENHANCED TOOL ON SERVER - Fresh Reload"
echo "============================================================================"
echo ""

echo "[STEP 1] Stopping any running Enhanced Tool processes (port 8502)..."
lsof -ti:8502 | xargs kill -9 2>/dev/null
sleep 2
echo "[OK] Enhanced Tool stopped"
echo ""

echo "[STEP 2] Checking for other Streamlit processes..."
lsof -ti:8501 2>/dev/null && echo "Found process on port 8501" || echo "No process on port 8501"
echo ""

echo "[STEP 3] Checking Flask service status..."
sudo systemctl status geometrixpro --no-pager | head -5
echo ""

echo "============================================================================"
echo "READY FOR FRESH RESTART"
echo "============================================================================"
echo ""
echo "Next steps:"
echo "1. Login to Flask dashboard: https://app.geometrixpro.com/login"
echo "2. Click 'Launch Tool' button in the dashboard"
echo "3. The enhanced tool will start fresh on port 8502"
echo ""
echo "The tool will maintain the Flask login requirement - users must login"
echo "via Flask first, then access the tool through the dashboard."
echo ""
echo "To restart Flask service (if needed):"
echo "  sudo systemctl restart geometrixpro"
echo ""

