#!/usr/bin/env python3
"""
Database repair utility for GeoMetrix Pro
This script provides direct access to database repair functions
"""

import os
import sys
import time
import argparse
import sqlite3
import shutil
import importlib.util
import json

def backup_database(db_path):
    """Create a backup of the database"""
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} doesn't exist, nothing to backup")
        return False
    
    backup_file = f"{db_path}.backup.{int(time.time())}"
    try:
        shutil.copy2(db_path, backup_file)
        print(f"✅ Database backed up to {backup_file}")
        return backup_file
    except Exception as e:
        print(f"❌ Failed to backup database: {str(e)}")
        return False

def check_database_integrity(db_path):
    """Check database integrity"""
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} doesn't exist")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0] == 'ok':
            print("✅ Database integrity check passed")
            return True
        else:
            print("❌ Database integrity check failed")
            if result:
                print(f"Error: {result[0]}")
            return False
    except sqlite3.Error as e:
        print(f"❌ Database error during integrity check: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during integrity check: {str(e)}")
        return False

def print_schema(db_path):
    """Print database schema"""
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} doesn't exist")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = cursor.fetchall()
        
        print(f"Found {len(tables)} tables in {db_path}:")
        
        for table in tables:
            table_name = table[0]
            print(f"\n📋 Table: {table_name}")
            
            # Get table schema
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            print("Columns:")
            for col in columns:
                cid, name, type_, notnull, default_value, pk = col
                print(f"  - {name} ({type_}){' PRIMARY KEY' if pk else ''}{' NOT NULL' if notnull else ''}{f' DEFAULT {default_value}' if default_value is not None else ''}")
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            print(f"Row count: {row_count}")
        
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Database error printing schema: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error printing schema: {str(e)}")
        return False

def export_schema(db_path, output_file="schema_export.json"):
    """Export database schema to JSON"""
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} doesn't exist")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        schema = {
            "file": db_path,
            "size": os.path.getsize(db_path),
            "tables": {}
        }
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = cursor.fetchall()
        
        for table in tables:
            table_name = table[0]
            
            # Get table schema
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            schema["tables"][table_name] = {
                "columns": [
                    {
                        "name": col[1],
                        "type": col[2],
                        "notnull": bool(col[3]),
                        "default": col[4],
                        "pk": bool(col[5])
                    }
                    for col in columns
                ]
            }
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            schema["tables"][table_name]["row_count"] = row_count
        
        conn.close()
        
        with open(output_file, 'w') as f:
            json.dump(schema, f, indent=2)
            
        print(f"✅ Schema exported to {output_file}")
        return True
    except sqlite3.Error as e:
        print(f"❌ Database error exporting schema: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error exporting schema: {str(e)}")
        return False

def repair_no_such_column_errors(db_path):
    """Attempt to repair 'no such column' errors by adding missing columns"""
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} doesn't exist")
        return False

    # Define the expected schema for the User model
    expected_user_columns = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "username": "TEXT UNIQUE",
        "email": "TEXT UNIQUE",
        "password_hash": "TEXT",
        "first_name": "TEXT",
        "last_name": "TEXT",
        "company": "TEXT",
        "role": "TEXT DEFAULT 'user'",
        "subscription_tier": "TEXT DEFAULT 'free'",
        "subscription_expires": "TEXT",
        "is_verified": "BOOLEAN DEFAULT 0",
        "verification_token": "TEXT",
        "reset_token": "TEXT",
        "reset_expires": "TEXT",
        "created_at": "TEXT",
        "last_login": "TEXT",
        "login_count": "INTEGER DEFAULT 0",
        "api_key": "TEXT"
    }
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if user table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user'")
        user_table_exists = cursor.fetchone() is not None
        
        if not user_table_exists:
            print("❌ User table doesn't exist - cannot repair")
            return False
        
        # Get current columns
        cursor.execute("PRAGMA table_info(user)")
        current_columns = {row[1]: row[2] for row in cursor.fetchall()}
        
        print(f"Current user table has {len(current_columns)} columns")
        
        # Check for missing columns
        missing_columns = []
        for col_name, col_type in expected_user_columns.items():
            if col_name not in current_columns:
                missing_columns.append((col_name, col_type))
        
        if missing_columns:
            print(f"Found {len(missing_columns)} missing columns")
            
            # Try to add each missing column
            for col_name, col_type in missing_columns:
                try:
                    print(f"Adding missing column: {col_name} ({col_type})")
                    cursor.execute(f"ALTER TABLE user ADD COLUMN {col_name} {col_type}")
                    conn.commit()
                except sqlite3.Error as e:
                    print(f"❌ Error adding column {col_name}: {str(e)}")
            
            print("✅ Added missing columns to user table")
        else:
            print("✅ User table has all expected columns")
        
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Database error during repair: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during repair: {str(e)}")
        return False

