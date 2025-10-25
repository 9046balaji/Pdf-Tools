import os
import shutil
import subprocess
import math
import logging
from pathlib import Path
from typing import Optional, List
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

def allowed_file(filename, allowed_extensions):
    """Check if a file has an allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def _ensure_tool_on_path(tool_name: str) -> bool:
    """Return True if tool is discoverable on PATH via shutil.which."""
    return shutil.which(tool_name) is not None

def _run_cmd(cmd, cwd=None, timeout=300):
    """Run cmd (list), return dict {rc,stdout,stderr} - never raise."""
    try:
        proc = subprocess.run(cmd, check=False, capture_output=True, text=True, cwd=cwd, timeout=timeout)
        return {"rc": proc.returncode, "stdout": proc.stdout or "", "stderr": proc.stderr or ""}
    except Exception as e:
        return {"rc": -1, "stdout": "", "stderr": str(e)}

def format_bytes(bytes, decimals=2):
    if bytes == 0:
        return '0 Bytes'
    k = 1024
    dm = decimals if decimals >= 0 else 0
    sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB']
    i = int(math.floor(math.log(bytes) / math.log(k)))
    return f"{round(bytes / math.pow(k, i), dm)} {sizes[i]}"

def get_upload_path(filename, upload_folder='uploads'):
    """Get the absolute path for an uploaded file"""
    # Ensure folder exists
    os.makedirs(upload_folder, exist_ok=True)
    return os.path.abspath(os.path.join(upload_folder, filename))

def get_processed_path(filename, processed_folder='processed'):
    """Get the absolute path for a processed file"""
    # Ensure folder exists
    os.makedirs(processed_folder, exist_ok=True)
    return os.path.abspath(os.path.join(processed_folder, filename))

def get_env(key, default=None):
    """
    Get environment variable value.
    
    Args:
        key (str): Environment variable name
        default (str): Default value if variable is not set
        
    Returns:
        str: Environment variable value or default
    """
    return os.environ.get(key, default)

# Encryption functions for sensitive data
def get_encryption_key():
    """Get the encryption key from environment variables."""
    key = os.environ.get('FIELD_ENCRYPTION_KEY')
    if not key:
        raise ValueError("FIELD_ENCRYPTION_KEY environment variable not set.")
    return key.encode()

def encrypt_data(data: str) -> str:
    """Encrypts a string."""
    if not data:
        return None
    key = get_encryption_key()
    cipher_suite = Fernet(key)
    return cipher_suite.encrypt(data.encode()).decode('utf-8')

def decrypt_data(encrypted_data: str) -> str:
    """Decrypts a string."""
    if not encrypted_data:
        return None
    key = get_encryption_key()
    cipher_suite = Fernet(key)
    return cipher_suite.decrypt(encrypted_data.encode()).decode('utf-8')


# ============================================================================
# Additional Helper Functions for Code Deduplication
# ============================================================================

def read_text_file_with_fallback(
    file_path: Path,
    encodings: Optional[List[str]] = None,
    default_encoding: str = 'utf-8'
) -> str:
    """
    Read text file with automatic encoding fallback.
    
    Args:
        file_path: Path to the file to read
        encodings: List of encodings to try in order (default: ['utf-8', 'latin-1'])
        default_encoding: Default encoding to use first
        
    Returns:
        File contents as string
        
    Raises:
        UnicodeDecodeError: If all encodings fail
        FileNotFoundError: If file doesn't exist
    """
    if encodings is None:
        encodings = [default_encoding, 'latin-1', 'cp1252', 'iso-8859-1']
    else:
        # Ensure default_encoding is first if not already present
        if default_encoding not in encodings:
            encodings = [default_encoding] + encodings
    
    file_path = Path(file_path)
    
    for encoding in encodings:
        try:
            logger.debug(f"Attempting to read file with encoding: {encoding}")
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            logger.info(f"Successfully read file {file_path.name} with encoding {encoding}")
            return content
        except (UnicodeDecodeError, LookupError) as e:
            logger.debug(f"Failed to read with {encoding}: {e}")
            continue
    
    # If all encodings fail, try with errors='replace'
    logger.warning(f"All encodings failed for {file_path.name}, using utf-8 with error replacement")
    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
        return f.read()


# Import unified progress tracking from common.progress
# These re-exports maintain backwards compatibility with existing code
from common.progress import (
    progress_callback_safe,
    ProgressContext,
    ProgressTracker,
    ProgressUpdate,
    ProgressStatus,
    ProgressCallback,
    SimpleProgressCallback,
    CollectingProgressCallback,
    MultiProgressCallback,
    get_global_tracker,
    set_global_callback,
)

# Maintain backwards compatibility by keeping the old exports
__all__ = [
    'progress_callback_safe',
    'ProgressContext',
    'ProgressTracker',
    'ProgressUpdate',
    'ProgressStatus',
    'ProgressCallback',
    'SimpleProgressCallback',
    'CollectingProgressCallback',
    'MultiProgressCallback',
    'get_global_tracker',
    'set_global_callback',
]
