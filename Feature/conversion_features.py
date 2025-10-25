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
    
    # NOTE: Original /enhanced/ipynb-to-pdf, /enhanced/ipynb-to-docx, /enhanced/py-to-ipynb endpoints
    # have been removed as they duplicate functionality already available in pdf_modules.
    # Use the -upload variants below for direct file uploads, or use pdf_modules directly.
    
    # ==================== FILE UPLOAD ENDPOINTS ====================
    # These endpoints allow users to upload files directly for conversion
    
    @app.route('/enhanced/ipynb-to-pdf-upload', methods=['POST'])
    @login_required
    @with_error_handling("ipynb_to_pdf_upload_conversion")
    def ipynb_to_pdf_upload():
        """
        Convert uploaded Jupyter notebook to PDF.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        
        try:
            # Handle file upload
            success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                app,
                allowed_extensions={'ipynb'},
                max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
            )
            
            if not success:
                return get_upload_error_response(error_msg)
            
            # Validate uploaded file
            is_valid, validation_error = validate_file_exists(temp_filepath)
            if not is_valid:
                cleanup_temp_file(temp_filepath)
                return get_upload_error_response(validation_error)
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"notebook_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Perform conversion
            result = pdf_converter.ipynb_to_pdf(temp_filepath, output_path)
            logger.info(f"IPYNB→PDF upload conversion successful: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=orig_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='ipynb_to_pdf',
                    storage_type='blob' if file_blob else 'disk'
                )
                
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logger.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"Jupyter notebook '{orig_filename}' converted to PDF successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename
                }
            }), 200
        
        except ValidationError:
            cleanup_temp_file(temp_filepath)
            raise
        except Exception as e:
            cleanup_temp_file(temp_filepath)
            logger.error(f"IPYNB→PDF upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Conversion failed: {str(e)}",
                operation="ipynb_to_pdf_upload"
            ) from e
    
    @app.route('/enhanced/ipynb-to-docx-upload', methods=['POST'])
    @login_required
    @with_error_handling("ipynb_to_docx_upload_conversion")
    def ipynb_to_docx_upload():
        """
        Convert uploaded Jupyter notebook to DOCX.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        
        try:
            # Handle file upload
            success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                app,
                allowed_extensions={'ipynb'},
                max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
            )
            
            if not success:
                return get_upload_error_response(error_msg)
            
            # Validate uploaded file
            is_valid, validation_error = validate_file_exists(temp_filepath)
            if not is_valid:
                cleanup_temp_file(temp_filepath)
                return get_upload_error_response(validation_error)
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"notebook_{uuid.uuid4().hex[:8]}.docx"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Perform conversion
            result = pdf_converter.ipynb_to_docx(temp_filepath, output_path)
            logger.info(f"IPYNB→DOCX upload conversion successful: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=orig_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='ipynb_to_docx',
                    storage_type='blob' if file_blob else 'disk'
                )
                
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logger.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"Jupyter notebook '{orig_filename}' converted to DOCX successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename
                }
            }), 200
        
        except ValidationError:
            cleanup_temp_file(temp_filepath)
            raise
        except Exception as e:
            cleanup_temp_file(temp_filepath)
            logger.error(f"IPYNB→DOCX upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Conversion failed: {str(e)}",
                operation="ipynb_to_docx_upload"
            ) from e
    
    @app.route('/enhanced/py-to-ipynb-upload', methods=['POST'])
    @login_required
    @with_error_handling("py_to_ipynb_upload_conversion")
    def py_to_ipynb_upload():
        """
        Convert uploaded Python script to Jupyter notebook.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        
        try:
            # Handle file upload
            success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                app,
                allowed_extensions={'py'},
                max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
            )
            
            if not success:
                return get_upload_error_response(error_msg)
            
            # Validate uploaded file
            is_valid, validation_error = validate_file_exists(temp_filepath)
            if not is_valid:
                cleanup_temp_file(temp_filepath)
                return get_upload_error_response(validation_error)
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"script_{uuid.uuid4().hex[:8]}.ipynb"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Perform conversion
            result = pdf_converter.py_to_ipynb(temp_filepath, output_path)
            logger.info(f"PY→IPYNB upload conversion successful: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=orig_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='py_to_ipynb',
                    storage_type='blob' if file_blob else 'disk'
                )
                
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logger.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"Python script '{orig_filename}' converted to Jupyter notebook successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename
                }
            }), 200
        
        except ValidationError:
            cleanup_temp_file(temp_filepath)
            raise
        except Exception as e:
            cleanup_temp_file(temp_filepath)
            logger.error(f"PY→IPYNB upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Conversion failed: {str(e)}",
                operation="py_to_ipynb_upload"
            ) from e