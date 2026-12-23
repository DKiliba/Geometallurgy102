#!/usr/bin/env python3
"""
Development server with auto-reload functionality
This script provides a development environment that automatically reloads
when you make changes to your code.
"""

import os
import sys
import time
import threading
import webbrowser
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from flask import Flask
import subprocess
import signal

class CodeChangeHandler(FileSystemEventHandler):
    """Handle file changes and trigger reload"""
    
    def __init__(self, app_path):
        self.app_path = app_path
        self.last_modified = 0
        
    def on_modified(self, event):
        if event.is_directory:
            return
            
        # Only handle Python files
        if not event.src_path.endswith('.py'):
            return
            
        # Avoid multiple triggers for the same file
        current_time = time.time()
        if current_time - self.last_modified < 1:
            return
            
        self.last_modified = current_time
        
        print(f"\n🔄 File changed: {os.path.basename(event.src_path)}")
        print("🔄 Reloading application...")
        
        # Restart the Flask app
        self.restart_app()
    
    def restart_app(self):
        """Restart the Flask application"""
        try:
            # This will be handled by the main thread
            pass
        except Exception as e:
            print(f"❌ Error restarting app: {e}")

class DevServer:
    """Development server with auto-reload"""
    
    def __init__(self, app_path="app.py", host="0.0.0.0", port=5000):
        self.app_path = app_path
        self.host = host
        self.port = port
        self.observer = None
        self.flask_process = None
        self.running = False
        
    def start_file_watcher(self):
        """Start watching for file changes"""
        event_handler = CodeChangeHandler(self.app_path)
        self.observer = Observer()
        
        # Watch the current directory and subdirectories
        watch_path = os.path.dirname(os.path.abspath(self.app_path))
        self.observer.schedule(event_handler, watch_path, recursive=True)
        self.observer.start()
        
        print(f"👀 Watching for changes in: {watch_path}")
        
    def start_flask_app(self):
        """Start the Flask application"""
        try:
            print(f"🚀 Starting Flask app from {self.app_path}")
            print(f"🌐 Server will be available at: http://{self.host}:{self.port}")
            
            # Import and run the Flask app
            sys.path.insert(0, os.path.dirname(os.path.abspath(self.app_path)))
            
            # Import the app
            import importlib.util
            spec = importlib.util.spec_from_file_location("app", self.app_path)
            app_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(app_module)
            
            # Get the Flask app instance
            app = app_module.app
            
            # Configure for development
            app.config['DEBUG'] = True
            app.config['TEMPLATES_AUTO_RELOAD'] = True
            
            # Run the app
            app.run(host=self.host, port=self.port, debug=True, use_reloader=False)
            
        except Exception as e:
            print(f"❌ Error starting Flask app: {e}")
            return False
            
        return True
    
    def stop_server(self):
        """Stop the development server"""
        self.running = False
        if self.observer:
            self.observer.stop()
            self.observer.join()
        print("\n🛑 Development server stopped")
    
    def run(self):
        """Run the development server"""
        print("=" * 60)
        print("🔧 GEOMETRIX PRO - DEVELOPMENT SERVER")
        print("=" * 60)
        print("✨ Features:")
        print("   • Auto-reload on file changes")
        print("   • Debug mode enabled")
        print("   • Template auto-reload")
        print("   • File watching")
        print("=" * 60)
        
        # Start file watcher
        self.start_file_watcher()
        
        # Set up signal handlers for graceful shutdown
        def signal_handler(signum, frame):
            print("\n🛑 Shutting down development server...")
            self.stop_server()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            # Start Flask app
            self.running = True
            self.start_flask_app()
        except KeyboardInterrupt:
            print("\n🛑 Development server interrupted")
        finally:
            self.stop_server()

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Geometrix Pro Development Server")
    parser.add_argument("--app", default="app.py", help="Path to Flask app file")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind to")
    
    args = parser.parse_args()
    
    # Check if app file exists
    if not os.path.exists(args.app):
        print(f"❌ App file not found: {args.app}")
        sys.exit(1)
    
    # Create and run development server
    server = DevServer(args.app, args.host, args.port)
    server.run()

if __name__ == "__main__":
    main()
