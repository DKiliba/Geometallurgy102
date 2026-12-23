#!/usr/bin/env python3
"""
Fix admin login and Streamlit issues on the server
Run this script on your DigitalOcean server
"""

from app import app, db, User
import subprocess
import sys

def fix_admin_accounts():
    """Grant admin role without resetting or printing a password."""
    print("🔧 Fixing admin accounts...")
    
    with app.app_context():
        # List of admin emails to fix
        admin_emails = [
            'admin@geometrixpro.com',
            'danfordkiliba@gmail.com'
        ]
        
        for email in admin_emails:
            user = User.query.filter_by(email=email).first()
            if user:
                # Keep the existing password. Set the password through the reset flow.
                user.role = 'admin'
                user.is_verified = True
                user.is_admin = True  # Also set the is_admin flag for compatibility
                db.session.commit()
                
                print(f"✅ Fixed admin account:")
                print(f"   Email: {email}")
                print(f"   Username: {user.username}")
                print(f"   Role: {user.role}")
                print("   Password unchanged. Use the password-reset flow to set a new password.")
                print()
            else:
                print(f"❌ User not found: {email}")
        
        # Create a new admin if none exist
        admin_count = User.query.filter_by(role='admin').count()
        if admin_count == 0:
            print("🆕 No admin account exists.")
            print("   Create one through registration or the password-reset flow.")
            print("   This script does not set or print a password.")

def install_missing_dependencies():
    """Install missing Python dependencies"""
    print("📦 Installing missing dependencies...")
    
    # Update pip first
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], check=True)
    
    # Install requirements
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        print("✅ All dependencies installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        print("🔧 Trying to install key packages individually...")
        
        # Install key packages individually
        packages = [
            'streamlit==1.28.1',
            'PyJWT==2.8.0',
            'openai==1.3.0',
            'schedule==1.2.0',
            'statsmodels==0.14.0',
            'sympy==1.12',
            'scipy==1.11.4'
        ]
        
        for package in packages:
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", package], check=True)
                print(f"✅ Installed {package}")
            except subprocess.CalledProcessError:
                print(f"❌ Failed to install {package}")

def test_streamlit_import():
    """Test if Streamlit can be imported"""
    print("🧪 Testing Streamlit import...")
    try:
        import streamlit as st
        print("✅ Streamlit imported successfully!")
        return True
    except ImportError as e:
        print(f"❌ Streamlit import failed: {e}")
        return False

def main():
    print("🚀 Starting admin and Streamlit fixes...")
    print("=" * 50)
    
    # Fix admin accounts
    fix_admin_accounts()
    
    print("=" * 50)
    
    # Install missing dependencies
    install_missing_dependencies()
    
    print("=" * 50)
    
    # Test Streamlit
    streamlit_ok = test_streamlit_import()
    
    print("=" * 50)
    print("🎉 Fix completed!")
    
    if streamlit_ok:
        print("✅ Admin accounts fixed and Streamlit ready!")
        print("\n🔑 Login:")
        print("   Use the existing admin account.")
        print("   Set or recover the password with the password-reset flow.")
    else:
        print("⚠️  Admin accounts fixed, but Streamlit needs manual installation")
        print("   Run: pip install streamlit")

if __name__ == "__main__":
    main()
