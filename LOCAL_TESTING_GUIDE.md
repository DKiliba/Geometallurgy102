# 🔋 DANALYTICA - Local Testing Guide

## ✅ **PROBLEM SOLVED!**

### **What Was Wrong:**
- Flask app wasn't running
- Streamlit tools weren't running
- Clicking "Launch Tool" buttons had nothing to launch

### **The Fix:**
All three services are now running:
- ✅ Flask Dashboard: `http://localhost:5000`
- ✅ Original Tool: `http://localhost:8501`
- ✅ Enhanced Tool: `http://localhost:8502`

---

## 🚀 **HOW TO START SERVICES (2 Ways)**

### **METHOD 1: Easy Way - Use Batch File (Recommended)**

Just **double-click** this file:
```
START_ALL_SERVICES.bat
```

This will:
1. Start Flask app on port 5000
2. Start Original Tool on port 8501
3. Start Enhanced Tool on port 8502
4. Open dashboard in browser
5. Wait for you to press a key to stop everything

**That's it! Everything starts automatically!** 🎉

---

### **METHOD 2: Manual Way - Terminal Commands**

If you prefer manual control:

#### **Open 3 separate PowerShell windows:**

**Window 1 - Flask App:**
```powershell
cd C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101
python app.py
```

**Window 2 - Original Tool:**
```powershell
cd C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101
python -m streamlit run Geometallurgy101_enhanced.py --server.port 8501 --server.headless true
```

**Window 3 - Enhanced Tool:**
```powershell
cd C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101
python -m streamlit run Geometallurgy101_enhanced.py --server.port 8502 --server.headless true
```

---

## 🛑 **HOW TO STOP SERVICES**

### **Easy Way:**
Double-click: `STOP_ALL_SERVICES.bat`

### **Manual Way:**
```powershell
taskkill /F /IM python.exe /T
```

---

## 🧪 **HOW TO TEST**

### **Test 1: Dashboard**
1. Open: `http://localhost:5000`
2. Login with your credentials
3. Verify dashboard loads ✅

### **Test 2: Launch Buttons**
1. Click "Launch Original Tool" button
2. Should redirect to: `http://localhost:8501` ✅
3. Go back to dashboard
4. Click "Launch Enhanced Tool" button
5. Should redirect to: `http://localhost:8502` ✅

### **Test 3: Direct Access**
You can also go directly to:
- `http://localhost:8501` - Original Tool
- `http://localhost:8502` - Enhanced Tool

### **Test 4: Mobile Responsive (Enhanced Tool)**
1. Open: `http://localhost:8502`
2. Press `F12` to open developer tools
3. Click "Toggle device toolbar" (phone icon)
4. Select "iPhone 12 Pro" or any mobile device
5. Verify it looks good on mobile ✅

---

## 📊 **CHECK IF SERVICES ARE RUNNING**

### **PowerShell Command:**
```powershell
Get-NetTCPConnection -LocalPort 5000,8501,8502 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalPort,State
```

Should show:
```
LocalPort State 
--------- ----- 
     5000 Listen
     8501 Listen
     8502 Listen
```

All three = ✅ Everything running!

---

## 🔧 **TROUBLESHOOTING**

### **Problem: Port Already in Use**

If you see "Address already in use":

**Solution 1: Stop and restart**
```powershell
taskkill /F /IM python.exe /T
```
Then start again.

**Solution 2: Find what's using the port**
```powershell
# Check port 8502
Get-Process -Id (Get-NetTCPConnection -LocalPort 8502).OwningProcess
```

### **Problem: Browser Shows "Connection Refused"**

**Cause:** Service not running yet (takes 5-10 seconds to start)

**Solution:** Wait 10 seconds and refresh browser

### **Problem: Old Version Still Showing**

**Cause:** Browser cache

**Solutions:**
1. Hard refresh: `Ctrl + Shift + R`
2. Clear cache: `Ctrl + Shift + Delete`
3. Use Incognito: `Ctrl + Shift + N`

