#!/usr/bin/env python
"""
Test script to verify celery can be imported
This helps diagnose IDE import issues
"""

import sys
import os

print("=" * 70)
print("Celery Import Test")
print("=" * 70)
print(f"Python Version: {sys.version}")
print(f"Python Executable: {sys.executable}")
print(f"Python Path: {sys.path[:3]}...")
print()

# Try importing celery
try:
    import celery
    print("✓ Celery imported successfully!")
    print(f"  Location: {celery.__file__}")
    print(f"  Version: {celery.__version__}")
    print()
    print("=" * 70)
    print("SUCCESS: Celery is installed and can be imported")
    print("=" * 70)
    sys.exit(0)
except ImportError as e:
    print("✗ FAILED to import celery")
    print(f"  Error: {e}")
    print()
    print("=" * 70)
    print("TROUBLESHOOTING")
    print("=" * 70)
    print("1. Install celery: pip install celery")
    print("2. Verify Python interpreter in IDE:")
    print("   - Press Ctrl+Shift+P")
    print("   - Type 'Python: Select Interpreter'")
    print("   - Choose: C:\\Users\\KILIBA\\AppData\\Local\\Programs\\Python\\Python313\\python.exe")
    print("3. Restart the IDE after changing interpreter")
    print("=" * 70)
    sys.exit(1)

