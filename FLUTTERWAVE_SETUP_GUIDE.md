# Flutterwave Integration Setup Guide

## 🚀 Getting Started with Flutterwave

This guide will help you set up Flutterwave payment integration for your DANALYTICA application.

## 📋 Prerequisites

1. **Flutterwave Account**: Sign up at [https://dashboard.flutterwave.com](https://dashboard.flutterwave.com)
2. **Business Verification**: Complete your business verification process
3. **API Keys**: Get your public and secret keys from the dashboard

## 🔑 Step 1: Create Flutterwave Account

### 1.1 Sign Up
1. Go to [https://dashboard.flutterwave.com](https://dashboard.flutterwave.com)
2. Click "Sign Up" and create your account
3. Verify your email address

### 1.2 Business Verification
1. Complete your business profile
2. Upload required documents (business registration, ID, etc.)
3. Wait for verification approval (usually 24-48 hours)

### 1.3 Get API Keys
1. Go to Settings → API Keys
2. Copy your **Public Key** and **Secret Key**
3. Note: Use **Test Keys** for development, **Live Keys** for production

## ⚙️ Step 2: Configure Your Application

### 2.1 Update Configuration
Edit your `app.py` file and update the Flutterwave configuration:

```python
FLUTTERWAVE_CONFIG = {
    'public_key': 'FLWPUBK_TEST-your-actual-public-key-here',  # Replace with your public key
    'secret_key': 'FLWSECK_TEST-your-actual-secret-key-here',  # Replace with your secret key
    'encryption_key': 'your-encryption-key-here',  # Replace with your encryption key
    'base_url': 'https://api.flutterwave.com/v3',
    'redirect_url': 'https://yourdomain.com/payment/callback',  # Update with your domain
    'webhook_url': 'https://yourdomain.com/payment/webhook',    # Update with your domain
    'currency': 'USD',
    'country': 'TZ',
    'enabled': True
}
```

### 2.2 Install Required Dependencies
```bash
pip install requests cryptography
```

## 🔧 Step 3: Configure Webhooks

### 3.1 Set Up Webhook URL
1. Go to your Flutterwave Dashboard
2. Navigate to Settings → Webhooks
3. Add webhook URL: `https://yourdomain.com/payment/webhook`
4. Select events: `charge.completed`, `charge.failed`
5. Copy the **Secret Hash** for webhook verification

### 3.2 Update Webhook Configuration
Add the secret hash to your configuration:

```python
FLUTTERWAVE_CONFIG = {
    # ... other config ...
    'secret_hash': 'your-webhook-secret-hash-here',  # Add this
}
```

## 🌐 Step 4: Update URLs for Production

### 4.1 Update Redirect URLs
Replace `localhost:5000` with your actual domain:

```python
'redirect_url': 'https://yourdomain.com/payment/callback',
'webhook_url': 'https://yourdomain.com/payment/webhook',
```

### 4.2 Update Base URL in App Config
```python
app.config['BASE_URL'] = 'https://yourdomain.com'
```

## 🧪 Step 5: Testing

### 5.1 Test Mode
- Use test API keys for development
- Test payments won't charge real money
- Use test card numbers provided by Flutterwave

### 5.2 Test Card Numbers
```
Visa: 4187427415564246
Mastercard: 5438898014560229
Expiry: Any future date
CVV: Any 3 digits
```

### 5.3 Test Payment Flow
1. Start your application
2. Go to `/upgrade` page
3. Select "Pay Securely Online"
4. Choose currency and click "Pay Securely Online"
5. Use test card details
6. Verify payment processing

## 🚀 Step 6: Go Live

### 6.1 Switch to Live Mode
1. Replace test API keys with live keys
2. Update webhook URLs to production domain
3. Test with small amounts first

### 6.2 Production Checklist
- [ ] Live API keys configured
- [ ] Webhook URLs updated
- [ ] SSL certificate installed
- [ ] Domain verified
- [ ] Business verification completed
- [ ] Test payments successful

## 💳 Supported Payment Methods

Flutterwave supports:
- **Credit/Debit Cards**: Visa, Mastercard, American Express
- **Mobile Money**: M-Pesa, Tigo Pesa, Airtel Money
- **Bank Transfers**: Direct bank transfers
- **Digital Wallets**: Apple Pay, Google Pay
- **Cryptocurrency**: Bitcoin, Ethereum (in some regions)

## 🔒 Security Features

- **PCI DSS Compliant**: Secure card processing
- **3D Secure**: Additional authentication
- **Fraud Detection**: Built-in fraud prevention
- **Webhook Verification**: Secure webhook handling
- **Encryption**: All data encrypted in transit

## 📊 Payment Analytics

Access payment analytics in your Flutterwave dashboard:
- Transaction history
- Success rates
- Failed payments
- Revenue reports
- Customer insights

## 🆘 Troubleshooting

### Common Issues

1. **Payment Not Processing**
   - Check API keys are correct
   - Verify webhook URL is accessible
   - Check network connectivity

2. **Webhook Not Receiving**
   - Ensure webhook URL is publicly accessible
   - Check webhook secret hash
   - Verify SSL certificate

3. **Currency Issues**
   - Ensure currency is supported in your region
   - Check exchange rates
   - Verify amount format

### Support Resources
- [Flutterwave Documentation](https://developer.flutterwave.com)
- [Flutterwave Support](https://support.flutterwave.com)
- [API Reference](https://developer.flutterwave.com/reference)

## 📈 Best Practices

1. **Always verify payments** using webhooks
2. **Handle failed payments** gracefully
3. **Provide clear error messages** to users
4. **Test thoroughly** before going live
5. **Monitor payment success rates**
6. **Keep API keys secure**
7. **Use HTTPS** for all payment URLs

## 🔄 Integration Features

Your DANALYTICA now includes:

- ✅ **Secure Online Payments** via Flutterwave
- ✅ **Multiple Payment Methods** (cards, mobile money, bank transfer)
- ✅ **Automatic Subscription Management**
- ✅ **Webhook Handling** for real-time updates
- ✅ **Payment Verification** and fraud protection
- ✅ **Multi-currency Support**
- ✅ **Mobile-optimized** payment interface

## 🎯 Next Steps

1. Complete Flutterwave account setup
2. Update configuration with your API keys
3. Test payment flow thoroughly
4. Configure webhooks
5. Go live with production keys
6. Monitor payment analytics

Your payment system is now ready to accept payments from customers worldwide! 🌍
