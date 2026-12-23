"""
Test to confirm Streamlit file uploader client-side limit
"""
import streamlit as st
import os

# Set environment variable
os.environ['STREAMLIT_SERVER_MAX_UPLOAD_SIZE'] = '200'

st.title("Upload Test - Configuration Check")

st.write("### Current Configuration:")
st.write(f"- Environment Variable STREAMLIT_SERVER_MAX_UPLOAD_SIZE: {os.environ.get('STREAMLIT_SERVER_MAX_UPLOAD_SIZE', 'NOT SET')}")

st.write("### Upload Methods:")

# Method 1: Standard uploader
st.write("#### Method 1: Standard File Uploader")
uploaded_file = st.file_uploader("Upload CSV (Standard)", type=['csv'], key="standard")
if uploaded_file:
    st.success(f"✅ Uploaded: {uploaded_file.name} ({len(uploaded_file.getvalue())/1024/1024:.2f} MB)")
    st.write("First few bytes:", uploaded_file.getvalue()[:100])

st.write("---")

# Method 2: File path
st.write("#### Method 2: File Path Input (For Large Files)")
file_path = st.text_input("Enter full path to CSV file:", key="path")
if file_path and os.path.exists(file_path):
    try:
        file_size = os.path.getsize(file_path)
        st.success(f"✅ File found: {file_path} ({file_size/1024/1024:.2f} MB)")
        
        if st.button("Load File"):
            with open(file_path, 'rb') as f:
                data = f.read()
            st.success(f"✅ Loaded {len(data)/1024/1024:.2f} MB successfully!")
            st.write("First few bytes:", data[:100])
    except Exception as e:
        st.error(f"Error: {e}")
elif file_path:
    st.error(f"❌ File not found: {file_path}")

st.write("---")
st.info("""
**Known Issue:** Streamlit's `st.file_uploader` has a client-side (browser JavaScript) 
limit that may prevent files >1MB from being uploaded, regardless of server configuration.

**Solution:** Use the "File Path Input" method for large files.
""")


