"""
Vercel serverless function entry point for FaceLock Web Application
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the Flask app from simple_web_app
from simple_web_app import app

# Vercel expects the app to be available at the module level
# This is the entry point for Vercel
