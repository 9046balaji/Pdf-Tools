"""
User Management Features (Refactored)

This module provides all user profile, activity, and settings management.
It is implemented as a Flask Blueprint to ensure modularity, testability,
and to eliminate circular import dependencies.
"""

# --- 1. Top-Level Imports ---
import logging
import math
import re
from datetime import datetime, timezone, date
from flask import Blueprint, jsonify, request, render_template
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from marshmallow import Schema, fields, validate, ValidationError as MarshmallowError
from marshmallow.validate import Length, Regexp, Email

# Import local error handlers
from .error_handling import ValidationError, ProcessingError
from .error_middleware import with_error_handling

logger = logging.getLogger(__name__)


# --- 2. Schemas (Validation & Serialization Layer) ---
# Defines the "shape" of our API data and validates it.

class UserProfileSchema(Schema):
    """
    Validates and serializes the main user profile.
    Used for both GET (dump) and PUT (load).
    """
    id = fields.UUID(dump_only=True)
    username = fields.Str(
        required=True,
        validate=Length(min=3, max=100)
    )
    email = fields.Email(
        required=True,
        validate=Length(max=255)
    )
    phone_number = fields.Str(
        load_default=None,
        validate=Length(max=20)
    )
    first_name = fields.Str(
        load_default=None,
        validate=[Length(max=50), Regexp(
            r"^[a-zA-Z\s'-]+$", 
            error="Name can only contain letters, spaces, hyphens, and apostrophes"
        )]
    )
    last_name = fields.Str(
        load_default=None,
        validate=[Length(max=50), Regexp(
            r"^[a-zA-Z\s'-]+$",
            error="Name can only contain letters, spaces, hyphens, and apostrophes"
        )]
    )
    bio = fields.Str(
        load_default=None, 
        validate=Length(max=500)
    )
    timezone = fields.Str(
        load_default=None, 
        validate=Length(max=50)
    )
    language = fields.Str(
        load_default=None, 
        validate=Length(max=10)
    )
    date_of_birth = fields.Date(
        format='%Y-%m-%d',
        load_default=None,
        validate=lambda d: d <= date.today(),
        error_messages={'validate': 'Date of birth cannot be in the future.'}
    )
    website = fields.Url(
        load_default=None, 
        validate=Length(max=255)
    )
    company = fields.Str(
        load_default=None, 
        validate=Length(max=100)
    )
    location = fields.Str(
        load_default=None, 
        validate=Length(max=100)
    )
    
    # --- Dump-Only Fields (Read-Only) ---
    created_at = fields.DateTime(dump_only=True)
    last_login = fields.DateTime(dump_only=True)
    login_count = fields.Int(dump_only=True)
    last_ip = fields.Str(dump_only=True)

    class Meta:
        # Don't exclude non-existent fields
        pass
        
    def validate_uniqueness(self, data, **kwargs):
        """
        Validates that username and email are unique.
        This requires the db service to be injected into the schema context.
        """
        user_service = self.context.get('user_service')
        current_user_id = self.context.get('current_user_id')
        if not user_service or not current_user_id:
            # Context not provided, skip DB validation (e.g., in unit tests)
            return

        errors = {}
        # Check username uniqueness
        if 'username' in data:
            existing = user_service.find_by_username(data['username'])
            if existing and existing.id != current_user_id():
                errors['username'] = ['Username already taken.']

        # Check email uniqueness
        if 'email' in data:
            existing = user_service.find_by_email(data['email'])
            if existing and existing.id != current_user_id():
                errors['email'] = ['Email already registered.']
        
        if errors:
            raise MarshmallowError(errors)


class ChangePasswordSchema(Schema):
    """Validates the change password payload."""
    current_password = fields.Str(required=True, validate=Length(min=1))
    new_password = fields.Str(required=True, validate=Length(min=6))
    confirm_password = fields.Str(required=True)

    def validate_confirmation(self, data, **kwargs):
        if data['new_password'] != data['confirm_password']:
            raise MarshmallowError(
                {'confirm_password': ['New passwords do not match.']}
            )


class UserSettingsSchema(Schema):
    """Validates and serializes user settings."""
    language = fields.Str(
        load_default=None, 
        validate=Length(max=10)
    )
    timezone = fields.Str(
        load_default=None, 
        validate=Length(max=50)
    )
    theme = fields.Str(
        load_default='light', 
        validate=validate.OneOf(['light', 'dark'])
    )
    email_notifications = fields.Bool(load_default=True)
    in_app_notifications = fields.Bool(load_default=True)
    file_processing_notifications = fields.Bool(load_default=True)
    promotional_emails = fields.Bool(load_default=False)
    
    class Meta:
        # This allows partial updates (PUT)
        partial = True


# --- 3. Service (Business Logic Layer) ---
# Encapsulates all database queries and business logic.
# This class is stateless and receives dependencies via injection.

