# 🔧 Fix Flask App Error

**Error**: Main process exited, code=exited, status=2  
**Problem**: Flask app has an error and can't start  
**Solution**: Diagnose and fix the issue

## 🔍 **Diagnostic Steps:**

### **Step 1: Check if App Files Exist**
```bash
cd /var/www/geometrixpro
ls -la
```

### **Expected result:**
- **app.py**: Should exist
- **requirements.txt**: Should exist
- **venv/**: Should exist
- **Other files**: Should be there

### **Step 2: Check Python Dependencies**
```bash
cd /var/www/geometrixpro
source venv/bin/activate
pip list
```

### **Expected result:**
- **Flask**: Should be installed
- **Other packages**: Should be listed

### **Step 3: Test Flask App Manually**
```bash
cd /var/www/geometrixpro
source venv/bin/activate
python app.py
```

### **What to look for:**
- **Error messages**: Will show the actual error
- **Import errors**: Missing dependencies
- **Syntax errors**: Code problems

## 🆘 **Common Issues & Solutions:**

### **Issue 1: App Files Not Uploaded**
**Symptoms:**
- `ls -la` shows empty directory
- No app.py file

**Solutions:**
```bash
# Check if files were uploaded
ls -la /var/www/geometrixpro/

# If empty, upload from local computer:
# scp -r C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101 root@46.101.81.65:/var/www/geometrixpro/
```

### **Issue 2: Python Dependencies Not Installed**
**Symptoms:**
- Import errors when running app.py
- Missing module errors

**Solutions:**
```bash
cd /var/www/geometrixpro
source venv/bin/activate
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog
```

### **Issue 3: Virtual Environment Not Created**
**Symptoms:**
- venv/ directory doesn't exist
- Can't activate virtual environment

**Solutions:**
```bash
cd /var/www/geometrixpro
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### **Issue 4: Wrong Python Path**
**Symptoms:**
- Service fails to start
- Python not found

**Solutions:**
```bash
# Find Python path
which python3

# Update service file with correct path
nano /etc/systemd/system/geometrixpro.service

# Change ExecStart to:
ExecStart=/usr/bin/python3 /var/www/geometrixpro/app.py
```

## 🔧 **Quick Fix Commands:**

### **Run these commands on your server:**

```bash
# Step 1: Go to app directory
cd /var/www/geometrixpro

# Step 2: Check if files exist
ls -la

# Step 3: Create virtual environment (if needed)
python3 -m venv venv

# Step 4: Activate virtual environment
source venv/bin/activate

# Step 5: Install dependencies
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Mail Flask-CORS Werkzeug celery redis requests pandas numpy scikit-learn matplotlib seaborn plotly cryptography python-dotenv gunicorn watchdog

# Step 6: Test Flask app manually
python app.py
```

## 🧪 **Test Flask App Manually:**

### **Run this command:**
```bash
cd /var/www/geometrixpro
source venv/bin/activate
python app.py
```

### **What to expect:**
- **Success**: Server starts on port 5000
- **Error**: Shows specific error message

### **Common error messages:**
1. **ModuleNotFoundError**: Missing dependency
2. **SyntaxError**: Code error in app.py
3. **FileNotFoundError**: Missing file
4. **PermissionError**: Wrong permissions

## 🎯 **After Fixing the Issue:**

### **Restart the service:**
```bash
systemctl daemon-reload
systemctl restart geometrixpro
systemctl status geometrixpro
```

### **Expected result:**
- **Status**: active (running)
- **No errors**: Service started successfully

## 🚀 **Alternative: Use Gunicorn**

### **If Flask development server doesn't work:**

#### **Install Gunicorn:**
```bash
cd /var/www/geometrixpro
source venv/bin/activate
pip install gunicorn
```

#### **Update service file:**
```bash
nano /etc/systemd/system/geometrixpro.service
```

#### **Change ExecStart to:**
```ini
ExecStart=/var/www/geometrixpro/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:5000 app:app
```

#### **Restart service:**
```bash
systemctl daemon-reload
systemctl restart geometrixpro
systemctl status geometrixpro
```

## 🎯 **Troubleshooting Checklist:**

### **Check these:**
- [ ] **App files exist**: `ls -la /var/www/geometrixpro/`
- [ ] **Virtual environment exists**: `ls -la /var/www/geometrixpro/venv/`
- [ ] **Dependencies installed**: `pip list` shows Flask
- [ ] **App.py runs manually**: `python app.py` works
- [ ] **Service configured correctly**: Service file has correct paths

## 🎉 **After Flask App Starts:**

### **Your Flask app should be:**
- ✅ **Running**: `systemctl status geometrixpro` shows active
- ✅ **Accessible**: `curl http://localhost:5000` returns HTML
- ✅ **Auto-start**: Enabled to start on boot
- ✅ **Reliable**: Auto-restart on failure

## 🚀 **You're Almost There!**

**The issue is Flask app configuration - let's fix it!**

**Run the diagnostic commands and let me know what you see! 🚀**
