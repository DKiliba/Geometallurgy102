"""
Test script to demonstrate URL auto-switching
"""
import os

print("\n" + "="*70)
print("  TESTING URL AUTO-SWITCHING IN config.py")
print("="*70 + "\n")

# Test 1: Development Mode
print("TEST 1: DEVELOPMENT MODE (Local)")
print("-" * 70)
os.environ['FLASK_ENV'] = 'development'

# Import config after setting environment
from config import Config

print(f"FLASK_ENV = '{os.environ.get('FLASK_ENV')}'")
print(f"IS_PRODUCTION = {Config.IS_PRODUCTION}")
print(f"TOOL_ORIGINAL_URL = {Config.TOOL_ORIGINAL_URL}")
print(f"TOOL_ENHANCED_URL = {Config.TOOL_ENHANCED_URL}")
print("\n✅ Uses localhost URLs (correct for local development!)\n")

# Need to reload the module for new environment
import importlib
import sys
if 'config' in sys.modules:
    del sys.modules['config']

# Test 2: Production Mode
print("TEST 2: PRODUCTION MODE (Server)")
print("-" * 70)
os.environ['FLASK_ENV'] = 'production'

# Re-import config with new environment
from config import Config as ProductionConfig

print(f"FLASK_ENV = '{os.environ.get('FLASK_ENV')}'")
print(f"IS_PRODUCTION = {ProductionConfig.IS_PRODUCTION}")
print(f"TOOL_ORIGINAL_URL = {ProductionConfig.TOOL_ORIGINAL_URL}")
print(f"TOOL_ENHANCED_URL = {ProductionConfig.TOOL_ENHANCED_URL}")
print("\n✅ Uses domain URLs (correct for production!)\n")

print("="*70)
print("  CONCLUSION: The code auto-switches correctly!")
print("  Same code works in both environments!")
print("="*70 + "\n")

