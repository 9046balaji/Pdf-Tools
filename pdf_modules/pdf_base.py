# --- NEW/REFACTORED Logging & Context Handling ---
# This logic replaces the flask-dependent parts.
# It should be in its own 'context.py' or at the top of this file.

import sys
import threading
import uuid
from functools import wraps
from typing import Dict, Callable, List, Optional, Any
import logging

# 1. Use threading.local() for framework-agnostic request context
_thread_local = threading.local()

def get_correlation_id() -> str:
    """Get the correlation ID for the current thread, or 'unknown'."""
    return getattr(_thread_local, 'correlation_id', 'unknown')

def set_correlation_id(correlation_id: str) -> None:
    """Set the correlation ID for the current thread."""
    _thread_local.correlation_id = correlation_id

def clear_correlation_id() -> None:
    """Clear the correlation ID from the current thread."""
    if hasattr(_thread_local, 'correlation_id'):
        del _thread_local.correlation_id

# 2. Refactored CorrelationIdFilter (no Flask dependency)
class CorrelationIdFilter(logging.Filter):
    """
    Injects the thread-local correlation_id into log records.
    """
    def filter(self, record):
        record.correlation_id = get_correlation_id()
        return True

# 3. Refactored with_error_handling (no Flask dependency)
# This decorator now *reads* context, it doesn't create it.
# The entrypoint (process_command) is responsible for setting context.
def with_error_handling(method):
    """
    Decorator for consistent error handling and logging.
    Reads correlation_id from the thread-local context.
    """
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        method_name = method.__name__
        correlation_id = get_correlation_id()
        
        try:
            # Log method start with parameters
            # (Sensitive param filtering from original code is preserved)
            params_str = ', '.join([
                f"{k}={repr(v) if len(str(v)) < 100 else f'[{len(str(v))} chars]'}" 
                for k, v in kwargs.items() 
                if not k.lower() in ('password', 'key', 'secret', 'token', 'credential')
            ])
            logger.info(
                f"Starting {method_name} with params: {params_str}",
                extra={"correlation_id": correlation_id}
            )
            
            import time
            start_time = time.time()
            
            # --- Key Change: Pass standardized args to the method ---
            # This assumes the method signature is now standardized.
            # We'll adapt this in PDFProcessorBase
            result = method(self, *args, **kwargs)
            
            execution_time = time.time() - start_time
            logger.info(
                f"Completed {method_name} successfully in {execution_time:.2f}s",
                extra={"correlation_id": correlation_id}
            )
            return result
            
        except Exception as e:
            logger.error(
                f"Error in {method_name}: {str(e)}", 
                exc_info=True,
                extra={"correlation_id": correlation_id}
            )
            
            if isinstance(e, (PDFValidationError, PDFOperationError)):
                raise
                
            message = f"{method_name} failed: {str(e)}"
            raise PDFOperationError(message) from e
            
    return wrapper

# --- Main Imports (unchanged from original) ---
import os
import io
import difflib
import tempfile
# ... (all other original imports) ...
from common.exceptions import PDFValidationError, PDFOperationError
import pypdf 
PyPDF2 = pypdf
sys.modules['PyPDF2'] = pypdf
# ... etc.

# --- Library-Safe Logger Configuration ---
# 4. Configure the *module* logger, not the root logger.
# REMOVED: logging.basicConfig(...) - This is an application concern.
logger = logging.getLogger(__name__)

# Add the filter to *this* logger.
# Note: The *application* must add a handler for this to output anything.
logger.addFilter(CorrelationIdFilter())
# Example: In your app (e.g., app.py), you would do:
# logging.basicConfig(level=logging.INFO, format='%(asctime)s... [%(correlation_id)s] ...')


# --- REFACTORED PDFProcessorBase ---

