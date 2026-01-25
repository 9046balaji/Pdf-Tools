"""
Basic PDF Processing Features
This module contains all the core PDF processing functionality
Supports both direct file uploads and selection of files from the database
"""

def register_basic_pdf_processing_features(app):
    """Register all basic PDF processing features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request
    from flask_login import login_required, current_user
    import os
    import uuid
    import logging
    import sys
    from datetime import datetime, timezone
    
    # Ensure parent directory is in path for imports
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    
    # Import the PDF processor
    from pdf_processor import PDFProcessor, PDFValidationError, PDFOperationError
    
    # Import error handling
    from .error_handling import ValidationError, ProcessingError, NotFoundError
    from .error_middleware import with_error_handling
    
    # Import PDF modules for core functionality
    from pdf_modules.pdf_edit import PDFEditMixin
    from pdf_modules.pdf_transform import PDFTransformMixin
    
    # Initialize PDF processors with advanced implementations
    pdf_processor = PDFEditMixin()
    pdf_transformer = PDFTransformMixin()
    
    # ==================== HELPER FUNCTIONS ====================
    
    def get_file_path_from_database(file_id, source_table='auto'):
        """
        Retrieve file path from database by ID
        
        Args:
            file_id: The file ID to retrieve
            source_table: 'uploads_file', 'processed_files', or 'auto' to try both
            
        Returns:
            Tuple of (file_path, file_record, error_message)
        """
        from app import db
        from database.models import FileRecord, ProcessedFile
        import tempfile
        import os
        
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
            
            # ADDITIONAL CHECK: Ensure we have a valid file path
            if not file_path or file_path == 'None':
                return None, None, f"Invalid file path resolved for file ID: {file_id}"
            
            # Verify the file path is valid
            if not os.path.exists(file_path):
                return None, None, f"File path does not exist: {file_path}"
            
            return file_path, file_record, None
        
        except Exception as e:
            logging.error(f"Error retrieving file from database: {e}", exc_info=True)
            return None, None, f"Database error: {str(e)}"
    
    # ==================== FILE UPLOAD ENDPOINTS ====================
    # These endpoints support both upload and database file selection
    
    @app.route('/enhanced/compress-upload', methods=['POST'])
    @login_required
    @with_error_handling("compress_pdf_upload")
    def compress_upload():
        """
        Compress a PDF file.
        Supports both direct upload and database file selection via file_id.
        """
        from app import db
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
            
            compression_level = request.form.get('compression_level', 'medium')
            output_filename = f"compressed_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            
            # Call pdf_transform module (no duplication of logic)
            result = pdf_transformer.compress_pdf(input_filepath, output_path, compression_level=compression_level)
            logging.info(f"PDF compression successful: {orig_filename}")
            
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
                    processing_type='compress',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'compression_level': compression_level, 'source': 'database' if file_id else 'upload'}
                )
                
                db.session.add(processed_file)
                db.session.commit()
                logging.info(f"Processed file saved to database: {orig_filename}")
            except Exception as db_error:
                logging.warning(f"Failed to save processed file to database: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": f"File '{orig_filename}' compressed successfully.",
                "result": {
                    "filename": output_filename,
                    "original_name": orig_filename,
                    "size_bytes": file_size
                }
            }), 200
        
        except ValidationError:
            cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except ProcessingError:
            cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            raise
        except Exception as e:
            cleanup_temp_file(temp_filepath)
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Compress upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Compression failed: {str(e)}",
                operation="compress_pdf_upload"
            ) from e
    
    @app.route('/enhanced/merge-upload', methods=['POST'])
    @login_required
    @with_error_handling("merge_pdf_upload")
    def merge_upload():
        """
        Merge multiple PDF files from uploads and/or database.
        """
        from app import db
        from database.models import ProcessedFile
        from common.upload_handler import cleanup_temp_file
        from werkzeug.utils import secure_filename
        import json
        
        uploaded_files = []
        temp_filepaths = []
        temp_db_files = []
        
        try:
            # Get file IDs from database
            file_ids_str = request.form.get('file_ids', '[]')
            try:
                file_ids = json.loads(file_ids_str) if file_ids_str != '[]' else []
            except:
                file_ids = []
        
            # Handle newly uploaded files
            if 'files' in request.files:
                uploaded_file_list = request.files.getlist('files')
                
                for file_obj in uploaded_file_list:
                    if file_obj.filename == '':
                        continue
                    
                    upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
                    # Convert to absolute path
                    upload_folder = os.path.abspath(upload_folder)
                    os.makedirs(upload_folder, exist_ok=True)
                    
                    safe_filename = secure_filename(file_obj.filename)
                    temp_path = os.path.join(upload_folder, f"temp_{uuid.uuid4().hex}_{safe_filename}")
                    
                    file_obj.save(temp_path)
                    temp_filepaths.append(temp_path)
                    uploaded_files.append(temp_path)
                    
                    logging.info(f"Uploaded file saved temporarily: {temp_path}")
        
            # Add database files
            for file_id in file_ids:
                file_path, file_record, error_msg = get_file_path_from_database(file_id)
                if not file_path:
                    for temp_path in temp_filepaths + temp_db_files:
                        cleanup_temp_file(temp_path)
                    return jsonify({'error': f'Database file not found: {file_id}', 'details': error_msg}), 404
                
                # ADDITIONAL VALIDATION: Check if file_path is valid
                if not file_path or file_path == 'None':
                    for temp_path in temp_filepaths + temp_db_files:
                        cleanup_temp_file(temp_path)
                    return jsonify({'error': f'Invalid file path for database file: {file_id}'}), 400
                
                uploaded_files.append(file_path)
                if file_record.storage_type == 'blob':
                    temp_db_files.append(file_path)
            
                logging.info(f"Added database file: {file_id} -> {file_path}")
        
            # Must have at least 2 files to merge
            if len(uploaded_files) < 2:
                for temp_path in temp_filepaths + temp_db_files:
                    cleanup_temp_file(temp_path)
                return jsonify({'error': 'At least 2 files required to merge'}), 400
        
            # Ensure all paths are absolute and valid before processing
            validated_files = []
            for file_path in uploaded_files:
                abs_path = os.path.abspath(file_path)
                if not os.path.exists(abs_path):
                    for temp_path in temp_filepaths + temp_db_files:
                        cleanup_temp_file(temp_path)
                    return jsonify({'error': f'File not found: {abs_path}'}), 404
                validated_files.append(abs_path)
            
            uploaded_files = validated_files
        
            # Ensure output folder exists
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            output_filename = f"merged_{uuid.uuid4().hex[:8]}.pdf"
            # Convert to absolute path
            processed_folder = os.path.abspath(app.config['PROCESSED_FOLDER'])
            output_path = os.path.join(processed_folder, output_filename)
            
            # Validate all input files before merging
            try:
                pdf_processor.validate_input_files(uploaded_files)
            except Exception as ve:
                for temp_path in temp_filepaths + temp_db_files:
                    cleanup_temp_file(temp_path)
                logging.error(f"File validation failed: {ve}")
                return jsonify({'error': f'File validation failed: {str(ve)}'}), 400
            
            # Call pdf_edit module (no duplication of logic)
            result = pdf_processor.merge_pdfs(uploaded_files, output_path)
            logging.info(f"PDF merge successful: {len(uploaded_files)} files merged")
            
            # Save processed file to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='merge',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'num_files': len(uploaded_files), 'source_mix': 'uploaded+database' if file_ids else 'uploaded'}
                )
                
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            # Cleanup temp files
            for temp_path in temp_filepaths + temp_db_files:
                cleanup_temp_file(temp_path)
            
            return jsonify({
                "success": True,
                "message": f"Successfully merged {len(uploaded_files)} files.",
                "result": {
                    "filename": output_filename,
                    "num_files": len(uploaded_files)
                }
            }), 200
    
        except Exception as e:
            for temp_path in temp_filepaths + temp_db_files:
                cleanup_temp_file(temp_path)
            logging.error(f"Merge upload error: {e}", exc_info=True)
            raise ProcessingError(
                f"Merge failed: {str(e)}",
                operation="merge_pdf_upload"
            ) from e
    
    # ==================== ADDITIONAL PDF OPERATIONS ====================
    # These endpoints support single file operations with consistent naming
    
    @app.route('/enhanced/extract-upload', methods=['POST'])
    @login_required
    @with_error_handling("extract_text_upload")
    def extract_upload():
        """Extract text from a PDF file."""
        from app import db
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Determine source
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                # From database
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
            else:
                # From upload
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, 
                    allowed_extensions={'pdf'},
                    max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
                )
                if not success:
                    return jsonify({'error': error_msg}), 400
                input_filepath = temp_filepath
            
            # Extract text
            output_filename = f"extracted_{uuid.uuid4().hex[:8]}.txt"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            result = pdf_processor.extract_text(input_filepath, output_path, output_format='txt')
            logging.info(f"Text extraction successful: {orig_filename}")
            
            # Save to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='extract_text',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'source': 'database' if file_id else 'upload'}
                )
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": "Text extracted successfully",
                "result": {
                    "filename": output_filename,
                    "original_filename": orig_filename
                }
            }), 200
        
        except Exception as e:
            if temp_filepath:
                try: os.remove(temp_filepath)
                except: pass
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Extract text error: {e}", exc_info=True)
            raise ProcessingError(f"Text extraction failed: {str(e)}", operation="extract_text_upload") from e
    
    @app.route('/enhanced/split-upload', methods=['POST'])
    @login_required
    @with_error_handling("split_pdf_upload")
    def split_upload():
        """Split a PDF into individual pages."""
        from app import db
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Determine source
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
            else:
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, allowed_extensions={'pdf'}, max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024))
                if not success:
                    return jsonify({'error': error_msg}), 400
                input_filepath = temp_filepath
            
            # Split PDF
            output_dir = os.path.join(app.config['PROCESSED_FOLDER'], f"split_{uuid.uuid4().hex[:8]}")
            os.makedirs(output_dir, exist_ok=True)
            
            result = pdf_processor.split_pdf(input_filepath, output_dir)
            logging.info(f"PDF split successful: {orig_filename}")
            
            # Get split file count
            split_files = [f for f in os.listdir(output_dir) if f.endswith('.pdf')]
            
            return jsonify({
                "success": True,
                "message": f"PDF split into {len(split_files)} pages",
                "result": {
                    "original_filename": orig_filename,
                    "split_count": len(split_files),
                    "output_dir": output_dir
                }
            }), 200
        
        except Exception as e:
            if temp_filepath:
                try: os.remove(temp_filepath)
                except: pass
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Split PDF error: {e}", exc_info=True)
            raise ProcessingError(f"PDF split failed: {str(e)}", operation="split_pdf_upload") from e
    
    @app.route('/enhanced/rotate-upload', methods=['POST'])
    @login_required
    @with_error_handling("rotate_pdf_upload")
    def rotate_upload():
        """Rotate a PDF."""
        from app import db
        from database.models import ProcessedFile
        from common.upload_handler import handle_feature_file_upload, cleanup_temp_file
        
        temp_filepath = None
        temp_db_file = None
        
        try:
            # Get rotation angle
            rotation_angle = request.form.get('rotation_angle', '90')
            try:
                rotation_angle = int(rotation_angle)
                if rotation_angle not in [90, 180, 270]:
                    return jsonify({'error': 'Rotation angle must be 90, 180, or 270'}), 400
            except ValueError:
                return jsonify({'error': 'Invalid rotation angle'}), 400
            
            # Determine source
            file_id = request.form.get('file_id')
            input_filepath = None
            orig_filename = None
            
            if file_id:
                input_filepath, file_record, error_msg = get_file_path_from_database(file_id)
                if not input_filepath:
                    return jsonify({'error': error_msg or 'Failed to retrieve file'}), 404
                orig_filename = file_record.original_filename or file_record.filename
                temp_db_file = input_filepath if file_record.storage_type == 'blob' else None
            else:
                success, temp_filepath, error_msg, orig_filename = handle_feature_file_upload(
                    app, allowed_extensions={'pdf'}, max_file_size=app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024))
                if not success:
                    return jsonify({'error': error_msg}), 400
                input_filepath = temp_filepath
            
            # Rotate PDF
            output_filename = f"rotated_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
            os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
            
            result = pdf_transformer.rotate_pdf_sync(input_filepath, output_path, rotation_angle=rotation_angle)
            logging.info(f"PDF rotation successful: {orig_filename}")
            
            # Save to database
            try:
                file_size = os.path.getsize(output_path)
                file_blob = None
                with open(output_path, 'rb') as f:
                    file_blob = f.read()
                
                processed_file = ProcessedFile(
                    user_id=current_user.id,
                    filename=output_filename,
                    file_size=file_size,
                    file_blob=file_blob,
                    processing_type='rotate',
                    storage_type='blob' if file_blob else 'disk',
                    processing_details={'rotation_angle': rotation_angle}
                )
                db.session.add(processed_file)
                db.session.commit()
            except Exception as db_error:
                logging.warning(f"Failed to save processed file: {db_error}")
                db.session.rollback()
            
            return jsonify({
                "success": True,
                "message": "PDF rotated successfully",
                "result": {
                    "filename": output_filename,
                    "rotation_angle": rotation_angle
                }
            }), 200
        
        except Exception as e:
            if temp_filepath:
                try: os.remove(temp_filepath)
                except: pass
            if temp_db_file and os.path.exists(temp_db_file):
                try: os.remove(temp_db_file)
                except: pass
            logging.error(f"Rotate PDF error: {e}", exc_info=True)
            raise ProcessingError(f"PDF rotation failed: {str(e)}", operation="rotate_pdf_upload") from e
    
    @app.route('/enhanced/delete', methods=['POST'])
    @login_required
    @with_error_handling("delete_file")
    def delete_file():
        """Delete a file from the database."""
        from app import db
        from database.models import FileRecord, ProcessedFile
        
        try:
            # Get file ID from request
            file_id = request.form.get('file_id') or (request.get_json() or {}).get('file_id')
            
            if not file_id:
                return jsonify({'error': 'File ID required'}), 400
            
            # Try to delete from FileRecord first
            file_record = FileRecord.query.filter_by(id=file_id, user_id=current_user.id).first()
            if file_record:
                db.session.delete(file_record)
                db.session.commit()
                logging.info(f"Deleted FileRecord: {file_id}")
                return jsonify({'success': True, 'message': 'File deleted successfully'}), 200
            
            # Try ProcessedFile
            processed_file = ProcessedFile.query.filter_by(id=file_id, user_id=current_user.id).first()
            if processed_file:
                db.session.delete(processed_file)
                db.session.commit()
                logging.info(f"Deleted ProcessedFile: {file_id}")
                return jsonify({'success': True, 'message': 'File deleted successfully'}), 200
            
            # File not found
            return jsonify({'error': 'File not found'}), 404
        
        except Exception as e:
            db.session.rollback()
            logging.error(f"Delete file error: {e}", exc_info=True)
            raise ProcessingError(f"Failed to delete file: {str(e)}", operation="delete_file") from e

