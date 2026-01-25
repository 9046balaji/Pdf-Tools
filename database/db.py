"""
Database module for PDF Tools Application
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

# Create the SQLAlchemy instance
db = SQLAlchemy()


class User(db.Model, UserMixin):
    """
    User model for authentication and authorization
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), 
                          onupdate=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)
    login_count = db.Column(db.Integer, default=0)
    last_ip = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    
    # Relationships
    files = db.relationship('FileRecord', backref='user', lazy=True)
    conversions = db.relationship('FileConversionRecord', backref='user', lazy=True)
    login_history = db.relationship('UserLoginHistory', backref='user', lazy=True)
    settings = db.relationship('UserSettings', backref='user', uselist=False, lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def check_password(self, password):
        """Check if the provided password matches the hash."""
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):
        """Return True if the user is active (always True in our case)."""
        return True

    @property
    def is_authenticated(self):
        """Return True if the user is authenticated (always True in our case)."""
        return True

    @property
    def is_anonymous(self):
        """Return False as anonymous users are not supported."""
        return False

    def get_id(self):
        """Return the user's ID as a unicode string."""
        return str(self.id)


class UserLoginHistory(db.Model):
    """
    Track user login history
    """
    __tablename__ = 'user_login_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    login_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    success = db.Column(db.Boolean, default=True)
    device_info = db.Column(db.String(255))
    
    def __repr__(self):
        return f'<UserLoginHistory user_id={self.user_id} time={self.login_time}>'


class FileRecord(db.Model):
    """
    Track uploaded files
    Supports both disk storage and blob storage
    """
    __tablename__ = 'file_records'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)  # Stored filename
    file_path = db.Column(db.String(500))  # Disk path (nullable for blob storage)
    file_size = db.Column(db.BigInteger)
    file_type = db.Column(db.String(50), nullable=False)
    upload_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_accessed = db.Column(db.DateTime)
    access_count = db.Column(db.Integer, default=0)
    is_deleted = db.Column(db.Boolean, default=False)
    file_metadata = db.Column(db.JSON)
    
    # Aliases for compatibility with newer code
    @property
    def filename(self):
        """Alias for stored_filename"""
        return self.stored_filename
    
    @property
    def storage_path(self):
        """Alias for file_path"""
        return self.file_path
    
    @property
    def upload_date(self):
        """Alias for upload_time"""
        return self.upload_time
    
    def __repr__(self):
        return f'<FileRecord {self.original_filename}>'


class FileConversionRecord(db.Model):
    """
    Track file conversions
    """
    __tablename__ = 'file_conversion_records'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    input_file_id = db.Column(db.Integer, db.ForeignKey('file_records.id'))
    output_file = db.Column(db.String(500))
    conversion_type = db.Column(db.String(100), nullable=False)
    conversion_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    file_size = db.Column(db.BigInteger)
    processing_time_ms = db.Column(db.Integer)
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    
    # Relationship
    input_file = db.relationship('FileRecord', backref='conversions_as_input')
    
    def __repr__(self):
        return f'<FileConversionRecord {self.conversion_type}>'


class ProcessedFile(db.Model):
    """
    Track processed/output files from PDF operations
    Supports both disk storage and blob storage
    """
    __tablename__ = 'processed_files'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    original_upload_id = db.Column(db.Integer, db.ForeignKey('file_records.id'), nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    file_size = db.Column(db.BigInteger)
    file_type = db.Column(db.String(50), default='pdf')
    storage_path = db.Column(db.String(500))  # For disk storage
    storage_type = db.Column(db.String(20), default='disk')  # 'disk' or 'blob'
    file_blob = db.Column(db.LargeBinary)  # For blob storage
    mime_type = db.Column(db.String(100), default='application/pdf')
    processing_type = db.Column(db.String(100))  # e.g., 'merge', 'split', 'compress', 'rotate'
    processing_details = db.Column(db.JSON)  # Additional processing metadata
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    is_deleted = db.Column(db.Boolean, default=False)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('processed_files', lazy=True))
    original_upload = db.relationship('FileRecord', backref='processed_outputs')
    
    def __repr__(self):
        return f'<ProcessedFile {self.filename} ({self.processing_type})>'


class UserSettings(db.Model):
    """
    User-specific settings
    """
    __tablename__ = 'user_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    language = db.Column(db.String(10), default='en')
    timezone = db.Column(db.String(50), default='UTC')
    theme = db.Column(db.String(20), default='light')
    email_notifications = db.Column(db.Boolean, default=True)
    in_app_notifications = db.Column(db.Boolean, default=True)
    file_processing_notifications = db.Column(db.Boolean, default=True)
    promotional_emails = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                          onupdate=lambda: datetime.now(timezone.utc))
    
    def __repr__(self):
        return f'<UserSettings user_id={self.user_id}>'


def init_db(app):
    """
    Initialize the database with the app context
    """
    with app.app_context():
        try:
            db.create_all()
        except Exception as e:
            # If database doesn't exist, try to create it
            if 'does not exist' in str(e).lower():
                print(f"Database not found. Attempting to create it...")
                try:
                    from sqlalchemy import create_engine, text
                    import os
                    
                    # Get database URI components
                    db_host = os.environ.get('DB_HOST', 'localhost')
                    db_port = os.environ.get('DB_PORT', '5432')
                    db_user = os.environ.get('DB_USER', 'postgres')
                    db_password = os.environ.get('DB_PASSWORD', '')
                    db_name = os.environ.get('DB_NAME', 'pdf_tools')
                    
                    # Connect to postgres database to create the new database
                    if db_password:
                        engine_url = f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/postgres'
                    else:
                        engine_url = f'postgresql://{db_user}@{db_host}:{db_port}/postgres'
                    
                    engine = create_engine(engine_url)
                    with engine.connect() as connection:
                        connection.execution_options(isolation_level="AUTOCOMMIT")
                        connection.execute(text(f"CREATE DATABASE {db_name};"))
                    
                    print(f"Database '{db_name}' created successfully!")
                    # Now try to create tables
                    db.create_all()
                except Exception as create_error:
                    print(f"Error creating database: {create_error}")
                    raise
            else:
                raise
        
        # Create default admin user if not exists
        admin_user = User.query.filter_by(is_admin=True).first()
        if not admin_user:
            import secrets
            import os
            
            # Use environment variable or generate a secure random password
            admin_password_raw = os.environ.get('ADMIN_PASSWORD')
            if not admin_password_raw:
                admin_password_raw = secrets.token_urlsafe(16)
                print("=" * 60)
                print("⚠️  SECURITY WARNING: Admin Account Created")
                print("=" * 60)
                print(f"   Username: admin")
                print(f"   Email: admin@example.com")
                print(f"   Password: {admin_password_raw}")
                print("=" * 60)
                print("⚠️  Please set ADMIN_PASSWORD environment variable")
                print("   for production deployments!")
                print("=" * 60)
            
            admin_password = generate_password_hash(admin_password_raw)
            admin = User(
                username='admin',
                email='admin@example.com',
                password_hash=admin_password,
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()