import logging
import shutil
import subprocess
import os
import tempfile
import concurrent.futures
from pathlib import Path
from typing import Optional, List, Union, Literal, Dict
from dataclasses import dataclass, field

import pypdf
from pypdf.errors import PdfReadError

from .pdf_base import with_error_handling, PDFOperationError
from .pdf_validation import PDFValidationMixin

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PDFRepairResult:
    """Structured result for a PDF repair operation."""
    success: bool
    input_path: Path
    output_path: Optional[Path] = None
    method: str = "none"
    pages_recovered: int = 0
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None


class PDFRepairMixin(PDFValidationMixin):
    """
    Mixin class for robust PDF repair functionality.
    
    Implements a multi-strategy approach:
    1. qpdf: The industry-standard tool for structural repair (XRef, streams).
    2. pypdf: A pure-Python fallback for permissive parsing and recovery.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._qpdf_path: Optional[str] = None
        self._qpdf_checked: bool = False

    def _find_qpdf(self) -> Optional[str]:
        """Finds the 'qpdf' executable in the system PATH, caching the result."""
        if self._qpdf_checked:
            return self._qpdf_path
        
        self._qpdf_checked = True
        self._qpdf_path = shutil.which('qpdf')
        
        if not self._qpdf_path:
             # Handle Windows .exe case explicitly if not in PATH_EXT
            self._qpdf_path = shutil.which('qpdf.exe')
            
        if self._qpdf_path:
            logger.info(f"Found qpdf executable at: {self._qpdf_path}")
        else:
            logger.info(
                "'qpdf' executable not found in PATH. "
                "Repair will use pypdf-only fallback."
            )
        return self._qpdf_path

    def _safe_writer_write(self, writer: pypdf.PdfWriter, output_path: Path) -> None:
        """
        Atomically writes a PdfWriter to a file.
        
        Writes to a temporary file in the same directory and then performs
        an atomic 'os.replace()' to prevent file corruption on failure.
        """
        temp_fd, temp_name = -1, ""
        try:
            # Create temp file in the same directory as the output
            # This ensures os.replace() is an atomic move, not a copy.
            temp_dir = output_path.parent
            temp_fd, temp_name_str = tempfile.mkstemp(
                dir=temp_dir, 
                prefix=f".{output_path.name}-tmp-"
            )
            temp_name = Path(temp_name_str)
            
            with os.fdopen(temp_fd, 'wb') as f:
                writer.write(f)
            
            # Atomically replace the target file
            os.replace(temp_name, output_path)
            
        except Exception as e:
            # Cleanup temp file on failure
            if temp_fd != -1:
                try:
                    os.close(temp_fd) # Ensure file is closed before removing
                except OSError:
                    pass 
            if temp_name and os.path.exists(temp_name):
                try:
                    os.remove(temp_name)
                except OSError as oe:
                    logger.error(f"Failed to clean up temp file {temp_name}: {oe}")
            raise PDFOperationError(f"Failed to write repaired PDF: {e}") from e

    def _repair_with_qpdf(
        self, 
        input_p: Path, 
        output_p: Path, 
        qpdf_path: str, 
        timeout: int
    ) -> PDFRepairResult:
        """Attempts repair using the qpdf external binary."""
        warnings = []
        qpdf_args = [
            qpdf_path,
            '--repair',
            # '--empty' creates a 0-page file if all content is lost
            # This is better than a non-zero exit code for unrecoverable files.
            '--empty', 
            '--', # Signal end of options, start of filenames
            str(input_p),
            str(output_p)
        ]
        
        try:
            result = subprocess.run(
                qpdf_args, 
                capture_output=True, 
                stderr=subprocess.STDOUT, 
                timeout=timeout,
                check=False # We must check returncode manually
            )
            
            stdout = result.stdout.decode('utf-8', 'ignore')
            if stdout:
                for line in stdout.splitlines():
                    if "warning" in line.lower():
                        warnings.append(f"qpdf: {line.strip()}")

            # qpdf exit code 0 = success, 3 = success (completed with warnings)
            if result.returncode not in (0, 3):
                err = (f"qpdf failed (code {result.returncode}). "
                       f"Output: {stdout[:250]}...")
                return PDFRepairResult(False, input_p, method="qpdf", 
                                       error=err, warnings=warnings)
            
            # Validate qpdf output
            try:
                reader = pypdf.PdfReader(output_p, strict=False)
                pages = len(reader.pages)
                if pages == 0 and not any("0-page" in w for w in warnings):
                     warnings.append("qpdf created a 0-page PDF. Input may be unrecoverable.")
                return PDFRepairResult(True, input_p, output_p, "qpdf", pages, warnings)
            except Exception as e:
                err = f"qpdf succeeded but output file is unreadable by pypdf: {e}"
                return PDFRepairResult(False, input_p, method="qpdf", error=err, warnings=warnings)

        except subprocess.TimeoutExpired:
            err = f"qpdf timed out after {timeout}s."
            return PDFRepairResult(False, input_p, method="qpdf", error=err)
        except Exception as e:
            err = f"qpdf subprocess failed unexpectedly: {e}"
            return PDFRepairResult(False, input_p, method="qpdf", error=err)

    def _repair_with_pypdf(
        self, 
        input_p: Path, 
        output_p: Path, 
        initial_warnings: List[str]
    ) -> PDFRepairResult:
        """Attempts repair using pypdf's strict=False mode."""
        warnings = initial_warnings.copy()
        pages_recovered = 0
        
        try:
            reader = pypdf.PdfReader(input_p, strict=False)
        except PdfReadError as e:
            err = f"pypdf failed to read file (PdfReadError): {e}"
            return PDFRepairResult(False, input_p, method="pypdf", error=err, warnings=warnings)
        except Exception as e:
            err = f"pypdf failed on open (may be too corrupt): {e}"
            return PDFRepairResult(False, input_p, method="pypdf", error=err, warnings=warnings)

        writer = pypdf.PdfWriter()
        
        # 1. Recover Pages
        for page_num, page in enumerate(reader.pages):
            try:
                writer.add_page(page)
                pages_recovered += 1
            except Exception as pe:
                warnings.append(f"Skipping unrecoverable page {page_num + 1}: {pe}")
        
        if pages_recovered == 0 and len(reader.pages) > 0:
             warnings.append("pypdf read pages but failed to recover any.")

        # 2. Recover Metadata
        if reader.metadata:
            writer.add_metadata(reader.metadata)

        # 3. Recover Attachments (pypdf 4.x+ API)
        if hasattr(reader, 'attachments'):
            for name_obj, data_list in reader.attachments.items():
                try:
                    # pypdf 4.x returns a list of file-like objects
                    writer.add_attachment(name_obj, data_list[0].get_object().get_data())
                except Exception as ae:
                    warnings.append(f"Failed to recover attachment '{name_obj}': {ae}")
        
        if pages_recovered == 0:
            return PDFRepairResult(
                False, input_p, method="pypdf", 
                error="pypdf fallback failed: No pages were recoverable.",
                warnings=warnings
            )

        # 4. Write the file atomically
        try:
            self._safe_writer_write(writer, output_p)
        except PDFOperationError as e:
             return PDFRepairResult(False, input_p, method="pypdf", error=str(e), warnings=warnings)

        # 5. Post-validation (as in original)
        try:
            val_reader = pypdf.PdfReader(output_p, strict=True)
            if len(val_reader.pages) != pages_recovered:
                warnings.append(f"Post-repair validation: strict read found {len(val_reader.pages)} pages, but recovered {pages_recovered}.")
        except Exception as ve:
            warnings.append(f"Post-repair strict validation failed (output may still be unstable): {ve}")

        return PDFRepairResult(True, input_p, output_p, "pypdf", pages_recovered, warnings)

    @with_error_handling
    def repair_pdf(
        self, 
        input_path: Union[str, Path], 
        output_path: Union[str, Path],
        strategy: Literal["auto", "qpdf_only", "pypdf_only"] = "auto",
        qpdf_timeout: int = 300
    ) -> PDFRepairResult:
        """
        Repair a corrupted PDF using the best available strategy.

        Args:
            input_path: Path to the PDF file to repair.
            output_path: Path where the repaired PDF should be saved.
            strategy:
                'auto': (Default) Try qpdf first, fall back to pypdf.
                'qpdf_only': Only use qpdf. Fail if not found.
                'pypdf_only': Only use the pypdf fallback.
            qpdf_timeout: Max seconds to allow the qpdf subprocess to run.

        Returns:
            A PDFRepairResult object detailing the operation.
        """
        input_p = Path(input_path)
        output_p = Path(output_path)
        
        try:
            # We don't validate as PDF, just that the file exists and is readable
            self._validate_file(input_p) 
        except Exception as e:
             return PDFRepairResult(False, input_p, error=f"Input file validation failed: {e}")

        output_p.parent.mkdir(parents=True, exist_ok=True)
        
        qpdf_path = self._find_qpdf()
        result: Optional[PDFRepairResult] = None
        
        # Strategy 1: Try qpdf
        if strategy in ("auto", "qpdf_only") and qpdf_path:
            result = self._repair_with_qpdf(input_p, output_p, qpdf_path, qpdf_timeout)
            if result.success:
                return result # Success! We are done.
        
        # Strategy 2: Fallback to pypdf
        if strategy in ("auto", "pypdf_only") and (not result or not result.success):
            qpdf_warnings = result.warnings if result else []
            if not qpdf_path and strategy == "auto":
                 qpdf_warnings.append("qpdf not found in PATH, using pypdf fallback.")

            result = self._repair_with_pypdf(input_p, output_p, qpdf_warnings)
            if result.success:
                return result
                
        # Strategy 3: Handle failures based on strategy
        if strategy == "qpdf_only":
            if not qpdf_path:
                return PDFRepairResult(False, input_p, method="qpdf_only", error="qpdf executable not found in PATH.")
            return result  # Return the failed qpdf result
        
        if strategy == "pypdf_only":
            return result # Return the failed pypdf result
        
        # If strategy is 'auto', 'result' holds the failed pypdf attempt
        return result or PDFRepairResult(False, input_p, error="Unknown repair failure.")

    def repair_batch_pdf(
        self,
        file_map: Dict[Union[str, Path], Union[str, Path]],
        strategy: Literal["auto", "qpdf_only", "pypdf_only"] = "auto",
        qpdf_timeout: int = 300,
        max_workers: Optional[int] = None
    ) -> Dict[Path, PDFRepairResult]:
        """
        Repairs a batch of PDFs in parallel using a ThreadPoolExecutor.
        
        A ThreadPool is used because 'qpdf' is an external process,
        making the operation I/O-bound (waiting for the process) and
        releasing the GIL.

        Args:
            file_map: A dictionary mapping {input_path: output_path}.
            strategy: The repair strategy to apply to all files.
            qpdf_timeout: Timeout *per file* for the qpdf subprocess.
            max_workers: Max number of threads to spawn.

        Returns:
            A dictionary mapping {input_path (as Path): PDFRepairResult}.
        """
        results: Dict[Path, PDFRepairResult] = {}
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Map futures to their original input path
            future_to_input = {
                executor.submit(
                    self.repair_pdf, 
                    in_path, 
                    out_path, 
                    strategy=strategy, 
                    qpdf_timeout=qpdf_timeout
                ): Path(in_path)
                for in_path, out_path in file_map.items()
            }
            
            for future in concurrent.futures.as_completed(future_to_input):
                input_p = future_to_input[future]
                try:
                    results[input_p] = future.result()
                except Exception as e:
                    # This catches failures in @with_error_handling
                    logger.error(f"Catastrophic failure in repair worker for {input_p}: {e}", exc_info=True)
                    results[input_p] = PDFRepairResult(False, input_p, error=f"Worker process failed: {e}")
            
        return results