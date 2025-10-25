"""
File Management Features
This module contains all the file upload, download, and listing functionality
"""

def register_file_management_features(app):
    """Register all file management features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request, send_file
    from functools import wraps
    from flask_login import login_required, current_user
    from werkzeug.utils import secure_filename
    from sqlalchemy.exc import IntegrityError
    import os
    import logging
    import uuid
    import time
    from datetime import datetime, timezone
    
    # NEW: Register global error handlers to ensure all errors return JSON (fixes parsing issues)
    def register_error_handlers(app):
        @app.errorhandler(404)
        def handle_404(e):
            return jsonify({
                'error': 'Resource not found',
                'error_code': 'NOT_FOUND'
            }), 404

        @app.errorhandler(500)
        def handle_500(e):
            logging.error(f"Internal server error: {e}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'error_code': 'INTERNAL_ERROR'
            }), 500

        @app.errorhandler(Exception)
        def handle_exception(e):
            logging.error(f"Unhandled exception: {type(e).__name__}: {e}", exc_info=True)
            return jsonify({
                'error': 'An unexpected error occurred',
                'error_code': 'UNEXPECTED_ERROR'
            }), 500

    register_error_handlers(app)
    
    # Import database models inside functions to avoid circular imports
    # from app import db, FileRecord
    
    def ensure_json_response(f):
        """Decorator to ensure all responses are JSON with proper content-type"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                response = f(*args, **kwargs)
                # If it's already a tuple (response, status_code), handle it
                if isinstance(response, tuple):
                    resp, status_code = response[0], response[1] if len(response) > 1 else 200
                    if hasattr(resp, 'headers'):
                        resp.headers['Content-Type'] = 'application/json'
                    return response
                # If it's a response object, add content-type
                elif hasattr(response, 'headers'):
                    response.headers['Content-Type'] = 'application/json'
                return response
            except Exception as e:
                logging.error(f"Unhandled error in {f.__name__}: {e}", exc_info=True)
                response = jsonify({
                    'error': 'Internal server error',
                    'details': str(e) if app.debug else 'An unexpected error occurred',
                    'error_code': 'INTERNAL_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 500
        return decorated_function
    
    def allowed_file(filename):
        """Check if a file has an allowed extension"""
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config.get('ALLOWED_EXTENSIONS', {'pdf'})
    
    @app.route('/upload', methods=['POST'])
    @ensure_json_response
    @login_required
    def upload_file():
        """Handle file upload with strong error handling"""
        # Import database models inside the function to avoid circular imports
        try:
            from app import db
            from database.models import FileRecord
            
            # Import utilities using absolute imports
            from common.file_validation import comprehensive_file_validation, DEFAULT_MAX_FILE_SIZE
            from common.exceptions import FileValidationError, PDFOperationError
        except ImportError as e:
            logging.error(f"Import error in upload_file: {e}", exc_info=True)
            response = jsonify({
                'error': 'Internal server error',
                'details': 'Failed to initialize upload handler',
                'error_code': 'INIT_ERROR'
            })
            response.headers['Content-Type'] = 'application/json'
            return response, 500
        
        try:
            # Step 1: Check if request has file part
            if 'file' not in request.files:
                logging.warning(f"Upload attempt without file part from user {current_user.id}")
                response = jsonify({
                    'error': 'No file part in request',
                    'details': 'Request must include a "file" field',
                    'error_code': 'NO_FILE_PART'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 400
            
            file = request.files['file']
            
            # Step 2: Validate filename exists
            if not file.filename or file.filename == '':
                logging.warning(f"Upload attempt with empty filename from user {current_user.id}")
                response = jsonify({
                    'error': 'No file selected',
                    'details': 'Please select a file to upload',
                    'error_code': 'NO_FILENAME'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 400
            
            original_filename = file.filename
            logging.info(f"Processing upload: {original_filename} from user {current_user.id}")
            
            # Step 2b: Check file size first (before detailed validation)
            file.seek(0, 2)
            file_size = file.tell()
            file.seek(0)
            
            # Step 2c: Check for duplicate files (same name and size)
            try:
                from common.upload_handler import check_duplicate_file
                is_duplicate, existing_file = check_duplicate_file(original_filename, file_size)
                if is_duplicate:
                    logging.warning(f"Upload attempt for duplicate file: {original_filename} ({file_size} bytes) from user {current_user.id}")
                    response = jsonify({
                        'error': 'File already exists',
                        'details': f'A file with the same name "{original_filename}" and size ({file_size} bytes) already exists in your account. File was not uploaded.',
                        'error_code': 'DUPLICATE_FILE',
                        'existing_file_id': existing_file.id,
                        'existing_file': {
                            'id': existing_file.id,
                            'filename': existing_file.filename,
                            'upload_date': existing_file.upload_date.isoformat() if existing_file.upload_date else None
                        }
                    })
                    response.headers['Content-Type'] = 'application/json'
                    return response, 409  # Conflict
            except Exception as e:
                logging.error(f"Error checking for duplicate files: {e}", exc_info=True)
                # Continue with upload if duplicate check fails
            
            # Step 3: Validate file extension
            try:
                if not allowed_file(original_filename):
                    allowed_types = ', '.join(sorted(app.config.get('ALLOWED_EXTENSIONS', {'pdf'})))
                    raise FileValidationError(
                        f"File type not allowed",
                        filename=original_filename,
                        file_type=original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'unknown',
                        reason="unsupported_extension",
                        context={"allowed_types": allowed_types}
                    )
            except FileValidationError as e:
                logging.warning(f"File validation error: {e.message}")
                response = jsonify(e.to_dict())
                response.headers['Content-Type'] = 'application/json'
                return response, 400
            
            # Step 4: Save file to temporary location with error handling
            try:
                upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads/')
                # CRITICAL: Convert to absolute path to prevent relative path issues
                upload_folder = os.path.abspath(upload_folder)
                os.makedirs(upload_folder, exist_ok=True)
                
                # Use the original filename as provided by user (sanitized)
                unique_filename = secure_filename(original_filename)
                filepath = os.path.join(upload_folder, unique_filename)
                
                # Note: We don't rename if file exists on disk, since duplicates are prevented at DB level
                # If a file exists on disk, it means it's a previous upload of the same file that
                # wasn't cleaned up. We'll save with a temp name then move/rename after DB commit.
                if os.path.exists(filepath):
                    # Generate a truly unique temporary name
                    import uuid
                    name, ext = os.path.splitext(unique_filename)
                    unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
                    filepath = os.path.join(upload_folder, unique_filename)
                    logging.info(f"File exists on disk, using alternate filename: {unique_filename}")
                
                logging.debug(f"Saving file to: {filepath} (original: {original_filename})")
                file.save(filepath)
                
            except OSError as e:
                logging.error(f"Disk write error during file upload: {e}", exc_info=True)
                # Cleanup partial file if it exists
                try:
                    if os.path.exists(filepath):
                        os.remove(filepath)
                except:
                    pass
                response = jsonify({
                    'error': 'Failed to save file to disk',
                    'details': 'Server storage error - please try again later',
                    'error_code': 'DISK_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 507  # Insufficient Storage
            except Exception as e:
                logging.error(f"Unexpected error saving file: {e}", exc_info=True)
                try:
                    if os.path.exists(filepath):
                        os.remove(filepath)
                except:
                    pass
                response = jsonify({
                    'error': 'Failed to process file upload',
                    'details': str(e) if app.debug else 'An error occurred during file upload',
                    'error_code': 'UPLOAD_PROCESS_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 500
            
            # Step 5: Validate saved file
            try:
                file_info = comprehensive_file_validation(
                    filepath,
                    original_filename,
                    max_size=app.config.get('MAX_CONTENT_LENGTH', DEFAULT_MAX_FILE_SIZE),
                    allowed_extensions=app.config.get('ALLOWED_EXTENSIONS'),
                    require_readable=True
                )
                logging.info(f"File validation passed: {file_info}")
            except FileValidationError as e:
                logging.warning(f"Saved file failed validation: {e.message}")
                # Cleanup invalid file
                try:
                    os.remove(filepath)
                    logging.debug(f"Cleaned up invalid file: {filepath}")
                except:
                    pass
                response = jsonify(e.to_dict())
                response.headers['Content-Type'] = 'application/json'
                return response, 400
            except Exception as e:
                logging.error(f"File validation error: {e}", exc_info=True)
                try:
                    os.remove(filepath)
                except:
                    pass
                response = jsonify({
                    'error': 'Failed to validate uploaded file',
                    'details': str(e) if app.debug else 'File validation failed',
                    'error_code': 'VALIDATION_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 422
            
            # Step 6: Read file binary for blob storage (if enabled)
            file_binary = None
            storage_type = 'disk'
            storage_path = filepath  # Initialize path for all cases
            
            if app.config.get('BLOB_STORAGE_ENABLED', False):
                try:
                    # Read the file binary
                    with open(filepath, 'rb') as f:
                        file_binary = f.read()
                    
                    # Check if file is within blob storage size limit
                    blob_max_size = app.config.get('BLOB_STORAGE_MAX_SIZE', 100 * 1024 * 1024)
                    
                    # SAFETY CHECK: Ensure MySQL can handle this packet size
                    # MySQL default max_allowed_packet is only 4-16MB
                    # To use blob storage, MySQL max_allowed_packet must be >= file_size + 1MB (for headers)
                    # If file is > 100MB, it's definitely too large for most MySQL setups
                    if len(file_binary) <= blob_max_size and len(file_binary) < (100 * 1024 * 1024):
                        storage_type = 'blob'
                        logging.info(f"File will be stored in database blob: {len(file_binary)} bytes")
                        # Note: Do NOT delete disk file yet - only delete after successful DB commit (Step 8)
                    else:
                        logging.warning(f"File exceeds blob storage max size ({len(file_binary)} > {blob_max_size}), using disk storage")
                        file_binary = None
                        storage_type = 'disk'
                except Exception as e:
                    logging.warning(f"Failed to read file for blob storage: {e}, using disk storage")
                    file_binary = None
                    storage_type = 'disk'
            
            # Step 7: Create database record with error handling
            try:
                file_record = FileRecord(
                    filename=unique_filename,
                    original_filename=original_filename,
                    file_size=file_info['file_size'],
                    file_type=file_info['file_type'],
                    user_id=current_user.id,
                    storage_path=storage_path,
                    storage_type=storage_type,
                    file_blob=file_binary,  # Store binary if blob storage is enabled
                    # UPDATED: Use dynamic MIME type from validation
                    mime_type=file_info.get('mime_type', 'application/pdf')
                )
                
                db.session.add(file_record)
                db.session.flush()  # Validate DB state before commit
                db.session.commit()
                
                logging.info(f"File record created: ID={file_record.id}, size={file_info['file_size']} bytes")
                
                # Step 7b: Clean up temporary disk file ONLY AFTER successful DB commit for blob storage
                if storage_type == 'blob' and os.path.exists(filepath):
                    try:
                        os.remove(filepath)
                        logging.info(f"Cleaned up temporary disk file for blob storage: {filepath}")
                    except OSError as e:
                        logging.warning(f"Could not remove temporary disk file {filepath}: {e}")
                        # Continue anyway - blob is safely in DB, disk file is just extra
                
            except IntegrityError as e:
                db.session.rollback()
                logging.error(f"Database integrity error: {e}")
                try:
                    if os.path.exists(filepath):
                        os.remove(filepath)
                except:
                    pass
                response = jsonify({
                    'error': 'Failed to save file metadata',
                    'details': 'Database error occurred',
                    'error_code': 'DB_INTEGRITY_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 409  # Conflict
            except Exception as e:
                db.session.rollback()
                logging.error(f"Database error during file upload: {e}", exc_info=True)
                try:
                    if os.path.exists(filepath):
                        os.remove(filepath)
                except:
                    pass
                response = jsonify({
                    'error': 'Failed to save file metadata',
                    'details': str(e) if app.debug else 'Database error occurred',
                    'error_code': 'DB_ERROR'
                })
                response.headers['Content-Type'] = 'application/json'
                return response, 500
            
            # Step 8: Return success response (renumbered for clarity)
            logging.info(f"File upload successful: {original_filename} -> {unique_filename}")
            response = jsonify({
                'success': True,
                'message': 'File uploaded successfully',
                'file': {
                    'id': file_record.id,
                    'filename': file_record.filename,
                    'original_filename': file_record.original_filename,
                    'file_size': file_record.file_size,
                    'file_type': file_record.file_type,
                    'upload_date': file_record.upload_date.isoformat() if file_record.upload_date else None
                }
            })
            response.headers['Content-Type'] = 'application/json'
            return response, 201
                
        except Exception as e:
            logging.error(f"Unhandled error in file upload: {e}", exc_info=True)
            try:
                db.session.rollback()
            except:
                pass
            response = jsonify({
                'error': 'File upload failed',
                'details': str(e) if app.debug else 'An unexpected error occurred',
                'error_code': 'UPLOAD_FAILED'
            })
            response.headers['Content-Type'] = 'application/json'
            return response, 500
    
    @app.route('/files')
    @ensure_json_response
    @login_required
    def list_files():
        """List all files for the current user - both uploaded and processed"""
        # Import database models inside the function to avoid circular imports
        from database.models import FileRecord, ProcessedFile, FileConversionRecord
        
        try:
            # Get uploaded files (from uploads_file table)
            uploaded_files = FileRecord.query.filter_by(user_id=current_user.id).order_by(
                FileRecord.upload_date.desc()
            ).all()
            
            # Get processed files (from processed_files table)
            processed_files = ProcessedFile.query.filter_by(user_id=current_user.id).order_by(
                ProcessedFile.processing_date.desc()
            ).all()
            
            file_list = []
            
            # Add uploaded files
            for file in uploaded_files:
                file_list.append({
                    'id': file.id,
                    'filename': file.filename,
                    'original_filename': file.original_filename,
                    'file_size': file.file_size,
                    'file_type': file.file_type,
                    'upload_date': file.upload_date.isoformat() if file.upload_date else None,
                    'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                    'access_count': file.access_count,
                    'storage_type': file.storage_type,
                    'status': 'uploaded',
                    'source_table': 'uploads_file'
                })
            
            # Add processed files
            for file in processed_files:
                file_list.append({
                    'id': file.id,
                    'filename': file.filename,
                    'original_filename': file.original_filename,
                    'file_size': file.file_size,
                    'file_type': file.file_type,
                    'processing_type': file.processing_type,
                    'processing_date': file.processing_date.isoformat() if file.processing_date else None,
                    'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                    'access_count': file.access_count,
                    'storage_type': file.storage_type,
                    'status': 'processed',
                    'source_table': 'processed_files',
                    'original_upload_id': file.original_upload_id
                })
            
            return jsonify({
                'success': True,
                'files': file_list
            })
            
        except Exception as e:
            logging.error(f"File listing error: {e}")
            return jsonify({'error': 'Failed to retrieve files', 'error_code': 'LIST_ERROR'}), 500
    
    @app.route('/download')
    @login_required
    def download_file():
        """Download a file by its ID from either uploads or processed tables"""
        # Import database models inside the function to avoid circular imports
        from app import db
        from database.models import FileRecord, ProcessedFile
        from io import BytesIO
        
        try:
            file_id = request.args.get('id')
            source = request.args.get('source', 'auto')  # 'auto', 'uploads_file', or 'processed_files'
            
            if not file_id:
                return jsonify({'error': 'File ID is required', 'error_code': 'NO_ID'}), 400
            
            file_record = None
            source_table = None
            
            # Try to get file from appropriate table
            if source == 'auto':
                # First try uploaded files (uploads_file)
                file_record = FileRecord.query.filter_by(id=file_id, user_id=current_user.id).first()
                if file_record:
                    source_table = 'uploads_file'
                else:
                    # Then try processed files
                    file_record = ProcessedFile.query.filter_by(id=file_id, user_id=current_user.id).first()
                    if file_record:
                        source_table = 'processed_files'
            elif source == 'uploads_file':
                file_record = FileRecord.query.filter_by(id=file_id, user_id=current_user.id).first()
                source_table = 'uploads_file'
            elif source == 'processed_files':
                file_record = ProcessedFile.query.filter_by(id=file_id, user_id=current_user.id).first()
                source_table = 'processed_files'
            
            if not file_record:
                return jsonify({'error': 'File not found', 'error_code': 'FILE_NOT_FOUND'}), 404
            
            # Update access count and last accessed time
            file_record.access_count = file_record.access_count + 1 if file_record.access_count else 1
            file_record.last_accessed = datetime.now(timezone.utc)
            db.session.commit()
            
            logging.info(f"File download: ID={file_id}, source={source_table}, user={current_user.id}")
            
            # SECURITY: Validate storage path to prevent path traversal attacks
            if file_record.storage_path:
                # Check for path traversal attempts
                if '..' in file_record.storage_path or file_record.storage_path.startswith('/') or file_record.storage_path.startswith('\\'):
                    logging.warning(f"Attempted path traversal attack on file {file_id}: {file_record.storage_path}")
                    return jsonify({'error': 'Invalid file path', 'error_code': 'INVALID_PATH'}), 403
                
                # Ensure path is within expected storage directories
                upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
                processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
                real_storage_path = os.path.realpath(file_record.storage_path)
                
                # Verify path is within allowed directories
                is_valid = False
                try:
                    if os.path.realpath(upload_folder) in real_storage_path or os.path.realpath(processed_folder) in real_storage_path:
                        is_valid = True
                except:
                    pass
                
                if not is_valid:
                    logging.warning(f"File path outside storage directories: {real_storage_path}")
                    return jsonify({'error': 'File access denied', 'error_code': 'ACCESS_DENIED'}), 403
            
            # UPDATED: Enhanced fallback logic for blob/disk (handles failed cleanup cases)
            if file_record.storage_type == 'blob' and file_record.file_blob:
                # Serve from blob storage (database)
                logging.info(f"Serving file {file_id} from blob storage (database)")
                return send_file(
                    BytesIO(file_record.file_blob),
                    as_attachment=True,
                    download_name=file_record.original_filename,
                    mimetype=file_record.mime_type or 'application/pdf'
                )
            elif file_record.storage_path and os.path.exists(file_record.storage_path):
                # Fallback to disk storage
                logging.info(f"Serving file {file_id} from disk storage")
                return send_file(
                    file_record.storage_path,
                    as_attachment=True,
                    download_name=file_record.original_filename,
                    mimetype=file_record.mime_type or 'application/pdf'
                )
            else:
                # Neither blob nor disk available
                logging.warning(f"File {file_id} not available in storage (blob missing and disk not found)")
                return jsonify({'error': 'File not found in storage', 'error_code': 'STORAGE_NOT_FOUND'}), 404
            
        except Exception as e:
            logging.error(f"File download error: {e}")
            db.session.rollback()
            return jsonify({'error': 'Failed to download file', 'error_code': 'DOWNLOAD_ERROR'}), 500
    
    @app.route('/delete/<int:file_id>', methods=['DELETE'])
    @ensure_json_response
    @login_required
    def delete_file(file_id):
        """Delete a file by its ID from either uploads or processed tables"""
        # UPDATED: Import both models to handle multiple tables
        try:
            from app import db
            from database.models import FileRecord, ProcessedFile
            
            # Determine source table and record (similar to download)
            file_record = FileRecord.query.filter_by(id=file_id, user_id=current_user.id).first()
            source_table = 'uploads_file'
            if not file_record:
                file_record = ProcessedFile.query.filter_by(id=file_id, user_id=current_user.id).first()
                source_table = 'processed_files' if file_record else None
            
            if not file_record:
                return jsonify({'error': 'File not found', 'error_code': 'FILE_NOT_FOUND'}), 404
            
            # Store the file path for deletion
            file_path = file_record.storage_path
            
            # Delete the file record from database
            db.session.delete(file_record)
            db.session.commit()
            
            # UPDATED: Only delete from disk if path exists (handles blob cases where path may not exist)
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    logging.info(f"Deleted file from disk: {file_path} (source: {source_table})")
                except OSError as e:
                    logging.warning(f"Failed to delete file from disk {file_path}: {e}")
            
            return jsonify({
                'success': True,
                'message': 'File deleted successfully',
                'deleted_from': source_table
            })
            
        except Exception as e:
            logging.error(f"File deletion error: {e}")
            db.session.rollback()
            return jsonify({'error': 'Failed to delete file', 'error_code': 'DELETE_ERROR'}), 500
    
    @app.route('/api/files/<feature_name>', methods=['GET'])
    @ensure_json_response
    @login_required
    def get_files_by_feature(feature_name):
        """
        Get files for a specific feature/processing type
        Example: /api/files/compress, /api/files/merge, /api/files/split
        """
        from database.models import ProcessedFile, FileRecord
        
        try:
            limit = request.args.get('limit', default=10, type=int)
            offset = request.args.get('offset', default=0, type=int)
            
            # Validate limit and offset
            if limit > 100:
                limit = 100
            if limit < 1:
                limit = 10
            if offset < 0:
                offset = 0
            
            files = []
            total = 0
            
            # If feature_name is a valid processing type, fetch from processed_files
            if feature_name and feature_name not in ['all', 'uploaded', 'processed']:
                # Get processed files for this feature
                processed_files = ProcessedFile.query.filter_by(
                    user_id=current_user.id,
                    processing_type=feature_name
                ).order_by(
                    ProcessedFile.processing_date.desc()
                ).limit(limit).offset(offset).all()
                
                total = ProcessedFile.query.filter_by(
                    user_id=current_user.id,
                    processing_type=feature_name
                ).count()
                
                for file in processed_files:
                    files.append({
                        'id': file.id,
                        'filename': file.filename,
                        'original_filename': file.original_filename,
                        'file_size': file.file_size,
                        'file_type': file.file_type,
                        'processing_type': file.processing_type,
                        'processing_date': file.processing_date.isoformat() if file.processing_date else None,
                        'created_at': file.processing_date.isoformat() if file.processing_date else None,
                        'upload_date': file.processing_date.isoformat() if file.processing_date else None,
                        'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                        'access_count': file.access_count,
                        'storage_type': file.storage_type,
                        'status': 'processed',
                        'source_table': 'processed_files'
                    })
            elif feature_name == 'uploaded':
                # Get only uploaded files (from uploads_file table)
                uploaded_files = FileRecord.query.filter_by(
                    user_id=current_user.id
                ).order_by(
                    FileRecord.upload_date.desc()
                ).limit(limit).offset(offset).all()
                
                total = FileRecord.query.filter_by(
                    user_id=current_user.id
                ).count()
                
                for file in uploaded_files:
                    files.append({
                        'id': file.id,
                        'filename': file.filename,
                        'original_filename': file.original_filename,
                        'file_size': file.file_size,
                        'file_type': file.file_type,
                        'upload_date': file.upload_date.isoformat() if file.upload_date else None,
                        'created_at': file.upload_date.isoformat() if file.upload_date else None,
                        'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                        'access_count': file.access_count,
                        'storage_type': file.storage_type,
                        'status': 'uploaded',
                        'source_table': 'uploads_file'
                    })
            elif feature_name == 'processed':
                # Get only processed files
                processed_files = ProcessedFile.query.filter_by(
                    user_id=current_user.id
                ).order_by(
                    ProcessedFile.processing_date.desc()
                ).limit(limit).offset(offset).all()
                
                total = ProcessedFile.query.filter_by(
                    user_id=current_user.id
                ).count()
                
                for file in processed_files:
                    files.append({
                        'id': file.id,
                        'filename': file.filename,
                        'original_filename': file.original_filename,
                        'file_size': file.file_size,
                        'file_type': file.file_type,
                        'processing_type': file.processing_type,
                        'processing_date': file.processing_date.isoformat() if file.processing_date else None,
                        'created_at': file.processing_date.isoformat() if file.processing_date else None,
                        'upload_date': file.processing_date.isoformat() if file.processing_date else None,
                        'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                        'access_count': file.access_count,
                        'storage_type': file.storage_type,
                        'status': 'processed',
                        'source_table': 'processed_files'
                    })
            else:
                # Default: get all files
                uploaded_files = FileRecord.query.filter_by(
                    user_id=current_user.id
                ).order_by(FileRecord.upload_date.desc()).all()
                
                processed_files = ProcessedFile.query.filter_by(
                    user_id=current_user.id
                ).order_by(ProcessedFile.processing_date.desc()).all()
                
                all_files = []
                
                for file in uploaded_files:
                    all_files.append({
                        'date': file.upload_date or datetime.now(timezone.utc),
                        'data': {
                            'id': file.id,
                            'filename': file.filename,
                            'original_filename': file.original_filename,
                            'file_size': file.file_size,
                            'file_type': file.file_type,
                            'upload_date': file.upload_date.isoformat() if file.upload_date else None,
                            'created_at': file.upload_date.isoformat() if file.upload_date else None,
                            'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                            'access_count': file.access_count,
                            'storage_type': file.storage_type,
                            'status': 'uploaded',
                            'source_table': 'uploads_file'
                        }
                    })
                
                for file in processed_files:
                    all_files.append({
                        'date': file.processing_date or datetime.now(timezone.utc),
                        'data': {
                            'id': file.id,
                            'filename': file.filename,
                            'original_filename': file.original_filename,
                            'file_size': file.file_size,
                            'file_type': file.file_type,
                            'processing_type': file.processing_type,
                            'processing_date': file.processing_date.isoformat() if file.processing_date else None,
                            'created_at': file.processing_date.isoformat() if file.processing_date else None,
                            'upload_date': file.processing_date.isoformat() if file.processing_date else None,
                            'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                            'access_count': file.access_count,
                            'storage_type': file.storage_type,
                            'status': 'processed',
                            'source_table': 'processed_files'
                        }
                    })
                
                # Sort by date (most recent first)
                all_files.sort(key=lambda x: x['date'], reverse=True)
                total = len(all_files)
                
                # Apply limit and offset
                all_files = all_files[offset:offset+limit]
                files = [f['data'] for f in all_files]
            
            return jsonify({
                'success': True,
                'files': files,
                'total': total,
                'limit': limit,
                'offset': offset,
                'count': len(files)
            })
        
        except Exception as e:
            logging.error(f"Get files by feature error ({feature_name}): {e}", exc_info=True)
            return jsonify({'error': 'Failed to retrieve files', 'error_code': 'GET_FILES_ERROR'}), 500
    
    @app.route('/api/database-files', methods=['GET'])
    @ensure_json_response
    @login_required
    def get_database_files():
        """
        Get files from the database that can be selected for processing.
        This includes both uploaded files and previously processed files.
        
        Query Parameters:
        - limit: max number of results (default: 50, max: 100)
        - offset: pagination offset (default: 0)
        - search: search query for filename (optional)
        - file_type: filter by file type (optional)
        - source: filter by source ('uploaded', 'processed', or 'both') (default: 'uploaded')
        
        Returns:
        {
            "success": true,
            "files": [...],
            "total": int,
            "limit": int,
            "offset": int,
            "count": int
        }
        """
        from database.models import FileRecord, ProcessedFile
        
        try:
            # Parse query parameters
            limit = request.args.get('limit', default=50, type=int)
            offset = request.args.get('offset', default=0, type=int)
            search = request.args.get('search', default='', type=str).strip()
            file_type = request.args.get('file_type', default='', type=str).strip()
            source = request.args.get('source', default='uploaded', type=str).strip().lower()
            
            # Validate and constrain parameters
            if limit > 100:
                limit = 100
            if limit < 1:
                limit = 10
            if offset < 0:
                offset = 0
            
            if source not in ['uploaded', 'processed', 'both']:
                source = 'uploaded'
            
            files = []
            total = 0
            
            # Count total files first (for pagination)
            total = 0
            
            # Fetch uploaded files with proper pagination
            if source in ['uploaded', 'both']:
                query = FileRecord.query.filter_by(user_id=current_user.id)
                
                # Apply search filter
                if search:
                    query = query.filter(
                        (FileRecord.filename.ilike(f'%{search}%')) |
                        (FileRecord.original_filename.ilike(f'%{search}%'))
                    )
                
                # Apply file type filter
                if file_type:
                    query = query.filter(FileRecord.file_type.ilike(f'%{file_type}%'))
                
                # Get count before pagination
                if source == 'uploaded':
                    total = query.count()
                
                # Apply ordering and pagination
                uploaded_files = query.order_by(
                    FileRecord.upload_date.desc()
                ).limit(limit).offset(offset).all()
                
                for file in uploaded_files:
                    files.append({
                        'id': file.id,
                        'filename': file.filename,
                        'original_filename': file.original_filename,
                        'file_size': file.file_size,
                        'file_type': file.file_type,
                        'upload_date': file.upload_date.isoformat() if file.upload_date else None,
                        'created_at': file.upload_date.isoformat() if file.upload_date else None,
                        'source': 'uploaded',
                        'source_table': 'uploads_file',
                        'status': 'uploaded',
                        'selectable': True
                    })
            
            # Fetch processed files with proper pagination
            if source in ['processed', 'both']:
                query = ProcessedFile.query.filter_by(user_id=current_user.id)
                
                # Apply search filter
                if search:
                    query = query.filter(
                        (ProcessedFile.filename.ilike(f'%{search}%')) |
                        (ProcessedFile.original_filename.ilike(f'%{search}%'))
                    )
                
                # Apply file type filter
                if file_type:
                    query = query.filter(ProcessedFile.file_type.ilike(f'%{file_type}%'))
                
                # Get count before pagination
                if source == 'processed':
                    total = query.count()
                elif source == 'both':
                    total += query.count()
                
                # Apply ordering and pagination
                processed_files = query.order_by(
                    ProcessedFile.processing_date.desc()
                ).limit(limit).offset(offset).all()
                
                for file in processed_files:
                    files.append({
                        'id': file.id,
                        'filename': file.filename,
                        'original_filename': file.original_filename,
                        'file_size': file.file_size,
                        'file_type': file.file_type,
                        'processing_type': file.processing_type,
                        'processing_date': file.processing_date.isoformat() if file.processing_date else None,
                        'created_at': file.processing_date.isoformat() if file.processing_date else None,
                        'source': 'processed',
                        'source_table': 'processed_files',
                        'status': 'processed',
                        'selectable': True
                    })
            
            # For 'both' mode, merge and sort
            if source == 'both':
                files.sort(key=lambda x: x.get('created_at', ''), reverse=True)
                paginated_files = files[offset:offset+limit]
            else:
                paginated_files = files
            
            return jsonify({
                'success': True,
                'files': paginated_files,
                'total': total,
                'limit': limit,
                'offset': offset,
                'count': len(paginated_files)
            })
        
        except Exception as e:
            logging.error(f"Database files retrieval error: {e}", exc_info=True)
            return jsonify({
                'error': 'Failed to retrieve database files',
                'error_code': 'DB_FILES_ERROR',
                'details': str(e) if app.debug else None
            }), 500
        
        