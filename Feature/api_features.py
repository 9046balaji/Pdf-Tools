"""
API Features
This module contains all the API endpoints and integration functionality
"""

from functools import wraps
from flask import jsonify, request

def json_login_required(f):
    """
    Custom login_required decorator that returns JSON for API endpoints
    instead of redirecting to login page (which would return HTML)
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask_login import current_user
        
        if not current_user.is_authenticated:
            # Return JSON error instead of redirecting to login page
            return jsonify({
                'error': 'Authentication required',
                'message': 'Please log in to access this resource',
                'status': 'unauthenticated'
            }), 401
        
        return f(*args, **kwargs)
    return decorated_function

def register_api_features(app):
    """Register all API features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request
    from flask_login import login_required, current_user
    from flask_wtf.csrf import generate_csrf
    import logging
    from datetime import datetime, timezone
    from pathlib import Path
    
    # Setup logger
    logger = logging.getLogger(__name__)
    
    # Helper function to serialize conversion results to JSON
    def serialize_result(result):
        """
        Convert various result types to JSON-serializable format.
        Handles Path objects, strings, dicts, and dataclass objects.
        """
        if result is None:
            return None
        
        # If it has a to_dict method, use it
        if hasattr(result, 'to_dict') and callable(result.to_dict):
            try:
                return result.to_dict()
            except Exception as e:
                logger.warning(f"Failed to call to_dict: {e}")
        
        # If it's a Path object, convert to string
        if isinstance(result, Path):
            return str(result)
        
        # If it's a string, return as is
        if isinstance(result, str):
            return result
        
        # If it's already a dict, return it
        if isinstance(result, dict):
            return result
        
        # If it's a dataclass without to_dict, try to convert it
        if hasattr(result, '__dataclass_fields__'):
            try:
                from dataclasses import asdict
                return asdict(result)
            except Exception as e:
                logger.warning(f"Failed to convert dataclass to dict: {e}")
        
        # Default: convert to string representation
        return str(result)
    
    # Import database models inside functions to avoid circular imports
    # from app import db, FileRecord
    
    @app.route('/get-csrf-token')
    def get_csrf_token():
        """Endpoint to get CSRF token"""
        return jsonify({'csrf_token': generate_csrf()})
    
    @app.route('/api/task-status/<task_id>', methods=['GET'])
    def get_task_status(task_id):
        """Get the status of a background task (works with any Celery task)"""
        try:
            from celery.result import AsyncResult
            
            # Get the task result from Celery using generic AsyncResult
            task = AsyncResult(task_id)
            
            if task.state == 'PENDING':
                # Task is waiting to be processed
                response = {
                    'task_id': task_id,
                    'status': task.state,
                    'message': 'Task is waiting to be processed',
                    'progress': 0
                }
            elif task.state == 'PROGRESS':
                # Task is currently being processed
                meta = task.info if isinstance(task.info, dict) else {}
                response = {
                    'task_id': task_id,
                    'status': task.state,
                    'message': meta.get('message', 'Processing...'),
                    'progress': meta.get('progress', 0)
                }
            elif task.state == 'SUCCESS':
                # Task completed successfully
                result = task.result if isinstance(task.result, dict) else {'result': task.result}
                response = {
                    'task_id': task_id,
                    'status': task.state,
                    'message': result.get('message', 'Task completed'),
                    'result': result,
                    'progress': 100
                }
            elif task.state == 'FAILURE':
                # Task failed
                response = {
                    'task_id': task_id,
                    'status': task.state,
                    'error': str(task.info),  # Exception info
                    'progress': 0
                }
            else:
                # Something else happened (RETRY, etc.)
                response = {
                    'task_id': task_id,
                    'status': task.state,
                    'message': 'Task processing',
                    'progress': 50
                }
            return jsonify(response)
        except Exception as e:
            logger.error(f"Error getting task status: {e}", exc_info=True)
            return jsonify({
                'task_id': task_id,
                'status': 'error',
                'error': str(e)
            }), 500
    
    @app.route('/healthz', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        try:
            # Import database models inside the function to avoid circular imports
            from app import db
            from sqlalchemy import text
            
            # Test database connection
            db.session.execute(text('SELECT 1'))
            
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'database': 'connected'
            })
        except Exception as e:
            logging.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 500
    
    @app.route('/api/async-convert', methods=['POST'])
    @json_login_required
    def api_async_convert():
        """
        Async endpoint to convert PDF to various formats in the background.
        User can close the page and get notified when done.
        
        Returns: task_id to check status
        """
        try:
            from tasks import async_convert_pdf
            import os
            import uuid
            
            # Get uploaded file
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'Empty filename'}), 400
            
            # Validate file is PDF
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400
            
            # Get output format
            output_format = request.form.get('output_format', 'pdf_a').lower()
            allowed_formats = ['pdf_a', 'txt', 'html', 'docx', 'images']
            if output_format not in allowed_formats:
                return jsonify({'error': f'Unsupported format. Allowed: {", ".join(allowed_formats)}'}), 400
            
            # Save uploaded file temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            # Prepare output path
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            output_filename = f"{uuid.uuid4().hex}_{output_format}_output.pdf"
            if output_format == 'txt':
                output_filename = output_filename.replace('.pdf', '.txt')
            elif output_format == 'html':
                output_filename = output_filename.replace('.pdf', '.html')
            elif output_format == 'docx':
                output_filename = output_filename.replace('.pdf', '.docx')
            elif output_format == 'images':
                output_filename = output_filename.replace('.pdf', '_images')
            
            output_path = os.path.join(processed_folder, output_filename)
            
            # Submit async task
            task = async_convert_pdf.delay(input_path, output_path, output_format, {})
            
            logger.info(f"Submitted async conversion task {task.id}: {temp_filename} -> {output_format}")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': f'Conversion to {output_format} started in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202  # 202 Accepted
            
        except Exception as e:
            logger.error(f"Async conversion error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start conversion: {str(e)}'}), 500
    
    @app.route('/api/async-merge', methods=['POST'])
    @json_login_required
    def api_async_merge():
        """
        Async endpoint to merge multiple PDFs in the background.
        """
        try:
            from tasks import async_merge_pdf
            import os
            import uuid
            
            # Get multiple files
            if 'files' not in request.files:
                return jsonify({'error': 'No files provided'}), 400
            
            files = request.files.getlist('files')
            if len(files) < 2:
                return jsonify({'error': 'At least 2 files are required to merge'}), 400
            
            # Save uploaded files temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            input_paths = []
            for file in files:
                if file and file.filename.lower().endswith('.pdf'):
                    temp_filename = secure_filename(file.filename)
                    input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
                    file.save(input_path)
                    input_paths.append(input_path)
            
            if not input_paths:
                return jsonify({'error': 'No valid PDF files provided'}), 400
            
            # Prepare output path
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            output_filename = f"{uuid.uuid4().hex}_merged.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            # Submit async task
            task = async_merge_pdf.delay(input_paths, output_path)
            
            logger.info(f"Submitted async merge task {task.id}: {len(input_paths)} files")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': f'Merging {len(input_paths)} PDFs in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202
            
        except Exception as e:
            logger.error(f"Async merge error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start merge: {str(e)}'}), 500
    
    @app.route('/api/async-compress', methods=['POST'])
    @json_login_required
    def api_async_compress():
        """
        Async endpoint to compress a PDF in the background.
        """
        try:
            from tasks import async_compress_pdf
            import os
            import uuid
            
            # Get uploaded file
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'Empty filename'}), 400
            
            # Validate file is PDF
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400
            
            # Get compression level
            compression_level = request.form.get('compression_level', 'balanced').lower()
            if compression_level not in ['high_quality', 'balanced', 'smallest_file', 'optimize_only']:
                compression_level = 'balanced'
            
            # Save uploaded file temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            # Prepare output path
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            output_filename = f"{uuid.uuid4().hex}_compressed.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            # Submit async task
            task = async_compress_pdf.delay(input_path, output_path, {'compression_level': compression_level})
            
            logger.info(f"Submitted async compress task {task.id}: {temp_filename} ({compression_level})")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': f'Compressing PDF ({compression_level}) in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202
            
        except Exception as e:
            logger.error(f"Async compress error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start compression: {str(e)}'}), 500
    
    @app.route('/api/async-rotate', methods=['POST'])
    @json_login_required
    def api_async_rotate():
        """
        Async endpoint to rotate a PDF in the background.
        """
        try:
            from tasks import async_rotate_pdf
            import os
            import uuid
            
            # Get uploaded file
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'Empty filename'}), 400
            
            # Validate file is PDF
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400
            
            # Get rotation angle
            try:
                rotation_angle = int(request.form.get('rotation_angle', '90'))
                if rotation_angle not in [90, 180, 270, -90, -180, -270]:
                    rotation_angle = 90
            except ValueError:
                rotation_angle = 90
            
            # Save uploaded file temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            # Prepare output path
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            output_filename = f"{uuid.uuid4().hex}_rotated.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            # Submit async task
            task = async_rotate_pdf.delay(input_path, output_path, {'rotation_angle': rotation_angle})
            
            logger.info(f"Submitted async rotate task {task.id}: {temp_filename} ({rotation_angle}°)")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': f'Rotating PDF by {rotation_angle}° in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202
            
        except Exception as e:
            logger.error(f"Async rotate error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start rotation: {str(e)}'}), 500

    @app.route('/api/async-split', methods=['POST'])
    @json_login_required
    def api_async_split():
        """
        Async endpoint to split a PDF into individual pages in the background.
        """
        try:
            from tasks import async_split_pdf
            import os
            import uuid
            
            # Get uploaded file
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'Empty filename'}), 400
            
            # Validate file is PDF
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400
            
            # Save uploaded file temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            # Prepare output folder
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            output_folder = os.path.join(processed_folder, f"{uuid.uuid4().hex}_split")
            os.makedirs(output_folder, exist_ok=True)
            
            # Submit async task
            task = async_split_pdf.delay(input_path, output_folder)
            
            logger.info(f"Submitted async split task {task.id}: {temp_filename}")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': 'Splitting PDF into pages in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202
            
        except Exception as e:
            logger.error(f"Async split error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start split: {str(e)}'}), 500

    @app.route('/api/async-extract-text', methods=['POST'])
    @json_login_required
    def api_async_extract_text():
        """
        Async endpoint to extract text from a PDF in the background.
        """
        try:
            from tasks import async_extract_text
            import os
            import uuid
            
            # Get uploaded file
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'Empty filename'}), 400
            
            # Validate file is PDF
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are supported'}), 400
            
            # Save uploaded file temporarily
            from werkzeug.utils import secure_filename
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            # Prepare output path
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            
            base_name = os.path.splitext(temp_filename)[0]
            output_filename = f"{uuid.uuid4().hex}_{base_name}_extracted.txt"
            output_path = os.path.join(processed_folder, output_filename)
            
            # Submit async task
            task = async_extract_text.delay(input_path, output_path)
            
            logger.info(f"Submitted async extract text task {task.id}: {temp_filename}")
            
            return jsonify({
                'success': True,
                'task_id': task.id,
                'message': 'Extracting text from PDF in background',
                'status_url': f'/api/task-status/{task.id}'
            }), 202
            
        except Exception as e:
            logger.error(f"Async extract text error: {e}", exc_info=True)
            return jsonify({'error': f'Failed to start text extraction: {str(e)}'}), 500

    @app.route('/api/async-watermark', methods=['POST'])
    @json_login_required
    def api_async_watermark():
        """Async endpoint to add watermark to PDF"""
        try:
            from tasks import async_watermark
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_watermarked.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            watermark_text = request.form.get('watermark_text', 'Watermark')
            opacity = float(request.form.get('opacity', 0.3))
            font_size = int(request.form.get('font_size', 60))
            
            task = async_watermark.delay(input_path, output_path, {
                'watermark_text': watermark_text,
                'opacity': opacity,
                'font_size': font_size
            })
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Adding watermark in background'}), 202
        except Exception as e:
            logger.error(f"Async watermark error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-protect', methods=['POST'])
    @json_login_required
    def api_async_protect():
        """Async endpoint to protect/encrypt PDF"""
        try:
            from tasks import async_protect_pdf
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_protected.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            owner_password = request.form.get('owner_password', '')
            user_password = request.form.get('user_password', '')
            
            task = async_protect_pdf.delay(input_path, output_path, {
                'owner_password': owner_password,
                'user_password': user_password
            })
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Protecting PDF in background'}), 202
        except Exception as e:
            logger.error(f"Async protect error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-unlock', methods=['POST'])
    @json_login_required
    def api_async_unlock():
        """Async endpoint to unlock/decrypt PDF"""
        try:
            from tasks import async_unlock_pdf
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_unlocked.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            password = request.form.get('password', '')
            
            task = async_unlock_pdf.delay(input_path, output_path, {'password': password})
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Unlocking PDF in background'}), 202
        except Exception as e:
            logger.error(f"Async unlock error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-add-text', methods=['POST'])
    @json_login_required
    def api_async_add_text():
        """Async endpoint to add text to PDF"""
        try:
            from tasks import async_add_text
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_with_text.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            text = request.form.get('text', '')
            x = int(request.form.get('x', 100))
            y = int(request.form.get('y', 100))
            font_size = int(request.form.get('font_size', 12))
            
            task = async_add_text.delay(input_path, output_path, {
                'text': text,
                'x': x,
                'y': y,
                'font_size': font_size
            })
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Adding text in background'}), 202
        except Exception as e:
            logger.error(f"Async add text error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-repair', methods=['POST'])
    @json_login_required
    def api_async_repair():
        """Async endpoint to repair PDF"""
        try:
            from tasks import async_repair_pdf
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_repaired.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            task = async_repair_pdf.delay(input_path, output_path)
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Repairing PDF in background'}), 202
        except Exception as e:
            logger.error(f"Async repair error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-compare', methods=['POST'])
    @json_login_required
    def api_async_compare():
        """Async endpoint to compare two PDFs"""
        try:
            from tasks import async_compare_pdfs
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file1' not in request.files or 'file2' not in request.files:
                return jsonify({'error': 'Two files required'}), 400
            
            file1 = request.files['file1']
            file2 = request.files['file2']
            
            if not file1.filename.lower().endswith('.pdf') or not file2.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            
            input_path1 = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{secure_filename(file1.filename)}")
            input_path2 = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{secure_filename(file2.filename)}")
            
            file1.save(input_path1)
            file2.save(input_path2)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_comparison.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            task = async_compare_pdfs.delay(input_path1, input_path2, output_path)
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Comparing PDFs in background'}), 202
        except Exception as e:
            logger.error(f"Async compare error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500

    @app.route('/api/async-extract-pages', methods=['POST'])
    @json_login_required
    def api_async_extract_pages():
        """Async endpoint to extract specific pages from PDF"""
        try:
            from tasks import async_extract_pages
            import os, uuid
            from werkzeug.utils import secure_filename
            
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files supported'}), 400
            
            pages = request.form.get('pages', '1')  # e.g., "1,3-5,7"
            
            upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            temp_filename = secure_filename(file.filename)
            input_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}_{temp_filename}")
            file.save(input_path)
            
            processed_folder = app.config.get('PROCESSED_FOLDER', 'processed')
            os.makedirs(processed_folder, exist_ok=True)
            output_filename = f"{uuid.uuid4().hex}_extracted_pages.pdf"
            output_path = os.path.join(processed_folder, output_filename)
            
            task = async_extract_pages.delay(input_path, output_path, {'pages': pages})
            
            return jsonify({'success': True, 'task_id': task.id, 'message': 'Extracting pages in background'}), 202
        except Exception as e:
            logger.error(f"Async extract pages error: {e}", exc_info=True)
            return jsonify({'error': f'Failed: {str(e)}'}), 500
    
    @app.route('/api/files', methods=['GET'])
    @json_login_required
    def api_list_files():
        """API endpoint to list all files for the current user"""
        # Import database models inside the function to avoid circular imports
        from app import FileRecord
        
        try:
            # Get all files for the current user
            files = FileRecord.query.filter_by(user_id=current_user.id).order_by(
                FileRecord.upload_time.desc()
            ).all()
            
            file_list = []
            for file in files:
                file_list.append({
                    'id': file.id,
                    'filename': file.filename,
                    'original_filename': file.original_filename,
                    'file_size': file.file_size,
                    'file_type': file.file_type,
                    'upload_date': file.upload_date.isoformat() if file.upload_date else None,
                    'last_accessed': file.last_accessed.isoformat() if file.last_accessed else None,
                    'access_count': file.access_count
                })
            
            return jsonify({
                'success': True,
                'files': file_list
            })
            
        except Exception as e:
            logging.error(f"API file listing error: {e}")
            return jsonify({'error': 'Failed to retrieve files'}), 500
    
    @app.route('/api/process-pdf', methods=['POST'])
    @json_login_required
    def api_process_pdf():
        """API endpoint to process PDF files (single or multiple)"""
        try:
            # Check for files - support both 'file' (single) and 'files' (multiple)
            files_to_process = []
            
            # Try to get single file first
            if 'file' in request.files:
                file = request.files['file']
                if file and file.filename != '':
                    files_to_process.append(file)
            
            # Try to get multiple files
            if 'files' in request.files:
                files = request.files.getlist('files')
                if files:
                    files_to_process.extend([f for f in files if f and f.filename != ''])
            
            # Support for database files via file_id or file_ids (for merge operations)
            if not files_to_process and ('file_id' in request.form or 'file_ids' in request.form):
                # Support both single file_id and multiple file_ids
                file_ids = []
                
                # Check for single file_id
                if 'file_id' in request.form:
                    file_id = request.form.get('file_id')
                    if file_id:
                        file_ids.append(file_id)
                
                # Check for multiple file_ids (merge operation)
                if 'file_ids' in request.form:
                    file_ids_param = request.form.get('file_ids')
                    if file_ids_param:
                        # Try to parse as JSON string first (newer format)
                        try:
                            import json
                            parsed_ids = json.loads(file_ids_param)
                            if isinstance(parsed_ids, list):
                                file_ids.extend(parsed_ids)
                            else:
                                file_ids.append(str(parsed_ids))
                        except (json.JSONDecodeError, ValueError):
                            # Fall back to treating as single ID or comma-separated
                            if ',' in file_ids_param:
                                file_ids.extend(file_ids_param.split(','))
                            else:
                                file_ids.append(file_ids_param)
                
                if not file_ids:
                    logger.warning("No file_id or file_ids provided")
                    return jsonify({'error': 'No file provided'}), 400
                
                # Convert all IDs to integers and remove duplicates
                try:
                    file_ids = list(set(int(fid) for fid in file_ids if fid))
                except (ValueError, TypeError) as e:
                    logger.error(f"Invalid file ID format: {e}")
                    return jsonify({'error': 'Invalid file ID format'}), 400
                
                logger.info(f"Processing {len(file_ids)} database file(s) with IDs: {file_ids}")
                
                # Import database models
                from database.models import FileRecord, ProcessedFile
                
                # Retrieve all files from database
                for file_id in file_ids:
                    # Try to get from uploaded files first, then processed files
                    db_file = FileRecord.query.filter_by(id=file_id, user_id=current_user.id).first()
                    if not db_file:
                        db_file = ProcessedFile.query.filter_by(id=file_id, user_id=current_user.id).first()
                    
                    if not db_file:
                        logger.warning(f"Database file not found or not owned by user: {file_id}")
                        return jsonify({'error': f'File not found or access denied (ID: {file_id})'}), 404
                    
                    # Get the file from database storage
                    if hasattr(db_file, 'file_blob') and db_file.file_blob:
                        # File is stored as blob in database
                        from io import BytesIO
                        file_obj = BytesIO(db_file.file_blob)
                        file_obj.filename = db_file.filename
                        files_to_process.append(file_obj)
                        logger.info(f"Retrieved file from database blob: {db_file.filename}")
                    elif hasattr(db_file, 'storage_path') and db_file.storage_path and db_file.storage_path != 'None':
                        # File is stored on disk (check that storage_path is not the string 'None')
                        import os
                        if os.path.exists(db_file.storage_path):
                            from werkzeug.datastructures import FileStorage
                            with open(db_file.storage_path, 'rb') as f:
                                file_content = f.read()
                            from io import BytesIO
                            file_obj = BytesIO(file_content)
                            file_obj.filename = db_file.filename
                            files_to_process.append(file_obj)
                            logger.info(f"Retrieved file from disk: {db_file.storage_path}")
                        else:
                            logger.warning(f"Storage file not found: {db_file.storage_path}")
                            return jsonify({'error': 'File no longer exists in storage'}), 404
                    else:
                        logger.warning(f"Database file has no valid blob or storage path: {file_id} (blob: {hasattr(db_file, 'file_blob')}, storage_path: {getattr(db_file, 'storage_path', 'N/A')})")
                        return jsonify({'error': f'File data not accessible in database (ID: {file_id}) - file may be corrupted or improperly stored'}), 404
            
            # Validate we have at least one file
            if not files_to_process:
                logger.warning("No files provided in request")
                return jsonify({'error': 'No file provided'}), 400
            
            logger.info(f"Processing {len(files_to_process)} file(s) for user {current_user.id}")
            
            # Get the operation type
            operation = request.form.get('operation', 'compress')
            logger.info(f"Operation requested: {operation}")
            
            # Import necessary modules
            from werkzeug.utils import secure_filename
            import os
            import sys
            import uuid
            import time
            
            # Ensure parent directory is in path for imports
            parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            
            from pdf_processor import PDFProcessor
            
            # Get the operation type first to determine allowed file types
            operation = request.form.get('operation', 'compress')
            
            # PRE-FLIGHT CHECKS: Validate all files before processing
            # Define allowed file types by operation
            allowed_extensions_by_operation = {
                'word_to_pdf': {'.docx', '.doc'},
                'powerpoint_to_pdf': {'.pptx', '.ppt'},
                'excel_to_pdf': {'.xlsx', '.xls'},
                'html_to_pdf': {'.html', '.htm'},
                'pdf_to_powerpoint': {'.pdf'},
                'pdf_to_jpg': {'.pdf'},
                # All other operations expect PDF files
            }
            
            # Get allowed extensions for this operation (default to PDF)
            allowed_extensions = allowed_extensions_by_operation.get(operation, {'.pdf'})
            max_content_length = app.config.get('MAX_CONTENT_LENGTH', 1024 * 1024 * 1024)
            total_size = 0
            
            for file in files_to_process:
                # Check file extension based on operation
                file_ext = os.path.splitext(file.filename)[1].lower()
                if file_ext not in allowed_extensions:
                    logger.warning(f"Invalid file type for operation {operation}: {file.filename} (ext: {file_ext})")
                    expected_types = ', '.join(sorted(allowed_extensions))
                    return jsonify({'error': f'Invalid file type for {operation}. Expected: {expected_types}, Got: {file.filename}'}), 400
                
                # Get file size (seek to end and tell position)
                file.seek(0, 2)  # Seek to end
                file_size = file.tell()
                file.seek(0)  # Reset to beginning
                
                # Check individual file size
                if file_size > max_content_length:
                    logger.warning(f"File {file.filename} exceeds max size: {file_size} > {max_content_length}")
                    return jsonify({
                        'error': f'File {file.filename} exceeds maximum allowed size',
                        'details': f'Max: {max_content_length / (1024*1024):.0f}MB, Got: {file_size / (1024*1024):.2f}MB'
                    }), 413
                
                total_size += file_size
            
            # Check total size for batch operations
            if total_size > max_content_length:
                logger.warning(f"Total batch size exceeds limit: {total_size} > {max_content_length}")
                return jsonify({
                    'error': 'Batch operation exceeds maximum allowed size',
                    'details': f'Max: {max_content_length / (1024*1024):.0f}MB, Got: {total_size / (1024*1024):.2f}MB'
                }), 413
            
            # Create uploads and processed directories if they don't exist
            upload_folder = os.path.join(os.path.dirname(__file__), '..', 'uploads')
            processed_folder = os.path.join(os.path.dirname(__file__), '..', 'processed')
            os.makedirs(upload_folder, exist_ok=True)
            os.makedirs(processed_folder, exist_ok=True)
            
            # Save all uploaded files with original filenames
            saved_filepaths = []
            for file in files_to_process:
                # DEFENSIVE: Ensure filename is valid
                if not file.filename:
                    logger.error(f"File has no filename: {file}")
                    return jsonify({'error': 'File has no valid filename'}), 400
                
                filename = secure_filename(file.filename)
                
                # DEFENSIVE: Check if filename became empty after securing
                if not filename:
                    filename = f"file_{uuid.uuid4().hex[:8]}.pdf"
                    logger.warning(f"Secured filename was empty, generated: {filename}")
                
                # Use the original filename as provided by user
                unique_filename = filename
                filepath = os.path.join(upload_folder, unique_filename)
                
                # If file already exists, add counter: name(1).ext, name(2).ext, etc.
                if os.path.exists(filepath):
                    name, ext = os.path.splitext(filename)
                    counter = 1
                    while True:
                        unique_filename = f"{name}({counter}){ext}"
                        filepath = os.path.join(upload_folder, unique_filename)
                        if not os.path.exists(filepath):
                            break
                        counter += 1
                    logger.info(f"File already exists, saved as: {unique_filename}")
                
                # Handle both FileStorage and BytesIO objects
                from io import BytesIO
                if isinstance(file, BytesIO):
                    # For BytesIO objects (database files), write manually
                    file.seek(0)  # Reset to beginning
                    with open(filepath, 'wb') as f:
                        f.write(file.read())
                    logger.info(f"Saved BytesIO file: {filepath}")
                else:
                    # For FileStorage objects (direct uploads), use .save()
                    file.save(filepath)
                    logger.info(f"Saved FileStorage file: {filepath}")

                # DEFENSIVE: Verify path was saved correctly
                if not filepath or str(filepath) == 'None':
                    logger.error(f"Invalid filepath after saving: {filepath}")
                    return jsonify({'error': 'Invalid file path generated during save'}), 500
                
                saved_filepaths.append(filepath)
                logger.info(f"Appended to process list: {filepath}")
            
            # Helper function to generate unique processed file names
            def get_processed_filename(operation, original_filename):
                """Generate consistent UUID-based filename for processed files"""
                file_ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'pdf'
                unique_id = str(uuid.uuid4())[:8]  # Use first 8 chars of UUID
                return f"{operation}_{unique_id}.{file_ext}"
            
            # Process the PDFs based on operation
            pdf_processor = PDFProcessor()
            result = None
            
            # DEFENSIVE LOGGING: Log all paths before processing
            logger.info(f"Processing {len(saved_filepaths)} files:")
            for idx, path in enumerate(saved_filepaths):
                logger.info(f"  [{idx}] {path} (exists: {os.path.exists(path)})")
            
            try:
                if operation == 'compress':
                    # Compress requires output_path
                    compression_level = request.form.get('compression_level', 'medium')
                    output_filename = get_processed_filename('compressed', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.compress_pdf_sync(saved_filepaths[0], output_path, level=compression_level)
                    logger.info(f"Compress completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'merge':
                    # Merge requires output_path and supports multiple files
                    if len(saved_filepaths) < 2:
                        return jsonify({'error': 'Merge requires at least 2 files'}), 400
                    
                    output_filename = get_processed_filename('merged', 'merged.pdf')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.merge_pdfs(saved_filepaths, output_path)
                    logger.info(f"Merge completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'split':
                    # Split requires output_dir (creates multiple files)
                    # We'll create a zip file for download
                    import zipfile
                    
                    unique_id = str(uuid.uuid4())[:8]
                    output_dir = os.path.join(processed_folder, f"split_{unique_id}")
                    os.makedirs(output_dir, exist_ok=True)
                    result = pdf_processor.split_pdf(saved_filepaths[0], output_dir)
                    logger.info(f"Split completed: {result}")
                    
                    # Create a zip file of all split pages
                    zip_filename = f"split_{unique_id}.zip"
                    zip_path = os.path.join(processed_folder, zip_filename)
                    
                    try:
                        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                            for file in os.listdir(output_dir):
                                file_path = os.path.join(output_dir, file)
                                if os.path.isfile(file_path):
                                    zipf.write(file_path, arcname=file)
                        logger.info(f"Created zip file: {zip_path}")
                        download_url = f"/pdf/download/{os.path.basename(zip_path)}"
                    except Exception as e:
                        logger.error(f"Failed to create zip file: {e}")
                        download_url = None
                    
                elif operation == 'extract_text':
                    # Extract text requires output_path
                    output_filename = get_processed_filename('extracted_text', 'text.txt')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.extract_text(saved_filepaths[0], output_path)
                    logger.info(f"Extract text completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'rotate':
                    # Rotate requires output_path and rotation angle
                    rotation_angle = int(request.form.get('rotation_angle', 90))
                    output_filename = get_processed_filename('rotated', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.rotate_pdf_sync(saved_filepaths[0], output_path, rotation_angle)
                    logger.info(f"Rotate completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'watermark_pdf':
                    # Watermark requires watermark_text
                    watermark_text = request.form.get('watermark_text', 'WATERMARK')
                    
                    # Handle opacity with safe parsing
                    try:
                        opacity = float(request.form.get('watermark_opacity', 0.3))
                    except (ValueError, TypeError):
                        opacity = 0.3
                    
                    # Handle font_size with safe parsing
                    try:
                        font_size = int(request.form.get('watermark_font_size', 36))
                    except (ValueError, TypeError):
                        font_size = 36
                    
                    output_filename = get_processed_filename('watermarked', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.watermark_pdf(saved_filepaths[0], output_path, watermark_text, opacity=opacity, font_size=font_size)
                    logger.info(f"Watermark completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'protect_pdf':
                    # Protect requires passwords
                    user_password = request.form.get('user_password', 'user')
                    owner_password = request.form.get('owner_password', 'owner')
                    
                    output_filename = get_processed_filename('protected', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.protect_pdf(saved_filepaths[0], output_path, user_password, owner_password)
                    logger.info(f"Protect completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'sign_pdf':
                    # Sign PDF requires private key file, page number, and coordinates
                    if 'private_key_file' not in request.files:
                        return jsonify({'error': 'Private key file required for sign operation'}), 400
                    
                    private_key_file = request.files['private_key_file']
                    if not private_key_file or private_key_file.filename == '':
                        return jsonify({'error': 'Private key file required'}), 400
                    
                    page_num = int(request.form.get('page_num', 1))
                    x = float(request.form.get('x', 50))
                    y = float(request.form.get('y', 50))
                    
                    # Save private key file temporarily
                    private_key_filename = secure_filename(private_key_file.filename)
                    unique_id = str(uuid.uuid4())[:8]
                    private_key_path = os.path.join(upload_folder, f"{unique_id}_key_{private_key_filename}")
                    private_key_file.save(private_key_path)
                    
                    try:
                        output_filename = get_processed_filename('signed', files_to_process[0].filename)
                        output_path = os.path.join(processed_folder, output_filename)
                        result = pdf_processor.sign_pdf(saved_filepaths[0], output_path, private_key_path, page_num, x, y)
                        logger.info(f"Sign completed: {result}")
                        download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    finally:
                        # Clean up private key file
                        if os.path.exists(private_key_path):
                            os.remove(private_key_path)
                    
                elif operation == 'add_signature':
                    # Add signature to PDF (draw, type, or image)
                    from pdf_modules.pdf_security import SignaturePosition
                    
                    signature_type = request.form.get('signature_type', 'draw')
                    signature_position_str = request.form.get('signature_position', 'bottom-right')
                    
                    # Convert string position to enum
                    try:
                        signature_position = SignaturePosition(signature_position_str)
                    except ValueError:
                        signature_position = SignaturePosition.BOTTOM_RIGHT
                    
                    output_filename = get_processed_filename('signed', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    
                    if signature_type == 'draw':
                        signature_data = request.form.get('signature_data', '')
                        if not signature_data:
                            return jsonify({'error': 'No signature data provided'}), 400
                        # Use add_image_signature with base64_data parameter for drawn signatures
                        result = pdf_processor.add_image_signature(
                            saved_filepaths[0], 
                            output_path, 
                            base64_data=signature_data,
                            page_number=1,
                            position=signature_position
                        )
                    elif signature_type == 'type':
                        signature_text = request.form.get('signature_text', '')
                        if not signature_text:
                            return jsonify({'error': 'No signature text provided'}), 400
                        result = pdf_processor.add_text_signature(
                            saved_filepaths[0], 
                            output_path, 
                            signature_text,
                            page_number=1,
                            position=signature_position
                        )
                    elif signature_type == 'image':
                        if 'signature_image' not in request.files:
                            return jsonify({'error': 'No signature image provided'}), 400
                        sig_image = request.files['signature_image']
                        if not sig_image or sig_image.filename == '':
                            return jsonify({'error': 'No signature image selected'}), 400
                        # Save image temporarily with UUID-based naming
                        sig_image_filename = secure_filename(sig_image.filename)
                        unique_id = str(uuid.uuid4())[:8]
                        sig_image_path = os.path.join(upload_folder, f"{unique_id}_sig_{sig_image_filename}")
                        sig_image.save(sig_image_path)
                        try:
                            result = pdf_processor.add_image_signature(
                                saved_filepaths[0], 
                                output_path, 
                                image_path=sig_image_path,
                                page_number=1,
                                position=signature_position
                            )
                        finally:
                            if os.path.exists(sig_image_path):
                                os.remove(sig_image_path)
                    else:
                        return jsonify({'error': f'Unknown signature type: {signature_type}'}), 400
                    
                    logger.info(f"Add signature completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'unlock_pdf':
                    # Unlock requires password
                    password = request.form.get('password', '')
                    if not password:
                        return jsonify({'error': 'Password required for unlock operation'}), 400
                    
                    output_filename = get_processed_filename('unlocked', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.unlock_pdf(saved_filepaths[0], output_path, password)
                    logger.info(f"Unlock completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'repair_pdf':
                    # Repair a corrupted PDF
                    output_filename = get_processed_filename('repaired', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.repair_pdf(saved_filepaths[0], output_path)
                    logger.info(f"Repair completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'convert':
                    # Convert PDF to various formats (PDF/A, text, html, docx, or extract images)
                    output_format = request.form.get('output_format', 'pdf_a').lower()
                    
                    if output_format == 'pdf_a':
                        output_filename = get_processed_filename('converted_pdfa', files_to_process[0].filename)
                        output_path = os.path.join(processed_folder, output_filename)
                        result = pdf_processor.convert_to_pdf_a(saved_filepaths[0], output_path)
                        logger.info(f"Convert to PDF/A completed: {result}")
                        download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                    elif output_format == 'txt':
                        # Extract text from PDF to text file
                        output_filename = get_processed_filename('extracted_text', files_to_process[0].filename.replace('.pdf', '.txt'))
                        output_path = os.path.join(processed_folder, output_filename)
                        result = pdf_processor.extract_text(saved_filepaths[0], output_path, output_format='txt')
                        logger.info(f"Extract text completed: {result}")
                        download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                    elif output_format == 'html':
                        # Extract text and convert to HTML
                        output_filename = get_processed_filename('extracted_text', files_to_process[0].filename.replace('.pdf', '.html'))
                        output_path = os.path.join(processed_folder, output_filename)
                        result = pdf_processor.extract_text(saved_filepaths[0], output_path, output_format='html')
                        logger.info(f"Extract to HTML completed: {result}")
                        download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                    elif output_format == 'docx':
                        # Convert PDF to Word document with layout preservation using pdf2docx
                        output_filename = get_processed_filename('converted', files_to_process[0].filename.replace('.pdf', '.docx'))
                        output_path = os.path.join(processed_folder, output_filename)
                        
                        # Use the new pdf_to_docx method for proper conversion
                        result = pdf_processor.pdf_to_docx(saved_filepaths[0], output_path)
                        
                        if not result.get('success'):
                            error_msg = result.get('error', 'Unknown error during PDF to DOCX conversion')
                            logger.error(f"PDF to DOCX conversion failed: {error_msg}")
                            return jsonify({'error': 'DOCX conversion failed', 'details': error_msg}), 400
                        
                        logger.info(f"PDF to DOCX conversion completed: {result}")
                        download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                    elif output_format == 'images':
                        # Extract images from PDF
                        images_dir = os.path.join(processed_folder, get_processed_filename('extracted_images', ''))
                        os.makedirs(images_dir, exist_ok=True)
                        result = pdf_processor.extract_images(saved_filepaths[0], images_dir, output_format='png')
                        logger.info(f"Extract images completed: {result}")
                        
                        # Check if any images were extracted
                        import os
                        extracted_files = os.listdir(images_dir)
                        if not extracted_files:
                            error_msg = "No images were found in the PDF to extract"
                            logger.warning(error_msg)
                            return jsonify({'error': error_msg}), 400
                        
                        # Create zip file with all extracted images
                        import shutil
                        import zipfile
                        zip_filename = get_processed_filename('extracted_images', files_to_process[0].filename.replace('.pdf', '.zip'))
                        zip_path = os.path.join(processed_folder, zip_filename)
                        
                        # Use zipfile directly to ensure files are properly added
                        try:
                            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                                for image_file in os.listdir(images_dir):
                                    image_path = os.path.join(images_dir, image_file)
                                    if os.path.isfile(image_path):
                                        # Add file to zip with just the filename (not full path)
                                        zipf.write(image_path, arcname=image_file)
                            
                            logger.info(f"Created zip file with {len(extracted_files)} images: {zip_path}")
                            
                            # Clean up the images directory since we've zipped them
                            try:
                                shutil.rmtree(images_dir)
                            except Exception as e:
                                logger.warning(f"Failed to clean up images directory: {e}")
                        except Exception as zip_error:
                            logger.error(f"Failed to create zip file: {zip_error}")
                            return jsonify({'error': f'Failed to create zip file', 'details': str(zip_error)}), 500
                        
                        download_url = f"/pdf/download/{os.path.basename(zip_path)}"
                    
                    else:
                        logger.warning(f"Unknown convert format: {output_format}")
                        return jsonify({'error': f'Unknown convert format: {output_format}'}), 400
                    
                elif operation == 'word_to_pdf':
                    # Convert Word (.docx) to PDF
                    output_filename = get_processed_filename('word_to_pdf', 'converted.pdf')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.word_to_pdf(saved_filepaths[0], output_path)
                    logger.info(f"Word to PDF conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'powerpoint_to_pdf':
                    # Convert PowerPoint (.pptx) to PDF
                    output_filename = get_processed_filename('powerpoint_to_pdf', 'converted.pdf')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.powerpoint_to_pdf(saved_filepaths[0], output_path)
                    logger.info(f"PowerPoint to PDF conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'excel_to_pdf':
                    # Convert Excel to PDF
                    sheet_name = request.form.get('sheet_name', None)
                    output_filename = get_processed_filename('excel_to_pdf', 'converted.pdf')
                    output_path = os.path.join(processed_folder, output_filename)
                    kwargs = {}
                    if sheet_name:
                        kwargs['sheet_name'] = sheet_name
                    result = pdf_processor.excel_to_pdf(saved_filepaths[0], output_path, **kwargs)
                    logger.info(f"Excel to PDF conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'html_to_pdf':
                    # Convert HTML to PDF
                    output_filename = get_processed_filename('html_to_pdf', 'converted.pdf')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.html_to_pdf(saved_filepaths[0], output_path)
                    logger.info(f"HTML to PDF conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'pdf_to_powerpoint':
                    # Convert PDF to PowerPoint
                    output_filename = get_processed_filename('pdf_to_powerpoint', 'converted.pptx')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.pdf_to_powerpoint(saved_filepaths[0], output_path)
                    logger.info(f"PDF to PowerPoint conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'pdf_to_jpg':
                    # Convert PDF pages to JPG images
                    pages = request.form.get('pages', None)  # e.g., "1,3,5-7" or empty for all
                    dpi = int(request.form.get('dpi', 150))
                    
                    # Create output directory for images
                    images_dir = os.path.join(processed_folder, get_processed_filename('pdf_to_jpg', ''))
                    os.makedirs(images_dir, exist_ok=True)
                    
                    result = pdf_processor.pdf_to_jpg(saved_filepaths[0], images_dir, dpi=dpi, pages=pages, output_format='jpg')
                    logger.info(f"PDF to JPG conversion completed: {result}")
                    
                    if not result.get('success'):
                        error_msg = result.get('error', 'Unknown error during PDF to JPG conversion')
                        logger.error(f"PDF to JPG conversion failed: {error_msg}")
                        return jsonify({'error': 'PDF to JPG conversion failed', 'details': error_msg}), 400
                    
                    # Check if any images were created
                    output_files = result.get('output_files', [])
                    if not output_files:
                        error_msg = "No images were created from the PDF"
                        logger.warning(error_msg)
                        return jsonify({'error': error_msg}), 400
                    
                    # Create zip file with all extracted images
                    import shutil
                    import zipfile
                    zip_filename = get_processed_filename('pdf_to_jpg', files_to_process[0].filename.replace('.pdf', '.zip'))
                    zip_path = os.path.join(processed_folder, zip_filename)
                    
                    try:
                        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                            for image_path in output_files:
                                if os.path.isfile(image_path):
                                    zipf.write(image_path, arcname=os.path.basename(image_path))
                        
                        logger.info(f"Created zip file with {len(output_files)} images: {zip_path}")
                        
                        # Clean up the images directory
                        try:
                            shutil.rmtree(images_dir)
                        except Exception as e:
                            logger.warning(f"Failed to clean up images directory: {e}")
                    except Exception as zip_error:
                        logger.error(f"Failed to create zip file: {zip_error}")
                        return jsonify({'error': 'Failed to create zip file', 'details': str(zip_error)}), 500
                    
                    download_url = f"/pdf/download/{os.path.basename(zip_path)}"
                    
                elif operation == 'convert_image':
                    # Convert image format
                    output_format = request.form.get('output_format', 'png').lower()
                    output_filename = get_processed_filename('converted_image', f'image.{output_format}')
                    output_path = os.path.join(processed_folder, output_filename)
                    result = pdf_processor.convert_image_format(saved_filepaths[0], output_path, output_format=output_format)
                    logger.info(f"Image format conversion completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'process_workflow':
                    # Process a sequence of PDF operations as a workflow
                    import json
                    operations_json = request.form.get('operations', '[]')
                    try:
                        operations_list = json.loads(operations_json)
                    except json.JSONDecodeError as e:
                        logger.error(f"Invalid JSON in workflow operations: {e}")
                        return jsonify({'error': 'Invalid JSON in workflow operations', 'details': str(e)}), 400
                    
                    if not operations_list:
                        return jsonify({'error': 'No operations provided for workflow'}), 400
                    
                    output_filename = get_processed_filename('workflow', files_to_process[0].filename)
                    output_path = os.path.join(processed_folder, output_filename)
                    
                    result = pdf_processor.process_workflow(
                        input_path=saved_filepaths[0],
                        output_path=output_path,
                        operations=operations_list
                    )
                    logger.info(f"Workflow processing completed: {result}")
                    download_url = f"/pdf/download/{os.path.basename(output_path)}"
                    
                elif operation == 'bulk_process':
                    # Bulk process multiple files with the same operation
                    bulk_operation = request.form.get('bulk_operation', 'compress_pdf')
                    
                    # Create a unique output directory for bulk results
                    bulk_output_dir = os.path.join(processed_folder, f"bulk_{uuid.uuid4().hex[:8]}")
                    os.makedirs(bulk_output_dir, exist_ok=True)
                    
                    result = pdf_processor.bulk_process(
                        method_name=bulk_operation,
                        file_list=saved_filepaths,
                        output_dir=bulk_output_dir
                    )
                    logger.info(f"Bulk processing completed: {result}")
                    
                    # Create a zip file of all bulk processed files
                    zip_filename = f"bulk_{uuid.uuid4().hex[:8]}.zip"
                    zip_path = os.path.join(processed_folder, zip_filename)
                    
                    import zipfile
                    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        for root, dirs, files in os.walk(bulk_output_dir):
                            for file in files:
                                file_path = os.path.join(root, file)
                                arcname = os.path.relpath(file_path, bulk_output_dir)
                                zipf.write(file_path, arcname)
                    
                    logger.info(f"Created bulk zip file: {zip_path}")
                    
                    # Clean up the bulk output directory
                    try:
                        shutil.rmtree(bulk_output_dir)
                    except Exception as e:
                        logger.warning(f"Failed to clean up bulk output directory: {e}")
                    
                    output_path = zip_path
                    download_url = f"/pdf/download/{os.path.basename(zip_path)}"
                    
                else:
                    logger.warning(f"Unknown operation: {operation}")
                    return jsonify({'error': f'Unknown operation: {operation}'}), 400
                    
            except Exception as e:
                logger.error(f"PDF processing failed for operation {operation}: {e}", exc_info=True)
                return jsonify({'error': f'Failed to {operation} PDF: {str(e)}'}), 500
            
            # Handle different result types: string, dict, or dataclass (e.g., PDFRepairResult)
            result_success = True
            if isinstance(result, dict):
                result_success = result.get('success', True)
            elif isinstance(result, str):
                # String results are considered successful
                result_success = True
            elif hasattr(result, 'success'):
                # Handle dataclass results (e.g., PDFRepairResult)
                result_success = result.success
                # Check if output_path exists for dataclass results
                if hasattr(result, 'output_path') and result.output_path:
                    download_url = f"/pdf/download/{os.path.basename(str(result.output_path))}"
                if not result_success and hasattr(result, 'error'):
                    return jsonify({'error': f'{operation} failed: {result.error}'}), 400
            
            if result_success:
                logger.info(f"Operation {operation} successful for user {current_user.id}")
                
                # Save processed file to database with full file content
                try:
                    from app import db
                    from database.models import ProcessedFile
                    import os
                    
                    # Get file information and read file content
                    if os.path.exists(output_path):
                        file_size = os.path.getsize(output_path)
                        filename = os.path.basename(output_path)
                        
                        # Read file content as binary blob
                        file_blob = None
                        try:
                            with open(output_path, 'rb') as f:
                                file_blob = f.read()
                            logger.info(f"Read file blob: {len(file_blob)} bytes")
                        except Exception as read_error:
                            logger.warning(f"Failed to read file as blob: {read_error}")
                        
                        # Create processed file record with full file content
                        processed_file = ProcessedFile(
                            user_id=current_user.id,
                            original_upload_id=None,  # Can be linked to original file if needed
                            filename=filename,
                            original_filename=files_to_process[0].filename if files_to_process else filename,
                            file_size=file_size,
                            file_type=os.path.splitext(filename)[1].lstrip('.').lower() or 'pdf',
                            storage_path=output_path,
                            storage_type='blob' if file_blob else 'disk',  # Store as blob if available
                            file_blob=file_blob,  # Store full file content in database
                            mime_type='application/pdf',
                            processing_type=operation,
                            processing_details={'operation': operation, 'timestamp': datetime.now(timezone.utc).isoformat()}
                        )
                        
                        db.session.add(processed_file)
                        db.session.commit()
                        logger.info(f"Processed file saved to database with blob: {filename} ({file_size} bytes)")
                    
                except Exception as db_error:
                    logger.warning(f"Failed to save processed file to database: {db_error}")
                    db.session.rollback()
                    # Continue anyway - file is still processed even if DB record fails
                
                response = {
                    'success': True,
                    'message': f'PDF {operation} completed successfully',
                    'result': serialize_result(result),
                    'files_processed': len(files_to_process)
                }
                
                # Add download URL if available
                if 'download_url' in locals() and download_url:
                    response['download_url'] = download_url
                
                return jsonify(response)
            elif result and result.get('error'):
                # Conversion failed with an error message
                logger.error(f"Operation {operation} failed: {result.get('error')}")
                return jsonify({
                    'success': False,
                    'error': f"Conversion failed: {result.get('error')}"
                }), 500
            else:
                logger.error(f"Operation {operation} returned no result or invalid result: {result}")
                return jsonify({
                    'success': False,
                    'error': f'Failed to {operation} PDF: No result returned'
                }), 500
                
        except Exception as e:
            # Handle file size limit exceeded errors
            error_str = str(e)
            if '413' in error_str or 'Request Entity Too Large' in error_str or 'too large' in error_str.lower():
                logger.warning(f"File size limit exceeded: {e}")
                return jsonify({
                    'error': 'File size exceeds maximum allowed (500MB)',
                    'details': 'Please upload smaller files or reduce the number of files in a merge operation'
                }), 413
            
            logger.error(f"API error processing PDF: {e}", exc_info=True)
            return jsonify({
                'error': f'Error processing PDF: {str(e)}'
            }), 500
    
    @app.route('/pdf/download/<filename>')
    @json_login_required
    def download_processed_pdf(filename):
        """Download a processed PDF file"""
        try:
            import os
            from flask import send_from_directory, abort
            
            # Get the processed folder path
            processed_folder = os.path.join(os.path.dirname(__file__), '..', 'processed')
            
            # Ensure filename doesn't contain path traversal attempts
            if '..' in filename or '/' in filename or '\\' in filename:
                logger.warning(f"Attempted path traversal in filename: {filename}")
                abort(403)
            
            # Build full path
            file_path = os.path.join(processed_folder, filename)
            
            # Verify the file exists
            if not os.path.isfile(file_path):
                logger.warning(f"File not found: {file_path}")
                abort(404)
            
            # Verify the file is within the processed folder (security check)
            real_processed = os.path.realpath(processed_folder)
            real_file = os.path.realpath(file_path)
            if not real_file.startswith(real_processed):
                logger.warning(f"Attempted to access file outside processed folder: {real_file}")
                abort(403)
            
            logger.info(f"Downloading file: {filename} for user {current_user.id}")
            
            # Send the file
            return send_from_directory(
                processed_folder,
                filename,
                as_attachment=True,
                download_name=filename
            )
            
        except Exception as e:
            logger.error(f"Error downloading file {filename}: {e}", exc_info=True)
            abort(500)