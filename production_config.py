#!/usr/bin/env python3
"""
Production Configuration for DANALYTICA
"""

import os
from datetime import timedelta

class ProductionConfig:
    """Production configuration for DANALYTICA"""
    
    DOMAIN_NAME = os.environ.get('DOMAIN_NAME', 'localhost')
    SITE_URL = os.environ.get('SITE_URL', 'http://localhost:5000')
    
    SUPPORT_EMAIL = os.environ.get('SUPPORT_EMAIL', 'danfordkiliba@gmail.com')
    ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'danfordkiliba@gmail.com')
    BUSINESS_EMAIL = os.environ.get('BUSINESS_EMAIL', 'danfordkiliba@gmail.com')
    NO_REPLY_EMAIL = os.environ.get('NO_REPLY_EMAIL', 'noreply@danalytica.app')
    
    # SMTP Configuration (update with your email provider)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', 'danfordkiliba@gmail.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # ===========================================
    # SECURITY CONFIGURATION
    # ===========================================
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-production-secret-key')
    SESSION_COOKIE_SECURE = True  # HTTPS required
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # ===========================================
    # DATABASE CONFIGURATION
    # ===========================================
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///users.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # ===========================================
    # PRODUCTION SETTINGS
    # ===========================================
    FLASK_ENV = 'production'
    DEBUG = False
    TESTING = False
    
    # ===========================================
    # EXTERNAL SERVICES
    # ===========================================
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # ===========================================
    # PAYMENT CONFIGURATION
    # ===========================================
    FLUTTERWAVE_PUBLIC_KEY = os.environ.get('FLUTTERWAVE_PUBLIC_KEY')
    FLUTTERWAVE_SECRET_KEY = os.environ.get('FLUTTERWAVE_SECRET_KEY')
    
    # ===========================================
    # FILE UPLOAD CONFIGURATION
    # ===========================================
    MAX_CONTENT_LENGTH = 200 * 1024 * 1024  # 200MB (to support large file uploads)
    MAX_FORM_MEMORY_SIZE = 200 * 1024 * 1024  # 200MB
    UPLOAD_FOLDER = 'uploads'
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'txt', 'json'}

def get_production_config():
    """Get production configuration"""
    return ProductionConfig()

def create_production_env():
    """Create production .env file"""
    env_content = f"""# DANALYTICA - Production Configuration
# Support: danfordkiliba@gmail.com

DOMAIN_NAME=localhost
SITE_URL=http://localhost:5000

MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=danfordkiliba@gmail.com
MAIL_PASSWORD=your-email-app-password

SUPPORT_EMAIL=danfordkiliba@gmail.com
ADMIN_EMAIL=danfordkiliba@gmail.com
BUSINESS_EMAIL=danfordkiliba@gmail.com
NO_REPLY_EMAIL=danfordkiliba@gmail.com

# ===========================================
# SECURITY CONFIGURATION
# ===========================================
SECRET_KEY=your-super-secret-production-key
SESSION_COOKIE_SECURE=True

# ===========================================
# DATABASE CONFIGURATION
# ===========================================
DATABASE_URL=sqlite:///users.db

# ===========================================
# EXTERNAL SERVICES
# ===========================================
OPENAI_API_KEY=your-openai-api-key
REDIS_URL=redis://localhost:6379/0

# ===========================================
# PAYMENT CONFIGURATION
# ===========================================
FLUTTERWAVE_PUBLIC_KEY=your-flutterwave-public-key
FLUTTERWAVE_SECRET_KEY=your-flutterwave-secret-key

# ===========================================
# PRODUCTION SETTINGS
# ===========================================
FLASK_ENV=production
FLASK_DEBUG=False
"""
    
    with open('.env.production', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env.production file")
    return True

if __name__ == "__main__":
    create_production_env()
    print("Production configuration ready for DANALYTICA!")