class PDFProcessorBase:
    """
    Base class for PDF processors with a decoupled and robust
    command-dispatch architecture.
    """
    
    def __init__(self, max_file_size_mb: int = 100):
        self.max_file_size_mb = max_file_size_mb
        self.progress_callback = None
        self._command_map = self._build_command_map()
        
    def _build_command_map(self) -> Dict[str, Callable]:
        """
        Builds the command map by inspecting public methods.
        This is designed to be run once at init.
        """
        command_map = {}
        for name in dir(self):
            if name.startswith('_') or name in ('process_command', '_build_command_map'):
                continue
                
            attr = getattr(self, name)
            if callable(attr):
                # Ensure the method is decorated for error handling
                if not hasattr(attr, "__wrapped__"):
                    logger.warning(
                        f"Command method '{name}' is not decorated with "
                        "@with_error_handling. Applying it automatically, but"
                        "please add it to the method definition."
                    )
                    # Dynamically wrap it, though explicit is better
                    command_map[name] = with_error_handling(attr)
                else:
                    command_map[name] = attr
                    
        return command_map
            
    @with_error_handling
    def get_available_commands(self) -> List[str]:
        """Returns a list of available command names."""
        return sorted(self._command_map.keys())

    def process_command(
        self, 
        command: str, 
        input_paths: List[str], 
        output_path: str, 
        params: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Any:
        """
        Process a PDF command with a decoupled context and
        robust dispatch logic.

        This is the main entrypoint. It is responsible for setting
        the correlation_id context for the operation.
        
        Args:
            command: Command name to execute
            input_paths: List of input file paths
            output_path: Path for the output file
            params: Command-specific parameters
            correlation_id: Optional ID for tracing. If None, one is generated.
            
        Returns:
            Result from the command method
        """
        params = params or {}
        op_correlation_id = correlation_id or str(uuid.uuid4())
        
        # --- Key Change: Set context *once* at the entrypoint ---
        set_correlation_id(op_correlation_id)
        
        try:
            logger.info(
                f"Processing command '{command}'",
                extra={"correlation_id": op_correlation_id}
            )
            
            if command not in self._command_map:
                available = ", ".join(self.get_available_commands())
                raise PDFValidationError(
                    f"Unknown command: {command}. Available commands: {available}"
                )
            
            # Get the method
            method = self._command_map[command]
            
            # --- Key Change: Standardized, generic method call ---
            # All hardcoded logic is GONE.
            # All methods now receive the same signature.
            return method(
                input_paths=input_paths, 
                output_path=output_path, 
                params=params
            )
            
        except Exception as e:
            # This is the top-level catch block for the dispatcher itself
            logger.error(
                f"Command processing failed: {str(e)}",
                exc_info=True,
                extra={"correlation_id": op_correlation_id}
            )
            # Re-raise as our custom type if it's not already
            if not isinstance(e, (PDFValidationError, PDFOperationError)):
                raise PDFOperationError(f"Command '{command}' failed: {e}") from e
            else:
                raise
        finally:
            # --- Key Change: Always clear context on exit ---
            # This prevents context from leaking to other requests
            # if the thread is reused (e.g., in a Gunicorn worker)
            clear_correlation_id()

    # --- Example of a Standardized Command Method ---
    # (This method would be in a subclass)
    
    @with_error_handling
    def merge_pdfs(
        self, 
        input_paths: List[str], 
        output_path: str, 
        params: Dict[str, Any]
    ) -> str:
        """
        Example: Merges multiple PDFs.
        Note the new standardized signature.
        """
        # --- Key Change: Input validation is now *inside* the method ---
        if not input_paths or len(input_paths) < 2:
            raise PDFValidationError("Merge command requires at least two input files.")
            
        # ... logic to validate files, e.g., self._validate_pdf(path) ...
        
        logger.info(f"Merging {len(input_paths)} files into {output_path}")
        
        merger = pypdf.PdfWriter()
        for path in input_paths:
            merger.append(path)
            
        # ... logic for self._safe_writer_write(merger, output_path) ...
        merger.write(output_path)
        merger.close()
        
        return f"Successfully merged {len(input_paths)} files to {output_path}"

    @with_error_handling
    def split_pdf(
        self, 
        input_paths: List[str], 
        output_path: str, 
        params: Dict[str, Any]
    ) -> str:
        """
        Example: Splits a single PDF.
        Note the new standardized signature.
        """
        # --- Key Change: Input validation is now *inside* the method ---
        if not input_paths or len(input_paths) != 1:
            raise PDFValidationError("Split command requires exactly one input file.")
            
        input_path = input_paths[0]
        
        # Get page range from params, e.g., pages = params.get("pages", "all")
        # ... logic to validate file, self._validate_pdf(input_path) ...

        logger.info(f"Splitting {input_path}...")
        
        # ... logic to split the PDF ...
        
        return f"Successfully split {input_path} to {output_path}"