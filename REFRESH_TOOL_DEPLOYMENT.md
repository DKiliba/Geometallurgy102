# Refresh Tool Deployment - Complete Guide

## 🎯 Objective
Remove existing tool files from the server and re-upload them fresh to ensure all key features are present.

## ✅ Key Features That Should Be Present

The tool should include these main sections:

1. **📤 Data Upload & Cleaning**
   - CSV file upload
   - Data preview
   - Data cleaning options
   - Missing value handling

2. **📊 Visualizations**
   - Multiple chart types (Line, Bar, Column, Scatter, Area, Combo Plot)
   - Interactive Plotly charts
   - Customizable visualizations

3. **📈 Statistics**
   - Descriptive statistics
   - Correlation analysis
   - Statistical tests
   - Distribution analysis

4. **🎯 Process Control**
   - Control charts (X-bar, R, S, CUSUM)
   - Process capability analysis
   - Quality control metrics

5. **🤖 Machine Learning**
   - Multiple ML algorithms
   - Model training and evaluation
   - Feature importance
   - Model comparison

6. **🔮 Predictions**
   - Time series forecasting
   - Predictive modeling
   - Future value predictions

7. **🧠 Reverse Engineering**
   - Feature analysis
   - Model interpretation
   - Advanced insights

8. **🌍 Geostrata Pro**
   - Spatial data analysis
   - Variogram analysis
   - Kriging interpolation
   - Conditional simulation

9. **📋 Generate Report**
   - Comprehensive report generation
   - PDF export
   - Analysis summary

## 🚀 Deployment Steps

### Option 1: Use Batch Script (Windows)

```cmd
REMOVE_AND_REUPLOAD_TOOL.bat
```

This script will:
1. Stop running tool processes
2. Backup existing file
3. Remove old file
4. Upload fresh file
5. Set permissions
6. Verify upload

### Option 2: Use Shell Script (Linux/Mac)

```bash
chmod +x REMOVE_AND_REUPLOAD_TOOL.sh
./REMOVE_AND_REUPLOAD_TOOL.sh
```

### Option 3: Manual Steps

#### Step 1: Stop Running Tools

```bash
ssh root@46.101.81.65
lsof -ti:8501 | xargs kill -9 2>/dev/null
lsof -ti:8502 | xargs kill -9 2>/dev/null
```

#### Step 2: Backup Existing File

```bash
cd /var/www/geometrixpro
cp Geometallurgy101_enhanced.py Geometallurgy101_enhanced.py.backup.$(date +%Y%m%d_%H%M%S)
```

#### Step 3: Remove Old File

```bash
rm -f Geometallurgy101_enhanced.py
```

#### Step 4: Upload Fresh File

From your local machine:
```bash
scp Geometallurgy101_enhanced.py root@46.101.81.65:/var/www/geometrixpro/
```

#### Step 5: Set Permissions

```bash
ssh root@46.101.81.65
chown www-data:www-data /var/www/geometrixpro/Geometallurgy101_enhanced.py
chmod 644 /var/www/geometrixpro/Geometallurgy101_enhanced.py
```

#### Step 6: Restart Flask Service

```bash
sudo systemctl restart geometrixpro
sudo systemctl status geometrixpro
```

## ✅ Verification

### 1. Check File Exists

```bash
ssh root@46.101.81.65
ls -lh /var/www/geometrixpro/Geometallurgy101_enhanced.py
```

### 2. Check File Size

Compare local and remote file sizes:
```bash
# Local
stat -f%z Geometallurgy101_enhanced.py  # Mac
stat -c%s Geometallurgy101_enhanced.py  # Linux

# Remote
ssh root@46.101.81.65 "stat -c%s /var/www/geometrixpro/Geometallurgy101_enhanced.py"
```

### 3. Check Flask Service

```bash
ssh root@46.101.81.65
sudo systemctl status geometrixpro
```

### 4. Test Tool Launch

1. Visit: `https://localhost:5000/login`
2. Login with credentials
3. Go to Dashboard
4. Click "Launch Tool"
5. Verify all sections are present:
   - ✅ Data Upload & Cleaning
   - ✅ Visualizations
   - ✅ Statistics
   - ✅ Process Control
   - ✅ Machine Learning
   - ✅ Predictions
   - ✅ Reverse Engineering
   - ✅ Geostrata Pro
   - ✅ Generate Report

## 🔍 Troubleshooting

### Tool Won't Launch

1. **Check Flask logs:**
   ```bash
   ssh root@46.101.81.65
   sudo journalctl -u geometrixpro -n 50 --no-pager
   ```

2. **Check file permissions:**
   ```bash
   ls -la /var/www/geometrixpro/Geometallurgy101_enhanced.py
   ```
   Should show: `-rw-r--r-- www-data www-data`

3. **Check if file exists:**
   ```bash
   test -f /var/www/geometrixpro/Geometallurgy101_enhanced.py && echo "File exists" || echo "File missing"
   ```

### Missing Features in Tool

1. **Verify file was uploaded completely:**
   - Check file sizes match
   - Re-upload if sizes don't match

2. **Check for errors in tool:**
   - Look at browser console (F12)
   - Check Streamlit logs if tool is running

3. **Restart tool:**
   - Stop tool from dashboard
   - Launch tool again

### Port Conflicts

```bash
# Check what's using ports
lsof -i:8501
lsof -i:8502

# Kill processes if needed
lsof -ti:8501 | xargs kill -9
lsof -ti:8502 | xargs kill -9
```

## 📝 Notes

- **File Location:** `/var/www/geometrixpro/Geometallurgy101_enhanced.py`
- **File Size:** Should be ~141KB (141,000+ lines)
- **Permissions:** `644` (readable by all, writable by owner)
- **Owner:** `www-data:www-data`
- **Port:** Tool runs on port 8501 (original) or 8502 (enhanced - if enabled)

## ✅ Success Indicators

- ✅ File uploaded successfully
- ✅ File sizes match (local vs remote)
- ✅ Permissions correct
- ✅ Flask service running
- ✅ Tool launches without errors
- ✅ All 9 main sections visible in sidebar
- ✅ No missing features

---

**After deployment, test thoroughly to ensure all features are working!**

