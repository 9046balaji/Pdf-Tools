"""
Error Handling Module
This module provides standardized error classes and utilities for consistent error handling
across the entire application.

IMPORTANT: This module now re-exports unified error classes from common.exceptions to ensure
consistent error handling across all layers of the application (API, Features, PDF processing).

For backward compatibility, custom error classes defined in this module are kept as aliases
to the unified common exception classes.
"""

import logging
import traceback
import uuid
from typing import Optional, Dict, Any
from flask import jsonify, request
from werkzeug.exceptions import HTTPException, Unauthorized

# Import unified exception hierarchy from common package
from common.exceptions import (
    PDFToolError,
    PDFValidationError,
    PDFOperationError,
    PDFToolTimeoutError,
    PDFToolDependencyError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ConflictError,
    InternalServerError,
    DatabaseError,
    ConfigurationError,
    RateLimitError,
)

# Set up logging
logger = logging.getLogger(__name__)

# ============================================================================
# BACKWARD COMPATIBILITY ALIASES
# These aliases maintain compatibility with code that imports from this module
# but now route to the unified common.exceptions implementations
# ============================================================================

# Map old names to new unified exception classes for backward compatibility
AppError = PDFToolError
"""Alias for PDFToolError - Base application error class"""

ValidationError = PDFValidationError
"""Alias for PDFValidationError - Validation error typically for user input issues"""

ProcessingError = PDFOperationError
"""Alias for PDFOperationError - PDF processing related errors"""

TimeoutError = PDFToolTimeoutError
"""Alias for PDFToolTimeoutError - Operation timeout errors"""

DependencyError = PDFToolDependencyError
"""Alias for PDFToolDependencyError - Missing dependency or tool errors"""

ExternalServiceError = InternalServerError
"""Alias for InternalServerError - Errors from external services"""

# ============================================================================
# ENHANCED ERROR HANDLERS
# These handlers work with both legacy and new exception classes
# with improved logging, context tracking, and user-friendly messages
# ============================================================================

def handle_app_error(error: PDFToolError) -> tuple:
    """
    Handle application-specific errors with enhanced context
    
    Args:
        error: PDFToolError instance
        
    Returns:
        Tuple of (response, status_code)
    """
    import traceback
    
    # Log error with full context
    logger.error(
        f"AppError [{error.error_id}]: {error.message}",
        extra={
            "error_id": error.error_id,
            "error_code": error.error_code,
            "status_code": error.status_code,
            "context": error.context,
            "cause": str(error.cause) if error.cause else None,
            "endpoint": request.endpoint if request else "unknown",
            "method": request.method if request else "unknown",
            "path": request.path if request else "unknown"
        }
    )
    
    # For security, don't expose internal details in production
    response_data = error.to_dict()
    
    # In development, include traceback
    if logger.level == logging.DEBUG:
        response_data["traceback"] = error.traceback
    
    # Add helpful suggestions based on error type
    if error.error_code == "NOT_FOUND":
        response_data["suggestion"] = "Please verify the resource ID and try again"
    elif error.error_code == "VALIDATION_ERROR":
        response_data["suggestion"] = "Please check your input and fix any validation errors"
    elif error.error_code == "TIMEOUT_ERROR":
        response_data["suggestion"] = "The operation took too long. Please try again later"
    elif error.error_code == "DEPENDENCY_ERROR":
        response_data["suggestion"] = "A required dependency is missing. Please contact support"
    
    return jsonify(response_data), error.status_code


def handle_database_error(error: DatabaseError) -> tuple:
    """Handle database-specific errors with diagnostic info"""
    error_id = str(uuid.uuid4())
    logger.error(
        f"DatabaseError [{error_id}]: {error.message}",
        extra={
            "error_code": error.error_code,
            "operation": error.context.get("operation", "unknown"),
            "table": error.context.get("table", "unknown"),
            "constraint": error.context.get("constraint", "unknown"),
            "traceback": error.traceback
        }
    )
    
    response_data = {
        "error": "Database operation failed",
        "error_code": "DATABASE_ERROR",
        "status_code": 500,
        "error_id": error_id,
        "suggestion": "Please try again. If the problem persists, contact support"
    }
    
    # In development, include more details
    if logger.level == logging.DEBUG:
        response_data.update(error.to_dict())
    
    return jsonify(response_data), 500


def handle_validation_error(error: PDFValidationError) -> tuple:
    """Handle validation errors with field information"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"ValidationError [{error_id}]: {error.message}",
        extra={
            "error_code": error.error_code,
            "field": error.context.get("field", "unknown"),
            "endpoint": request.endpoint if request else "unknown"
        }
    )
    
    response_data = {
        "error": error.message,
        "error_code": "VALIDATION_ERROR",
        "status_code": 400,
        "error_id": error_id,
        "field": error.context.get("field")
    }
    
    return jsonify(response_data), 400


def handle_timeout_error(error: PDFToolTimeoutError) -> tuple:
    """Handle timeout errors with retry information"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"TimeoutError [{error_id}]: {error.message}",
        extra={
            "error_code": error.error_code,
            "operation": error.context.get("operation", "unknown"),
            "timeout_seconds": error.context.get("timeout_seconds", "unknown")
        }
    )
    
    response_data = {
        "error": "The operation timed out",
        "error_code": "TIMEOUT_ERROR",
        "status_code": 408,
        "error_id": error_id,
        "timeout_seconds": error.context.get("timeout_seconds"),
        "suggestion": "Please try again or increase the timeout if applicable"
    }
    
    return jsonify(response_data), 408


