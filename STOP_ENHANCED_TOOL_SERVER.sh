#!/bin/bash
# ============================================================================
# STOP ENHANCED TOOL ON SERVER
# ============================================================================
# This script stops the enhanced tool running on port 8502
# ============================================================================

echo ""
echo "============================================================================"
echo "STOPPING ENHANCED TOOL ON SERVER"
echo "============================================================================"
echo ""

echo "[STEP 1] Stopping Enhanced Tool processes on port 8502..."
lsof -ti:8502 | xargs kill -9 2>/dev/null
sleep 2

if lsof -ti:8502 >/dev/null 2>&1; then
    echo "[WARNING] Some processes may still be running. Trying again..."
    lsof -ti:8502 | xargs kill -9 2>/dev/null
    sleep 1
fi

# Verify it's stopped
if lsof -ti:8502 >/dev/null 2>&1; then
    echo "[ERROR] Enhanced Tool is still running on port 8502"
    echo "        Please check manually: lsof -i:8502"
else
    echo "[SUCCESS] Enhanced Tool stopped successfully"
fi

echo ""
echo "============================================================================"
echo "VERIFICATION"
echo "============================================================================"
echo ""
echo "Checking port 8502 status:"
lsof -i:8502 2>/dev/null || echo "Port 8502 is free (no processes found)"
echo ""

