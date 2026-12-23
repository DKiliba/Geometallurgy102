# File Upload Size Fix - DANALYTICA

## Problem
The Streamlit tool was not able to load files larger than 1MB, even though it should handle files up to 200MB.

## Root Cause
The issue was caused by **TWO** restrictions:
1. **Streamlit Configuration**: Missing `--server.maxUploadSize` parameter
2. **Nginx Configuration**: Default `client_max_body_size` is 1MB

## What Was Fixed

### 1. ✅ Streamlit Launch Configuration (`app.py`)
**Changed:** Line 887-896
- Added `--server.maxUploadSize=200` parameter to the Streamlit launch command
- This allows Streamlit to accept files up to 200MB

### 2. ✅ Streamlit Config File (`.streamlit/config.toml`)
**Created:** New configuration file
- Set `maxUploadSize = 200` in the server configuration
- Added other optimizations for better performance
- This ensures the setting persists even if command-line parameters are not used

### 3. ✅ Nginx Configuration (`nginx_geometrixpro_complete.conf`)
**Changed:** Added `client_max_body_size 200M` to both server blocks
- Flask App server (localhost:5000) - Line 30
- Streamlit Tool server (localhost:8501) - Line 83
- This allows Nginx to accept file uploads up to 200MB

## How to Apply the Changes

### For Local Development (Windows)
1. **Restart the Flask app** - The changes to `app.py` are already in effect
   ```batch
   run_app.bat
   ```
   Or press Ctrl+C in your current terminal and restart the app

2. **Launch the tool again** - The new configuration will be used

### For Production Server (Linux/VPS)
If you're using Nginx on a production server:

1. **Update the Nginx configuration file on your server:**
   ```bash
   sudo nano /etc/nginx/sites-available/geometrixpro
   ```

2. **Add this line** in BOTH server blocks (after the security headers, before location blocks):
   ```nginx
   # File Upload Size Limit (set to 200MB to match Streamlit)
   client_max_body_size 200M;
   ```

3. **Test the Nginx configuration:**
   ```bash
   sudo nginx -t
   ```

4. **Reload Nginx** (if test passed):
   ```bash
   sudo systemctl reload nginx
   ```

5. **Restart your Flask app** (to use the new Streamlit launch parameters):
   ```bash
   sudo systemctl restart geometrixpro
   ```
   Or if using PM2:
   ```bash
   pm2 restart geometrixpro
   ```

## Verification

To verify the fix is working:

1. **Launch the Streamlit tool** from your dashboard
2. **Try uploading a file larger than 1MB** (but less than 200MB)
3. **The upload should now work without errors**

## Additional Notes

### File Size Limits
- **Maximum upload size:** 200MB
- **Recommended file size:** Under 50MB for optimal performance
- For larger files, consider:
  - Compressing the CSV file
  - Splitting into smaller chunks
  - Using data sampling techniques

### Performance Tips
- Files over 50MB may take longer to process
- Ensure stable internet connection for large uploads
- Consider using the data aggregation features to reduce dataset size

### If Issues Persist
If you still experience upload issues after applying these changes:

1. **Check browser console** for errors (F12 → Console tab)
2. **Check file format** - ensure it's a valid CSV file
3. **Try a smaller file** first to verify the configuration works
4. **Check server logs:**
   ```bash
   # Flask logs
   tail -f logs/flask_app.log
   
   # Nginx logs
   sudo tail -f /var/log/nginx/error.log
   ```

## Technical Details

### Streamlit Configuration Options
```toml
[server]
maxUploadSize = 200          # Maximum file upload size in MB
maxMessageSize = 200         # Maximum WebSocket message size in MB
enableXsrfProtection = true  # Security
```

### Nginx Client Max Body Size
```nginx
client_max_body_size 200M;   # Maximum request body size
```

This setting must be set in the `server` block or `http` block in Nginx configuration.

## Summary of Changes
✅ `app.py` - Added `--server.maxUploadSize=200` parameter  
✅ `.streamlit/config.toml` - Created with maxUploadSize configuration  
✅ `nginx_geometrixpro_complete.conf` - Added `client_max_body_size 200M`  

**Status:** All changes complete! Just restart your services to apply.

