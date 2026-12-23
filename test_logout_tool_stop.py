#!/usr/bin/env python3
"""
Test script to verify that the Streamlit tool stops after logout
"""

import requests
import sys
import time
import os
import psutil

def is_streamlit_running():
    """Check if Streamlit is running"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['name'] == 'streamlit.exe' or 'streamlit' in str(proc.info['cmdline']):
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return False

def kill_streamlit():
    """Kill any running Streamlit processes"""
    print("🛑 Stopping any running Streamlit processes...")
    try:
        os.system("taskkill /f /im streamlit.exe 2>nul")
        time.sleep(2)
        return True
    except Exception as e:
        print(f"⚠️ Error stopping Streamlit: {e}")
        return False

def login():
    """Log in to the application"""
    print("🔑 Logging in...")
    
    session = requests.Session()
    
    # Get the login page
    try:
        response = session.get('http://localhost:5000/login', timeout=5)
        
        if response.status_code != 200:
            print(f"❌ Failed to access login page. Status code: {response.status_code}")
            return None
        
        # Submit login form
        login_data = {
            'username': 'admin',
            'password': 'password'
        }
        
        response = session.post(
            'http://localhost:5000/login',
            data=login_data,
            allow_redirects=True,
            timeout=5
        )
        
        # Check if login was successful
        if 'dashboard' in response.url:
            print("✅ Login successful!")
            return session
        else:
            print("❌ Login failed.")
            return None
    
    except Exception as e:
        print(f"❌ Error during login: {e}")
        return None

def test_logout_tool_stop():
    """Test that the tool stops after logout"""
    print("🔍 Testing tool stop on logout...")
    
    # Make sure Streamlit is not running
    kill_streamlit()
    
    # Login
    session = login()
    if not session:
        print("❌ Could not log in. Exiting...")
        return False
    
    # Launch tool
    try:
        print("🚀 Launching tool...")
        response = session.get('http://localhost:5000/launch_tool', timeout=5)
        
        # Check if the request was successful
        if response.status_code != 200:
            print(f"❌ Failed to launch tool. Status code: {response.status_code}")
            return False
        
        # Wait for Streamlit to start
        print("⏳ Waiting for Streamlit to start...")
        for _ in range(10):
            if is_streamlit_running():
                print("✅ Streamlit is running!")
                break
            time.sleep(1)
        else:
            print("❌ Streamlit did not start within the timeout period.")
            return False
        
        # Now logout
        print("🚪 Logging out...")
        response = session.get('http://localhost:5000/logout', timeout=5)
        
        # Check if logout was successful
        if response.status_code != 200:
            print(f"❌ Failed to logout. Status code: {response.status_code}")
            return False
        
        # Wait for Streamlit to stop
        print("⏳ Waiting for Streamlit to stop after logout...")
        for _ in range(10):
            if not is_streamlit_running():
                print("✅ Streamlit stopped after logout!")
                return True
            time.sleep(1)
        
        # If Streamlit is still running, the test failed
        if is_streamlit_running():
            print("❌ Streamlit is still running after logout!")
            kill_streamlit()
            return False
        
        return True
    
    except Exception as e:
        print(f"❌ Error during test: {e}")
        return False
    
    finally:
        # Make sure Streamlit is stopped
        kill_streamlit()

def main():
    """Main function"""
    print("🚀 Starting logout tool stop test...")
    
    # Check if the website is running
    try:
        response = requests.get('http://localhost:5000', timeout=5)
        if response.status_code != 200:
            print(f"❌ Website is not accessible. Status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Website is not accessible: {e}")
        print("❓ Make sure the Flask app is running (python simple_app.py)")
        return False
    
    # Test logout tool stop
    success = test_logout_tool_stop()
    
    print("\n✅ Logout tool stop test passed!" if success else "\n❌ Logout tool stop test failed.")
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