### **Problem: Changes Not Showing**

**Solution:** Restart the specific service:

For Enhanced Tool:
```powershell
# Stop
taskkill /F /FI "WINDOWTITLE eq *8502*"

# Wait
Start-Sleep -Seconds 2

# Start
python -m streamlit run Geometallurgy101_enhanced.py --server.port 8502 --server.headless true
```

---

## 📁 **QUICK REFERENCE FILES**

Created for you:

1. **`START_ALL_SERVICES.bat`** - Double-click to start everything
2. **`STOP_ALL_SERVICES.bat`** - Double-click to stop everything
3. **`LOCAL_TESTING_GUIDE.md`** - This guide (read when needed)

---

## 🌐 **LOCAL vs PRODUCTION**

### **Local Development (What you're doing now):**
```
URLs use localhost:
- http://localhost:5000     (Flask)
- http://localhost:8501     (Original Tool)
- http://localhost:8502     (Enhanced Tool)

Environment: FLASK_ENV=development
```

### **Production Deployment (When you deploy):**
```
URLs use domains:
- https://localhost:5000
- https://localhost:8501
- https://enhanced.localhost

Environment: FLASK_ENV=production

No port numbers visible!
```

The same code works in both! It auto-switches based on `FLASK_ENV`.

---

## 💡 **TIPS**

1. **Always start Flask first** - Dashboard needs to be running
2. **Wait 5-10 seconds** - Streamlit takes time to start
3. **Use batch files** - Easier than manual commands
4. **Test locally before deploying** - Make sure everything works
5. **Hard refresh** - If you don't see changes (`Ctrl + Shift + R`)

---

## 🎯 **DAILY WORKFLOW**

### **Starting Your Day:**
1. Double-click `START_ALL_SERVICES.bat`
2. Wait for browser to open
3. Start coding/testing

### **During Development:**
- Make changes to files
- Services auto-reload (Streamlit)
- Flask needs manual restart for some changes

### **End of Day:**
1. Double-click `STOP_ALL_SERVICES.bat`
2. Or just close the batch file window

---

## 🚀 **READY FOR PRODUCTION?**

Once everything works locally:

1. **Read:** `MANUAL_DEPLOYMENT_STEPS.md`
2. **Or Use:** `DEPLOY_TO_YOUR_SERVER.ps1`
3. **Deploy to:** `46.101.81.65`

---

## ✅ **CHECKLIST - Is Everything Working?**

- [ ] Flask loads at `http://localhost:5000`
- [ ] Can login to dashboard
- [ ] Dashboard displays correctly
- [ ] "Launch Original Tool" button works
- [ ] Original Tool loads at `http://localhost:8501`
- [ ] "Launch Enhanced Tool" button works
- [ ] Enhanced Tool loads at `http://localhost:8502`
- [ ] Enhanced Tool is mobile-responsive
- [ ] Can upload CSV files
- [ ] Visualizations display correctly
- [ ] No errors in browser console (`F12`)

**All checked?** ✅ **You're ready for production!**

---

## 📞 **NEED HELP?**

- 📖 **This Guide:** LOCAL_TESTING_GUIDE.md
- 📖 **Deployment:** MANUAL_DEPLOYMENT_STEPS.md
- 📖 **Production:** README_PRODUCTION_DEPLOYMENT.md
- 📧 **Email:** admin@localhost
- 📱 **Phone:** +27731464259

---

## 🎉 **YOU'RE ALL SET!**

Your local development environment is working perfectly!

**To start working:**
1. Double-click `START_ALL_SERVICES.bat`
2. Wait for browser to open
3. Start building!

**To deploy to production:**
1. Test everything locally first ✅ (You're here!)
2. Read `MANUAL_DEPLOYMENT_STEPS.md`
3. Follow step by step
4. Your site goes live! 🚀

---

**Last Updated:** October 26, 2025  
**Status:** ✅ LOCAL ENVIRONMENT WORKING  
**Next Step:** Deploy to production (46.101.81.65)

