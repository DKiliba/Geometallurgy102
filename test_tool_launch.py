#!/usr/bin/env python3
"""
Test script for tool launch functionality
"""

import requests
import sys
import time
import os
import psutil
import subprocess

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

def test_tool_launch():
    """Test tool launch functionality"""
    print("🔍 Testing tool launch...")
    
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
        
        # Check if Streamlit is accessible
        print("🔍 Checking if Streamlit is accessible...")
        try:
            streamlit_response = requests.get('http://localhost:8501', timeout=5)
            print(f"Streamlit status code: {streamlit_response.status_code}")
            
            if streamlit_response.status_code == 200:
                print("✅ Streamlit is accessible!")
            else:
                print(f"⚠️ Streamlit returned status code {streamlit_response.status_code}")
        except Exception as e:
            print(f"⚠️ Error accessing Streamlit: {e}")
        
        return True
    
    except Exception as e:
        print(f"❌ Error during tool launch: {e}")
        return False
    
    finally:
        # Stop the tool
        try:
            print("🛑 Stopping tool...")
            session.get('http://localhost:5000/stop_tool', timeout=5)
            
            # Wait for Streamlit to stop
            print("⏳ Waiting for Streamlit to stop...")
            for _ in range(5):
                if not is_streamlit_running():
                    print("✅ Streamlit stopped!")
                    break
                time.sleep(1)
            else:
                print("⚠️ Streamlit did not stop within the timeout period.")
                kill_streamlit()
        except Exception as e:
            print(f"⚠️ Error stopping tool: {e}")
            kill_streamlit()

def main():
    """Main function"""
    print("🚀 Starting tool launch test...")
    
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
    
    # Test tool launch
    success = test_tool_launch()
    
    print("\n✅ Tool launch test passed!" if success else "\n❌ Tool launch test failed.")
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
