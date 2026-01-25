"""
Standardized API Response Helpers for PDF Tools Application
Provides consistent JSON response format across all endpoints.
"""
from flask import jsonify
from typing import Any, Optional, Dict, Union


def success_response(
    data: Optional[Any] = None, 
    message: Optional[str] = None, 
    status_code: int = 200,
    **extra_fields
) -> tuple:
    """
    Create a standardized success response.
    
    Args:
        data: The data to include in the response (can be dict, list, or any JSON-serializable type)
        message: Optional success message
        status_code: HTTP status code (default 200)
        **extra_fields: Additional fields to include in the response
        
    Returns:
        Tuple of (response_json, status_code)
        
    Example:
        return success_response(
            data={'file_id': 123, 'filename': 'output.pdf'},
            message='File processed successfully'
        )
        
        # Returns: {'success': True, 'message': '...', 'data': {...}}, 200
    """
    response = {'success': True}
    
    if message:
        response['message'] = message
    
    if data is not None:
        response['data'] = data
    
    # Add any extra fields
    response.update(extra_fields)
    
    return jsonify(response), status_code


def error_response(
    error: str, 
    error_code: Optional[str] = None, 
    status_code: int = 400,
    details: Optional[Dict[str, Any]] = None,
    **extra_fields
) -> tuple:
    """
    Create a standardized error response.
    
    Args:
        error: The error message
        error_code: A machine-readable error code (e.g., 'VALIDATION_ERROR')
        status_code: HTTP status code (default 400)
        details: Additional error details (e.g., field validation errors)
        **extra_fields: Additional fields to include in the response
        
    Returns:
        Tuple of (response_json, status_code)
        
    Example:
        return error_response(
            error='File not found',
            error_code='FILE_NOT_FOUND',
            status_code=404
        )
        
        # Returns: {'success': False, 'error': '...', 'error_code': '...'}, 404
    """
    response = {
        'success': False,
        'error': error,
        'error_code': error_code or 'ERROR'
    }
    
    if details:
        response['details'] = details
    
    # Add any extra fields
    response.update(extra_fields)
    
    return jsonify(response), status_code


def validation_error_response(
    errors: Union[Dict[str, str], list], 
    message: str = "Validation failed"
) -> tuple:
    """
    Create a standardized validation error response.
    
    Args:
        errors: Dictionary of field errors or list of error messages
        message: Overall error message
        
    Returns:
        Tuple of (response_json, status_code=400)
        
    Example:
        return validation_error_response({
            'email': 'Invalid email format',
            'password': 'Password too short'
        })
    """
    return error_response(
        error=message,
        error_code='VALIDATION_ERROR',
        status_code=400,
        details={'validation_errors': errors}
    )


def not_found_response(
    resource: str = "Resource",
    resource_id: Optional[Union[int, str]] = None
) -> tuple:
    """
    Create a standardized 404 not found response.
    
    Args:
        resource: The type of resource not found
        resource_id: Optional ID of the resource
        
    Returns:
        Tuple of (response_json, status_code=404)
        
    Example:
        return not_found_response('File', file_id)
    """
    if resource_id:
        message = f"{resource} with ID {resource_id} not found"
    else:
        message = f"{resource} not found"
    
    return error_response(
        error=message,
        error_code='NOT_FOUND',
        status_code=404
    )


def unauthorized_response(message: str = "Authentication required") -> tuple:
    """
    Create a standardized 401 unauthorized response.
    
    Args:
        message: The error message
        
    Returns:
        Tuple of (response_json, status_code=401)
    """
    return error_response(
        error=message,
        error_code='UNAUTHORIZED',
        status_code=401
    )


def forbidden_response(message: str = "Access denied") -> tuple:
    """
    Create a standardized 403 forbidden response.
    
    Args:
        message: The error message
        
    Returns:
        Tuple of (response_json, status_code=403)
    """
    return error_response(
        error=message,
        error_code='FORBIDDEN',
        status_code=403
    )


def processing_error_response(
    error: str,
    operation: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> tuple:
    """
    Create a standardized processing error response for PDF operations.
    
    Args:
        error: The error message
        operation: The operation that failed (e.g., 'merge', 'compress')
        details: Additional error details
        
    Returns:
        Tuple of (response_json, status_code=500)
    """
    extra = {}
    if operation:
        extra['operation'] = operation
    
    return error_response(
        error=error,
        error_code='PROCESSING_ERROR',
        status_code=500,
        details=details,
        **extra
    )


def file_response(
    file_id: int,
    filename: str,
    file_size: Optional[int] = None,
    download_url: Optional[str] = None,
    message: str = "File processed successfully",
    **extra_fields
) -> tuple:
    """
    Create a standardized file processing success response.
    
    Args:
        file_id: The processed file ID
        filename: The filename
        file_size: Optional file size in bytes
        download_url: Optional URL to download the file
        message: Success message
        **extra_fields: Additional fields
        
    Returns:
        Tuple of (response_json, status_code=200)
    """
    data = {
        'file_id': file_id,
        'filename': filename
    }
    
    if file_size is not None:
        data['file_size'] = file_size
        data['file_size_formatted'] = format_file_size(file_size)
    
    if download_url:
        data['download_url'] = download_url
    
    data.update(extra_fields)
    
    return success_response(data=data, message=message)


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted string (e.g., '1.5 MB')
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
