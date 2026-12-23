#!/usr/bin/env python3
"""
Test script for database functionality
"""

import sqlite3
import os
import sys
from datetime import datetime

def test_database_connection():
    """Test database connection"""
    print("🔍 Testing database connection...")
    
    db_paths = [
        'instance/users.db',
        'users.db',
        'data/geometrix.db'
    ]
    
    for db_path in db_paths:
        if os.path.exists(db_path):
            print(f"📁 Found database: {db_path}")
            
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                print(f"✅ Connected to database: {db_path}")
                
                # Get list of tables
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                
                if tables:
                    print(f"📋 Tables in {db_path}:")
                    for table in tables:
                        table_name = table[0]
                        print(f"  - {table_name}")
                        
                        # Get table schema
                        cursor.execute(f"PRAGMA table_info({table_name})")
                        columns = cursor.fetchall()
                        
                        print(f"    Columns in {table_name}:")
                        for column in columns:
                            col_id, col_name, col_type, col_notnull, col_default, col_pk = column
                            print(f"      - {col_name} ({col_type}){' PRIMARY KEY' if col_pk else ''}{' NOT NULL' if col_notnull else ''}{f' DEFAULT {col_default}' if col_default is not None else ''}")
                        
                        # Get row count
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        row_count = cursor.fetchone()[0]
                        print(f"    Row count: {row_count}")
                        
                        # If it's the user table, show some user info
                        if table_name == 'user' and row_count > 0:
                            try:
                                cursor.execute("SELECT id, username, email FROM user LIMIT 5")
                                users = cursor.fetchall()
                                print("    Sample users:")
                                for user in users:
                                    print(f"      - ID: {user[0]}, Username: {user[1]}, Email: {user[2]}")
                            except sqlite3.OperationalError as e:
                                print(f"    ⚠️ Error querying user table: {e}")
                
                else:
                    print(f"⚠️ No tables found in {db_path}")
                
                conn.close()
            
            except Exception as e:
                print(f"❌ Error connecting to database {db_path}: {e}")
        else:
            print(f"⚠️ Database not found: {db_path}")
    
    return True

def test_user_table():
    """Test user table specifically"""
    print("\n🔍 Testing user table...")
    
    db_paths = [
        'instance/users.db',
        'users.db'
    ]
    
    for db_path in db_paths:
        if os.path.exists(db_path):
            print(f"📁 Testing user table in: {db_path}")
            
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Check if user table exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user'")
                if not cursor.fetchone():
                    print(f"⚠️ User table not found in {db_path}")
                    continue
                
                # Check for required columns
                cursor.execute("PRAGMA table_info(user)")
                columns = {row[1]: row for row in cursor.fetchall()}
                
                required_columns = [
                    'id', 'username', 'email', 'password_hash',
                    'created_at', 'trial_start', 'trial_end',
                    'payment_status', 'api_key'
                ]
                
                missing_columns = [col for col in required_columns if col not in columns]
                
                if missing_columns:
                    print(f"❌ Missing columns in user table: {', '.join(missing_columns)}")
                else:
                    print("✅ All required columns exist in user table")
                
                conn.close()
            
            except Exception as e:
                print(f"❌ Error testing user table in {db_path}: {e}")
    
    return True

def main():
    """Main function"""
    print("🚀 Starting database test...")
    
    # Test database connection
    test_database_connection()
    
    # Test user table
    test_user_table()
    
    print("\n✅ Database tests completed!")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
