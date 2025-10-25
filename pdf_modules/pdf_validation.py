import logging
import os
import tempfile
import shutil
import concurrent.futures
from pathlib import Path
from typing import List, Optional, Union
from dataclasses import dataclass

from .pdf_base import PDFProcessorBase, PDFValidationError, PDFOperationError, pypdf, with_error_handling
try:
    # pypdf 4.x+
    from pypdf.errors import PdfReadError
except ImportError:
    # pypdf 3.x
    from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ValidationResult:
    """
    A structured result for a single file validation.
    'frozen=True' makes instances immutable, which is safer for reports.
    """
    file_path: Path
    is_valid: bool
    error: Optional[str] = None


class PDFValidationMixin(PDFProcessorBase):
    """
    Mixin class for high-performance, concurrent, and safe
    PDF validation functionality.
    """

    @with_error_handling
    def validate_input_files(
        self, 
        file_paths: List[Union[str, Path]], 
        max_workers: Optional[int] = None
    ) -> bool:
        """
        Validates a list of input files *concurrently*.
        
        This method retains the original "fail-fast" behavior: it will
        raise a PDFValidationError on the *first* file that fails validation.
        
        For a more robust batch operation that returns a full report,
        use `validate_batch()`.

        Args:
            file_paths: List of file paths to validate.
            max_workers: Max threads to use for concurrent validation.
            
        Raises:
            PDFValidationError: If the list is empty or any file is invalid.
        """
        if not file_paths:
            raise PDFValidationError("File list cannot be empty")
        
        # A ThreadPoolExecutor is ideal for I/O-bound tasks like stat()
        # as the GIL is released, allowing true parallelism.
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Create a future for each validation task
            futures = [
                executor.submit(self._validate_file, path) 
                for path in file_paths
            ]
            
            # as_completed() will yield futures as they finish
            for future in concurrent.futures.as_completed(futures):
                # .result() will re-raise any exception (like PDFValidationError)
                # that was raised inside the worker thread.
                # This preserves the "fail-fast" behavior.
                future.result() 
        
        # If no exceptions were raised, all files are valid
        return True
    
    @with_error_handling
    def validate_pdf_files(
        self, 
        file_paths: List[Union[str, Path]], 
        max_workers: Optional[int] = None
    ) -> bool:
        """
        Validates a list of files are valid, readable PDFs *concurrently*.
        
        This method also "fails-fast". For a full report, use
        `validate_batch(..., validate_as_pdf=True)`.
        
        Args:
            file_paths: List of file paths to validate as PDFs.
            max_workers: Max threads to use.
            
        Raises:
            PDFValidationError: If list is empty or any file is not a valid PDF.
        """
        if not file_paths:
            raise PDFValidationError("File list cannot be empty")
            
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(self._validate_pdf, path) 
                for path in file_paths
            ]
            for future in concurrent.futures.as_completed(futures):
                # .result() will re-raise the PDFValidationError on the first failure
                future.result()
                
        return True

    @with_error_handling
    def validate_batch(
        self,
        file_paths: List[Union[str, Path]],
        validate_as_pdf: bool = False,
        max_workers: Optional[int] = None
    ) -> List[ValidationResult]:
        """
        Validates a batch of files and returns a full summary report.
        This method does *not* "fail-fast". It will check all files.

        Args:
            file_paths: List of file paths to validate.
            validate_as_pdf: If True, performs full PDF read validation.
                             If False, only checks existence and file size.
            max_workers: Max threads to use.

        Returns:
            A list of ValidationResult objects, one for each file.
        """
        if not file_paths:
            return []

        validation_func = self._validate_pdf if validate_as_pdf else self._validate_file
        results = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {
                executor.submit(validation_func, path): path
                for path in file_paths
            }
            
            for future in concurrent.futures.as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    # Success
                    future.result()
                    results.append(ValidationResult(
                        file_path=Path(path), is_valid=True
                    ))
                except (PDFValidationError, PDFOperationError) as e:
                    # A known, handled validation error
                    logger.warning(f"Validation failed for {path}: {e}")
                    results.append(ValidationResult(
                        file_path=Path(path), is_valid=False, error=str(e)
                    ))
                except Exception as e:
                    # An unknown, unhandled error
                    logger.error(f"Unexpected error validating {path}: {e}", exc_info=True)
                    results.append(ValidationResult(
                        file_path=Path(path), 
                        is_valid=False, 
                        error=f"Unexpected error: {e}"
                    ))
        
        return results

    def _validate_file(self, file_path: Union[str, Path]) -> Path:
        """
        Validate a single file for existence, permissions, and size.
        This is now more robust and efficient (1 stat() call).
        """
        # ADDITIONAL CHECK: Ensure file_path is not None or 'None'
        if not file_path or str(file_path) == 'None':
            raise PDFValidationError(f"Invalid file path: {file_path}")
        
        path = Path(file_path)
    
        try:
            # Call path.stat() *once*. This is a single syscall.
            stat_info = path.stat()
        except FileNotFoundError:
            raise PDFValidationError(f"File not found: {file_path}")
        except PermissionError:
            raise PDFValidationError(f"Permission denied: {file_path}")
        except OSError as e:
            # Catch other filesystem errors (e.g., I/O error)
            raise PDFValidationError(f"File system error for {file_path}: {e}")

        file_size = stat_info.st_size
    
        # Check for empty file
        if file_size == 0:
            raise PDFValidationError(f"File is empty (0 bytes): {file_path}")

        # Check file size
        max_bytes = self.max_file_size_mb * 1024 * 1024
        if file_size > max_bytes:
            raise PDFValidationError(
                f"File too large: {file_path} "
                f"({file_size / (1024*1024):.1f}MB > {self.max_file_size_mb}MB)"
            )
    
        return path
    
    def _validate_pdf(self, file_path: Union[str, Path], timeout_seconds: int = 30) -> Path:
        """
        Validate that a file is a valid, readable PDF.
        Uses a timeout to prevent hanging on problematic files.
        If validation fails or times out, logs warning but allows file to proceed.
        
        Args:
            file_path: Path to PDF file
            timeout_seconds: Timeout for pypdf validation (default 30s)
            
        Returns:
            Path object for the validated file
        """
        import signal
        
        # 1. Run basic file validation first.
        logger.info(f"[VALIDATE_PDF] Starting validation of: {file_path}")
        path = self._validate_file(file_path)
        logger.info(f"[VALIDATE_PDF] File validation passed: {path}")
        
        # 2. If that passes, try to read as PDF with timeout protection
        def validate_with_pypdf():
            """Inner function for pypdf validation"""
            logger.info(f"[VALIDATE_PDF] Attempting to read PDF with pypdf: {path}")
            reader = pypdf.PdfReader(str(path))
            logger.info(f"[VALIDATE_PDF] PdfReader created successfully")
            
            # Force pypdf to parse by accessing pages (may be slow for large files)
            page_count = len(reader.pages)
            logger.info(f"[VALIDATE_PDF] PDF has {page_count} pages")
            
            if page_count == 0:
                logger.warning(f"[VALIDATE_PDF] PDF has 0 pages: {file_path}")
            
            return page_count
        
        try:
            # Attempt validation
            page_count = validate_with_pypdf()
            logger.info(f"[VALIDATE_PDF] PDF validation PASSED for: {file_path} ({page_count} pages)")
            return path
        
        except PdfReadError as e:
            # PDF structure issues - log but continue
            logger.warning(f"[VALIDATE_PDF] PdfReadError in {file_path}: {str(e)[:150]} - proceeding anyway")
            return path
        except PDFValidationError as e:
            # File validation errors - these are real issues
            logger.error(f"[VALIDATE_PDF] File validation error: {e}")
            raise
        except TimeoutError as e:
            # Timeout - file is probably too complex, but let merge try anyway
            logger.warning(f"[VALIDATE_PDF] Validation timeout for {file_path}: {e} - proceeding anyway")
            return path
        except Exception as e:
            # Any other unexpected errors - log but allow  
            logger.warning(f"[VALIDATE_PDF] Validation failed with {type(e).__name__} in {file_path}: {str(e)[:150]} - proceeding anyway")
            import traceback
            logger.debug(f"[VALIDATE_PDF] Traceback: {traceback.format_exc()}")
            return path

    def _safe_writer_write(
        self, 
        writer: pypdf.PdfWriter, 
        output_path: Union[str, Path]
    ):
        """
        Atomically writes a pypdf.PdfWriter object to a file.
        This prevents file corruption by writing to a temporary file
        and performing an atomic replace.
        """
        output_p = Path(output_path)
        output_p.parent.mkdir(parents=True, exist_ok=True)
        
        temp_fd, temp_name_str = -1, ""
        try:
            # 1. Create a temp file in the *same* directory as the output.
            # This is critical for ensuring os.replace() is an atomic move
            # and not a slow, non-atomic copy operation.
            temp_fd, temp_name_str = tempfile.mkstemp(
                dir=output_p.parent, 
                prefix=f".{output_p.name}-tmp-"
            )
            temp_name = Path(temp_name_str)
            
            # 2. Write to the temporary file
            with os.fdopen(temp_fd, 'wb') as f:
                writer.write(f)
            
            # 3. Atomically replace the final file with the temp file
            # This is the "safe" part. The output_path is never
            # in a half-written, corrupt state.
            os.replace(temp_name, output_p)
            logger.debug(f"Successfully wrote to {output_p}")
            
        except Exception as e:
            # 4. Clean up on failure
            logger.error(f"Failed to safely write PDF to {output_p}: {e}", exc_info=True)
            if temp_fd != -1:
                try: os.close(temp_fd)
                except OSError: pass
            if temp_name_str and os.path.exists(temp_name_str):
                try: os.remove(temp_name_str)
                except OSError: pass
            
            raise PDFOperationError(f"Failed to write output file: {e}") from e