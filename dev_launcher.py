#!/usr/bin/env python3
"""
Simple development launcher for Geometrix Pro
This provides auto-reload functionality for development
"""

import os
import sys
import time
import webbrowser
from flask import Flask

def launch_dev_server():
    """Launch the development server with auto-reload"""
    
    print("=" * 60)
    print("🔧 GEOMETRIX PRO - DEVELOPMENT MODE")
    print("=" * 60)
    print("✨ Development features enabled:")
    print("   • Auto-reload on code changes")
    print("   • Debug mode active")
    print("   • Template auto-reload")
    print("   • Detailed error messages")
    print("=" * 60)
    
    # Set environment variables for development
    os.environ['FLASK_ENV'] = 'development'
    os.environ['FLASK_DEBUG'] = '1'
    
    # Import and configure the app
    try:
        # Import the main app
        from app import app
        
        # Configure for development
        app.config['DEBUG'] = True
        app.config['TEMPLATES_AUTO_RELOAD'] = True
        
        print("🚀 Starting development server...")
        print("🌐 Server will be available at: http://localhost:5000")
        print("📝 Make changes to your code and the server will auto-reload!")
        print("🛑 Press Ctrl+C to stop the server")
        print("=" * 60)
        
        # Open browser automatically
        def open_browser():
            time.sleep(2)  # Wait for server to start
            webbrowser.open('http://localhost:5000')
        
        # Start browser in a separate thread
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
        
        # Run the Flask app with auto-reload
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True,
            use_reloader=True,
            threaded=True
        )
        
    except ImportError as e:
        print(f"❌ Error importing app: {e}")
        print("Make sure app.py exists and is properly configured")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error starting development server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import threading
    launch_dev_server()
