"""
Configuration settings for PDF Tool application
PostgreSQL-only database configuration
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ===== DATABASE CONFIGURATION (PostgreSQL Only) =====

def get_database_uri():
    """
    Construct PostgreSQL database URI from environment variables.
    
    Supported configuration methods:
    1. Full DATABASE_URL: DATABASE_URL=postgresql://user:password@host:port/database
    2. Individual components: DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
    
    Required environment variables (if not using DATABASE_URL):
        - DB_HOST: PostgreSQL server hostname (default: localhost)
        - DB_PORT: PostgreSQL server port (default: 5432)
        - DB_USER: PostgreSQL username (default: postgres)
        - DB_PASSWORD: PostgreSQL password (optional, required for remote servers)
        - DB_NAME: Database name (default: pdf_tools)
    """
    # Check for direct DATABASE_URL first (Heroku convention)
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Convert postgres:// to postgresql:// for SQLAlchemy 2.0+ compatibility
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)
        return database_url
    
    # Construct from individual components
    db_host = os.environ.get('DB_HOST', 'localhost')
    db_port = os.environ.get('DB_PORT', '5432')
    db_user = os.environ.get('DB_USER', 'postgres')
    db_password = os.environ.get('DB_PASSWORD', '')
    db_name = os.environ.get('DB_NAME', 'pdf_tools')
    
    # Build connection string
    if db_password:
        return f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
    else:
        return f'postgresql://{db_user}@{db_host}:{db_port}/{db_name}'


class Config:
    """Base configuration class - PostgreSQL only"""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError('SECRET_KEY environment variable is required')
    
    # Database settings
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': int(os.environ.get('DB_POOL_SIZE', 10)),
        'max_overflow': int(os.environ.get('DB_MAX_OVERFLOW', 20)),
        'connect_args': {
            'connect_timeout': int(os.environ.get('DB_CONNECT_TIMEOUT', 10)),
            'options': '-c statement_timeout=300000'  # 5 minutes
        }
    }
    
    # File upload settings
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'uploads'
    PROCESSED_FOLDER = os.environ.get('PROCESSED_FOLDER') or 'processed'
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024))  # 1GB (default)
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'xlsx', 'pptx', 'html', 'py', 'ipynb', 'txt'}
    
    # Blob Storage settings (PostgreSQL BYTEA field storage)
    BLOB_STORAGE_ENABLED = os.environ.get('BLOB_STORAGE_ENABLED', 'False').lower() == 'true'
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
    """Development configuration with PostgreSQL"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = True
    WTF_CSRF_ENABLED = False  # Disable CSRF in development for easier testing


class ProductionConfig(Config):
    """Production configuration with PostgreSQL"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    """Testing configuration - uses PostgreSQL test database"""
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'TEST_DATABASE_URL',
        'postgresql://postgres@localhost:5432/pdf_tools_test'
    )

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}