def handle_http_exception(error: HTTPException) -> tuple:
    """Handle HTTP exceptions with standardized response"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"HTTPException [{error_id}]: {error.description}",
        extra={
            "status_code": error.code,
            "endpoint": request.endpoint if request else "unknown",
            "path": request.path if request else "unknown"
        }
    )
    
    response_data = {
        "error": error.description,
        "error_code": f"HTTP_{error.code}",
        "status_code": error.code,
        "error_id": error_id
    }
    
    return jsonify(response_data), error.code


def handle_unauthorized(error: Unauthorized) -> tuple:
    """Handle 401 Unauthorized errors - ensure JSON response for API requests"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"Unauthorized [{error_id}]: Authentication required for {request.endpoint}",
        extra={
            "endpoint": request.endpoint,
            "method": request.method,
            "path": request.path,
            "remote_addr": request.remote_addr
        }
    )
    
    # Check if this is an API request (should accept JSON)
    accept_header = request.headers.get('Accept', '')
    is_api_request = 'application/json' in accept_header or request.path.startswith('/api/')
    
    if is_api_request:
        # Return JSON for API requests
        response_data = {
            "error": "Unauthorized - authentication required",
            "error_code": "UNAUTHORIZED",
            "status_code": 401,
            "error_id": error_id,
            "suggestion": "Please log in and try again"
        }
        return jsonify(response_data), 401
    else:
        # For non-API requests, use default behavior (which is already handled by HTTPException handler)
        return handle_http_exception(error)


def handle_rate_limit(error: RateLimitError) -> tuple:
    """Handle rate limit errors with retry information"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"RateLimitError [{error_id}]: {error.message}",
        extra={
            "error_code": error.error_code,
            "limit": error.context.get("limit"),
            "retry_after_seconds": error.context.get("retry_after_seconds")
        }
    )
    
    response_data = {
        "error": "Rate limit exceeded",
        "error_code": "RATE_LIMIT_ERROR",
        "status_code": 429,
        "error_id": error_id,
        "retry_after_seconds": error.context.get("retry_after_seconds"),
        "limit": error.context.get("limit"),
        "suggestion": "Please wait before making another request"
    }
    
    return jsonify(response_data), 429


def handle_unexpected_error(error: Exception) -> tuple:
    """Handle unexpected errors with comprehensive logging"""
    import traceback
    error_id = str(uuid.uuid4())
    logger.error(
        f"UnexpectedError [{error_id}]: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "endpoint": request.endpoint if request else "unknown",
            "method": request.method if request else "unknown",
            "path": request.path if request else "unknown",
            "traceback": traceback.format_exc()
        },
        exc_info=True
    )
    
    # Don't expose internal errors to users
    response_data = {
        "error": "An unexpected error occurred",
        "error_code": "INTERNAL_ERROR",
        "status_code": 500,
        "error_id": error_id,
        "suggestion": "Please contact support if the problem persists"
    }
    
    return jsonify(response_data), 500


def register_error_handlers(app):
    """Register error handlers with the Flask application"""
    # Register for specific exception types first (more specific)
    app.errorhandler(DatabaseError)(handle_database_error)
    app.errorhandler(PDFValidationError)(handle_validation_error)
    app.errorhandler(PDFToolTimeoutError)(handle_timeout_error)
    app.errorhandler(RateLimitError)(handle_rate_limit)
    
    # Register for the unified exception class
    app.errorhandler(PDFToolError)(handle_app_error)
    
    # Also register for backward compatibility aliases
    for exc_class in [ValidationError, ProcessingError, TimeoutError, DependencyError]:
        app.errorhandler(exc_class)(handle_app_error)
    
    # Register for 401 Unauthorized specifically
    app.errorhandler(401)(handle_unauthorized)
    
    # Register for HTTP and unexpected errors (less specific, registered last)
    app.errorhandler(HTTPException)(handle_http_exception)
    app.errorhandler(Exception)(handle_unexpected_error)


def log_error_context(error: Exception, context: Dict[str, Any] = None):
    """
    Log error with additional context
    
    Args:
        error: Exception to log
        context: Additional context dictionary
        
    Returns:
        Error ID for tracking
    """
    import traceback
    error_id = str(uuid.uuid4())
    context = context or {}
    
    logger.error(
        f"Error [{error_id}]: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "context": context,
            "traceback": traceback.format_exc()
        },
        exc_info=True
    )
    
    return error_id


def handle_unauthorized(error: Unauthorized) -> tuple:
    """Handle 401 Unauthorized errors - ensure JSON response for API requests"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"Unauthorized [{error_id}]: Authentication required for {request.endpoint}",
        extra={
            "endpoint": request.endpoint,
            "method": request.method,
            "path": request.path,
            "remote_addr": request.remote_addr
        }
    )
    
    # Check if this is an API request (should accept JSON)
    accept_header = request.headers.get('Accept', '')
    is_api_request = 'application/json' in accept_header or request.path.startswith('/api/')
    
    if is_api_request:
        # Return JSON for API requests
        response_data = {
            "error": "Unauthorized - authentication required",
            "error_code": "UNAUTHORIZED",
            "status_code": 401,
            "error_id": error_id,
            "suggestion": "Please log in and try again"
        }
        return jsonify(response_data), 401
    else:
        # For non-API requests, use default behavior (which is already handled by HTTPException handler)
        return handle_http_exception(error)


