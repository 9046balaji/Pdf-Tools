"""
Feature Manager
This module manages the registration and organization of all application features
"""

import logging

from . import register_all_features

class FeatureManager:
    """Manages application features"""
    
    def __init__(self, app=None):
        """Initialize the feature manager"""
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the feature manager with a Flask app"""
        # Register error handling first
        try:
            from .error_handling import register_error_handlers
            register_error_handlers(app)
            logging.debug("Error handlers registered")
        except Exception as e:
            logging.error(f"Failed to register error handlers: {e}")
            raise
        
        # Register error middleware
        try:
            from .error_middleware import error_middleware
            error_middleware(app)
            logging.debug("Error middleware registered")
        except Exception as e:
            logging.error(f"Failed to register error middleware: {e}")
            raise
        
        # Register all features (silent - only log if errors)
        try:
            register_all_features(app)
            logging.debug("All features registered")
        except Exception as e:
            logging.error(f"Failed to register features: {e}")
            raise
        
        # Store reference to app
        self.app = app
        
        # Make feature manager available in app context
        if not hasattr(app, 'extensions'):
            app.extensions = {}
        if 'feature_manager' in app.extensions:
            raise RuntimeError("Feature manager already initialized")
        app.extensions['feature_manager'] = self

# Create a global feature manager instance
feature_manager = FeatureManager()