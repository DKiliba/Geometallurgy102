#!/usr/bin/env python3
"""
Test script to verify the launch_tool functionality
"""
import requests
import time
import webbrowser

def test_launch_tool():
    """Test the launch_tool endpoint"""
    base_url = "http://localhost:5000"
    
    print("🧪 Testing GeoMetrix Pro Launch Tool Functionality")
    print("=" * 50)
    
    # Test 1: Check if Flask app is running
    print("1. Testing Flask app connectivity...")
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("✅ Flask app is running successfully")
        else:
            print(f"❌ Flask app returned status code: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to Flask app: {e}")
        return False
    
    # Test 2: Check tool status before launch
    print("\n2. Checking tool status before launch...")
    try:
        response = requests.get(f"{base_url}/tool_status", timeout=5)
        if response.status_code == 200:
            status_data = response.json()
            print(f"📊 Tool status: {status_data['status']}")
            print(f"💬 Message: {status_data['message']}")
        else:
            print(f"❌ Tool status check failed: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Tool status check failed: {e}")
    
    # Test 3: Test launch_tool endpoint (this will redirect, so we expect 302)
    print("\n3. Testing launch_tool endpoint...")
    try:
        response = requests.get(f"{base_url}/launch_tool", timeout=10, allow_redirects=False)
        if response.status_code == 302:
            print("✅ Launch tool endpoint responded correctly (redirect)")
            print(f"📍 Redirect location: {response.headers.get('Location', 'Not specified')}")
        else:
            print(f"❌ Launch tool returned unexpected status: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Launch tool test failed: {e}")
    
    # Test 4: Wait and check if Streamlit is running
    print("\n4. Waiting for Streamlit to start...")
    time.sleep(8)  # Give Streamlit time to start
    
    try:
        response = requests.get(f"{base_url}/tool_status", timeout=5)
        if response.status_code == 200:
            status_data = response.json()
            print(f"📊 Tool status after launch: {status_data['status']}")
            print(f"💬 Message: {status_data['message']}")
            
            if status_data['status'] == 'running':
                print("✅ Streamlit tool launched successfully!")
                print(f"🌐 Streamlit URL: {status_data.get('url', 'http://localhost:8501')}")
                
                # Test 5: Try to access Streamlit directly
                print("\n5. Testing Streamlit connectivity...")
                try:
                    streamlit_response = requests.get("http://localhost:8501", timeout=5)
                    if streamlit_response.status_code == 200:
                        print("✅ Streamlit app is accessible!")
                        return True
                    else:
                        print(f"❌ Streamlit returned status: {streamlit_response.status_code}")
                except requests.exceptions.RequestException as e:
                    print(f"❌ Cannot connect to Streamlit: {e}")
            else:
                print("❌ Streamlit tool did not start successfully")
        else:
            print(f"❌ Tool status check after launch failed: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Tool status check after launch failed: {e}")
    
    return False

if __name__ == "__main__":
    success = test_launch_tool()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 All tests passed! The launch tool functionality is working correctly.")
        print("💡 You can now use the 'Launch Tool' button in your Flask app dashboard.")
    else:
        print("❌ Some tests failed. Please check the Flask app and Streamlit configuration.")
    
    print("\n📝 Manual testing steps:")
    print("1. Open http://localhost:5000 in your browser")
    print("2. Log in to your account")
    print("3. Click the 'Launch Tool' button")
    print("4. Check if Streamlit opens at http://localhost:8501")
