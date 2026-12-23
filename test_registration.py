#!/usr/bin/env python3
"""
Test script for registration and login functionality
"""

import requests
import time
import sys
from bs4 import BeautifulSoup

def get_csrf_token(html_content):
    """Extract CSRF token from HTML content"""
    soup = BeautifulSoup(html_content, 'html.parser')
    csrf_token = None
    
    # Look for CSRF token in a hidden input field
    csrf_input = soup.find('input', {'name': 'csrf_token'})
    if csrf_input:
        csrf_token = csrf_input.get('value')
    
    return csrf_token

def test_registration():
    """Test user registration"""
    print("🔍 Testing registration...")
    
    # Get the registration page
    try:
        session = requests.Session()
        response = session.get('http://localhost:5000/register', timeout=5)
        
        if response.status_code != 200:
            print(f"❌ Failed to access registration page. Status code: {response.status_code}")
            return False
        
        # Extract CSRF token if present
        csrf_token = get_csrf_token(response.text)
        
        # Prepare registration data
        registration_data = {
            'username': f'testuser_{int(time.time())}',
            'email': f'testuser_{int(time.time())}@example.com',
            'password': 'testpassword'
        }
        
        # Add CSRF token if found
        if csrf_token:
            registration_data['csrf_token'] = csrf_token
        
        print(f"📝 Registering user: {registration_data['username']}")
        
        # Submit registration form
        response = session.post(
            'http://localhost:5000/register',
            data=registration_data,
            allow_redirects=True,
            timeout=5
        )
        
        # Check if registration was successful (usually redirects to login page)
        if response.url.endswith('/login') or 'login' in response.url:
            print("✅ Registration successful! Redirected to login page.")
            return registration_data
        else:
            print(f"❌ Registration failed. Current URL: {response.url}")
            print(f"Response content: {response.text[:500]}...")
            return False
    
    except Exception as e:
        print(f"❌ Error during registration: {e}")
        return False

def test_login(credentials):
    """Test user login with provided credentials"""
    print("\n🔍 Testing login...")
    
    if not credentials:
        print("❌ No credentials provided for login test.")
        return False
    
    try:
        session = requests.Session()
        response = session.get('http://localhost:5000/login', timeout=5)
        
        if response.status_code != 200:
            print(f"❌ Failed to access login page. Status code: {response.status_code}")
            return False
        
        # Extract CSRF token if present
        csrf_token = get_csrf_token(response.text)
        
        # Prepare login data
        login_data = {
            'username': credentials['username'],
            'password': credentials['password']
        }
        
        # Add CSRF token if found
        if csrf_token:
            login_data['csrf_token'] = csrf_token
        
        print(f"🔑 Logging in as: {login_data['username']}")
        
        # Submit login form
        response = session.post(
            'http://localhost:5000/login',
            data=login_data,
            allow_redirects=True,
            timeout=5
        )
        
        # Check if login was successful (usually redirects to dashboard)
        if response.url.endswith('/dashboard') or 'dashboard' in response.url:
            print("✅ Login successful! Redirected to dashboard.")
            
            # Check if the dashboard contains the username
            if credentials['username'] in response.text:
                print(f"✅ Dashboard contains username: {credentials['username']}")
            else:
                print("⚠️ Dashboard does not contain username.")
            
            return True
        else:
            print(f"❌ Login failed. Current URL: {response.url}")
            print(f"Response content: {response.text[:500]}...")
            return False
    
    except Exception as e:
        print(f"❌ Error during login: {e}")
        return False

def main():
    """Main function"""
    print("🚀 Starting registration and login test...")
    
    # Test registration
    credentials = test_registration()
    if not credentials:
        print("\n❌ Registration test failed. Exiting...")
        return False
    
    # Test login with the newly registered user
    if not test_login(credentials):
        print("\n❌ Login test failed. Exiting...")
        return False
    
    print("\n✅ All tests passed!")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
