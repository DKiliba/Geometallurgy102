#!/usr/bin/env python3
"""
Fix admin account to have UNLIMITED access to ALL features including ML
Run on server: /var/www/geometrixpro/venv/bin/python fix_admin_unlimited_access.py
"""

from app import app, db, User
from datetime import datetime, timedelta

def fix_admin_unlimited_access():
    """Give admin accounts unlimited access to ALL features"""
    print("🔧 Fixing admin accounts for unlimited access...")
    print("=" * 60)
    
    with app.app_context():
        # Find all admin users
        admin_emails = [
            'admin@geometrixpro.com',
            'danfordkiliba@gmail.com'
        ]
        
        for email in admin_emails:
            user = User.query.filter_by(email=email).first()
            if user:
                print(f"\n✅ Found user: {user.username} ({user.email})")
                print(f"   Current role: {user.role}")
                print(f"   Current subscription: {user.subscription_tier}")
                print(f"   Current payment status: {user.payment_status}")
                
                # Set ADMIN role (grants unlimited access in can_access_feature)
                user.role = 'admin'
                
                # Set PRO subscription (100 years - essentially unlimited)
                user.subscription_tier = 'pro'
                user.subscription_expires = datetime.utcnow() + timedelta(days=36500)  # 100 years
                
                # Set active payment status
                user.payment_status = 'active'
                
                # Remove trial limitations
                user.trial_end = None
                user.trial_start = None
                
                # Verify account
                user.is_verified = True
                
                db.session.commit()
                
                print(f"\n   ✅ UPDATED:")
                print(f"   Role: {user.role} (UNLIMITED ACCESS)")
                print(f"   Subscription: {user.subscription_tier}")
                print(f"   Expires: {user.subscription_expires}")
                print(f"   Payment Status: {user.payment_status}")
                print(f"   Trial End: {user.trial_end} (removed)")
                print()
                
                # Test feature access
                print(f"   🧪 Testing feature access:")
                features = ['data_upload', 'data_cleaning', 'visualization', 
                           'statistics', 'ml_models', 'advanced_analytics', 'api_access']
                for feature in features:
                    has_access = user.can_access_feature(feature)
                    status = "✅" if has_access else "❌"
                    print(f"      {status} {feature}: {has_access}")
                
            else:
                print(f"❌ User not found: {email}")
        
        print("\n" + "=" * 60)
        print("🎉 Admin accounts fixed!")
        print("=" * 60)
        print("\n📋 Features Access:")
        print("   ✅ Data Upload")
        print("   ✅ Data Cleaning")
        print("   ✅ Visualization")
        print("   ✅ Statistics (Statistical Analysis)")
        print("   ✅ ML Models (Machine Learning)")
        print("   ✅ Advanced Analytics")
        print("   ✅ API Access")
        print("   ✅ Unlimited Usage")
        print()
        print("🔑 Login with:")
        print("   Username: admin")
        print("   Password: unchanged; use the password-reset flow if needed")
        print()
        print("🚀 Now you can access ALL features including Machine Learning!")

if __name__ == "__main__":
    fix_admin_unlimited_access()

