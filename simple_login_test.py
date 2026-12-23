#!/usr/bin/env python3
"""
Simple login test script with detailed debugging
"""

import requests
import sys
from bs4 import BeautifulSoup
import re

def debug_login():
    """Test login with detailed debugging"""
    print("🔍 Testing login with detailed debugging...")
    
    # Create a session to maintain cookies
    session = requests.Session()
    
    # Step 1: Get the login page
    print("\n📋 Step 1: Getting login page...")
    try:
        response = session.get('http://localhost:5000/login', timeout=5)
        print(f"Status code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Failed to access login page. Status code: {response.status_code}")
            return False
        
        # Save cookies for debugging
        print(f"Cookies: {session.cookies.get_dict()}")
        
        # Parse the HTML content
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Check for login form
        login_form = soup.find('form')
        if not login_form:
            print("❌ No form found on login page.")
            print(f"Page content: {response.text[:500]}...")
            return False
        
        # Extract form action
        form_action = login_form.get('action', '/login')
        print(f"Form action: {form_action}")
        
        # Extract CSRF token if present
        csrf_input = login_form.find('input', {'name': 'csrf_token'})
        csrf_token = csrf_input.get('value') if csrf_input else None
        print(f"CSRF token found: {bool(csrf_token)}")
        
        # Check for username and password fields
        username_field = login_form.find('input', {'name': 'username'})
        password_field = login_form.find('input', {'name': 'password'})
        
        if not username_field:
            print("❌ Username field not found in form.")
            return False
        
        if not password_field:
            print("❌ Password field not found in form.")
            return False
        
        print("✅ Login form looks valid.")
    
    except Exception as e:
        print(f"❌ Error accessing login page: {e}")
        return False
    
    # Step 2: Submit login form
    print("\n📋 Step 2: Submitting login form...")
    try:
        # Prepare login data
        login_data = {
            'username': 'admin',
            'password': 'password'
        }
        
        # Add CSRF token if found
        if csrf_token:
            login_data['csrf_token'] = csrf_token
        
        print(f"Login data: {login_data}")
        
        # Submit login form
        login_url = 'http://localhost:5000' + form_action if form_action.startswith('/') else form_action
        print(f"Submitting to URL: {login_url}")
        
        response = session.post(
            login_url,
            data=login_data,
            allow_redirects=False,  # Don't follow redirects yet for debugging
            timeout=5
        )
        
        print(f"Status code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        print(f"Cookies: {session.cookies.get_dict()}")
        
        # Check for redirect (successful login usually redirects)
        if response.status_code in (301, 302, 303, 307, 308):
            redirect_url = response.headers.get('Location', '')
            print(f"Redirect URL: {redirect_url}")
            
            # Follow the redirect
            print("\n📋 Step 3: Following redirect...")
            redirect_full_url = 'http://localhost:5000' + redirect_url if redirect_url.startswith('/') else redirect_url
            print(f"Full redirect URL: {redirect_full_url}")
            
            response = session.get(redirect_full_url, timeout=5)
            print(f"Status code after redirect: {response.status_code}")
            print(f"Final URL: {response.url}")
            
            # Check if we're on the dashboard
            if 'dashboard' in response.url:
                print("✅ Login successful! Redirected to dashboard.")
                
                # Check if the dashboard contains a welcome message or username
                if re.search(r'welcome|dashboard|admin', response.text, re.IGNORECASE):
                    print("✅ Dashboard contains welcome message or username.")
                else:
                    print("⚠️ Dashboard does not contain expected content.")
                
                return True
            else:
                print("❌ Not redirected to dashboard.")
                print(f"Page content: {response.text[:500]}...")
                return False
        
        else:
            # No redirect - check for error messages
            print("❌ No redirect after login attempt.")
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for flash messages or error indicators
            flash_messages = soup.find_all(class_=re.compile(r'flash|alert|error|message'))
            if flash_messages:
                print("Found potential error messages:")
                for msg in flash_messages:
                    print(f"- {msg.get_text().strip()}")
            
            print(f"Page content: {response.text[:500]}...")
            return False
    
    except Exception as e:
        print(f"❌ Error during login submission: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting simple login test with detailed debugging...")
    success = debug_login()
    print("\n✅ Login test passed!" if success else "\n❌ Login test failed.")
    sys.exit(0 if success else 1)
