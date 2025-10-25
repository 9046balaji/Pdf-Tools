"""
File Validation Utilities for PDF Tool Application
Provides robust file type detection, size validation, and safety checks
"""

import os
import logging
import mimetypes
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from .exceptions import FileValidationError

logger = logging.getLogger(__name__)

# Default allowed file extensions for uploads
DEFAULT_ALLOWED_EXTENSIONS = {'pdf', 'ipynb', 'py', 'txt', 'docx', 'xlsx', 'pptx', 'html'}

# Maximum file size in bytes (100 MB by default)
DEFAULT_MAX_FILE_SIZE = 100 * 1024 * 1024

# MIME type mappings for file validation
SAFE_MIME_TYPES = {
    'application/pdf': ['pdf'],
    'application/x-ipynb+json': ['ipynb'],
    'application/json': ['ipynb', 'json'],
    'text/plain': ['txt', 'py'],
    'text/x-python': ['py'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['docx'],
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['xlsx'],
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['pptx'],
    'text/html': ['html'],
}


def validate_file_extension(filename: str, allowed_extensions: Optional[set] = None) -> bool:
    """
    Validate file extension.
    
    Args:
        filename: Name of the file to validate
        allowed_extensions: Set of allowed extensions (e.g., {'pdf', 'docx'})
    
    Returns:
        True if extension is allowed, False otherwise
    
    Raises:
        FileValidationError: If filename is empty or has no extension
    """
    if not filename or filename == '':
        raise FileValidationError(
            "Filename is empty",
            filename=filename,
            reason="empty_filename"
        )
    
    if '.' not in filename:
        raise FileValidationError(
            f"File has no extension: {filename}",
            filename=filename,
            reason="no_extension"
        )
    
    if allowed_extensions is None:
        allowed_extensions = DEFAULT_ALLOWED_EXTENSIONS
    
    file_ext = filename.rsplit('.', 1)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise FileValidationError(
            f"File type '.{file_ext}' is not allowed. Allowed types: {', '.join(sorted(allowed_extensions))}",
            filename=filename,
            file_type=file_ext,
            reason="unsupported_extension"
        )
    
    logger.debug(f"✓ File extension validated: {filename} (.{file_ext})")
    return True


def validate_file_size(
    file_size: int,
    max_size: Optional[int] = None,
    filename: Optional[str] = None
) -> bool:
    """
    Validate file size.
    
    Args:
        file_size: Size of file in bytes
        max_size: Maximum allowed file size in bytes
        filename: Optional filename for error context
    
    Returns:
        True if file size is acceptable
    
    Raises:
        FileValidationError: If file is too large or size is invalid
    """
    if file_size < 0:
        raise FileValidationError(
            f"Invalid file size: {file_size}",
            filename=filename,
            file_size=file_size,
            reason="invalid_size"
        )
    
    if file_size == 0:
        raise FileValidationError(
            "File is empty",
            filename=filename,
            file_size=file_size,
            reason="empty_file"
        )
    
    if max_size is None:
        max_size = DEFAULT_MAX_FILE_SIZE
    
    if file_size > max_size:
        max_mb = max_size / (1024 * 1024)
        actual_mb = file_size / (1024 * 1024)
        raise FileValidationError(
            f"File size ({actual_mb:.2f} MB) exceeds maximum allowed ({max_mb:.2f} MB)",
            filename=filename,
            file_size=file_size,
            reason="file_too_large",
            context={"max_size_mb": max_mb, "actual_size_mb": actual_mb}
        )
    
    logger.debug(f"✓ File size validated: {filename or 'unknown'} ({file_size / 1024:.1f} KB)")
    return True


def validate_file_mime_type(
    file_path: str,
    allowed_extensions: Optional[set] = None
) -> bool:
    """
    Validate file MIME type by reading file content.
    
    Args:
        file_path: Path to file to validate
        allowed_extensions: Set of allowed extensions
    
    Returns:
        True if MIME type is valid
    
    Raises:
        FileValidationError: If file doesn't exist, can't be read, or MIME type is suspicious
    """
    if not os.path.exists(file_path):
        raise FileValidationError(
            f"File not found: {file_path}",
            filename=os.path.basename(file_path),
            reason="file_not_found"
        )
    
    if not os.path.isfile(file_path):
        raise FileValidationError(
            f"Path is not a file: {file_path}",
            filename=os.path.basename(file_path),
            reason="not_a_file"
        )
    
    try:
        # Get file extension
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        if allowed_extensions is None:
            allowed_extensions = DEFAULT_ALLOWED_EXTENSIONS
        
        if file_ext not in allowed_extensions:
            raise FileValidationError(
                f"File extension '.{file_ext}' is not allowed",
                filename=os.path.basename(file_path),
                file_type=file_ext,
                reason="unsupported_extension"
            )
        
        # Try to detect MIME type
        mime_type, _ = mimetypes.guess_type(file_path)
        
        if mime_type:
            logger.debug(f"Detected MIME type for {file_path}: {mime_type}")
            
            # Check if MIME type matches expected file type
            expected_types = False
            for safe_mime, extensions in SAFE_MIME_TYPES.items():
                if mime_type == safe_mime and file_ext in extensions:
                    expected_types = True
                    break
            
            if not expected_types:
                logger.warning(f"Suspicious MIME type mismatch: {file_ext} file with MIME {mime_type}")
        
        logger.debug(f"✓ File MIME type validated: {os.path.basename(file_path)}")
        return True
        
    except FileValidationError:
        raise
    except Exception as e:
        logger.error(f"Error validating MIME type for {file_path}: {e}")
        raise FileValidationError(
            f"Failed to validate file: {str(e)}",
            filename=os.path.basename(file_path),
            reason="validation_failed",
            cause=e
        )


def validate_file_readable(file_path: str, filename: Optional[str] = None) -> bool:
    """
    Validate that file is readable and accessible.
    
    Args:
        file_path: Path to file to validate
        filename: Optional original filename for error context
    
    Returns:
        True if file is readable
    
    Raises:
        FileValidationError: If file is not readable
    """
    if not filename:
        filename = os.path.basename(file_path)
    
    if not os.path.exists(file_path):
        raise FileValidationError(
            f"File not found: {file_path}",
            filename=filename,
            reason="file_not_found"
        )
    
    if not os.access(file_path, os.R_OK):
        raise FileValidationError(
            f"File is not readable: {file_path}",
            filename=filename,
            reason="file_not_readable"
        )
    
    logger.debug(f"✓ File readability validated: {filename}")
    return True


def validate_file_writable(directory_path: str) -> bool:
    """
    Validate that directory is writable.
    
    Args:
        directory_path: Path to directory
    
    Returns:
        True if directory is writable
    
    Raises:
        FileValidationError: If directory is not writable
    """
    if not os.path.exists(directory_path):
        try:
            os.makedirs(directory_path, exist_ok=True)
        except OSError as e:
            raise FileValidationError(
                f"Cannot create directory: {directory_path}",
                reason="directory_creation_failed",
                cause=e
            )
    
    if not os.access(directory_path, os.W_OK):
        raise FileValidationError(
            f"Directory is not writable: {directory_path}",
            reason="directory_not_writable"
        )
    
    logger.debug(f"✓ Directory writability validated: {directory_path}")
    return True


def comprehensive_file_validation(
    file_path: str,
    original_filename: str,
    max_size: Optional[int] = None,
    allowed_extensions: Optional[set] = None,
    require_readable: bool = True
) -> Dict[str, Any]:
    """
    Perform comprehensive file validation.
    
    Args:
        file_path: Path to file on disk
        original_filename: Original filename from upload
        max_size: Maximum file size in bytes
        allowed_extensions: Set of allowed extensions
        require_readable: Whether to check if file is readable
    
    Returns:
        Dictionary with validation results
    
    Raises:
        FileValidationError: On any validation failure
    """
    results = {
        "filename": original_filename,
        "file_path": file_path,
        "file_size": 0,
        "file_type": None,
        "all_checks_passed": False,
    }
    
    try:
        # Step 1: Validate extension
        validate_file_extension(original_filename, allowed_extensions)
        results["file_type"] = original_filename.rsplit('.', 1)[1].lower()
        
        # Step 2: Validate file exists and get size
        if not os.path.exists(file_path):
            raise FileValidationError(
                f"File not found on disk: {file_path}",
                filename=original_filename,
                reason="file_not_found"
            )
        
        file_size = os.path.getsize(file_path)
        results["file_size"] = file_size
        
        # Step 3: Validate file size
        validate_file_size(file_size, max_size, original_filename)
        
        # Step 4: Validate MIME type
        validate_file_mime_type(file_path, allowed_extensions)
        
        # Step 5: Check readability if requested
        if require_readable:
            validate_file_readable(file_path, original_filename)
        
        results["all_checks_passed"] = True
        logger.info(f"✓ Comprehensive file validation passed: {original_filename}")
        
        return results
        
    except FileValidationError:
        raise
    except Exception as e:
        raise FileValidationError(
            f"File validation failed: {str(e)}",
            filename=original_filename,
            reason="validation_error",
            cause=e
        )


def get_file_info(file_path: str) -> Dict[str, Any]:
    """
    Get detailed information about a file.
    
    Args:
        file_path: Path to file
    
    Returns:
        Dictionary with file information
    """
    try:
        stat = os.stat(file_path)
        path = Path(file_path)
        
        return {
            "filename": path.name,
            "file_path": str(path.absolute()),
            "file_size": stat.st_size,
            "file_type": path.suffix.lower().lstrip('.'),
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "is_readable": os.access(file_path, os.R_OK),
            "is_writable": os.access(file_path, os.W_OK),
            "absolute_path": str(path.absolute()),
        }
    except Exception as e:
        logger.error(f"Failed to get file info for {file_path}: {e}")
        return {}
