#!/usr/bin/env python3
"""
Diagnostic script to check login system issues
"""

import os
import sys
from datetime import datetime, timedelta

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db, User
from werkzeug.security import generate_password_hash, check_password_hash

def diagnose_login_issues():
    """Diagnose login system issues"""
    print("🔍 Diagnosing Login System Issues")
    print("=" * 50)
    
    with app.app_context():
        try:
            # Check database connection
            print("1. Testing database connection...")
            user_count = User.query.count()
            print(f"✅ Database connected. Found {user_count} users")
            
            # Check if admin user exists
            print("\n2. Checking for admin user...")
            admin_user = User.query.filter_by(username='admin').first()
            if admin_user:
                print("✅ Admin user found")
                print(f"   - ID: {admin_user.id}")
                print(f"   - Email: {admin_user.email}")
                print(f"   - Role: {admin_user.role}")
                print(f"   - Has password hash: {bool(admin_user.password_hash)}")
                
                # Test password check
                print("\n3. Testing password verification...")
                test_password = 'password'  # Default admin password
                if admin_user.check_password(test_password):
                    print("✅ Password verification works")
                else:
                    print("❌ Password verification failed")
                    print("   - This might be why login isn't working")
                    
                    # Try to reset admin password
                    print("\n4. Attempting to reset admin password...")
                    admin_user.set_password('password')
                    db.session.commit()
                    print("✅ Admin password reset to 'password'")
                    
            else:
                print("❌ Admin user not found")
                print("   - Creating admin user...")
                admin_user = User(
                    username='admin',
                    email='admin@geometrix.com',
                    password_hash=generate_password_hash('password'),
                    role='admin',
                    subscription_tier='pro',
                    trial_start=datetime.utcnow(),
                    trial_end=datetime.utcnow() + timedelta(days=365),
                    payment_status='active'
                )
                db.session.add(admin_user)
                db.session.commit()
                print("✅ Admin user created with username: admin, password: password")
            
            # Check all users
            print("\n5. Listing all users...")
            users = User.query.all()
            for user in users:
                print(f"   - {user.username} ({user.email}) - Role: {user.role}")
            
            # Test login simulation
            print("\n6. Testing login simulation...")
            test_username = 'admin'
            test_password = 'password'
            
            user = User.query.filter_by(username=test_username).first()
            if user and user.check_password(test_password):
                print(f"✅ Login simulation successful for {test_username}")
            else:
                print(f"❌ Login simulation failed for {test_username}")
                print("   - Check username and password")
            
            print("\n🎯 Diagnosis Complete!")
            print("\n📋 Recommendations:")
            print("1. Try logging in with username: admin, password: password")
            print("2. If that doesn't work, check your database file")
            print("3. Make sure you're using the correct username/password")
            print("4. Check the application logs for error messages")
            
            return True
            
        except Exception as e:
            print(f"❌ Error during diagnosis: {e}")
            print("\n🔧 Troubleshooting steps:")
            print("1. Check if database file exists")
            print("2. Run: python recreate_db.py")
            print("3. Restart your application")
            return False

if __name__ == '__main__':
    try:
        success = diagnose_login_issues()
        if success:
            print("\n🚀 Try logging in now with:")
            print("   Username: admin")
            print("   Password: password")
        else:
            print("\n💥 Diagnosis failed. Please check your database setup.")
    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        print("Please check your application setup.")









