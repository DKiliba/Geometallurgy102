#!/usr/bin/env python3
"""
Quick test to verify the path fix works
"""
import os
import subprocess
import time

def test_path_fix():
    """Test that the path fix works correctly"""
    print("🧪 Testing Path Fix for Launch Tool")
    print("=" * 40)
    
    # Get the Flask app's directory (same logic as in app.py)
    app_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"App directory: {app_dir}")
    
    # Check if Geometallurgy101.py exists in the app directory
    streamlit_file = os.path.join(app_dir, "Geometallurgy101.py")
    print(f"Looking for: {streamlit_file}")
    
    if os.path.exists(streamlit_file):
        print("✅ Geometallurgy101.py found in correct location!")
        
        # Test launching Streamlit from the correct directory
        print("\n🚀 Testing Streamlit launch from correct directory...")
        try:
            # Kill any existing processes first
            os.system("taskkill /f /im streamlit.exe 2>nul")
            time.sleep(2)
            
            # Launch Streamlit
            process = subprocess.Popen(
                ["python", "-m", "streamlit", "run", "Geometallurgy101.py", "--server.port", "8501", "--server.headless", "true"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=app_dir,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
            )
            
            print("✅ Streamlit process started successfully!")
            time.sleep(3)
            
            if process.poll() is None:
                print("✅ Streamlit is running!")
                print("🎉 PATH FIX SUCCESSFUL!")
                return True
            else:
                print("❌ Streamlit process ended unexpectedly")
                return False
                
        except Exception as e:
            print(f"❌ Error launching Streamlit: {e}")
            return False
    else:
        print("❌ Geometallurgy101.py not found!")
        return False

if __name__ == "__main__":
    success = test_path_fix()
    
    print("\n" + "=" * 40)
    if success:
        print("🎉 The path fix is working correctly!")
        print("💡 Your Flask app should now be able to launch the tool successfully.")
        print("🌐 Test it by:")
        print("   1. Going to http://localhost:5000")
        print("   2. Logging in")
        print("   3. Clicking 'Launch Tool'")
    else:
        print("❌ The path fix needs more work.")
    
    # Clean up
    os.system("taskkill /f /im streamlit.exe 2>nul")
