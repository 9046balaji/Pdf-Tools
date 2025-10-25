"""
Error Middleware
This module provides centralized error handling middleware for the Flask application.
"""

import logging
import time
import uuid
from functools import wraps
from flask import request, g, jsonify, has_request_context
from .error_handling import AppError, log_error_context

# Custom formatter that safely handles missing correlation_id
class SafeFormatter(logging.Formatter):
    """Formatter that gracefully handles missing correlation_id field"""
    def format(self, record):
        # Add correlation_id if not present
        if not hasattr(record, 'correlation_id'):
            record.correlation_id = 'unknown'
        return super().format(record)

# Custom handler class that uses SafeFormatter by default
class SafeLoggingHandler(logging.StreamHandler):
    """Stream handler that safely handles correlation_id"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFormatter(SafeFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(correlation_id)s] - %(message)s'
        ))

# Configure logging format to include correlation IDs
# Use our custom handler instead of basicConfig to ensure SafeFormatter is used
if not logging.root.handlers:
    handler = SafeLoggingHandler()
    logging.root.addHandler(handler)
    logging.root.setLevel(logging.INFO)

# Also apply safe formatter to any existing handlers
for handler in logging.root.handlers:
    if not isinstance(handler.formatter, SafeFormatter):
        handler.setFormatter(SafeFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(correlation_id)s] - %(message)s'
        ))

logger = logging.getLogger(__name__)

def error_middleware(app):
    """Apply error handling middleware to the Flask application"""
    
    @app.before_request
    def before_request():
        """Set up request context with correlation ID"""
        g.start_time = time.time()
        g.correlation_id = request.headers.get('X-Correlation-ID', str(uuid.uuid4()))
        g.request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
        
        # Add correlation ID to the logging context
        class CorrelationIdFilter(logging.Filter):
            def filter(self, record):
                # Check if we're in a request context
                if has_request_context() and hasattr(g, 'correlation_id'):
                    record.correlation_id = g.correlation_id
                else:
                    record.correlation_id = 'unknown'
                return True
        
        # Apply filter to all loggers
        for handler in logging.root.handlers:
            # Remove any existing CorrelationIdFilter to avoid duplicates
            handler.filters = [f for f in handler.filters if not isinstance(f, CorrelationIdFilter)]
            handler.addFilter(CorrelationIdFilter())
        
        # Log incoming request
        logger.info(f"Incoming request: {request.method} {request.url}",
                    extra={
                        "method": request.method,
                        "url": request.url,
                        "remote_addr": request.remote_addr,
                        "user_agent": request.user_agent.string if request.user_agent else None,
                        "request_id": g.request_id
                    })
    
    @app.after_request
    def after_request(response):
        """Log response information"""
        duration = time.time() - g.start_time if hasattr(g, 'start_time') else 0
        
        # Log response
        logger.info(f"Response: {response.status_code}",
                    extra={
                        "status_code": response.status_code,
                        "duration_ms": int(duration * 1000),
                        "request_id": getattr(g, 'request_id', 'unknown')
                    })
        
        # Add correlation ID to response headers
        response.headers['X-Correlation-ID'] = getattr(g, 'correlation_id', str(uuid.uuid4()))
        
        return response
    
    @app.teardown_request
    def teardown_request(exception):
        """Handle any exceptions that occurred during request processing"""
        if exception:
            correlation_id = getattr(g, 'correlation_id', str(uuid.uuid4()))
            log_error_context(exception, {
                "phase": "request_teardown",
                "endpoint": request.endpoint if request else "unknown",
                "method": request.method if request else "unknown",
                "url": request.url if request else "unknown"
            })
            
            # If we're in debug mode, re-raise the exception for development
            if app.config.get('DEBUG', False):
                raise exception

def with_error_handling(operation_name: str = None):
    """
    Decorator for consistent error handling in route functions.
    
    Args:
        operation_name: Name of the operation for logging purposes
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Check if we're in a request context
            if has_request_context() and hasattr(g, 'correlation_id'):
                correlation_id = g.correlation_id
            else:
                correlation_id = str(uuid.uuid4())
                
            op_name = operation_name or func.__name__
            
            try:
                logger.info(f"Starting operation: {op_name}",
                            extra={"operation": op_name})
                result = func(*args, **kwargs)
                logger.info(f"Completed operation: {op_name}",
                            extra={"operation": op_name})
                return result
                
            except AppError:
                # Re-raise AppErrors as they're already properly formatted
                raise
                
            except Exception as e:
                # Log and convert unexpected errors to AppErrors
                log_error_context(e, {
                    "operation": op_name,
                    "args": str(args),
                    "endpoint": request.endpoint if has_request_context() and request else "unknown"
                })
                
                # Convert to appropriate AppError based on context
                raise AppError(
                    message=f"Operation '{op_name}' failed: {str(e)}",
                    error_code="OPERATION_FAILED",
                    status_code=500,
                    correlation_id=correlation_id
                ) from e
                
        return wrapper
    return decorator

def safe_execute(func, *args, fallback=None, **kwargs):
    """
    Safely execute a function with error handling.
    
    Args:
        func: Function to execute
        fallback: Value to return if function fails
        *args: Positional arguments for the function
        **kwargs: Keyword arguments for the function
        
    Returns:
        Result of function execution or fallback value
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        # Check if we're in a request context
        if has_request_context() and hasattr(g, 'correlation_id'):
            correlation_id = g.correlation_id
        else:
            correlation_id = str(uuid.uuid4())
            
        log_error_context(e, {
            "operation": "safe_execute",
            "function": func.__name__
        })
        
        if fallback is not None:
            return fallback
        raise AppError(
            message=f"Safe execution failed for {func.__name__}: {str(e)}",
            error_code="SAFE_EXECUTE_FAILED",
            status_code=500,
            correlation_id=correlation_id
        ) from e