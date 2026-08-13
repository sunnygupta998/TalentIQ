"""
Configuration module for the TalentIQ backend.
Loads environment variables using python-dotenv and exports config values.
"""

import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "talentiq_db")
JWT_SECRET = os.getenv("JWT_SECRET")
ADMIN_SECRET_KEY = os.getenv("ADMIN_SECRET_KEY")
FLASK_PORT = int(os.getenv("FLASK_PORT", 5000))

# Validate critical secrets are set
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET environment variable is not set. Please set it in your .env file.")
if not ADMIN_SECRET_KEY:
    raise RuntimeError("ADMIN_SECRET_KEY environment variable is not set. Please set it in your .env file.")

