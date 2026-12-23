#!/usr/bin/env python3
"""
DANALYTICA Enterprise Launcher

This script provides a professional launcher for the DANALYTICA Enterprise platform,
with options for different deployment modes and configurations.

Usage:
    python launch_danalytica.py [options]

Options:
    --mode          Mode to launch (web, desktop, both) [default: both]
    --theme         Theme to use (light, dark) [default: dark]
    --debug         Enable debug mode [default: False]
    --port          Port for web application [default: 5000]
    --streamlit-port Port for Streamlit application [default: 8501]
"""

import os
import sys
import time
import webbrowser
import platform
import argparse
import subprocess
import logging
import json
import threading
import shutil
from datetime import datetime

# Ensure modules can be found
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import local modules if they exist
try:
    # Try to import the connect_modules script first
    try:
        import connect_modules
    except ImportError:
        print("Note: connect_modules.py not found, continuing without it")
    
    # Try to import other modules
    try:
        import streamlit_enhancements
        ENHANCEMENTS_AVAILABLE = True
    except ImportError:
        ENHANCEMENTS_AVAILABLE = False

    try:
        import enhanced_charts
        CHARTS_AVAILABLE = True
    except ImportError:
        CHARTS_AVAILABLE = False
except Exception as e:
    print(f"Note: Error importing modules: {str(e)}")
    ENHANCEMENTS_AVAILABLE = False
    CHARTS_AVAILABLE = False

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("logs/launcher.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("DanalyticaLauncher")

class DanalyticaLauncher:
    """DANALYTICA Launcher class for managing application startup"""
    
    def __init__(self, args):
        """Initialize launcher with command line arguments"""
        self.mode = args.mode
        self.theme = args.theme
        self.debug = args.debug
        self.web_port = args.port
        self.streamlit_port = args.streamlit_port
        self.processes = []
        self.env = os.environ.copy()
        self.env["GEOMETRIX_THEME"] = self.theme
        self.env["GEOMETRIX_ENTERPRISE"] = "true"
        self.log_startup = {"timestamp": datetime.now().isoformat(), "success": False}
        
    def check_dependencies(self):
        """Check if all required dependencies are installed"""
        logger.info("Checking dependencies...")
        
        try:
            # Check Python version
            python_version = platform.python_version_tuple()
            if int(python_version[0]) < 3 or (int(python_version[0]) == 3 and int(python_version[1]) < 8):
                logger.warning(f"Python {platform.python_version()} detected. Python 3.8+ is recommended.")
            else:
                logger.info(f"Python {platform.python_version()} detected.")
            
                        # Check required modules
            required_modules = [
                'flask', 'streamlit', 'numpy', 'plotly', 'matplotlib'
            ]
            missing_modules = []
            
            for module in required_modules:
                try:
                    __import__(module)
                except ImportError:
                    missing_modules.append(module)
            
            if missing_modules:
                logger.warning(f"Missing modules: {', '.join(missing_modules)}")
                logger.info("Installing core dependencies...")
                
                try:
                    # Install core dependencies only - avoid complex packages
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
                    for module in missing_modules:
                        try:
                            logger.info(f"Installing {module}...")
                            subprocess.check_call([sys.executable, "-m", "pip", "install", module])
                        except Exception as e:
                            logger.warning(f"Could not install {module}: {str(e)}")
                    
                    logger.info("Core dependencies installed successfully.")
                    logger.warning("For full functionality, please run install_dependencies.bat manually.")
                except Exception as e:
                    logger.error(f"Failed to install dependencies: {str(e)}")
                    logger.warning("Continuing with available modules. Some features may not work.")
            else:
                logger.info("All core modules are installed.")
            
            return True
        
        except Exception as e:
            logger.error(f"Error checking dependencies: {str(e)}")
            return False
    
    def check_redis(self):
        """Check if Redis server is running"""
        logger.info("Checking Redis server...")
        
        try:
            import redis
            client = redis.Redis(host='localhost', port=6379, db=0)
            client.ping()
            logger.info("Redis server is running.")
            return True
        except:
            logger.warning("Redis server not detected.")
            
            if platform.system() == 'Windows':
                logger.info("Starting Redis server from local folder...")
                try:
                    # Start Redis from the bundled folder
                    redis_process = subprocess.Popen(
                        [os.path.join('redis', 'redis-server.exe'), os.path.join('redis', 'redis.windows.conf')],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE
                    )
                    self.processes.append(redis_process)
                    time.sleep(2)  # Wait for Redis to start
                    
                    # Check if Redis is running now
                    try:
                        import redis
                        client = redis.Redis(host='localhost', port=6379, db=0)
                        client.ping()
                        logger.info("Redis server started successfully.")
                        return True
                    except:
                        logger.warning("Redis server started but connection failed. Continuing without task queue functionality.")
                        return False
                except Exception as e:
                    logger.error(f"Failed to start Redis server: {str(e)}")
                    logger.info("Continuing without task queue functionality.")
                    return False
            else:
                logger.warning("Please start Redis server manually for full functionality.")
                return False
    
    def check_files(self):
        """Check if required files exist"""
        logger.info("Checking required files...")
        
        required_files = [
            "app.py", 
            "Geometallurgy101.py", 
            "requirements.txt",
            "streamlit_enhancements.py",
            "enhanced_charts.py"
        ]
        
        missing_files = [f for f in required_files if not os.path.exists(f)]
        
        if missing_files:
            logger.error(f"Missing required files: {', '.join(missing_files)}")
            return False
        
        logger.info("All required files are present.")
        return True
    
    def prepare_enhanced_version(self):
        """Prepare enhanced version of the Streamlit app"""
        logger.info("Preparing enhanced version of the application...")
        
        try:
            # Check if the enhanced file exists and is up-to-date
            original_file = "Geometallurgy101.py"
            enhanced_file = "Geometallurgy1011_enhanced.py"
            
            original_mtime = os.path.getmtime(original_file) if os.path.exists(original_file) else 0
            enhanced_mtime = os.path.getmtime(enhanced_file) if os.path.exists(enhanced_file) else 0
            
            # If enhanced file doesn't exist or original is newer, create enhanced version
            if not os.path.exists(enhanced_file) or original_mtime > enhanced_mtime:
                logger.info("Creating enhanced version of the application...")
                
                # Import the launch_enhanced_geometrix module
                sys.path.append(os.getcwd())
                try:
                    import launch_enhanced_geometrix
                    success = launch_enhanced_geometrix.create_enhanced_version()
                    if not success:
                        logger.error("Failed to create enhanced version.")
                        return False
                except Exception as e:
                    logger.error(f"Error importing launch_enhanced_geometrix: {str(e)}")
                    
                    # Fallback to direct file copy if import fails
                    try:
                        shutil.copy(original_file, enhanced_file)
                        logger.info("Created basic enhanced version via file copy.")
                    except Exception as e:
                        logger.error(f"Failed to copy file: {str(e)}")
                        return False
            
            logger.info("Enhanced version prepared successfully.")
            return True
        
        except Exception as e:
            logger.error(f"Error preparing enhanced version: {str(e)}")
            return False
    
    def launch_web_app(self):
        """Launch the Flask web application"""
        logger.info(f"Starting web application on port {self.web_port}...")
        
        try:
            # Set environment variables
            web_env = self.env.copy()
            web_env["FLASK_ENV"] = "development" if self.debug else "production"
            
            # Start Flask app
            flask_cmd = [sys.executable, "app.py"]
            if self.debug:
                flask_cmd.append("--debug")
            
            process = subprocess.Popen(
                flask_cmd,
                stdout=subprocess.PIPE if not self.debug else None,
                stderr=subprocess.PIPE if not self.debug else None,
                env=web_env
            )
            self.processes.append(process)
            
            # Wait for app to start
            time.sleep(3)
            
            # Open browser
            url = f'http://localhost:{self.web_port}'
            webbrowser.open(url)
            
            logger.info(f"Web application started successfully at {url}")
            return True
        
        except Exception as e:
            logger.error(f"Error starting web application: {str(e)}")
            return False
    
    def launch_streamlit_app(self):
        """Launch the Streamlit application"""
        logger.info(f"Starting Streamlit application on port {self.streamlit_port}...")
        
        try:
            # Kill any existing Streamlit processes
            if platform.system() == 'Windows':  # Windows
                os.system("taskkill /f /im streamlit.exe 2>nul")
            else:  # Unix/Linux/Mac
                os.system("pkill -f streamlit")
            
            time.sleep(1)
            
            # Set environment variables
            st_env = self.env.copy()
            
            # Use enhanced version if it exists, otherwise use original
            app_file = "Geometallurgy1011_enhanced.py"
            
            # Start Streamlit app
            process = subprocess.Popen(
                ["streamlit", "run", app_file, "--server.port", str(self.streamlit_port), 
                 "--server.headless", "true"],
                stdout=subprocess.PIPE if not self.debug else None,
                stderr=subprocess.PIPE if not self.debug else None,
                env=st_env
            )
            self.processes.append(process)
            
            # Wait for app to start
            time.sleep(3)
            
            # Open browser
            url = f'http://localhost:{self.streamlit_port}'
            if self.mode != "both":  # Only open browser if not launching both apps
                webbrowser.open(url)
            
            logger.info(f"Streamlit application started successfully at {url}")
            return True
        
        except Exception as e:
            logger.error(f"Error starting Streamlit application: {str(e)}")
            return False
    
    def launch_apps(self):
        """Launch applications based on selected mode"""
        
        # Print welcome message
        self.print_welcome()
        
        # Check dependencies
        if not self.check_dependencies():
            logger.error("Failed to check dependencies. Exiting.")
            return False
        
        # Check required files
        if not self.check_files():
            logger.error("Required files are missing. Exiting.")
            return False
        
        # Check Redis
        redis_available = self.check_redis()
        if not redis_available:
            logger.warning("Redis not available. Task scheduling will be disabled.")
        
        # Prepare enhanced version for Streamlit
        if not self.prepare_enhanced_version() and self.mode in ["desktop", "both"]:
            logger.warning("Failed to prepare enhanced version. Using original version.")
        
        # Launch applications based on mode
        success = True
        
        if self.mode in ["web", "both"]:
            web_success = self.launch_web_app()
            success = success and web_success
        
        if self.mode in ["desktop", "both"]:
            st_success = self.launch_streamlit_app()
            success = success and st_success
        
        # Update startup log
        self.log_startup["success"] = success
        self.log_startup_info()
        
        if success:
            logger.info("DANALYTICA Enterprise launched successfully!")
            logger.info("Press Ctrl+C to stop all applications.")
            
            try:
                # Keep the main thread alive
                while all(p.poll() is None for p in self.processes if p is not None):
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("Shutting down DANALYTICA Enterprise...")
                self.shutdown()
        
        return success
    
    def shutdown(self):
        """Shutdown all running processes"""
        logger.info("Shutting down all applications...")
        
        # Terminate all processes
        for process in self.processes:
            if process is not None and process.poll() is None:
                process.terminate()
                process.wait()
        
        # Kill any remaining Streamlit processes
        if platform.system() == 'Windows':  # Windows
            os.system("taskkill /f /im streamlit.exe 2>nul")
        else:  # Unix/Linux/Mac
            os.system("pkill -f streamlit")
        
        logger.info("All applications stopped successfully.")
    
    def log_startup_info(self):
        """Log startup information to JSON file"""
        try:
            # Create log directory if it doesn't exist
            if not os.path.exists("logs"):
                os.makedirs("logs")
            
            # Add system information
            self.log_startup.update({
                "platform": platform.system(),
                "python_version": platform.python_version(),
                "user": os.getenv('USERNAME', 'unknown'),
                "mode": self.mode,
                "theme": self.theme,
                "debug": self.debug
            })
            
            # Read existing logs if file exists
            log_file = os.path.join("logs", "startup_log.json")
            existing_logs = []
            
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r') as f:
                        existing_logs = json.load(f)
                except:
                    existing_logs = []
            
            # Add new log
            if not isinstance(existing_logs, list):
                existing_logs = []
            
            existing_logs.append(self.log_startup)
            
            # Write back to file
            with open(log_file, 'w') as f:
                json.dump(existing_logs, f, indent=2)
        
        except Exception as e:
            logger.error(f"Error logging startup information: {str(e)}")
    
    def print_welcome(self):
        """Print welcome message with logo"""
        logo = r"""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   ██████╗ ███████╗ ██████╗ ███╗   ███╗███████╗████████╗██████╗ ██╗██╗  ██╗    ╔═╗╦═╗╔═╗     ║
    ║  ██╔════╝ ██╔════╝██╔═══██╗████╗ ████║██╔════╝╚══██╔══╝██╔══██╗██║╚██╗██╔╝    ╠═╝╠╦╝║ ║     ║
    ║  ██║  ███╗█████╗  ██║   ██║██╔████╔██║█████╗     ██║   ██████╔╝██║ ╚███╔╝     ╩  ╩╚═╚═╝     ║
    ║  ██║   ██║██╔══╝  ██║   ██║██║╚██╔╝██║██╔══╝     ██║   ██╔══██╗██║ ██╔██╗                   ║
    ║  ╚██████╔╝███████╗╚██████╔╝██║ ╚═╝ ██║███████╗   ██║   ██║  ██║██║██╔╝ ██╗                  ║
    ║   ╚═════╝ ╚══════╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝╚═╝  ╚═╝                  ║
    ║                                                                                              ║
    ║                 Advanced Geometallurgical Analytics Platform                                 ║
    ╚══════════════════════════════════════════════════════════════╝
        """
        
        print(f"\033[1;36m{logo}\033[0m")
        print(f"\n\033[1mLaunching DANALYTICA Enterprise ({self.mode} mode, {self.theme} theme)\033[0m\n")


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="DANALYTICA Enterprise Launcher")
    parser.add_argument("--mode", choices=["web", "desktop", "both"], default="both",
                        help="Mode to launch (web, desktop, both) [default: both]")
    parser.add_argument("--theme", choices=["light", "dark"], default="dark",
                        help="Theme to use (light, dark) [default: dark]")
    parser.add_argument("--debug", action="store_true", default=False,
                        help="Enable debug mode")
    parser.add_argument("--port", type=int, default=5000,
                        help="Port for web application [default: 5000]")
    parser.add_argument("--streamlit-port", type=int, default=8501,
                        help="Port for Streamlit application [default: 8501]")
    
    return parser.parse_args()


if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    if not os.path.exists("logs"):
        os.makedirs("logs")
    
    # Parse command line arguments
    args = parse_args()
    
    # Create launcher and start applications
    launcher = DanalyticaLauncher(args)
    launcher.launch_apps()
