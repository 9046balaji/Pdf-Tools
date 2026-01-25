"""
File Compression Utilities for PDF Tools Application
Provides compression and decompression for file storage optimization
"""

import zlib
import gzip
import logging
from io import BytesIO


# Compression level (1-9, where 9 is maximum compression)
COMPRESSION_LEVEL = 6

# Magic bytes to identify compressed files
COMPRESSION_MARKER = b'PDFTOOLS_COMPRESSED_V1:'


def compress_file_data(data: bytes) -> bytes:
    """
    Compress file data using zlib compression.
    
    Args:
        data: Raw file bytes
        
    Returns:
        Compressed bytes with compression marker prefix
    """
    if not data:
        return data
    
    try:
        # Compress using zlib
        compressed = zlib.compress(data, COMPRESSION_LEVEL)
        
        # Add marker to identify compressed data
        result = COMPRESSION_MARKER + compressed
        
        # Calculate compression ratio
        original_size = len(data)
        compressed_size = len(result)
        ratio = (1 - compressed_size / original_size) * 100 if original_size > 0 else 0
        
        logging.info(f"File compression: {original_size} -> {compressed_size} bytes ({ratio:.1f}% reduction)")
        
        return result
    except Exception as e:
        logging.error(f"Compression failed: {e}")
        # Return original data if compression fails
        return data


def decompress_file_data(data: bytes) -> bytes:
    """
    Decompress file data if it was compressed.
    
    Args:
        data: Potentially compressed file bytes
        
    Returns:
        Original uncompressed file bytes
    """
    if not data:
        return data
    
    try:
        # Check if data has compression marker
        if data.startswith(COMPRESSION_MARKER):
            # Extract compressed data after marker
            compressed_data = data[len(COMPRESSION_MARKER):]
            
            # Decompress using zlib
            decompressed = zlib.decompress(compressed_data)
            
            logging.info(f"File decompression: {len(data)} -> {len(decompressed)} bytes")
            
            return decompressed
        else:
            # Data was not compressed, return as-is
            return data
    except zlib.error as e:
        logging.error(f"Decompression failed (zlib error): {e}")
        # Return original data if decompression fails
        return data
    except Exception as e:
        logging.error(f"Decompression failed: {e}")
        return data


def is_compressed(data: bytes) -> bool:
    """
    Check if file data is compressed.
    
    Args:
        data: File bytes
        
    Returns:
        True if data appears to be compressed
    """
    if not data:
        return False
    return data.startswith(COMPRESSION_MARKER)


def compress_file_on_disk(input_path: str, output_path: str = None) -> str:
    """
    Compress a file from disk.
    
    Args:
        input_path: Path to the file to compress
        output_path: Optional output path (defaults to input_path + '.compressed')
        
    Returns:
        Path to the compressed file
    """
    if output_path is None:
        output_path = input_path + '.compressed'
    
    try:
        with open(input_path, 'rb') as f:
            data = f.read()
        
        compressed = compress_file_data(data)
        
        with open(output_path, 'wb') as f:
            f.write(compressed)
        
        return output_path
    except Exception as e:
        logging.error(f"Failed to compress file on disk: {e}")
        raise


def decompress_file_on_disk(input_path: str, output_path: str = None) -> str:
    """
    Decompress a file from disk.
    
    Args:
        input_path: Path to the compressed file
        output_path: Optional output path (defaults to input_path without '.compressed')
        
    Returns:
        Path to the decompressed file
    """
    if output_path is None:
        if input_path.endswith('.compressed'):
            output_path = input_path[:-11]
        else:
            output_path = input_path + '.decompressed'
    
    try:
        with open(input_path, 'rb') as f:
            data = f.read()
        
        decompressed = decompress_file_data(data)
        
        with open(output_path, 'wb') as f:
            f.write(decompressed)
        
        return output_path
    except Exception as e:
        logging.error(f"Failed to decompress file on disk: {e}")
        raise


def get_compression_stats(original_size: int, compressed_size: int) -> dict:
    """
    Calculate compression statistics.
    
    Args:
        original_size: Original file size in bytes
        compressed_size: Compressed file size in bytes
        
    Returns:
        Dictionary with compression statistics
    """
    if original_size == 0:
        return {
            'original_size': 0,
            'compressed_size': 0,
            'ratio': 0,
            'savings_bytes': 0,
            'savings_percent': 0
        }
    
    savings_bytes = original_size - compressed_size
    savings_percent = (savings_bytes / original_size) * 100
    ratio = compressed_size / original_size
    
    return {
        'original_size': original_size,
        'compressed_size': compressed_size,
        'ratio': ratio,
        'savings_bytes': savings_bytes,
        'savings_percent': savings_percent
    }
