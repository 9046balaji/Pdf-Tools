"""
Centralized Constants for PDF Tools Application
This module contains all magic numbers and configuration constants
to avoid hardcoding values throughout the codebase.
"""

# ===== FILE SIZE LIMITS =====
# Maximum file size for uploads (1 GB)
MAX_FILE_SIZE_BYTES = 1024 * 1024 * 1024  # 1GB

# Maximum file size for blob storage (100 MB)
BLOB_MAX_SIZE_BYTES = 100 * 1024 * 1024  # 100MB

# Minimum file size for compression to be effective (1 KB)
COMPRESSION_MIN_SIZE_BYTES = 1024  # 1KB

# Chunk size for streaming file reads (1 MB)
STREAM_CHUNK_SIZE = 1024 * 1024  # 1MB


# ===== TIMEOUT VALUES =====
# Default operation timeout (5 minutes)
DEFAULT_OPERATION_TIMEOUT = 300  # seconds

# Subprocess timeout for external tools (1 minute)
SUBPROCESS_TIMEOUT = 60  # seconds

# Database connection timeout (10 seconds)
DB_CONNECT_TIMEOUT = 10  # seconds

# HTTP request timeout (30 seconds)
HTTP_REQUEST_TIMEOUT = 30  # seconds


# ===== PAGINATION =====
# Default page size for list endpoints
DEFAULT_PAGE_SIZE = 20

# Maximum page size allowed
MAX_PAGE_SIZE = 100


# ===== FILE CLEANUP =====
# Days before orphaned files are cleaned up
ORPHAN_FILE_CLEANUP_DAYS = 7

# Days before temp files are cleaned up
TEMP_FILE_CLEANUP_DAYS = 1


# ===== RATE LIMITING =====
# Default API rate limit (requests per hour)
DEFAULT_RATE_LIMIT_PER_HOUR = 200

# Upload rate limit (per hour)
UPLOAD_RATE_LIMIT_PER_HOUR = 50

# Login attempt limit (per minute)
LOGIN_RATE_LIMIT_PER_MINUTE = 5


# ===== PDF PROCESSING =====
# Maximum pages for certain operations
MAX_PAGES_FOR_PREVIEW = 10

# Maximum number of files for merge operation
MAX_FILES_FOR_MERGE = 50

# DPI for image conversion
DEFAULT_IMAGE_DPI = 150
HIGH_QUALITY_IMAGE_DPI = 300

# Compression quality levels
COMPRESSION_LEVELS = {
    'low': {'image_quality': 95, 'dpi': 150},
    'medium': {'image_quality': 75, 'dpi': 120},
    'high': {'image_quality': 50, 'dpi': 96}
}


# ===== WATERMARK SETTINGS =====
# Maximum watermark text length
MAX_WATERMARK_TEXT_LENGTH = 200

# Default watermark opacity (0.0 to 1.0)
DEFAULT_WATERMARK_OPACITY = 0.3

# Default watermark font size
DEFAULT_WATERMARK_FONT_SIZE = 50


# ===== SECURITY =====
# Password reset token expiry (1 hour)
PASSWORD_RESET_TOKEN_EXPIRY = 3600  # seconds

# Session timeout (7 days)
SESSION_TIMEOUT_DAYS = 7

# Minimum password length
MIN_PASSWORD_LENGTH = 8

# Maximum login attempts before lockout
MAX_LOGIN_ATTEMPTS = 5

# Account lockout duration (15 minutes)
ACCOUNT_LOCKOUT_DURATION = 900  # seconds


# ===== ALLOWED FILE TYPES =====
ALLOWED_PDF_EXTENSIONS = {'pdf'}
ALLOWED_DOCUMENT_EXTENSIONS = {'pdf', 'docx', 'doc', 'odt', 'rtf', 'txt'}
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff'}
ALLOWED_SPREADSHEET_EXTENSIONS = {'xlsx', 'xls', 'csv', 'ods'}
ALLOWED_PRESENTATION_EXTENSIONS = {'pptx', 'ppt', 'odp'}
ALLOWED_ALL_EXTENSIONS = (
    ALLOWED_PDF_EXTENSIONS | 
    ALLOWED_DOCUMENT_EXTENSIONS | 
    ALLOWED_IMAGE_EXTENSIONS |
    ALLOWED_SPREADSHEET_EXTENSIONS |
    ALLOWED_PRESENTATION_EXTENSIONS
)


# ===== MIME TYPES =====
MIME_TYPES = {
    'pdf': 'application/pdf',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'doc': 'application/msword',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'xls': 'application/vnd.ms-excel',
    'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'ppt': 'application/vnd.ms-powerpoint',
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'txt': 'text/plain',
    'html': 'text/html',
}


# ===== ERROR CODES =====
ERROR_CODES = {
    'VALIDATION_ERROR': 'VALIDATION_ERROR',
    'FILE_NOT_FOUND': 'FILE_NOT_FOUND',
    'UNAUTHORIZED': 'UNAUTHORIZED',
    'FORBIDDEN': 'FORBIDDEN',
    'PROCESSING_ERROR': 'PROCESSING_ERROR',
    'FILE_TOO_LARGE': 'FILE_TOO_LARGE',
    'INVALID_FILE_TYPE': 'INVALID_FILE_TYPE',
    'RATE_LIMIT_EXCEEDED': 'RATE_LIMIT_EXCEEDED',
    'DATABASE_ERROR': 'DATABASE_ERROR',
    'EXTERNAL_SERVICE_ERROR': 'EXTERNAL_SERVICE_ERROR',
}
