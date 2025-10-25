"""
Feature Package Initialization
This module initializes and registers all feature modules with the Flask app
"""

import logging
from typing import Dict, List, Callable

logger = logging.getLogger(__name__)

# Feature Registry - Tracks all registered features
_feature_registry: Dict[str, Dict] = {}

# Import all feature registration functions
from .authentication_features import register_authentication_features
from .user_management_features import register_user_management_features
from .file_management_features import register_file_management_features
from .basic_pdf_processing_features import register_basic_pdf_processing_features
from .advanced_pdf_features import register_advanced_pdf_features
from .conversion_features import register_conversion_features
from .dashboard_features import register_dashboard_features
from .admin_features import register_admin_features
from .api_features import register_api_features


# Define feature registry mapping
FEATURES = {
    'authentication': {
        'register': register_authentication_features,
        'description': 'User authentication and session management',
        'required': True,
    },
    'user_management': {
        'register': register_user_management_features,
        'description': 'User account management features',
        'required': True,
    },
    'file_management': {
        'register': register_file_management_features,
        'description': 'File upload and management operations',
        'required': True,
    },
    'basic_pdf_processing': {
        'register': register_basic_pdf_processing_features,
        'description': 'Basic PDF processing operations',
        'required': True,
    },
    'advanced_pdf_features': {
        'register': register_advanced_pdf_features,
        'description': 'Advanced PDF processing features',
        'required': False,
    },
    'conversion': {
        'register': register_conversion_features,
        'description': 'PDF format conversion features',
        'required': False,
    },
    'dashboard': {
        'register': register_dashboard_features,
        'description': 'User dashboard and analytics',
        'required': False,
    },
    'admin': {
        'register': register_admin_features,
        'description': 'Administrative features',
        'required': False,
    },
    'api': {
        'register': register_api_features,
        'description': 'REST API features',
        'required': True,
    },
}


def register_all_features(app, required_only: bool = False) -> Dict[str, bool]:
    """
    Register all features with the Flask app.
    
    Args:
        app: Flask application instance
        required_only: If True, only register required features
        
    Returns:
        Dictionary with feature names as keys and registration status as values
        
    Raises:
        RuntimeError: If any required feature fails to register
    """
    registered = {}
    failed = []
    
    for feature_name, feature_config in FEATURES.items():
        # Skip optional features if required_only is True
        if required_only and not feature_config.get('required', False):
            logger.debug(f"Skipping optional feature: {feature_name}")
            continue
        
        try:
            register_func = feature_config['register']
            # Reduced logging - only debug level
            logger.debug(f"Registering feature: {feature_name}")
            
            # Call the registration function
            register_func(app)
            
            # Mark as successfully registered
            registered[feature_name] = True
            _feature_registry[feature_name] = {
                'status': 'registered',
                'description': feature_config['description'],
                'required': feature_config.get('required', False),
            }
            
            logger.debug(f"✓ Feature registered: {feature_name}")
            
        except Exception as e:
            registered[feature_name] = False
            failed.append((feature_name, str(e)))
            
            logger.error(f"✗ Failed to register feature '{feature_name}': {str(e)}", exc_info=True)
            
            # Raise if it's a required feature
            if feature_config.get('required', False):
                raise RuntimeError(
                    f"Failed to register required feature '{feature_name}': {str(e)}"
                ) from e
    
    # Log registration summary
    successful = sum(1 for v in registered.values() if v)
    total = len(registered)
    
    # Only log if there are issues
    if successful == total:
        logger.debug(f"All {total} features registered successfully")
    else:
        logger.info(f"Feature registration: {successful}/{total} registered")
    
    if failed:
        failed_names = ", ".join([f[0] for f in failed])
        logger.warning(f"Failed to register features: {failed_names}")
    
    return registered


def get_feature_status() -> Dict[str, Dict]:
    """
    Get the status of all registered features.
    
    Returns:
        Dictionary with feature information
    """
    return _feature_registry.copy()


def is_feature_registered(feature_name: str) -> bool:
    """
    Check if a specific feature is registered.
    
    Args:
        feature_name: Name of the feature to check
        
    Returns:
        True if feature is registered, False otherwise
    """
    return feature_name in _feature_registry and _feature_registry[feature_name]['status'] == 'registered'


def validate_required_features() -> bool:
    """
    Validate that all required features are registered.
    
    Returns:
        True if all required features are registered
        
    Raises:
        RuntimeError: If any required feature is missing
    """
    missing_required = []
    
    for feature_name, feature_config in FEATURES.items():
        if feature_config.get('required', False):
            if feature_name not in _feature_registry:
                missing_required.append(feature_name)
    
    if missing_required:
        raise RuntimeError(
            f"Required features not registered: {', '.join(missing_required)}"
        )
    
    logger.info("✓ All required features are registered")
    return True


__all__ = [
    'register_all_features',
    'get_feature_status',
    'is_feature_registered',
    'validate_required_features',
    'FEATURES',
]