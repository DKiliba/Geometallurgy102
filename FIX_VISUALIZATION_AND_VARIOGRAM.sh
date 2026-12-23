#!/bin/bash
# ============================================================================
# FIX VISUALIZATION AND UPLOAD VARIOGRAM MODULE
# ============================================================================
# This script uploads the missing variogram module and fixes visualization
# ============================================================================

SERVER="root@46.101.81.65"
SERVER_PATH="/var/www/geometrixpro"

echo ""
echo "============================================================================"
echo "FIX VISUALIZATION AND UPLOAD VARIOGRAM MODULE"
echo "============================================================================"
echo ""

echo "[STEP 1] Checking if variogram module exists locally..."
if [ -f "geostrata_variogram_fitting.py" ]; then
    echo "[OK] Variogram module found locally"
else
    echo "[ERROR] Variogram module not found! Please ensure geostrata_variogram_fitting.py exists."
    exit 1
fi
echo ""

echo "[STEP 2] Uploading variogram module to server..."
if scp geostrata_variogram_fitting.py $SERVER:$SERVER_PATH/; then
    echo "[OK] Variogram module uploaded successfully"
else
    echo "[ERROR] Upload failed!"
    exit 1
fi
echo ""

echo "[STEP 3] Setting permissions for variogram module..."
ssh $SERVER "chown www-data:www-data $SERVER_PATH/geostrata_variogram_fitting.py && chmod 644 $SERVER_PATH/geostrata_variogram_fitting.py"
echo "[OK] Permissions set"
echo ""

echo "[STEP 4] Checking for other missing modules..."
if [ -f "geostrata_professional_kriging.py" ]; then
    echo "[INFO] Found kriging module, uploading..."
    scp geostrata_professional_kriging.py $SERVER:$SERVER_PATH/
    ssh $SERVER "chown www-data:www-data $SERVER_PATH/geostrata_professional_kriging.py && chmod 644 $SERVER_PATH/geostrata_professional_kriging.py"
    echo "[OK] Kriging module uploaded"
fi
echo ""

echo "[STEP 5] Verifying files on server..."
ssh $SERVER "ls -lh $SERVER_PATH/geostrata_*.py"
echo ""

echo "============================================================================"
echo "SUCCESS - Modules uploaded!"
echo "============================================================================"
echo ""
echo "Next steps:"
echo "1. Upload the updated Geometallurgy101_enhanced.py file"
echo "2. Restart Flask service: ssh $SERVER 'sudo systemctl restart geometrixpro'"
echo "3. Refresh the tool page in your browser"
echo "4. The variogram warning should be gone"
echo "5. Visualizations should display correctly"
echo ""

