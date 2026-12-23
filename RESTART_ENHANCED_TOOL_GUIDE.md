# Restart Enhanced Tool - Fresh Reload Guide

## Overview
This guide helps you restart the Enhanced Analytics Tool fresh while maintaining the **Flask login → Tool access** flow.

## ✅ Authentication Flow (Maintained)
1. **User logs in via Flask** → `https://localhost:5000/login`
2. **User accesses dashboard** → `https://localhost:5000/dashboard`
3. **User clicks "Launch Tool"** → Tool starts on port 8502
4. **Tool displays in iframe** → Embedded in dashboard (requires Flask session)

## 🔄 Restart Process

### Option 1: Via Dashboard (Recommended)
1. Login to Flask: `https://localhost:5000/login`
2. Go to Dashboard
3. Click **"Stop Tool"** (if tool is running)
4. Wait 2-3 seconds
5. Click **"Launch Tool"** to start fresh

### Option 2: Via Server Commands (Linux)

**Stop the tool:**
```bash
ssh root@46.101.81.65
lsof -ti:8502 | xargs kill -9 2>/dev/null
```

**Or use the script:**
```bash
chmod +x RESTART_ENHANCED_TOOL_SERVER.sh
./RESTART_ENHANCED_TOOL_SERVER.sh
```

**Then restart via dashboard:**
1. Login to Flask dashboard
2. Click "Launch Tool"

### Option 3: Via Local Commands (Windows)

**Stop the tool:**
```powershell
# Kill process on port 8502
netstat -ano | findstr :8502
taskkill /f /pid <PID>
```

**Or use the batch script:**
```cmd
RESTART_ENHANCED_TOOL.bat
```

**Then restart via dashboard:**
1. Login to Flask: `http://localhost:5000/login`
2. Click "Launch Tool"

## 🔍 Verify Tool Status

### Check if tool is running:
```bash
# On server
lsof -i:8502

# On Windows
netstat -ano | findstr :8502
```

### Check Flask logs:
```bash
ssh root@46.101.81.65
sudo journalctl -u geometrixpro -n 50 --no-pager
```

## 📝 Important Notes

1. **Flask Login Required**: Users must login via Flask first
2. **Session-Based**: Tool access requires active Flask session
3. **Port 8502**: Enhanced tool runs on port 8502 (separate from other tools)
4. **Iframe Display**: Tool displays in dashboard iframe after launch
5. **Auto-Stop**: Tool stops when user logs out of Flask

## 🐛 Troubleshooting

### Tool won't start:
1. Check if port 8502 is already in use
2. Check Flask service: `sudo systemctl status geometrixpro`
3. Check Flask logs for errors
4. Verify `Geometallurgy101_enhanced.py` exists in `/var/www/geometrixpro/`

### Tool starts but won't display:
1. Check session: Make sure you're logged into Flask
2. Check browser console for iframe errors
3. Verify Nginx routing for `enhanced.localhost`
4. Check if tool URL is correct in session

### Need to restart Flask:
```bash
ssh root@46.101.81.65
sudo systemctl restart geometrixpro
sudo systemctl status geometrixpro
```

## ✅ Success Indicators

- ✅ Tool launches without errors in Flask logs
- ✅ Dashboard shows "RUNNING" badge
- ✅ Tool iframe loads in dashboard
- ✅ No port conflicts (8502 is free before launch)
- ✅ Session variables set correctly (`tool_running = True`)

---

**Remember**: The enhanced tool always requires Flask login first. This ensures secure access and user tracking.