class UserService:
    def __init__(self):
        # Dependencies to be injected by init_app
        self.db = None
        self.User = None
        self.UserLoginHistory = None
        self.FileRecord = None
        self.FileConversionRecord = None
        self.UserSettings = None

    def init_app(
        self, db_session, User, UserLoginHistory, 
        FileRecord, FileConversionRecord, UserSettings
    ):
        """Inject database and model dependencies."""
        self.db = db_session
        self.User = User
        self.UserLoginHistory = UserLoginHistory
        self.FileRecord = FileRecord
        self.FileConversionRecord = FileConversionRecord
        self.UserSettings = UserSettings

    def find_by_username(self, username):
        return self.User.query.filter_by(username=username).first()

    def find_by_email(self, email):
        return self.User.query.filter_by(email=email).first()

    def get_login_history(self, user_id, limit=20):
        """Fetches user login history."""
        return self.UserLoginHistory.query.filter_by(user_id=user_id) \
            .order_by(self.UserLoginHistory.login_time.desc()) \
            .limit(limit).all()

    def get_user_activity(self, user_id):
        """
        Fetches all user activity stats in an optimized way.
        """
        # --- Optimization ---
        # 1. Combine COUNT and SUM into one query
        file_stats = self.db.query(
                self.db.func.count(self.FileRecord.id),
                self.db.func.sum(self.FileRecord.file_size)
            ).filter(self.FileRecord.user_id == user_id).first()
        
        file_count, total_file_size = file_stats or (0, 0)

        # 2. Get most accessed files
        most_accessed_files = self.FileRecord.query \
            .filter_by(user_id=user_id) \
            .order_by(self.FileRecord.access_count.desc()) \
            .limit(5).all()

        # 3. Get recent conversions
        recent_conversions = self.FileConversionRecord.query \
            .filter_by(user_id=user_id) \
            .order_by(self.FileConversionRecord.conversion_time.desc()) \
            .limit(5).all()
            
        # 4. Get login history
        login_history = self.get_login_history(user_id, limit=10)

        return {
            'login_history': login_history,
            'file_count': file_count,
            'total_file_size': total_file_size or 0,
            'most_accessed_files': most_accessed_files,
            'recent_conversions': recent_conversions
        }

    def update_profile(self, user, data, schema):
        """
        Validates and updates a user's profile.
        """
        try:
            # 1. Validate and deserialize
            # Context is needed for DB-aware uniqueness checks
            schema.context['current_user_id'] = lambda: user.id
            schema.context['user_service'] = self
            loaded_data = schema.load(data, partial=True)
            
        except MarshmallowError as err:
            # Re-raise as a known validation error
            raise ValidationError("Validation failed", payload=err.messages)

        # 2. Update user object (only fields present in loaded_data)
        for key, value in loaded_data.items():
            setattr(user, key, value)
            
        try:
            # 3. Commit transaction
            self.db.commit()
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Profile update DB error: {e}", exc_info=True)
            raise ProcessingError(f"Failed to update profile: {e}")

    def change_password(self, user, data, schema):
        """Validates and changes a user's password."""
        try:
            # 1. Validate payload
            loaded_data = schema.load(data)
        except MarshmallowError as err:
            raise ValidationError("Validation failed", payload=err.messages)

        # 2. Check current password
        if not check_password_hash(
            user.password_hash, loaded_data['current_password']
        ):
            raise ValidationError(
                "Current password is incorrect", field_name="current_password"
            )

        # 3. Set new password
        user.password_hash = generate_password_hash(loaded_data['new_password'])
        
        try:
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Password change DB error: {e}", exc_info=True)
            raise ProcessingError(f"Failed to change password: {e}")

    def get_or_create_settings(self, user_id):
        """
        Retrieves user settings, creating them if they don't exist.
        This is a robust "upsert" pattern.
        """
        settings = self.UserSettings.query.filter_by(user_id=user_id).first()
        if not settings:
            settings = self.UserSettings(user_id=user_id)
            self.db.add(settings)
            try:
                self.db.commit()
            except Exception:
                self.db.rollback()
                logger.warning(f"Could not lazy-create settings for user {user_id}")
                # Return a transient object
                return self.UserSettings(user_id=user_id)
        return settings

    def update_settings(self, user, data, schema):
        """Validates and updates user settings."""
        settings = self.get_or_create_settings(user.id)
        
        try:
            loaded_data = schema.load(data, partial=True)
        except MarshmallowError as err:
            raise ValidationError("Validation failed", payload=err.messages)

        for key, value in loaded_data.items():
            setattr(settings, key, value)
            
        try:
            self.db.commit()
            return settings
        except Exception as e:
            self.db.rollback()
            logger.error(f"Settings update DB error: {e}", exc_info=True)
            raise ProcessingError(f"Failed to update settings: {e}")


# --- 4. Module Singletons ---
# Instantiate the service and schemas once
user_service = UserService()
profile_schema = UserProfileSchema()
password_schema = ChangePasswordSchema()
settings_schema = UserSettingsSchema()


# --- 5. Blueprint (Routing Layer) ---
# All routes are defined here, decoupled from the main 'app'.
# They are thin and delegate logic to 'user_service'.

user_bp = Blueprint(
    'user_management', 
    __name__, 
    template_folder='templates'
)

