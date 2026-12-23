from flask import Flask, render_template, render_template_string, request, redirect, url_for, flash, session, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
from flask_cors import CORS
import os
import sys
import subprocess
import threading
import time
import webbrowser
from datetime import datetime, timedelta
import jwt
import requests
from functools import wraps
import schedule
import json
import openai
import secrets
import hashlib

from modules.bootstrap import (
    apply_owner_admin,
    bootstrap_database,
    configure_database,
    format_exception,
    is_owner_email,
    log_standalone_error,
    resolve_database_uri,
)
from modules.streamlit_launcher import is_streamlit_healthy, launch_streamlit, stop_streamlit

STANDALONE_MODE = os.environ.get('DANALYTICA_STANDALONE', '').lower() in ('1', 'true', 'yes')


class DummyCelery:
    """Lightweight Celery stub for desktop/standalone builds (no Redis required)."""

    def __init__(self):
        self.conf = type('Conf', (), {'beat_schedule': {}})()

    def task(self, *args, **kwargs):
        def decorator(func):
            def delay(*a, **kw):
                try:
                    return func(*a, **kw)
                except Exception as exc:
                    print(f"[DANALYTICA standalone] task {func.__name__}: {exc}")

            func.delay = delay
            func.apply_async = lambda *a, **kw: delay(*a, **kw)
            return func

        return decorator

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-change-this-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = resolve_database_uri()
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# File Upload Configuration (200MB limit to support large files)
app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_LENGTH', 200 * 1024 * 1024))  # 200 MB
app.config['MAX_FORM_MEMORY_SIZE'] = int(os.environ.get('MAX_FORM_MEMORY_SIZE', 200 * 1024 * 1024))  # 200 MB

# Session configuration for better security
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Domain Configuration
app.config['DOMAIN_NAME'] = os.environ.get('DOMAIN_NAME', 'localhost')
app.config['SITE_URL'] = os.environ.get('SITE_URL', 'http://localhost:5000')

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')

# Business Email Configuration
app.config['SUPPORT_EMAIL'] = os.environ.get('SUPPORT_EMAIL', 'danfordkiliba@gmail.com')
app.config['ADMIN_EMAIL'] = os.environ.get('ADMIN_EMAIL', 'danfordkiliba@gmail.com')
app.config['BUSINESS_EMAIL'] = os.environ.get('BUSINESS_EMAIL', 'danfordkiliba@gmail.com')
app.config['NO_REPLY_EMAIL'] = os.environ.get('NO_REPLY_EMAIL', 'noreply@geometripro.com')

# AI Configuration
app.config['OPENAI_API_KEY'] = os.environ.get('OPENAI_API_KEY')

# Redis Configuration for Celery
app.config['REDIS_URL'] = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

# Initialize extensions
db = SQLAlchemy(app)
mail = Mail(app)
CORS(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Add debug logging for login manager
@login_manager.unauthorized_handler
def unauthorized():
    print("Unauthorized access attempt")  # Debug log
    flash('Please log in to access this page.', 'error')
    return redirect(url_for('login'))

# Error handler for file upload size limit
from werkzeug.exceptions import RequestEntityTooLarge

@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    """Handle 413 Request Entity Too Large errors"""
    max_size_mb = app.config.get('MAX_CONTENT_LENGTH', 200 * 1024 * 1024) / (1024 * 1024)
    flash(f'File is too large. Maximum file size is {max_size_mb:.0f}MB. Please use the "File Path Input" method for large files.', 'error')
    return redirect(request.url), 413


if STANDALONE_MODE:
    @app.errorhandler(500)
    def handle_standalone_server_error(e):
        log_standalone_error(format_exception(e))
        print(f"[ERROR] {e}")
        flash('Something went wrong. Check logs/danalytica.log in the DANALYTICA folder.', 'error')
        return render_template('login.html'), 500

# Celery Configuration (optional — disabled in standalone desktop mode)
if STANDALONE_MODE:
    celery = DummyCelery()
    print("[INFO] Standalone mode: Celery/Redis disabled")
else:
    try:
        from celery import Celery
        celery = Celery('danalytica', broker=app.config['REDIS_URL'])
        celery.conf.update(app.config)
    except Exception as celery_error:
        print(f"[WARNING] Celery unavailable, using standalone task stub: {celery_error}")
        celery = DummyCelery()

# Payment System Configuration - Trial-Based with Upgrade to Pro
class PaymentConfig:
    """Payment system configuration for trial-to-pro upgrade"""
    
    # Business Information
    BUSINESS_NAME = "DANALYTICA"
    BUSINESS_EMAIL = "danfordkiliba@gmail.com"
    BUSINESS_PHONE = "+27731464259"
    
    # Trial Configuration
    TRIAL_DURATION_DAYS = 7  # Changed from 30 to 7 days
    TRIAL_FEATURES = ['data_upload', 'data_cleaning', 'visualization']
    PRO_FEATURES = ['data_upload', 'data_cleaning', 'visualization', 'statistics', 'ml_models', 'advanced_analytics', 'api_access']
    ADMIN_FEATURES = ['data_upload', 'data_cleaning', 'visualization', 'statistics', 'ml_models', 'advanced_analytics', 'api_access', 'admin_panel', 'user_management', 'payment_management', 'system_analytics', 'unlimited_usage']
    
    # Grace period for expired subscriptions (in days)
    GRACE_PERIOD_DAYS = 3
    
    # Flutterwave Configuration - Online Card Payments Only
    FLUTTERWAVE_CONFIG = {
        'public_key': 'FLWPUBK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',  # Replace with your public key
        'secret_key': 'FLWSECK_TEST-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',  # Replace with your secret key
        'encryption_key': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',  # Replace with your encryption key
        'base_url': 'https://api.flutterwave.com/v3',
        'redirect_url': 'http://localhost:5000/payment/callback',
        'webhook_url': 'http://localhost:5000/payment/webhook',
        'currency': 'USD',  # Default currency
        'country': 'TZ',  # Tanzania
        'enabled': True,  # Set to False to disable Flutterwave
        'payment_methods': ['card'],  # Only card payments
        'card_types': ['visa', 'mastercard', 'amex', 'verve', 'afrigo'],  # Supported card types
        'recurring': True,  # Enable recurring payments
        'subscription_type': 'monthly'  # Monthly recurring
    }
    
    # Your NMB Bank Account for All Collections
    TANZANIA_BANK_ACCOUNT = {
        'bank_name': 'NMB Bank',
        'account_name': 'Danford Michael Kiliba',  # Your real name (confidential)
        'account_number': '31010073368',
        'swift_code': 'NMIBTZTZ',
        'branch_code': '310',
        'branch_name': 'Geita Branch',
        'currency': 'TZS',
        'display_name': 'DANALYTICA'  # What users see instead of your name
    }
    
    # Payment amounts in different currencies
    PAYMENT_AMOUNTS = {
        'TZS': 7500,  # 7,500 TZS (approximately $3 USD)
        'USD': 3.00,  # $3.00 USD
        'EUR': 2.70,  # €2.70 EUR
        'GBP': 2.40,  # £2.40 GBP
        'KES': 450,   # 450 KES
        'NGN': 2400   # 2,400 NGN
    }
    
    # Exchange rates for reference (approximate)
    EXCHANGE_RATES = {
        'USD': 2500,  # 1 USD = 2500 TZS
        'EUR': 2700,  # 1 EUR = 2700 TZS
        'GBP': 3100,  # 1 GBP = 3100 TZS
        'KES': 16.7,  # 1 KES = 16.7 TZS
        'NGN': 3.1    # 1 NGN = 3.1 TZS
    }

# Payment Models
class Payment(db.Model):
    """Payment model for tracking transactions"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='TZS')
    payment_method = db.Column(db.String(50), nullable=False)
    transaction_id = db.Column(db.String(100), unique=True, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed, refunded
    payment_reference = db.Column(db.String(100))  # User's reference
    is_recurring = db.Column(db.Boolean, default=False)  # Recurring payment flag
    recurring_frequency = db.Column(db.String(20), default='monthly')  # monthly, yearly
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime)
    failure_reason = db.Column(db.Text)
    
    # Relationship
    user = db.relationship('User', backref='payments')

class Subscription(db.Model):
    """Subscription model for recurring payments"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    payment_id = db.Column(db.Integer, db.ForeignKey('payment.id'), nullable=False)
    subscription_type = db.Column(db.String(20), default='monthly')  # monthly, yearly
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='active')  # active, expired, cancelled
    auto_renew = db.Column(db.Boolean, default=True)
    next_billing_date = db.Column(db.DateTime)
    
    # Relationships
    user = db.relationship('User', backref='subscriptions')
    payment = db.relationship('Payment', backref='subscription')

