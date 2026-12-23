"""
GeoMetrix Pro Connection Test

This script verifies all connections between components and generates a report
of what's working and what needs to be fixed.
"""

import os
import sys
import platform
import subprocess
import importlib
import socket
import time
import json
from datetime import datetime

def print_header(text):
    print("\n" + "=" * 60)
    print(f" {text}")
    print("=" * 60)

def check_if_port_in_use(port):
    """Check if a port is in use"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def check_module_import(module_name):
    """Check if a module can be imported"""
    try:
        importlib.import_module(module_name)
        return True
    except ImportError:
        return False

def check_file_exists(filepath):
    """Check if a file exists"""
    return os.path.exists(filepath)

def check_file_non_empty(filepath):
    """Check if a file exists and is non-empty"""
    if not os.path.exists(filepath):
        return False
    return os.path.getsize(filepath) > 0

def create_connection_report():
    """Create a report of all connections"""
    print_header("GeoMetrix Pro Connection Test")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Python Version: {platform.python_version()}")
    print(f"Operating System: {platform.system()} {platform.release()}")
    print(f"Directory: {os.getcwd()}")
    
    # Check if ports are in use
    print_header("Port Availability")
    ports = {
        5000: "Flask Web App",
        8501: "Streamlit Dashboard",
        6379: "Redis Server"
    }
    
    for port, service in ports.items():
        in_use = check_if_port_in_use(port)
        print(f"Port {port} ({service}): {'IN USE' if in_use else 'Available'}")
    
    # Check core modules
    print_header("Core Python Modules")
    core_modules = [
        "flask", "streamlit", "pandas", "numpy", "matplotlib", 
        "plotly", "scikit-learn", "sqlalchemy", "redis"
    ]
    
    for module in core_modules:
        status = check_module_import(module)
        print(f"Module '{module}': {'✓ Available' if status else '✗ Not found'}")
    
    # Check custom modules
    print_header("Custom Application Modules")
    custom_modules = [
        ("streamlit_enhancements", "streamlit_enhancements.py"),
        ("enhanced_charts", "enhanced_charts.py"),
        ("connect_modules", "connect_modules.py")
    ]
    
    for module_name, file_name in custom_modules:
        file_exists = check_file_exists(file_name)
        import_status = check_module_import(module_name) if file_exists else False
        print(f"Module '{module_name}': " +
              f"File {'✓ Exists' if file_exists else '✗ Missing'}, " +
              f"Import {'✓ Works' if import_status else '✗ Fails'}")
    
    # Check critical files
    print_header("Critical Files")
    critical_files = [
        "app.py", "Geometallurgy1011_enhanced.py",
        "main.py", "requirements.txt", "simplified_requirements.txt",
        "settings.json", ".theme", "instance/users.db"
    ]
    
    for file_path in critical_files:
        exists = check_file_exists(file_path)
        non_empty = check_file_non_empty(file_path) if exists else False
        print(f"File '{file_path}': " +
              f"{'✓ Exists' if exists else '✗ Missing'}, " +
              f"{'✓ Has content' if non_empty else '✗ Empty'}")
    
    # Generate recommendations
    print_header("Recommendations")
    if not check_file_exists("connect_modules.py"):
        print("- Run 'fix_connections.bat' to create necessary connection files")
    
    if not check_module_import("streamlit"):
        print("- Run 'install_dependencies.bat' to install required packages")
    
    if check_if_port_in_use(5000) or check_if_port_in_use(8501):
        print("- Stop any running GeoMetrix processes before restarting")
    
    print("\n1. To fix connection issues: .\\fix_connections.bat")
    print("2. Then restart with: .\\launch_danalytica.bat")
    print("\nTest completed. See above for detailed results.")

if __name__ == "__main__":
    create_connection_report()
