#!/bin/bash
# ============================================================================
# REMOVE AND RE-UPLOAD TOOL FILES - Fresh Deployment
# ============================================================================
# This script removes tool files from server and re-uploads them fresh
# ============================================================================

SERVER="root@46.101.81.65"
SERVER_PATH="/var/www/geometrixpro"
TOOL_FILE="Geometallurgy101_enhanced.py"

echo ""
echo "============================================================================"
echo "REMOVE AND RE-UPLOAD TOOL FILES"
echo "============================================================================"
echo ""

echo "[STEP 1] Stopping any running tool processes..."
ssh $SERVER "lsof -ti:8501 | xargs kill -9 2>/dev/null; lsof -ti:8502 | xargs kill -9 2>/dev/null; sleep 2"
echo "[OK] Processes stopped"
echo ""

echo "[STEP 2] Backing up existing tool file on server..."
BACKUP_NAME="${TOOL_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
ssh $SERVER "cd $SERVER_PATH && if [ -f $TOOL_FILE ]; then cp $TOOL_FILE $BACKUP_NAME && echo 'Backup created: $BACKUP_NAME'; else echo 'No existing file to backup'; fi"
echo ""

echo "[STEP 3] Removing existing tool file from server..."
ssh $SERVER "cd $SERVER_PATH && rm -f $TOOL_FILE"
echo "[OK] Old file removed"
echo ""

echo "[STEP 4] Uploading fresh tool file..."
if scp $TOOL_FILE $SERVER:$SERVER_PATH/; then
    echo "[OK] File uploaded successfully"
else
    echo "[ERROR] Upload failed!"
    exit 1
fi
echo ""

echo "[STEP 5] Setting file permissions..."
ssh $SERVER "chown www-data:www-data $SERVER_PATH/$TOOL_FILE && chmod 644 $SERVER_PATH/$TOOL_FILE"
echo "[OK] Permissions set"
echo ""

echo "[STEP 6] Verifying file on server..."
ssh $SERVER "ls -lh $SERVER_PATH/$TOOL_FILE"
echo ""

echo "[STEP 7] Checking file size..."
LOCAL_SIZE=$(stat -f%z "$TOOL_FILE" 2>/dev/null || stat -c%s "$TOOL_FILE" 2>/dev/null)
REMOTE_SIZE=$(ssh $SERVER "stat -f%z $SERVER_PATH/$TOOL_FILE 2>/dev/null || stat -c%s $SERVER_PATH/$TOOL_FILE 2>/dev/null")
echo "Local file size:  $LOCAL_SIZE bytes"
echo "Remote file size: $REMOTE_SIZE bytes"

if [ "$LOCAL_SIZE" = "$REMOTE_SIZE" ]; then
    echo "[OK] File sizes match - upload verified"
else
    echo "[WARNING] File sizes don't match - please verify manually"
fi
echo ""

echo "============================================================================"
echo "SUCCESS - Tool file re-uploaded!"
echo "============================================================================"
echo ""
echo "Next steps:"
echo "1. Restart Flask service: ssh $SERVER 'sudo systemctl restart geometrixpro'"
echo "2. Test the tool by logging into the dashboard"
echo "3. Launch the tool from the dashboard"
echo ""

