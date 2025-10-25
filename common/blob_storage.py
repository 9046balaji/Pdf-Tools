"""
Blob Storage Utility for handling file storage in database
Provides functions to store files as binary blobs in the database
"""
import logging
from typing import Tuple, Optional
import mimetypes

logger = logging.getLogger(__name__)


class BlobStorageManager:
    """Manages file storage as binary blobs in the database"""
    
    @staticmethod
    def store_file_blob(file_path: str, max_size: int = 1024 * 1024 * 1024) -> Tuple[bytes, str, int]:
        """
        Read file from disk and prepare for blob storage
        
        Args:
            file_path: Path to file to read
            max_size: Maximum file size in bytes (default 1GB)
            
        Returns:
            Tuple of (binary_data, mime_type, file_size)
        """
        try:
            # Read file as binary
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Check file size
            file_size = len(file_data)
            if file_size > max_size:
                raise ValueError(f"File size {file_size} exceeds maximum {max_size} bytes")
            
            # Guess MIME type
            mime_type, _ = mimetypes.guess_type(file_path)
            if not mime_type:
                mime_type = 'application/octet-stream'
            
            logger.info(f"File blob prepared: {file_path}, Size: {file_size}, MIME: {mime_type}")
            return file_data, mime_type, file_size
            
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"Error reading file for blob storage: {e}")
            raise
    
    @staticmethod
    def restore_file_blob(file_blob: bytes, output_path: str) -> bool:
        """
        Write blob data from database to disk file
        
        Args:
            file_blob: Binary data from database
            output_path: Path where to write the file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not file_blob:
                logger.error("File blob is empty")
                return False
            
            # Ensure parent directory exists
            import os
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Write blob to file
            with open(output_path, 'wb') as f:
                f.write(file_blob)
            
            logger.info(f"File blob restored: {output_path}, Size: {len(file_blob)}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing file blob to disk: {e}")
            return False
    
    @staticmethod
    def can_store_as_blob(file_size: int, max_blob_size: int = 100 * 1024 * 1024) -> bool:
        """
        Check if file should be stored as blob (not too large for DB)
        
        Args:
            file_size: Size of file in bytes
            max_blob_size: Maximum size for blob storage (default 100MB for DB efficiency)
            
        Returns:
            True if file can be stored as blob, False otherwise
        """
        return file_size <= max_blob_size
    
    @staticmethod
    def get_storage_recommendation(file_size: int) -> str:
        """
        Get recommendation for storage method
        
        Args:
            file_size: Size of file in bytes
            
        Returns:
            'blob' for database storage, 'disk' for filesystem storage
        """
        # Small files (< 50MB): Use blob storage for easier backup/migration
        # Larger files: Use disk storage for better performance
        if file_size <= 50 * 1024 * 1024:  # 50MB
            return 'blob'
        else:
            return 'disk'
