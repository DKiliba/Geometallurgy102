#!/usr/bin/env python3
"""
Test script to verify logout functionality and tool stopping
"""

import subprocess
import time
import os

def test_streamlit_processes():
    """Test if Streamlit processes are running"""
    try:
        result = subprocess.run(['tasklist', '/fi', 'imagename eq streamlit.exe'], 
                              capture_output=True, text=True)
        if 'streamlit.exe' in result.stdout:
            print("✅ Streamlit processes found running")
            return True
        else:
            print("ℹ️ No Streamlit processes running")
            return False
    except Exception as e:
        print(f"❌ Error checking processes: {e}")
        return False

def test_geometrix_processes():
    """Test if Geometrix-related processes are running"""
    try:
        # Check for Python processes with Geometrix in command line
        result = subprocess.run(['wmic', 'process', 'where', 'commandline like "%geometrix%"', 'get', 'processid,commandline'], 
                              capture_output=True, text=True)
        if 'geometrix' in result.stdout.lower():
            print("✅ Geometrix processes found running")
            return True
        else:
            print("ℹ️ No Geometrix processes running")
            return False
    except Exception as e:
        print(f"❌ Error checking Geometrix processes: {e}")
        return False

def test_ports():
    """Test if Streamlit ports are in use"""
    ports = [8501, 8502, 8503]
    active_ports = []
    
    for port in ports:
        try:
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            if f':{port}' in result.stdout:
                active_ports.append(port)
        except:
            pass
    
    if active_ports:
        print(f"✅ Active Streamlit ports found: {active_ports}")
        return True
    else:
        print("ℹ️ No active Streamlit ports found")
        return False

def simulate_logout():
    """Simulate the logout process"""
    print("\n🧪 Simulating logout process...")
    
    # Import the stop function from app.py
    try:
        import sys
        sys.path.append('.')
        from app import stop_all_geometrix_tools
        
        print("🛑 Running comprehensive tool stop...")
        results = stop_all_geometrix_tools()
        
        print("\n📊 Results:")
        for method, result in results:
            status = "✅ Success" if result == 0 else f"ℹ️ Result: {result}"
            print(f"  {method}: {status}")
        
        return results
        
    except Exception as e:
        print(f"❌ Error running stop function: {e}")
        return None

def main():
    """Main test function"""
    print("🧪 Geometrix Tool Logout Test")
    print("=" * 40)
    
    print("\n1. Checking current processes...")
    streamlit_running = test_streamlit_processes()
    geometrix_running = test_geometrix_processes()
    ports_active = test_ports()
    
    print(f"\n📋 Current Status:")
    print(f"  Streamlit processes: {'Running' if streamlit_running else 'Not running'}")
    print(f"  Geometrix processes: {'Running' if geometrix_running else 'Not running'}")
    print(f"  Streamlit ports: {'Active' if ports_active else 'Not active'}")
    
    if streamlit_running or geometrix_running or ports_active:
        print("\n2. Testing logout functionality...")
        results = simulate_logout()
        
        if results:
            print("\n3. Verifying cleanup...")
            time.sleep(2)  # Wait a moment for processes to stop
            
            streamlit_after = test_streamlit_processes()
            geometrix_after = test_geometrix_processes()
            ports_after = test_ports()
            
            print(f"\n📋 After Logout:")
            print(f"  Streamlit processes: {'Still running' if streamlit_after else 'Stopped'}")
            print(f"  Geometrix processes: {'Still running' if geometrix_after else 'Stopped'}")
            print(f"  Streamlit ports: {'Still active' if ports_after else 'Cleared'}")
            
            if not streamlit_after and not geometrix_after and not ports_after:
                print("\n✅ SUCCESS: All Geometrix tools stopped successfully!")
            else:
                print("\n⚠️ WARNING: Some processes may still be running")
        else:
            print("\n❌ FAILED: Could not run stop function")
    else:
        print("\nℹ️ No Geometrix tools running to test with")
        print("💡 Start a Geometrix tool first, then run this test")

if __name__ == '__main__':
    main()
