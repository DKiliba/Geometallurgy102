# DANALYTICA PRO TOOL - COMPLETE FLOW ANALYSIS

## 🔍 Complete User Journey

### STEP 1: Home Page
- **URL**: `http://127.0.0.1:5000/` (or `https://localhost`)
- **Action**: User lands on the website home page

### STEP 2: Login
- **URL**: `http://127.0.0.1:5000/login`
- **Action**: User logs in with credentials

### STEP 3: Dashboard
- **URL**: `http://127.0.0.1:5000/dashboard`
- **Action**: User sees dashboard with various tools
- **User Clicks**: "Start DANALYTICA Tool" button

### STEP 4: Launch Tool Route
- **URL**: `http://127.0.0.1:5000/launch_tool`
- **Backend**: Flask `app.py` executes `launch_tool()` function (lines 855-945)
- **Process**: Searches for Streamlit file in this priority order:
  1. ✅ **Geometallurgy101_enhanced_COMPLETE_FIX.py** ← **FIRST PRIORITY (HAS ALL FIXES)**
  2. Geometallurgy101_enhanced_fixed.py
  3. Geometallurgy101_enhanced.py
  4. Geometallurgy101_dark.py
  5. Geometallurgy101.py

### STEP 5: Streamlit Tool Launches
- **File**: `Geometallurgy101_enhanced_COMPLETE_FIX.py`
- **Port**: `8501`
- **Command**:
  ```bash
  streamlit run Geometallurgy101_enhanced_COMPLETE_FIX.py \
    --server.port 8501 \
    --server.headless true \
    --server.address 0.0.0.0 \
    --server.maxUploadSize 200 \
    --server.maxMessageSize 200
  ```

### STEP 6: User Redirected to DANALYTICA Tool
- **URL**: `https://localhost:8501` (production) or `http://localhost:8501` (local)
- **This is where**: Data analysis, ML modeling, and all analytics happen

---

## 📁 CONFIRMED: Active Streamlit File

### **File Name**: `Geometallurgy101_enhanced_COMPLETE_FIX.py`

### **File Upload Configurations Present**:

#### 1. Environment Variable (Line 29)
```python
os.environ['STREAMLIT_SERVER_MAX_UPLOAD_SIZE'] = '200'
```

#### 2. Command Line Parameters (app.py lines 912-913)
```python
"--server.maxUploadSize", "200",
"--server.maxMessageSize", "200"
```

#### 3. Dual Upload System (Lines 491-507)
```python
upload_method = st.radio(
    "Choose upload method:",
    ["File Uploader (Standard)", "File Path Input (For Large Files)"],
    help="Use 'File Path Input' for files larger than 1MB to avoid upload limits"
)

if upload_method == "File Uploader (Standard)":
    uploaded_file = st.file_uploader(...)
else:
    file_path = st.text_input(...)  # For large files
```

#### 4. Upload Info Message (Line 488)
```python
st.info("📁 **Upload Configuration**: Maximum file size is set to 200MB. If you encounter upload issues, please try a smaller file or contact support.")
```

---

## 🛡️ Supporting Configuration Files

### Flask Configuration (`app.py`)
- **Line 30**: `MAX_CONTENT_LENGTH = 200 * 1024 * 1024`  # 200 MB
- **Line 32**: `MAX_FORM_MEMORY_SIZE = 200 * 1024 * 1024`  # 200 MB
- **Lines 35-40**: `RequestEntityTooLarge` error handler

### Nginx Configuration (`nginx_geometrixpro_complete.conf`)
- **Line 30** (Flask server block): `client_max_body_size 200M;`
- **Line 83** (Streamlit server block): `client_max_body_size 200M;`

### Streamlit Config (`.streamlit/config.toml`)
```toml
[server]
maxUploadSize = 200
maxMessageSize = 200
```

### Production Config (`production_config.py`)
- **Line 72**: `MAX_CONTENT_LENGTH = 200 * 1024 * 1024`
- **Line 73**: `MAX_FORM_MEMORY_SIZE = 200 * 1024 * 1024`

### General Config (`config.py`)
- **Line 50**: `MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 200 * 1024 * 1024))`
- **Line 51**: `MAX_FORM_MEMORY_SIZE = int(os.environ.get('MAX_FORM_MEMORY_SIZE', 200 * 1024 * 1024))`

---

## ✅ CONCLUSION

### **The DANALYTICA Tool IS Using**: 
# `Geometallurgy101_enhanced_COMPLETE_FIX.py`

### **This File Contains**:
✅ All ML model fixes (normalization, feature importance)
✅ All upload size fixes (200MB support)
✅ Dual upload system (Standard + File Path Input)
✅ Environment variables for upload size
✅ Proper error handling
✅ All advanced features

### **File Size Upload Capability**:
- **Configured Limit**: 200 MB
- **Upload Methods**: 
  - File Uploader (Standard): Works for files up to browser/network limits
  - File Path Input: For very large files, bypass upload by providing local path

---

## 🔧 How to Test Upload Functionality

1. **Login** to the website at `http://localhost:5000`
2. **Navigate to Dashboard**
3. **Click** "Start DANALYTICA Tool"
4. **Wait** for tool to launch (redirects to `http://localhost:8501`)
5. **Upload your BMW sales data.csv** using either:
   - **Method A**: "File Uploader (Standard)" - Select file from browser
   - **Method B**: "File Path Input" - Enter: `C:\Users\KILIBA\OneDrive\Desktop\cursor\BMW sales data .csv`

The file should upload successfully! ✨

