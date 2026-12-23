"""
GeoMetrix Pro Application Launcher module
Contains functions for launching web applications and dashboards
"""

import os
import sys
import time
import webbrowser
import subprocess
import platform
import glob

def launch_web_app(env=None):
    """Launch the Flask web application"""
    if env is None:
        env = os.environ.copy()
    
    # Extract settings from environment if provided, otherwise use defaults
    theme = env.get("GEOMETRIX_THEME", "dark")
    port = env.get("GEOMETRIX_WEB_PORT", "5000")
    
    # Set environment variables
    env["GEOMETRIX_ENTERPRISE"] = "true"
    env["GEOMETRIX_THEME"] = theme
    
    # Check and set database directory permissions
    try:
        import sqlite3
        
        # Ensure instance directory exists (for Flask SQLite)
        instance_dir = "instance"
        if not os.path.exists(instance_dir):
            os.makedirs(instance_dir)
            print(f"✅ Created Flask instance directory: {instance_dir}")
            
        # Check for existing database files that might be locked
        users_db = "users.db"
        if os.path.exists(users_db):
            try:
                # Try to open the database to check if it's locked
                conn = sqlite3.connect(users_db, timeout=1)
                conn.close()
                print("✅ Database check: users.db is accessible")
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e).lower():
                    print("⚠️ Database is locked. Attempting to repair...")
                    # Try to create a backup and reset
                    import shutil
                    backup_file = f"users.db.bak.{int(time.time())}"
                    try:
                        shutil.copy2(users_db, backup_file)
                        print(f"✅ Created database backup: {backup_file}")
                        # Set repair flag
                        env["GEOMETRIX_DB_LOCKED"] = "true"
                    except Exception as backup_error:
                        print(f"❌ Failed to create database backup: {str(backup_error)}")
                elif "disk I/O error" in str(e).lower() or "database disk image is malformed" in str(e).lower():
                    print("⚠️ Database is corrupted. Setting repair flag...")
                    env["GEOMETRIX_DB_CORRUPT"] = "true"
    except ImportError:
        print("⚠️ SQLite3 module not available for database check")
    except Exception as e:
        print(f"⚠️ Error during database check: {str(e)}")
    
    try:
        # Check for Flask app.py
        if not os.path.exists("app.py"):
            print("⚠️ app.py not found in current directory. Searching for alternatives...")
            app_files = glob.glob("**/app.py", recursive=True)
            if app_files:
                app_path = app_files[0]
                print(f"✅ Found alternative app.py at: {app_path}")
            else:
                print("❌ No Flask app.py found in the project")
                return None
        else:
            app_path = "app.py"
        
        # Start Flask app in background
        print("⏳ Starting web server...")
        process = subprocess.Popen(
            [sys.executable, app_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # Wait for app to start
        time.sleep(3)
        
        # Open browser
        print("🌐 Opening web browser...")
        webbrowser.open(f'http://localhost:{port}')
        
        print("✅ GeoMetrix Pro Enterprise Portal started successfully!")
        print(f"📖 Access the application at: http://localhost:{port}")
        
        return process
    except Exception as e:
        print(f"❌ Error starting web application: {e}")
        print("💡 Make sure you have installed the requirements:")
        print("   pip install -r requirements.txt")
        return None

def launch_dashboard(env=None):
    """Launch the Streamlit dashboard"""
    if env is None:
        env = os.environ.copy()
    
    # Extract settings from environment if provided, otherwise use defaults
    theme = env.get("GEOMETRIX_THEME", "dark")
    port = env.get("GEOMETRIX_STREAMLIT_PORT", "8501")
    
    # Set environment variables
    env["GEOMETRIX_ENTERPRISE"] = "true"
    env["GEOMETRIX_THEME"] = theme
    
    # Kill any existing Streamlit processes
    if platform.system() == 'Windows':
        os.system("taskkill /f /im streamlit.exe 2>nul")
    else:
        os.system("pkill -f streamlit")
        
    time.sleep(1)
    
    try:
        print("⏳ Starting analytics dashboard...")
        
        # Check if enhanced version exists, otherwise use regular version
        app_file = "Geometallurgy1011_enhanced.py"
        if not os.path.exists(app_file):
            print(f"❌ Error: {app_file} not found.")
            return None
            
        process = subprocess.Popen(
            ["streamlit", "run", app_file, "--server.port", str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # Wait for app to start
        time.sleep(3)
        
        # Open browser
        print("🌐 Opening analytics dashboard...")
        webbrowser.open(f'http://localhost:{port}')
        
        print("✅ GeoMetrix Pro Analytics Dashboard started successfully!")
        print(f"📊 Access the dashboard at: http://localhost:{port}")
        
        return process
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")
        print("💡 Make sure you have installed the requirements:")
        print("   pip install -r requirements.txt")
        return None
