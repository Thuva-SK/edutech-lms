# Student Name: Thuva
# Project: Individual Project - HNDIT 1052
# This file stores all the settings for the app, like database URLs and secret keys.

import os
from dotenv import load_dotenv

# Load settings from the .env file (so we don't hardcode secrets)
load_dotenv()

# Get the base directory of the application
basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "default_secret_key")

    # Database configuration with absolute path
    # In production, use DATABASE_URL environment variable for PostgreSQL
    # In development, uses SQLite with absolute path to instance folder
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f'sqlite:///{os.path.join(basedir, "instance", "edu_tech.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File upload configuration
    UPLOAD_FOLDER = os.path.join(basedir, "uploads")
    ALLOWED_EXTENSIONS = {"pdf", "mp4", "mov", "avi", "mkv"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

    # OpenAI configuration (for AI Tutor)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # EmailJS configuration (for sending emails)
    EMAILJS_SERVICE_ID = os.getenv("EMAILJS_SERVICE_ID")
    EMAILJS_TEMPLATE_ID = os.getenv("EMAILJS_TEMPLATE_ID")
    EMAILJS_USER_ID = os.getenv("EMAILJS_USER_ID")
    EMAILJS_PRIVATE_KEY = os.getenv("EMAILJS_PRIVATE_KEY")


# Different settings for different environments
class DevelopmentConfig(Config):
    DEBUG = True  # Show errors in browser


class ProductionConfig(Config):
    DEBUG = False  # Hide errors in production


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


# Helper function to get the right config
def get_config():
    env = os.getenv("FLASK_ENV", "development")
    if env == "production":
        return ProductionConfig
    elif env == "testing":
        return TestingConfig
    return DevelopmentConfig
