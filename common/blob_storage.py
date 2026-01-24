"""
Blob Storage Utility for handling file storage in database
Provides functions to store files as binary blobs in the database
with optional compression support for efficient storage.
"""
import logging
import zlib
import struct
from typing import Tuple, Optional, NamedTuple
from dataclasses import dataclass
import mimetypes
from enum import Enum

logger = logging.getLogger(__name__)


class StorageMethod(str, Enum):
    """Storage method for files"""
    BLOB = "blob"          # Store as binary blob in database
    DISK = "disk"          # Store on filesystem
    BLOB_COMPRESSED = "blob_compressed"  # Compressed blob in database


@dataclass
class StorageResult:
    """Result of a storage operation"""
    success: bool
    method: StorageMethod
    original_size: int
    stored_size: int
    compression_ratio: float  # 0.0-1.0, where 0.5 means 50% of original size
    mime_type: str
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'method': self.method.value,
            'original_size': self.original_size,
            'stored_size': self.stored_size,
            'compression_ratio': self.compression_ratio,
            'mime_type': self.mime_type,
            'error': self.error
        }


class CompressionHeader(NamedTuple):
    """Header for compressed blobs to enable decompression"""
    magic: bytes  # b'ZLIB' to identify compressed blobs
    original_size: int
    compression_level: int


# Magic bytes to identify compressed blobs
COMPRESSION_MAGIC = b'ZLIB'
HEADER_FORMAT = '<4sIB'  # 4-byte magic, 4-byte original size, 1-byte compression level
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