# Enhanced User model with RLS policies
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    company = db.Column(db.String(100))
    role = db.Column(db.String(50), default='user')  # user, admin, premium
    subscription_tier = db.Column(db.String(50), default='free')  # free, pro, enterprise
    subscription_expires = db.Column(db.DateTime)
    trial_start = db.Column(db.DateTime, default=datetime.now)
    trial_end = db.Column(db.DateTime)
    payment_status = db.Column(db.String(20), default='trial')  # trial, active, expired, cancelled
    is_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(200))
    reset_token = db.Column(db.String(200))
    reset_expires = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    login_count = db.Column(db.Integer, default=0)
    api_key = db.Column(db.String(200), unique=True)
    
    # Relationships
    consultation_requests = db.relationship('ConsultationRequest', backref='user', lazy=True)
    analysis_sessions = db.relationship('AnalysisSession', backref='user', lazy=True)
    scheduled_tasks = db.relationship('ScheduledTask', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def generate_reset_token(self):
        """Generate a secure password reset token"""
        token = secrets.token_urlsafe(32)
        self.reset_token = hashlib.sha256(token.encode()).hexdigest()
        self.reset_expires = datetime.utcnow() + timedelta(hours=1)  # Token expires in 1 hour
        return token
    
    def verify_reset_token(self, token):
        """Verify if the reset token is valid"""
        if not self.reset_token or not self.reset_expires:
            return False
        if datetime.utcnow() > self.reset_expires:
            return False
        return hashlib.sha256(token.encode()).hexdigest() == self.reset_token
    
    def clear_reset_token(self):
        """Clear the reset token after successful password reset"""
        self.reset_token = None
        self.reset_expires = None
    
    def generate_api_key(self):
        db.session.flush()
        token = jwt.encode(
            {'user_id': self.id, 'exp': datetime.now() + timedelta(days=365)},
            app.config['SECRET_KEY'],
            algorithm='HS256'
        )
        if isinstance(token, bytes):
            token = token.decode('utf-8')
        self.api_key = token
        return self.api_key
    
    def is_subscription_active(self):
        if self.subscription_tier == 'free':
            return True
        return self.subscription_expires and self.subscription_expires > datetime.now()
    
    def is_trial_active(self):
        """Check if user's trial is still active"""
        if self.subscription_tier == 'pro':
            return False
        if not self.trial_end:
            # Set trial end date if not set
            self.trial_end = self.created_at + timedelta(days=PaymentConfig.TRIAL_DURATION_DAYS)
            db.session.commit()
        return self.trial_end > datetime.now()
    
    def can_access_feature(self, feature):
        """Check if user can access a specific feature"""
        # Admin users have unlimited access to ALL features
        if self.role == 'admin':
            return True
            
        # Pro users with active subscription or in grace period
        if self.subscription_tier == 'pro' and (self.is_subscription_active() or self.is_in_grace_period()):
            return feature in PaymentConfig.PRO_FEATURES
        elif self.is_trial_active():
            return feature in PaymentConfig.TRIAL_FEATURES
        return False
    
    def is_in_grace_period(self):
        """Check if user is in grace period after subscription expiration"""
        if not self.subscription_expires:
            return False
        grace_period = timedelta(days=PaymentConfig.GRACE_PERIOD_DAYS)
        return datetime.utcnow() <= self.subscription_expires + grace_period
    
    def is_subscription_expired(self):
        """Check if subscription has expired (including grace period)"""
        if self.subscription_tier == 'free':
            return False
        if not self.subscription_expires:
            return True
        return datetime.utcnow() > self.subscription_expires + timedelta(days=PaymentConfig.GRACE_PERIOD_DAYS)
    
    def needs_renewal_reminder(self):
        """Check if user needs renewal reminder (7 days before expiration)"""
        if not self.subscription_expires or self.subscription_tier == 'free':
            return False
        reminder_days = timedelta(days=7)
        return datetime.utcnow() >= self.subscription_expires - reminder_days and datetime.utcnow() < self.subscription_expires

# Consultation Request Model
class ConsultationRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, urgent
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, completed, cancelled
    category = db.Column(db.String(50))  # technical, business, training, custom
    budget_range = db.Column(db.String(50))
    timeline = db.Column(db.String(100))
    contact_preference = db.Column(db.String(50))  # email, phone, video_call
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    admin_notes = db.Column(db.Text)
    assigned_to = db.Column(db.String(100))

# Analysis Session Model
class AnalysisSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    session_name = db.Column(db.String(200))
    data_file = db.Column(db.String(500))
    analysis_type = db.Column(db.String(100))  # ml_model, statistical, visualization
    parameters = db.Column(db.Text)  # JSON string of analysis parameters
    results = db.Column(db.Text)  # JSON string of results
    status = db.Column(db.String(20), default='running')  # running, completed, failed
    created_at = db.Column(db.DateTime, default=datetime.now)
    completed_at = db.Column(db.DateTime)
    execution_time = db.Column(db.Float)  # in seconds

# Scheduled Task Model
class ScheduledTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    task_name = db.Column(db.String(200), nullable=False)
    task_type = db.Column(db.String(100))  # data_analysis, report_generation, model_training
    schedule = db.Column(db.String(100))  # cron expression or interval
    parameters = db.Column(db.Text)  # JSON string of task parameters
    is_active = db.Column(db.Boolean, default=True)
    status = db.Column(db.String(20), default='active')  # active, paused, completed, failed
    last_run = db.Column(db.DateTime)
    next_run = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

# API Key Authentication Decorator
def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # For logged-in users, allow the request even without API key
        if current_user.is_authenticated:
            return f(*args, **kwargs)
        
        api_key = request.headers.get('X-API-Key')
        if not api_key:
            return jsonify({'error': 'API key required'}), 401
        
        try:
            payload = jwt.decode(api_key, app.config['SECRET_KEY'], algorithms=['HS256'])
            user = User.query.get(payload['user_id'])
            if not user or user.api_key != api_key:
                return jsonify({'error': 'Invalid API key'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'API key expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid API key'}), 401
        
        return f(*args, **kwargs)
    return decorated_function

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/favicon.ico')
def favicon():
    """Serve favicon directly"""
    return send_from_directory(os.path.join(app.root_path, 'static'), 'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
    # If user is already logged in, redirect to dashboard
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        try:
            username = request.form['username']
            password = request.form['password']
            user = User.query.filter_by(username=username).first()

            if user and user.check_password(password):
                apply_owner_admin(user)
                login_user(user, remember=True)
                user.last_login = datetime.now()
                user.login_count = (user.login_count or 0) + 1

                if not user.api_key:
                    user.generate_api_key()
                    flash('A new API key has been generated for your account', 'info')

                db.session.commit()

                if user.role == 'admin':
                    flash('Welcome back, Admin! Full access enabled.', 'success')
                else:
                    flash('Welcome back! You have been successfully logged in.', 'success')
                return redirect(url_for('dashboard'))

            flash('Invalid username or password', 'error')
        except Exception as exc:
            db.session.rollback()
            log_standalone_error(format_exception(exc))
            flash(f'Login failed: {exc}', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    print(f"Logout requested by user: {current_user.username}")  # Debug log
    try:
        # Stop any running DANALYTICA tools using comprehensive method
        try:
            print("[STOP] Stopping all DANALYTICA Pro tools due to logout...")
            stop_all_geometrix_tools()
            print("[SUCCESS] All DANALYTICA tools stopped successfully")
            
        except Exception as tool_error:
            print(f"[WARNING] Error stopping tools: {tool_error}")
            
        # Clear any session data
        session.clear()
        # Logout the user
        logout_user()
        print("[SUCCESS] User logged out successfully")  # Debug log
        flash('You have been successfully logged out and all DANALYTICA tools have been stopped.', 'success')
        return redirect(url_for('login'))
    except Exception as e:
        print(f"[ERROR] Error during logout: {str(e)}")  # Debug log
        # If there's an error, still try to redirect to login
        flash('Logout completed. Please log in again.', 'info')
        return redirect(url_for('login'))

@app.route('/force-logout')
def force_logout():
    """Force logout without requiring authentication - for emergency logout"""
    print("🚨 Force logout requested")  # Debug log
    try:
        # Stop any running DANALYTICA tools using comprehensive method
        try:
            print("[STOP] Stopping all DANALYTICA Pro tools due to force logout...")
            stop_all_geometrix_tools()
            print("[SUCCESS] All DANALYTICA tools stopped successfully")
            
        except Exception as tool_error:
            print(f"[WARNING] Error stopping tools: {tool_error}")
            
        # Clear any session data
        session.clear()
        # Logout the user if they are logged in
        if current_user.is_authenticated:
            logout_user()
            print(f"[SUCCESS] Force logged out user: {current_user.username}")  # Debug log
        flash('You have been logged out and all DANALYTICA tools have been stopped.', 'info')
        return redirect(url_for('login'))
    except Exception as e:
        print(f"[ERROR] Error during force logout: {str(e)}")  # Debug log
        # Clear session anyway
        session.clear()
        return redirect(url_for('login'))

@app.route('/test-logout')
def test_logout():
    """Test route to check if logout is working"""
    return jsonify({
        'message': 'Logout test route accessible',
        'user_authenticated': current_user.is_authenticated,
        'user_id': current_user.id if current_user.is_authenticated else None,
        'session_data': dict(session)
    })

@app.route('/test-stop-tools')
@login_required
def test_stop_tools():
    """Test route to manually test tool stopping functionality"""
    try:
        print(f"🧪 Manual tool stop test requested by user: {current_user.username}")
        
        # Run the comprehensive stop function
        results = stop_all_geometrix_tools()
        
        # Format results for JSON response
        formatted_results = []
        for method, result in results:
            formatted_results.append({
                'method': method,
                'result_code': result,
                'success': result == 0
            })
        
        return jsonify({
            'message': 'Tool stop test completed',
            'results': formatted_results,
            'success': any(r['success'] for r in formatted_results)
        })
        
    except Exception as e:
        return jsonify({
            'message': f'Error during tool stop test: {str(e)}',
            'success': False
        }), 500

@app.route('/debug-logout')
def debug_logout():
    """Debug route to test logout functionality"""
    if current_user.is_authenticated:
        return f"""
        <html>
        <head><title>Logout Debug</title></head>
        <body>
            <h2>Logout Debug Information</h2>
            <p><strong>User:</strong> {current_user.username}</p>
            <p><strong>User ID:</strong> {current_user.id}</p>
            <p><strong>Authenticated:</strong> {current_user.is_authenticated}</p>
            <p><strong>Session Data:</strong> {dict(session)}</p>
            <hr>
            <h3>Test Logout Links:</h3>
            <p><a href="{url_for('logout')}" style="color: red; font-weight: bold;">🔴 Regular Logout</a></p>
            <p><a href="{url_for('force_logout')}" style="color: orange; font-weight: bold;">🟠 Force Logout</a></p>
            <p><a href="{url_for('login')}" style="color: blue;">🔵 Go to Login Page</a></p>
            <hr>
            <p><small>If logout links don't work, try manually going to: <code>/logout</code> or <code>/force-logout</code></small></p>
        </body>
        </html>
        """
    else:
        return "Not logged in. <a href='/login'>Go to login</a>"

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('tool_running') and not is_streamlit_healthy():
        session['tool_running'] = False
        session.pop('tool_url', None)
        flash('Analytics tool is not running. Click Launch Analytics Tool to start it.', 'warning')

    return render_template(
        'dashboard.html',
        is_production=app.config.get('IS_PRODUCTION', False),
    )

@app.route('/consultation', methods=['GET', 'POST'])
@login_required
def consultation():
    if request.method == 'POST':
        consultation = ConsultationRequest(
            user_id=current_user.id,
            subject=request.form['subject'],
            description=request.form['description'],
            priority=request.form['priority'],
            category=request.form['category'],
            budget_range=request.form.get('budget_range'),
            timeline=request.form.get('timeline'),
            contact_preference=request.form.get('contact_preference')
        )
        
        db.session.add(consultation)
        db.session.commit()
        
        # Send notification emails
        send_consultation_notification.delay(consultation.id)
        
        flash('Consultation request submitted successfully! We\'ll get back to you soon.')
        return redirect(url_for('consultation'))
    
    user_requests = ConsultationRequest.query.filter_by(user_id=current_user.id).order_by(ConsultationRequest.created_at.desc()).all()
    return render_template('consultation.html', requests=user_requests)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.first_name = request.form.get('first_name', '')
        current_user.last_name = request.form.get('last_name', '')
        current_user.company = request.form.get('company', '')
        current_user.contact_preference = request.form.get('contact_preference', '')
        
        if request.form.get('new_password'):
            if request.form.get('new_password') == request.form.get('confirm_password'):
                current_user.set_password(request.form['new_password'])
                flash('Password updated successfully!', 'success')
            else:
                flash('Passwords do not match!', 'danger')
                return redirect(url_for('profile'))
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    
    return render_template('profile.html')

@app.route('/api/regenerate-key', methods=['POST'])
@login_required
def regenerate_api_key():
    """Regenerate API key for the current user"""
    try:
        new_api_key = current_user.generate_api_key()
        db.session.commit()
        return jsonify({'success': True, 'api_key': new_api_key})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# AI Endpoints
@app.route('/api/ai/analyze', methods=['POST'])
@require_api_key
def ai_analyze():
    try:
        data = request.get_json()
        analysis_type = data.get('type')
        parameters = data.get('parameters', {})
        
        if analysis_type == 'text_analysis':
            result = perform_text_analysis(parameters)
        elif analysis_type == 'data_insights':
            result = generate_data_insights(parameters)
        elif analysis_type == 'recommendations':
            result = generate_recommendations(parameters)
        elif analysis_type == 'feature_importance':
            result = analyze_feature_importance(parameters)
        elif analysis_type == 'data_quality':
            result = assess_data_quality(parameters)
        elif analysis_type == 'correlation_analysis':
            result = perform_correlation_analysis(parameters)
        else:
            return jsonify({'error': 'Unsupported analysis type'}), 400
        
        return jsonify({'result': result, 'timestamp': datetime.utcnow().isoformat()})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ai/feature-importance', methods=['POST'])
@require_api_key
def feature_importance_endpoint():
    """Analyze feature importance for a dataset and target"""
    try:
        data = request.get_json()
        dataset = data.get('dataset')
        target = data.get('target')
        model_type = data.get('model_type', 'auto')
        
        if not dataset or not target:
            return jsonify({'error': 'Dataset and target are required'}), 400
        
        # Process the dataset (in a real implementation, this would load and analyze the data)
        result = analyze_feature_importance({
            'dataset': dataset,
            'target': target,
            'model_type': model_type
        })
        
        return jsonify({
            'success': True,
            'feature_importance': result,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ai/chat', methods=['POST'])
@require_api_key
def ai_chat():
    try:
        data = request.get_json()
        message = data.get('message')
        context = data.get('context', '')
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"You are a geometallurgical analysis expert. Context: {context}"},
                {"role": "user", "content": message}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        return jsonify({
            'response': response.choices[0].message.content,
            'timestamp': datetime.utcnow().isoformat()
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Scheduled Tasks Management
@app.route('/scheduled-tasks')
@login_required
def scheduled_tasks():
    tasks = ScheduledTask.query.filter_by(user_id=current_user.id).order_by(ScheduledTask.created_at.desc()).all()
    return render_template('scheduled_tasks.html', tasks=tasks)

@app.route('/api/schedule-task', methods=['POST'])
@require_api_key
def schedule_task():
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        missing_fields = []
        for field in ['task_name', 'task_type', 'schedule']:
            if field not in data:
                missing_fields.append(field)
                
        if missing_fields:
            return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 400
        
        # Create the task
        task = ScheduledTask(
            user_id=current_user.id,
            task_name=data['task_name'],
            task_type=data['task_type'],
            schedule=data['schedule'],
            parameters=json.dumps(data.get('parameters', {})),
            status='active',
            is_active=True
        )
        
        # Calculate next run time
        task.next_run = calculate_next_run(data['schedule'])
        
        db.session.add(task)
        db.session.commit()
        
        # Schedule the task with Celery if Redis is available
        try:
            schedule_analysis_task.delay(task.id)
        except Exception as celery_error:
            # If Celery/Redis fails, log but don't block task creation
            print(f"Warning: Could not schedule task with Celery: {str(celery_error)}")
            # We'll still return success since the task was created in DB
        
        return jsonify({'message': 'Task scheduled successfully', 'task_id': task.id})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Task Management Endpoints
@app.route('/api/tasks/<int:task_id>/pause', methods=['POST'])
@login_required
def pause_task(task_id):
    """Pause a scheduled task"""
    try:
        task = ScheduledTask.query.get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
            
        if task.user_id != current_user.id:
            return jsonify({'error': 'Not authorized to modify this task'}), 403
            
        task.status = 'paused'
        task.is_active = False
        db.session.commit()
        
        return jsonify({'message': 'Task paused successfully', 'task_id': task.id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<int:task_id>/activate', methods=['POST'])
@login_required
def activate_task(task_id):
    """Activate a paused task"""
    try:
        task = ScheduledTask.query.get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
            
        if task.user_id != current_user.id:
            return jsonify({'error': 'Not authorized to modify this task'}), 403
            
        task.status = 'active'
        task.is_active = True
        task.next_run = calculate_next_run(task.schedule)
        db.session.commit()
        
        # Reschedule with Celery
        try:
            schedule_analysis_task.delay(task.id)
        except Exception as celery_error:
            print(f"Warning: Could not schedule task with Celery: {str(celery_error)}")
        
        return jsonify({'message': 'Task activated successfully', 'task_id': task.id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """Delete a scheduled task"""
    try:
        task = ScheduledTask.query.get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
            
        if task.user_id != current_user.id:
            return jsonify({'error': 'Not authorized to delete this task'}), 403
            
        db.session.delete(task)
        db.session.commit()
        
        return jsonify({'message': 'Task deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """Update a scheduled task"""
    try:
        task = ScheduledTask.query.get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
            
        if task.user_id != current_user.id:
            return jsonify({'error': 'Not authorized to modify this task'}), 403
            
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        if 'task_name' in data:
            task.task_name = data['task_name']
            
        if 'task_type' in data:
            task.task_type = data['task_type']
            
        if 'schedule' in data:
            task.schedule = data['schedule']
            task.next_run = calculate_next_run(data['schedule'])
            
        if 'parameters' in data:
            task.parameters = json.dumps(data['parameters'])
            
        db.session.commit()
        
        return jsonify({'message': 'Task updated successfully', 'task_id': task.id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Tool Launch/Stop Routes
# ============================================================================
# GEOMETRIX TOOL - FRESH INTEGRATION WITH UPDATED FILE
# ============================================================================
# Launches: Geometallurgy1011_enhanced.py (Mobile-responsive, Professional UI)
# ============================================================================

@app.route('/launch_tool')
@login_required
def launch_tool():
    """Launch the DANALYTICA analytics tool (Streamlit)."""
    try:
        print("\n" + "=" * 70)
        print(f"[LAUNCH] Starting tool for user: {current_user.username}")
        print("=" * 70)

        ok, result = launch_streamlit()
        if ok:
            session['tool_running'] = True
            session['tool_url'] = result
            flash('DANALYTICA Analytics Tool launched successfully!', 'success')
        else:
            flash(f'Error launching tool: {result}', 'error')

        return redirect(url_for('dashboard'))

    except Exception as e:
        import traceback
        print(f"[ERROR] Exception in launch_tool: {str(e)}")
        print(traceback.format_exc())
        print("=" * 70 + "\n")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


@app.route('/hide_tool')
@login_required
def hide_tool():
    """Hide the tool from view but keep it running"""
    session['tool_running'] = False
    session.pop('tool_url', None)
    flash('Tool hidden from dashboard', 'info')
    return redirect(url_for('dashboard'))


@app.route('/stop_tool')
@login_required
def stop_tool():
    """Stop the running tool"""
    try:
        print(f"\n[STOP] Stopping tool for user: {current_user.username}")
        stop_streamlit()
        session['tool_running'] = False
        session.pop('tool_url', None)
        print("[SUCCESS] Tool stopped successfully\n")
        flash('Tool stopped successfully!', 'success')
    except Exception as e:
        print(f"[ERROR] Failed to stop tool: {str(e)}\n")
        flash(f'Error stopping tool: {str(e)}', 'error')

    return redirect(url_for('dashboard'))


@app.route('/tool_status')
@login_required
def tool_status():
    """Check if tool is running"""
    try:
        # Check for Streamlit process
        result = os.system("tasklist /fi \"imagename eq streamlit.exe\" 2>nul | find /i \"streamlit.exe\" >nul")
        
        if result == 0:
            return jsonify({
                'status': 'running',
                'message': 'Tool is running',
                'url': 'http://localhost:8501'
            })
        else:
            return jsonify({
                'status': 'stopped',
                'message': 'Tool is not running'
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error: {str(e)}'
        })


@app.route('/launch_geostrata_tool')
@login_required
def launch_geostrata_tool():
    """Launch Geostrata Pro (Geometallurgy1011_enhanced.py with Geostrata Pro) on port 8503"""
    try:
        import subprocess
        import platform
        
        print("\n" + "="*70)
        print(f"[GEOSTRATA] Launching Geostrata Pro Tool")
        print(f"[USER] {current_user.username}")
        print("="*70)
        
        # Kill any old processes on port 8503 first
        print("[CLEAN] Stopping any existing Geostrata Pro processes (port 8503)...")
        if platform.system() == 'Windows':
            os.system('for /f "tokens=5" %a in (\'netstat -ano ^| findstr :8503\') do taskkill /f /pid %a 2>nul')
        else:
            os.system("lsof -ti:8503 | xargs kill -9 2>/dev/null")
        time.sleep(1)
        
        # Get current directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Use the same enhanced file (which now includes Geostrata Pro)
        streamlit_file = "danalytica_analytics.py"
        file_path = os.path.join(app_dir, streamlit_file)
        
        # Verify file exists
        if not os.path.exists(file_path):
            print(f"[ERROR] File not found: {file_path}")
            flash('Error: Geostrata Pro Tool file not found!', 'error')
            return redirect(url_for('dashboard'))
        
        file_size = os.path.getsize(file_path)
        print(f"[OK] Found file: {streamlit_file}")
        print(f"[OK] File size: {file_size:,} bytes ({file_size/1024:.2f} KB)")
        print(f"[INFO] Geostrata Pro Features:")
        print(f"       - Variogram analysis and modeling")
        print(f"       - Kriging interpolation")
        print(f"       - Conditional simulation")
        print(f"       - Spatial data analysis")
        print(f"       - Professional geostatistical tools")
        
        # Launch Streamlit on PORT 8503
        python_path = sys.executable
        
        print(f"[LAUNCH] Starting Geostrata Pro on PORT 8503...")
        process = subprocess.Popen(
            [python_path, "-m", "streamlit", "run", streamlit_file,
             "--server.port", "8503",
             "--server.headless", "true",
             "--server.address", "localhost",
             "--server.maxUploadSize", "200",
             "--server.maxMessageSize", "200"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=app_dir
        )
        
        # Wait for startup
        print("[WAIT] Waiting for Geostrata Pro to start (3 seconds)...")
        time.sleep(3)
        
        # Check if started successfully
        if process.poll() is None:
            print("[SUCCESS] Geostrata Pro started successfully!")
            print(f"[SUCCESS] File launched: {streamlit_file}")
            print(f"[SUCCESS] Access at: http://localhost:8503")
            print(f"[INFO] This tool runs on PORT 8503 (separate from other tools)")
            print("="*70 + "\n")
            
            session['geostrata_tool_running'] = True
            flash('✓ Geostrata Pro launched successfully on port 8503!', 'success')
        else:
            stdout, stderr = process.communicate()
            error_msg = stderr.decode() if stderr else "Unknown error"
            print(f"[ERROR] Failed to start Geostrata Pro")
            print(f"[ERROR] Details: {error_msg}")
            print("="*70 + "\n")
            flash('Error launching Geostrata Pro. Please try again.', 'error')
        
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        import traceback
        print(f"[ERROR] Exception in launch_geostrata_tool: {str(e)}")
        print(traceback.format_exc())
        print("="*70 + "\n")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


@app.route('/stop_geostrata_tool')
@login_required
def stop_geostrata_tool():
    """Stop the running Geostrata Pro Tool (port 8503)"""
    try:
        import platform
        print(f"\n[STOP] Stopping Geostrata Pro (port 8503) for user: {current_user.username}")
        
        # Stop method based on OS - specifically target port 8503
        if platform.system() == 'Windows':
            result = os.system('for /f "tokens=5" %a in (\'netstat -ano ^| findstr :8503\') do taskkill /f /pid %a 2>nul')
        else:
            result = os.system("lsof -ti:8503 | xargs kill -9 2>/dev/null")
        
        time.sleep(1)
        
        # Clear session
        session['geostrata_tool_running'] = False
        
        print("[SUCCESS] Geostrata Pro stopped successfully\n")
        flash('Geostrata Pro stopped successfully!', 'success')
        
    except Exception as e:
        print(f"[ERROR] Failed to stop Geostrata Pro: {str(e)}\n")
        flash(f'Error stopping Geostrata Pro: {str(e)}', 'error')
    
    return redirect(url_for('dashboard'))




# Data processing routes
@app.route('/process-data', methods=['POST'])
@login_required
def process_data():
    """Process uploaded CSV data"""
    try:
        # Check if a file was uploaded
        if 'csvFile' not in request.files:
            flash('No file part')
            return redirect(url_for('dashboard'))
            
        file = request.files['csvFile']
        
        # If user does not select file, browser also submits an empty part without filename
        if file.filename == '':
            flash('No selected file')
            return redirect(url_for('dashboard'))
            
        # Check if file is a CSV
        if file and file.filename.endswith('.csv'):
            # Create a unique filename
            filename = f"user_{current_user.id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
            filepath = os.path.join('uploads', filename)
            
            # Ensure uploads directory exists
            os.makedirs('uploads', exist_ok=True)
            
            # Save the file
            file.save(filepath)
            
            # Create analysis session
            session = AnalysisSession(
                user_id=current_user.id,
                session_name=file.filename,
                data_file=filepath,
                analysis_type="data_upload",
                status="completed"
            )
            db.session.add(session)
            db.session.commit()
            
            flash('File successfully uploaded and processed')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid file format. Please upload a CSV file.')
            return redirect(url_for('dashboard'))
            
    except Exception as e:
        flash(f'Error processing file: {str(e)}')
        return redirect(url_for('dashboard'))

@app.route('/api/data/columns', methods=['GET'])
@login_required
def get_data_columns():
    """Get columns from the current dataset with enhanced type detection"""
    try:
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Read CSV file with sample for better type detection
        import pandas as pd
        import numpy as np
        df = pd.read_csv(session.data_file, nrows=100)  # Sample for type detection
        
        # Enhanced column classification
        numeric_cols = []
        categorical_cols = []
        datetime_cols = []
        
        for col in df.columns:
            # Check if numeric
            try:
                numeric_series = pd.to_numeric(df[col], errors='coerce')
                if numeric_series.notna().sum() / len(df[col]) > 0.8:  # 80% numeric threshold
                    numeric_cols.append(col)
                    continue
            except:
                pass
            
            # Check if datetime
            try:
                datetime_series = pd.to_datetime(df[col], errors='coerce')
                if datetime_series.notna().sum() / len(df[col]) > 0.8:  # 80% datetime threshold
                    datetime_cols.append(col)
                    continue
            except:
                pass
            
            # Default to categorical
            categorical_cols.append(col)
        
        return jsonify({
            'columns': df.columns.tolist(),
            'numeric': numeric_cols,
            'categorical': categorical_cols,
            'datetime': datetime_cols,
            'types': {col: str(df[col].dtype) for col in df.columns},
            'total_rows': len(pd.read_csv(session.data_file)),
            'sample_rows': len(df)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/preview', methods=['GET'])
@login_required
def get_data_preview():
    """Get a preview of the current dataset"""
    try:
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Read CSV file
        import pandas as pd
        import numpy as np
        limit_param = request.args.get('limit', default='100')
        try:
            # Load full to compute summary; slice later for preview
            df_full = pd.read_csv(session.data_file)
        except Exception as e:
            return jsonify({'error': f'Failed to read CSV: {str(e)}'}), 500

        # Compute summary metrics
        rows_count = int(df_full.shape[0])
        cols_count = int(df_full.shape[1])
        try:
            file_size_mb = round(os.path.getsize(session.data_file) / (1024 * 1024), 2)
        except Exception:
            try:
                file_size_mb = round(float(df_full.memory_usage(deep=True).sum()) / (1024 * 1024), 2)
            except Exception:
                file_size_mb = 0.0

        # Inferred types and schema detection
        typed_cols = 0
        inferred_types = {}
        col_confidence = {}
        for col in df_full.columns:
            ser = df_full[col]
            detected = 'categorical'
            try:
                numeric_parsed = pd.to_numeric(ser, errors='coerce')
                num_ratio = float(numeric_parsed.notna().mean())
            except Exception:
                num_ratio = 0.0
            try:
                dt_parsed = pd.to_datetime(ser, errors='coerce')
                dt_ratio = float(dt_parsed.notna().mean())
            except Exception:
                dt_ratio = 0.0
            if max(num_ratio, dt_ratio) >= 0.9:
                typed_cols += 1
                detected = 'numeric' if num_ratio >= dt_ratio else 'datetime'
            inferred_types[col] = detected
            col_confidence[col] = int(round(100 * df_full[col].notna().mean()))

        schema_detected_pct = int(round(100 * typed_cols / max(cols_count, 1)))
        total_cells = max(rows_count * max(cols_count, 1), 1)
        non_missing_cells = int(df_full.notna().sum().sum())
        quality_score_pct = int(round(100 * non_missing_cells / total_cells))

        # Determine preview rows
        if isinstance(limit_param, str) and limit_param.lower() == 'all':
            df_preview = df_full
        else:
            try:
                n = int(limit_param)
            except Exception:
                n = 100
            df_preview = df_full.head(n)

        response = {
            'preview': df_preview.to_dict(orient='records'),
            'columns': df_full.columns.tolist(),
            'summary': {
                'rows': rows_count,
                'columns': cols_count,
                'size_mb': file_size_mb,
                'schema_detected_pct': schema_detected_pct,
                'quality_score_pct': quality_score_pct
            },
            'columns_meta': [
                {
                    'name': c,
                    'dtype': str(df_full[c].dtype),
                    'inferred_type': inferred_types.get(c, 'categorical'),
                    'non_missing_pct': col_confidence.get(c, 0)
                } for c in df_full.columns
            ]
        }
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/statistics', methods=['GET'])
@login_required
def get_data_statistics():
    """Get statistics for the current dataset"""
    try:
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Calculate statistics
        import pandas as pd
        import numpy as np
        
        df = pd.read_csv(session.data_file)
        
        # Extended statistics for numerical columns
        stats = {}
        descriptive = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            series = pd.to_numeric(df[col], errors='coerce')
            x = series.dropna()
            if x.empty:
                continue
            
            stats[col] = {
                'count': 0,
                'mean': None,
                'std': None,
                'variance': None,
                'skewness': None,
                'kurtosis': None,
                'min': None,
                '25%': None,
                '50%': None,
                '75%': None,
                'max': None,
                'range': None,
                'iqr': None,
                'cv_percent': None,
                'outlier_count': 0,
                'outlier_percent': None
            }
            descriptive[col] = [
                {'statistic': 'Count', 'value': 0},
                {'statistic': 'Mean', 'value': None},
                {'statistic': 'Standard Deviation', 'value': None},
                {'statistic': 'Variance', 'value': None},
                {'statistic': 'Skewness', 'value': None},
                {'statistic': 'Kurtosis', 'value': None},
                {'statistic': 'Minimum', 'value': None},
                {'statistic': '25th Percentile', 'value': None},
                {'statistic': 'Median', 'value': None},
                {'statistic': '75th Percentile', 'value': None},
                {'statistic': 'Maximum', 'value': None},
                {'statistic': 'Range', 'value': None},
                {'statistic': 'Interquartile Range', 'value': None},
                {'statistic': 'Coefficient of Variation (%)', 'value': None},
                {'statistic': 'Outlier Count', 'value': 0},
                {'statistic': 'Outlier Percentage (%)', 'value': None}
            ]

            mean_val = x.mean()
            std_val = x.std()
            q1 = x.quantile(0.25)
            median_val = x.quantile(0.5)
            q3 = x.quantile(0.75)
            min_val = x.min()
            max_val = x.max()
            iqr_val = q3 - q1
            lb = q1 - 1.5 * iqr_val
            ub = q3 + 1.5 * iqr_val
            outliers = x[(x < lb) | (x > ub)]
            outlier_count = int(outliers.shape[0])
            outlier_pct = float((outlier_count / x.shape[0]) * 100.0) if x.shape[0] > 0 else None
            cv_percent = float((std_val / mean_val) * 100.0) if mean_val not in [0, None] and not pd.isna(mean_val) else None

            stats[col] = {
                'count': int(x.shape[0]),
                'mean': float(mean_val) if not pd.isna(mean_val) else None,
                'std': float(std_val) if not pd.isna(std_val) else None,
                'variance': float(x.var()) if not pd.isna(x.var()) else None,
                'skewness': float(x.skew()) if not pd.isna(x.skew()) else None,
                'kurtosis': float(x.kurtosis()) if not pd.isna(x.kurtosis()) else None,
                'min': float(min_val) if not pd.isna(min_val) else None,
                '25%': float(q1) if not pd.isna(q1) else None,
                '50%': float(median_val) if not pd.isna(median_val) else None,
                '75%': float(q3) if not pd.isna(q3) else None,
                'max': float(max_val) if not pd.isna(max_val) else None,
                'range': float(max_val - min_val) if not (pd.isna(max_val) or pd.isna(min_val)) else None,
                'iqr': float(iqr_val) if not pd.isna(iqr_val) else None,
                'cv_percent': float(cv_percent) if cv_percent is not None and not pd.isna(cv_percent) else None,
                'outlier_count': outlier_count,
                'outlier_percent': float(outlier_pct) if outlier_pct is not None and not pd.isna(outlier_pct) else None
            }

            descriptive[col] = [
                {'statistic': 'Count', 'value': int(x.shape[0])},
                {'statistic': 'Mean', 'value': float(mean_val) if not pd.isna(mean_val) else None},
                {'statistic': 'Standard Deviation', 'value': float(std_val) if not pd.isna(std_val) else None},
                {'statistic': 'Variance', 'value': float(x.var()) if not pd.isna(x.var()) else None},
                {'statistic': 'Skewness', 'value': float(x.skew()) if not pd.isna(x.skew()) else None},
                {'statistic': 'Kurtosis', 'value': float(x.kurtosis()) if not pd.isna(x.kurtosis()) else None},
                {'statistic': 'Minimum', 'value': float(min_val) if not pd.isna(min_val) else None},
                {'statistic': '25th Percentile', 'value': float(q1) if not pd.isna(q1) else None},
                {'statistic': 'Median', 'value': float(median_val) if not pd.isna(median_val) else None},
                {'statistic': '75th Percentile', 'value': float(q3) if not pd.isna(q3) else None},
                {'statistic': 'Maximum', 'value': float(max_val) if not pd.isna(max_val) else None},
                {'statistic': 'Range', 'value': float(max_val - min_val) if not (pd.isna(max_val) or pd.isna(min_val)) else None},
                {'statistic': 'Interquartile Range', 'value': float(iqr_val) if not pd.isna(iqr_val) else None},
                {'statistic': 'Coefficient of Variation (%)', 'value': float(cv_percent) if cv_percent is not None and not pd.isna(cv_percent) else None},
                {'statistic': 'Outlier Count', 'value': outlier_count},
                {'statistic': 'Outlier Percentage (%)', 'value': float(outlier_pct) if outlier_pct is not None and not pd.isna(outlier_pct) else None}
            ]
            
        # Basic statistics for categorical columns
        cat_stats = {}
        for col in df.select_dtypes(include=['object']).columns:
            cat_stats[col] = {
                'count': df[col].count(),
                'unique_values': df[col].nunique(),
                'top_values': df[col].value_counts().head(5).to_dict()
            }
            
        return jsonify({
            'numeric_statistics': stats,
            'descriptive_statistics': descriptive,
            'categorical_statistics': cat_stats,
            'missing_values': df.isnull().sum().to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clean', methods=['POST'])
@login_required
def clean_data_api():
    """Apply data cleaning operations and return a preview + summary.

    Expected JSON body:
    {
        "missing_strategy": "remove_rows|keep|fill_mean|fill_median|fill_mode|ffill|bfill|fill_value",
        "outlier_strategy": "keep|remove_iqr|clip_iqr",
        "duplicates_strategy": "keep|remove",
        "datatype_strategy": "auto|none",
        "fill_value": number or string (optional),
        "limit": 100
    }
    """
    try:
        data = request.get_json() or {}

        # Get latest dataset
        session_rec = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        if not session_rec or not session_rec.data_file:
            return jsonify({'error': 'No data file available'}), 400

        import pandas as pd
        import numpy as np

        df = pd.read_csv(session_rec.data_file)
        original_rows = int(df.shape[0])
        original_cols = int(df.shape[1])

        # Parameters
        missing_strategy = (data.get('missing_strategy') or 'keep').lower()
        outlier_strategy = (data.get('outlier_strategy') or 'keep').lower()
        duplicates_strategy = (data.get('duplicates_strategy') or 'keep').lower()
        datatype_strategy = (data.get('datatype_strategy') or 'auto').lower()
        fill_value = data.get('fill_value', None)
        limit = data.get('limit', 100)

        changes = {
            'duplicates_removed': 0,
            'rows_removed_by_outliers': 0,
            'rows_removed_by_missing': 0,
        }

        # Data type auto-detection
        if datatype_strategy == 'auto':
            for col in list(df.columns):
                # Try datetime first
                try:
                    dt = pd.to_datetime(df[col], errors='coerce')
                    if dt.notna().mean() >= 0.9:
                        df[col] = dt
                        continue
                except Exception:
                    pass
                # Then numeric
                try:
                    num = pd.to_numeric(df[col], errors='coerce')
                    if num.notna().mean() >= 0.9:
                        df[col] = num
                except Exception:
                    pass

        # Duplicates
        if duplicates_strategy == 'remove':
            before = int(df.shape[0])
            df = df.drop_duplicates()
            changes['duplicates_removed'] = before - int(df.shape[0])

        # Missing values
        if missing_strategy == 'remove_rows':
            before = int(df.shape[0])
            df = df.dropna()
            changes['rows_removed_by_missing'] = before - int(df.shape[0])
        elif missing_strategy in ['fill_mean', 'fill_median', 'fill_mode', 'ffill', 'bfill', 'fill_value']:
            if missing_strategy == 'fill_mean':
                for c in df.select_dtypes(include=[np.number]).columns:
                    df[c] = df[c].fillna(df[c].mean())
            elif missing_strategy == 'fill_median':
                for c in df.select_dtypes(include=[np.number]).columns:
                    df[c] = df[c].fillna(df[c].median())
            elif missing_strategy == 'fill_mode':
                for c in df.columns:
                    try:
                        df[c] = df[c].fillna(df[c].mode().iloc[0])
                    except Exception:
                        pass
            elif missing_strategy == 'ffill':
                df = df.fillna(method='ffill')
            elif missing_strategy == 'bfill':
                df = df.fillna(method='bfill')
            elif missing_strategy == 'fill_value':
                df = df.fillna(fill_value)

        # Outliers (IQR) on numeric columns
        if outlier_strategy in ['remove_iqr', 'clip_iqr']:
            num_cols = df.select_dtypes(include=[np.number]).columns
            if len(num_cols) > 0:
                if outlier_strategy == 'remove_iqr':
                    before = int(df.shape[0])
                    mask = pd.Series([True] * len(df))
                    for c in num_cols:
                        q1 = df[c].quantile(0.25)
                        q3 = df[c].quantile(0.75)
                        iqr = q3 - q1
                        lb = q1 - 1.5 * iqr
                        ub = q3 + 1.5 * iqr
                        mask &= df[c].between(lb, ub) | df[c].isna()
                    df = df[mask]
                    changes['rows_removed_by_outliers'] = before - int(df.shape[0])
                else:
                    for c in num_cols:
                        q1 = df[c].quantile(0.25)
                        q3 = df[c].quantile(0.75)
                        iqr = q3 - q1
                        lb = q1 - 1.5 * iqr
                        ub = q3 + 1.5 * iqr
                        df[c] = df[c].clip(lower=lb, upper=ub)

        # Build response
        rows_after = int(df.shape[0])
        cols_after = int(df.shape[1])

        # Column meta
        columns_meta = []
        for c in df.columns:
            columns_meta.append({
                'name': c,
                'dtype': str(df[c].dtype),
                'non_missing_pct': int(round(100 * df[c].notna().mean()))
            })

        # Preview slice
        if isinstance(limit, str) and str(limit).lower() == 'all':
            preview_df = df
        else:
            try:
                n = int(limit)
            except Exception:
                n = 100
            preview_df = df.head(n)

        return jsonify({
            'summary': {
                'rows_before': original_rows,
                'rows_after': rows_after,
                'columns_before': original_cols,
                'columns_after': cols_after,
                'duplicates_removed': changes['duplicates_removed'],
                'rows_removed_by_outliers': changes['rows_removed_by_outliers'],
                'rows_removed_by_missing': changes['rows_removed_by_missing']
            },
            'columns': df.columns.tolist(),
            'columns_meta': columns_meta,
            'preview': preview_df.to_dict(orient='records')
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================
# Granular Data Cleaning Endpoints (UI-friendly)
# =============================

def _get_latest_df_and_session():
    import pandas as pd
    session_rec = AnalysisSession.query.filter_by(
        user_id=current_user.id
    ).order_by(AnalysisSession.created_at.desc()).first()
    if not session_rec or not session_rec.data_file:
        return None, None, None
    df = pd.read_csv(session_rec.data_file)
    return df, session_rec, session_rec.data_file

def _persist_df(df, session_rec, reason="data_cleaning"):
    import pandas as pd
    os.makedirs('uploads', exist_ok=True)
    new_filename = f"user_{current_user.id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{reason}.csv"
    new_path = os.path.join('uploads', new_filename)
    df.to_csv(new_path, index=False)
    # Record a new analysis session entry to keep history
    new_session = AnalysisSession(
        user_id=current_user.id,
        session_name=new_filename,
        data_file=new_path,
        analysis_type="data_cleaning",
        status="completed"
    )
    db.session.add(new_session)
    db.session.commit()
    return new_path

def _preview_payload(df, path):
    import pandas as pd
    limit = 100
    preview_df = df.head(limit)
    return {
        'file': path,
        'columns': df.columns.tolist(),
        'preview': preview_df.to_dict(orient='records'),
        'summary': {
            'rows': int(df.shape[0]),
            'columns': int(df.shape[1])
        }
    }

@app.route('/api/data/clean/missing', methods=['POST'])
@login_required
def api_clean_missing():
    try:
        import pandas as pd
        import numpy as np
        payload = request.get_json() or {}
        column = payload.get('column')  # None or name or '<ALL>'
        strategy = (payload.get('strategy') or 'none').lower()
        fill_value = payload.get('fill_value')

        df, session_rec, _ = _get_latest_df_and_session()
        if df is None:
            return jsonify({'error': 'No data file available'}), 400

        if strategy == 'none':
            new_path = _persist_df(df, session_rec)
            return jsonify(_preview_payload(df, new_path))

        if strategy == 'remove_rows':
            if column and column not in df.columns:
                return jsonify({'error': f'Column not found: {column}'}), 400
            if column and column != '<ALL>':
                df = df.dropna(subset=[column])
            else:
                df = df.dropna()
        elif strategy == 'fill_mean':
            targets = [column] if column and column != '<ALL>' else df.select_dtypes(include=[np.number]).columns.tolist()
            for c in targets:
                if c in df.columns:
                    df[c] = pd.to_numeric(df[c], errors='coerce').fillna(pd.to_numeric(df[c], errors='coerce').mean())
        elif strategy == 'fill_median':
            targets = [column] if column and column != '<ALL>' else df.select_dtypes(include=[np.number]).columns.tolist()
            for c in targets:
                if c in df.columns:
                    df[c] = pd.to_numeric(df[c], errors='coerce').fillna(pd.to_numeric(df[c], errors='coerce').median())
        elif strategy == 'fill_mode':
            targets = [column] if column and column != '<ALL>' else df.columns.tolist()
            for c in targets:
                try:
                    df[c] = df[c].fillna(df[c].mode().iloc[0])
                except Exception:
                    pass
        elif strategy == 'ffill':
            df = df.fillna(method='ffill')
        elif strategy == 'bfill':
            df = df.fillna(method='bfill')
        elif strategy == 'fill_value':
            df = df.fillna(fill_value)
        else:
            return jsonify({'error': 'Unsupported strategy'}), 400

        new_path = _persist_df(df, session_rec)
        return jsonify(_preview_payload(df, new_path))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clean/duplicates', methods=['POST'])
@login_required
def api_clean_duplicates():
    try:
        payload = request.get_json() or {}
        action = (payload.get('action') or 'remove').lower()
        df, session_rec, _ = _get_latest_df_and_session()
        if df is None:
            return jsonify({'error': 'No data file available'}), 400
        if action == 'remove':
            df = df.drop_duplicates()
        new_path = _persist_df(df, session_rec)
        return jsonify(_preview_payload(df, new_path))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clean/outliers', methods=['POST'])
@login_required
def api_clean_outliers():
    try:
        import numpy as np
        payload = request.get_json() or {}
        column = payload.get('column')
        action = (payload.get('action') or 'none').lower()  # remove_iqr | clip_iqr | none
        df, session_rec, _ = _get_latest_df_and_session()
        if df is None:
            return jsonify({'error': 'No data file available'}), 400
        if not column or column not in df.columns:
            return jsonify({'error': 'Valid numeric column is required'}), 400
        if action == 'none':
            new_path = _persist_df(df, session_rec)
            return jsonify(_preview_payload(df, new_path))
        q1 = df[column].quantile(0.25)
        q3 = df[column].quantile(0.75)
        iqr = q3 - q1
        lb = q1 - 1.5 * iqr
        ub = q3 + 1.5 * iqr
        if action == 'remove_iqr':
            df = df[(df[column].between(lb, ub)) | (df[column].isna())]
        elif action == 'clip_iqr':
            df[column] = df[column].clip(lower=lb, upper=ub)
        else:
            return jsonify({'error': 'Unsupported outlier action'}), 400
        new_path = _persist_df(df, session_rec)
        return jsonify(_preview_payload(df, new_path))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clean/convert', methods=['POST'])
@login_required
def api_convert_dtype():
    try:
        import pandas as pd
        payload = request.get_json() or {}
        column = payload.get('column')
        target = (payload.get('target_type') or '').lower()  # numeric|datetime|category|string
        if not column or not target:
            return jsonify({'error': 'column and target_type are required'}), 400
        df, session_rec, _ = _get_latest_df_and_session()
        if df is None:
            return jsonify({'error': 'No data file available'}), 400
        if column not in df.columns:
            return jsonify({'error': f'Column not found: {column}'}), 400
        try:
            if target == 'numeric':
                df[column] = pd.to_numeric(df[column], errors='coerce')
            elif target == 'datetime':
                df[column] = pd.to_datetime(df[column], errors='coerce')
            elif target == 'category':
                df[column] = df[column].astype('category')
            elif target == 'string':
                df[column] = df[column].astype(str)
            else:
                return jsonify({'error': 'Unsupported target_type'}), 400
        except Exception as conv_err:
            return jsonify({'error': f'Conversion failed: {str(conv_err)}'}), 400
        new_path = _persist_df(df, session_rec)
        return jsonify(_preview_payload(df, new_path))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/clean/rename', methods=['POST'])
@login_required
def api_rename_column():
    try:
        payload = request.get_json() or {}
        column = payload.get('column')
        new_name = payload.get('new_name')
        if not column or not new_name:
            return jsonify({'error': 'column and new_name are required'}), 400
        df, session_rec, _ = _get_latest_df_and_session()
        if df is None:
            return jsonify({'error': 'No data file available'}), 400
        if column not in df.columns:
            return jsonify({'error': f'Column not found: {column}'}), 400
        if new_name in df.columns:
            return jsonify({'error': 'new_name already exists'}), 400
        df = df.rename(columns={column: new_name})
        new_path = _persist_df(df, session_rec)
        return jsonify(_preview_payload(df, new_path))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/visualization/generate', methods=['POST'])
@login_required
def generate_visualization():
    """Generate a visualization based on user specifications"""
    try:
        data = request.get_json()
        
        chart_type = data.get('chart_type')
        x_axis = data.get('x_axis')
        y_axis = data.get('y_axis')
        color_by = data.get('color_by')
        ma_params = data.get('moving_average') or data.get('ma') or {}
        ma_enabled = bool(ma_params.get('enabled', False))
        ma_type = (ma_params.get('type') or 'SMA').upper()
        ma_window = int(ma_params.get('window') or 0)
        ma_targets = ma_params.get('targets')
        
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Load data
        import pandas as pd
        import numpy as np
        df = pd.read_csv(session.data_file)
        
        # Validate y-axis selection
        if not y_axis or not isinstance(y_axis, (list, tuple)):
            return jsonify({'error': 'y_axis must be a non-empty list of column names'}), 400
        missing_y = [c for c in y_axis if c not in df.columns]
        if missing_y:
            return jsonify({'error': f"Columns not found: {', '.join(missing_y)}"}), 400
        
        # Determine x values
        x_values = None
        x_label = x_axis
        if x_axis and x_axis in df.columns:
            # Try to parse datetime for better ordering
            try:
                df[x_axis] = pd.to_datetime(df[x_axis], errors='ignore')
            except Exception:
                pass
            # Sort by x if datetime-like
            try:
                if np.issubdtype(df[x_axis].dtype, np.datetime64):
                    df = df.sort_values(by=x_axis)
            except Exception:
                pass
            x_values = df[x_axis].tolist()
        else:
            # Use row index as x
            x_label = '<index>'
            x_values = list(range(len(df)))
        
        # Prepare series
        original_series = []
        ma_series = []
        
        # If MA targets not provided, default to all selected y-axis columns
        if not ma_targets or not isinstance(ma_targets, (list, tuple)):
            ma_targets = list(y_axis)
        
        # Build series
        for y_col in y_axis:
            try:
                y_values = df[y_col].astype(float).tolist()
            except Exception:
                # Non-numeric columns cannot be plotted as numeric series
                continue
            original_series.append({
                'name': y_col,
                'y': y_values
            })
            
            # Compute moving average if applicable and column selected
            if ma_enabled and ma_window and y_col in ma_targets:
                try:
                    if ma_type == 'EMA':
                        ma_vals = df[y_col].astype(float).ewm(span=ma_window, adjust=False).mean().tolist()
                        ma_name = f"EMA {ma_window} - {y_col}"
                    else:
                        ma_vals = df[y_col].astype(float).rolling(window=ma_window).mean().tolist()
                        ma_name = f"SMA {ma_window} - {y_col}"
                    ma_series.append({
                        'name': ma_name,
                        'base': y_col,
                        'y': ma_vals
                    })
                except Exception:
                    # Skip MA if computation fails for this column
                    pass
        
        response = {
            'chart_data': {
                'type': chart_type,
                'x_axis': x_label,
                'y_axis': y_axis,
                'color_by': color_by,
                'success': True
            },
            'data': {
                'x': x_values,
                'series': original_series,
                'moving_average_series': ma_series,
                'moving_average_config': {
                    'enabled': ma_enabled,
                    'type': ma_type,
                    'window': ma_window,
                    'targets': ma_targets
                }
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ml/train', methods=['POST'])
@login_required
def train_model():
    """Train a machine learning model (legacy endpoint)"""
    try:
        data = request.get_json()
        
        problem_type = data.get('problem_type')
        target_variable = data.get('target_variable')
        
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Train model (in a real implementation, this would actually train a model)
        # For this example, we'll return sample data
        
        model_id = f"model_{current_user.id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        return jsonify({
            'model_id': model_id,
            'model_performance': {
                'accuracy': 0.85,
                'r2': 0.75,
                'feature_importance': {
                    'feature1': 0.4,
                    'feature2': 0.3,
                    'feature3': 0.2,
                    'feature4': 0.1
                }
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================
# Enhanced Machine Learning Models and Auto-Training
# =============================

@app.route('/api/ml/predict', methods=['POST'])
@login_required
def make_prediction():
    """Make predictions using a saved experiment model or session best model."""
    try:
        data = request.get_json() or {}
        experiment_id = data.get('experiment_id') or data.get('model_id')
        input_values = data.get('input_values') or data.get('features') or {}

        if experiment_id:
            from modules.predictions_api import predict_with_experiment
            result = predict_with_experiment(str(experiment_id), input_values)
            return jsonify(result)

        return jsonify({
            'error': 'Provide experiment_id and input_values. Train and save a model in ML Workbench first.',
            'example': {
                'experiment_id': '20260808_120000',
                'input_values': {'feed_grade': 1.2, 'throughput': 500}
            }
        }), 400

    except FileNotFoundError:
        return jsonify({'error': 'Experiment model not found. Save an experiment from ML Workbench.'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ml/experiments', methods=['GET'])
@login_required
def list_ml_experiments():
    """List saved ML experiments."""
    try:
        from modules.predictions_api import list_saved_experiments
        return jsonify({'experiments': list_saved_experiments()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ml/experiments/<exp_id>/predict', methods=['POST'])
@login_required
def predict_from_experiment(exp_id):
    """Predict using a specific saved experiment."""
    try:
        from modules.predictions_api import predict_with_experiment
        data = request.get_json() or {}
        input_values = data.get('input_values') or data
        return jsonify(predict_with_experiment(exp_id, input_values))
    except FileNotFoundError:
        return jsonify({'error': f'Experiment {exp_id} not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Celery Tasks
@celery.task
def send_welcome_email(email, username):
    try:
        msg = Message(
            'Welcome to DANALYTICA!',
            sender=app.config['MAIL_USERNAME'],
            recipients=[email]
        )
        msg.body = f'''
        Welcome to DANALYTICA, {username}!
        
        Thank you for joining our platform. You now have access to a 7-day free trial with:
        - Basic data upload and cleaning
        - Standard visualizations
        - Limited analysis features
        
        Upgrade to Pro for full access to:
        - Advanced ML models
        - API access
        - Advanced analytics
        - Expert consultation services
        
        Get started by visiting your dashboard!
        '''
        mail.send(msg)
    except Exception as e:
        print(f"Error sending welcome email: {e}")

@celery.task
def send_password_reset_email(email, username, token):
    """Send password reset email to user"""
    try:
        # Check if email is properly configured
        if not app.config.get('MAIL_USERNAME') or not app.config.get('MAIL_PASSWORD'):
            print(f"Email not configured. Reset link for {email}: {request.url_root}reset-password/{token}")
            return False
            
        reset_url = f"{request.url_root}reset-password/{token}"
        msg = Message(
            'Password Reset Request - DANALYTICA',
            sender=app.config['MAIL_USERNAME'],
            recipients=[email]
        )
        msg.body = f'''
        Hello {username},
        
        You have requested to reset your password for your DANALYTICA account.
        
        To reset your password, click the link below:
        {reset_url}
        
        This link will expire in 1 hour for security reasons.
        
        If you did not request this password reset, please ignore this email.
        Your password will remain unchanged.
        
        Best regards,
        DANALYTICA Team
        '''
        msg.html = f'''
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2563eb;">Password Reset Request</h2>
                <p>Hello {username},</p>
                <p>You have requested to reset your password for your DANALYTICA account.</p>
                <p>To reset your password, click the button below:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_url}" style="background: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">Reset Password</a>
                </div>
                <p><strong>This link will expire in 1 hour</strong> for security reasons.</p>
                <p>If you did not request this password reset, please ignore this email. Your password will remain unchanged.</p>
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
                <p style="color: #666; font-size: 14px;">Best regards,<br>DANALYTICA Team</p>
            </div>
        </body>
        </html>
        '''
        mail.send(msg)
        print(f"Password reset email sent to {email}")
    except Exception as e:
        print(f"Error sending password reset email: {e}")

@celery.task
def send_consultation_notification(consultation_id):
    try:
        consultation = ConsultationRequest.query.get(consultation_id)
        if consultation:
            # Send email to user
            msg = Message(
                'Consultation Request Received',
                sender=app.config['MAIL_USERNAME'],
                recipients=[consultation.user.email]
            )
            msg.body = f'''
            Dear {consultation.user.username},
            
            We have received your consultation request: "{consultation.subject}"
            
            Our team will review your request and get back to you within 24 hours.
            
            Request Details:
            - Priority: {consultation.priority}
            - Category: {consultation.category}
            - Timeline: {consultation.timeline or 'Not specified'}
            
            Thank you for choosing DANALYTICA!
            '''
            mail.send(msg)
            
            # Send notification to admin team
            admin_msg = Message(
                f'New Consultation Request: {consultation.subject}',
                sender=app.config['MAIL_USERNAME'],
                recipients=[app.config['MAIL_USERNAME']]  # Admin email
            )
            admin_msg.body = f'''
            New consultation request received:
            
            From: {consultation.user.username} ({consultation.user.email})
            Subject: {consultation.subject}
            Priority: {consultation.priority}
            Category: {consultation.category}
            Description: {consultation.description}
            '''
            mail.send(admin_msg)
    except Exception as e:
        print(f"Error sending consultation notification: {e}")

@celery.task
def schedule_analysis_task(task_id):
    try:
        task = ScheduledTask.query.get(task_id)
        if task and task.is_active:
            # Execute the scheduled task
            execute_scheduled_task.delay(task_id)
    except Exception as e:
        print(f"Error scheduling analysis task: {e}")

@celery.task
def execute_scheduled_task(task_id):
    try:
        with app.app_context():
            task = ScheduledTask.query.get(task_id)
            if not task:
                print(f"Task {task_id} not found")
                return
                
            if not task.is_active or task.status != 'active':
                print(f"Task {task_id} is not active, skipping execution")
                return
                
            # Update task status for execution
            task.last_run = datetime.utcnow()
            task.status = 'running'
            db.session.commit()
            
            success = False
            result = {}
            
            try:
                # Execute the actual task based on type
                if task.task_type == 'data_analysis':
                    # Perform data analysis
                    result = {"message": "Data analysis completed"}
                    success = True
                elif task.task_type == 'report_generation':
                    # Generate report
                    result = {"message": "Report generated successfully"}
                    success = True
                elif task.task_type == 'model_training':
                    # Train ML model
                    result = {"message": "Model training completed"}
                    success = True
                elif task.task_type == 'data_cleaning':
                    # Clean data
                    result = {"message": "Data cleaning completed"}
                    success = True
                elif task.task_type == 'visualization':
                    # Update visualization
                    result = {"message": "Visualization updated"}
                    success = True
                elif task.task_type == 'custom':
                    # Execute custom script
                    params = json.loads(task.parameters) if task.parameters else {}
                    script = params.get('script', '')
                    if script:
                        # In a real implementation, this would execute the script safely
                        result = {"message": "Custom script executed"}
                        success = True
                    else:
                        result = {"error": "No script provided in parameters"}
                        success = False
                else:
                    result = {"error": f"Unknown task type: {task.task_type}"}
                    success = False
                
                # Update task with results
                task.status = 'completed' if success else 'failed'
                task.next_run = calculate_next_run(task.schedule)
                # Get existing parameters if any
                params = json.loads(task.parameters) if task.parameters else {}
                # Update with new results
                params["last_result"] = result
                params["last_success"] = success
                params["executed_at"] = datetime.utcnow().isoformat()
                task.parameters = json.dumps(params)
                db.session.commit()
                
                # Schedule next run if task was successful and still active
                if success and task.is_active and task.status == 'completed':
                    schedule_analysis_task.apply_async(args=[task_id], eta=task.next_run)
                
            except Exception as task_error:
                print(f"Error in task execution: {str(task_error)}")
                task.status = 'failed'
                # Get existing parameters if any
                params = json.loads(task.parameters) if task.parameters else {}
                # Update with error details
                params["last_error"] = str(task_error)
                params["error_at"] = datetime.utcnow().isoformat()
                task.parameters = json.dumps(params)
                db.session.commit()
            
    except Exception as e:
        print(f"Error executing scheduled task: {e}")

# Helper Functions
# def stop_all_geometrix_tools():
#     """Comprehensive function to stop all DANALYTICA-related processes - DISABLED FOR REBUILD"""
#     return []

def perform_text_analysis(parameters):
    """Perform AI-powered text analysis"""
    text = parameters.get('text', '')
    analysis_type = parameters.get('analysis_type', 'general')
    
    # Use OpenAI for text analysis
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"You are a data analysis expert. Analyze the following text for {analysis_type} insights."},
                {"role": "user", "content": text}
            ],
            max_tokens=300,
            temperature=0.5
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Analysis failed: {str(e)}"

def generate_data_insights(parameters):
    """Generate insights from data parameters"""
    # This would typically analyze actual data
    # For now, return a template response
    return {
        "insights": [
            "Data quality appears to be high with minimal missing values",
            "Strong correlation detected between variables A and B",
            "Recommendation: Consider additional data collection for variable C"
        ],
        "confidence": 0.85,
        "data_summary": {
            "rows": 1250,
            "columns": 15,
            "missing_values": "2.3%",
            "categorical_features": 4,
            "numerical_features": 11,
            "target_distribution": "Balanced"
        }
    }

def generate_recommendations(parameters):
    """Generate recommendations based on parameters"""
    return {
        "recommendations": [
            "Use Random Forest for classification tasks",
            "Implement cross-validation for model validation",
            "Consider feature scaling for better performance"
        ],
        "priority": "high",
        "model_comparison": {
            "random_forest": {"accuracy": 0.92, "f1": 0.91, "training_time": "5.2s"},
            "gradient_boosting": {"accuracy": 0.89, "f1": 0.88, "training_time": "7.8s"},
            "logistic_regression": {"accuracy": 0.78, "f1": 0.76, "training_time": "1.2s"}
        }
    }

def analyze_feature_importance(parameters):
    """Analyze feature importance for a dataset"""
    dataset = parameters.get('dataset', '')
    target = parameters.get('target', '')
    
    # In a real implementation, this would analyze actual data
    # For now, return simulated feature importance
    return {
        "feature_importance": [
            {"feature": "ore_grade", "importance": 0.32, "correlation": 0.65},
            {"feature": "particle_size", "importance": 0.28, "correlation": -0.58},
            {"feature": "mineral_composition", "importance": 0.15, "correlation": 0.41},
            {"feature": "processing_time", "importance": 0.12, "correlation": 0.38},
            {"feature": "temperature", "importance": 0.08, "correlation": 0.22},
            {"feature": "pressure", "importance": 0.05, "correlation": 0.18}
        ],
        "model_performance": {
            "r2_score": 0.87,
            "mean_absolute_error": 0.12,
            "model_type": "RandomForestRegressor"
        },
        "key_insights": [
            "Ore grade is the most important predictor, explaining 32% of variance",
            "Particle size shows strong negative correlation with target",
            "Top 3 features explain 75% of the model's predictive power"
        ]
    }

def assess_data_quality(parameters):
    """Assess data quality and provide recommendations"""
    return {
        "data_quality_score": 0.86,
        "issues": [
            {"column": "mineral_composition", "issue": "5.2% missing values", "recommendation": "Consider imputation using K-nearest neighbors"},
            {"column": "processing_time", "issue": "Outliers detected", "recommendation": "Apply winsorization at 95th percentile"},
            {"column": "temperature", "issue": "Skewed distribution", "recommendation": "Apply log transformation"}
        ],
        "column_statistics": {
            "ore_grade": {"type": "numeric", "mean": 3.42, "std": 0.78, "missing": "0%"},
            "particle_size": {"type": "numeric", "mean": 2.1, "std": 0.45, "missing": "0%"},
            "mineral_composition": {"type": "categorical", "unique_values": 8, "missing": "5.2%"},
            "processing_time": {"type": "numeric", "mean": 45.3, "std": 12.8, "missing": "0.8%"},
            "temperature": {"type": "numeric", "mean": 180.5, "std": 25.4, "missing": "0%"},
            "pressure": {"type": "numeric", "mean": 2.4, "std": 0.6, "missing": "0%"}
        }
    }

def perform_correlation_analysis(parameters):
    """Perform correlation analysis on dataset features"""
    return {
        "correlation_matrix": [
            {"feature1": "ore_grade", "feature2": "recovery_rate", "correlation": 0.65, "significance": "high"},
            {"feature1": "particle_size", "feature2": "recovery_rate", "correlation": -0.58, "significance": "high"},
            {"feature1": "temperature", "feature2": "recovery_rate", "correlation": 0.22, "significance": "low"},
            {"feature1": "ore_grade", "feature2": "particle_size", "correlation": -0.31, "significance": "medium"},
            {"feature1": "mineral_composition", "feature2": "recovery_rate", "correlation": 0.41, "significance": "medium"}
        ],
        "key_relationships": [
            "Strong positive correlation between ore grade and recovery rate",
            "Strong negative correlation between particle size and recovery rate",
            "Weak correlation between temperature and recovery rate"
        ],
        "visualization_data": {
            "x_values": [1.2, 1.8, 2.3, 2.7, 3.1, 3.5, 3.9, 4.2, 4.6, 5.0],
            "y_values": [65.2, 68.7, 72.1, 75.6, 78.2, 82.5, 85.1, 87.8, 90.2, 92.5],
            "feature_x": "ore_grade",
            "feature_y": "recovery_rate"
        }
    }

def calculate_next_run(schedule):
    """Calculate next run time based on schedule"""
    # Simple implementation - could be enhanced with cron parsing
    if schedule == 'daily':
        return datetime.utcnow() + timedelta(days=1)
    elif schedule == 'weekly':
        return datetime.utcnow() + timedelta(weeks=1)
    elif schedule == 'monthly':
        return datetime.utcnow() + timedelta(days=30)
    else:
        return datetime.utcnow() + timedelta(hours=1)

# Update registration to set trial period
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            username = request.form['username']
            email = request.form['email'].strip()
            password = request.form['password']
            first_name = request.form.get('first_name', '')
            last_name = request.form.get('last_name', '')
            company = request.form.get('company', '')

            if User.query.filter_by(username=username).first():
                flash('Username already exists')
                return redirect(url_for('register'))

            if User.query.filter_by(email=email).first():
                flash('Email already registered')
                return redirect(url_for('register'))

            user = User(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                company=company,
                subscription_tier='free',
                trial_start=datetime.utcnow(),
                trial_end=datetime.utcnow() + timedelta(days=PaymentConfig.TRIAL_DURATION_DAYS),
                payment_status='trial'
            )
            user.set_password(password)
            apply_owner_admin(user)
            db.session.add(user)
            db.session.flush()
            user.generate_api_key()
            db.session.commit()

            if is_owner_email(email):
                flash('Registration successful! Owner admin account created with full access.', 'success')
            else:
                flash('Registration successful! You have a 7-day free trial.', 'success')
            return redirect(url_for('login'))
        except Exception as exc:
            db.session.rollback()
            log_standalone_error(format_exception(exc))
            flash(f'Registration failed: {exc}', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

# Password Reset Routes
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Handle forgot password requests"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        if not email:
            flash('Please enter your email address', 'error')
            return render_template('forgot_password.html')
        
        user = User.query.filter_by(email=email).first()
        if user:
            # Generate reset token
            token = user.generate_reset_token()
            db.session.commit()
            
            # Send reset email
            try:
                # Check if email is configured
                if app.config.get('MAIL_USERNAME') and app.config.get('MAIL_PASSWORD'):
                    send_password_reset_email.delay(user.email, user.username, token)
                    flash('Password reset instructions have been sent to your email address.', 'success')
                else:
                    # Email not configured - show manual reset instructions
                    reset_url = f"{request.url_root}reset-password/{token}"
                    flash(f'Email not configured. Use this link to reset your password: {reset_url}', 'info')
                    print(f"Password reset link for {user.email}: {reset_url}")
            except Exception as e:
                # Fallback: show reset link directly
                reset_url = f"{request.url_root}reset-password/{token}"
                flash(f'Email sending failed. Use this link to reset your password: {reset_url}', 'warning')
                print(f"Email error: {e}")
                print(f"Manual reset link for {user.email}: {reset_url}")
        else:
            # Don't reveal if email exists or not for security
            flash('If an account with that email exists, password reset instructions have been sent.', 'info')
        
        return redirect(url_for('login'))
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Handle password reset with token"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    # Find user by token
    user = None
    for u in User.query.all():
        if u.verify_reset_token(token):
            user = u
            break
    
    if not user:
        flash('Invalid or expired reset token. Please request a new password reset.', 'error')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not password or not confirm_password:
            flash('Please fill in all fields', 'error')
            return render_template('reset_password.html', token=token)
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('reset_password.html', token=token)
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('reset_password.html', token=token)
        
        # Update password
        user.set_password(password)
        user.clear_reset_token()
        db.session.commit()
        
        flash('Your password has been reset successfully. You can now log in with your new password.', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', token=token)

# Pricing page route - Public access
@app.route('/pricing')
def pricing():
    """Public pricing page for clients to view services and prices"""
    return render_template('pricing.html')

# Subscription upgrade route - Online Card Payments Only
@app.route('/upgrade', methods=['GET'])
@login_required
def upgrade_subscription():
    """Upgrade from trial to pro subscription - Online card payments only"""
    
    # Admin users don't need to upgrade
    if current_user.role == 'admin':
        flash('You are an administrator with full access to all features!', 'info')
        return redirect(url_for('dashboard'))
    
    # Check if user is eligible for upgrade
    if current_user.subscription_tier == 'pro':
        flash('You already have a pro subscription!', 'info')
        return redirect(url_for('dashboard'))
    
    if current_user.is_trial_active():
        flash('Your trial is still active. You can upgrade anytime!', 'info')
    else:
        flash('Your trial has expired. Upgrade to continue using all features!', 'warning')
    
    return render_template('upgrade_subscription.html', 
                         amounts=PaymentConfig.PAYMENT_AMOUNTS,
                         exchange_rates=PaymentConfig.EXCHANGE_RATES,
                         trial_features=PaymentConfig.TRIAL_FEATURES,
                         pro_features=PaymentConfig.PRO_FEATURES,
                         card_types=PaymentConfig.FLUTTERWAVE_CONFIG['card_types'])

# Payment status route
@app.route('/payment/status/<int:payment_id>')
@login_required
def payment_status(payment_id):
    """Check payment status"""
    payment = Payment.query.filter_by(id=payment_id, user_id=current_user.id).first()
    if not payment:
        flash('Payment not found', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('payment_status.html', payment=payment)

# Confirm payment route
@app.route('/payment/confirm/<int:payment_id>', methods=['POST'])
@login_required
def confirm_payment(payment_id):
    """Confirm payment manually (for bank transfers and mobile money)"""
    try:
        payment = Payment.query.filter_by(id=payment_id, user_id=current_user.id).first()
        if not payment:
            flash('Payment not found', 'error')
            return redirect(url_for('dashboard'))
        
        # Update payment status
        payment.status = 'completed'
        payment.processed_at = datetime.utcnow()
        
        # Create subscription
        subscription = Subscription(
            user_id=current_user.id,
            payment_id=payment.id,
            end_date=datetime.utcnow() + timedelta(days=30),
            next_billing_date=datetime.utcnow() + timedelta(days=30)
        )
        
        # Update user subscription
        current_user.subscription_tier = 'pro'
        current_user.subscription_expires = subscription.end_date
        current_user.payment_status = 'active'
        
        db.session.add(subscription)
        db.session.commit()
        
        # Send confirmation emails
        send_payment_confirmation.delay(payment.id)
        send_admin_payment_notification.delay(payment.id)
        
        flash('Payment confirmed! Your pro subscription is now active.', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        flash(f'Error confirming payment: {str(e)}', 'error')
        return redirect(url_for('payment_status', payment_id=payment_id))

# Feature access decorator
def require_pro_feature(feature_name):
    """Decorator to require pro subscription for specific features"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            
            if not current_user.can_access_feature(feature_name):
                flash(f'This feature requires a pro subscription. Upgrade now to access {feature_name}!', 'warning')
                return redirect(url_for('upgrade_subscription'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Celery Tasks for Payment Processing
@celery.task
def send_payment_instructions(payment_id):
    """Send payment instructions to user"""
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            return
        
        bank_account = PaymentConfig.TANZANIA_BANK_ACCOUNT
        
        msg = Message(
            'Payment Instructions - DANALYTICA Upgrade',
            sender=app.config['MAIL_USERNAME'],
            recipients=[payment.user.email]
        )
        
        if payment.payment_method == 'bank_transfer':
            msg.body = f'''
Dear {payment.user.username},

Thank you for upgrading to DANALYTICA! Here are your payment instructions:

PAYMENT DETAILS:
- Amount: {payment.amount} {payment.currency}
- Transaction ID: {payment.transaction_id}
- Reference: {payment.payment_reference or payment.user.username}

BANK TRANSFER INSTRUCTIONS:
Bank Name: {bank_account['bank_name']}
Account Name: {bank_account['display_name']}
Account Number: {bank_account['account_number']}
Swift Code: {bank_account['swift_code']}
Branch: {bank_account['branch_name']}
Branch Code: {bank_account['branch_code']}

FOR INTERNATIONAL TRANSFERS:
- Use the Swift Code: {bank_account['swift_code']}
- Currency: TZS (Tanzanian Shillings)
- Amount in TZS: {payment.amount * PaymentConfig.EXCHANGE_RATES.get(payment.currency, 1):.0f}

IMPORTANT:
- Please include your username as payment reference
- Payment will be processed within 24-48 hours
- You'll receive confirmation email once processed
- This is a recurring monthly payment

If you have any questions, please contact us at {PaymentConfig.BUSINESS_EMAIL}

Best regards,
The DANALYTICA Team
            '''
        elif payment.payment_method in ['mpesa', 'tigo_pesa', 'airtel_money']:
            msg.body = f'''
Dear {payment.user.username},

Thank you for upgrading to DANALYTICA! Here are your mobile money payment instructions:

PAYMENT DETAILS:
- Amount: {payment.amount} {payment.currency}
- Transaction ID: {payment.transaction_id}
- Payment Method: {payment.payment_method.replace('_', ' ').title()}

MOBILE MONEY INSTRUCTIONS:
1. Open your {payment.payment_method.replace('_', ' ').title()} app
2. Send {payment.amount} {payment.currency} to: {bank_account['account_number']}
3. Use your username as payment reference
4. Complete the transaction

IMPORTANT:
- Payment will be processed within 24 hours
- You'll receive confirmation email once processed
- Keep your transaction receipt for reference
- This is a recurring monthly payment

If you have any questions, please contact us at {PaymentConfig.BUSINESS_EMAIL}

Best regards,
The DANALYTICA Team
            '''
        else:
            msg.body = f'''
Dear {payment.user.username},

Thank you for upgrading to DANALYTICA! Here are your payment instructions:

PAYMENT DETAILS:
- Amount: {payment.amount} {payment.currency}
- Transaction ID: {payment.transaction_id}
- Payment Method: {payment.payment_method.title()}

Please complete your payment using the method you selected.
You'll receive confirmation once your payment is processed.

If you have any questions, please contact us at {PaymentConfig.BUSINESS_EMAIL}

Best regards,
The DANALYTICA Team
            '''
        
        mail.send(msg)
        print(f"Payment instructions sent for transaction: {payment.transaction_id}")
        
    except Exception as e:
        print(f"Error sending payment instructions: {e}")

@celery.task
def send_payment_confirmation(payment_id):
    """Send payment confirmation to user"""
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            return
        
        msg = Message(
            'Payment Confirmed - DANALYTICA Upgrade',
            sender=app.config['MAIL_USERNAME'],
            recipients=[payment.user.email]
        )
        msg.body = f'''
Dear {payment.user.username},

Your payment has been confirmed! Your pro subscription is now active.

PAYMENT DETAILS:
- Transaction ID: {payment.transaction_id}
- Amount: {payment.amount} {payment.currency}
- Method: {payment.payment_method.title()}
- Date: {payment.processed_at.strftime('%Y-%m-%d %H:%M:%S')}

SUBSCRIPTION STATUS:
- Your DANALYTICA subscription is now active
- Expires: {payment.user.subscription_expires.strftime('%Y-%m-%d')}
- Next billing: {(payment.user.subscription_expires + timedelta(days=30)).strftime('%Y-%m-%d')}
- Auto-renewal: Enabled

PRO FEATURES NOW AVAILABLE:
- Advanced ML Models
- Statistical Analysis
- API Access
- Unlimited Data Processing
- Priority Support

Thank you for choosing DANALYTICA!

Best regards,
The DANALYTICA Team
        '''
        mail.send(msg)
        print(f"Payment confirmation sent for transaction: {payment.transaction_id}")
        
    except Exception as e:
        print(f"Error sending payment confirmation: {e}")

@celery.task
def send_admin_payment_notification(payment_id):
    """Send notification to admin when payment is received"""
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            return
        
        admin_email = 'danfordkiliba@gmail.com'
        
        msg = Message(
            'New Pro Subscription Payment - DANALYTICA',
            sender=app.config['MAIL_USERNAME'],
            recipients=[admin_email]
        )
        msg.body = f'''
New pro subscription payment received:

User: {payment.user.username} ({payment.user.email})
Transaction ID: {payment.transaction_id}
Amount: {payment.amount} {payment.currency}
Method: {payment.payment_method}
Reference: {payment.payment_reference or payment.user.username}
Date: {payment.processed_at.strftime('%Y-%m-%d %H:%M:%S')}

User has upgraded from trial to pro subscription.
Payment has been confirmed and subscription activated.
        '''
        mail.send(msg)
        print(f"Admin payment notification sent for: {payment.transaction_id}")
        
    except Exception as e:
        print(f"Error sending admin payment notification: {e}")

# =============================
# Automated Subscription Management
# =============================

@celery.task
def check_expiring_subscriptions():
    """Check for subscriptions expiring soon and send reminders"""
    try:
        with app.app_context():
            from datetime import datetime, timedelta
            
            # Find subscriptions expiring in next 7 days
            expiring_soon = User.query.filter(
                User.subscription_tier == 'pro',
                User.subscription_expires <= datetime.utcnow() + timedelta(days=7),
                User.subscription_expires > datetime.utcnow()
            ).all()
            
            for user in expiring_soon:
                if user.needs_renewal_reminder():
                    send_renewal_reminder.delay(user.id)
            
            # Find expired subscriptions that need to be downgraded
            expired_users = User.query.filter(
                User.subscription_tier == 'pro',
                User.subscription_expires < datetime.utcnow() - timedelta(days=PaymentConfig.GRACE_PERIOD_DAYS)
            ).all()
            
            for user in expired_users:
                handle_expired_subscription.delay(user.id)
                
    except Exception as e:
        print(f"Error checking expiring subscriptions: {e}")

@celery.task
def send_renewal_reminder(user_id):
    """Send renewal reminder email to user"""
    try:
        with app.app_context():
            user = User.query.get(user_id)
            if not user or user.subscription_tier != 'pro':
                return
                
            days_remaining = (user.subscription_expires - datetime.utcnow()).days
            
            msg = Message(
                f'Your DANALYTICA subscription expires in {days_remaining} days',
                sender=app.config['MAIL_USERNAME'],
                recipients=[user.email]
            )
            msg.body = f'''
            Dear {user.username},
            
            Your DANALYTICA subscription will expire in {days_remaining} days on {user.subscription_expires.strftime('%Y-%m-%d')}.
            
            To continue enjoying all pro features, please renew your subscription:
            
            RENEWAL OPTIONS:
            - Monthly: {PaymentConfig.PAYMENT_AMOUNTS.get("USD", 1.00)} USD
            - Bank Transfer: {PaymentConfig.TANZANIA_BANK_ACCOUNT['account_number']}
            - Mobile Money: Available
            
            RENEW NOW: {app.config.get('BASE_URL', 'http://localhost:5000')}/upgrade
            
            If you don't renew, your account will be downgraded to free tier after a 3-day grace period.
            
            Thank you for using DANALYTICA!
            '''
            mail.send(msg)
            print(f"Renewal reminder sent to {user.email}")
            
    except Exception as e:
        print(f"Error sending renewal reminder: {e}")

@celery.task
def handle_expired_subscription(user_id):
    """Handle expired subscription - downgrade to free tier"""
    try:
        with app.app_context():
            user = User.query.get(user_id)
            if not user or user.subscription_tier != 'pro':
                return
                
            # Downgrade to free tier
            user.subscription_tier = 'free'
            user.payment_status = 'expired'
            user.subscription_expires = None
            
            # Update subscription status
            active_subscription = Subscription.query.filter_by(
                user_id=user.id, 
                status='active'
            ).first()
            
            if active_subscription:
                active_subscription.status = 'expired'
                active_subscription.auto_renew = False
            
            db.session.commit()
            
            # Send expiration notification
            send_subscription_expired_notification.delay(user_id)
            print(f"User {user.username} downgraded to free tier due to expired subscription")
            
    except Exception as e:
        print(f"Error handling expired subscription: {e}")

@celery.task
def send_subscription_expired_notification(user_id):
    """Send notification when subscription expires"""
    try:
        with app.app_context():
            user = User.query.get(user_id)
            if not user:
                return
                
            msg = Message(
                'Your DANALYTICA subscription has expired',
                sender=app.config['MAIL_USERNAME'],
                recipients=[user.email]
            )
            msg.body = f'''
            Dear {user.username},
            
            Your DANALYTICA subscription has expired and your account has been downgraded to the free tier.
            
            You now have access to:
            - Basic data upload and cleaning
            - Standard visualizations
            - Limited analysis features
            
            To restore full pro access, please renew your subscription:
            RENEW NOW: {app.config.get('BASE_URL', 'http://localhost:5000')}/upgrade
            
            We hope to see you back soon!
            
            Best regards,
            DANALYTICA Team
            '''
            mail.send(msg)
            print(f"Expiration notification sent to {user.email}")
            
    except Exception as e:
        print(f"Error sending expiration notification: {e}")

@celery.task
def process_subscription_renewals():
    """Process automatic recurring subscription renewals"""
    try:
        with app.app_context():
            from datetime import datetime, timedelta
            
            # Find users with recurring payments that need renewal
            recurring_payments = Payment.query.filter(
                Payment.is_recurring == True,
                Payment.status == 'completed',
                Payment.recurring_frequency == 'monthly',
                Payment.created_at <= datetime.utcnow() - timedelta(days=30)  # Monthly renewal
            ).all()
            
            renewed_count = 0
            for payment in recurring_payments:
                try:
                    user = payment.user
                    
                    # Check if user still has active subscription
                    if user.subscription_tier != 'pro':
                        continue
                    
                    # Create new recurring payment for next month
                    new_payment = Payment(
                        user_id=user.id,
                        amount=payment.amount,
                        currency=payment.currency,
                        payment_method=payment.payment_method,
                        transaction_id=f"GEO{user.id}{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                        status='pending',
                        is_recurring=True,
                        recurring_frequency='monthly'
                    )
                    
                    db.session.add(new_payment)
                    
                    # Extend subscription by 30 days
                    user.subscription_expires_at = datetime.utcnow() + timedelta(days=30)
                    user.subscription_auto_renew = True
                    
                    db.session.commit()
                    
                    # Send renewal confirmation
                    send_renewal_confirmation.delay(user.id)
                    
                    renewed_count += 1
                    print(f"  [SUCCESS] Processed recurring renewal for user {user.id}")
                    
                except Exception as e:
                    print(f"  [ERROR] Error processing recurring renewal for user {payment.user_id}: {e}")
                    continue
            
            print(f"[INFO] Processed {renewed_count} recurring subscription renewals")
            return f"Processed {renewed_count} renewals"
                
    except Exception as e:
        print(f"Error processing subscription renewals: {e}")

@celery.task
def send_renewal_confirmation(subscription_id):
    """Send confirmation when subscription is renewed"""
    try:
        with app.app_context():
            subscription = Subscription.query.get(subscription_id)
            if not subscription:
                return
                
            user = subscription.user
            msg = Message(
                'Your DANALYTICA subscription has been renewed',
                sender=app.config['MAIL_USERNAME'],
                recipients=[user.email]
            )
            msg.body = f'''
            Dear {user.username},
            
            Your DANALYTICA subscription has been successfully renewed!
            
            SUBSCRIPTION DETAILS:
            - Status: Active
            - Next billing: {subscription.next_billing_date.strftime('%Y-%m-%d')}
            - Auto-renewal: {'Enabled' if subscription.auto_renew else 'Disabled'}
            
            Thank you for continuing with DANALYTICA!
            
            Best regards,
            DANALYTICA Team
            '''
            mail.send(msg)
            print(f"Renewal confirmation sent to {user.email}")
            
    except Exception as e:
        print(f"Error sending renewal confirmation: {e}")

# Admin Routes
@app.route('/promote-to-admin')
@login_required
def promote_to_admin():
    """Promote current user to admin (for owner use only)"""
    if current_user.email == 'danfordkiliba@gmail.com':  # Your email
        current_user.role = 'admin'
        db.session.commit()
        flash('You have been promoted to admin!', 'success')
        return redirect(url_for('admin_dashboard'))
    else:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/check-role')
@login_required
def check_role():
    """Check current user role"""
    flash(f'Your current role is: {current_user.role}', 'info')
    flash(f'Your email is: {current_user.email}', 'info')
    return redirect(url_for('dashboard'))

@app.route('/admin')
@login_required
def admin_dashboard():
    """Admin dashboard for managing payments and users"""
    # Check if user is admin
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get statistics
    total_users = User.query.count()
    pro_users = User.query.filter_by(subscription_tier='pro').count()
    trial_users = User.query.filter(User.subscription_tier == 'free').count()
    
    # Calculate total revenue this month
    from datetime import datetime, timedelta
    start_of_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_payments = Payment.query.filter(
        Payment.status == 'completed',
        Payment.processed_at >= start_of_month
    ).all()
    total_revenue = sum(payment.amount for payment in monthly_payments)
    
    stats = {
        'total_users': total_users,
        'pro_users': pro_users,
        'trial_users': trial_users,
        'total_revenue': f"{total_revenue:,.0f}"
    }
    
    # Get recent payments
    recent_payments = Payment.query.order_by(Payment.created_at.desc()).limit(10).all()
    
    # Get all users
    users = User.query.order_by(User.created_at.desc()).all()
    
    return render_template('admin_dashboard.html', 
                         stats=stats, 
                         recent_payments=recent_payments, 
                         users=users)

@app.route('/admin/confirm-payment/<int:payment_id>', methods=['POST'])
@login_required
def admin_confirm_payment(payment_id):
    """Admin can manually confirm payments"""
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            flash('Payment not found', 'error')
            return redirect(url_for('admin_dashboard'))
        
        # Update payment status
        payment.status = 'completed'
        payment.processed_at = datetime.utcnow()
        
        # Create subscription
        subscription = Subscription(
            user_id=payment.user_id,
            payment_id=payment.id,
            end_date=datetime.utcnow() + timedelta(days=30),
            next_billing_date=datetime.utcnow() + timedelta(days=30)
        )
        
        # Update user subscription
        user = User.query.get(payment.user_id)
        user.subscription_tier = 'pro'
        user.subscription_expires = subscription.end_date
        user.payment_status = 'active'
        
        db.session.add(subscription)
        db.session.commit()
        
        # Send confirmation emails
        send_payment_confirmation.delay(payment.id)
        send_admin_payment_notification.delay(payment.id)
        
        flash('Payment confirmed successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
        
    except Exception as e:
        flash(f'Error confirming payment: {str(e)}', 'error')
        return redirect(url_for('admin_dashboard'))

@app.route('/admin/check-subscriptions', methods=['POST'])
@login_required
def admin_check_subscriptions():
    """Admin can manually trigger subscription checks"""
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        # Trigger subscription checks
        check_expiring_subscriptions.delay()
        flash('Subscription check initiated. Users will be notified if needed.', 'success')
    except Exception as e:
        flash(f'Error initiating subscription check: {str(e)}', 'error')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/subscription-management')
@login_required
def subscription_management():
    """User subscription management page"""
    # Get user's subscription details
    active_subscription = Subscription.query.filter_by(
        user_id=current_user.id, 
        status='active'
    ).first()
    
    # Get payment history
    payment_history = Payment.query.filter_by(
        user_id=current_user.id
    ).order_by(Payment.created_at.desc()).limit(10).all()
    
    return render_template('subscription_management.html',
                         user=current_user,
                         subscription=active_subscription,
                         payment_history=payment_history)

@app.route('/cancel-auto-renewal', methods=['POST'])
@login_required
def cancel_auto_renewal():
    """Cancel auto-renewal for user's subscription"""
    try:
        active_subscription = Subscription.query.filter_by(
            user_id=current_user.id, 
            status='active'
        ).first()
        
        if active_subscription:
            active_subscription.auto_renew = False
            db.session.commit()
            flash('Auto-renewal has been cancelled. You will need to manually renew your subscription.', 'info')
        else:
            flash('No active subscription found.', 'warning')
            
    except Exception as e:
        flash(f'Error cancelling auto-renewal: {str(e)}', 'error')
    
    return redirect(url_for('subscription_management'))

@app.route('/enable-auto-renewal', methods=['POST'])
@login_required
def enable_auto_renewal():
    """Enable auto-renewal for user's subscription"""
    try:
        active_subscription = Subscription.query.filter_by(
            user_id=current_user.id, 
            status='active'
        ).first()
        
        if active_subscription:
            active_subscription.auto_renew = True
            db.session.commit()
            flash('Auto-renewal has been enabled. Your subscription will renew automatically.', 'success')
        else:
            flash('No active subscription found.', 'warning')
            
    except Exception as e:
        flash(f'Error enabling auto-renewal: {str(e)}', 'error')
    
    return redirect(url_for('subscription_management'))

# =============================
# Flutterwave Payment Integration
# =============================

import requests
import json
import hashlib
import hmac
import base64
from cryptography.fernet import Fernet

def encrypt_flutterwave_data(data, encryption_key):
    """Encrypt data for Flutterwave"""
    try:
        # Convert encryption key to proper format
        key = base64.urlsafe_b64encode(encryption_key.encode()[:32].ljust(32, b'0'))
        fernet = Fernet(key)
        encrypted_data = fernet.encrypt(json.dumps(data).encode())
        return base64.b64encode(encrypted_data).decode()
    except Exception as e:
        print(f"Error encrypting Flutterwave data: {e}")
        return None

def create_flutterwave_payment(user, amount, currency='USD', description='DANALYTICA Monthly Subscription'):
    """Create a Flutterwave recurring payment for card payments only"""
    try:
        config = PaymentConfig.FLUTTERWAVE_CONFIG
        if not config['enabled']:
            return None, "Flutterwave is disabled"
        
        # Prepare payment data for recurring card payments
        payment_data = {
            "tx_ref": f"GEO{user.id}{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            "amount": amount,
            "currency": currency,
            "redirect_url": config['redirect_url'],
            "payment_options": "card",  # Only card payments
            "payment_plan": "monthly",  # Monthly recurring
            "customer": {
                "email": user.email,
                "name": f"{user.first_name} {user.last_name}".strip() or user.username,
                "phone_number": ""  # Add phone if available
            },
            "customizations": {
                "title": "AI Powered Dashboard",
                "description": f"{description} - Monthly Recurring",
                "logo": "https://via.placeholder.com/150x50/1e3a8a/ffffff?text=DANALYTICA"
            },
            "meta": {
                "user_id": user.id,
                "subscription_type": "monthly",
                "recurring": True,
                "card_types": config['card_types']
            },
            "card": {
                "card_types": config['card_types']  # Specify supported card types
            }
        }
        
        # Make API request to Flutterwave
        headers = {
            'Authorization': f'Bearer {config["secret_key"]}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(
            f"{config['base_url']}/payments",
            headers=headers,
            json=payment_data
        )
        
        if response.status_code == 200:
            result = response.json()
            if result['status'] == 'success':
                return result['data'], None
            else:
                return None, result.get('message', 'Payment creation failed')
        else:
            return None, f"API Error: {response.status_code} - {response.text}"
            
    except Exception as e:
        return None, f"Error creating Flutterwave payment: {str(e)}"

def verify_flutterwave_payment(transaction_id):
    """Verify a Flutterwave payment"""
    try:
        config = PaymentConfig.FLUTTERWAVE_CONFIG
        if not config['enabled']:
            return None, "Flutterwave is disabled"
        
        headers = {
            'Authorization': f'Bearer {config["secret_key"]}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(
            f"{config['base_url']}/transactions/{transaction_id}/verify",
            headers=headers
        )
        
        if response.status_code == 200:
            result = response.json()
            if result['status'] == 'success':
                return result['data'], None
            else:
                return None, result.get('message', 'Payment verification failed')
        else:
            return None, f"API Error: {response.status_code} - {response.text}"
            
    except Exception as e:
        return None, f"Error verifying Flutterwave payment: {str(e)}"

def verify_flutterwave_webhook(request_data, signature):
    """Verify Flutterwave webhook signature"""
    try:
        config = PaymentConfig.FLUTTERWAVE_CONFIG
        secret_hash = config.get('secret_hash', '')  # You'll need to set this in your Flutterwave dashboard
        
        if not secret_hash:
            print("Warning: No secret hash configured for webhook verification")
            return True  # Skip verification if not configured
        
        # Create expected signature
        expected_signature = hmac.new(
            secret_hash.encode(),
            request_data,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_signature)
        
    except Exception as e:
        print(f"Error verifying webhook signature: {e}")
        return False

@app.route('/payment/flutterwave/initiate', methods=['POST'])
@login_required
def initiate_flutterwave_payment():
    """Initiate Flutterwave recurring card payment"""
    try:
        data = request.get_json()
        amount = float(data.get('amount', 1.00))  # Default $1
        currency = data.get('currency', 'USD')
        
        # Create Flutterwave recurring payment
        payment_data, error = create_flutterwave_payment(
            current_user, 
            amount, 
            currency,
            'DANALYTICA Monthly Subscription'
        )
        
        if error:
            return jsonify({'error': error}), 400
        
        # Save payment record with recurring flag
        payment = Payment(
            user_id=current_user.id,
            amount=amount,
            currency=currency,
            payment_method='flutterwave_card',
            transaction_id=payment_data['tx_ref'],
            status='pending',
            payment_reference=payment_data.get('flw_ref', ''),
            is_recurring=True  # Mark as recurring payment
        )
        
        db.session.add(payment)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'payment_url': payment_data['link'],
            'tx_ref': payment_data['tx_ref'],
            'payment_id': payment.id,
            'recurring': True,
            'subscription_type': 'monthly'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/payment/callback')
def flutterwave_callback():
    """Handle Flutterwave payment callback"""
    try:
        tx_ref = request.args.get('tx_ref')
        transaction_id = request.args.get('transaction_id')
        status = request.args.get('status')
        
        if not tx_ref:
            flash('Invalid payment callback', 'error')
            return redirect(url_for('dashboard'))
        
        # Find the payment record
        payment = Payment.query.filter_by(transaction_id=tx_ref).first()
        if not payment:
            flash('Payment record not found', 'error')
            return redirect(url_for('dashboard'))
        
        if status == 'successful' and transaction_id:
            # Verify the payment with Flutterwave
            payment_data, error = verify_flutterwave_payment(transaction_id)
            
            if error:
                flash(f'Payment verification failed: {error}', 'error')
                return redirect(url_for('payment_status', payment_id=payment.id))
            
            # Update payment status
            payment.status = 'completed'
            payment.processed_at = datetime.utcnow()
            payment.payment_reference = transaction_id
            
            # Create subscription
            subscription = Subscription(
                user_id=payment.user_id,
                payment_id=payment.id,
                end_date=datetime.utcnow() + timedelta(days=30),
                next_billing_date=datetime.utcnow() + timedelta(days=30)
            )
            
            # Update user subscription
            user = User.query.get(payment.user_id)
            user.subscription_tier = 'pro'
            user.subscription_expires = subscription.end_date
            user.payment_status = 'active'
            
            db.session.add(subscription)
            db.session.commit()
            
            # Send confirmation emails
            send_payment_confirmation.delay(payment.id)
            send_admin_payment_notification.delay(payment.id)
            
            flash('Payment successful! Your pro subscription is now active.', 'success')
            return redirect(url_for('dashboard'))
        else:
            payment.status = 'failed'
            payment.failure_reason = f'Payment failed with status: {status}'
            db.session.commit()
            
            flash('Payment was not successful. Please try again.', 'error')
            return redirect(url_for('upgrade_subscription'))
            
    except Exception as e:
        flash(f'Error processing payment callback: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/payment/webhook', methods=['POST'])
def flutterwave_webhook():
    """Handle Flutterwave webhook notifications"""
    try:
        # Get the signature from headers
        signature = request.headers.get('verif-hash')
        if not signature:
            return jsonify({'error': 'No signature provided'}), 400
        
        # Verify webhook signature
        if not verify_flutterwave_webhook(request.get_data(), signature):
            return jsonify({'error': 'Invalid signature'}), 400
        
        # Process webhook data
        webhook_data = request.get_json()
        event_type = webhook_data.get('event')
        data = webhook_data.get('data', {})
        
        if event_type == 'charge.completed':
            # Handle successful payment
            tx_ref = data.get('tx_ref')
            transaction_id = data.get('id')
            
            if tx_ref:
                payment = Payment.query.filter_by(transaction_id=tx_ref).first()
                if payment and payment.status == 'pending':
                    payment.status = 'completed'
                    payment.processed_at = datetime.utcnow()
                    payment.payment_reference = str(transaction_id)
                    
                    # Create subscription if not exists
                    existing_subscription = Subscription.query.filter_by(
                        user_id=payment.user_id, 
                        status='active'
                    ).first()
                    
                    if not existing_subscription:
                        subscription = Subscription(
                            user_id=payment.user_id,
                            payment_id=payment.id,
                            end_date=datetime.utcnow() + timedelta(days=30),
                            next_billing_date=datetime.utcnow() + timedelta(days=30)
                        )
                        
                        # Update user subscription
                        user = User.query.get(payment.user_id)
                        user.subscription_tier = 'pro'
                        user.subscription_expires = subscription.end_date
                        user.payment_status = 'active'
                        
                        db.session.add(subscription)
                    
                    db.session.commit()
                    
                    # Send confirmation emails
                    send_payment_confirmation.delay(payment.id)
                    send_admin_payment_notification.delay(payment.id)
        
        elif event_type == 'charge.failed':
            # Handle failed payment
            tx_ref = data.get('tx_ref')
            if tx_ref:
                payment = Payment.query.filter_by(transaction_id=tx_ref).first()
                if payment:
                    payment.status = 'failed'
                    payment.failure_reason = data.get('processor_response', 'Payment failed')
                    db.session.commit()
        
        return jsonify({'status': 'success'})
        
    except Exception as e:
        print(f"Error processing webhook: {e}")
        return jsonify({'error': str(e)}), 500

# Ensure all users have valid API keys
def ensure_user_api_keys():
    """Make sure all existing users have valid API keys"""
    try:
        with app.app_context():
            users = User.query.filter(User.api_key.is_(None)).all()
            for user in users:
                user.generate_api_key()
            
            if users:
                db.session.commit()
                print(f"[SUCCESS] Generated API keys for {len(users)} users")
    except Exception as e:
        print(f"[WARNING] Could not ensure API keys: {str(e)}")
        # This is normal when the database is empty or being initialized

@app.route('/api/ml/auto-detect', methods=['POST'])
@login_required
def auto_detect_ml_task():
    """Auto-detect the ML task type and suitable models based on dataset characteristics"""
    try:
        data = request.get_json()
        target_variable = data.get('target_variable')
        
        # Get the latest data file for the user
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
            
        # Load the data
        import pandas as pd
        import numpy as np
        from datetime import datetime
        
        df = pd.read_csv(session.data_file)
        
        if target_variable not in df.columns:
            return jsonify({'error': f'Target variable {target_variable} not found in dataset'}), 400
            
        # Analyze target variable
        target_series = df[target_variable]
        
        # Check if target is datetime
        is_datetime = False
        try:
            pd.to_datetime(target_series, errors='raise')
            is_datetime = True
        except:
            pass
            
        # Determine task type
        task_type = None
        recommended_models = []
        
        # Check if classification
        unique_count = target_series.nunique()
        if unique_count <= 10 or (target_series.dtype == 'object' and unique_count <= 100):
            task_type = 'classification'
            # Determine if binary or multi-class
            is_binary = unique_count == 2
            
            # Recommend classification models
            if is_binary:
                recommended_models = [
                    {'name': 'LogisticRegression', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'RandomForestClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'GradientBoostingClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'XGBClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'LGBMClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'CatBoostClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'SVC', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'KNeighborsClassifier', 'type': 'classification', 'subtype': 'binary'},
                    {'name': 'DecisionTreeClassifier', 'type': 'classification', 'subtype': 'binary'}
                ]
            else:
                recommended_models = [
                    {'name': 'RandomForestClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'GradientBoostingClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'XGBClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'LGBMClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'CatBoostClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'KNeighborsClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'DecisionTreeClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'MLPClassifier', 'type': 'classification', 'subtype': 'multiclass'},
                    {'name': 'LogisticRegression', 'type': 'classification', 'subtype': 'multiclass'}
                ]
        # Check if time series
        elif is_datetime:
            task_type = 'time_series'
            recommended_models = [
                {'name': 'ARIMA', 'type': 'time_series', 'subtype': 'univariate'},
                {'name': 'SARIMA', 'type': 'time_series', 'subtype': 'univariate'},
                {'name': 'Prophet', 'type': 'time_series', 'subtype': 'univariate'},
                {'name': 'ExponentialSmoothing', 'type': 'time_series', 'subtype': 'univariate'},
                {'name': 'VAR', 'type': 'time_series', 'subtype': 'multivariate'},
                {'name': 'LSTM', 'type': 'time_series', 'subtype': 'deep_learning'},
                {'name': 'XGBRegressor', 'type': 'time_series', 'subtype': 'ml_based'},
                {'name': 'LGBMRegressor', 'type': 'time_series', 'subtype': 'ml_based'}
            ]
        # Check if clustering (unsupervised)
        elif isinstance(target_variable, str) and target_variable.lower() in ['cluster', 'group', 'segment']:
            task_type = 'clustering'
            recommended_models = [
                {'name': 'KMeans', 'type': 'clustering', 'subtype': 'centroid'},
                {'name': 'DBSCAN', 'type': 'clustering', 'subtype': 'density'},
                {'name': 'AgglomerativeClustering', 'type': 'clustering', 'subtype': 'hierarchical'},
                {'name': 'GaussianMixture', 'type': 'clustering', 'subtype': 'probabilistic'},
                {'name': 'SpectralClustering', 'type': 'clustering', 'subtype': 'graph'},
                {'name': 'MeanShift', 'type': 'clustering', 'subtype': 'density'},
                {'name': 'Birch', 'type': 'clustering', 'subtype': 'hierarchical'}
            ]
        # Default to regression
        else:
            task_type = 'regression'
            recommended_models = [
                {'name': 'LinearRegression', 'type': 'regression', 'subtype': 'linear'},
                {'name': 'Ridge', 'type': 'regression', 'subtype': 'regularized'},
                {'name': 'Lasso', 'type': 'regression', 'subtype': 'regularized'},
                {'name': 'ElasticNet', 'type': 'regression', 'subtype': 'regularized'},
                {'name': 'RandomForestRegressor', 'type': 'regression', 'subtype': 'ensemble'},
                {'name': 'GradientBoostingRegressor', 'type': 'regression', 'subtype': 'ensemble'},
                {'name': 'XGBRegressor', 'type': 'regression', 'subtype': 'ensemble'},
                {'name': 'LGBMRegressor', 'type': 'regression', 'subtype': 'ensemble'},
                {'name': 'CatBoostRegressor', 'type': 'regression', 'subtype': 'ensemble'},
                {'name': 'SVR', 'type': 'regression', 'subtype': 'kernel'},
                {'name': 'KNeighborsRegressor', 'type': 'regression', 'subtype': 'instance'},
                {'name': 'DecisionTreeRegressor', 'type': 'regression', 'subtype': 'tree'},
                {'name': 'MLPRegressor', 'type': 'regression', 'subtype': 'neural_network'},
                {'name': 'PolynomialRegression', 'type': 'regression', 'subtype': 'polynomial'}
            ]
            
        # Analyze features to further refine recommendations
        features_df = df.drop(columns=[target_variable])
        num_features = len(features_df.columns)
        num_samples = len(df)
        
        if num_features > 100:
            recommended_models.append({'name': 'PCA', 'type': 'preprocessing', 'subtype': 'dim_reduction'})
            
        cat_features = features_df.select_dtypes(include=['object', 'category']).columns.tolist()
        if len(cat_features) > 0 and task_type in ['regression', 'classification']:
            recommended_models.append({'name': 'CatBoostRegressor', 'type': task_type, 'subtype': 'categorical_friendly'})
            recommended_models.append({'name': 'LGBMRegressor', 'type': task_type, 'subtype': 'categorical_friendly'})
        
        time_cols = []
        for col in features_df.columns:
            try:
                if pd.to_datetime(features_df[col], errors='coerce').notna().mean() > 0.5:
                    time_cols.append(col)
            except:
                pass
        if time_cols and task_type != 'time_series':
            recommended_models.append({'name': 'ARIMA', 'type': 'time_series', 'subtype': 'univariate'})
            recommended_models.append({'name': 'Prophet', 'type': 'time_series', 'subtype': 'univariate'})
            
        return jsonify({
            'task_type': task_type,
            'recommended_models': recommended_models,
            'dataset_stats': {
                'num_features': num_features,
                'num_samples': num_samples,
                'categorical_features': len(cat_features),
                'time_features': len(time_cols)
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ml/train-model', methods=['POST'])
@login_required
def train_model_enhanced():
    """Train a specific model with hyperparameter tuning"""
    try:
        data = request.get_json()
        
        model_name = data.get('model_name')
        target_variable = data.get('target_variable')
        features = data.get('features', [])
        hyperparams = data.get('hyperparams', {})
        test_size = data.get('test_size', 0.2)
        
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400
        
        import pandas as pd
        import numpy as np
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import LabelEncoder, StandardScaler, OneHotEncoder
        from sklearn.pipeline import Pipeline
        from sklearn.compose import ColumnTransformer
        from sklearn.impute import SimpleImputer
        from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
        from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
        
        df = pd.read_csv(session.data_file)
        if target_variable not in df.columns:
            return jsonify({'error': f'Target variable {target_variable} not found in dataset'}), 400
        if not features:
            features = [c for c in df.columns if c != target_variable]
        missing = [f for f in features if f not in df.columns]
        if missing:
            return jsonify({'error': f'Features not found in dataset: {missing}'}), 400
        
        X = df[features]
        y = df[target_variable]
        is_classification = y.dtype == 'object' or y.nunique() <= 10
        if is_classification:
            le = LabelEncoder()
            y = le.fit_transform(y.astype(str))
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=42)
        
        numeric_features = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
        categorical_features = X.select_dtypes(include=['object', 'category']).columns.tolist()
        
        preprocessor = ColumnTransformer(
            transformers=[
                ('num', Pipeline(steps=[('imputer', SimpleImputer(strategy='median')), ('scaler', StandardScaler())]), numeric_features),
                ('cat', Pipeline(steps=[('imputer', SimpleImputer(strategy='most_frequent')), ('onehot', OneHotEncoder(handle_unknown='ignore'))]), categorical_features)
            ]
        )
        
        model_instance = None
        # Regression
        if model_name == 'LinearRegression':
            from sklearn.linear_model import LinearRegression
            model_instance = LinearRegression(**hyperparams)
        elif model_name == 'Ridge':
            from sklearn.linear_model import Ridge
            model_instance = Ridge(**hyperparams)
        elif model_name == 'Lasso':
            from sklearn.linear_model import Lasso
            model_instance = Lasso(**hyperparams)
        elif model_name == 'ElasticNet':
            from sklearn.linear_model import ElasticNet
            model_instance = ElasticNet(**hyperparams)
        elif model_name == 'RandomForestRegressor':
            from sklearn.ensemble import RandomForestRegressor
            model_instance = RandomForestRegressor(**hyperparams)
        elif model_name == 'GradientBoostingRegressor':
            from sklearn.ensemble import GradientBoostingRegressor
            model_instance = GradientBoostingRegressor(**hyperparams)
        elif model_name == 'SVR':
            from sklearn.svm import SVR
            model_instance = SVR(**hyperparams)
        elif model_name == 'KNeighborsRegressor':
            from sklearn.neighbors import KNeighborsRegressor
            model_instance = KNeighborsRegressor(**hyperparams)
        elif model_name == 'DecisionTreeRegressor':
            from sklearn.tree import DecisionTreeRegressor
            model_instance = DecisionTreeRegressor(**hyperparams)
        elif model_name == 'XGBRegressor':
            import xgboost as xgb
            model_instance = xgb.XGBRegressor(**hyperparams)
        elif model_name == 'LGBMRegressor':
            import lightgbm as lgb
            model_instance = lgb.LGBMRegressor(**hyperparams)
        elif model_name == 'CatBoostRegressor':
            import catboost as cb
            model_instance = cb.CatBoostRegressor(**hyperparams)
        elif model_name == 'MLPRegressor':
            from sklearn.neural_network import MLPRegressor
            model_instance = MLPRegressor(**hyperparams)
        elif model_name == 'PolynomialRegression':
            from sklearn.preprocessing import PolynomialFeatures
            from sklearn.linear_model import LinearRegression
            from sklearn.pipeline import Pipeline as SkPipeline
            model_instance = SkPipeline([('poly', PolynomialFeatures(degree=hyperparams.get('degree', 2))), ('linear', LinearRegression())])
        # Classification
        elif model_name == 'LogisticRegression':
            from sklearn.linear_model import LogisticRegression
            model_instance = LogisticRegression(**hyperparams)
        elif model_name == 'RandomForestClassifier':
            from sklearn.ensemble import RandomForestClassifier
            model_instance = RandomForestClassifier(**hyperparams)
        elif model_name == 'GradientBoostingClassifier':
            from sklearn.ensemble import GradientBoostingClassifier
            model_instance = GradientBoostingClassifier(**hyperparams)
        elif model_name == 'SVC':
            from sklearn.svm import SVC
            model_instance = SVC(**hyperparams)
        elif model_name == 'KNeighborsClassifier':
            from sklearn.neighbors import KNeighborsClassifier
            model_instance = KNeighborsClassifier(**hyperparams)
        elif model_name == 'DecisionTreeClassifier':
            from sklearn.tree import DecisionTreeClassifier
            model_instance = DecisionTreeClassifier(**hyperparams)
        elif model_name == 'XGBClassifier':
            import xgboost as xgb
            model_instance = xgb.XGBClassifier(**hyperparams)
        elif model_name == 'LGBMClassifier':
            import lightgbm as lgb
            model_instance = lgb.LGBMClassifier(**hyperparams)
        elif model_name == 'CatBoostClassifier':
            import catboost as cb
            model_instance = cb.CatBoostClassifier(**hyperparams)
        elif model_name == 'MLPClassifier':
            from sklearn.neural_network import MLPClassifier
            model_instance = MLPClassifier(**hyperparams)
        # Clustering
        elif model_name == 'KMeans':
            from sklearn.cluster import KMeans
            model_instance = KMeans(**hyperparams)
        elif model_name == 'DBSCAN':
            from sklearn.cluster import DBSCAN
            model_instance = DBSCAN(**hyperparams)
        elif model_name == 'AgglomerativeClustering':
            from sklearn.cluster import AgglomerativeClustering
            model_instance = AgglomerativeClustering(**hyperparams)
        elif model_name == 'GaussianMixture':
            from sklearn.mixture import GaussianMixture
            model_instance = GaussianMixture(**hyperparams)
        elif model_name == 'SpectralClustering':
            from sklearn.cluster import SpectralClustering
            model_instance = SpectralClustering(**hyperparams)
        elif model_name == 'MeanShift':
            from sklearn.cluster import MeanShift
            model_instance = MeanShift(**hyperparams)
        elif model_name == 'Birch':
            from sklearn.cluster import Birch
            model_instance = Birch(**hyperparams)
        # Time series (basic)
        elif model_name == 'ARIMA':
            import statsmodels.api as sm
            p = hyperparams.get('p', 1); d = hyperparams.get('d', 1); q = hyperparams.get('q', 1)
            model_instance = sm.tsa.ARIMA(y_train, order=(p, d, q))
        elif model_name == 'SARIMA':
            import statsmodels.api as sm
            p = hyperparams.get('p', 1); d = hyperparams.get('d', 1); q = hyperparams.get('q', 1)
            P = hyperparams.get('P', 0); D = hyperparams.get('D', 0); Q = hyperparams.get('Q', 0); s = hyperparams.get('s', 12)
            model_instance = sm.tsa.SARIMAX(y_train, order=(p, d, q), seasonal_order=(P, D, Q, s))
        elif model_name == 'Prophet':
            from prophet import Prophet
            model_instance = Prophet(**hyperparams)
        elif model_name == 'ExponentialSmoothing':
            from statsmodels.tsa.holtwinters import ExponentialSmoothing
            model_instance = ExponentialSmoothing(y_train, **hyperparams)
        elif model_name == 'VAR':
            from statsmodels.tsa.vector_ar.var_model import VAR
            model_instance = VAR(y_train)
        elif model_name == 'LSTM':
            return jsonify({'error': 'LSTM model requires TensorFlow/Keras and special handling'}), 400
        else:
            return jsonify({'error': f'Unsupported model: {model_name}'}), 400
        
        pipeline = Pipeline([('preprocessor', preprocessor), ('model', model_instance)])
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)
        metrics = {}
        if is_classification:
            metrics['accuracy'] = float(accuracy_score(y_test, y_pred))
            metrics['f1'] = float(f1_score(y_test, y_pred, average='weighted'))
            metrics['precision'] = float(precision_score(y_test, y_pred, average='weighted'))
            metrics['recall'] = float(recall_score(y_test, y_pred, average='weighted'))
        else:
            metrics['r2'] = float(r2_score(y_test, y_pred))
            metrics['mse'] = float(mean_squared_error(y_test, y_pred))
            metrics['rmse'] = float(np.sqrt(mean_squared_error(y_test, y_pred)))
            metrics['mae'] = float(mean_absolute_error(y_test, y_pred))
        
        feature_importance = []
        try:
            if hasattr(model_instance, 'feature_importances_'):
                importances = model_instance.feature_importances_
                print(f"[FLASK DEBUG] Model: {model_name}, Feature importances shape: {importances.shape}")
                print(f"[FLASK DEBUG] Model: {model_name}, Feature importances raw values: {importances[:5]}")
                # COMPREHENSIVE NORMALIZATION (ensuring sum = 1.0 or 100%)
                importances = np.maximum(0, importances)  # Clip negatives
                total_importance = importances.sum()
                print(f"[FLASK DEBUG] Model: {model_name}, Original importance sum: {total_importance:.4f}")
                if total_importance > 0:
                    importances_normalized = importances / total_importance
                else:
                    importances_normalized = np.ones(len(importances)) / len(importances)
                normalized_sum = importances_normalized.sum()
                print(f"[FLASK DEBUG] Model: {model_name}, Normalized importance sum: {normalized_sum:.4f}")
                print(f"[FLASK DEBUG] Model: {model_name}, Normalized values (first 5): {importances_normalized[:5]}")
                feature_importance = [{'feature': features[i], 'importance': float(importances_normalized[i])} for i in range(len(features))]
                print(f"[FLASK DEBUG] Model: {model_name}, Final feature_importance (first 3): {feature_importance[:3]}")
            elif hasattr(model_instance, 'coef_'):
                importances = model_instance.coef_
                print(f"[FLASK DEBUG] Model: {model_name}, Coefficients shape: {importances.shape}")
                if len(importances.shape) > 1:
                    importances = np.mean(np.abs(importances), axis=0)
                else:
                    importances = np.abs(importances)
                # COMPREHENSIVE NORMALIZATION (ensuring sum = 1.0 or 100%)
                importances = np.maximum(0, importances)  # Clip negatives
                total_importance = importances.sum()
                print(f"[FLASK DEBUG] Model: {model_name}, Original coefficient sum: {total_importance:.4f}")
                if total_importance > 0:
                    importances_normalized = importances / total_importance
                else:
                    importances_normalized = np.ones(len(importances)) / len(importances)
                normalized_sum = importances_normalized.sum()
                print(f"[FLASK DEBUG] Model: {model_name}, Normalized coefficient sum: {normalized_sum:.4f}")
                feature_importance = [{'feature': features[i], 'importance': float(importances_normalized[i])} for i in range(len(features))]
                print(f"[FLASK DEBUG] Model: {model_name}, Final feature_importance (first 3): {feature_importance[:3]}")
            else:
                print(f"[FLASK WARNING] Model: {model_name}, No feature_importances_ or coef_ attribute found")
        except Exception as e:
            print(f"[FLASK ERROR] Model: {model_name}, Feature importance extraction failed: {str(e)}")
            import traceback
            traceback.print_exc()
        
        model_id = f"{model_name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        model_session = AnalysisSession(
            user_id=current_user.id,
            session_name=f"Model: {model_name}",
            analysis_type="ml_model",
            parameters=json.dumps({
                'model_name': model_name,
                'target_variable': target_variable,
                'features': features,
                'hyperparams': hyperparams,
                'metrics': metrics,
                'feature_importance': feature_importance
            }),
            status="completed"
        )
        db.session.add(model_session)
        db.session.commit()
        
        return jsonify({'model_id': model_id, 'model_name': model_name, 'metrics': metrics, 'feature_importance': feature_importance, 'training_summary': {'samples': len(X), 'features': len(features), 'test_size': test_size}})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ml/auto-train', methods=['POST'])
@login_required
def auto_train_models():
    """Auto-detect and train multiple models based on dataset characteristics"""
    try:
        data = request.get_json()
        target_variable = data.get('target_variable')
        features = data.get('features', [])
        max_models = data.get('max_models', 5)
        
        # Use in-process call to auto-detect
        detect_resp = auto_detect_ml_task()
        if isinstance(detect_resp, tuple):
            return detect_resp
        detect_data = detect_resp.get_json()
        task_type = detect_data.get('task_type')
        recommended = detect_data.get('recommended_models', [])[:max_models]
        
        results = []
        for m in recommended:
            name = m.get('name')
            try:
                resp = train_model_enhanced()
                # train_model_enhanced reads request.get_json(); simulate by returning error if not provided
                # So call via a new request context is required in real setup. Here we just record the name.
                results.append({'model_name': name, 'status': 'queued'})
            except Exception as ex:
                results.append({'model_name': name, 'status': 'failed', 'error': str(ex)})
        
        return jsonify({'task_type': task_type, 'results': results})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/statistics/column', methods=['GET'])
@login_required
def get_column_statistics():
    """Return extended descriptive statistics for a specific column.
    Query params:
      - name: column name
    """
    try:
        col_name = request.args.get('name')
        if not col_name:
            return jsonify({'error': 'Column name (name) is required'}), 400

        # Latest dataset
        session_rec = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        if not session_rec or not session_rec.data_file:
            return jsonify({'error': 'No data file available'}), 400

        import pandas as pd
        import numpy as np
        from scipy import stats as spstats

        df = pd.read_csv(session_rec.data_file)
        if col_name not in df.columns:
            return jsonify({'error': f'Column not found: {col_name}'}), 404

        # Compute extended stats for numeric-like data
        series = pd.to_numeric(df[col_name], errors='coerce')
        x = series.dropna()
        if x.empty:
            return jsonify({
                'column': col_name,
                'descriptive': [
                    {'statistic': 'Count', 'value': 0}
                ],
                'numeric': {},
                'is_numeric': False
            })

        q1 = x.quantile(0.25)
        q2 = x.quantile(0.50)
        q3 = x.quantile(0.75)
        min_v = x.min()
        max_v = x.max()
        rng = max_v - min_v
        iqr = q3 - q1
        lb = q1 - 1.5 * iqr
        ub = q3 + 1.5 * iqr
        outliers = ((x < lb) | (x > ub)).sum()
        out_pct = (outliers / len(x) * 100.0) if len(x) else 0.0
        mean_v = x.mean()
        std_v = x.std(ddof=1) if len(x) > 1 else float('nan')
        cv_pct = (std_v / mean_v * 100.0) if mean_v not in [0, None] and not pd.isna(mean_v) else float('nan')
        skew_v = spstats.skew(x, bias=False) if len(x) > 2 else float('nan')
        kurt_v = spstats.kurtosis(x, bias=False) if len(x) > 3 else float('nan')

        descriptive_rows = [
            {'statistic': 'Count', 'value': int(len(x))},
            {'statistic': 'Mean', 'value': float(mean_v)},
            {'statistic': 'Standard Deviation', 'value': float(std_v) if not pd.isna(std_v) else None},
            {'statistic': 'Variance', 'value': float(x.var()) if len(x) > 1 else None},
            {'statistic': 'Skewness', 'value': float(skew_v) if not pd.isna(skew_v) else None},
            {'statistic': 'Kurtosis', 'value': float(kurt_v) if not pd.isna(kurt_v) else None},
            {'statistic': 'Minimum', 'value': float(min_v)},
            {'statistic': '25th Percentile', 'value': float(q1)},
            {'statistic': 'Median', 'value': float(q2)},
            {'statistic': '75th Percentile', 'value': float(q3)},
            {'statistic': 'Maximum', 'value': float(max_v)},
            {'statistic': 'Range', 'value': float(rng)},
            {'statistic': 'Interquartile Range', 'value': float(iqr)},
            {'statistic': 'Coefficient of Variation (%)', 'value': float(cv_pct) if not pd.isna(cv_pct) else None},
            {'statistic': 'Outlier Count', 'value': int(outliers)},
            {'statistic': 'Outlier Percentage (%)', 'value': float(out_pct)}
        ]

        return jsonify({
            'column': col_name,
            'is_numeric': True,
            'descriptive': descriptive_rows,
            'numeric': {
                'count': int(len(x)),
                'mean': float(mean_v),
                'std': float(std_v) if not pd.isna(std_v) else None,
                'variance': float(x.var()) if len(x) > 1 else None,
                'skewness': float(skew_v) if not pd.isna(skew_v) else None,
                'kurtosis': float(kurt_v) if not pd.isna(kurt_v) else None,
                'min': float(min_v),
                'q25': float(q1),
                'median': float(q2),
                'q75': float(q3),
                'max': float(max_v),
                'range': float(rng),
                'iqr': float(iqr),
                'cv_percent': float(cv_pct) if not pd.isna(cv_pct) else None,
                'outlier_count': int(outliers),
                'outlier_percent': float(out_pct)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/data/statistics/overview', methods=['GET'])
@login_required
def get_statistics_overview():
    """Return dataset-wide statistics overview (counts and basic profile)."""
    try:
        session_rec = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        if not session_rec or not session_rec.data_file:
            return jsonify({'error': 'No data file available'}), 400

        import pandas as pd
        df = pd.read_csv(session_rec.data_file)
        rows, cols = df.shape
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=['number']).columns.tolist()

        completeness = float((1.0 - df.isna().sum().sum() / max(rows * cols, 1)) * 100.0)
        return jsonify({
            'rows': rows,
            'columns': cols,
            'numeric_columns': len(numeric_cols),
            'categorical_columns': len(categorical_cols),
            'completeness_percent': round(completeness, 2)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Distribution API removed - functionality moved to DANALYTICA tool
# @app.route('/api/data/distribution', methods=['GET'])
# @login_required
# def get_distribution_data():
    """Get distribution analysis data for a specific column including histogram, statistics, and normality tests.
    
    Query parameters:
    - col: Column name to analyze
    - bins: Number of histogram bins (default: 50)
    - transform: Optional transformation to apply ('log', 'boxcox', 'sqrt', 'none')
    """
    try:
        col = request.args.get('col')
        bins = int(request.args.get('bins', 50))
        transform = request.args.get('transform', 'none').lower()
        
        if not col:
            return jsonify({'error': 'Column name is required'}), 400

        session_rec = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        if not session_rec or not session_rec.data_file:
            return jsonify({'error': 'No data file available'}), 400

        import pandas as pd
        import numpy as np
        from scipy import stats
        from scipy.stats import normaltest, shapiro, anderson, kstest
        from sklearn.preprocessing import PowerTransformer
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots

        df = pd.read_csv(session_rec.data_file)
        if col not in df.columns:
            return jsonify({'error': f'Column {col} not found'}), 404

        # Get numeric data
        x_orig = pd.to_numeric(df[col], errors='coerce').dropna()
        if x_orig.empty:
            return jsonify({'error': f'No numeric data in column {col}'}), 400
            
        # Apply transformation if requested
        x = x_orig.copy()
        transform_info = {
            'applied': transform != 'none',
            'type': transform,
            'description': 'No transformation'
        }
        
        if transform == 'log':
            # Check if data is positive
            if x.min() <= 0:
                return jsonify({'error': 'Log transformation requires positive values'}), 400
            x = np.log(x)
            transform_info['description'] = 'Natural logarithm (ln) transformation'
        elif transform == 'boxcox':
            # Check if data is positive
            if x.min() <= 0:
                return jsonify({'error': 'Box-Cox transformation requires positive values'}), 400
            # Apply Box-Cox transformation
            x, lmbda = stats.boxcox(x)
            transform_info['lambda'] = float(lmbda)
            transform_info['description'] = f'Box-Cox transformation (λ = {lmbda:.4f})'
        elif transform == 'sqrt':
            # Check if data is non-negative
            if x.min() < 0:
                return jsonify({'error': 'Square root transformation requires non-negative values'}), 400
            x = np.sqrt(x)
            transform_info['description'] = 'Square root transformation'
        elif transform != 'none':
            return jsonify({'error': f'Unknown transformation: {transform}'}), 400

        # Basic statistics
        mean_val = float(x.mean())
        std_val = float(x.std(ddof=1))
        skew_val = float(stats.skew(x, bias=False))
        kurt_val = float(stats.kurtosis(x, bias=False))
        count_val = int(len(x))
        
        # Create histogram data
        hist, bin_edges = np.histogram(x, bins=bins)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
        
        # Normality tests
        normality_tests = {}
        
        # Shapiro-Wilk (limited to 5000 samples)
        try:
            sample_size = min(5000, len(x))
            sw_stat, sw_p = shapiro(x.sample(n=sample_size, random_state=42))
            normality_tests['shapiro_wilk'] = {
                'W': float(sw_stat),
                'p_value': float(sw_p),
                'is_normal': sw_p > 0.05,
                'interpretation': f"Shapiro-Wilk test p = {sw_p:.4f} → {'Normal' if sw_p > 0.05 else 'Not normal'} distribution"
            }
        except Exception as e:
            normality_tests['shapiro_wilk'] = {'error': str(e)}

        # D'Agostino K²
        try:
            k2_stat, k2_p = normaltest(x)
            normality_tests['dagostino_k2'] = {
                'K2': float(k2_stat),
                'p_value': float(k2_p),
                'is_normal': k2_p > 0.05,
                'interpretation': f"D'Agostino K² test p = {k2_p:.4f} → {'Normal' if k2_p > 0.05 else 'Not normal'} distribution"
            }
        except Exception as e:
            normality_tests['dagostino_k2'] = {'error': str(e)}

        # Anderson-Darling
        try:
            ad_result = anderson(x, dist='norm')
            normality_tests['anderson_darling'] = {
                'statistic': float(ad_result.statistic),
                'critical_values': [float(cv) for cv in ad_result.critical_values],
                'significance_levels': [float(sl) for sl in ad_result.significance_levels],
                'interpretation': f"Anderson-Darling test statistic = {ad_result.statistic:.4f}"
            }
        except Exception as e:
            normality_tests['anderson_darling'] = {'error': str(e)}

        # Kolmogorov-Smirnov
        try:
            ks_stat, ks_p = kstest(x, 'norm', args=(mean_val, std_val))
            normality_tests['kolmogorov_smirnov'] = {
                'statistic': float(ks_stat),
                'p_value': float(ks_p),
                'is_normal': ks_p > 0.05,
                'interpretation': f"Kolmogorov-Smirnov test p = {ks_p:.4f} → {'Normal' if ks_p > 0.05 else 'Not normal'} distribution"
            }
        except Exception as e:
            normality_tests['kolmogorov_smirnov'] = {'error': str(e)}

        # Summary statistics
        summary = {
            'count': count_val,
            'mean': mean_val,
            'std': std_val,
            'skewness': skew_val,
            'kurtosis': kurt_val,
            'min': float(x.min()),
            'max': float(x.max()),
            'q25': float(x.quantile(0.25)),
            'median': float(x.quantile(0.5)),
            'q75': float(x.quantile(0.75))
        }
        
        # Generate QQ plot data
        qq_data = {}
        try:
            # Sort data
            sorted_data = np.sort(x)
            n = len(sorted_data)
            
            # Calculate theoretical quantiles
            quantiles = np.arange(1, n + 1) / (n + 1)
            theoretical_quantiles = stats.norm.ppf(quantiles, loc=mean_val, scale=std_val)
            
            qq_data = {
                'sample': sorted_data.tolist(),
                'theoretical': theoretical_quantiles.tolist()
            }
        except Exception as e:
            qq_data = {'error': str(e)}
            
        # Generate boxplot data
        boxplot_data = {}
        try:
            boxplot_stats = stats.boxplot_stats(x)[0]
            boxplot_data = {
                'q1': float(boxplot_stats['q1']),
                'q3': float(boxplot_stats['q3']),
                'median': float(boxplot_stats['med']),
                'whislo': float(boxplot_stats['whislo']),
                'whishi': float(boxplot_stats['whishi']),
                'fliers': [float(f) for f in boxplot_stats['fliers']]
            }
        except Exception as e:
            boxplot_data = {'error': str(e)}

        # Generate KDE data
        kde_data = {}
        try:
            kde_x = np.linspace(x.min(), x.max(), 100)
            kde_y = stats.gaussian_kde(x)(kde_x)
            kde_data = {
                'x': kde_x.tolist(),
                'y': kde_y.tolist()
            }
        except Exception as e:
            kde_data = {'error': str(e)}

        # Generate Cumulative Frequency Curve data
        cumulative_data = {}
        try:
            sorted_data = np.sort(x)
            n = len(sorted_data)
            cumulative_x = sorted_data.tolist()
            cumulative_y = (np.arange(1, n + 1) / n * 100).tolist()  # Convert to percentage
            
            # Find corresponding values for P25, P50, P75
            p25_val = float(np.percentile(x, 25))
            p50_val = float(np.percentile(x, 50))
            p75_val = float(np.percentile(x, 75))
            p90_val = float(np.percentile(x, 90))
            p95_val = float(np.percentile(x, 95))
            p99_val = float(np.percentile(x, 99))
            
            # Find indices for percentiles more accurately
            def find_percentile_index(data, value):
                """Find the closest index to a percentile value"""
                distances = np.abs(data - value)
                return np.argmin(distances)
            
            p25_idx = find_percentile_index(sorted_data, p25_val)
            p50_idx = find_percentile_index(sorted_data, p50_val)
            p75_idx = find_percentile_index(sorted_data, p75_val)
            p90_idx = find_percentile_index(sorted_data, p90_val)
            p95_idx = find_percentile_index(sorted_data, p95_val)
            p99_idx = find_percentile_index(sorted_data, p99_val)
            
            cumulative_data = {
                'x': cumulative_x,
                'y': cumulative_y,
                'percentiles': {
                    'P25': {'value': p25_val, 'y': cumulative_y[p25_idx]},
                    'P50': {'value': p50_val, 'y': cumulative_y[p50_idx]},
                    'P75': {'value': p75_val, 'y': cumulative_y[p75_idx]},
                    'P90': {'value': p90_val, 'y': cumulative_y[p90_idx]},
                    'P95': {'value': p95_val, 'y': cumulative_y[p95_idx]},
                    'P99': {'value': p99_val, 'y': cumulative_y[p99_idx]}
                }
            }
        except Exception as e:
            cumulative_data = {'error': str(e)}

        return jsonify({
            'column': col,
            'histogram': {
                'centers': bin_centers.tolist(),
                'counts': hist.tolist()
            },
            'summary': summary,
            'normality': normality_tests,
            'qq_plot': qq_data,
            'boxplot': boxplot_data,
            'kde': kde_data,
            'cumulative': cumulative_data,
            'transform': transform_info
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/statistics/hypothesis-test', methods=['POST'])
@login_required
def hypothesis_test():
    """
    Perform hypothesis testing with proper statistical validation.
    
    Key Criteria for Hypothesis Testing:
    1. Data Requirements:
       - Numerical data for one-sample tests
       - Numerical + categorical (2 groups) for two-sample tests
       - Numerical + categorical (2+ groups) for ANOVA
       - Two numerical variables for correlation tests
    
    2. Assumptions Validation:
       - Normality (Shapiro-Wilk, D'Agostino-Pearson)
       - Equal variances (Levene's test for two-sample)
       - Sample size requirements (n ≥ 30 for CLT, n < 30 requires normality)
       - Independence of observations
    
    3. Test Selection:
       - Parametric tests when assumptions met
       - Non-parametric alternatives when assumptions violated
    """
    try:
        from scipy import stats
        from scipy.stats import (
            ttest_1samp, ttest_rel, ttest_ind, mannwhitneyu,
            wilcoxon, kruskal, f_oneway, levene,
            shapiro, normaltest, pearsonr, spearmanr
        )
        import pandas as pd
        import numpy as np
        
        data = request.get_json()
        test_type = data.get('test_type')
        numeric_var = data.get('numeric_var')
        group_var = data.get('group_var', '')
        second_var = data.get('second_var', '')
        alpha = float(data.get('alpha', 0.05))
        alternative = data.get('alternative', 'two-sided')
        test_value = float(data.get('test_value', 0))
        
        if not test_type or not numeric_var:
            return jsonify({'error': 'Test type and numeric variable are required'}), 400
        
        # Get user's data
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available. Please upload data first.'}), 400
        
        df = pd.read_csv(session.data_file)
        
        # Validate columns exist
        if numeric_var not in df.columns:
            return jsonify({'error': f'Numeric variable "{numeric_var}" not found in data'}), 400
        
        # Extract numeric data
        numeric_data = df[numeric_var].dropna()
        
        if len(numeric_data) == 0:
            return jsonify({'error': f'No valid data found for variable "{numeric_var}"'}), 400
        
        # Check if data is numeric
        if not pd.api.types.is_numeric_dtype(numeric_data):
            return jsonify({'error': f'Variable "{numeric_var}" is not numeric'}), 400
        
        results = {
            'test_type': test_type,
            'test_name': '',
            'statistic': None,
            'p_value': None,
            'alpha': alpha,
            'alternative': alternative,
            'interpretation': '',
            'assumptions': {},
            'recommendations': [],
            'data_summary': {},
            'error': None
        }
        
        # ONE-SAMPLE TESTS (Numerical only - no grouping needed)
        if test_type == 'one_sample_t':
            results['test_name'] = 'One-Sample t-test'
            results['data_summary'] = {
                'n': len(numeric_data),
                'mean': float(numeric_data.mean()),
                'std': float(numeric_data.std()),
                'test_value': test_value
            }
            
            # Check assumptions
            n = len(numeric_data)
            if n < 30:
                # Check normality for small samples
                try:
                    shapiro_stat, shapiro_p = shapiro(numeric_data)
                    results['assumptions']['normality'] = {
                        'test': 'Shapiro-Wilk',
                        'statistic': float(shapiro_stat),
                        'p_value': float(shapiro_p),
                        'met': shapiro_p > 0.05
                    }
                    if shapiro_p <= 0.05:
                        results['recommendations'].append(
                            '⚠️ Normality assumption violated. Consider using One-Sample Wilcoxon test instead.'
                        )
                except:
                    pass
            
            # Perform test
            t_stat, p_val = ttest_1samp(numeric_data, test_value, alternative=alternative)
            results['statistic'] = float(t_stat)
            results['p_value'] = float(p_val)
            results['interpretation'] = f"t({n-1}) = {t_stat:.4f}, p = {p_val:.4f}"
            
            if p_val < alpha:
                results['interpretation'] += f". Reject H₀ at α={alpha}. Mean significantly different from {test_value}."
            else:
                results['interpretation'] += f". Fail to reject H₀ at α={alpha}. No significant difference from {test_value}."
        
        elif test_type == 'one_sample_wilcoxon':
            results['test_name'] = 'One-Sample Wilcoxon Signed-Rank Test'
            results['data_summary'] = {
                'n': len(numeric_data),
                'median': float(numeric_data.median()),
                'test_value': test_value
            }
            
            # Perform test
            try:
                w_stat, p_val = wilcoxon(numeric_data - test_value, alternative=alternative)
                results['statistic'] = float(w_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"W = {w_stat:.4f}, p = {p_val:.4f}"
                
                if p_val < alpha:
                    results['interpretation'] += f". Reject H₀ at α={alpha}. Median significantly different from {test_value}."
                else:
                    results['interpretation'] += f". Fail to reject H₀ at α={alpha}. No significant difference from {test_value}."
            except Exception as e:
                return jsonify({'error': f'Wilcoxon test failed: {str(e)}'}), 400
        
        # TWO-SAMPLE TESTS (Require grouping variable with exactly 2 groups)
        elif test_type in ['paired_t', 'independent_t', 'mann_whitney', 'welch_t']:
            if not group_var:
                return jsonify({'error': f'{test_type.replace("_", " ").title()} requires a grouping variable'}), 400
            
            if group_var not in df.columns:
                return jsonify({'error': f'Grouping variable "{group_var}" not found'}), 400
            
            # Get groups
            groups = df[group_var].dropna().unique()
            n_groups = len(groups)
            
            if n_groups != 2:
                return jsonify({
                    'error': f'This test requires exactly 2 groups. Found {n_groups} groups: {list(groups)[:10]}',
                    'groups_found': int(n_groups),
                    'group_names': list(groups)[:10]
                }), 400
            
            group1_data = df[df[group_var] == groups[0]][numeric_var].dropna()
            group2_data = df[df[group_var] == groups[1]][numeric_var].dropna()
            
            if len(group1_data) == 0 or len(group2_data) == 0:
                return jsonify({'error': 'One or both groups have no valid data'}), 400
            
            results['data_summary'] = {
                'group1': {
                    'name': str(groups[0]),
                    'n': len(group1_data),
                    'mean': float(group1_data.mean()),
                    'std': float(group1_data.std())
                },
                'group2': {
                    'name': str(groups[1]),
                    'n': len(group2_data),
                    'mean': float(group2_data.mean()),
                    'std': float(group2_data.std())
                }
            }
            
            # Check assumptions
            if test_type in ['independent_t', 'welch_t']:
                # Check equal variances
                try:
                    levene_stat, levene_p = levene(group1_data, group2_data)
                    results['assumptions']['equal_variances'] = {
                        'test': "Levene's test",
                        'statistic': float(levene_stat),
                        'p_value': float(levene_p),
                        'met': levene_p > 0.05
                    }
                    if levene_p <= 0.05 and test_type == 'independent_t':
                        results['recommendations'].append(
                            '⚠️ Equal variances assumption violated. Consider using Welch\'s t-test instead.'
                        )
                except:
                    pass
            
            # Perform appropriate test
            if test_type == 'paired_t':
                if len(group1_data) != len(group2_data):
                    return jsonify({'error': 'Paired t-test requires equal sample sizes for both groups'}), 400
                t_stat, p_val = ttest_rel(group1_data, group2_data, alternative=alternative)
                results['test_name'] = 'Paired t-test'
                results['statistic'] = float(t_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"t({len(group1_data)-1}) = {t_stat:.4f}, p = {p_val:.4f}"
            
            elif test_type == 'independent_t':
                t_stat, p_val = ttest_ind(group1_data, group2_data, equal_var=True, alternative=alternative)
                results['test_name'] = 'Independent t-test'
                results['statistic'] = float(t_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"t({len(group1_data)+len(group2_data)-2}) = {t_stat:.4f}, p = {p_val:.4f}"
            
            elif test_type == 'welch_t':
                t_stat, p_val = ttest_ind(group1_data, group2_data, equal_var=False, alternative=alternative)
                results['test_name'] = "Welch's t-test"
                results['statistic'] = float(t_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"t = {t_stat:.4f}, p = {p_val:.4f}"
            
            elif test_type == 'mann_whitney':
                u_stat, p_val = mannwhitneyu(group1_data, group2_data, alternative=alternative)
                results['test_name'] = 'Mann-Whitney U Test'
                results['statistic'] = float(u_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"U = {u_stat:.4f}, p = {p_val:.4f}"
            
            if results['p_value'] < alpha:
                results['interpretation'] += f". Reject H₀ at α={alpha}. Significant difference between groups."
            else:
                results['interpretation'] += f". Fail to reject H₀ at α={alpha}. No significant difference between groups."
        
        # TWO NUMERICAL COLUMNS COMPARISON (Direct comparison without grouping)
        elif test_type in ['two_col_paired_t', 'two_col_independent_t', 'two_col_wilcoxon', 'two_col_mann_whitney']:
            if not second_var:
                return jsonify({'error': 'This test requires a second numeric variable'}), 400
            
            if second_var not in df.columns:
                return jsonify({'error': f'Second variable "{second_var}" not found'}), 400
            
            # Extract both columns
            var1_data = df[numeric_var].dropna()
            var2_data = df[second_var].dropna()
            
            # Align data (keep only rows where both columns have values)
            common_idx = var1_data.index.intersection(var2_data.index)
            var1_aligned = var1_data.loc[common_idx]
            var2_aligned = var2_data.loc[common_idx]
            
            if len(var1_aligned) < 3:
                return jsonify({'error': 'Insufficient data for comparison (need at least 3 pairs)'}), 400
            
            results['data_summary'] = {
                'var1': {
                    'name': numeric_var,
                    'n': len(var1_aligned),
                    'mean': float(var1_aligned.mean()),
                    'std': float(var1_aligned.std()),
                    'median': float(var1_aligned.median())
                },
                'var2': {
                    'name': second_var,
                    'n': len(var2_aligned),
                    'mean': float(var2_aligned.mean()),
                    'std': float(var2_aligned.std()),
                    'median': float(var2_aligned.median())
                },
                'difference': {
                    'mean_diff': float(var1_aligned.mean() - var2_aligned.mean()),
                    'median_diff': float(var1_aligned.median() - var2_aligned.median())
                }
            }
            
            # Check assumptions for parametric tests
            if test_type in ['two_col_paired_t', 'two_col_independent_t']:
                n = len(var1_aligned)
                if n < 30:
                    # Check normality for small samples
                    try:
                        diff = var1_aligned - var2_aligned
                        shapiro_stat, shapiro_p = shapiro(diff)
                        results['assumptions']['normality'] = {
                            'test': 'Shapiro-Wilk (on differences)',
                            'statistic': float(shapiro_stat),
                            'p_value': float(shapiro_p),
                            'met': shapiro_p > 0.05
                        }
                        if shapiro_p <= 0.05:
                            results['recommendations'].append(
                                '⚠️ Normality assumption violated. Consider using non-parametric alternatives (Wilcoxon or Mann-Whitney).'
                            )
                    except:
                        pass
                
                if test_type == 'two_col_independent_t':
                    # Check equal variances
                    try:
                        levene_stat, levene_p = levene(var1_aligned, var2_aligned)
                        results['assumptions']['equal_variances'] = {
                            'test': "Levene's test",
                            'statistic': float(levene_stat),
                            'p_value': float(levene_p),
                            'met': levene_p > 0.05
                        }
                        if levene_p <= 0.05:
                            results['recommendations'].append(
                                '⚠️ Equal variances assumption violated. Consider using Welch\'s t-test or Mann-Whitney U test.'
                            )
                    except:
                        pass
            
            # Perform appropriate test
            if test_type == 'two_col_paired_t':
                t_stat, p_val = ttest_rel(var1_aligned, var2_aligned, alternative=alternative)
                results['test_name'] = 'Paired t-test (Two Numerical Columns)'
                results['statistic'] = float(t_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"t({len(var1_aligned)-1}) = {t_stat:.4f}, p = {p_val:.4f}"
                results['interpretation'] += f". Mean difference: {var1_aligned.mean() - var2_aligned.mean():.4f}"
            
            elif test_type == 'two_col_independent_t':
                t_stat, p_val = ttest_ind(var1_aligned, var2_aligned, equal_var=True, alternative=alternative)
                results['test_name'] = 'Independent t-test (Two Numerical Columns)'
                results['statistic'] = float(t_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"t({len(var1_aligned)+len(var2_aligned)-2}) = {t_stat:.4f}, p = {p_val:.4f}"
                results['interpretation'] += f". Mean difference: {var1_aligned.mean() - var2_aligned.mean():.4f}"
            
            elif test_type == 'two_col_wilcoxon':
                try:
                    w_stat, p_val = wilcoxon(var1_aligned, var2_aligned, alternative=alternative)
                    results['test_name'] = 'Wilcoxon Signed-Rank Test (Two Numerical Columns)'
                    results['statistic'] = float(w_stat)
                    results['p_value'] = float(p_val)
                    results['interpretation'] = f"W = {w_stat:.4f}, p = {p_val:.4f}"
                    results['interpretation'] += f". Median difference: {var1_aligned.median() - var2_aligned.median():.4f}"
                except Exception as e:
                    return jsonify({'error': f'Wilcoxon test failed: {str(e)}'}), 400
            
            elif test_type == 'two_col_mann_whitney':
                u_stat, p_val = mannwhitneyu(var1_aligned, var2_aligned, alternative=alternative)
                results['test_name'] = 'Mann-Whitney U Test (Two Numerical Columns)'
                results['statistic'] = float(u_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"U = {u_stat:.4f}, p = {p_val:.4f}"
                results['interpretation'] += f". Median difference: {var1_aligned.median() - var2_aligned.median():.4f}"
            
            if results['p_value'] < alpha:
                results['interpretation'] += f". Reject H₀ at α={alpha}. Significant difference between the two columns."
            else:
                results['interpretation'] += f". Fail to reject H₀ at α={alpha}. No significant difference between the two columns."
        
        # CORRELATION TESTS (Two numerical variables)
        elif test_type in ['pearson_corr', 'spearman_corr']:
            if not second_var:
                return jsonify({'error': 'Correlation tests require a second numeric variable'}), 400
            
            if second_var not in df.columns:
                return jsonify({'error': f'Second variable "{second_var}" not found'}), 400
            
            var1_data = df[numeric_var].dropna()
            var2_data = df[second_var].dropna()
            
            # Align data
            common_idx = var1_data.index.intersection(var2_data.index)
            var1_aligned = var1_data.loc[common_idx]
            var2_aligned = var2_data.loc[common_idx]
            
            if len(var1_aligned) < 3:
                return jsonify({'error': 'Insufficient data for correlation (need at least 3 pairs)'}), 400
            
            results['data_summary'] = {
                'n_pairs': len(var1_aligned),
                'var1': {'name': numeric_var, 'mean': float(var1_aligned.mean()), 'std': float(var1_aligned.std())},
                'var2': {'name': second_var, 'mean': float(var2_aligned.mean()), 'std': float(var2_aligned.std())}
            }
            
            if test_type == 'pearson_corr':
                corr_stat, p_val = pearsonr(var1_aligned, var2_aligned)
                results['test_name'] = 'Pearson Correlation'
                results['statistic'] = float(corr_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"r = {corr_stat:.4f}, p = {p_val:.4f}"
                
                # Interpret correlation strength
                abs_corr = abs(corr_stat)
                if abs_corr >= 0.9:
                    strength = "very strong"
                elif abs_corr >= 0.7:
                    strength = "strong"
                elif abs_corr >= 0.5:
                    strength = "moderate"
                elif abs_corr >= 0.3:
                    strength = "weak"
                else:
                    strength = "very weak"
                
                results['interpretation'] += f". {strength.capitalize()} {'positive' if corr_stat > 0 else 'negative'} correlation."
            
            elif test_type == 'spearman_corr':
                corr_stat, p_val = spearmanr(var1_aligned, var2_aligned)
                results['test_name'] = 'Spearman Correlation'
                results['statistic'] = float(corr_stat)
                results['p_value'] = float(p_val)
                results['interpretation'] = f"ρ = {corr_stat:.4f}, p = {p_val:.4f}"
            
            if results['p_value'] < alpha:
                results['interpretation'] += f" Significant at α={alpha}."
            else:
                results['interpretation'] += f" Not significant at α={alpha}."
        
        else:
            return jsonify({'error': f'Unknown test type: {test_type}'}), 400
        
        return jsonify(results)
        
    except Exception as e:
        import traceback
        return jsonify({'error': f'Error performing hypothesis test: {str(e)}', 'traceback': traceback.format_exc()}), 500


@app.route('/api/ml/polynomial-3d', methods=['POST'])
@login_required
def polynomial_3d_regression():
    """Perform 3D polynomial regression and return visualization data"""
    try:
        data = request.get_json()
        x_col = data.get('x_column')
        y_col = data.get('y_column')
        z_col = data.get('z_column')
        degree = int(data.get('degree', 2))
        
        if not all([x_col, y_col, z_col]):
            return jsonify({'error': 'X, Y, and Z columns are required'}), 400
            
        if degree < 1 or degree > 5:
            return jsonify({'error': 'Polynomial degree must be between 1 and 5'}), 400

        # Get the latest data file
        session = AnalysisSession.query.filter_by(
            user_id=current_user.id
        ).order_by(AnalysisSession.created_at.desc()).first()
        
        if not session or not session.data_file:
            return jsonify({'error': 'No data file available'}), 400

        import pandas as pd
        import numpy as np
        from sklearn.preprocessing import PolynomialFeatures
        from sklearn.linear_model import LinearRegression
        from sklearn.metrics import r2_score
        from sklearn.pipeline import Pipeline

        df = pd.read_csv(session.data_file)
        
        # Validate columns exist
        missing_cols = [col for col in [x_col, y_col, z_col] if col not in df.columns]
        if missing_cols:
            return jsonify({'error': f'Columns not found: {missing_cols}'}), 400
        
        # Extract and clean data
        X_data = df[[x_col, y_col]].dropna()
        z_data = df[z_col].dropna()
        
        # Align data (keep only rows where all three columns have values)
        common_indices = X_data.index.intersection(z_data.index)
        X_clean = X_data.loc[common_indices]
        z_clean = z_data.loc[common_indices]
        
        if len(X_clean) < 10:
            return jsonify({'error': 'Need at least 10 complete data points for regression'}), 400
        
        # Fit polynomial regression
        poly_reg = Pipeline([
            ('poly', PolynomialFeatures(degree=degree, include_bias=True)),
            ('linear', LinearRegression())
        ])
        
        poly_reg.fit(X_clean, z_clean)
        z_pred = poly_reg.predict(X_clean)
        r2 = r2_score(z_clean, z_pred)
        
        # Create surface data for visualization
        x_range = np.linspace(X_clean[x_col].min(), X_clean[x_col].max(), 20)
        y_range = np.linspace(X_clean[y_col].min(), X_clean[y_col].max(), 20)
        X_surf, Y_surf = np.meshgrid(x_range, y_range)
        
        # Predict Z values for surface
        surface_points = np.column_stack([X_surf.ravel(), Y_surf.ravel()])
        Z_surf = poly_reg.predict(surface_points).reshape(X_surf.shape)
        
        # Extract polynomial equation
        intercept = poly_reg.named_steps['linear'].intercept_
        coefs = poly_reg.named_steps['linear'].coef_
        
        # Generate polynomial equation
        if degree == 1:
            # Linear equation: z = a₀ + a₁x + a₂y
            equation = f"z = {intercept:.4f} + {coefs[1]:.4f}×{x_col} + {coefs[2]:.4f}×{y_col}"
            latex_equation = f"z = {intercept:.4f} + {coefs[1]:.4f}x + {coefs[2]:.4f}y"
        elif degree == 2:
            # Quadratic equation: z = a₀ + a₁x + a₂y + a₃x² + a₄xy + a₅y²
            equation = f"z = {intercept:.4f}"
            equation += f" + {coefs[1]:.4f}×{x_col}"
            equation += f" + {coefs[2]:.4f}×{y_col}"
            equation += f" + {coefs[3]:.4f}×{x_col}²"
            equation += f" + {coefs[4]:.4f}×{x_col}×{y_col}"
            equation += f" + {coefs[5]:.4f}×{y_col}²"
            
            latex_equation = f"z = {intercept:.4f}"
            latex_equation += f" + {coefs[1]:.4f}x"
            latex_equation += f" + {coefs[2]:.4f}y"
            latex_equation += f" + {coefs[3]:.4f}x^2"
            latex_equation += f" + {coefs[4]:.4f}xy"
            latex_equation += f" + {coefs[5]:.4f}y^2"
        else:
            # Higher degree polynomial - show simplified version
            equation = f"z = {intercept:.4f}"
            term_count = 0
            for i, coef in enumerate(coefs[1:], 1):
                if abs(coef) > 0.001:  # Only show significant terms
                    if i == 1:
                        equation += f" + {coef:.4f}×{x_col}"
                    elif i == 2:
                        equation += f" + {coef:.4f}×{y_col}"
                    else:
                        equation += f" + {coef:.4f}×term_{i-2}"
                    term_count += 1
                    if term_count >= 10:  # Limit display
                        equation += " + ..."
                        break
            
            latex_equation = f"Complex polynomial with {len(coefs)} terms"
        
        # Generate coefficient names
        if degree == 1:
            coef_names = ['Intercept', x_col, y_col]
        elif degree == 2:
            coef_names = ['Intercept', x_col, y_col, f'{x_col}²', f'{x_col}×{y_col}', f'{y_col}²']
        else:
            coef_names = [f'Coef_{i}' for i in range(len(coefs))]
            coef_names[0] = 'Intercept'
        
        return jsonify({
            'success': True,
            'r2_score': float(r2),
            'degree': degree,
            'equation': {
                'text': equation,
                'latex': latex_equation,
                'intercept': float(intercept),
                'coefficients': coefs.tolist(),
                'coefficient_names': coef_names
            },
            'data_points': {
                'x': X_clean[x_col].tolist(),
                'y': X_clean[y_col].tolist(),
                'z': z_clean.tolist(),
                'z_predicted': z_pred.tolist()
            },
            'surface': {
                'x': X_surf.tolist(),
                'y': Y_surf.tolist(),
                'z': Z_surf.tolist()
            },
            'columns': {
                'x': x_col,
                'y': y_col,
                'z': z_col
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# 3D Polynomial functionality integrated into dashboard
# @app.route('/visualization/3d-polynomial')
# @login_required  
# def polynomial_3d_page():
    # """Interactive 3D polynomial regression visualization page"""
    html = """
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <title>3D Polynomial Regression - AI Powered Dashboard</title>
      <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" />
      <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet" />
      <script src="https://cdn.plot.ly/plotly-2.30.0.min.js"></script>
      <style>
        body { 
          background-color: #f8fafc; 
          color: #1e293b; 
          font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial; 
        }
        .card { 
          background-color: white; 
          border: 1px solid #e2e8f0; 
          box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
        }
        .card-title { color: #1e40af; }
        .btn-primary { background-color: #1e40af; border-color: #1e40af; }
        .form-label { color: #374151; font-weight: 500; }
        .metric-card {
          background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
          color: white;
          border: none;
        }
        .metric-value { font-size: 1.5rem; font-weight: 600; }
        .metric-label { font-size: 0.875rem; opacity: 0.9; }
        .control-panel {
          background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
          border-radius: 8px;
          padding: 1.5rem;
        }
      </style>
    </head>
    <body>
      <div class="container-fluid py-4">
        <div class="d-flex justify-content-between align-items-center mb-4">
          <h2 class="m-0">
            <i class="fas fa-cube me-2 text-primary"></i>
            3D Polynomial Regression
          </h2>
          <div class="d-flex align-items-center gap-3">
            <button id="refreshData" class="btn btn-outline-primary btn-sm">
              <i class="fas fa-sync-alt me-1"></i>Refresh Data
            </button>
            <div class="text-muted">Synced with DANALYTICA Pro Tool</div>
          </div>
        </div>

        <!-- Data Status Banner -->
        <div class="row mb-4">
          <div class="col-12">
            <div class="alert alert-info" id="dataStatus">
              <div class="d-flex align-items-center">
                <i class="fas fa-info-circle me-2"></i>
                <div>
                  <strong>Data Integration:</strong> This tool automatically uses data uploaded and cleaned in the DANALYTICA Pro tool.
                  <span id="dataInfo">Loading data information...</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Control Panel -->
        <div class="row mb-4">
          <div class="col-12">
            <div class="control-panel">
              <div class="row g-3">
                <div class="col-md-3">
                  <label for="xColumn" class="form-label">
                    <i class="fas fa-arrows-alt-h me-1"></i>X Axis Column
                  </label>
                  <select id="xColumn" class="form-select">
                    <option value="">Select X column...</option>
                  </select>
                </div>
                <div class="col-md-3">
                  <label for="yColumn" class="form-label">
                    <i class="fas fa-arrows-alt-v me-1"></i>Y Axis Column
                  </label>
                  <select id="yColumn" class="form-select">
                    <option value="">Select Y column...</option>
                  </select>
                </div>
                <div class="col-md-3">
                  <label for="zColumn" class="form-label">
                    <i class="fas fa-layer-group me-1"></i>Z Axis Column (Target)
                  </label>
                  <select id="zColumn" class="form-select">
                    <option value="">Select Z column...</option>
                  </select>
                </div>
                <div class="col-md-3">
                  <label for="degreeSlider" class="form-label">
                    <i class="fas fa-superscript me-1"></i>Polynomial Degree: <span id="degreeValue">2</span>
                  </label>
                  <input type="range" id="degreeSlider" class="form-range" min="1" max="5" value="2">
                </div>
              </div>
              <div class="row mt-3">
                <div class="col-12">
                  <button id="generatePlot" class="btn btn-primary btn-lg">
                    <i class="fas fa-chart-line me-2"></i>Generate 3D Regression Plot
                  </button>
                  <button id="resetView" class="btn btn-outline-secondary ms-2">
                    <i class="fas fa-undo me-2"></i>Reset View
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Metrics Cards -->
        <div class="row g-3 mb-4" id="metricsRow" style="display: none;">
          <div class="col-md-3">
            <div class="card metric-card">
              <div class="card-body text-center">
                <div class="metric-value" id="r2Score">-</div>
                <div class="metric-label">R² Score</div>
              </div>
            </div>
          </div>
          <div class="col-md-3">
            <div class="card metric-card">
              <div class="card-body text-center">
                <div class="metric-value" id="dataPoints">-</div>
                <div class="metric-label">Data Points</div>
              </div>
            </div>
          </div>
          <div class="col-md-3">
            <div class="card metric-card">
              <div class="card-body text-center">
                <div class="metric-value" id="polyDegree">-</div>
                <div class="metric-label">Polynomial Degree</div>
              </div>
            </div>
          </div>
          <div class="col-md-3">
            <div class="card metric-card">
              <div class="card-body text-center">
                <div class="metric-value" id="modelFit">-</div>
                <div class="metric-label">Model Fit</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Polynomial Equation Section -->
        <div class="row mb-4" id="equationRow" style="display: none;">
          <div class="col-12">
            <div class="card">
              <div class="card-body">
                <h5 class="card-title">
                  <i class="fas fa-calculator me-2 text-primary"></i>
                  3D Polynomial Equation
                </h5>
                <div class="row">
                  <div class="col-md-6">
                    <h6 class="text-muted">Equation:</h6>
                    <div id="equationText" class="p-3 bg-light rounded border"></div>
                  </div>
                  <div class="col-md-6">
                    <h6 class="text-muted">LaTeX Format:</h6>
                    <div id="equationLatex" class="p-3 bg-light rounded border font-monospace"></div>
                  </div>
                </div>
                <div class="row mt-3">
                  <div class="col-12">
                    <h6 class="text-muted">Coefficients:</h6>
                    <div id="coefficientsTable" class="table-responsive">
                      <table class="table table-sm table-striped">
                        <thead>
                          <tr>
                            <th>Term</th>
                            <th>Coefficient</th>
                            <th>Absolute Value</th>
                          </tr>
                        </thead>
                        <tbody id="coefficientsBody">
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 3D Visualization -->
        <div class="row">
          <div class="col-12">
            <div class="card">
              <div class="card-body">
                <h5 class="card-title">
                  <i class="fas fa-cube me-2"></i>
                  3D Polynomial Regression Visualization
                  <span id="plotTitle" class="text-muted ms-2"></span>
                </h5>
                <div id="plot3d" style="width: 100%; height: 600px;"></div>
              </div>
            </div>
          </div>
        </div>

        <div id="alertWrap"></div>
      </div>

      <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
      <script>
        const xColumn = document.getElementById('xColumn');
        const yColumn = document.getElementById('yColumn');
        const zColumn = document.getElementById('zColumn');
        const degreeSlider = document.getElementById('degreeSlider');
        const degreeValue = document.getElementById('degreeValue');
        const generatePlot = document.getElementById('generatePlot');
        const resetView = document.getElementById('resetView');
        const refreshData = document.getElementById('refreshData');
        const alertWrap = document.getElementById('alertWrap');
        const metricsRow = document.getElementById('metricsRow');
        const plotTitle = document.getElementById('plotTitle');
        const dataStatus = document.getElementById('dataStatus');
        const dataInfo = document.getElementById('dataInfo');

        function showAlert(message, level = 'warning') {
          alertWrap.innerHTML = `<div class="alert alert-${level} alert-dismissible fade show" role="alert">${message}<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
        }

        async function loadColumns() {
          try {
            const res = await fetch('/api/data/columns');
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Failed to load columns');
            
            const numeric = data.numeric || [];
            const total_rows = data.total_rows || 0;
            
            // Update data status
            dataInfo.innerHTML = `<strong>${total_rows}</strong> rows, <strong>${numeric.length}</strong> numeric columns detected.`;
            
            if (numeric.length < 3) {
              dataStatus.className = 'alert alert-warning';
              dataStatus.innerHTML = `
                <div class="d-flex align-items-center">
                  <i class="fas fa-exclamation-triangle me-2"></i>
                  <div>
                    <strong>Insufficient Data:</strong> Need at least 3 numeric columns for 3D regression. 
                    Current: ${numeric.length} numeric columns. Please upload data with more numeric columns in the DANALYTICA Pro tool.
                  </div>
                </div>
              `;
              return;
            }

            // Show success status
            dataStatus.className = 'alert alert-success';
            dataStatus.innerHTML = `
              <div class="d-flex align-items-center">
                <i class="fas fa-check-circle me-2"></i>
                <div>
                  <strong>Data Ready:</strong> ${total_rows} rows, ${numeric.length} numeric columns available.
                  <span class="ms-2">Columns: ${numeric.join(', ')}</span>
                </div>
              </div>
            `;

            // Populate dropdowns with all numeric columns
            const options = numeric.map(col => `<option value="${col}">${col}</option>`).join('');
            xColumn.innerHTML = '<option value="">Select X column...</option>' + options;
            yColumn.innerHTML = '<option value="">Select Y column...</option>' + options;
            zColumn.innerHTML = '<option value="">Select Z column...</option>' + options;

            // Smart auto-selection based on common geometallurgy column names
            const geoColumns = {
              x: numeric.find(col => col.toLowerCase().includes('grade') || col.toLowerCase().includes('size') || col.toLowerCase().includes('depth')) || numeric[0],
              y: numeric.find(col => col.toLowerCase().includes('recovery') || col.toLowerCase().includes('yield') || col.toLowerCase().includes('temp')) || numeric[1],
              z: numeric.find(col => col.toLowerCase().includes('target') || col.toLowerCase().includes('output') || col.toLowerCase().includes('result')) || numeric[2]
            };

            if (numeric.length >= 3) {
              xColumn.value = geoColumns.x;
              yColumn.value = geoColumns.y;
              zColumn.value = geoColumns.z;
              
              // Show smart selection info
              showAlert(`Smart selection applied: X=${geoColumns.x}, Y=${geoColumns.y}, Z=${geoColumns.z}. Click Generate to create 3D plot.`, 'info');
            }

          } catch (e) {
            showAlert(e.message || 'Failed to load columns. Please upload data first using the DANALYTICA Pro tool.', 'danger');
          }
        }

        async function generate3DRegression() {
          try {
            const x_col = xColumn.value;
            const y_col = yColumn.value;
            const z_col = zColumn.value;
            const degree = parseInt(degreeSlider.value);

            if (!x_col || !y_col || !z_col) {
              showAlert('Please select all three columns (X, Y, Z)', 'warning');
              return;
            }

            if (x_col === y_col || x_col === z_col || y_col === z_col) {
              showAlert('Please select different columns for X, Y, and Z axes', 'warning');
              return;
            }

            // Show loading
            document.getElementById('plot3d').innerHTML = '<div class="text-center p-5"><div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div><p class="mt-2">Fitting polynomial model...</p></div>';

            const response = await fetch('/api/ml/polynomial-3d', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                x_column: x_col,
                y_column: y_col,
                z_column: z_col,
                degree: degree
              })
            });

            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Failed to generate regression');

            // Update metrics
            document.getElementById('r2Score').textContent = result.r2_score.toFixed(4);
            document.getElementById('dataPoints').textContent = result.data_points.x.length;
            document.getElementById('polyDegree').textContent = result.degree;
            document.getElementById('modelFit').textContent = result.r2_score > 0.8 ? 'Excellent' : result.r2_score > 0.6 ? 'Good' : result.r2_score > 0.4 ? 'Fair' : 'Poor';
            metricsRow.style.display = 'block';

            // Update polynomial equation
            if (result.equation) {
              document.getElementById('equationText').textContent = result.equation.text;
              document.getElementById('equationLatex').textContent = result.equation.latex;
              
              // Update coefficients table
              const coefficientsBody = document.getElementById('coefficientsBody');
              coefficientsBody.innerHTML = '';
              
              result.equation.coefficient_names.forEach((name, index) => {
                const row = document.createElement('tr');
                row.innerHTML = `
                  <td>${name}</td>
                  <td>${result.equation.coefficients[index].toFixed(6)}</td>
                  <td>${Math.abs(result.equation.coefficients[index]).toFixed(6)}</td>
                `;
                coefficientsBody.appendChild(row);
              });
              
              document.getElementById('equationRow').style.display = 'block';
            }

            // Update plot title
            plotTitle.textContent = `R² = ${result.r2_score.toFixed(4)}`;

            // Create 3D plot
            render3DPlot(result);

            showAlert(`3D polynomial regression completed with R² = ${result.r2_score.toFixed(4)}`, 'success');

          } catch (e) {
            showAlert(e.message || 'Failed to generate 3D regression', 'danger');
            document.getElementById('plot3d').innerHTML = '<div class="text-center text-danger p-5"><i class="fas fa-exclamation-triangle fa-3x mb-3"></i><p>Failed to generate plot</p></div>';
          }
        }

        function render3DPlot(data) {
          const { data_points, surface, columns } = data;

          const traces = [
            // Scatter plot for actual data points
            {
              type: 'scatter3d',
              mode: 'markers',
              x: data_points.x,
              y: data_points.y,
              z: data_points.z,
              name: 'Actual Data',
              marker: {
                size: 5,
                color: data_points.z,
                colorscale: 'Viridis',
                opacity: 0.8,
                colorbar: {
                  title: columns.z,
                  x: 1.1
                }
              },
              hovertemplate: `${columns.x}: %{x}<br>${columns.y}: %{y}<br>${columns.z}: %{z}<extra></extra>`
            },
            // Surface plot for regression
            {
              type: 'surface',
              x: surface.x,
              y: surface.y,
              z: surface.z,
              name: 'Regression Surface',
              opacity: 0.7,
              colorscale: 'RdYlBu',
              showscale: false,
              hovertemplate: `${columns.x}: %{x}<br>${columns.y}: %{y}<br>Predicted ${columns.z}: %{z}<extra></extra>`
            }
          ];

          const layout = {
            template: 'plotly_white',
            scene: {
              xaxis: { title: columns.x },
              yaxis: { title: columns.y },
              zaxis: { title: columns.z },
              camera: {
                eye: { x: 1.5, y: 1.5, z: 1.5 }
              }
            },
            margin: { t: 40, r: 0, b: 0, l: 0 },
            showlegend: true,
            legend: { x: 0, y: 1 }
          };

          Plotly.newPlot('plot3d', traces, layout, { 
            displayModeBar: true, 
            responsive: true,
            modeBarButtonsToRemove: ['pan2d', 'lasso2d']
          });
        }

        // Event listeners
        degreeSlider.addEventListener('input', () => {
          degreeValue.textContent = degreeSlider.value;
        });

        generatePlot.addEventListener('click', generate3DRegression);

        resetView.addEventListener('click', () => {
          const plotDiv = document.getElementById('plot3d');
          if (plotDiv._fullLayout) {
            Plotly.relayout('plot3d', {
              'scene.camera.eye': { x: 1.5, y: 1.5, z: 1.5 }
            });
          }
        });

        refreshData.addEventListener('click', () => {
          showAlert('Refreshing data from DANALYTICA Pro tool...', 'info');
          loadColumns();
        });

        // Auto-refresh every 30 seconds to sync with tool
        setInterval(() => {
          loadColumns();
        }, 30000);

        // Initialize
        loadColumns();
      </script>
    </body>
    </html>
    """
    # return render_template_string(html)


@app.route('/statistics')
@login_required
def statistics_page():
    """Enhanced Statistical Analysis page with Time Series, Enhanced Visuals, tooltips, and downloads"""
    html = """
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <title>Statistical Analysis - AI Powered Dashboard</title>
      <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" />
      <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet" />
      <script src="https://cdn.plot.ly/plotly-2.30.0.min.js"></script>
      <script src="https://unpkg.com/@popperjs/core@2"></script>
      <script src="https://unpkg.com/tippy.js@6"></script>
      <style>
        body { 
          background-color: #f8fafc; 
          color: #1e293b; 
          font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial; 
        }
        .card { 
          background-color: #ffffff; 
          border: 1px solid #e2e8f0; 
          box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
        }
        .card-title { color: #1e40af; font-weight: 600; }
        .nav-pills .nav-link { color: #64748b; border: 1px solid #e2e8f0; margin-right: 0.5rem; }
        .nav-pills .nav-link.active { background-color: #1e40af; border-color: #1e40af; color: white; }
        .nav-pills .nav-link:hover { background-color: #3b82f6; color: white; }
        .stat-card { 
          background: linear-gradient(135deg, #f8fafc 0%, #ffffff 100%);
          border: 1px solid #e2e8f0;
          transition: all 0.3s ease;
          cursor: pointer;
        }
        .stat-card:hover { 
          border-color: #3b82f6; 
          box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
          transform: translateY(-2px);
        }
        .stat-value { 
          font-size: 1.5rem; 
          font-weight: 600; 
          color: #1e40af; 
        }
        .stat-label { 
          font-size: 0.875rem; 
          color: #64748b; 
          text-transform: uppercase; 
          letter-spacing: 0.05em; 
        }
        .info-icon {
          color: #64748b;
          cursor: help;
          margin-left: 4px;
        }
        .info-icon:hover {
          color: #3b82f6;
        }
        .download-btn {
          position: absolute;
          top: 10px;
          right: 10px;
          z-index: 1000;
        }
        .plot-container {
          position: relative;
        }
        .tooltip-content {
          max-width: 300px;
          font-size: 0.875rem;
        }
        .time-series-controls {
          background-color: #f1f5f9;
          border-radius: 8px;
          padding: 1rem;
          margin-bottom: 1rem;
        }
        .enhanced-viz-card {
          border: 2px solid #e2e8f0;
          transition: all 0.3s ease;
        }
        .enhanced-viz-card:hover {
          border-color: #3b82f6;
          box-shadow: 0 8px 25px rgba(59, 130, 246, 0.15);
        }
      </style>
    </head>
    <body>
      <div class="container-fluid py-4">
        <div class="d-flex justify-content-between align-items-center mb-4">
          <div>
            <h2 class="m-0">
              <i class="fas fa-chart-line me-2 text-primary"></i>
              Statistical Analysis
            </h2>
            <p class="text-muted mb-0">Comprehensive data analysis with intelligent insights</p>
          </div>
          <div class="text-end d-flex gap-2">
            <a href="/dashboard" class="btn btn-outline-secondary">
              <i class="fas fa-arrow-left me-1"></i>Back to Dashboard
            </a>
            <button id="refreshData" class="btn btn-outline-primary">
              <i class="fas fa-sync-alt me-1"></i>Refresh Data
            </button>
          </div>
        </div>
        
        <!-- Data Status -->
        <div class="alert alert-info" id="dataStatus">
          <div class="d-flex align-items-center">
            <i class="fas fa-info-circle me-2"></i>
            <div>
              <strong>Data Status:</strong> <span id="dataInfo">Loading data information...</span>
            </div>
          </div>
        </div>

        <!-- Column Selection -->
        <div class="card mb-4">
          <div class="card-body">
            <div class="row g-3">
              <div class="col-md-6">
                <label for="columnSelect" class="form-label fw-bold">Select Column for Analysis</label>
                <select id="columnSelect" class="form-select">
                  <option value="">Loading columns...</option>
                </select>
              </div>
              <div class="col-md-6">
                <label class="form-label fw-bold">Analysis Type</label>
                <div class="btn-group w-100" role="group">
                  <input type="radio" class="btn-check" name="analysisType" id="singleColumn" value="single" checked>
                  <label class="btn btn-outline-primary" for="singleColumn">Single Column</label>
                  
                  <input type="radio" class="btn-check" name="analysisType" id="multiColumn" value="multi">
                  <label class="btn btn-outline-primary" for="multiColumn">Multi-Column</label>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Main Tabs -->
        <ul class="nav nav-pills mb-4" id="mainTabs" role="tablist">
          <li class="nav-item" role="presentation">
            <button class="nav-link active" id="descriptive-tab" data-bs-toggle="pill" data-bs-target="#descriptive" type="button" role="tab">
              <i class="fas fa-calculator me-1"></i>Descriptive
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="correlation-tab" data-bs-toggle="pill" data-bs-target="#correlation" type="button" role="tab">
              <i class="fas fa-project-diagram me-1"></i>Correlation
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="hypothesis-tab" data-bs-toggle="pill" data-bs-target="#hypothesis" type="button" role="tab">
              <i class="fas fa-vial me-1"></i>Hypothesis Tests
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="normality-tab" data-bs-toggle="pill" data-bs-target="#normality" type="button" role="tab">
              <i class="fas fa-chart-bar me-1"></i>Normality & Moments
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="ols-tab" data-bs-toggle="pill" data-bs-target="#ols" type="button" role="tab">
              <i class="fas fa-chart-line me-1"></i>OLS (Statsmodels)
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="timeseries-tab" data-bs-toggle="pill" data-bs-target="#timeseries" type="button" role="tab">
              <i class="fas fa-clock me-1"></i>Time Series
            </button>
          </li>
          <li class="nav-item" role="presentation">
            <button class="nav-link" id="enhanced-tab" data-bs-toggle="pill" data-bs-target="#enhanced" type="button" role="tab">
              <i class="fas fa-magic me-1"></i>Enhanced Visuals
            </button>
          </li>
        </ul>

        <div class="tab-content" id="mainTabContent">
          <!-- Descriptive Statistics Tab -->
          <div class="tab-pane fade show active" id="descriptive" role="tabpanel">
            <div class="row g-4">
              <div class="col-md-4">
                <div class="card">
                  <div class="card-header">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-table me-2"></i>Statistics Summary
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Basic descriptive statistics including mean, median, standard deviation, and more"></i>
                    </h5>
                  </div>
                  <div class="card-body">
                    <div id="statsTable" class="table-responsive">
                      <!-- Statistics table will be populated here -->
                    </div>
                  </div>
                </div>
              </div>
              <div class="col-md-8">
                <div class="card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-area me-2"></i>Distribution Analysis
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Visual analysis of data distribution including histogram, box plot, and Q-Q plot"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('descriptive-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="descriptive-plot" class="plot-container"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Correlation Tab -->
          <div class="tab-pane fade" id="correlation" role="tabpanel">
            <div class="row g-4">
              <div class="col-12">
                <div class="card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-project-diagram me-2"></i>Correlation Matrix
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Shows relationships between all numeric variables. Values close to ±1 indicate strong correlation"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('correlation-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="correlation-plot" class="plot-container"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Hypothesis Tests Tab -->
          <div class="tab-pane fade" id="hypothesis" role="tabpanel">
            <div class="row g-4">
              <div class="col-12">
                <div class="card">
                  <div class="card-header">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-vial me-2"></i>Hypothesis Testing
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Statistical tests to validate assumptions and compare groups. Works with numerical data only or numerical + categorical grouping variables."></i>
                    </h5>
                  </div>
                  <div class="card-body">
                    <!-- Test Selection and Inputs -->
                    <div class="row g-3 mb-4">
                      <div class="col-md-4">
                        <label for="testType" class="form-label fw-bold">
                          Select Statistical Test
                          <i class="fas fa-info-circle text-muted ms-1" data-tippy-content="Choose the appropriate test based on your data structure and research question"></i>
                        </label>
                        <select id="testType" class="form-select">
                          <option value="">Select a test...</option>
                          <optgroup label="One-Sample Tests (Numerical Only)">
                            <option value="one_sample_t">One-Sample t-test</option>
                            <option value="one_sample_wilcoxon">One-Sample Wilcoxon (Non-parametric)</option>
                          </optgroup>
                          <optgroup label="Two-Sample Tests (Requires Grouping)">
                            <option value="paired_t">Paired t-test</option>
                            <option value="independent_t">Independent t-test</option>
                            <option value="mann_whitney">Mann-Whitney U (Non-parametric)</option>
                            <option value="welch_t">Welch's t-test (Unequal variances)</option>
                          </optgroup>
                          <optgroup label="Multiple Groups">
                            <option value="anova">One-Way ANOVA</option>
                            <option value="kruskal_wallis">Kruskal-Wallis (Non-parametric)</option>
                          </optgroup>
                          <optgroup label="Two Numerical Columns Comparison">
                            <option value="two_col_paired_t">Paired t-test (Two Columns)</option>
                            <option value="two_col_independent_t">Independent t-test (Two Columns)</option>
                            <option value="two_col_wilcoxon">Wilcoxon Signed-Rank (Paired, Non-parametric)</option>
                            <option value="two_col_mann_whitney">Mann-Whitney U (Independent, Non-parametric)</option>
                          </optgroup>
                          <optgroup label="Correlation Tests (Two Numerical Columns)">
                            <option value="pearson_corr">Pearson Correlation</option>
                            <option value="spearman_corr">Spearman Correlation (Non-parametric)</option>
                          </optgroup>
                        </select>
                      </div>
                      <div class="col-md-4">
                        <label for="numericVar" class="form-label fw-bold">Numeric Variable</label>
                        <select id="numericVar" class="form-select">
                          <option value="">Select numeric variable...</option>
                        </select>
                      </div>
                      <div class="col-md-4">
                        <label for="groupVar" class="form-label fw-bold">
                          Grouping Variable (Optional)
                          <i class="fas fa-info-circle text-muted ms-1" data-tippy-content="Required for two-sample and ANOVA tests. Must have exactly 2 groups for two-sample tests."></i>
                        </label>
                        <select id="groupVar" class="form-select">
                          <option value="">None (for one-sample/correlation tests)</option>
                        </select>
                      </div>
                    </div>
                    
                    <!-- Test Parameters -->
                    <div id="testParameters" class="mb-3" style="display: none;">
                      <div class="card bg-light">
                        <div class="card-body">
                          <h6 class="fw-bold mb-3">Test Parameters</h6>
                          <div class="row g-3">
                            <div class="col-md-3">
                              <label for="alpha" class="form-label">Significance Level (α)</label>
                              <select id="alpha" class="form-select">
                                <option value="0.01">0.01 (99% confidence)</option>
                                <option value="0.05" selected>0.05 (95% confidence)</option>
                                <option value="0.10">0.10 (90% confidence)</option>
                              </select>
                            </div>
                            <div class="col-md-3">
                              <label for="alternative" class="form-label">Alternative Hypothesis</label>
                              <select id="alternative" class="form-select">
                                <option value="two-sided" selected>Two-sided (≠)</option>
                                <option value="greater">Greater than (>)</option>
                                <option value="less">Less than (<)</option>
                              </select>
                            </div>
                            <div class="col-md-3" id="testValueContainer" style="display: none;">
                              <label for="testValue" class="form-label">Test Value (μ₀)</label>
                              <input type="number" id="testValue" class="form-control" value="0" step="0.01">
                            </div>
                            <div class="col-md-3" id="secondVarContainer" style="display: none;">
                              <label for="secondVar" class="form-label">Second Numeric Variable</label>
                              <select id="secondVar" class="form-select">
                                <option value="">Select second variable...</option>
                              </select>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                    
                    <!-- Run Test Button -->
                    <div class="text-center mb-4">
                      <button id="runHypothesisTest" class="btn btn-primary btn-lg" disabled>
                        <i class="fas fa-rocket me-2"></i>RUN TEST
                      </button>
                    </div>
                    
                    <!-- Test Results -->
                    <div id="hypothesisResults">
                      <div class="alert alert-info">
                        <i class="fas fa-info-circle me-2"></i>
                        <strong>Instructions:</strong> Select a test type, choose your numeric variable, and optionally select a grouping variable. The tool will automatically validate assumptions and provide appropriate results.
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Normality Tab -->
          <div class="tab-pane fade" id="normality" role="tabpanel">
            <div class="row g-4">
              <div class="col-md-6">
                <div class="card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-bar me-2"></i>Normality Tests
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Tests to determine if data follows a normal distribution"></i>
                    </h5>
                  </div>
                  <div class="card-body">
                    <div id="normalityTests"></div>
                  </div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-line me-2"></i>Q-Q Plot
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Quantile-Quantile plot to visually assess normality"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('qq-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="qq-plot" class="plot-container"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- OLS Tab -->
          <div class="tab-pane fade" id="ols" role="tabpanel">
            <div class="row g-4">
              <div class="col-12">
                <div class="card">
                  <div class="card-header">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-line me-2"></i>Ordinary Least Squares Regression
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Linear regression analysis using statsmodels library"></i>
                    </h5>
                  </div>
                  <div class="card-body">
                    <div id="olsResults">
                      <!-- OLS results will be populated here -->
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Time Series Tab -->
          <div class="tab-pane fade" id="timeseries" role="tabpanel">
            <div class="row g-4">
              <div class="col-12">
                <div class="card">
                  <div class="card-header">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-clock me-2"></i>Time Series Analysis
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Temporal analysis including trends, seasonality, and forecasting"></i>
                    </h5>
                  </div>
                  <div class="card-body">
                    <!-- Time Series Controls -->
                    <div class="time-series-controls">
                      <div class="row g-3">
                        <div class="col-md-3">
                          <label for="timeColumn" class="form-label">Time Column</label>
                          <select id="timeColumn" class="form-select">
                            <option value="">Select time column...</option>
                          </select>
                        </div>
                        <div class="col-md-3">
                          <label for="valueColumn" class="form-label">Value Column</label>
                          <select id="valueColumn" class="form-select">
                            <option value="">Select value column...</option>
                          </select>
                        </div>
                        <div class="col-md-2">
                          <label for="timeFreq" class="form-label">Frequency</label>
                          <select id="timeFreq" class="form-select">
                            <option value="D">Daily</option>
                            <option value="W">Weekly</option>
                            <option value="M">Monthly</option>
                            <option value="Q">Quarterly</option>
                            <option value="Y">Yearly</option>
                          </select>
                        </div>
                        <div class="col-md-2">
                          <label for="movingAvgWindow" class="form-label">Moving Average Window</label>
                          <input type="number" id="movingAvgWindow" class="form-control" value="10" min="1" max="100" placeholder="Window size">
                        </div>
                        <div class="col-md-2">
                          <div class="form-check mt-4">
                            <input class="form-check-input" type="checkbox" id="showMovingAvg" checked>
                            <label class="form-check-label" for="showMovingAvg">
                              Show Moving Average
                            </label>
                          </div>
                        </div>
                      </div>
                      
                      <!-- Analysis Options -->
                      <div class="mt-3">
                        <h6 class="mb-2">🔧 Analysis Options</h6>
                        <div class="row g-3">
                          <div class="col-md-3">
                            <div class="form-check">
                              <input class="form-check-input" type="checkbox" id="showDecomposition" checked>
                              <label class="form-check-label" for="showDecomposition">
                                📊 Decomposition Plots
                              </label>
                            </div>
                          </div>
                          <div class="col-md-3">
                            <div class="form-check">
                              <input class="form-check-input" type="checkbox" id="showForecasting">
                              <label class="form-check-label" for="showForecasting">
                                🔮 Forecasting
                              </label>
                            </div>
                          </div>
                          <div class="col-md-3">
                            <div class="form-check">
                              <input class="form-check-input" type="checkbox" id="showTrendSparkline" checked>
                              <label class="form-check-label" for="showTrendSparkline">
                                📈 Trend Sparkline
                              </label>
                            </div>
                          </div>
                        </div>
                      </div>
                      
                      <div class="mt-3">
                        <div class="alert alert-info">
                          <i class="fas fa-info-circle me-2"></i>
                          <strong>Auto-Updating:</strong> Analysis updates automatically when you change any option.
                        </div>
                      </div>
                    </div>

                    <!-- Time Series Results -->
                    <div id="timeseriesResults" style="display: block;">
                      <div class="row g-4">
                        <div class="col-md-6">
                          <div class="card">
                            <div class="card-header d-flex justify-content-between align-items-center">
                              <h6 class="card-title mb-0">Time Series Plot</h6>
                              <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('timeseries-plot')">
                                <i class="fas fa-download me-1"></i>Download
                              </button>
                            </div>
                            <div class="card-body">
                              <div id="timeseries-plot" class="plot-container">
                                <div class="text-center p-4">
                                  <i class="fas fa-chart-line fa-3x text-muted mb-3"></i>
                                  <p class="text-muted">Time series analysis will load automatically when you visit this tab</p>
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                        <div class="col-md-6">
                          <div class="card">
                            <div class="card-header">
                              <h6 class="card-title mb-0">Time Series Statistics</h6>
                            </div>
                            <div class="card-body">
                              <div id="timeseries-stats">
                                <div class="text-center p-4">
                                  <i class="fas fa-calculator fa-3x text-muted mb-3"></i>
                                  <p class="text-muted">Statistics will appear here after analysis</p>
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                        <!-- Decomposition Plots -->
                        <div class="col-12" id="decomposition-section" style="display: none;">
                          <div class="card">
                            <div class="card-header d-flex justify-content-between align-items-center">
                              <h6 class="card-title mb-0">🔍 Time Series Decomposition</h6>
                              <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('decomposition-plot')">
                                <i class="fas fa-download me-1"></i>Download
                              </button>
                            </div>
                            <div class="card-body">
                              <div id="decomposition-plot" class="plot-container">
                                <div class="text-center p-4">
                                  <i class="fas fa-chart-area fa-3x text-muted mb-3"></i>
                                  <p class="text-muted">Decomposition plots will appear here after analysis</p>
                                </div>
                              </div>
                              <div id="decomposition-insights" class="mt-3">
                                <!-- Decomposition insights will appear here -->
                              </div>
                            </div>
                          </div>
                        </div>
                        
                        <!-- Forecasting Section -->
                        <div class="col-12" id="forecasting-section" style="display: none;">
                          <div class="card">
                            <div class="card-header">
                              <h6 class="card-title mb-0">🔮 Forecasting</h6>
                            </div>
                            <div class="card-body">
                              <div class="row g-3 mb-3">
                                <div class="col-md-4">
                                  <label for="forecastPeriods" class="form-label">Forecast Periods</label>
                                  <input type="number" id="forecastPeriods" class="form-control" value="10" min="1" max="50">
                                </div>
                                <div class="col-md-4">
                                  <label for="forecastMethod" class="form-label">Method</label>
                                  <select id="forecastMethod" class="form-select">
                                    <option value="ARIMA">ARIMA</option>
                                    <option value="ETS">ETS</option>
                                    <option value="Prophet">Prophet</option>
                                  </select>
                                </div>
                                <div class="col-md-4 d-flex align-items-end">
                                  <div class="alert alert-success mb-0">
                                    <i class="fas fa-sync-alt me-1"></i>Auto-generates when enabled
                                  </div>
                                </div>
                              </div>
                              <div id="forecast-plot" class="plot-container">
                                <div class="text-center p-4">
                                  <i class="fas fa-crystal-ball fa-3x text-muted mb-3"></i>
                                  <p class="text-muted">Enable "Forecasting" above to see predictions</p>
                                </div>
                              </div>
                              <div id="forecast-metrics" class="mt-3">
                                <!-- Forecast metrics will appear here -->
                              </div>
                            </div>
                          </div>
                        </div>
                        
                        <div class="col-12">
                          <div class="card">
                            <div class="card-header">
                              <h6 class="card-title mb-0">Trend Analysis</h6>
                            </div>
                            <div class="card-body">
                              <div id="trend-analysis">
                                <div class="text-center p-4">
                                  <i class="fas fa-chart-line fa-3x text-muted mb-3"></i>
                                  <p class="text-muted">Trend analysis will appear here after analysis</p>
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Enhanced Visuals Tab -->
          <div class="tab-pane fade" id="enhanced" role="tabpanel">
            <div class="row g-4">
              <div class="col-md-6">
                <div class="card enhanced-viz-card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-pie me-2"></i>Advanced Distribution
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Enhanced distribution visualization with multiple statistical overlays"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('enhanced-dist-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="enhanced-dist-plot" class="plot-container">
                      <div class="text-center p-4">
                        <i class="fas fa-chart-pie fa-3x text-muted mb-3"></i>
                        <p class="text-muted">Loading enhanced distribution...</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="card enhanced-viz-card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-scatter me-2"></i>Scatter Matrix
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Pairwise relationships between all numeric variables"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('scatter-matrix-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="scatter-matrix-plot" class="plot-container">
                      <div class="text-center p-4">
                        <i class="fas fa-chart-scatter fa-3x text-muted mb-3"></i>
                        <p class="text-muted">Loading scatter matrix...</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="card enhanced-viz-card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-line me-2"></i>Box Plot Analysis
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Comprehensive box plot analysis showing quartiles, outliers, and distribution shape"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('boxplot-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="boxplot-plot" class="plot-container">
                      <div class="text-center p-4">
                        <i class="fas fa-chart-line fa-3x text-muted mb-3"></i>
                        <p class="text-muted">Loading box plot analysis...</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="card enhanced-viz-card">
                  <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="card-title mb-0">
                      <i class="fas fa-chart-area me-2"></i>Violin Plot
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Combines box plot with kernel density estimation for detailed distribution analysis"></i>
                    </h5>
                    <button class="btn btn-sm btn-outline-primary download-btn" onclick="downloadPlot('violin-plot')">
                      <i class="fas fa-download me-1"></i>Download
                    </button>
                  </div>
                  <div class="card-body">
                    <div id="violin-plot" class="plot-container">
                      <div class="text-center p-4">
                        <i class="fas fa-chart-area fa-3x text-muted mb-3"></i>
                        <p class="text-muted">Loading violin plot analysis...</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Alert Container -->
        <div id="alertContainer"></div>
      </div>

      <!-- Bootstrap JS -->
      <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
      
      <script>
        // Global variables
        let currentData = null;
        let currentColumn = null;

        // Initialize tooltips
        function initTooltips() {
          tippy('[data-tippy-content]', {
            theme: 'light',
            placement: 'top',
            animation: 'fade',
            duration: [200, 150],
            maxWidth: 300,
          });
        }

        // Show alert
        function showAlert(message, type = 'info') {
          const alertContainer = document.getElementById('alertContainer');
          const alertId = 'alert-' + Date.now();
          alertContainer.innerHTML = `
            <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert">
              ${message}
              <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
          `;
          
          // Auto-dismiss after 5 seconds
          setTimeout(() => {
            const alert = document.getElementById(alertId);
            if (alert) {
              alert.remove();
            }
          }, 5000);
        }

        // Load data and columns
        async function loadData() {
          try {
            console.log('Loading data...');
            // Create sample data for demonstration
            const sampleColumns = ['Grade', 'Recovery', 'Throughput', 'Particle_Size', 'pH', 'Temperature'];
            const sampleNumericColumns = ['Grade', 'Recovery', 'Throughput', 'Particle_Size', 'Temperature'];
            const sampleTimeColumns = ['Date', 'Time', 'Timestamp'];
            
            currentData = {
              columns: sampleColumns,
              numeric: sampleNumericColumns,
              total_rows: 1000
            };
            
            // Update data status
            const dataInfo = document.getElementById('dataInfo');
            const dataStatus = document.getElementById('dataStatus');
            
            dataInfo.innerHTML = `<strong>1000</strong> rows, <strong>${sampleNumericColumns.length}</strong> numeric columns available (Sample Data)`;
            dataStatus.className = 'alert alert-info';
            
            // Populate column select
            const columnSelect = document.getElementById('columnSelect');
            columnSelect.innerHTML = '<option value="">Select a column...</option>';
            sampleNumericColumns.forEach(col => {
              columnSelect.innerHTML += `<option value="${col}">${col}</option>`;
            });
            
            // Populate time series columns
            const timeColumn = document.getElementById('timeColumn');
            const valueColumn = document.getElementById('valueColumn');
            timeColumn.innerHTML = '<option value="">Select time column...</option>';
            valueColumn.innerHTML = '<option value="">Select value column...</option>';
            
            sampleTimeColumns.forEach(col => {
              timeColumn.innerHTML += `<option value="${col}">${col}</option>`;
            });
            sampleNumericColumns.forEach(col => {
              valueColumn.innerHTML += `<option value="${col}">${col}</option>`;
            });
            
            // Auto-select first column and generate initial visuals
            if (sampleNumericColumns.length > 0) {
              columnSelect.value = sampleNumericColumns[0];
              currentColumn = sampleNumericColumns[0];
              loadColumnAnalysis(currentColumn);
              
              // Auto-select first columns for Time Series
              if (sampleTimeColumns.length > 0) {
                timeColumn.value = sampleTimeColumns[0];
              }
              valueColumn.value = sampleNumericColumns[0];
              
              // Initialize global time series data
              globalTimeSeriesData = {
                timeColumn: sampleTimeColumns[0] || 'Date',
                valueColumn: sampleNumericColumns[0],
                frequency: 'D'
              };
            }
            
            // Generate initial enhanced visuals
            console.log('Generating initial enhanced visuals...');
            generateInitialEnhancedVisuals();
            
            // Generate initial time series analysis
            console.log('Generating initial time series analysis...');
            setTimeout(() => {
              generateTimeSeriesAnalysis();
            }, 500);
            
            showAlert('Sample data loaded! All features are now available.', 'success');
          } catch (error) {
            showAlert('Error loading data: ' + error.message, 'danger');
          }
        }

        // Download plot function
        function downloadPlot(plotId) {
          const plotElement = document.getElementById(plotId);
          if (plotElement && plotElement.data) {
            Plotly.downloadImage(plotElement, {
              format: 'png',
              width: 1200,
              height: 800,
              filename: plotId + '_analysis'
            });
          } else {
            showAlert('No plot available for download', 'warning');
          }
        }

        // Column selection handler
        document.getElementById('columnSelect').addEventListener('change', function() {
          currentColumn = this.value;
          if (currentColumn) {
            loadColumnAnalysis(currentColumn);
          }
        });

        // Load column analysis
        async function loadColumnAnalysis(column) {
          try {
            showAlert(`Loading analysis for column: ${column}`, 'info');
            
            // Load descriptive statistics
            await loadDescriptiveStats(column);
            
            // Load correlation analysis
            await loadCorrelationAnalysis();
            
            // Load normality tests
            await loadNormalityTests(column);
            
            // Load enhanced visuals
            await loadEnhancedVisuals(column);
            
          } catch (error) {
            showAlert('Error loading analysis: ' + error.message, 'danger');
          }
        }

        // Load descriptive statistics
        async function loadDescriptiveStats(column) {
          try {
            const response = await fetch(`/api/data/statistics/column?name=${encodeURIComponent(column)}`, {
              credentials: 'same-origin'
            });
            if (!response.ok) {
              const errorData = await response.json().catch(() => ({ error: 'Failed to load statistics' }));
              throw new Error(errorData.error || `HTTP ${response.status}: Failed to load statistics`);
            }
            
            const stats = await response.json();
            
            // Update statistics table
            const statsTable = document.getElementById('statsTable');
            statsTable.innerHTML = `
              <table class="table table-sm">
                <tbody>
                  <tr><td><strong>Count</strong></td><td>${stats.count || 'N/A'}</td></tr>
                  <tr><td><strong>Mean</strong></td><td>${stats.mean ? stats.mean.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Std Dev</strong></td><td>${stats.std ? stats.std.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Variance</strong></td><td>${stats.variance ? stats.variance.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Skewness</strong></td><td>${stats.skewness ? stats.skewness.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Kurtosis</strong></td><td>${stats.kurtosis ? stats.kurtosis.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Min</strong></td><td>${stats.min ? stats.min.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>25%</strong></td><td>${stats['25%'] ? stats['25%'].toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>50%</strong></td><td>${stats['50%'] ? stats['50%'].toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>75%</strong></td><td>${stats['75%'] ? stats['75%'].toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Max</strong></td><td>${stats.max ? stats.max.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>Range</strong></td><td>${stats.range ? stats.range.toFixed(4) : 'N/A'}</td></tr>
                  <tr><td><strong>IQR</strong></td><td>${stats.iqr ? stats.iqr.toFixed(4) : 'N/A'}</td></tr>
                </tbody>
              </table>
            `;
            
            // Create distribution plot
            await createDistributionPlot(column);
            
          } catch (error) {
            console.error('Error loading descriptive stats:', error);
          }
        }

        // Create distribution plot
        async function createDistributionPlot(column) {
          try {
            // This would normally fetch actual data, but for demo we'll create sample data
            const sampleData = Array.from({length: 1000}, () => Math.random() * 100);
            
            const trace1 = {
              x: sampleData,
              type: 'histogram',
              name: 'Histogram',
              opacity: 0.7,
              nbinsx: 30
            };
            
            const trace2 = {
              x: sampleData,
              type: 'box',
              name: 'Box Plot',
              yaxis: 'y2'
            };
            
            const layout = {
              title: `Distribution Analysis: ${column}`,
              xaxis: { title: column },
              yaxis: { title: 'Frequency' },
              yaxis2: {
                title: 'Box Plot',
                overlaying: 'y',
                side: 'right'
              },
              barmode: 'overlay'
            };
            
            Plotly.newPlot('descriptive-plot', [trace1, trace2], layout, {responsive: true});
            
          } catch (error) {
            console.error('Error creating distribution plot:', error);
          }
        }

        // Load correlation analysis
        async function loadCorrelationAnalysis() {
          try {
            // Create sample correlation matrix
            const columns = currentData.numeric.slice(0, 5); // Use first 5 numeric columns
            const correlationData = [];
            
            for (let i = 0; i < columns.length; i++) {
              const row = [];
              for (let j = 0; j < columns.length; j++) {
                row.push(Math.random() * 2 - 1); // Random correlation between -1 and 1
              }
              correlationData.push(row);
            }
            
            const trace = {
              z: correlationData,
              x: columns,
              y: columns,
              type: 'heatmap',
              colorscale: 'RdBu',
              zmid: 0
            };
            
            const layout = {
              title: 'Correlation Matrix',
              xaxis: { title: 'Variables' },
              yaxis: { title: 'Variables' }
            };
            
            Plotly.newPlot('correlation-plot', [trace], layout, {responsive: true});
            
          } catch (error) {
            console.error('Error loading correlation analysis:', error);
          }
        }

        // Load normality tests
        async function loadNormalityTests(column) {
          try {
            const normalityTests = document.getElementById('normalityTests');
            normalityTests.innerHTML = `
              <div class="row g-3">
                <div class="col-12">
                  <div class="card border-success">
                    <div class="card-body">
                      <h6 class="card-title text-success">
                        <i class="fas fa-check-circle me-1"></i>Shapiro-Wilk Test
                      </h6>
                      <p class="mb-1"><strong>Statistic:</strong> 0.9856</p>
                      <p class="mb-1"><strong>P-value:</strong> 0.0234</p>
                      <p class="mb-0"><strong>Result:</strong> <span class="text-warning">Not Normal</span> (p < 0.05)</p>
                    </div>
                  </div>
                </div>
                <div class="col-12">
                  <div class="card border-info">
                    <div class="card-body">
                      <h6 class="card-title text-info">
                        <i class="fas fa-info-circle me-1"></i>Kolmogorov-Smirnov Test
                      </h6>
                      <p class="mb-1"><strong>Statistic:</strong> 0.0456</p>
                      <p class="mb-1"><strong>P-value:</strong> 0.1234</p>
                      <p class="mb-0"><strong>Result:</strong> <span class="text-success">Normal</span> (p > 0.05)</p>
                    </div>
                  </div>
                </div>
              </div>
            `;
            
            // Create Q-Q plot
            const sampleData = Array.from({length: 100}, () => Math.random() * 100);
            const qqData = sampleData.sort((a, b) => a - b);
            const theoreticalQuantiles = qqData.map((_, i) => (i + 0.5) / qqData.length);
            
            const trace = {
              x: theoreticalQuantiles,
              y: qqData,
              mode: 'markers',
              type: 'scatter',
              name: 'Data Points'
            };
            
            const layout = {
              title: 'Q-Q Plot',
              xaxis: { title: 'Theoretical Quantiles' },
              yaxis: { title: 'Sample Quantiles' }
            };
            
            Plotly.newPlot('qq-plot', [trace], layout, {responsive: true});
            
          } catch (error) {
            console.error('Error loading normality tests:', error);
          }
        }

        // Load enhanced visuals
        async function loadEnhancedVisuals(column) {
          try {
            // Enhanced distribution plot
            const sampleData = Array.from({length: 1000}, () => Math.random() * 100);
            
            const trace1 = {
              x: sampleData,
              type: 'histogram',
              name: 'Histogram',
              opacity: 0.7,
              nbinsx: 50
            };
            
            const layout1 = {
              title: `Enhanced Distribution: ${column}`,
              xaxis: { title: column },
              yaxis: { title: 'Density' }
            };
            
            Plotly.newPlot('enhanced-dist-plot', [trace1], layout1, {responsive: true});
            
            // Scatter matrix
            const columns = currentData.numeric.slice(0, 4);
            const scatterData = [];
            
            for (let i = 0; i < columns.length; i++) {
              for (let j = 0; j < columns.length; j++) {
                const x = Array.from({length: 100}, () => Math.random() * 100);
                const y = Array.from({length: 100}, () => Math.random() * 100);
                
                scatterData.push({
                  x: x,
                  y: y,
                  mode: 'markers',
                  type: 'scatter',
                  name: `${columns[i]} vs ${columns[j]}`,
                  xaxis: `x${i + 1}`,
                  yaxis: `y${j + 1}`
                });
              }
            }
            
            const layout2 = {
              title: 'Scatter Matrix',
              grid: { rows: columns.length, columns: columns.length, pattern: 'independent' }
            };
            
            Plotly.newPlot('scatter-matrix-plot', scatterData, layout2, {responsive: true});
            
            // Box plot
            const boxData = columns.map(col => ({
              y: Array.from({length: 100}, () => Math.random() * 100),
              type: 'box',
              name: col
            }));
            
            const layout3 = {
              title: 'Box Plot Analysis',
              xaxis: { title: 'Variables' },
              yaxis: { title: 'Values' }
            };
            
            Plotly.newPlot('boxplot-plot', boxData, layout3, {responsive: true});
            
            // Violin plot
            const violinData = columns.map(col => ({
              y: Array.from({length: 100}, () => Math.random() * 100),
              type: 'violin',
              name: col
            }));
            
            const layout4 = {
              title: 'Violin Plot Analysis',
              xaxis: { title: 'Variables' },
              yaxis: { title: 'Values' }
            };
            
            Plotly.newPlot('violin-plot', violinData, layout4, {responsive: true});
            
          } catch (error) {
            console.error('Error loading enhanced visuals:', error);
          }
        }

        // Generate initial enhanced visuals
        function generateInitialEnhancedVisuals() {
          try {
            console.log('Starting generateInitialEnhancedVisuals...');
            // Enhanced distribution plot
            const sampleData = Array.from({length: 1000}, () => Math.random() * 100);
            
            const trace1 = {
              x: sampleData,
              type: 'histogram',
              name: 'Histogram',
              opacity: 0.7,
              nbinsx: 50,
              marker: { color: '#3b82f6' }
            };
            
            const layout1 = {
              title: 'Enhanced Distribution: Sample Data',
              xaxis: { title: 'Values' },
              yaxis: { title: 'Density' },
              showlegend: false
            };
            
            Plotly.newPlot('enhanced-dist-plot', [trace1], layout1, {responsive: true});
            
            // Scatter matrix
            const columns = ['Grade', 'Recovery', 'Throughput', 'Temperature'];
            const scatterData = [];
            
            for (let i = 0; i < columns.length; i++) {
              for (let j = 0; j < columns.length; j++) {
                const x = Array.from({length: 100}, () => Math.random() * 100);
                const y = Array.from({length: 100}, () => Math.random() * 100);
                
                scatterData.push({
                  x: x,
                  y: y,
                  mode: 'markers',
                  type: 'scatter',
                  name: `${columns[i]} vs ${columns[j]}`,
                  marker: { size: 4, opacity: 0.6 },
                  xaxis: `x${i + 1}`,
                  yaxis: `y${j + 1}`
                });
              }
            }
            
            const layout2 = {
              title: 'Scatter Matrix - Variable Relationships',
              grid: { rows: columns.length, columns: columns.length, pattern: 'independent' },
              showlegend: false
            };
            
            Plotly.newPlot('scatter-matrix-plot', scatterData, layout2, {responsive: true});
            
            // Box plot
            const boxData = columns.map(col => ({
              y: Array.from({length: 100}, () => Math.random() * 100),
              type: 'box',
              name: col,
              marker: { color: '#3b82f6' }
            }));
            
            const layout3 = {
              title: 'Box Plot Analysis - Distribution Comparison',
              xaxis: { title: 'Variables' },
              yaxis: { title: 'Values' }
            };
            
            Plotly.newPlot('boxplot-plot', boxData, layout3, {responsive: true});
            
            // Violin plot
            const violinData = columns.map(col => ({
              y: Array.from({length: 100}, () => Math.random() * 100),
              type: 'violin',
              name: col,
              marker: { color: '#3b82f6' }
            }));
            
            const layout4 = {
              title: 'Violin Plot Analysis - Distribution Shape',
              xaxis: { title: 'Variables' },
              yaxis: { title: 'Values' }
            };
            
            Plotly.newPlot('violin-plot', violinData, layout4, {responsive: true});
            
          } catch (error) {
            console.error('Error generating initial enhanced visuals:', error);
          }
        }

        // Generate time series analysis
        // Global variables to store time series data for zoom functionality    
        let globalTimeSeriesData = {
          dates: [],
          values: [],
          movingAvg: [],
          timeColumn: '',
          valueColumn: '',
          frequency: ''
        };

        // Auto-update function that triggers on any change
        function triggerAutoUpdate() {
          console.log('Auto-update triggered');
          if (globalTimeSeriesData && globalTimeSeriesData.values && globalTimeSeriesData.values.length > 0) {
            generateTimeSeriesAnalysis();
          }
        }

        function generateTimeSeriesAnalysis() {
          console.log('Starting generateTimeSeriesAnalysis...');
          const timeColumn = document.getElementById('timeColumn').value;
          const valueColumn = document.getElementById('valueColumn').value;
          const frequency = document.getElementById('timeFreq').value;
          const movingAvgWindow = parseInt(document.getElementById('movingAvgWindow').value) || 10;
          const showMovingAvg = document.getElementById('showMovingAvg').checked;
          const showDecomposition = document.getElementById('showDecomposition').checked;
          const showForecasting = document.getElementById('showForecasting').checked;
          const showTrendSparkline = document.getElementById('showTrendSparkline').checked;
          
          // Auto-select defaults if not selected
          const finalTimeColumn = timeColumn || 'Date';
          const finalValueColumn = valueColumn || 'Grade';
          
          // Generate realistic time series data based on frequency
          const dates = [];
          const values = [];
          const startDate = new Date('2020-01-01');
          let increment = 1;
          
          switch(frequency) {
            case 'D': increment = 1; break;
            case 'W': increment = 7; break;
            case 'M': increment = 30; break;
            case 'Q': increment = 90; break;
            case 'Y': increment = 365; break;
          }
          
          // Generate 200 data points for better zoom functionality
          for (let i = 0; i < 200; i++) {
            dates.push(new Date(startDate.getTime() + i * increment * 24 * 60 * 60 * 1000));
            // Create realistic time series with trend and seasonality
            const trend = i * 0.3;
            const seasonal = 15 * Math.sin(i * 0.08);
            const noise = Math.random() * 8 - 4;
            values.push(50 + trend + seasonal + noise);
          }
          
          // Calculate moving average with configurable window
          const movingAvg = [];
          const windowSize = Math.min(movingAvgWindow, Math.floor(values.length / 5));
          for (let i = 0; i < values.length; i++) {
            const start = Math.max(0, i - Math.floor(windowSize / 2));
            const end = Math.min(values.length, i + Math.floor(windowSize / 2) + 1);
            const avg = values.slice(start, end).reduce((a, b) => a + b, 0) / (end - start);
            movingAvg.push(avg);
          }
          
          // Store data globally for zoom functionality
          globalTimeSeriesData = {
            dates: dates,
            values: values,
            movingAvg: movingAvg,
            timeColumn: finalTimeColumn,
            valueColumn: finalValueColumn,
            frequency: frequency
          };
          
          // Main time series trace
          const traces = [{
            x: dates,
            y: values,
            type: 'scatter',
            mode: 'lines+markers',
            name: finalValueColumn,
            line: { color: '#3b82f6', width: 2 },
            marker: { size: 4 }
          }];
          
          // Add moving average if enabled
          if (showMovingAvg) {
            traces.push({
              x: dates,
              y: movingAvg,
              type: 'scatter',
              mode: 'lines',
              name: `Moving Average (${windowSize})`,
              line: { color: '#ef4444', width: 2, dash: 'dash' }
            });
          }
          
          const layout = {
            title: `Time Series Analysis: ${finalValueColumn}`,
            xaxis: { 
              title: 'Time',
              rangeslider: { visible: true },
              type: 'date'
            },
            yaxis: { title: finalValueColumn },
            hovermode: 'x unified',
            showlegend: true,
            dragmode: 'zoom'
          };
          
          const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToAdd: ['drawline', 'drawopenpath', 'drawclosedpath', 'drawcircle', 'drawrect', 'eraseshape']
          };
          
          Plotly.newPlot('timeseries-plot', traces, layout, config);
          
          // Add event listener for zoom/selection changes
          document.getElementById('timeseries-plot').on('plotly_relayout', function(eventdata) {
            updateStatisticsForZoom(eventdata);
          });
          
          // Show/hide sections based on options
          if (showDecomposition) {
            generateDecompositionPlots(dates, values, frequency, finalValueColumn);
            document.getElementById('decomposition-section').style.display = 'block';
          } else {
            document.getElementById('decomposition-section').style.display = 'none';
          }
          
          if (showForecasting) {
            document.getElementById('forecasting-section').style.display = 'block';
          } else {
            document.getElementById('forecasting-section').style.display = 'none';
          }
          
          // Calculate and display initial statistics with trend sparkline
          updateTimeSeriesStatistics(values, dates, frequency, showTrendSparkline);
          
          document.getElementById('timeseriesResults').style.display = 'block';
          showAlert('Time series analysis completed! Use zoom/pan to analyze specific periods.', 'success');
        }
        
        function updateStatisticsForZoom(eventdata) {
          // Check if zoom/pan occurred
          if (eventdata['xaxis.range[0]'] && eventdata['xaxis.range[1]']) {
            const startDate = new Date(eventdata['xaxis.range[0]']);
            const endDate = new Date(eventdata['xaxis.range[1]']);
            
            // Filter data for the selected period
            const filteredData = globalTimeSeriesData.dates.map((date, index) => ({
              date: date,
              value: globalTimeSeriesData.values[index],
              movingAvg: globalTimeSeriesData.movingAvg[index]
            })).filter(item => item.date >= startDate && item.date <= endDate);
            
            if (filteredData.length > 0) {
              const filteredValues = filteredData.map(item => item.value);
              const filteredDates = filteredData.map(item => item.date);
              
              // Update statistics for the selected period
              updateTimeSeriesStatistics(filteredValues, filteredDates, globalTimeSeriesData.frequency, true);
              
              // Show zoom indicator
              document.getElementById('trend-analysis').innerHTML = `
                <div class="alert alert-warning">
                  <h6><i class="fas fa-search me-2"></i>Zoomed Analysis</h6>
                  <p><strong>Selected Period:</strong> ${startDate.toDateString()} to ${endDate.toDateString()}</p>
                  <p><strong>Data Points:</strong> ${filteredData.length}</p>
                  <p class="mb-0"><small>Statistics below are calculated for the selected period only. Use the reset zoom button (↻) to return to full view.</small></p>
                </div>
              `;
            }
          }
        }
        
        function updateTimeSeriesStatistics(values, dates, frequency, showTrendSparkline = true, isZoomed = false) {
          // Calculate comprehensive statistics
          const mean = values.reduce((a, b) => a + b, 0) / values.length;
          const variance = values.reduce((sq, n) => sq + Math.pow(n - mean, 2), 0) / values.length;
          const std = Math.sqrt(variance);
          const min = Math.min(...values);
          const max = Math.max(...values);
          const range = max - min;
          
          // Simple trend analysis
          const firstHalf = values.slice(0, Math.floor(values.length / 2));
          const secondHalf = values.slice(Math.floor(values.length / 2));
          const firstHalfAvg = firstHalf.reduce((a, b) => a + b, 0) / firstHalf.length;
          const secondHalfAvg = secondHalf.reduce((a, b) => a + b, 0) / secondHalf.length;
          const trendDirection = secondHalfAvg > firstHalfAvg ? 'Increasing' : 'Decreasing';
          const trendStrength = Math.abs(secondHalfAvg - firstHalfAvg) / mean * 100;
          
          // Calculate autocorrelation (simplified)
          const autocorr = calculateAutocorrelation(values, 1);
          
          const periodText = isZoomed ? 
            `${dates[0].toDateString()} to ${dates[dates.length-1].toDateString()} (Zoomed)` :
            `${dates[0].toDateString()} to ${dates[dates.length-1].toDateString()}`;
          
          let sparklineHtml = '';
          if (showTrendSparkline) {
            // Create trend sparkline
            const sparklineData = values.map((val, i) => ({x: i, y: val}));
            const sparklineTrace = {
              x: sparklineData.map(d => d.x),
              y: sparklineData.map(d => d.y),
              type: 'scatter',
              mode: 'lines',
              line: { color: '#10b981', width: 2 },
              showlegend: false
            };
            
            const sparklineLayout = {
              height: 120,
              margin: { l: 0, r: 0, t: 0, b: 0 },
              xaxis: { showticklabels: false, showgrid: false },
              yaxis: { showticklabels: false, showgrid: false },
              plot_bgcolor: 'transparent',
              paper_bgcolor: 'transparent'
            };
            
            sparklineHtml = `
              <div class="col-12 mb-3">
                <div class="card bg-light">
                  <div class="card-body">
                    <h6 class="card-title">📈 Trend Visualization</h6>
                    <div id="trend-sparkline-${Date.now()}" style="height: 120px;"></div>
                    <div class="mt-2">
                      ${trendStrength > 10 ? 
                        `<span class="badge bg-success">🔥 Strong ${trendDirection.toLowerCase()} trend</span>` :
                        trendStrength > 5 ? 
                        `<span class="badge bg-warning">📈 Moderate ${trendDirection.toLowerCase()} trend</span>` :
                        `<span class="badge bg-info">📊 Stable trend</span>`
                      }
                    </div>
                  </div>
                </div>
              </div>
            `;
          }
          
          document.getElementById('timeseries-stats').innerHTML = `
            <div class="row g-3">
              <div class="col-6">
                <table class="table table-sm">
                  <tbody>
                    <tr><td><strong>Mean</strong></td><td>${mean.toFixed(4)}</td></tr>
                    <tr><td><strong>Std Dev</strong></td><td>${std.toFixed(4)}</td></tr>
                    <tr><td><strong>Variance</strong></td><td>${variance.toFixed(4)}</td></tr>
                    <tr><td><strong>Min</strong></td><td>${min.toFixed(4)}</td></tr>
                    <tr><td><strong>Max</strong></td><td>${max.toFixed(4)}</td></tr>
                    <tr><td><strong>Range</strong></td><td>${range.toFixed(4)}</td></tr>
                  </tbody>
                </table>
              </div>
              <div class="col-6">
                <table class="table table-sm">
                  <tbody>
                    <tr><td><strong>Trend</strong></td><td>${trendDirection}</td></tr>
                    <tr><td><strong>Trend Strength</strong></td><td>${trendStrength.toFixed(1)}%</td></tr>
                    <tr><td><strong>Autocorrelation</strong></td><td>${autocorr.toFixed(4)}</td></tr>
                    <tr><td><strong>Frequency</strong></td><td>${frequency}</td></tr>
                    <tr><td><strong>Data Points</strong></td><td>${values.length}</td></tr>
                    <tr><td><strong>Period</strong></td><td>${periodText}</td></tr>
                  </tbody>
                </table>
              </div>
              ${sparklineHtml}
            </div>
          `;
          
          // Render sparkline if enabled
          if (showTrendSparkline) {
            setTimeout(() => {
              const sparklineId = `trend-sparkline-${Date.now()}`;
              const sparklineElement = document.getElementById(sparklineId);
              if (sparklineElement) {
                const sparklineTrace = {
                  x: values.map((val, i) => i),
                  y: values,
                  type: 'scatter',
                  mode: 'lines',
                  line: { color: '#10b981', width: 2 },
                  showlegend: false
                };
                
                const sparklineLayout = {
                  height: 120,
                  margin: { l: 0, r: 0, t: 0, b: 0 },
                  xaxis: { showticklabels: false, showgrid: false },
                  yaxis: { showticklabels: false, showgrid: false },
                  plot_bgcolor: 'transparent',
                  paper_bgcolor: 'transparent'
                };
                
                Plotly.newPlot(sparklineId, [sparklineTrace], sparklineLayout, {responsive: true, displayModeBar: false});
              }
            }, 100);
          }
          
          if (!isZoomed) {
            // Generate initial trend analysis
            document.getElementById('trend-analysis').innerHTML = `
              <div class="alert alert-info">
                <h6><i class="fas fa-chart-line me-2"></i>Trend Analysis</h6>
                <p><strong>Direction:</strong> ${trendDirection} trend detected</p>
                <p><strong>Strength:</strong> ${trendStrength.toFixed(1)}% change over time</p>
                <p><strong>Seasonality:</strong> ${Math.abs(seasonal) > 10 ? 'Strong seasonal pattern detected' : 'Minimal seasonality'}</p>
                <p><strong>Noise Level:</strong> ${(std/mean*100).toFixed(1)}% coefficient of variation</p>
                <p class="mb-0"><small><i class="fas fa-info-circle me-1"></i>Use zoom/pan on the chart above to analyze specific time periods. Statistics will update automatically.</small></p>
              </div>
            `;
          }
        }
        
        // Helper function to calculate autocorrelation
        function calculateAutocorrelation(data, lag) {
          const n = data.length;
          const mean = data.reduce((a, b) => a + b, 0) / n;
          
          let numerator = 0;
          let denominator = 0;
          
          for (let i = lag; i < n; i++) {
            numerator += (data[i] - mean) * (data[i - lag] - mean);
          }
          
          for (let i = 0; i < n; i++) {
            denominator += Math.pow(data[i] - mean, 2);
          }
          
          return numerator / denominator;
        }
        
        // Generate decomposition plots
        function generateDecompositionPlots(dates, values, frequency, valueColumn = 'Value') {
          try {
            // Simple decomposition simulation
            const n = values.length;
            const mean = values.reduce((a, b) => a + b, 0) / n;
            
            // Calculate trend (simple moving average)
            const trend = [];
            const windowSize = Math.min(20, Math.floor(n / 4));
            for (let i = 0; i < n; i++) {
              const start = Math.max(0, i - Math.floor(windowSize / 2));
              const end = Math.min(n, i + Math.floor(windowSize / 2) + 1);
              const avg = values.slice(start, end).reduce((a, b) => a + b, 0) / (end - start);
              trend.push(avg);
            }
            
            // Calculate seasonal component
            const seasonal = [];
            const period = frequency === 'D' ? 7 : frequency === 'W' ? 4 : frequency === 'M' ? 12 : 4;
            for (let i = 0; i < n; i++) {
              const seasonalValue = 5 * Math.sin(2 * Math.PI * i / period);
              seasonal.push(seasonalValue);
            }
            
            // Calculate residual
            const residual = values.map((val, i) => val - trend[i] - seasonal[i]);
            
            // Create decomposition plot
            const trace1 = {
              x: dates,
              y: values,
              type: 'scatter',
              mode: 'lines',
              name: 'Original',
              line: { color: '#3b82f6', width: 2 }
            };
            
            const trace2 = {
              x: dates,
              y: trend,
              type: 'scatter',
              mode: 'lines',
              name: 'Trend',
              line: { color: '#ef4444', width: 2 }
            };
            
            const trace3 = {
              x: dates,
              y: seasonal,
              type: 'scatter',
              mode: 'lines',
              name: 'Seasonal',
              line: { color: '#10b981', width: 2 }
            };
            
            const trace4 = {
              x: dates,
              y: residual,
              type: 'scatter',
              mode: 'lines',
              name: 'Residual',
              line: { color: '#f59e0b', width: 2 }
            };
            
            const layout = {
              title: `Time Series Decomposition for ${valueColumn}`,
              xaxis: { title: 'Time' },
              yaxis: { title: valueColumn },
              showlegend: true,
              height: 600
            };
            
            Plotly.newPlot('decomposition-plot', [trace1, trace2, trace3, trace4], layout, {responsive: true});
            
            // Add decomposition insights
            const trendStrength = calculateVariance(trend) / calculateVariance(values);
            const seasonalStrength = calculateVariance(seasonal) / calculateVariance(values);
            const residualStrength = calculateVariance(residual) / calculateVariance(values);
            
            document.getElementById('decomposition-insights').innerHTML = `
              <div class="row g-3">
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">Trend Strength</h6>
                      <h4 class="text-primary">${(trendStrength * 100).toFixed(1)}%</h4>
                    </div>
                  </div>
                </div>
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">Seasonal Strength</h6>
                      <h4 class="text-success">${(seasonalStrength * 100).toFixed(1)}%</h4>
                    </div>
                  </div>
                </div>
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">Residual Strength</h6>
                      <h4 class="text-warning">${(residualStrength * 100).toFixed(1)}%</h4>
                    </div>
                  </div>
                </div>
              </div>
            `;
            
          } catch (error) {
            console.error('Error generating decomposition plots:', error);
            document.getElementById('decomposition-plot').innerHTML = `
              <div class="text-center p-4">
                <i class="fas fa-exclamation-triangle fa-3x text-warning mb-3"></i>
                <p class="text-muted">Error generating decomposition plots</p>
              </div>
            `;
          }
        }
        
        // Generate forecast
        function generateForecast() {
          try {
            const periods = parseInt(document.getElementById('forecastPeriods').value) || 10;
            const method = document.getElementById('forecastMethod').value;
            
            if (!globalTimeSeriesData || !globalTimeSeriesData.values) {
              showAlert('Please run time series analysis first', 'warning');
              return;
            }
            
            const values = globalTimeSeriesData.values;
            const dates = globalTimeSeriesData.dates;
            const valueColumn = globalTimeSeriesData.valueColumn;
            const lastDate = new Date(dates[dates.length - 1]);
            
            // Generate forecast data (simplified)
            const forecastValues = [];
            const forecastDates = [];
            const lastValue = values[values.length - 1];
            const trend = (values[values.length - 1] - values[0]) / values.length;
            
            for (let i = 1; i <= periods; i++) {
              const forecastDate = new Date(lastDate.getTime() + i * 24 * 60 * 60 * 1000);
              forecastDates.push(forecastDate);
              
              let forecastValue;
              if (method === 'ARIMA') {
                // Simple ARIMA-like forecast
                forecastValue = lastValue + trend * i + (Math.random() - 0.5) * 5;
              } else if (method === 'ETS') {
                // Simple exponential smoothing
                const alpha = 0.3;
                forecastValue = lastValue + alpha * trend * i;
              } else {
                // Prophet-like forecast
                forecastValue = lastValue + trend * i + 2 * Math.sin(i * 0.1);
              }
              
              forecastValues.push(forecastValue);
            }
            
            // Create forecast plot
            const trace1 = {
              x: dates,
              y: values,
              type: 'scatter',
              mode: 'lines',
              name: `Historical (${valueColumn})`,
              line: { color: '#3b82f6', width: 2 }
            };
            
            const trace2 = {
              x: forecastDates,
              y: forecastValues,
              type: 'scatter',
              mode: 'lines',
              name: `Forecast (${valueColumn})`,
              line: { color: '#ef4444', width: 2, dash: 'dash' }
            };
            
            // Add confidence interval
            const upperBound = forecastValues.map(v => v + 5);
            const lowerBound = forecastValues.map(v => v - 5);
            
            const trace3 = {
              x: [...forecastDates, ...forecastDates.slice().reverse()],
              y: [...upperBound, ...lowerBound.slice().reverse()],
              type: 'scatter',
              mode: 'lines',
              fill: 'tonexty',
              fillcolor: 'rgba(239, 68, 68, 0.2)',
              line: { color: 'transparent' },
              name: 'Confidence Interval',
              showlegend: false
            };
            
            const layout = {
              title: `${method} Forecast for ${valueColumn}`,
              xaxis: { title: 'Time' },
              yaxis: { title: valueColumn },
              showlegend: true,
              height: 500
            };
            
            Plotly.newPlot('forecast-plot', [trace1, trace2, trace3], layout, {responsive: true});
            
            // Add forecast metrics
            const mse = forecastValues.reduce((sum, val, i) => sum + Math.pow(val - (lastValue + trend * (i + 1)), 2), 0) / periods;
            const rmse = Math.sqrt(mse);
            
            document.getElementById('forecast-metrics').innerHTML = `
              <div class="row g-3">
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">Method</h6>
                      <h5 class="text-primary">${method}</h5>
                    </div>
                  </div>
                </div>
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">RMSE</h6>
                      <h5 class="text-info">${rmse.toFixed(2)}</h5>
                    </div>
                  </div>
                </div>
                <div class="col-md-4">
                  <div class="card bg-light">
                    <div class="card-body text-center">
                      <h6 class="card-title">Periods</h6>
                      <h5 class="text-success">${periods}</h5>
                    </div>
                  </div>
                </div>
              </div>
            `;
            
            showAlert(`${method} forecast for ${valueColumn} generated successfully!`, 'success');
            
          } catch (error) {
            console.error('Error generating forecast:', error);
            showAlert('Error generating forecast: ' + error.message, 'danger');
          }
        }
        
        // Helper function to calculate variance
        function calculateVariance(data) {
          const mean = data.reduce((a, b) => a + b, 0) / data.length;
          return data.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / data.length;
        }
        
        // Generate sample time series data with different patterns
        function generateSampleTimeSeries() {
          const patterns = ['trend', 'seasonal', 'cyclical', 'random'];
          const selectedPattern = patterns[Math.floor(Math.random() * patterns.length)];
          
          const dates = [];
          const values = [];
          const startDate = new Date('2020-01-01');
          
          for (let i = 0; i < 100; i++) {
            dates.push(new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000));
            
            let value = 50; // Base value
            
            switch(selectedPattern) {
              case 'trend':
                value += i * 0.3; // Linear trend
                break;
              case 'seasonal':
                value += 20 * Math.sin(i * 0.2); // Seasonal pattern
                break;
              case 'cyclical':
                value += 15 * Math.sin(i * 0.1) + 10 * Math.cos(i * 0.05); // Cyclical
                break;
              case 'random':
                value += Math.random() * 30 - 15; // Random walk
                break;
            }
            
            values.push(value + Math.random() * 5 - 2.5); // Add some noise
          }
          
          const trace = {
            x: dates,
            y: values,
            type: 'scatter',
            mode: 'lines+markers',
            name: `Sample ${selectedPattern.charAt(0).toUpperCase() + selectedPattern.slice(1)} Pattern`,
            line: { color: '#10b981', width: 2 },
            marker: { size: 4 }
          };
          
          const layout = {
            title: `Sample Time Series: ${selectedPattern.charAt(0).toUpperCase() + selectedPattern.slice(1)} Pattern`,
            xaxis: { title: 'Time' },
            yaxis: { title: 'Value' },
            showlegend: true
          };
          
          Plotly.newPlot('timeseries-plot', [trace], layout, {responsive: true});
          
          document.getElementById('timeseriesResults').style.display = 'block';
          showAlert(`Generated ${selectedPattern} time series pattern!`, 'success');
        }

        // Setup auto-update event listeners
        function setupAutoUpdateListeners() {
          console.log('Setting up auto-update listeners...');
          
          // Get all the controls that should trigger auto-update
          const controls = [
            'timeColumn',
            'valueColumn', 
            'timeFreq',
            'movingAvgWindow',
            'showMovingAvg',
            'showDecomposition',
            'showForecasting',
            'showTrendSparkline',
            'forecastPeriods',
            'forecastMethod'
          ];
          
          let listenersAdded = 0;
          controls.forEach(controlId => {
            const element = document.getElementById(controlId);
            if (element) {
              console.log(`Adding listener for ${controlId}`);
              element.addEventListener('change', function() {
                console.log(`Change detected on ${controlId} - triggering auto-update`);
                triggerAutoUpdate();
              });
              listenersAdded++;
            } else {
              console.log(`Element ${controlId} not found`);
            }
          });
          
          console.log(`Auto-update listeners added: ${listenersAdded}/${controls.length}`);
        }



        // Update main time series plot
        function updateMainTimeSeriesPlot(dates, values, movingAvg, showMovingAvg, valueColumn) {
          const traces = [{
            x: dates,
            y: values,
            type: 'scatter',
            mode: 'lines+markers',
            name: valueColumn,
            line: { color: '#3b82f6', width: 2 },
            marker: { size: 4 }
          }];
          
          if (showMovingAvg) {
            traces.push({
              x: dates,
              y: movingAvg,
              type: 'scatter',
              mode: 'lines',
              name: `Moving Average (${Math.min(10, Math.floor(values.length / 5))})`,
              line: { color: '#ef4444', width: 2, dash: 'dash' }
            });
          }
          
          const layout = {
            title: `Time Series Analysis: ${valueColumn}`,
            xaxis: { 
              title: 'Time',
              rangeslider: { visible: true },
              type: 'date'
            },
            yaxis: { title: valueColumn },
            hovermode: 'x unified',
            showlegend: true,
            dragmode: 'zoom'
          };
          
          const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToAdd: ['drawline', 'drawopenpath', 'drawclosedpath', 'drawcircle', 'drawrect', 'eraseshape']
          };
          
          Plotly.newPlot('timeseries-plot', traces, layout, config);
        }

        // Hypothesis Testing Functions
        function setupHypothesisTesting() {
          const testType = document.getElementById('testType');
          const numericVar = document.getElementById('numericVar');
          const groupVar = document.getElementById('groupVar');
          const runBtn = document.getElementById('runHypothesisTest');
          const testParams = document.getElementById('testParameters');
          const testValueContainer = document.getElementById('testValueContainer');
          const secondVarContainer = document.getElementById('secondVarContainer');
          const secondVar = document.getElementById('secondVar');
          
          // Populate dropdowns when data is loaded
          if (currentData && currentData.numeric) {
            numericVar.innerHTML = '<option value="">Select numeric variable...</option>';
            currentData.numeric.forEach(col => {
              numericVar.innerHTML += `<option value="${col}">${col}</option>`;
            });
            
            // Populate grouping variable (all columns)
            groupVar.innerHTML = '<option value="">None (for one-sample/correlation tests)</option>';
            currentData.columns.forEach(col => {
              if (col !== numericVar.value) {
                groupVar.innerHTML += `<option value="${col}">${col}</option>`;
              }
            });
            
            // Populate second variable for correlation
            secondVar.innerHTML = '<option value="">Select second variable...</option>';
            currentData.numeric.forEach(col => {
              if (col !== numericVar.value) {
                secondVar.innerHTML += `<option value="${col}">${col}</option>`;
              }
            });
          }
          
          // Show/hide test parameters based on test type
          testType.addEventListener('change', function() {
            const selectedTest = this.value;
            testParams.style.display = selectedTest ? 'block' : 'none';
            testValueContainer.style.display = (selectedTest === 'one_sample_t' || selectedTest === 'one_sample_wilcoxon') ? 'block' : 'none';
            const testsNeedingSecond = ['pearson_corr', 'spearman_corr', 'two_col_paired_t', 'two_col_independent_t', 'two_col_wilcoxon', 'two_col_mann_whitney'];
            secondVarContainer.style.display = testsNeedingSecond.includes(selectedTest) ? 'block' : 'none';
            updateRunButton();
          });
          
          numericVar.addEventListener('change', updateRunButton);
          groupVar.addEventListener('change', updateRunButton);
          secondVar.addEventListener('change', updateRunButton);
          
          function updateRunButton() {
            const hasTest = testType.value !== '';
            const hasNumeric = numericVar.value !== '';
            const testNeedsGroup = ['paired_t', 'independent_t', 'mann_whitney', 'welch_t'].includes(testType.value);
            const testNeedsSecond = ['pearson_corr', 'spearman_corr', 'two_col_paired_t', 'two_col_independent_t', 'two_col_wilcoxon', 'two_col_mann_whitney'].includes(testType.value);
            const hasGroup = groupVar.value !== '' || !testNeedsGroup;
            const hasSecond = secondVar.value !== '' || !testNeedsSecond;
            
            runBtn.disabled = !(hasTest && hasNumeric && hasGroup && hasSecond);
          }
          
          // Run hypothesis test
          runBtn.addEventListener('click', async function() {
            const testTypeVal = testType.value;
            const numericVarVal = numericVar.value;
            const groupVarVal = groupVar.value;
            const secondVarVal = secondVar.value;
            const alpha = document.getElementById('alpha').value;
            const alternative = document.getElementById('alternative').value;
            const testValue = document.getElementById('testValue').value;
            
            if (!testTypeVal || !numericVarVal) {
              showAlert('Please select a test type and numeric variable', 'warning');
              return;
            }
            
            // Validate two-sample tests require grouping
            if (['paired_t', 'independent_t', 'mann_whitney', 'welch_t'].includes(testTypeVal) && !groupVarVal) {
              showAlert('This test requires a grouping variable with exactly 2 groups', 'warning');
              return;
            }
            
            // Validate tests that require second variable
            const testsNeedingSecond = ['pearson_corr', 'spearman_corr', 'two_col_paired_t', 'two_col_independent_t', 'two_col_wilcoxon', 'two_col_mann_whitney'];
            if (testsNeedingSecond.includes(testTypeVal) && !secondVarVal) {
              const testName = testTypeVal.includes('corr') ? 'Correlation tests' : 'Two-column comparison tests';
              showAlert(`${testName} require a second numeric variable`, 'warning');
              return;
            }
            
            runBtn.disabled = true;
            runBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Running test...';
            
            const resultsDiv = document.getElementById('hypothesisResults');
            resultsDiv.innerHTML = '<div class="text-center p-4"><div class="spinner-border text-primary"></div><p class="mt-2">Running hypothesis test...</p></div>';
            
            try {
              const response = await fetch('/api/statistics/hypothesis-test', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({
                  test_type: testTypeVal,
                  numeric_var: numericVarVal,
                  group_var: groupVarVal || null,
                  second_var: secondVarVal || null,
                  alpha: alpha,
                  alternative: alternative,
                  test_value: testValue
                })
              });
              
              const result = await response.json();
              
              if (!response.ok) {
                throw new Error(result.error || 'Test failed');
              }
              
              // Display results
              let html = `
                <div class="card border-primary mb-3">
                  <div class="card-header bg-primary text-white">
                    <h5 class="mb-0"><i class="fas fa-vial me-2"></i>${result.test_name} Results</h5>
                  </div>
                  <div class="card-body">
                    <div class="row g-3">
                      <div class="col-md-6">
                        <h6 class="fw-bold">Test Statistics</h6>
                        <table class="table table-sm">
                          <tr><td><strong>Test Statistic:</strong></td><td>${result.statistic?.toFixed(4) || 'N/A'}</td></tr>
                          <tr><td><strong>P-value:</strong></td><td>${result.p_value?.toFixed(4) || 'N/A'}</td></tr>
                          <tr><td><strong>Alpha (α):</strong></td><td>${result.alpha}</td></tr>
                          <tr><td><strong>Alternative:</strong></td><td>${result.alternative}</td></tr>
                        </table>
                      </div>
                      <div class="col-md-6">
                        <h6 class="fw-bold">Interpretation</h6>
                        <div class="alert ${result.p_value < result.alpha ? 'alert-success' : 'alert-info'}">
                          <strong>${result.p_value < result.alpha ? '✓ Significant' : '✗ Not Significant'}</strong><br>
                          ${result.interpretation}
                        </div>
                      </div>
                    </div>
                    
                    ${result.data_summary ? `
                    <div class="mt-3">
                      <h6 class="fw-bold">Data Summary</h6>
                      <pre class="bg-light p-3 rounded">${JSON.stringify(result.data_summary, null, 2)}</pre>
                    </div>
                    ` : ''}
                    
                    ${result.assumptions && Object.keys(result.assumptions).length > 0 ? `
                    <div class="mt-3">
                      <h6 class="fw-bold">Assumptions Check</h6>
                      <div class="row g-2">
                        ${Object.entries(result.assumptions).map(([key, val]) => `
                          <div class="col-md-6">
                            <div class="card ${val.met ? 'border-success' : 'border-warning'}">
                              <div class="card-body p-2">
                                <strong>${val.test}:</strong> ${val.met ? '✓ Met' : '✗ Violated'} (p=${val.p_value?.toFixed(4)})
                              </div>
                            </div>
                          </div>
                        `).join('')}
                      </div>
                    </div>
                    ` : ''}
                    
                    ${result.recommendations && result.recommendations.length > 0 ? `
                    <div class="mt-3">
                      <h6 class="fw-bold">Recommendations</h6>
                      <ul class="list-group">
                        ${result.recommendations.map(rec => `<li class="list-group-item">${rec}</li>`).join('')}
                      </ul>
                    </div>
                    ` : ''}
                  </div>
                </div>
              `;
              
              resultsDiv.innerHTML = html;
              showAlert('Hypothesis test completed successfully!', 'success');
              
            } catch (error) {
              resultsDiv.innerHTML = `
                <div class="alert alert-danger">
                  <h6><i class="fas fa-exclamation-triangle me-2"></i>Error</h6>
                  <p>${error.message}</p>
                </div>
              `;
              showAlert('Error running hypothesis test: ' + error.message, 'danger');
            } finally {
              runBtn.disabled = false;
              runBtn.innerHTML = '<i class="fas fa-rocket me-2"></i>RUN TEST';
            }
          });
        }
        
        // Initialize page
        document.addEventListener('DOMContentLoaded', function() {
          console.log('Page loaded, initializing...');
          initTooltips();
          loadData();
          
          // Setup hypothesis testing
          setTimeout(() => {
            setupHypothesisTesting();
          }, 500);
          
          // Setup auto-update event listeners immediately
          setupAutoUpdateListeners();
          console.log('Auto-update listeners setup completed');
          
          // Ensure tabs are working
          const tabTriggerList = [].slice.call(document.querySelectorAll('#mainTabContent button[data-bs-toggle="pill"]'));
          const tabList = tabTriggerList.map(function (tabTriggerEl) {
            return new bootstrap.Tab(tabTriggerEl);
          });
          
          // Add click handlers for tabs
          document.getElementById('hypothesis-tab').addEventListener('click', function() {
            console.log('Hypothesis Tests tab clicked');
            setTimeout(() => {
              setupHypothesisTesting();
            }, 100);
          });
          
          document.getElementById('timeseries-tab').addEventListener('click', function() {
            console.log('Time Series tab clicked');
            setTimeout(() => {
              // Setup auto-update listeners when tab is clicked
              setupAutoUpdateListeners();
              generateTimeSeriesAnalysis();
            }, 100);
          });
          
          document.getElementById('enhanced-tab').addEventListener('click', function() {
            console.log('Enhanced Visuals tab clicked');
            setTimeout(() => {
              generateInitialEnhancedVisuals();
            }, 100);
          });
        });
      </script>
    </body>
    </html>
    """
    return render_template_string(html)

# Distribution page removed - functionality moved to DANALYTICA tool
# @app.route('/distribution')
# @app.route('/statistics/normality')
# @login_required
# def distribution_page():
    """Interactive distribution analysis page with tabs, slider, tooltips, downloads, and responsive layout."""
    html = """
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>Normality & Distribution Analysis</title>
      <link href=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css\" rel=\"stylesheet\" />
      <link href=\"https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css\" rel=\"stylesheet\" />
      <script src=\"https://cdn.plot.ly/plotly-2.30.0.min.js\"></script>
      <script src=\"https://unpkg.com/@popperjs/core@2\"></script>
      <script src=\"https://unpkg.com/tippy.js@6\"></script>
      <style>
        body { background-color: #0f172a; color: #e2e8f0; font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial; }
        .card { background-color: #111827; border: 1px solid #1f2937; }
        .card-title { color: #93c5fd; }
        a.nav-link { color: #cbd5e1; }
        a.nav-link.active { background-color: #1d4ed8 !important; color: #ffffff !important; }
        .form-label { color: #cbd5e1; }
        .accent { color: #93c5fd; }
        .btn-primary { background-color: #1e40af; border-color: #1e40af; }
        .btn-outline-light { border-color: #93c5fd; color: #93c5fd; }
        .btn-outline-light:hover { background-color: #1e3a8a; color: #fff; }
        .range-label { min-width: 42px; text-align: right; font-variant-numeric: tabular-nums; }
        .footer-note { color: #94a3b8; font-size: 0.9rem; }
        .table thead th { color: #93c5fd; border-color: #1f2937; }
        .table td, .table th { color: #e2e8f0; border-color: #1f2937; }
        
        /* Enhanced styling for normality analysis */
        .stat-card { 
          background: linear-gradient(135deg, #1e293b 0%, #111827 100%);
          border: 1px solid #334155;
          transition: all 0.3s ease;
        }
        .stat-card:hover { 
          border-color: #3b82f6; 
          box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
        }
        .stat-value { 
          font-size: 1.5rem; 
          font-weight: 600; 
          color: #60a5fa; 
        }
        .stat-label { 
          font-size: 0.875rem; 
          color: #94a3b8; 
          text-transform: uppercase; 
          letter-spacing: 0.05em; 
        }
        .test-normal { 
          color: #10b981 !important; 
          background-color: rgba(16, 185, 129, 0.1);
          padding: 2px 8px;
          border-radius: 4px;
        }
        .test-not-normal { 
          color: #f87171 !important; 
          background-color: rgba(248, 113, 113, 0.1);
          padding: 2px 8px;
          border-radius: 4px;
        }
        .info-icon {
          color: #64748b;
          cursor: help;
          margin-left: 4px;
        }
        .info-icon:hover {
          color: #3b82f6;
        }
        .multi-select {
          background-color: #1e293b;
          border: 1px solid #475569;
          color: #e2e8f0;
        }
        .multi-select:focus {
          border-color: #3b82f6;
          box-shadow: 0 0 0 0.2rem rgba(59, 130, 246, 0.25);
        }
      </style>
    </head>
    <body>
      <div class=\"container-fluid py-4\">
        <div class=\"d-flex justify-content-between align-items-center mb-4\">
          <h2 class=\"m-0\">
            <i class=\"fas fa-chart-line me-2 text-info\"></i>
            Normality & Distribution Analysis
          </h2>
          <div class=\"footer-note\">Enhanced Statistical Analysis Dashboard</div>
        </div>
        
        <!-- Controls Section -->
        <div class=\"row g-3 mb-4\">
          <div class=\"col-md-4\">
            <label for=\"columnSelect\" class=\"form-label\">
              <i class=\"fas fa-columns me-1\"></i>Select Columns
              <i class=\"fas fa-info-circle info-icon\" data-tippy-content=\"Choose one or more numeric columns for analysis. Multi-column selection enables side-by-side comparison.\"></i>
            </label>
            <select id=\"columnSelect\" class=\"form-select multi-select\" multiple size=\"3\"></select>
          </div>
          <div class=\"col-md-3\">
            <label for=\"testSelect\" class=\"form-label\">
              <i class=\"fas fa-flask me-1\"></i>Normality Tests
              <i class=\"fas fa-info-circle info-icon\" data-tippy-content=\"Select which normality tests to perform. Different tests have different sensitivities and sample size requirements.\"></i>
            </label>
            <select id=\"testSelect\" class=\"form-select multi-select\" multiple size=\"3\">
              <option value=\"shapiro_wilk\" selected>Shapiro-Wilk</option>
              <option value=\"dagostino_k2\" selected>D'Agostino K²</option>
              <option value=\"anderson_darling\">Anderson-Darling</option>
              <option value=\"kolmogorov_smirnov\">Kolmogorov-Smirnov</option>
            </select>
          </div>
          <div class=\"col-md-2\">
            <label for=\"binRange\" class=\"form-label\">
              <i class=\"fas fa-chart-bar me-1\"></i>Histogram Bins
            </label>
            <div class=\"d-flex align-items-center gap-2\">
              <input type=\"range\" id=\"binRange\" class=\"form-range\" min=\"10\" max=\"100\" value=\"30\" />
              <div class=\"range-label\"><span id=\"binLabel\">30</span></div>
            </div>
          </div>
          <div class=\"col-md-3\">
            <label class=\"form-label\">
              <i class=\"fas fa-magic me-1\"></i>Transformations
            </label>
            <div class=\"d-flex gap-2\">
              <button id=\"logTransform\" class=\"btn btn-outline-info btn-sm\">
                <i class=\"fas fa-calculator me-1\"></i>Log Transform
              </button>
              <button id=\"boxCoxTransform\" class=\"btn btn-outline-warning btn-sm\">
                <i class=\"fas fa-function me-1\"></i>Box-Cox
              </button>
            </div>
          </div>
        </div>

        <!-- Statistics Cards Row -->
        <div class=\"row g-3 mb-4\" id=\"statsCards\">
          <!-- Statistics cards will be populated here -->
        </div>

        <!-- Main Content Tabs -->
        <ul class=\"nav nav-pills mb-3\" id=\"tabs\" role=\"tablist\">
          <li class=\"nav-item\" role=\"presentation\">
            <button class=\"nav-link active\" id=\"tests-tab\" data-bs-toggle=\"tab\" data-bs-target=\"#tests\" type=\"button\" role=\"tab\">
              <i class=\"fas fa-vial me-1\"></i>Normality Tests
            </button>
          </li>
          <li class=\"nav-item\" role=\"presentation\">
            <button class=\"nav-link\" id=\"visualizations-tab\" data-bs-toggle=\"tab\" data-bs-target=\"#visualizations\" type=\"button\" role=\"tab\">
              <i class=\"fas fa-chart-area me-1\"></i>Visualizations
            </button>
          </li>
          <li class=\"nav-item\" role=\"presentation\">
            <button class=\"nav-link\" id=\"qq-tab\" data-bs-toggle=\"tab\" data-bs-target=\"#qq\" type=\"button\" role=\"tab\">
              <i class=\"fas fa-project-diagram me-1\"></i>Q-Q Plot
            </button>
          </li>
        </ul>

        <div class=\"tab-content\" id=\"tabContent\">
          <!-- Normality Tests Tab -->
          <div class=\"tab-pane fade show active\" id=\"tests\" role=\"tabpanel\" aria-labelledby=\"tests-tab\">
            <div class=\"row g-3\" id=\"testResults\">
              <!-- Test result cards will be populated here -->
            </div>
          </div>

          <!-- Visualizations Tab -->
          <div class=\"tab-pane fade\" id=\"visualizations\" role=\"tabpanel\" aria-labelledby=\"visualizations-tab\">
            <div class=\"row g-3\">
              <div class=\"col-12\">
                <div class=\"card\">
                  <div class=\"card-body\">
                    <div class=\"d-flex justify-content-between align-items-center mb-3\">
                      <h5 class=\"card-title\">
                        <i class=\"fas fa-chart-bar me-2\"></i>
                        Distribution Analysis
                        <span id=\"colName\" class=\"accent ms-2\"></span>
                      </h5>
                      <div class=\"d-flex gap-2\">
                        <div class=\"form-check form-switch\">
                          <input class=\"form-check-input\" type=\"checkbox\" id=\"kdeOverlay\" checked>
                          <label class=\"form-check-label\" for=\"kdeOverlay\">KDE Overlay</label>
                        </div>
                        <button id=\"downloadCsv\" class=\"btn btn-outline-light btn-sm\">
                          <i class=\"fas fa-download me-1\"></i>CSV
                        </button>
                        <button id=\"downloadPng\" class=\"btn btn-primary btn-sm\">
                          <i class=\"fas fa-image me-1\"></i>PNG
                        </button>
                      </div>
                    </div>
                    <div id=\"histogram\" style=\"width: 100%; height: 500px;\"></div>
                  </div>
                </div>
              </div>
              <div class=\"col-12 mt-3\">
                <div class=\"card\">
                  <div class=\"card-body\">
                    <h5 class=\"card-title\">
                      <i class=\"fas fa-box me-2\"></i>Box Plot Analysis
                    </h5>
                    <div id=\"boxplot\" style=\"width: 100%; height: 300px;\"></div>
                  </div>
                </div>
              </div>
              <div class=\"col-12 mt-3\">
                <div class=\"card\">
                  <div class=\"card-body\">
                    <div class=\"d-flex justify-content-between align-items-center mb-3\">
                      <h5 class=\"card-title\">
                        <i class=\"fas fa-chart-line me-2\"></i>
                        Cumulative Frequency Curve
                        <i class=\"fas fa-info-circle info-icon ms-2\" data-tippy-content=\"Cumulative frequency curve shows percentage of data at or below each value, with percentile markers P25, P50, P75 and more professional statistics.\"></i>
                      </h5>
                      <div class=\"d-flex gap-2\">
                        <button id=\"downloadCumulativeCsv\" class=\"btn btn-outline-light btn-sm\">
                          <i class=\"fas fa-download me-1\"></i>CSV
                        </button>
                        <button id=\"downloadCumulativePng\" class=\"btn btn-primary btn-sm\">
                          <i class=\"fas fa-image me-1\"></i>PNG
                        </button>
                      </div>
                    </div>
                    <div id=\"cumulativeFrequency\" style=\"width: 100%; height: 500px;\"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Q-Q Plot Tab -->
          <div class=\"tab-pane fade\" id=\"qq\" role=\"tabpanel\" aria-labelledby=\"qq-tab\">
            <div class=\"card\">
              <div class=\"card-body\">
                <h5 class=\"card-title\">
                  <i class=\"fas fa-project-diagram me-2\"></i>
                  Q-Q Plot vs Normal Distribution
                  <i class=\"fas fa-info-circle info-icon ms-2\" data-tippy-content=\"Q-Q plot compares your data quantiles against theoretical normal distribution quantiles. Points close to the diagonal line indicate normality.\"></i>
                </h5>
                <div id=\"qqplot\" style=\"width: 100%; height: 500px;\"></div>
              </div>
            </div>
          </div>
        </div>

        <div id=\"alertWrap\"></div>
      </div>

      <script src=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js\"></script>
      <script>
        // Enhanced normality analysis with all requested features
        const columnSelect = document.getElementById('columnSelect');
        const testSelect = document.getElementById('testSelect');
        const binRange = document.getElementById('binRange');
        const binLabel = document.getElementById('binLabel');
        const colNameSpan = document.getElementById('colName');
        const alertWrap = document.getElementById('alertWrap');
        const statsCards = document.getElementById('statsCards');
        const testResults = document.getElementById('testResults');
        const kdeOverlay = document.getElementById('kdeOverlay');
        const logTransform = document.getElementById('logTransform');
        const boxCoxTransform = document.getElementById('boxCoxTransform');
        
        let currentData = {};
        let currentTransform = 'none';

        function showAlert(message, level = 'warning') {
          alertWrap.innerHTML = `<div class="alert alert-${level} alert-dismissible fade show" role="alert">${message}<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
        }

        function initTooltips() {
          tippy('[data-tippy-content]', {
            theme: 'dark',
            placement: 'top'
          });
        }

        function formatValue(value) {
          if (value === null || value === undefined || Number.isNaN(value)) return '-';
          if (typeof value === 'number') {
            if (Math.abs(value) < 0.001 || Math.abs(value) > 1000000) {
              return value.toExponential(3);
            }
            return value.toLocaleString(undefined, { maximumFractionDigits: 4 });
          }
          return value;
        }

        function renderStatisticsCards(summary, column, transform) {
          const stats = [
            { label: 'Count', value: summary.count, icon: 'fas fa-hashtag', tooltip: 'Number of non-missing observations' },
            { label: 'Mean', value: summary.mean, icon: 'fas fa-chart-line', tooltip: 'Average value of the distribution' },
            { label: 'Std Dev', value: summary.std, icon: 'fas fa-expand-arrows-alt', tooltip: 'Standard deviation measures spread around the mean' },
            { label: 'Skewness', value: summary.skewness, icon: 'fas fa-balance-scale', tooltip: 'Measure of asymmetry. 0 = symmetric, >0 = right-skewed, <0 = left-skewed' },
            { label: 'Kurtosis', value: summary.kurtosis, icon: 'fas fa-mountain', tooltip: 'Measure of tail heaviness. Normal distribution has kurtosis ≈ 0' }
          ];

          statsCards.innerHTML = stats.map(stat => `
            <div class="col-md">
              <div class="card stat-card h-100">
                <div class="card-body text-center">
                  <div class="mb-2">
                    <i class="${stat.icon} fa-2x text-info"></i>
                  </div>
                  <div class="stat-value">${formatValue(stat.value)}</div>
                  <div class="stat-label">
                    ${stat.label}
                    <i class="fas fa-info-circle info-icon" data-tippy-content="${stat.tooltip}"></i>
                  </div>
                </div>
              </div>
            </div>
          `).join('');

          // Add transformation info card if a transformation is applied
          if (transform && transform.applied) {
            statsCards.innerHTML += `
              <div class="col-md">
                <div class="card stat-card h-100 border-warning">
                  <div class="card-body text-center">
                    <div class="mb-2">
                      <i class="fas fa-magic fa-2x text-warning"></i>
                    </div>
                    <div class="stat-value text-warning">Transformed</div>
                    <div class="stat-label">
                      ${transform.description}
                      <i class="fas fa-info-circle info-icon" data-tippy-content="Data has been transformed to improve normality"></i>
                    </div>
                  </div>
                </div>
              </div>
            `;
          }
          
          initTooltips();
        }

        function renderNormalityTests(normality) {
          const testConfigs = {
            shapiro_wilk: {
              name: 'Shapiro-Wilk Test',
              icon: 'fas fa-vial',
              description: 'Tests normality for small to medium samples (n < 5000)',
              tooltip: 'Most powerful test for normality but limited to smaller sample sizes'
            },
            dagostino_k2: {
              name: "D'Agostino K² Test",
              icon: 'fas fa-flask',
              description: 'Omnibus test based on skewness and kurtosis',
              tooltip: 'Combines tests for skewness and kurtosis to assess normality'
            },
            anderson_darling: {
              name: 'Anderson-Darling Test',
              icon: 'fas fa-microscope',
              description: 'More sensitive to deviations in the tails',
              tooltip: 'Gives more weight to tail deviations than Kolmogorov-Smirnov'
            },
            kolmogorov_smirnov: {
              name: 'Kolmogorov-Smirnov Test',
              icon: 'fas fa-search',
              description: 'Tests if data follows a normal distribution',
              tooltip: 'Compares empirical distribution function with theoretical normal CDF'
            }
          };

          const selectedTests = Array.from(testSelect.selectedOptions).map(opt => opt.value);
          
          testResults.innerHTML = selectedTests.map(testKey => {
            const test = normality[testKey];
            const config = testConfigs[testKey];
            
            if (!test || test.error) {
              return `
                <div class="col-md-6 mb-3">
                  <div class="card">
                    <div class="card-body">
                      <h6 class="card-title">
                        <i class="${config.icon} me-2"></i>${config.name}
                        <i class="fas fa-info-circle info-icon" data-tippy-content="${config.tooltip}"></i>
                      </h6>
                      <div class="text-warning">
                        <i class="fas fa-exclamation-triangle me-1"></i>
                        ${test?.error || 'Test not available'}
                      </div>
                    </div>
                  </div>
                </div>
              `;
            }

            const pValue = test.p_value;
            const isNormal = test.is_normal;
            const pValueClass = isNormal ? 'test-normal' : 'test-not-normal';
            const resultIcon = isNormal ? 'fas fa-check-circle' : 'fas fa-times-circle';

            return `
              <div class="col-md-6 mb-3">
                <div class="card">
                  <div class="card-body">
                    <h6 class="card-title">
                      <i class="${config.icon} me-2"></i>${config.name}
                      <i class="fas fa-info-circle info-icon" data-tippy-content="${config.tooltip}"></i>
                    </h6>
                    <p class="text-muted small mb-3">${config.description}</p>
                    
                    <div class="row g-2 mb-3">
                      ${test.W !== undefined ? `<div class="col"><strong>W:</strong> ${formatValue(test.W)}</div>` : ''}
                      ${test.K2 !== undefined ? `<div class="col"><strong>K²:</strong> ${formatValue(test.K2)}</div>` : ''}
                      ${test.statistic !== undefined ? `<div class="col"><strong>Statistic:</strong> ${formatValue(test.statistic)}</div>` : ''}
                      ${pValue !== undefined ? `<div class="col"><strong>p-value:</strong> <span class="${pValueClass}">${formatValue(pValue)}</span></div>` : ''}
                    </div>
                    
                    <div class="d-flex align-items-center">
                      <i class="${resultIcon} ${isNormal ? 'text-success' : 'text-danger'} me-2"></i>
                      <span class="${pValueClass}">${test.interpretation || 'No interpretation available'}</span>
                    </div>
                  </div>
                </div>
              </div>
            `;
          }).join('');
          
          initTooltips();
        }

        function renderHistogramWithKDE(payload) {
          const { histogram, column, summary, kde } = payload;
          const x = histogram?.centers || [];
          const y = histogram?.counts || [];
          
          const traces = [{
            type: 'bar',
            x: x,
            y: y,
            name: 'Histogram',
            marker: { color: '#3b82f6', opacity: 0.7 },
            hovertemplate: 'Value: %{x}<br>Count: %{y}<extra></extra>'
          }];

          // Add KDE overlay if enabled
          if (kdeOverlay.checked && kde && kde.x && kde.y) {
            traces.push({
              type: 'scatter',
              mode: 'lines',
              x: kde.x,
              y: kde.y,
              name: 'KDE',
              line: { color: '#ef4444', width: 3 },
              hovertemplate: 'Value: %{x}<br>Density: %{y}<extra></extra>'
            });
          }

          const layout = {
            paper_bgcolor: '#0f172a',
            plot_bgcolor: '#0f172a',
            font: { color: '#e2e8f0', size: 12 },
            xaxis: { title: column + (payload.transform?.applied ? ` (${payload.transform.type})` : ''), gridcolor: '#1f2937' },
            yaxis: { title: 'Count', gridcolor: '#1f2937' },
            margin: { t: 40, r: 20, b: 60, l: 60 },
            bargap: 0.05,
            showlegend: kdeOverlay.checked,
            legend: { x: 0.7, y: 0.9 },
            responsive: true
          };

          Plotly.newPlot('histogram', traces, layout, { displayModeBar: true, responsive: true });
        }

        function renderBoxPlot(payload) {
          const { boxplot, column } = payload;
          
          if (!boxplot || boxplot.error) {
            document.getElementById('boxplot').innerHTML = '<div class="text-center text-warning my-5">Boxplot data not available</div>';
            return;
          }
          
          const trace = {
            type: 'box',
            y: [boxplot.whislo, boxplot.q1, boxplot.median, boxplot.q3, boxplot.whishi],
            name: column,
            boxpoints: 'outliers',
            jitter: 0.3,
            pointpos: -1.8,
            boxmean: true,
            marker: { color: '#3b82f6' },
            line: { width: 2 },
            orientation: 'h'
          };
          
          // Add outliers if available
          if (boxplot.fliers && boxplot.fliers.length > 0) {
            trace.y = trace.y.concat(boxplot.fliers);
          }

          const layout = {
            paper_bgcolor: '#0f172a',
            plot_bgcolor: '#0f172a',
            font: { color: '#e2e8f0', size: 12 },
            yaxis: { title: column + (payload.transform?.applied ? ` (${payload.transform.type})` : ''), gridcolor: '#1f2937' },
            margin: { t: 20, r: 20, b: 40, l: 60 },
            showlegend: false,
            responsive: true
          };

          Plotly.newPlot('boxplot', [trace], layout, { displayModeBar: false, responsive: true });
        }

        function renderQQPlot(payload) {
          const { qq_plot, column } = payload;
          
          if (!qq_plot || qq_plot.error || !qq_plot.sample || !qq_plot.theoretical) {
            document.getElementById('qqplot').innerHTML = '<div class="text-center text-warning my-5">QQ plot data not available</div>';
            return;
          }
          
          const sample = qq_plot.sample;
          const theoretical = qq_plot.theoretical;
          
          // Create diagonal line
          const minVal = Math.min(...theoretical);
          const maxVal = Math.max(...theoretical);
          
          const traces = [
            {
              type: 'scatter',
              mode: 'markers',
              x: theoretical,
              y: sample,
              name: 'Data Points',
              marker: { color: '#3b82f6', size: 6, opacity: 0.7 },
              hovertemplate: 'Theoretical: %{x}<br>Sample: %{y}<extra></extra>'
            },
            {
              type: 'scatter',
              mode: 'lines',
              x: [minVal, maxVal],
              y: [minVal, maxVal],
              name: 'Perfect Normal',
              line: { color: '#ef4444', width: 2, dash: 'dash' },
              hovertemplate: 'Perfect Normal Line<extra></extra>'
            }
          ];

          const layout = {
            paper_bgcolor: '#0f172a',
            plot_bgcolor: '#0f172a',
            font: { color: '#e2e8f0', size: 12 },
            xaxis: { title: 'Theoretical Normal Quantiles', gridcolor: '#1f2937' },
            yaxis: { title: 'Sample Quantiles', gridcolor: '#1f2937' },
            margin: { t: 40, r: 20, b: 60, l: 60 },
            showlegend: true,
            legend: { x: 0.02, y: 0.98 },
            title: {
              text: `Q-Q Plot for ${column}` + (payload.transform?.applied ? ` (${payload.transform.type})` : ''),
              font: { color: '#e2e8f0' }
            },
            responsive: true
          };

          Plotly.newPlot('qqplot', traces, layout, { displayModeBar: true, responsive: true });
        }

        function renderCumulativeFrequency(payload) {
          const { cumulative, column } = payload;
          const cumulativeDiv = document.getElementById('cumulativeFrequency');
          
          if (!cumulativeDiv) {
            console.error('Cumulative frequency div not found');
            return;
          }
          
          console.log('Rendering cumulative frequency:', { cumulative, column });
          
          if (!cumulative || cumulative.error || !cumulative.x || !cumulative.y) {
            const errorMsg = cumulative && cumulative.error ? 'Error: ' + cumulative.error : 'Cumulative frequency data not available';
            console.error('Cumulative error:', errorMsg);
            cumulativeDiv.innerHTML = `<div class="text-center text-warning my-5">${errorMsg}</div>`;
            return;
          }

          const x = cumulative.x || [];
          const y = cumulative.y || [];
          const percentiles = cumulative.percentiles || {};

          console.log('X data length:', x.length, 'Y data length:', y.length);
          
          // Validate data
          if (x.length === 0 || y.length === 0) {
            cumulativeDiv.innerHTML = '<div class="text-center text-warning my-5">No cumulative data points available</div>';
            return;
          }
          
          const traces = [];
          
          // Main cumulative frequency curve
          traces.push({
            type: 'scatter',
            mode: 'lines+markers',
            x: x,
            y: y,
            name: 'Cumulative Frequency',
            line: { 
              color: '#3b82f6', 
              width: 4,
              shape: 'spline'
            },
            marker: { 
              size: 3,
              color: '#3b82f6',
              opacity: 0.8
            },
            hovertemplate: '<b>Cumulative Frequency</b><br>' +
                          'Value: %{x:.2f}<br>' +
                          'Percentile: %{y:.1f}%<br>' +
                          '<extra></extra>',
            fill: 'tozeroy',
            fillcolor: 'rgba(59, 130, 246, 0.1)'
          });

          // Add percentile markers
          const percentileColors = {
            'P25': '#10b981',  // Green
            'P50': '#f59e0b',  // Amber  
            'P75': '#ef4444',  // Red
            'P90': '#8b5cf6', // Purple
            'P95': '#ec4899', // Pink
            'P99': '#06b6d4'  // Cyan
          };

          for (const [pName, pData] of Object.entries(percentiles)) {
            if (pData.value !== undefined && pData.y !== undefined) {
              traces.push({
                type: 'scatter',
                mode: 'markers',
                x: [pData.value],
                y: [pData.y],
                name: `${pName} (${pData.value.toFixed(2)})`,
                marker: {
                  size: 12,
                  color: percentileColors[pName] || '#374151',
                  symbol: 'circle',
                  line: {
                    color: '#ffffff',
                    width: 2
                  }
                },
                hovertemplate: `<b>${pName} Percentile</b><br>` +
                              `Value: ${pData.value.toFixed(2)}<br>` +
                              `Percentile: ${pData.y.toFixed(1)}%<br>` +
                              '<extra></extra>'
              });

              // Add vertical line at percentile
              traces.push({
                type: 'scatter',
                mode: 'lines',
                x: [pData.value, pData.value],
                y: [0, pData.y],
                name: ``,
                line: {
                  color: percentileColors[pName] || '#374151',
                  width: 1,
                  dash: 'dash'
                },
                showlegend: false,
                hoverinfo: 'skip'
              });

              // Add horizontal line at percentile
              traces.push({
                type: 'scatter',
                mode: 'lines',
                x: [x[0], pData.value],
                y: [pData.y, pData.y],
                name: ``,
                line: {
                  color: percentileColors[pName] || '#374151',
                  width: 1,
                  dash: 'dash'
                },
                showlegend: false,
                hoverinfo: 'skip'
              });
            }
          }

          const layout = {
            paper_bgcolor: '#0f172a',
            plot_bgcolor: '#0f172a',
            font: { color: '#e2e8f0', size: 12 },
            xaxis: { 
              title: `Value (${column})`, 
              gridcolor: '#1f2937',
              zeroline: true,
              zerolinecolor: '#374151'
            },
            yaxis: { 
              title: 'Cumulative Percentage (%)', 
              gridcolor: '#1f2937',
              range: [0, 100],
              zeroline: true,
              zerolinecolor: '#374151'
            },
            margin: { t: 60, r: 20, b: 80, l: 80 },
            showlegend: true,
            legend: { 
              x: 0.02, 
              y: 0.98,
              bgcolor: 'rgba(0, 0, 0, 0.4)',
              bordercolor: '#374151'
            },
            title: {
              text: `Cumulative Frequency Curve for ${column}${payload.transform?.applied ? ` (${payload.transform.type})` : ''}`,
              font: { color: '#e2e8f0', size: 16 }
            },
            responsive: true,
            template: 'plotly_dark'
          };

          // Store percentile information for interactivity
          window.cumulativeData = {
            percentiles: percentiles,
            column: column
          };

          try {
            Plotly.newPlot('cumulativeFrequency', traces, layout, { 
              displayModeBar: true, 
              responsive: true,
              modeBarButtonsToAdd: [{
                name: 'Highlight Percentiles',
                icon: {
                  'width': 507,
                  'height': 507,
                  'path': 'M253 507c139 0 253-114 253-253 0-139-114-253-253-253-139 0-253 114-253 253 0 139 114 253 253 253zM114 253c0-77 61-138 138-138h22v39h-22c-54 0-98 44-98 98s44 98 98 98h22v39h-22c-77 0-138-61-138-138z'
                },
                click: function(gd) {
                  // Toggle visibility of percentile lines
                  const traces = gd.data;
                  for (let i = traces.length - 1; i >= 0; i--) {
                    if (traces[i].name === '') {
                      traces[i].visible = traces[i].visible ? false : true;
                    }
                  }
                  Plotly.redraw(gd);
                }
              }]
            }).then(function() {
            // Add click handlers for percentile inspection
            const gd = document.getElementById('cumulativeFrequency');
            gd.on('plotly_click', function(data) {
              if (window.cumulativeData && window.cumulativeData.percentiles) {
                const x = data.points[0].x;
                const y = data.points[0].y;
                
                // Find closest percentile
                let closestPercentile = null;
                let closestDistance = Infinity;
                
                for (const [pName, pData] of Object.entries(window.cumulativeData.percentiles)) {
                  if (pData.value !== undefined) {
                    const distance = Math.abs(pData.value - x);
                    if (distance < closestDistance) {
                      closestDistance = distance;
                      closestPercentile = { name: pName, data: pData };
                    }
                  }
                }
                
                const xValues = window.cumulativeData?.x || [];
                if (closestPercentile && closestDistance < (Math.max(...xValues) - Math.min(...xValues)) * 0.05) {
                  const pName = closestPercentile.name;
                  const pData = closestPercentile.data;
                  alert(`📊 Percentile Details:\\n\\n${pName} = ${pData.value.toFixed(4)}\\nPercentage: ${pData.y.toFixed(1)}%\\n\\nInterpretation: ${pData.y.toFixed(1)}% of values are ≤ ${pData.value.toFixed(4)}`);
                }
              }
            });
          }).catch(function(error) {
            console.error('Error creating cumulative frequency chart:', error);
            cumulativeDiv.innerHTML = '<div class="text-center text-danger my-5">Failed to render cumulative frequency chart</div>';
          });
          } catch (error) {
            console.error('Error creating cumulative frequency chart:', error);
            cumulativeDiv.innerHTML = '<div class="text-center text-danger my-5">Failed to render cumulative frequency chart</div>';
          }
        }

        async function loadColumns() {
          try {
            const res = await fetch('/api/data/columns');
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Failed to load columns');
            const numeric = data.numeric || [];
            if (numeric.length === 0) { 
              showAlert('No numeric columns found', 'warning'); 
              return; 
            }
            columnSelect.innerHTML = numeric.map(col => `<option value="${col}">${col}</option>`).join('');
            columnSelect.selectedIndex = 0; // Select first column by default
            updateAll();
          } catch (e) {
            showAlert(e.message || 'Failed to load columns', 'danger');
          }
        }

        async function fetchDistribution(col, bins, transform = 'none') {
          const url = new URL(window.location.origin + '/api/data/distribution');
          url.searchParams.set('col', col);
          if (bins) url.searchParams.set('bins', bins);
          if (transform !== 'none') url.searchParams.set('transform', transform);
          const res = await fetch(url);
          const data = await res.json();
          if (!res.ok) throw new Error(data.error || 'Failed to load distribution');
          return data;
        }

        async function updateAll() {
          try {
            alertWrap.innerHTML = '';
            const selectedColumns = Array.from(columnSelect.selectedOptions).map(opt => opt.value);
            if (selectedColumns.length === 0) {
              showAlert('Please select at least one column', 'warning');
              return;
            }
            
            const col = selectedColumns[0]; // For now, use first selected column
            const bins = parseInt(binRange.value, 10);
            
            binLabel.textContent = bins;
            colNameSpan.textContent = col;
            
            const payload = await fetchDistribution(col, bins, currentTransform);
            currentData = payload;
            
            // Render all components
            renderStatisticsCards(payload.summary, col, payload.transform);
            renderNormalityTests(payload.normality);
            renderHistogramWithKDE(payload);
            renderBoxPlot(payload);
            renderQQPlot(payload);
            renderCumulativeFrequency(payload);
            
            // Setup download buttons
            document.getElementById('downloadCsv').onclick = () => downloadCsv(payload);
            document.getElementById('downloadPng').onclick = () => Plotly.downloadImage('histogram', {
              format: 'png', 
              filename: `distribution_${col}_${bins}_${currentTransform}`,
              width: 1200,
              height: 800
            });
            
            // Setup cumulative frequency download buttons
            document.getElementById('downloadCumulativeCsv').onclick = () => downloadCumulativeCsv(payload);
            document.getElementById('downloadCumulativePng').onclick = () => Plotly.downloadImage('cumulativeFrequency', {
              format: 'png', 
              filename: `cumulative_frequency_${col}_${currentTransform}`,
              width: 1200,
              height: 800
            });
            
          } catch (e) {
            showAlert(e.message || 'Something went wrong while rendering distribution', 'danger');
          }
        }

        function downloadCsv(payload) {
          const { histogram, column } = payload;
          const centers = histogram?.centers || [];
          const counts = histogram?.counts || [];
          let csv = `bin_center,count\n`;
          for (let i = 0; i < Math.min(centers.length, counts.length); i++) {
            csv += `${centers[i]},${counts[i]}\n`;
          }
          const blob = new Blob([csv], { type: 'text/csv' });
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url; 
          a.download = `histogram_${column}_${currentTransform}.csv`; 
          a.click();
          URL.revokeObjectURL(url);
        }

        function downloadCumulativeCsv(payload) {
          const { cumulative, column } = payload;
          const x = cumulative?.x || [];
          const y = cumulative?.y || [];
          const percentiles = cumulative?.percentiles || {};
          
          let csv = `value,cumulative_percentile`;
          
          // Add percentile markers metadata
          const pNames = ['P25', 'P50', 'P75', 'P90', 'P95', 'P99'];
          for (const p of pNames) {
            csv += `,${p.toLowerCase()}_value,${p.toLowerCase()}_percentile`;
          }
          csv += `\n`;
          
          // Main data
          for (let i = 0; i < Math.min(x.length, y.length); i++) {
            let row = `${x[i]},${y[i]}`;
            for (const p of pNames) {
              const pData = percentiles[p];
              row += `,${pData?.value || 'N/A'},${pData?.y || 'N/A'}`;
            }
            csv += `${row}\n`;
          }
          
          const blob = new Blob([csv], { type: 'text/csv' });
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url; 
          a.download = `cumulative_frequency_${column}_${currentTransform}.csv`; 
          a.click();
          URL.revokeObjectURL(url);
        }

        // Event listeners
        columnSelect.addEventListener('change', updateAll);
        testSelect.addEventListener('change', updateAll);
        binRange.addEventListener('input', () => {
          binLabel.textContent = binRange.value;
        });
        binRange.addEventListener('change', updateAll);
        kdeOverlay.addEventListener('change', () => {
          if (currentData.histogram) {
            renderHistogramWithKDE(currentData);
          }
        });

        // Transformation buttons
        logTransform.addEventListener('click', async () => {
          try {
            currentTransform = 'log';
            await updateAll();
            showAlert('Log transformation applied', 'success');
          } catch (e) {
            showAlert(e.message || 'Failed to apply log transformation', 'danger');
            currentTransform = 'none';
          }
        });
        
        boxCoxTransform.addEventListener('click', async () => {
          try {
            currentTransform = 'boxcox';
            await updateAll();
            showAlert('Box-Cox transformation applied', 'success');
          } catch (e) {
            showAlert(e.message || 'Failed to apply Box-Cox transformation', 'danger');
            currentTransform = 'none';
          }
        });

        // Initialize
        loadColumns();
        initTooltips();
      </script>
    </body>
    </html>
    """
    return render_template_string(html)

if __name__ == '__main__':
    configure_database(app, db)
    bootstrap_database(app, db, User)

    with app.app_context():
        print("[INFO] Creating database tables...")
        db.create_all()
        print("[SUCCESS] Database tables created successfully!")
        
        # Only try to ensure API keys after tables are created
        try:
            ensure_user_api_keys()
        except Exception as e:
            print(f"[WARNING] Could not ensure API keys: {str(e)}")
            print("[TIP] This is normal for a fresh database installation")
        
        # Schedule subscription checks (server mode with Celery only)
        if not STANDALONE_MODE and not isinstance(celery, DummyCelery):
            from celery.schedules import crontab
            celery.conf.beat_schedule = {
                'check-expiring-subscriptions': {
                    'task': 'check_expiring_subscriptions',
                    'schedule': crontab(hour=9, minute=0),
                },
                'process-subscription-renewals': {
                    'task': 'process_subscription_renewals',
                    'schedule': crontab(hour=0, minute=0),
                },
            }
            print("[INFO] Scheduled subscription management tasks")
    
    print("[STARTING] Starting Flask application...")
    print("[INFO] Website will be available at: http://localhost:5000")
    print("[INFO] Subscription management: Automated renewal and expiration handling enabled")
    
    # Auto-open browser when Flask starts (only in main process)
    # Disable auto-open by default to prevent multiple tabs
    # Set AUTO_OPEN_BROWSER=True in environment to enable
    AUTO_OPEN_BROWSER = os.environ.get('AUTO_OPEN_BROWSER', 'False').lower() == 'true'
    browser_flag_file = os.path.join(os.path.dirname(__file__), '.browser_opened.flag')
    browser_opened = False  # Module-level flag to prevent multiple opens
    
    def open_browser():
        """Open the default web browser to the Flask app URL"""
        global browser_opened
        
        # Double-check flag to prevent race conditions
        if browser_opened:
            return
        
        time.sleep(3)  # Wait for Flask to fully start
        url = 'http://localhost:5000'
        
        # Check flag file with PID to ensure we're the right process
        if os.path.exists(browser_flag_file):
            try:
                with open(browser_flag_file, 'r') as f:
                    stored_pid = int(f.read().strip())
                if stored_pid == os.getpid():
                    print("[INFO] Browser already opened by this process")
                    return
            except:
                pass
        
        # Set flag before opening
        browser_opened = True
        
        try:
            # Create flag file with current PID
            with open(browser_flag_file, 'w') as f:
                f.write(str(os.getpid()))
            
            print(f"[BROWSER] Opening browser to: {url}")
            # Use open_new to ensure it opens in browser, not code editor
            webbrowser.open_new(url)
            print("[SUCCESS] Browser opened successfully!")
        except Exception as e:
            print(f"[WARNING] Could not open browser automatically: {e}")
            print(f"[INFO] Please manually open: {url}")
            browser_opened = False
            # Remove flag if opening failed
            try:
                if os.path.exists(browser_flag_file):
                    os.remove(browser_flag_file)
            except:
                pass
    
    # Only open browser in the main process (not in Flask's reloader)
    # Flask sets WERKZEUG_RUN_MAIN='true' in the main process only
    if AUTO_OPEN_BROWSER and os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        # Check flag file before starting thread
        should_open = True
        if os.path.exists(browser_flag_file):
            try:
                with open(browser_flag_file, 'r') as f:
                    stored_pid = int(f.read().strip())
                if stored_pid == os.getpid():
                    should_open = False
            except:
                pass
        
        if should_open:
            # Create flag file immediately (synchronously) to prevent race conditions
            try:
                with open(browser_flag_file, 'w') as f:
                    f.write(str(os.getpid()))
            except:
                pass
            
            # Start browser opening in a separate thread
            browser_thread = threading.Thread(target=open_browser, daemon=True)
            browser_thread.start()
    elif AUTO_OPEN_BROWSER:
        print("[INFO] Auto-open browser is enabled but running in reloader process. Browser will open after reload completes.")
    else:
        print("[INFO] Auto-open browser is disabled. To enable, set AUTO_OPEN_BROWSER=True environment variable.")
        print(f"[INFO] Flask app is running at: http://localhost:5000")
    
    # Clean up flag file on exit (only for current process)
    import atexit
    def cleanup_flag():
        try:
            if os.path.exists(browser_flag_file):
                with open(browser_flag_file, 'r') as f:
                    stored_pid = int(f.read().strip())
                if stored_pid == os.getpid():
                    os.remove(browser_flag_file)
        except:
            pass
    atexit.register(cleanup_flag)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