def create_fresh_database(db_path):
    """Create a fresh database with correct schema"""
    if os.path.exists(db_path):
        backup_file = backup_database(db_path)
        if backup_file:
            print(f"Created backup at {backup_file}")
            try:
                os.remove(db_path)
                print(f"Removed existing database {db_path}")
            except Exception as e:
                print(f"❌ Failed to remove existing database: {str(e)}")
                return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create user table
        cursor.execute('''
        CREATE TABLE user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT UNIQUE,
            password_hash TEXT,
            first_name TEXT,
            last_name TEXT,
            company TEXT,
            role TEXT DEFAULT 'user',
            subscription_tier TEXT DEFAULT 'free',
            subscription_expires TEXT,
            is_verified BOOLEAN DEFAULT 0,
            verification_token TEXT,
            reset_token TEXT,
            reset_expires TEXT,
            created_at TEXT,
            last_login TEXT,
            login_count INTEGER DEFAULT 0,
            api_key TEXT
        )
        ''')
        
        # Create consultation_request table
        cursor.execute('''
        CREATE TABLE consultation_request (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subject TEXT,
            description TEXT,
            priority TEXT,
            status TEXT,
            category TEXT,
            budget_range TEXT,
            timeline TEXT,
            contact_preference TEXT,
            created_at TEXT,
            updated_at TEXT,
            admin_notes TEXT,
            assigned_to TEXT,
            FOREIGN KEY (user_id) REFERENCES user (id)
        )
        ''')
        
        # Create analysis_session table
        cursor.execute('''
        CREATE TABLE analysis_session (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            session_name TEXT,
            data_file TEXT,
            analysis_type TEXT,
            parameters TEXT,
            results TEXT,
            status TEXT,
            created_at TEXT,
            completed_at TEXT,
            execution_time REAL,
            FOREIGN KEY (user_id) REFERENCES user (id)
        )
        ''')
        
        # Create scheduled_task table
        cursor.execute('''
        CREATE TABLE scheduled_task (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            task_name TEXT,
            task_type TEXT,
            schedule TEXT,
            parameters TEXT,
            is_active BOOLEAN,
            status TEXT,
            last_run TEXT,
            next_run TEXT,
            created_at TEXT,
            updated_at TEXT,
            FOREIGN KEY (user_id) REFERENCES user (id)
        )
        ''')
        
        conn.commit()
        conn.close()
        
        print(f"✅ Created fresh database at {db_path}")
        return True
    except sqlite3.Error as e:
        print(f"❌ Database error creating fresh database: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error creating fresh database: {str(e)}")
        return False

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Database repair utility for GeoMetrix Pro")
    parser.add_argument("--db", type=str, default="users.db", help="Path to database file")
    parser.add_argument("--check", action="store_true", help="Check database integrity")
    parser.add_argument("--schema", action="store_true", help="Print database schema")
    parser.add_argument("--export", action="store_true", help="Export schema to JSON")
    parser.add_argument("--repair", action="store_true", help="Repair 'no such column' errors")
    parser.add_argument("--fresh", action="store_true", help="Create fresh database (CAUTION: deletes existing data)")
    
    args = parser.parse_args()
    
    db_path = args.db
    
    if args.check:
        check_database_integrity(db_path)
    
    if args.schema:
        print_schema(db_path)
    
    if args.export:
        export_schema(db_path)
    
    if args.repair:
        repair_no_such_column_errors(db_path)
    
    if args.fresh:
        confirm = input("⚠️ This will create a fresh database and DELETE ALL EXISTING DATA. Type 'yes' to confirm: ")
        if confirm.lower() == "yes":
            create_fresh_database(db_path)
        else:
            print("Operation cancelled")

if __name__ == "__main__":
    main()
