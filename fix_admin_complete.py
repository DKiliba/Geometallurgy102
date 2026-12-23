#!/usr/bin/env python3
"""
Complete fix for admin login issue
Run this on your server with: /var/www/geometrixpro/venv/bin/python fix_admin_complete.py
"""

from app import app, db, User
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

def fix_admin_accounts():
    """Fix admin accounts completely"""
    print("🔧 Fixing admin accounts...")
    print("=" * 50)
    
    with app.app_context():
        # Check all users
        all_users = User.query.all()
        print(f"📊 Total users in database: {len(all_users)}")
        print()
        
        # List all users
        for user in all_users:
            print(f"User: {user.username}")
            print(f"  Email: {user.email}")
            print(f"  Role: {user.role}")
            print(f"  Created: {user.created_at}")
            print()
        
        print("=" * 50)
        print("🔑 Fixing admin credentials...")
        print()
        
        # Fix or create admin@geometrixpro.com
        admin_user = User.query.filter_by(email='admin@geometrixpro.com').first()
        if admin_user:
            print(f"✅ Found admin user: {admin_user.username}")
            admin_user.set_password('AdminPass123!')  # Use set_password method
            admin_user.role = 'admin'
            admin_user.is_verified = True
            admin_user.subscription_tier = 'pro'
            admin_user.payment_status = 'active'
            admin_user.subscription_expires = datetime.utcnow() + timedelta(days=36500)  # 100 years
            admin_user.trial_end = None  # Remove trial limitation
            db.session.commit()
            print(f"✅ Admin account fixed!")
            print(f"   Username: {admin_user.username}")
            print(f"   Email: admin@geometrixpro.com")
            print(f"   Password: AdminPass123!")
            print()
        else:
            print("❌ Admin user not found, creating new one...")
            new_admin = User(
                username='admin',
                email='admin@geometrixpro.com',
                role='admin',
                is_verified=True,
                subscription_tier='pro',
                payment_status='active',
                subscription_expires=datetime.utcnow() + timedelta(days=36500)
            )
            new_admin.set_password('AdminPass123!')
            db.session.add(new_admin)
            db.session.commit()
            print(f"✅ Created new admin account!")
            print(f"   Username: admin")
            print(f"   Email: admin@geometrixpro.com")
            print(f"   Password: AdminPass123!")
            print()
        
        # Fix danfordkiliba@gmail.com
        dan_user = User.query.filter_by(email='danfordkiliba@gmail.com').first()
        if dan_user:
            print(f"✅ Found user: {dan_user.username}")
            dan_user.set_password('AdminPass123!')  # Use set_password method
            dan_user.role = 'admin'
            dan_user.is_verified = True
            dan_user.subscription_tier = 'pro'
            dan_user.payment_status = 'active'
            dan_user.subscription_expires = datetime.utcnow() + timedelta(days=36500)  # 100 years
            dan_user.trial_end = None  # Remove trial limitation
            db.session.commit()
            print(f"✅ Account upgraded to admin!")
            print(f"   Username: {dan_user.username}")
            print(f"   Email: danfordkiliba@gmail.com")
            print(f"   Password: AdminPass123!")
            print()
        else:
            print("❌ danfordkiliba@gmail.com not found")
            print()
        
        print("=" * 50)
        print("🎉 Admin fix completed!")
        print()
        print("🔑 Login credentials:")
        print("=" * 50)
        
        if admin_user:
            print(f"Option 1:")
            print(f"  Username: {admin_user.username}")
            print(f"  Password: AdminPass123!")
            print()
        
        if dan_user:
            print(f"Option 2:")
            print(f"  Username: {dan_user.username}")
            print(f"  Password: AdminPass123!")
            print()
        
        print("=" * 50)
        print("✅ All accounts have unlimited access (100 years subscription)")
        print("✅ No trial limitations")
        print("✅ Admin role granted")

if __name__ == "__main__":
    fix_admin_accounts()

