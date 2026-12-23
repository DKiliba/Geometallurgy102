# Email Configuration Guide for Password Reset

## 🚨 Current Issue
Your password reset system is showing "Error sending email" because email configuration is not set up.

## 🔧 Quick Fix Options

### **Option 1: Use Manual Reset Links (Immediate Solution)**
The system will now show you the reset link directly when email isn't configured:

1. Go to forgot password page
2. Enter your email
3. You'll see a message with the reset link
4. Copy and paste the link in your browser
5. Set your new password

### **Option 2: Configure Email (Recommended)**

#### **For Gmail (Recommended)**
1. **Enable 2-Factor Authentication** on your Gmail account
2. **Generate App Password**:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate password for "Mail"
3. **Add to your environment**:
   ```bash
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USE_TLS=True
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=your-16-character-app-password
   ```

#### **For Other Email Providers**
```bash
# Outlook/Hotmail
MAIL_SERVER=smtp-mail.outlook.com
MAIL_PORT=587
MAIL_USE_TLS=True

# Yahoo
MAIL_SERVER=smtp.mail.yahoo.com
MAIL_PORT=587
MAIL_USE_TLS=True

# Custom SMTP
MAIL_SERVER=your-smtp-server.com
MAIL_PORT=587
MAIL_USE_TLS=True
```

## 🛠️ How to Set Environment Variables

### **Windows (Command Prompt)**
```cmd
set MAIL_SERVER=smtp.gmail.com
set MAIL_PORT=587
set MAIL_USE_TLS=True
set MAIL_USERNAME=your-email@gmail.com
set MAIL_PASSWORD=your-app-password
```

### **Windows (PowerShell)**
```powershell
$env:MAIL_SERVER="smtp.gmail.com"
$env:MAIL_PORT="587"
$env:MAIL_USE_TLS="True"
$env:MAIL_USERNAME="your-email@gmail.com"
$env:MAIL_PASSWORD="your-app-password"
```

### **Create .env file (Recommended)**
Create a `.env` file in your project root:
```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

## 🧪 Test Email Configuration

### **Test Script**
Create `test_email.py`:
```python
from app import app, mail
from flask_mail import Message

with app.app_context():
    try:
        msg = Message(
            'Test Email',
            sender=app.config['MAIL_USERNAME'],
            recipients=['your-email@gmail.com']
        )
        msg.body = 'This is a test email from DANALYTICA'
        mail.send(msg)
        print("✅ Email sent successfully!")
    except Exception as e:
        print(f"❌ Email failed: {e}")
```

Run: `python test_email.py`

## 🔍 Troubleshooting

### **Common Issues**

#### **1. "Authentication failed"**
- Check your email and password
- For Gmail, use App Password, not regular password
- Ensure 2FA is enabled

#### **2. "Connection refused"**
- Check MAIL_SERVER and MAIL_PORT
- Try different port (465 for SSL, 587 for TLS)

#### **3. "SMTPAuthenticationError"**
- Verify MAIL_USERNAME and MAIL_PASSWORD
- Check if account is locked or suspended

### **Debug Commands**
```python
# Check current email config
from app import app
print(f"Mail server: {app.config.get('MAIL_SERVER')}")
print(f"Mail username: {app.config.get('MAIL_USERNAME')}")
print(f"Mail password set: {bool(app.config.get('MAIL_PASSWORD'))}")
```

## 🚀 Quick Start (No Email Setup)

If you want to test password reset without email setup:

1. **Go to forgot password page**
2. **Enter your email**
3. **Look for the reset link in the flash message**
4. **Copy the link and open in browser**
5. **Set new password**

The system will work even without email configuration!

## 📞 Need Help?

If you're still having issues:

1. **Check the console output** - Look for error messages
2. **Test with manual links** - Use the fallback method
3. **Verify email credentials** - Double-check username/password
4. **Try different email provider** - Some providers have restrictions

Your password reset system will work with or without email configuration! 🎉









