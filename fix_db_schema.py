#!/usr/bin/env python3
"""
Fix database schema by adding missing columns
"""

import sqlite3
import os
import sys
import time

def fix_db_schema():
    """Add missing columns to the user table in the database"""
    db_file = "users.db"
    
    # Check if database exists
    if not os.path.exists(db_file):
        print(f"Error: Database file {db_file} not found")
        return False
        
    # Create backup before modifying
    backup_file = f"users.db.backup.{int(time.time())}"
    try:
        import shutil
        shutil.copy2(db_file, backup_file)
        print(f"Created database backup: {backup_file}")
    except Exception as e:
        print(f"Warning: Could not create backup: {str(e)}")
    
    # Connect to the database
    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Get existing columns in the user table
        cursor.execute("PRAGMA table_info(user)")
        columns = [row[1] for row in cursor.fetchall()]
        
        # Define missing columns to add
        missing_columns = {
            "trial_start": "DATETIME",
            "trial_end": "DATETIME",
            "payment_status": "TEXT DEFAULT 'trial'"
        }
        
        # Add missing columns if they don't exist
        for column, column_type in missing_columns.items():
            if column not in columns:
                print(f"Adding missing column: {column}")
                try:
                    cursor.execute(f"ALTER TABLE user ADD COLUMN {column} {column_type}")
                    print(f"Successfully added column {column}")
                except sqlite3.OperationalError as e:
                    print(f"Error adding column {column}: {str(e)}")
        
        # Commit changes
        conn.commit()
        print("Database schema updated successfully")
        
        # Verify columns were added
        cursor.execute("PRAGMA table_info(user)")
        new_columns = [row[1] for row in cursor.fetchall()]
        for column in missing_columns:
            if column in new_columns:
                print(f"Verified column exists: {column}")
            else:
                print(f"Warning: Column {column} was not added correctly")
                
        return True
        
    except Exception as e:
        print(f"Error fixing database schema: {str(e)}")
        return False
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    print("Running database schema fix...")
    success = fix_db_schema()
    if success:
        print("Database repair completed successfully")
    else:
        print("Database repair failed")
    sys.exit(0 if success else 1)