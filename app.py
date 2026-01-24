import os
import logging
from sqlalchemy import inspect
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_required
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from flask_migrate import Migrate
from itsdangerous import URLSafeTimedSerializer

from config import config
from database.db import db, User, init_db
from Feature.feature_manager import feature_manager
from common.health_check import run_health_checks

# Import helper functions from utils
from utils import _ensure_tool_on_path, _run_cmd, get_env, get_upload_path

# For compatibility with the new routes
def _get_upload_path(filename):
    return get_upload_path(filename)

# Initialize extensions outside the factory
login_manager = LoginManager()
login_manager.login_view = 'login'

# Configure custom unauthorized handler for login_manager
@login_manager.unauthorized_handler
def unauthorized():
    """Handle unauthorized access - return JSON for API requests"""
    from flask import jsonify, request
    
    # Check if this is an API request or AJAX request
    if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or \
       request.headers.get('Accept', '').startswith('application/json'):
        return jsonify({'error': 'Unauthorized - authentication required', 'error_code': 'UNAUTHORIZED', 'status_code': 401}), 401
    
    # For browser requests, redirect to login (default behavior)
    from flask import redirect, url_for
    return redirect(url_for(login_manager.login_view))

csrf = CSRFProtect()
mail = Mail()
migrate = Migrate()
serializer = None

def create_app(config_name=None):
    """Application factory function"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Explicitly set max content length on the app instance
    # This ensures file size limits are enforced correctly from config
    # The redundant assignment below has been removed as it serves no purpose
    app.max_content_length = app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)  # 1GB default

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    migrate.init_app(app, db)
    
    # Initialize database tables
    with app.app_context():
        init_db(app)
    
    # Init serializer
    global serializer
    serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    
    # Make serializer available to the app context if needed
    app.serializer = serializer

    # Run health checks before initializing features
    logger = logging.getLogger(__name__)
    skip_optional = os.environ.get('SKIP_OPTIONAL_CHECKS', 'false').lower() == 'true'
    
    with app.app_context():
        health_status = run_health_checks(app, skip_optional=skip_optional)
        if not health_status:
            logger.error("Application health checks failed!")
            raise RuntimeError("Critical health checks failed. See logs for details.")

    # Register all features (blueprints, routes, error handlers)
    feature_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Any other app-wide logic (like request handlers) goes here

    return app