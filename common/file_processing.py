"""
File Processing Utilities
Handles moving files from uploaded (uploads_file) to processed (processed_files) table
"""

import logging
from datetime import datetime, timezone

def move_file_to_processed(app, db, upload_file_id, processing_type, processing_details=None):
    """
    Move a file from uploads_file (uploaded) table to processed_files table
    
    Args:
        app: Flask application instance
        db: SQLAlchemy database instance
        upload_file_id: ID of the file in uploads_file table
        processing_type: Type of processing (e.g., 'converted_to_word', 'merged', 'compressed')
        processing_details: Optional JSON dict with processing metadata
    
    Returns:
        dict: {'success': bool, 'processed_file_id': int or None, 'message': str}
    """
    from database.models import FileRecord, ProcessedFile
    
    try:
        # Get the original uploaded file
        uploaded_file = FileRecord.query.filter_by(id=upload_file_id).first()
        if not uploaded_file:
            return {'success': False, 'processed_file_id': None, 'message': f'Uploaded file ID {upload_file_id} not found'}
        
        logging.info(f"Moving file {upload_file_id} to processed table, type: {processing_type}")
        
        # Create processed file record
        processed_file = ProcessedFile(
            user_id=uploaded_file.user_id,
            original_upload_id=upload_file_id,
            filename=uploaded_file.filename,
            original_filename=uploaded_file.original_filename,
            file_size=uploaded_file.file_size,
            file_type=uploaded_file.file_type,
            storage_path=uploaded_file.storage_path,
            storage_type=uploaded_file.storage_type,
            file_blob=uploaded_file.file_blob,  # Copy blob if exists
            mime_type=uploaded_file.mime_type,
            processing_type=processing_type,
            processing_date=datetime.now(timezone.utc),
            processing_details=processing_details,
            upload_date=uploaded_file.upload_date
        )
        
        # Add to database
        db.session.add(processed_file)
        db.session.flush()  # Get the ID before commit
        processed_file_id = processed_file.id
        
        # Commit
        db.session.commit()
        
        logging.info(f"File successfully moved: uploaded_id={upload_file_id}, processed_id={processed_file_id}")
        
        return {
            'success': True,
            'processed_file_id': processed_file_id,
            'message': f'File moved to processed table with ID {processed_file_id}'
        }
        
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error moving file to processed table: {e}", exc_info=True)
        return {'success': False, 'processed_file_id': None, 'message': f'Error: {str(e)}'}


def get_uploaded_file(file_id):
    """Get file from uploaded (uploads_file) table"""
    from database.models import FileRecord
    return FileRecord.query.filter_by(id=file_id).first()


def get_processed_file(file_id):
    """Get file from processed (processed_files) table"""
    from database.models import ProcessedFile
    return ProcessedFile.query.filter_by(id=file_id).first()


def get_all_files_for_user(user_id, include_deleted=False):
    """Get all files for a user from both tables"""
    from database.models import FileRecord, ProcessedFile
    
    # Get uploaded files
    uploaded_query = FileRecord.query.filter_by(user_id=user_id)
    if not include_deleted:
        uploaded_query = uploaded_query.filter(FileRecord.deleted_at.is_(None))
    uploaded_files = uploaded_query.all()
    
    # Get processed files
    processed_query = ProcessedFile.query.filter_by(user_id=user_id)
    if not include_deleted:
        processed_query = processed_query.filter(ProcessedFile.deleted_at.is_(None))
    processed_files = processed_query.all()
    
    return {
        'uploaded': uploaded_files,
        'processed': processed_files,
        'total': len(uploaded_files) + len(processed_files)
    }


def get_file_by_id(file_id, source='auto'):
    """
    Get a file by ID from either table
    
    Args:
        file_id: File ID to look up
        source: 'auto' (search both), 'uploads_file', or 'processed_files'
    
    Returns:
        tuple: (file_record, source_table) or (None, None)
    """
    from database.models import FileRecord, ProcessedFile
    
    if source == 'auto' or source == 'uploads_file':
        file_record = FileRecord.query.filter_by(id=file_id).first()
        if file_record:
            return (file_record, 'uploads_file')
    
    if source == 'auto' or source == 'processed_files':
        file_record = ProcessedFile.query.filter_by(id=file_id).first()
        if file_record:
            return (file_record, 'processed_files')
    
    return (None, None)


def count_user_files(user_id):
    """Count files for a user in both tables"""
    from database.models import FileRecord, ProcessedFile
    
    uploaded_count = FileRecord.query.filter_by(user_id=user_id).count()
    processed_count = ProcessedFile.query.filter_by(user_id=user_id).count()
    
    return {
        'uploaded': uploaded_count,
        'processed': processed_count,
        'total': uploaded_count + processed_count
    }


def get_file_storage_info(file_id, source='auto'):
    """Get detailed storage information about a file"""
    file_record, source_table = get_file_by_id(file_id, source)
    
    if not file_record:
        return None
    
    return {
        'id': file_record.id,
        'filename': file_record.filename,
        'original_filename': file_record.original_filename,
        'file_size': file_record.file_size,
        'storage_type': file_record.storage_type,
        'storage_path': file_record.storage_path,
        'has_blob': file_record.file_blob is not None,
        'blob_size': len(file_record.file_blob) if file_record.file_blob else 0,
        'source_table': source_table,
        'processing_type': getattr(file_record, 'processing_type', None),
        'processing_date': getattr(file_record, 'processing_date', None),
        'upload_date': file_record.upload_date,
        'last_accessed': file_record.last_accessed,
        'access_count': file_record.access_count
    }
