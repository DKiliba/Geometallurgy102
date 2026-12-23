#!/usr/bin/env python3
"""
Test script for password reset functionality
"""

import os
import sys
from datetime import datetime, timedelta

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db, User
from werkzeug.security import generate_password_hash

def test_password_reset():
    """Test the password reset functionality"""
    print("🧪 Testing Password Reset Functionality")
    print("=" * 50)
    
    with app.app_context():
        # Create a test user if it doesn't exist
        test_user = User.query.filter_by(username='testuser').first()
        if not test_user:
            print("📝 Creating test user...")
            test_user = User(
                username='testuser',
                email='test@example.com',
                password_hash=generate_password_hash('oldpassword'),
                subscription_tier='free',
                trial_start=datetime.utcnow(),
                trial_end=datetime.utcnow() + timedelta(days=7),
                payment_status='trial'
            )
            db.session.add(test_user)
            db.session.commit()
            print("✅ Test user created")
        else:
            print("✅ Test user already exists")
        
        # Test 1: Generate reset token
        print("\n🔑 Testing token generation...")
        token = test_user.generate_reset_token()
        db.session.commit()
        
        if test_user.reset_token and test_user.reset_expires:
            print("✅ Reset token generated successfully")
            print(f"   Token expires at: {test_user.reset_expires}")
        else:
            print("❌ Failed to generate reset token")
            return False
        
        # Test 2: Verify token
        print("\n🔍 Testing token verification...")
        if test_user.verify_reset_token(token):
            print("✅ Token verification successful")
        else:
            print("❌ Token verification failed")
            return False
        
        # Test 3: Test with wrong token
        print("\n🚫 Testing with wrong token...")
        if not test_user.verify_reset_token('wrongtoken'):
            print("✅ Correctly rejected wrong token")
        else:
            print("❌ Should have rejected wrong token")
            return False
        
        # Test 4: Test expired token
        print("\n⏰ Testing expired token...")
        # Manually set expiration to past
        test_user.reset_expires = datetime.utcnow() - timedelta(hours=1)
        db.session.commit()
        
        if not test_user.verify_reset_token(token):
            print("✅ Correctly rejected expired token")
        else:
            print("❌ Should have rejected expired token")
            return False
        
        # Test 5: Clear reset token
        print("\n🧹 Testing token cleanup...")
        test_user.clear_reset_token()
        db.session.commit()
        
        if not test_user.reset_token and not test_user.reset_expires:
            print("✅ Token cleared successfully")
        else:
            print("❌ Failed to clear token")
            return False
        
        print("\n🎉 All password reset tests passed!")
        print("✅ Token generation works")
        print("✅ Token verification works")
        print("✅ Security checks work")
        print("✅ Token cleanup works")
        
        return True

if __name__ == '__main__':
    try:
        success = test_password_reset()
        if success:
            print("\n🚀 Password reset system is ready to use!")
            print("\n📋 Next steps:")
            print("1. Start your application: python app.py")
            print("2. Go to login page and click 'Forgot your password?'")
            print("3. Enter your email address")
            print("4. Check your email for reset link")
            print("5. Click the link and set a new password")
        else:
            print("\n❌ Some tests failed. Please check the implementation.")
    except Exception as e:
        print(f"\n💥 Error during testing: {e}")
        print("Please make sure your database is properly set up.")









