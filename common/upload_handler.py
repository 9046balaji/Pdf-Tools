"""
Shared File Upload Handler
This module provides reusable file upload functionality for all PDF features
"""

from flask import jsonify, request
from werkzeug.utils import secure_filename
from flask_login import current_user
import os
import logging

logger = logging.getLogger(__name__)


def check_duplicate_file(filename, file_size):
    """
    Check if a file with the same name and size already exists in the database for the current user
    
    Args:
        filename: Original filename to check
        file_size: Size of file in bytes
    
    Returns:
        Tuple: (is_duplicate, existing_file_record)
        - is_duplicate: Boolean indicating if a duplicate was found
        - existing_file_record: The existing FileRecord object if duplicate found, None otherwise
    """
    try:
        from database.models import FileRecord
        
        # Check if file with same name and size exists for this user
        existing_file = FileRecord.query.filter_by(
            user_id=current_user.id,
            original_filename=filename,
            file_size=file_size
        ).first()
        
        if existing_file:
            logger.info(f"Duplicate file detected: {filename} ({file_size} bytes) - already exists in database")
            return True, existing_file
        
        return False, None
    
    except Exception as e:
        logger.error(f"Error checking duplicate files: {e}")
        # If we can't check, allow upload to proceed (fail open)
        return False, None


def handle_feature_file_upload(app, allowed_extensions=None, max_file_size=None):
    """
    Universal file upload handler for all PDF processing features
    
    Args:
        app: Flask application instance
        allowed_extensions: Set of allowed file extensions (e.g., {'pdf', 'docx'})
        max_file_size: Maximum file size in bytes
    
    Returns:
        Tuple: (success, file_path, error_message, filename)
        - success: Boolean indicating if upload was successful
        - file_path: Path to uploaded file (only if success=True)
        - error_message: Error message (only if success=False)
        - filename: Original filename provided by user
    
    Example:
        success, filepath, error_msg, filename = handle_feature_file_upload(app, {'pdf'})
        if not success:
            return jsonify({'error': error_msg}), 400
        # Use filepath for processing
    """
    
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return False, None, "No file part in request", None
        
        file = request.files['file']
        
        # Check if file has filename
        if not file or file.filename == '':
            return False, None, "No file selected", None
        
        original_filename = file.filename
        
        # Set defaults
        if allowed_extensions is None:
            allowed_extensions = {'pdf', 'docx', 'xlsx', 'pptx', 'html', 'txt'}
        
        if max_file_size is None:
            max_file_size = app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
        
        # Validate file extension
        file_ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else None
        if not file_ext or file_ext not in allowed_extensions:
            allowed_str = ', '.join(sorted(allowed_extensions))
            return False, None, f"File type not allowed. Allowed types: {allowed_str}", original_filename
        
        # Check file size (seek to end to get size)
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > max_file_size:
            max_mb = max_file_size / (1024 * 1024)
            file_mb = file_size / (1024 * 1024)
            return False, None, f"File too large. Max: {max_mb:.0f}MB, Got: {file_mb:.2f}MB", original_filename
        
        if file_size == 0:
            return False, None, "File is empty", original_filename
        
        # Check for duplicate files in database (same name and size)
        try:
            is_duplicate, existing_file = check_duplicate_file(original_filename, file_size)
            if is_duplicate:
                logger.warning(f"Duplicate file detected during upload: {original_filename} ({file_size} bytes)")
                return False, None, f"This file already exists in your account (same name and size). File was not uploaded.", original_filename
        except Exception as e:
            logger.error(f"Error checking for duplicates: {e}")
            # Continue with upload if duplicate check fails (fail open)
        
        # Create upload folder
        upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
        # Convert to absolute path to ensure consistent path resolution
        upload_folder = os.path.abspath(upload_folder)
        os.makedirs(upload_folder, exist_ok=True)
        
        # Sanitize filename
        safe_filename = secure_filename(original_filename)
        
        # Handle duplicate filenames with counter
        filepath = os.path.join(upload_folder, safe_filename)
        if os.path.exists(filepath):
            name, ext = os.path.splitext(safe_filename)
            counter = 1
            while True:
                unique_filename = f"{name}({counter}){ext}"
                filepath = os.path.join(upload_folder, unique_filename)
                if not os.path.exists(filepath):
                    break
                counter += 1
            logger.info(f"File already exists, saved as: {unique_filename}")
        
        # Save file
        try:
            file.save(filepath)
            logger.info(f"File uploaded: {original_filename} -> {os.path.basename(filepath)} ({file_size} bytes)")
            return True, filepath, None, original_filename
        
        except OSError as e:
            logger.error(f"Disk write error: {e}")
            return False, None, "Failed to save file to disk", original_filename
    
    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        return False, None, f"Upload failed: {str(e)}", None


def get_upload_error_response(error_message):
    """
    Generate standardized error response for upload failures
    
    Args:
        error_message: Description of what went wrong
    
    Returns:
        Flask response tuple
    """
    return jsonify({
        'error': 'File upload failed',
        'details': error_message,
        'status': 'upload_error'
    }), 400


def validate_file_exists(filepath):
    """
    Validate that uploaded file exists and is readable
    
    Args:
        filepath: Path to file to validate
    
    Returns:
        Tuple: (is_valid, error_message)
    """
    try:
        if not os.path.exists(filepath):
            return False, "File not found after upload"
        
        if not os.path.isfile(filepath):
            return False, "Upload path is not a file"
        
        if os.path.getsize(filepath) == 0:
            return False, "Uploaded file is empty"
        
        # Try to read first few bytes to verify file is accessible
        try:
            with open(filepath, 'rb') as f:
                f.read(1024)  # Read first 1KB
        except IOError as e:
            return False, f"File is not readable: {str(e)}"
        
        return True, None
    
    except Exception as e:
        logger.error(f"File validation error: {e}")
        return False, f"Validation error: {str(e)}"


def cleanup_temp_file(filepath):
    """
    Safely delete a temporary uploaded file
    
    Args:
        filepath: Path to file to delete
    
    Returns:
        Boolean: True if deleted successfully, False otherwise
    """
    try:
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"Cleaned up temporary file: {filepath}")
            return True
    except Exception as e:
        logger.warning(f"Failed to cleanup file {filepath}: {e}")
    
    return False
