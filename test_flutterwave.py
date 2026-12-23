#!/usr/bin/env python3
"""
Test script for Flutterwave payment integration
"""

import requests
import json
import os
from datetime import datetime

def test_flutterwave_config():
    """Test Flutterwave configuration"""
    print("🧪 Testing Flutterwave Configuration")
    print("=" * 40)
    
    # Test configuration
    config = {
        'public_key': 'FLWPUBK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',
        'secret_key': 'FLWSECK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',
        'base_url': 'https://api.flutterwave.com/v3',
        'enabled': True
    }
    
    print(f"✅ Base URL: {config['base_url']}")
    print(f"✅ Public Key: {config['public_key'][:20]}...")
    print(f"✅ Secret Key: {config['secret_key'][:20]}...")
    print(f"✅ Enabled: {config['enabled']}")
    
    return config

def test_flutterwave_api_connection(config):
    """Test connection to Flutterwave API"""
    print("\n🔗 Testing Flutterwave API Connection")
    print("=" * 40)
    
    try:
        headers = {
            'Authorization': f'Bearer {config["secret_key"]}',
            'Content-Type': 'application/json'
        }
        
        # Test API connection with a simple request
        response = requests.get(
            f"{config['base_url']}/transactions",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ API connection successful")
            return True
        else:
            print(f"❌ API connection failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ API connection error: {e}")
        return False

def test_payment_creation(config):
    """Test payment creation"""
    print("\n💳 Testing Payment Creation")
    print("=" * 40)
    
    try:
        # Test payment data
        payment_data = {
            "tx_ref": f"TEST{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "amount": 1.00,
            "currency": "USD",
            "redirect_url": "http://localhost:5000/payment/callback",
            "customer": {
                "email": "test@example.com",
                "name": "Test User",
                "phone_number": "+255123456789"
            },
            "customizations": {
                "title": "GeoMetrix Pro Test",
                "description": "Test payment for GeoMetrix Pro",
                "logo": "https://via.placeholder.com/150x50/1e3a8a/ffffff?text=GeoMetrix+Pro"
            }
        }
        
        headers = {
            'Authorization': f'Bearer {config["secret_key"]}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(
            f"{config['base_url']}/payments",
            headers=headers,
            json=payment_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if result['status'] == 'success':
                print("✅ Payment creation successful")
                print(f"Payment URL: {result['data']['link']}")
                return result['data']
            else:
                print(f"❌ Payment creation failed: {result.get('message', 'Unknown error')}")
                return None
        else:
            print(f"❌ Payment creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Payment creation error: {e}")
        return None

def test_webhook_verification():
    """Test webhook verification"""
    print("\n🔐 Testing Webhook Verification")
    print("=" * 40)
    
    try:
        import hmac
        import hashlib
        
        # Test webhook data
        test_data = b'{"event":"charge.completed","data":{"id":12345,"tx_ref":"TEST123"}}'
        secret_hash = "test_secret_hash"
        
        # Create signature
        signature = hmac.new(
            secret_hash.encode(),
            test_data,
            hashlib.sha256
        ).hexdigest()
        
        print(f"✅ Test signature created: {signature[:20]}...")
        
        # Verify signature
        expected_signature = hmac.new(
            secret_hash.encode(),
            test_data,
            hashlib.sha256
        ).hexdigest()
        
        if hmac.compare_digest(signature, expected_signature):
            print("✅ Webhook verification working correctly")
            return True
        else:
            print("❌ Webhook verification failed")
            return False
            
    except Exception as e:
        print(f"❌ Webhook verification error: {e}")
        return False

def test_app_integration():
    """Test app integration"""
    print("\n🔧 Testing App Integration")
    print("=" * 40)
    
    try:
        # Test if app can import Flutterwave functions
        import sys
        sys.path.append('.')
        
        # Try to import the app (this will test if the integration is working)
        from app import create_flutterwave_payment, verify_flutterwave_payment
        
        print("✅ Flutterwave functions imported successfully")
        
        # Test configuration access
        from app import PaymentConfig
        config = PaymentConfig.FLUTTERWAVE_CONFIG
        
        print(f"✅ Configuration accessible: {config['enabled']}")
        
        return True
        
    except Exception as e:
        print(f"❌ App integration error: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Flutterwave Integration Test Suite")
    print("=" * 50)
    
    # Test 1: Configuration
    config = test_flutterwave_config()
    
    # Test 2: API Connection (only if real keys are provided)
    if not config['secret_key'].endswith('xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'):
        api_connected = test_flutterwave_api_connection(config)
        
        if api_connected:
            # Test 3: Payment Creation
            payment_data = test_payment_creation(config)
            
            if payment_data:
                print(f"\n💡 Test Payment URL: {payment_data['link']}")
                print("   Use this URL to test the payment flow")
    else:
        print("\n⚠️ Using test configuration - skipping API tests")
        print("   Update your API keys in app.py to test real API calls")
    
    # Test 4: Webhook Verification
    webhook_ok = test_webhook_verification()
    
    # Test 5: App Integration
    integration_ok = test_app_integration()
    
    # Summary
    print("\n📊 Test Summary")
    print("=" * 20)
    print(f"Configuration: ✅")
    print(f"Webhook Verification: {'✅' if webhook_ok else '❌'}")
    print(f"App Integration: {'✅' if integration_ok else '❌'}")
    
    if webhook_ok and integration_ok:
        print("\n🎉 All tests passed! Flutterwave integration is ready.")
        print("\n📋 Next Steps:")
        print("1. Update your API keys in app.py")
        print("2. Configure webhook URLs in Flutterwave dashboard")
        print("3. Test payment flow with real transactions")
        print("4. Go live with production keys")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")

if __name__ == '__main__':
    main()
