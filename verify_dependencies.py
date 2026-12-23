#!/usr/bin/env python
"""
Dependency Verification Script for GeoMetrix Pro
This script verifies that all required dependencies are installed and can be imported.
"""

import sys
import importlib

# List of all required modules from requirements.txt
REQUIRED_MODULES = {
    # Flask Web Framework
    'flask': 'Flask',
    'flask_sqlalchemy': 'Flask-SQLAlchemy',
    'flask_login': 'Flask-Login',
    'flask_wtf': 'Flask-WTF',
    'flask_mail': 'Flask-Mail',
    'flask_cors': 'Flask-CORS',
    'werkzeug': 'Werkzeug',
    
    # Task Queue & Caching
    'celery': 'celery',
    'redis': 'redis',
    
    # HTTP & API
    'requests': 'requests',
    
    # Data Processing & Analysis
    'pandas': 'pandas',
    'numpy': 'numpy',
    'openpyxl': 'openpyxl',
    'pyarrow': 'pyarrow',
    
    # Machine Learning
    'sklearn': 'scikit-learn',
    'xgboost': 'xgboost',
    'lightgbm': 'lightgbm',
    'catboost': 'catboost',
    'shap': 'shap',
    'skopt': 'scikit-optimize',
    'imblearn': 'imbalanced-learn',
    
    # Statistics & Time Series
    'statsmodels': 'statsmodels',
    'scipy': 'scipy',
    
    # Visualization
    'matplotlib': 'matplotlib',
    'seaborn': 'seaborn',
    'plotly': 'plotly',
    
    # Streamlit App
    'streamlit': 'streamlit',
    
    # Security & Auth
    'cryptography': 'cryptography',
    'jwt': 'PyJWT',
    
    # Utilities
    'dotenv': 'python-dotenv',
    'watchdog': 'watchdog',
    'schedule': 'schedule',
    'sympy': 'sympy',
    
    # AI Integration
    'openai': 'openai',
    
    # Production Server
    'gunicorn': 'gunicorn',
}

def check_module(module_name, package_name):
    """Check if a module can be imported."""
    try:
        importlib.import_module(module_name)
        return True, None
    except ImportError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error: {str(e)}"

def main():
    """Main verification function."""
    print("=" * 70)
    print("GeoMetrix Pro - Dependency Verification")
    print("=" * 70)
    print(f"\nPython Version: {sys.version}")
    print(f"Python Executable: {sys.executable}")
    print(f"Python Path: {sys.path[:3]}...")  # Show first 3 paths
    print("\n" + "=" * 70)
    print("Checking Required Modules...")
    print("=" * 70 + "\n")
    
    missing_modules = []
    failed_modules = []
    successful_modules = []
    
    for module_name, package_name in REQUIRED_MODULES.items():
        success, error = check_module(module_name, package_name)
        if success:
            print(f"✓ {package_name:30s} ({module_name})")
            successful_modules.append(package_name)
        else:
            print(f"✗ {package_name:30s} ({module_name}) - {error}")
            missing_modules.append((package_name, module_name, error))
            failed_modules.append(package_name)
    
    print("\n" + "=" * 70)
    print("Summary")
    print("=" * 70)
    print(f"Total modules checked: {len(REQUIRED_MODULES)}")
    print(f"Successful: {len(successful_modules)}")
    print(f"Failed: {len(failed_modules)}")
    
    if missing_modules:
        print("\n" + "=" * 70)
        print("Missing Modules - Installation Required")
        print("=" * 70)
        for package_name, module_name, error in missing_modules:
            print(f"\n{package_name} ({module_name})")
            print(f"  Error: {error}")
            print(f"  Install: pip install {package_name}")
        
        print("\n" + "=" * 70)
        print("Quick Fix - Install All Missing Modules")
        print("=" * 70)
        print("Run the following command to install all dependencies:")
        print("\npip install -r requirements.txt\n")
        return 1
    else:
        print("\n" + "=" * 70)
        print("✓ All dependencies are installed and can be imported!")
        print("=" * 70)
        return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