def handle_rate_limit(error: RateLimitError) -> tuple:
    """Handle rate limit errors with retry information"""
    error_id = str(uuid.uuid4())
    logger.warning(
        f"RateLimitError [{error_id}]: {error.message}",
        extra={
            "error_code": error.error_code,
            "limit": error.context.get("limit"),
            "retry_after_seconds": error.context.get("retry_after_seconds")
        }
    )
    
    response_data = {
        "error": "Rate limit exceeded",
        "error_code": "RATE_LIMIT_ERROR",
        "status_code": 429,
        "error_id": error_id,
        "retry_after_seconds": error.context.get("retry_after_seconds"),
        "limit": error.context.get("limit"),
        "suggestion": "Please wait before making another request"
    }
    
    return jsonify(response_data), 429


def handle_unexpected_error(error: Exception) -> tuple:
    """Handle unexpected errors with comprehensive logging"""
    import traceback
    error_id = str(uuid.uuid4())
    logger.error(
        f"UnexpectedError [{error_id}]: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "endpoint": request.endpoint if request else "unknown",
            "method": request.method if request else "unknown",
            "path": request.path if request else "unknown",
            "traceback": traceback.format_exc()
        },
        exc_info=True
    )
    
    # Don't expose internal errors to users
    response_data = {
        "error": "An unexpected error occurred",
        "error_code": "INTERNAL_ERROR",
        "status_code": 500,
        "error_id": error_id,
        "suggestion": "Please contact support if the problem persists"
    }
    
    return jsonify(response_data), 500


def register_error_handlers(app):
    """Register error handlers with the Flask application"""
    # Register for specific exception types first (more specific)
    app.errorhandler(DatabaseError)(handle_database_error)
    app.errorhandler(PDFValidationError)(handle_validation_error)
    app.errorhandler(PDFToolTimeoutError)(handle_timeout_error)
    app.errorhandler(RateLimitError)(handle_rate_limit)
    
    # Register for the unified exception class
    app.errorhandler(PDFToolError)(handle_app_error)
    
    # Also register for backward compatibility aliases
    for exc_class in [ValidationError, ProcessingError, TimeoutError, DependencyError]:
        app.errorhandler(exc_class)(handle_app_error)
    
    # Register for 401 Unauthorized specifically
    app.errorhandler(401)(handle_unauthorized)
    
    # Register for HTTP and unexpected errors (less specific, registered last)
    app.errorhandler(HTTPException)(handle_http_exception)
    app.errorhandler(Exception)(handle_unexpected_error)


def log_error_context(error: Exception, context: Dict[str, Any] = None):
    """
    Log error with additional context
    
    Args:
        error: Exception to log
        context: Additional context dictionary
        
    Returns:
        Error ID for tracking
    """
    import traceback
    error_id = str(uuid.uuid4())
    context = context or {}
    
    logger.error(
        f"Error [{error_id}]: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "context": context,
            "traceback": traceback.format_exc()
        },
        exc_info=True
    )
    
    return error_id


__all__ = [
    # Unified exceptions from common.exceptions
    'PDFToolError',
    'PDFValidationError',
    'PDFOperationError',
    'PDFToolTimeoutError',
    'PDFToolDependencyError',
    'AuthenticationError',
    'AuthorizationError',
    'NotFoundError',
    'ConflictError',
    'InternalServerError',
    'DatabaseError',
    'ConfigurationError',
    'RateLimitError',
    # Backward compatibility aliases
    'AppError',
    'ValidationError',
    'ProcessingError',
    'TimeoutError',
    'DependencyError',
    'ExternalServiceError',
    # Error handlers
    'handle_app_error',
    'handle_database_error',
    'handle_validation_error',
    'handle_timeout_error',
    'handle_http_exception',
    'handle_unauthorized',
    'handle_rate_limit',
    'handle_unexpected_error',
    'register_error_handlers',
    'log_error_context',
]