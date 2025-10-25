"""
Common utilities and shared code for PDF Tool Application
"""

from .exceptions import (
    PDFToolError,
    PDFValidationError,
    PDFOperationError,
    PDFToolTimeoutError,
    PDFToolDependencyError,
    AuthenticationError,
    NotFoundError,
    ProcessingError,
    ExternalServiceError,
    FileValidationError
)

from .subprocess_utils import (
    check_tool_available,
    require_tool,
    safe_subprocess_run
)

from .file_validation import (
    validate_file_extension,
    validate_file_size,
    validate_file_mime_type,
    validate_file_readable,
    validate_file_writable,
    comprehensive_file_validation,
    get_file_info,
    DEFAULT_ALLOWED_EXTENSIONS,
    DEFAULT_MAX_FILE_SIZE,
)

__all__ = [
    # Exceptions
    "PDFToolError",
    "PDFValidationError",
    "PDFOperationError",
    "PDFToolTimeoutError",
    "PDFToolDependencyError",
    "AuthenticationError",
    "NotFoundError",
    "ProcessingError",
    "ExternalServiceError",
    "FileValidationError",
    # Utilities
    "check_tool_available",
    "require_tool",
    "safe_subprocess_run",
    # File Validation
    "validate_file_extension",
    "validate_file_size",
    "validate_file_mime_type",
    "validate_file_readable",
    "validate_file_writable",
    "comprehensive_file_validation",
    "get_file_info",
    "DEFAULT_ALLOWED_EXTENSIONS",
    "DEFAULT_MAX_FILE_SIZE",
]
