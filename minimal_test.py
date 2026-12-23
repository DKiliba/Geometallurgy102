#!/usr/bin/env python3
"""
Minimal Flask-SQLAlchemy test to isolate database schema issues
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import os

# Create a minimal Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Define a minimal User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    trial_start = db.Column(db.DateTime, default=datetime.now)
    trial_end = db.Column(db.DateTime, default=lambda: datetime.now() + timedelta(days=30))
    payment_status = db.Column(db.String(50), default='none')
    api_key = db.Column(db.String(100), nullable=True)

def test_schema_creation():
    """Test schema creation"""
    # Delete test.db if it exists
    if os.path.exists('test.db'):
        os.remove('test.db')
        print("✅ Deleted existing test.db")
    
    # Create all tables
    with app.app_context():
        db.create_all()
        print("✅ Created all tables")
        
        # Verify that all columns exist
        import sqlite3
        conn = sqlite3.connect('test.db')
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(user)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()
        
        required_columns = {
            'id', 'username', 'email', 'password_hash',
            'created_at', 'trial_start', 'trial_end',
            'payment_status', 'api_key'
        }
        
        missing_columns = required_columns - columns
        if missing_columns:
            print(f"❌ Missing columns: {missing_columns}")
            return False
        
        print(f"✅ All required columns exist: {', '.join(columns)}")
        return True

if __name__ == "__main__":
    print("🔧 Minimal SQLAlchemy Test")
    success = test_schema_creation()
    
    # Clean up
    if os.path.exists('test.db'):
        os.remove('test.db')
        print("✅ Cleaned up test.db")
    
    print("✅ Test completed successfully" if success else "❌ Test failed")