# --- HTML-Rendering Routes ---

@user_bp.route('/profile')
@login_required
@with_error_handling("user_profile_view")
def profile():
    return render_template('profile.html', user=current_user)

@user_bp.route('/profile/settings')
@login_required
@with_error_handling("user_profile_settings")
def profile_settings():
    return render_template('profile_settings.html', user=current_user)

@user_bp.route('/profile/activity')
@login_required
@with_error_handling("user_profile_activity")
def profile_activity():
    login_history = user_service.get_login_history(current_user.id, limit=20)
    return render_template(
        'profile_activity.html', 
        user=current_user, 
        login_history=login_history
    )

# --- JSON API Routes ---

@user_bp.route('/api/user/profile', methods=['GET'])
@login_required
@with_error_handling("user_profile_api_get")
def profile_api_get():
    """API endpoint to get user profile data."""
    # Use the schema to serialize, ensuring consistency
    return profile_schema.dump(current_user)


@user_bp.route('/api/user/profile', methods=['PUT'])
@login_required
@with_error_handling("user_profile_api_update")
def profile_api_update():
    """API endpoint to update user profile."""
    data = request.get_json()
    if not data:
        raise ValidationError("No input data provided")
        
    updated_user = user_service.update_profile(current_user, data, profile_schema)
    
    return jsonify({
        'success': True,
        'message': 'Profile updated successfully',
        'user': profile_schema.dump(updated_user)
    })

@user_bp.route('/api/user/activity', methods=['GET'])
@login_required
@with_error_handling("user_activity_api")
def user_activity_api():
    """Return user activity statistics."""
    activity = user_service.get_user_activity(current_user.id)
    
    # Format data for response
    return jsonify({
        'login_history': [
            {
                'login_time': login.login_time.isoformat(),
                'ip_address': login.ip_address,
                'success': login.success,
                'device_info': login.device_info
            } for login in activity['login_history']
        ],
        'file_statistics': {
            'file_count': activity['file_count'],
            'total_size': activity['total_file_size'],
            'formatted_size': format_bytes(activity['total_file_size']),
            'most_accessed_files': [
                {
                    'id': f.id,
                    'filename': f.original_filename,
                    'access_count': f.access_count,
                    'last_accessed': f.last_accessed.isoformat() if f.last_accessed else None
                } for f in activity['most_accessed_files']
            ],
            'recent_conversions': [
                {
                    'id': c.id,
                    'conversion_type': c.conversion_type,
                    'output_file': c.output_file,
                    'conversion_time': c.conversion_time.isoformat(),
                    'file_size': format_bytes(c.file_size) if c.file_size else 'Unknown',
                    'processing_time_ms': c.processing_time_ms
                } for c in activity['recent_conversions']
            ]
        }
    })

@user_bp.route('/api/user/change-password', methods=['POST'])
@login_required
@with_error_handling("user_password_change")
def change_password():
    data = request.get_json()
    if not data:
        raise ValidationError("No input data provided")

    user_service.change_password(current_user, data, password_schema)
    
    return jsonify({
        'success': True,
        'message': 'Password changed successfully'
    })

@user_bp.route('/api/user/settings', methods=['GET'])
@login_required
@with_error_handling("user_settings_get")
def get_user_settings():
    """Get all user settings."""
    settings = user_service.get_or_create_settings(current_user.id)
    return jsonify({
        'success': True,
        'settings': settings_schema.dump(settings)
    })

@user_bp.route('/api/user/settings', methods=['PUT'])
@login_required
@with_error_handling("user_settings_update")
def update_user_settings():
    """Update user settings."""
    data = request.get_json()
    if not data:
        raise ValidationError("No input data provided")
        
    updated_settings = user_service.update_settings(
        current_user, data, settings_schema
    )
    
    return jsonify({
        'success': True,
        'message': 'Settings updated successfully',
        'settings': settings_schema.dump(updated_settings)
    })

# --- 6. Helper Function ---

def format_bytes(size):
    """Helper function to format bytes into a human-readable string."""
    if size == 0:
        return "0 B"
    size = int(size)
    suffixes = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']
    i = math.floor(math.log(size, 1024))
    p = math.pow(1024, i)
    s = round(size / p, 2)
    return f"{s} {suffixes[i]}"


# --- 7. Public Registration Function ---
# This is the *only* function that should be imported by the main app.

def register_user_management_features(app):
    """Register all user management features with the Flask app."""
    
    # --- Dependency Wiring ---
    # This pattern solves circular imports by injecting models *after*
    # the app and db objects have been created.
    from app import db
    from database.models import (
        User, UserLoginHistory, FileRecord, 
        FileConversionRecord, UserSettings
    )
    
    # Inject dependencies into the singleton service
    user_service.init_app(
        db_session=db.session,
        User=User,
        UserLoginHistory=UserLoginHistory,
        FileRecord=FileRecord,
        FileConversionRecord=FileConversionRecord,
        UserSettings=UserSettings
    )

    # Register the blueprint with the main app
    app.register_blueprint(user_bp)
