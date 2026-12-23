# 🧪 Test File Upload Fix - 200MB Support

## ✅ **Current Status**
Both servers are now running with 200MB upload support:
- **Flask App**: `http://localhost:5000` (with MAX_CONTENT_LENGTH = 200MB)
- **Streamlit Tool**: `http://localhost:8501` (with maxUploadSize = 200MB)

---

## 🎯 **Testing Steps**

### **Method 1: Test Streamlit Tool Directly**
1. **Open**: `http://localhost:8501` in your browser
2. **Upload a file > 1MB** (try 2-5MB first)
3. **Expected Result**: ✅ File should upload successfully

### **Method 2: Test via Dashboard**
1. **Open**: `http://localhost:5000/dashboard`
2. **Login** to your account
3. **Click "Launch Tool"** button
4. **Wait** for tool to load in iframe
5. **Upload a file > 1MB** in the Streamlit interface
6. **Expected Result**: ✅ File should upload successfully

---

## 🔍 **If Upload Still Fails**

### **Check 1: Verify Configuration**
Run these commands to verify settings:

```bash
# Check Streamlit config
cat .streamlit/config.toml | grep maxUploadSize

# Check Flask config in app.py
grep -A 2 "MAX_CONTENT_LENGTH" app.py
```

**Expected Output:**
```
maxUploadSize = 200
MAX_CONTENT_LENGTH = 200 * 1024 * 1024
```

### **Check 2: Browser Network Tab**
1. **Open DevTools** (F12)
2. **Go to Network tab**
3. **Try uploading a file**
4. **Look for failed requests** with status 413
5. **Check which URL** returns the 413 error:
   - If `localhost:5000/process-data` → Flask issue
   - If `localhost:8501` → Streamlit issue

### **Check 3: Server Logs**
```bash
# Check if servers are running
netstat -ano | findstr :5000
netstat -ano | findstr :8501

# Check Python processes
Get-Process | Where-Object {$_.ProcessName -eq "python"}
```

---

## 🛠️ **Quick Fixes**

### **If Streamlit Not Working:**
```bash
# Stop and restart Streamlit with explicit config
taskkill /F /IM python.exe
streamlit run Geometallurgy101_dark.py --server.port 8501 --server.headless true --server.address 0.0.0.0 --server.maxUploadSize 200 --server.maxMessageSize 200
```

### **If Flask Not Working:**
```bash
# Restart Flask app
taskkill /F /IM python.exe
python app.py
```

### **If Both Not Working:**
```bash
# Complete restart
taskkill /F /IM python.exe
python app.py
# In new terminal:
streamlit run Geometallurgy101_dark.py --server.port 8501 --server.headless true --server.address 0.0.0.0 --server.maxUploadSize 200 --server.maxMessageSize 200
```

---

## 📊 **Test File Sizes**

Try uploading files of different sizes:
- ✅ **1-5MB**: Should work (test baseline)
- ✅ **10-20MB**: Should work (medium files)
- ✅ **50-100MB**: Should work (large files)
- ✅ **200MB**: Should work (maximum limit)

---

## 🚨 **Common Issues & Solutions**

### **Issue 1: "413 Request Entity Too Large"**
**Cause**: Server rejecting upload
**Solution**: Verify both Flask and Streamlit have 200MB limits

### **Issue 2: Upload Hangs/Times Out**
**Cause**: Large file processing time
**Solution**: Be patient, large files take longer to upload

### **Issue 3: "File too large" Error**
**Cause**: Browser or intermediate proxy limit
**Solution**: Try different browser or smaller file first

### **Issue 4: Streamlit Not Loading in Dashboard**
**Cause**: iframe or CORS issues
**Solution**: Test Streamlit directly at `localhost:8501`

---

## 📝 **Report Results**

Please test and report:
1. **Which method worked** (direct Streamlit vs dashboard)
2. **Largest file size** that uploaded successfully
3. **Any error messages** you encountered
4. **Browser used** (Chrome, Firefox, Edge)

---

## 🎉 **Expected Success**

After implementing all fixes:
- ✅ Files up to 200MB should upload
- ✅ No more "413 Request Entity Too Large" errors
- ✅ Both local and production servers support large files
- ✅ Dashboard and direct Streamlit access both work

**Test now and let me know the results!** 🚀

