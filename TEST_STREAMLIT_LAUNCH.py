"""Test script to verify Streamlit file can be launched"""
import os
import sys
import subprocess
import time

# Get current directory (same as app.py does)
app_dir = os.path.dirname(os.path.abspath(__file__))
streamlit_file = "Geometallurgy1011_enhanced.py"
file_path = os.path.join(app_dir, streamlit_file)

print("="*70)
print("TESTING STREAMLIT FILE LAUNCH")
print("="*70)
print(f"\n1. Checking file existence...")
print(f"   Directory: {app_dir}")
print(f"   File: {streamlit_file}")
print(f"   Full path: {file_path}")

if not os.path.exists(file_path):
    print(f"   ❌ ERROR: File not found!")
    sys.exit(1)
else:
    file_size = os.path.getsize(file_path)
    print(f"   ✅ File exists")
    print(f"   ✅ File size: {file_size:,} bytes ({file_size/1024:.2f} KB)")

print(f"\n2. Checking Python executable...")
python_path = sys.executable
print(f"   Python: {python_path}")

print(f"\n3. Testing Streamlit import...")
try:
    import streamlit
    print(f"   ✅ Streamlit is installed (version: {streamlit.__version__})")
except ImportError:
    print(f"   ❌ ERROR: Streamlit not installed!")
    sys.exit(1)

print(f"\n4. Testing file syntax...")
result = subprocess.run(
    [python_path, "-m", "py_compile", file_path],
    capture_output=True,
    text=True
)
if result.returncode == 0:
    print(f"   ✅ File syntax is valid")
else:
    print(f"   ❌ ERROR: Syntax errors found!")
    print(result.stderr)
    sys.exit(1)

print(f"\n5. Attempting to launch Streamlit (will stop after 5 seconds)...")
try:
    process = subprocess.Popen(
        [python_path, "-m", "streamlit", "run", streamlit_file, 
         "--server.port", "8501", 
         "--server.headless", "true",
         "--server.address", "0.0.0.0"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=app_dir
    )
    
    print(f"   Process started (PID: {process.pid})")
    print(f"   Waiting 5 seconds to check if it stays running...")
    time.sleep(5)
    
    if process.poll() is None:
        print(f"   ✅ Streamlit is running successfully!")
        print(f"   ✅ Access at: http://localhost:8501")
        print(f"\n   Stopping process...")
        process.terminate()
        process.wait(timeout=5)
        print(f"   ✅ Process stopped")
    else:
        stdout, stderr = process.communicate()
        print(f"   ❌ ERROR: Process exited early!")
        print(f"   Return code: {process.returncode}")
        if stderr:
            print(f"   Error output:\n{stderr.decode()}")
        sys.exit(1)
        
except Exception as e:
    print(f"   ❌ ERROR: Exception occurred: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*70)
print("✅ ALL TESTS PASSED - Streamlit file can be launched!")
print("="*70)

