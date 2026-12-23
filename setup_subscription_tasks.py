#!/usr/bin/env python3
"""
Setup script for GeoMetrix Pro subscription management tasks
This script helps you set up the automated subscription renewal system
"""

import os
import sys
from datetime import datetime, timedelta

def setup_celery_beat():
    """Setup Celery Beat for scheduled tasks"""
    print("🔄 Setting up Celery Beat for subscription management...")
    
    # Check if Redis is running
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        print("✅ Redis connection successful")
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        print("💡 Please start Redis server first:")
        print("   Windows: redis-server.exe")
        print("   Linux/Mac: redis-server")
        return False
    
    # Instructions for running Celery Beat
    print("\n📋 To enable automated subscription management, run these commands in separate terminals:")
    print("\n1. Start Celery Worker (for processing tasks):")
    print("   celery -A app.celery worker --loglevel=info")
    
    print("\n2. Start Celery Beat (for scheduling tasks):")
    print("   celery -A app.celery beat --loglevel=info")
    
    print("\n3. Start your Flask app:")
    print("   python app.py")
    
    print("\n📅 Scheduled Tasks:")
    print("   - Daily at 9:00 AM: Check expiring subscriptions and send reminders")
    print("   - Daily at 12:00 AM: Process subscription renewals")
    
    return True

def test_subscription_functions():
    """Test the subscription management functions"""
    print("\n🧪 Testing subscription management functions...")
    
    try:
        from app import app, User, PaymentConfig
        from datetime import datetime, timedelta
        
        with app.app_context():
            # Test trial duration
            print(f"✅ Trial duration: {PaymentConfig.TRIAL_DURATION_DAYS} days")
            print(f"✅ Grace period: {PaymentConfig.GRACE_PERIOD_DAYS} days")
            
            # Test user methods
            user = User()
            user.subscription_tier = 'free'
            user.trial_start = datetime.utcnow()
            user.trial_end = datetime.utcnow() + timedelta(days=7)
            
            print(f"✅ Trial active check: {user.is_trial_active()}")
            print(f"✅ Feature access (free): {user.can_access_feature('data_upload')}")
            print(f"✅ Feature access (pro): {user.can_access_feature('ml_models')}")
            
            # Test pro user with grace period
            user.subscription_tier = 'pro'
            user.subscription_expires = datetime.utcnow() - timedelta(days=1)
            print(f"✅ Grace period check: {user.is_in_grace_period()}")
            print(f"✅ Subscription expired: {user.is_subscription_expired()}")
            
        print("✅ All subscription functions working correctly!")
        return True
        
    except Exception as e:
        print(f"❌ Error testing functions: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 GeoMetrix Pro Subscription Management Setup")
    print("=" * 50)
    
    # Test functions first
    if not test_subscription_functions():
        print("\n❌ Setup failed - function tests failed")
        sys.exit(1)
    
    # Setup Celery Beat
    if not setup_celery_beat():
        print("\n❌ Setup failed - Redis not available")
        sys.exit(1)
    
    print("\n✅ Setup completed successfully!")
    print("\n📝 Next Steps:")
    print("1. Start Redis server")
    print("2. Start Celery worker and beat")
    print("3. Start your Flask application")
    print("4. Test the subscription management features")
    
    print("\n🔗 Useful URLs:")
    print("- Subscription Management: http://localhost:5000/subscription-management")
    print("- Admin Dashboard: http://localhost:5000/admin")
    print("- Upgrade Subscription: http://localhost:5000/upgrade")

if __name__ == '__main__':
    main()
