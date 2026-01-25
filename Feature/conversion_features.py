"""
Conversion Features
This module contains all the file conversion functionality with robust error handling
"""

def register_conversion_features(app):
    """Register all conversion features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request
    from flask_login import login_required, current_user
    import os
    import sys
    import uuid
    import logging
    from datetime import datetime, timezone
    
    # Import error handling and utilities using absolute imports
    from .error_handling import ValidationError, ProcessingError, NotFoundError
    from .error_middleware import with_error_handling
    from common.exceptions import FileValidationError, PDFOperationError
    from common.file_validation import comprehensive_file_validation, validate_file_readable
    
    # Import Celery async tasks (v4.3 conversion functions)
    try:
        from tasks import app as celery_app, async_office_to_pdf, async_ipynb_to_pdf, async_html_to_pdf
    except ImportError:
        celery_app = None
        async_office_to_pdf = None
        async_ipynb_to_pdf = None
        async_html_to_pdf = None
    
    # Import models
    from database.models import FileRecord
    from app import db
    
    # Import PDF conversion module
    from pdf_modules.pdf_convert import PDFConvertMixin
    
    logger = logging.getLogger(__name__)
    
    # Initialize PDF converter instance
    pdf_converter = PDFConvertMixin()
    
    # NOTE: IPYNB and Python conversion endpoints have been removed from this module
    # as they are now handled through the main API endpoint in api_features.py