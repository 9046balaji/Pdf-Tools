"""
Configuration settings for PDF Tool application
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Determine the absolute path to the database directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, 'database')
DATABASE_PATH = os.path.join(DATABASE_DIR, 'pdf_tool_project.db')

class Config:
    """Base configuration class"""
    
    # Basic Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY')
    
    # Database settings - default to MySQL (pdf_management_db)
    # Always use pdf_management_db regardless of environment variable
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost:3307/pdf_management_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    # File upload settings
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'uploads'
    PROCESSED_FOLDER = os.environ.get('PROCESSED_FOLDER') or 'processed'
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024))  # 1GB (default)
    # Allow multiple file types as supported by the UI
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'xlsx', 'pptx', 'html', 'py', 'ipynb', 'txt'}
    
    # Blob Storage settings (optional database file storage)
    # DISABLED by default: MySQL max_allowed_packet limits blob storage
    # Enable only if: 1) MySQL max_allowed_packet >= 256MB, 2) Files < 100MB, 3) Few concurrent uploads
    # For large files (>50MB) or many concurrent uploads, use disk storage (much faster & more reliable)
    BLOB_STORAGE_ENABLED = True  # DISABLED: Use disk storage instead (safer & faster)
    BLOB_STORAGE_MAX_SIZE = int(os.environ.get('BLOB_STORAGE_MAX_SIZE', 100 * 1024 * 1024))  # 100MB
    BLOB_STORAGE_DISK_FALLBACK = os.environ.get('BLOB_STORAGE_DISK_FALLBACK', 'True').lower() == 'true'
    
    # Security settings
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Redis settings (for Celery)
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or REDIS_URL
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND') or REDIS_URL
    
    # Email settings (for password reset)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'

class DevelopmentConfig(Config):
    """Development configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost:3307/pdf_management_db'
    DEBUG = True
    WTF_CSRF_ENABLED = False  # Disable CSRF in development for easier testing

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost:3307/pdf_management_db'
    
class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}