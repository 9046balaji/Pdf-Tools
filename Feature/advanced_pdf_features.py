"""
Advanced PDF Features
This module contains all the advanced PDF processing functionality
"""

def register_advanced_pdf_features(app):
    """Register all advanced PDF features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request
    from flask_login import login_required, current_user
    import os
    import uuid
    import logging
    from datetime import datetime, timezone
    
    # Import error handling
    from .error_handling import ValidationError, ProcessingError, NotFoundError
    from .error_middleware import with_error_handling
    
    # Import models
    from database.models import FileRecord
    from app import db
    
    # Import PDF modules for core functionality
    from pdf_modules.pdf_security import PDFSecurityMixin
    from pdf_modules.pdf_edit import PDFEditMixin

    # Initialize PDF processors
    pdf_security = PDFSecurityMixin()
    pdf_pages = PDFEditMixin()  # Contains all page operations (merge, split, extract, etc.)
    
    # NOTE: Original /enhanced/protect, /enhanced/watermark, /enhanced/page-numbers endpoints
    # have been removed as they duplicate functionality already available in pdf_modules.
    # Use the -upload variants below for direct file uploads, or use pdf_modules directly.
    
    # ==================== HELPER FUNCTIONS ====================
    
    def get_file_path_from_database(file_id, source_table='auto'):
        """
        Retrieve file path from database by ID
        Supports both uploaded and processed files
        """
        import tempfile
        from database.models import FileRecord, ProcessedFile
        
        try:
            file_record = None
            
            # Try to get from specified or both tables
            if source_table in ['auto', 'uploads_file']:
                file_record = FileRecord.query.filter_by(
                    id=file_id, 
                    user_id=current_user.id
                ).first()
            
            if not file_record and source_table in ['auto', 'processed_files']:
                file_record = ProcessedFile.query.filter_by(
                    id=file_id,
                    user_id=current_user.id
                ).first()
            
            if not file_record:
                return None, None, f"File not found: {file_id}"
            
            # Get file path
            file_path = None
            
            # Try blob storage first
            if file_record.storage_type == 'blob' and file_record.file_blob:
                # Write blob to temporary file
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                temp_file.write(file_record.file_blob)
                temp_file.close()
                file_path = temp_file.name
            # Fall back to disk storage
            elif file_record.storage_path:
                # CRITICAL: Convert to absolute path to prevent relative path issues
                abs_path = os.path.abspath(file_record.storage_path)
                if os.path.exists(abs_path):
                    file_path = abs_path
                elif os.path.exists(file_record.storage_path):
                    # Fallback to stored path if absolute path doesn't exist
                    file_path = file_record.storage_path
                else:
                    return None, None, f"File not found at stored path: {file_record.storage_path}"
            else:
                return None, None, f"File not accessible in storage: {file_id}"
            
            return file_path, file_record, None
        
        except Exception as e:
            logging.error(f"Error retrieving file from database: {e}", exc_info=True)
            return None, None, f"Database error: {str(e)}"
    
    # ==================== FILE UPLOAD ENDPOINTS ====================
    # These endpoints allow users to upload files directly from the advanced feature interface
    
    @app.route('/enhanced/protect-upload', methods=['POST'])
    @login_required
    @with_error_handling("protect_pdf_upload")
    def protect_upload():
        """
        Protect a PDF file with a password.
        Supports both direct upload and database file selection via file_id.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Determine source: uploaded file or database file
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                # Source: Database file
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
                logging.info(f"Using database file: {file_id} ({orig_filename})")
            else:
                # Source: New upload
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, 
                    allowed_extensions={'pdf'},
                    max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
                )
                
                if not success:
                    return get_upload_error_response(error_msg)
                
                is_valid, validation_error = validate_file_exists(temp_filepath)
                if not is_valid:
                    return get_upload_error_response(validation_error)
                
                input_filepath = temp_filepath
                logging.info(f"Using uploaded file: {orig_filename}")
            
            # Get password
            password = request.form.get('password')
            if not password:
                if temp_filepath:
                    cleanup_temp_file(temp_filepath)
                if temp_db_file and os.path.exists(temp_db_file):
                    try: os.remove(temp_db_file)
                    except: pass
                return jsonify({'error': 'Password is required'}), 400
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"protected_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Call pdf_security module (no duplication of logic)
            result = pdf_security.protect_pdf(input_filepath, output_path, user_password=password)
            logging.info(f"PDF protection successful: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    original_filename=orig_filename,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='protect',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'source': 'database' if file_id else 'upload', 'password': '***'}
                )
                
                db.session.add(processed_file)
                db.session.commit()
                logging.info(f"Processed file saved: {orig_filename}")
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"File '{orig_filename}' protected successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename
                }
            }), 200
        
        except ValidationError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except ProcessingError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except Exception as e:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Protect upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"PDF protection failed: {str(e)}",
                operation="protect_pdf_upload"
            ) from e
    
    @app.route('/enhanced/watermark-upload', methods=['POST'])
    @login_required
    @with_error_handling("watermark_pdf_upload")
    def watermark_upload():
        """
        Add watermark to a PDF file.
        Supports both direct upload and database file selection via file_id.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Determine source: uploaded file or database file
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                # Source: Database file
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
                logging.info(f"Using database file: {file_id} ({orig_filename})")
            else:
                # Source: New upload
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, 
                    allowed_extensions={'pdf'},
                    max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
                )
                
                if not success:
                    return get_upload_error_response(error_msg)
                
                is_valid, validation_error = validate_file_exists(temp_filepath)
                if not is_valid:
                    return get_upload_error_response(validation_error)
                
                input_filepath = temp_filepath
                logging.info(f"Using uploaded file: {orig_filename}")
            
            # Get watermark text
            watermark_text = request.form.get('watermark_text', 'WATERMARK')
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"watermarked_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Call pdf_security module (no duplication of logic)
            result = pdf_security.watermark_pdf(input_filepath, output_path, watermark_text=watermark_text)
            logging.info(f"PDF watermarking successful: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    original_filename=orig_filename,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='watermark',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'watermark_text': watermark_text, 'source': 'database' if file_id else 'upload'}
                )
                
                db.session.add(processed_file)
                db.session.commit()
                logging.info(f"Processed file saved: {orig_filename}")
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"File '{orig_filename}' watermarked successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename,
                    "watermark": watermark_text
                }
            }), 200
        
        except ValidationError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except ProcessingError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except Exception as e:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Watermark upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"PDF watermarking failed: {str(e)}",
                operation="watermark_pdf_upload"
            ) from e
    
    @app.route('/enhanced/page-numbers-upload', methods=['POST'])
    @login_required
    @with_error_handling("add_page_numbers_upload")
    def page_numbers_upload():
        """
        Add page numbers to a PDF file.
        Supports both direct upload and database file selection via file_id.
        """
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, validate_file_exists, get_upload_error_response, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Determine source: uploaded file or database file
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                # Source: Database file
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
                logging.info(f"Using database file: {file_id} ({orig_filename})")
            else:
                # Source: New upload
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, 
                    allowed_extensions={'pdf'},
                    max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
                )
                
                if not success:
                    return get_upload_error_response(error_msg)
                
                is_valid, validation_error = validate_file_exists(temp_filepath)
                if not is_valid:
                    return get_upload_error_response(validation_error)
                
                input_filepath = temp_filepath
                logging.info(f"Using uploaded file: {orig_filename}")
            
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"page_numbers_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Call pdf_security module (no duplication of logic)
            result = pdf_security.add_page_numbers(input_filepath, output_path)
            logging.info(f"Page numbers added successfully: {orig_filename}")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    original_filename=orig_filename,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='page_numbers',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'source': 'database' if file_id else 'upload'}
                )
                
                db.session.add(processed_file)
                db.session.commit()
                logging.info(f"Processed file saved: {orig_filename}")
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"Page numbers added to '{orig_filename}' successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename
                }
            }), 200
        
        except ValidationError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except ProcessingError:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except Exception as e:
            if temp_filepath:
                cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Page numbers upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Adding page numbers failed: {str(e)}",
                operation="add_page_numbers_upload"
            ) from e