class BlobStorageManager:
    """
    Manages file storage as binary blobs in the database.
    
    Enhanced with:
    - Automatic zlib compression for efficient storage
    - Transparent decompression on retrieval
    - Configurable compression levels
    - Storage method recommendations based on file type and size
    """
    
    # File types that don't compress well (already compressed formats)
    NON_COMPRESSIBLE_TYPES = {
        'application/pdf',  # PDFs are usually already compressed
        'image/jpeg',
        'image/png',
        'image/gif',
        'image/webp',
        'video/mp4',
        'video/mpeg',
        'audio/mpeg',
        'audio/mp3',
        'application/zip',
        'application/x-rar-compressed',
        'application/gzip',
        'application/x-7z-compressed',
    }
    
    @staticmethod
    def compress_data(data: bytes, level: int = 6) -> bytes:
        """
        Compress data with zlib and add header for identification.
        
        Args:
            data: Binary data to compress
            level: Compression level 1-9 (1=fastest, 9=best compression)
            
        Returns:
            Compressed data with header
        """
        compressed = zlib.compress(data, level)
        header = struct.pack(HEADER_FORMAT, COMPRESSION_MAGIC, len(data), level)
        return header + compressed
    
    @staticmethod
    def decompress_data(data: bytes) -> bytes:
        """
        Decompress data if it has a compression header.
        
        Args:
            data: Potentially compressed binary data
            
        Returns:
            Decompressed data (or original if not compressed)
        """
        if len(data) < HEADER_SIZE:
            return data
        
        # Check for compression magic
        magic = data[:4]
        if magic != COMPRESSION_MAGIC:
            # Not compressed, return as-is
            return data
        
        # Parse header and decompress
        header = struct.unpack(HEADER_FORMAT, data[:HEADER_SIZE])
        original_size = header[1]
        compressed_data = data[HEADER_SIZE:]
        
        decompressed = zlib.decompress(compressed_data)
        
        if len(decompressed) != original_size:
            logger.warning(f"Decompressed size mismatch: expected {original_size}, got {len(decompressed)}")
        
        return decompressed
    
    @staticmethod
    def is_compressed(data: bytes) -> bool:
        """Check if data has compression header."""
        return len(data) >= HEADER_SIZE and data[:4] == COMPRESSION_MAGIC
    
    @classmethod
    def should_compress(cls, mime_type: str, file_size: int) -> bool:
        """
        Determine if a file should be compressed based on MIME type.
        
        Args:
            mime_type: MIME type of the file
            file_size: Size of file in bytes
            
        Returns:
            True if compression is recommended
        """
        # Don't compress small files (overhead not worth it)
        if file_size < 1024:  # 1KB
            return False
        
        # Don't compress already-compressed formats
        if mime_type in cls.NON_COMPRESSIBLE_TYPES:
            return False
        
        return True
    
    @classmethod
    def store_file_blob(
        cls,
        file_path: str, 
        max_size: int = 1024 * 1024 * 1024,
        compress: bool = True,
        compression_level: int = 6
    ) -> Tuple[bytes, str, int, StorageResult]:
        """
        Read file from disk and prepare for blob storage with optional compression.
        
        Args:
            file_path: Path to file to read
            max_size: Maximum file size in bytes (default 1GB)
            compress: Whether to apply compression (default True)
            compression_level: Compression level 1-9 (default 6 balanced)
            
        Returns:
            Tuple of (binary_data, mime_type, file_size, StorageResult)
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
            
            # Apply compression if appropriate
            stored_data = file_data
            method = StorageMethod.BLOB
            
            if compress and cls.should_compress(mime_type, file_size):
                compressed_data = cls.compress_data(file_data, compression_level)
                
                # Only use compression if it actually reduced size
                if len(compressed_data) < file_size:
                    stored_data = compressed_data
                    method = StorageMethod.BLOB_COMPRESSED
                    logger.info(f"Compressed {file_path}: {file_size} -> {len(compressed_data)} bytes ({len(compressed_data)/file_size*100:.1f}%)")
            
            stored_size = len(stored_data)
            compression_ratio = stored_size / file_size if file_size > 0 else 1.0
            
            result = StorageResult(
                success=True,
                method=method,
                original_size=file_size,
                stored_size=stored_size,
                compression_ratio=compression_ratio,
                mime_type=mime_type
            )
            
            logger.info(f"File blob prepared: {file_path}, Original: {file_size}, Stored: {stored_size}, MIME: {mime_type}")
            return stored_data, mime_type, file_size, result
            
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"Error reading file for blob storage: {e}")
            raise
    
    @classmethod
    def restore_file_blob(cls, file_blob: bytes, output_path: str) -> bool:
        """
        Write blob data from database to disk file, auto-decompressing if needed.
        
        Args:
            file_blob: Binary data from database (possibly compressed)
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
            
            # Auto-decompress if needed
            original_data = cls.decompress_data(file_blob)
            
            # Write blob to file
            with open(output_path, 'wb') as f:
                f.write(original_data)
            
            was_compressed = cls.is_compressed(file_blob)
            if was_compressed:
                logger.info(f"File blob restored (decompressed): {output_path}, Stored: {len(file_blob)}, Restored: {len(original_data)}")
            else:
                logger.info(f"File blob restored: {output_path}, Size: {len(original_data)}")
            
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
    def get_storage_recommendation(file_size: int) -> StorageMethod:
        """
        Get recommendation for storage method
        
        Args:
            file_size: Size of file in bytes
            
        Returns:
            StorageMethod enum value
        """
        # Small files (< 50MB): Use blob storage for easier backup/migration
        # Larger files: Use disk storage for better performance
        if file_size <= 50 * 1024 * 1024:  # 50MB
            return StorageMethod.BLOB_COMPRESSED
        else:
            return StorageMethod.DISK
    
    @classmethod
    def get_compression_stats(cls, file_blob: bytes) -> dict:
        """
        Get compression statistics for a stored blob.
        
        Args:
            file_blob: Stored blob data
            
        Returns:
            Dictionary with compression info
        """
        if not cls.is_compressed(file_blob):
            return {
                'compressed': False,
                'stored_size': len(file_blob),
                'original_size': len(file_blob),
                'savings_percent': 0.0
            }
        
        header = struct.unpack(HEADER_FORMAT, file_blob[:HEADER_SIZE])
        original_size = header[1]
        compression_level = header[2]
        stored_size = len(file_blob)
        
        return {
            'compressed': True,
            'stored_size': stored_size,
            'original_size': original_size,
            'compression_level': compression_level,
            'savings_percent': (1 - stored_size / original_size) * 100 if original_size > 0 else 0.0
        }
