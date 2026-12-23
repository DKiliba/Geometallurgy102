#!/usr/bin/env python3
"""
Fix admin login and Streamlit issues on the server
Run this script on your DigitalOcean server
"""

from app import app, db, User
from werkzeug.security import generate_password_hash
import subprocess
import sys

def fix_admin_accounts():
    """Fix admin accounts with correct password and role"""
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
                # Reset password and set admin role
                user.password = generate_password_hash('AdminPass123!')
                user.role = 'admin'
                user.is_verified = True
                user.is_admin = True  # Also set the is_admin flag for compatibility
                db.session.commit()
                
                print(f"✅ Fixed admin account:")
                print(f"   Email: {email}")
                print(f"   Username: {user.username}")
                print(f"   Password: AdminPass123!")
                print(f"   Role: {user.role}")
                print()
            else:
                print(f"❌ User not found: {email}")
        
        # Create a new admin if none exist
        admin_count = User.query.filter_by(role='admin').count()
        if admin_count == 0:
            print("🆕 Creating new admin account...")
            new_admin = User(
                username='admin',
                email='admin@geometrixpro.com',
                password=generate_password_hash('AdminPass123!'),
                role='admin',
                is_admin=True,
                is_verified=True
            )
            db.session.add(new_admin)
            db.session.commit()
            print(f"✅ Created new admin: admin@geometrixpro.com / AdminPass123!")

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
        print("\n🔑 Login credentials:")
        print("   Email: admin@geometrixpro.com")
        print("   Password: AdminPass123!")
    else:
        print("⚠️  Admin accounts fixed, but Streamlit needs manual installation")
        print("   Run: pip install streamlit")

if __name__ == "__main__":
    main()
