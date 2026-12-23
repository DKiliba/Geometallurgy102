# 🚀 Production Deployment Commands

## Prerequisites
✅ Local testing completed successfully  
✅ Flask running on http://localhost:5000  
✅ All fixes verified working locally  

---

## Step 1: Connect to Production Server

```bash
ssh root@46.101.81.65
```

---

## Step 2: Navigate to Project Directory

```bash
cd /var/www/geometrixpro
```

---

## Step 3: Backup Current Files

```bash
# Backup the Streamlit file
cp Geometallurgy101_enhanced_fixed.py Geometallurgy101_enhanced_fixed.py.backup_$(date +%Y%m%d_%H%M%S)

# Backup Flask app
cp app.py app.py.backup_$(date +%Y%m%d_%H%M%S)

# Verify backups
ls -lah *.backup_*
```

---

## Step 4: Update Geometallurgy101_enhanced_fixed.py

### 4.1: Fix ML Feature Importance Normalization (Classification)

```bash
nano Geometallurgy101_enhanced_fixed.py
```

**Find lines ~1097-1105 (search for "Create feature importance dataframe"):**

**REPLACE:**
```python
            # Create feature importance dataframe
            if len(importance_scores) > 0:
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_scores
                }).sort_values('Importance', ascending=False)
```

**WITH:**
```python
            # Create feature importance dataframe with NORMALIZATION (0-100%)
            if len(importance_scores) > 0:
                # Normalize importance scores to sum to 1.0 (then multiply by 100 for percentage)
                importance_normalized = importance_scores / importance_scores.sum() if importance_scores.sum() > 0 else importance_scores
                
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_normalized  # Now sums to 1.0
                }).sort_values('Importance', ascending=False)
```

**Save:** Press `Ctrl+O`, then `Enter`, then `Ctrl+X`

---

### 4.2: Fix ML Feature Importance Normalization (Regression)

```bash
nano Geometallurgy101_enhanced_fixed.py
```

**Find lines ~1429-1437 (search for the second occurrence):**

**REPLACE:**
```python
            if len(importance_scores) > 0:
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_scores
                }).sort_values('Importance', ascending=False)
```

**WITH:**
```python
            # Create feature importance dataframe with NORMALIZATION (0-100%)
            if len(importance_scores) > 0:
                # Normalize importance scores to sum to 1.0 (then multiply by 100 for percentage)
                importance_normalized = importance_scores / importance_scores.sum() if importance_scores.sum() > 0 else importance_scores
                
                importance_df = pd.DataFrame({
                    'Feature': feature_names[:len(importance_scores)],
                    'Importance': importance_normalized  # Now sums to 1.0
                }).sort_values('Importance', ascending=False)
```

**Save:** Press `Ctrl+O`, then `Enter`, then `Ctrl+X`

---

### 4.3: Update File Upload Section

```bash
nano Geometallurgy101_enhanced_fixed.py
```

**Find lines ~258-313 (search for "page_data_upload_cleaning"):**

**REPLACE the entire upload section with:**
```python
def page_data_upload_cleaning():
    st.header("⬆️ Data Upload & Cleaning")
    st.write("Welcome! This dashboard takes you from raw CSV to insights and predictions. Start by uploading a CSV. Then use the tools below to clean, analyze, visualize, and model your data. 💪")

    # Display upload size configuration
    st.info("📤 **Maximum file size: 200 MB** - Server configured to handle large datasets")
    
    # Standard file uploader with 200MB limit
    uploaded_file = st.file_uploader(
        "Choose a CSV file (up to 200 MB)", 
        type=["csv"], 
        help="Upload your CSV file. Server supports files up to 200MB.",
        accept_multiple_files=False
    )
    
    # Show file info if uploaded
    if uploaded_file is not None:
        file_size = uploaded_file.size / (1024 * 1024)  # Convert to MB
        st.success(f"✅ File uploaded: {uploaded_file.name} ({file_size:.2f} MB)")

    # Load data from uploaded file
    df = None
    
    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
        except Exception as e:
            st.error(f"Error reading uploaded file: {e}")
            return
```

**Save:** Press `Ctrl+O`, then `Enter`, then `Ctrl+X`

---

## Step 5: Verify Python Syntax

```bash
python3 -c "import py_compile; py_compile.compile('Geometallurgy101_enhanced_fixed.py')"
echo "Syntax check: $?"
```

**Expected output:** `Syntax check: 0` (means no errors)

---

## Step 6: Restart Services

```bash
# Stop current processes
pkill -f streamlit
pkill -f gunicorn
pkill -f flask

# Wait for processes to stop
sleep 3

# Restart Nginx
systemctl restart nginx

# Check Nginx status
systemctl status nginx

# Restart your app (assuming PM2 or systemd service)
# If using PM2:
pm2 restart all

# If using systemd:
# systemctl restart geometrixpro
```

---

## Step 7: Test the Deployment

```bash
# Check if Streamlit is running
curl -I http://localhost:8501

# Check if main app is running
curl -I http://localhost:5000
```

---

## Step 8: Monitor Logs

```bash
# Watch Nginx logs
tail -f /var/log/nginx/error.log

# Watch app logs (adjust path as needed)
tail -f /var/www/geometrixpro/logs/*.log
```

---

## Rollback (If Needed)

If something goes wrong, restore the backups:

```bash
cd /var/www/geometrixpro

# Find your backup
ls -lah *.backup_*

# Restore (replace TIMESTAMP with actual backup timestamp)
cp Geometallurgy101_enhanced_fixed.py.backup_TIMESTAMP Geometallurgy101_enhanced_fixed.py

# Restart services
pkill -f streamlit && pkill -f flask && systemctl restart nginx
```

---

## Verification Checklist

After deployment, verify:

- [ ] Website loads: https://localhost
- [ ] Login works
- [ ] Dashboard accessible
- [ ] DANALYTICA Tool opens
- [ ] File upload accepts large files (>1MB)
- [ ] ML model trains successfully
- [ ] Feature importance shows correct percentages (sum to ~100%)

---

**Date:** October 14, 2025  
**Server:** 46.101.81.65  
**Project Path:** /var/www/geometrixpro  
**Primary File:** Geometallurgy101_enhanced_fixed.py

