#!/usr/bin/env python3
"""
Deploy GeoMetrix Pro to Vercel (Free Hosting)
"""

import os
import json

def create_vercel_config():
    """Create Vercel configuration files"""
    
    # vercel.json configuration
    vercel_config = {
        "version": 2,
        "builds": [
            {
                "src": "app.py",
                "use": "@vercel/python"
            }
        ],
        "routes": [
            {
                "src": "/(.*)",
                "dest": "app.py"
            }
        ],
        "env": {
            "FLASK_ENV": "production",
            "SECRET_KEY": "your-super-secret-key-change-this",
            "DATABASE_URL": "sqlite:///production.db"
        }
    }
    
    with open('vercel.json', 'w') as f:
        json.dump(vercel_config, f, indent=2)
    
    print("✅ Created vercel.json")
    
    # requirements.txt for Vercel
    requirements = """Flask==2.3.3
Flask-SQLAlchemy==3.0.5
Flask-Login==0.6.3
Flask-WTF==1.1.1
Flask-Mail==0.9.1
Flask-CORS==4.0.0
Werkzeug==2.3.7
celery==5.3.4
redis==5.0.1
requests==2.31.0
pandas==2.1.1
numpy==1.24.3
scikit-learn==1.3.0
matplotlib==3.7.2
seaborn==0.12.2
plotly==5.17.0
cryptography==41.0.7
python-dotenv==1.0.0
gunicorn==21.2.0
"""
    
    with open('requirements.txt', 'w') as f:
        f.write(requirements)
    
    print("✅ Created requirements.txt")
    
    # .vercelignore file
    vercelignore = """__pycache__/
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv/
pip-log.txt
pip-delete-this-directory.txt
.tox/
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.log
.git
.mypy_cache
.pytest_cache
.hypothesis
.DS_Store
instance/
uploads/
logs/
*.db
*.sqlite
*.sqlite3
test_*.py
*_test.py
"""
    
    with open('.vercelignore', 'w') as f:
        f.write(vercelignore)
    
    print("✅ Created .vercelignore")

def create_env_example():
    """Create environment variables example"""
    
    env_example = """# Environment Variables for Production
# Copy this to .env and update with your values

# Flask Configuration
SECRET_KEY=your-super-secret-key-here
FLASK_ENV=production

# Database
DATABASE_URL=sqlite:///production.db

# Email Configuration (Gmail SMTP)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# Celery Configuration (Redis)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Flutterwave Configuration (Update after getting API keys)
FLUTTERWAVE_PUBLIC_KEY=FLWPUBK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
FLUTTERWAVE_SECRET_KEY=FLWSECK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
FLUTTERWAVE_ENCRYPTION_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Domain Configuration (Update with your domain)
DOMAIN_URL=https://yourdomain.com
"""
    
    with open('.env.example', 'w') as f:
        f.write(env_example)
    
    print("✅ Created .env.example")

def create_deployment_guide():
    """Create deployment guide"""
    
    guide = """# 🚀 Deploy GeoMetrix Pro to Vercel

## Step 1: Prepare Your Code

1. Make sure all files are committed to Git
2. Run the deployment script: `python deploy_to_vercel.py`
3. Review the generated files

## Step 2: Deploy to Vercel

### Option A: Vercel CLI (Recommended)
```bash
# Install Vercel CLI
npm install -g vercel

# Login to Vercel
vercel login

# Deploy
vercel

# Follow the prompts:
# - Link to existing project? No
# - Project name: geometrix-pro
# - Directory: ./
# - Override settings? No
```

### Option B: Vercel Dashboard
1. Go to https://vercel.com
2. Sign up/Login with GitHub
3. Click "New Project"
4. Import your GitHub repository
5. Configure build settings:
   - Framework Preset: Other
   - Build Command: (leave empty)
   - Output Directory: (leave empty)
6. Add environment variables
7. Click "Deploy"

## Step 3: Configure Environment Variables

In Vercel Dashboard:
1. Go to your project
2. Click "Settings" → "Environment Variables"
3. Add the following variables:

```
SECRET_KEY=your-super-secret-key-here
DATABASE_URL=sqlite:///production.db
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

## Step 4: Custom Domain (Optional)

1. In Vercel Dashboard, go to "Domains"
2. Add your custom domain
3. Update DNS settings as instructed
4. SSL certificate will be automatically provisioned

## Step 5: Test Your Deployment

1. Visit your Vercel URL
2. Test user registration
3. Test login/logout
4. Test pricing page
5. Test all functionality

## Step 6: Update Flutterwave Configuration

After your website is live:
1. Update redirect_url and webhook_url in app.py
2. Get Flutterwave API keys
3. Update Flutterwave configuration
4. Test payment processing

## Troubleshooting

### Common Issues:
1. **Build Fails**: Check requirements.txt
2. **Database Errors**: Ensure DATABASE_URL is set
3. **Email Not Working**: Check MAIL_USERNAME and MAIL_PASSWORD
4. **Static Files**: Ensure all static files are in the right directory

### Logs:
- Check Vercel function logs in dashboard
- Use `vercel logs` command for CLI deployment

## Next Steps:

1. ✅ Website is live
2. ✅ Test all functionality
3. ✅ Set up custom domain
4. ✅ Configure email notifications
5. ✅ Set up Flutterwave payments
6. ✅ Launch marketing campaign

## Support:
- Vercel Documentation: https://vercel.com/docs
- Vercel Support: https://vercel.com/support
"""
    
    with open('DEPLOYMENT_GUIDE.md', 'w') as f:
        f.write(guide)
    
    print("✅ Created DEPLOYMENT_GUIDE.md")

def main():
    """Main deployment preparation function"""
    print("🚀 Preparing GeoMetrix Pro for Vercel Deployment")
    print("=" * 60)
    
    try:
        create_vercel_config()
        create_env_example()
        create_deployment_guide()
        
        print("\n🎉 Deployment files created successfully!")
        print("\n📋 Next Steps:")
        print("1. Review the generated files")
        print("2. Update environment variables")
        print("3. Deploy to Vercel using the guide")
        print("4. Test your live website")
        print("5. Set up Flutterwave after launch")
        
        print("\n📁 Files Created:")
        print("✅ vercel.json - Vercel configuration")
        print("✅ requirements.txt - Python dependencies")
        print("✅ .vercelignore - Files to ignore")
        print("✅ .env.example - Environment variables template")
        print("✅ DEPLOYMENT_GUIDE.md - Step-by-step deployment guide")
        
    except Exception as e:
        print(f"❌ Error creating deployment files: {e}")

if __name__ == "__main__":
    main()
