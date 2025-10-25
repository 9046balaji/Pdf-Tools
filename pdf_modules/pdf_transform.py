import logging
import subprocess
import shutil
import os
import tempfile
import asyncio
from concurrent.futures import ProcessPoolExecutor, TimeoutError as FutureTimeoutError
from pathlib import Path
from typing import Optional, List, Union, Literal, Dict, TypeAlias
from dataclasses import dataclass, field
from io import BytesIO

import pypdf
from pypdf.errors import PdfReadError
from PIL import Image

# Assuming these are in the imported base classes
from .pdf_base import with_error_handling, PDFOperationError, PDFValidationError
from .pdf_validation import PDFValidationMixin

logger = logging.getLogger(__name__)

# --- Type Aliases for Clarity ---

CompressionLevel: TypeAlias = Literal[
    'high_quality', 'balanced', 'smallest_file', 'optimize_only'
]
CompressionStrategy: TypeAlias = Literal['auto', 'ghostscript', 'pypdf']
PathOrStr: TypeAlias = Union[str, Path]


# --- Structured Data Responses ---

@dataclass(frozen=True)
class RotationResult:
    """A structured result for a PDF rotation operation."""
    success: bool
    input_path: Path
    output_path: Optional[Path] = None
    pages_spec: Optional[List[int]] = None # The user's requested pages
    rotation_angle: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to a JSON-serializable dictionary."""
        return {
            'success': self.success,
            'input_path': str(self.input_path),
            'output_path': str(self.output_path) if self.output_path else None,
            'pages_spec': self.pages_spec,
            'rotation_angle': self.rotation_angle,
            'error': self.error
        }

@dataclass(frozen=True)
class CompressionResult:
    """A structured result for a PDF compression operation."""
    success: bool
    input_path: Path
    method_used: Literal["ghostscript", "pypdf", "none"]
    original_size: int = 0
    compressed_size: int = 0
    output_path: Optional[Path] = None
    error: Optional[str] = None
    # NEW: Added warnings for non-fatal errors
    warnings: List[str] = field(default_factory=list, compare=False)

    @property
    def reduction_percent(self) -> float:
        if self.original_size > 0 and self.success:
            return (1.0 - (self.compressed_size / self.original_size)) * 100.0
        return 0.0
    
    def to_dict(self) -> Dict:
        """Convert to a JSON-serializable dictionary."""
        return {
            'success': self.success,
            'input_path': str(self.input_path),
            'method_used': self.method_used,
            'original_size': self.original_size,
            'compressed_size': self.compressed_size,
            'output_path': str(self.output_path) if self.output_path else None,
            'error': self.error,
            'warnings': self.warnings,
            'reduction_percent': self.reduction_percent
        }

# --- Static Workers (for ProcessPoolExecutor) ---
# These remain unchanged, as they are pickleable and self-contained.
# Their broad exception handling is acceptable as they must
# serialize their entire result (including errors) back to the
# parent process.

def _rotate_worker_static(
    input_path_str: str,
    output_path_str: str,
    rotation: int,
    pages: Optional[List[int]]
) -> RotationResult:
    """Static worker to rotate a PDF (CPU/GIL-bound)."""
    input_p = Path(input_path_str)
    output_p = Path(output_path_str)
    
    try:
        # Added specific error catching
        reader = pypdf.PdfReader(input_p)
        writer = pypdf.PdfWriter()

        for i, page in enumerate(reader.pages):
            page_num = i + 1  # 1-indexed
            if pages is None or page_num in pages:
                page.rotate(rotation)
            writer.add_page(page)
        
        # Atomic write
        with tempfile.NamedTemporaryFile(dir=output_p.parent, delete=False) as temp_file:
            writer.write(temp_file)
            temp_file_path = temp_file.name
        
        os.replace(temp_file_path, output_p)
        
        return RotationResult(
            success=True,
            input_path=input_p,
            output_path=output_p,
            pages_spec=pages,
            rotation_angle=rotation
        )
    except PdfReadError as e:
        return RotationResult(
            success=False, input_path=input_p,
            rotation_angle=rotation, error=f"PDF Read Error: {e}"
        )
    except Exception as e:
        return RotationResult(
            success=False,
            input_path=input_p,
            rotation_angle=rotation,
            error=f"Rotation worker failed: {e}"
        )

def _pypdf_optimize_worker_static(
    input_path_str: str,
    output_path_str: str
) -> CompressionResult:
    """
    Static worker for fast, LOSSLESS pypdf optimization.
    This is for the 'optimize_only' level.
    """
    input_p = Path(input_path_str)
    output_p = Path(output_path_str)
    original_size = 0

    try:
        original_size = input_p.stat().st_size
        reader = pypdf.PdfReader(input_p)
        writer = pypdf.PdfWriter()

        for page in reader.pages:
            writer.add_page(page, indirect=True)

        writer.add_metadata(reader.metadata)
        
        with tempfile.NamedTemporaryFile(dir=output_p.parent, delete=False) as temp_file:
            writer.write(temp_file)
            temp_file_path = temp_file.name
        
        os.replace(temp_file_path, output_p)
        
        compressed_size = output_p.stat().st_size
        return CompressionResult(
            success=True, input_path=input_p, output_path=output_p,
            method_used="pypdf", original_size=original_size,
            compressed_size=compressed_size
        )
    except PdfReadError as e:
        return CompressionResult(
            success=False, input_path=input_p, method_used="pypdf",
            original_size=original_size, error=f"PyPDF Optimize Read Error: {e}"
        )
    except Exception as e:
        return CompressionResult(
            success=False, input_path=input_p, method_used="pypdf",
            original_size=original_size, error=f"PyPDF optimize-only failed: {e}"
        )


def _pypdf_compress_worker_static(
    input_path_str: str,
    output_path_str: str,
    compression_level: CompressionLevel
) -> CompressionResult:
    """
    Static worker to LOSSY compress a PDF using the advanced PyPDF/Pillow method.
    This is CPU/GIL-bound and MUST be run in a ProcessPool.
    """
    input_p = Path(input_path_str)
    output_p = Path(output_path_str)
    original_size = 0
    warnings: List[str] = [] # NEW: Capture warnings

    try:
        original_size = input_p.stat().st_size
        reader = pypdf.PdfReader(input_p)
        writer = pypdf.PdfWriter()
        image_cache = {}  # {hash: replaced_image_object}
        
        for page_idx, page in enumerate(reader.pages):
            try:
                page.compress_content_streams()
                
                for img_idx, img in enumerate(page.images):
                    try:
                        if not hasattr(img, 'image'):
                            continue 

                        img_pil = img.image
                        width, height = img_pil.size
                        max_dim = None
                        
                        if compression_level == 'smallest_file': max_dim = 800
                        elif compression_level == 'balanced': max_dim = 1200
                        
                        if max_dim and max(width, height) > max_dim:
                            scale = max_dim / max(width, height)
                            new_size = (int(width * scale), int(height * scale))
                            img_pil = img_pil.resize(new_size, Image.Resampling.LANCZOS)
                        
                        img_hash = hash(img_pil.tobytes())
                        
                        if img_hash in image_cache:
                            img.replace(image_cache[img_hash])
                            continue
                            
                        img_buffer = BytesIO()
                        save_kwargs = {'optimize': True}
                        img_format = "JPEG"
                        
                        if compression_level == 'smallest_file':
                            save_kwargs['quality'] = 70
                        elif compression_level == 'balanced':
                            save_kwargs['quality'] = 80
                        else: # 'high_quality'
                            save_kwargs['quality'] = 95
                            
                        if "transparency" in img_pil.info or img_pil.mode == "RGBA":
                            img_format = "PNG"
                            save_kwargs.pop('quality', None)
                        else:
                            if img_pil.mode != "RGB":
                                img_pil = img_pil.convert("RGB")
                        
                        img_pil.save(img_buffer, format=img_format, **save_kwargs)
                        img_buffer.seek(0)
                        
                        new_img_obj = img.replace(img_buffer)
                        image_cache[img_hash] = new_img_obj

                    except Exception as img_e:
                        # NEW: Log and append warning instead of just logging
                        warn_msg = f"Page {page_idx+1}, Image {img_idx}: Failed to compress: {img_e}"
                        logger.warning(warn_msg)
                        warnings.append(warn_msg)
                
                writer.add_page(page)
            except Exception as page_e:
                warn_msg = f"Page {page_idx+1}: Skipping optimization due to error: {page_e}"
                logger.warning(warn_msg)
                warnings.append(warn_msg)
                writer.add_page(reader.pages[page_idx])

        # Atomic write
        with tempfile.NamedTemporaryFile(dir=output_p.parent, delete=False) as temp_file:
            writer.write(temp_file)
            temp_file_path = temp_file.name
        
        os.replace(temp_file_path, output_p)
        
        compressed_size = output_p.stat().st_size
        return CompressionResult(
            success=True, input_path=input_p, output_path=output_p,
            method_used="pypdf", original_size=original_size,
            compressed_size=compressed_size, warnings=warnings # NEW
        )
    except PdfReadError as e:
         return CompressionResult(
            success=False, input_path=input_p, method_used="pypdf",
            original_size=original_size, error=f"PyPDF Compress Read Error: {e}",
            warnings=warnings
        )
    except Exception as e:
        return CompressionResult(
            success=False, input_path=input_p, method_used="pypdf",
            original_size=original_size, error=f"PyPDF compression failed: {e}",
            warnings=warnings
        )


class PDFTransformMixin(PDFValidationMixin):
    """
    Mixin class for ASYNCHRONOUS, non-blocking PDF transformation.
    
    This class is designed for high-performance async applications.
    It uses a ProcessPoolExecutor to run CPU-bound pypdf tasks
    and asyncio.subprocess to run I/O-bound Ghostscript tasks.
    
    Lifecycle:
    This class manages a ProcessPoolExecutor. It should be closed
    when no longer in use:
    
    >>> transform = PDFTransformMixin()
    >>> await transform.compress_pdf(...)
    >>> transform.close()
    
    Or, preferably, used as a context manager (sync or async):
    
    >>> with PDFTransformMixin() as transform:
    ...     await transform.compress_pdf(...)
    
    >>> async with PDFTransformMixin() as transform:
    ...     await transform.compress_pdf(...)
    """
    
    LARGE_FILE_THRESHOLD_MB: int = 250
    LARGE_FILE_THRESHOLD_BYTES: int = LARGE_FILE_THRESHOLD_MB * 1024 * 1024

    def __init__(
        self, 
        *args, 
        # NEW: Allow sharing an executor pool
        cpu_executor: Optional[ProcessPoolExecutor] = None, 
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self._gs_path: Optional[str] = None
        self._gs_checked: bool = False
        
        # NEW: Executor management
        if cpu_executor:
            self._cpu_executor = cpu_executor
            self._we_own_executor = False
        else:
            self._cpu_executor = ProcessPoolExecutor()
            self._we_own_executor = True
            
        self._gs_find_lock = asyncio.Lock()

    # --- NEW: Lifecycle Management ---
    
    @with_error_handling
    def close(self):
        """
        Shuts down the managed ProcessPoolExecutor, if this
        instance created it.
        """
        if self._we_own_executor and self._cpu_executor:
            self._cpu_executor.shutdown(wait=True)
            self._cpu_executor = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.close()

    # ---
    
    async def _find_ghostscript(self) -> Optional[str]:
        """
        Finds 'gs' executable in the system PATH, caching the result.
        Made async-safe with a lock to prevent concurrent checks.
        """
        async with self._gs_find_lock:
            if self._gs_checked:
                return self._gs_path
            
            self._gs_checked = True
            for cmd in ['gs', 'gswin64c', 'gswin32c']:
                # Run the blocking I/O in a thread
                path = await asyncio.to_thread(shutil.which, cmd)
                if path:
                    self._gs_path = path
                    logger.info(f"Found Ghostscript at: {path}")
                    return path
                    
            logger.warning(
                "Ghostscript executable not found in PATH. "
                "'ghostscript' strategy will be unavailable for large files."
            )
            return None

    @with_error_handling
    def rotate_pdf_sync(
        self,
        input_path: PathOrStr,
        output_path: PathOrStr,
        rotation: int,
        pages: Optional[List[int]] = None,
        **kwargs
    ) -> RotationResult:
        """
        Synchronous wrapper for rotate_pdf that calls the async version.
        This is provided for compatibility with synchronous frameworks like Flask.
        """
        try:
            # Check if there's already an event loop running
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # No event loop, create one
            loop = None
        
        if loop is None:
            # Use asyncio.run to create a new event loop
            return asyncio.run(self.rotate_pdf(input_path, output_path, rotation, pages, **kwargs))
        else:
            # There's already a loop, we can't use asyncio.run
            # Instead, try running the sync version directly with ProcessPoolExecutor
            import tempfile
            import os
            from pathlib import Path
            
            input_p = Path(input_path)
            output_p = Path(output_path)
            
            try:
                self._validate_pdf(input_p)
                output_p.parent.mkdir(parents=True, exist_ok=True)
                
                if rotation not in [90, 180, 270]:
                    raise ValueError("Rotation must be 90, 180, or 270 degrees")
                
                # Run directly with executor
                future = self._cpu_executor.submit(
                    _rotate_worker_static,
                    str(input_p),
                    str(output_p),
                    rotation,
                    pages
                )
                result = future.result()
                
                if not result.success:
                    raise PDFOperationError(result.error)
                
                return result
                
            except (PDFValidationError, PDFOperationError, ValueError) as e:
                return RotationResult(
                    success=False, input_path=input_p,
                    rotation_angle=rotation, error=str(e)
                )
            except Exception as e:
                logger.error(f"Unexpected rotation error: {e}", exc_info=True)
                return RotationResult(
                    success=False, input_path=input_p,
                    rotation_angle=rotation, error=f"An unexpected error occurred: {e}"
                )

    @with_error_handling
    async def rotate_pdf(
        self,
        input_path: PathOrStr,
        output_path: PathOrStr,
        rotation: int,
        pages: Optional[List[int]] = None,
        **kwargs
    ) -> RotationResult:
        """
        Asynchronously rotate pages in a PDF.
        
        This is a CPU-bound operation (pypdf parsing) and is
        offloaded to a ProcessPoolExecutor to avoid blocking
        the asyncio event loop.
        """
        input_p = Path(input_path)
        output_p = Path(output_path)
        
        try:
            # Note: Validation remains a potential bottleneck if it uses
            # pypdf. Assuming _validate_pdf is lightweight or also async.
            self._validate_pdf(input_p) 
            await asyncio.to_thread(output_p.parent.mkdir, parents=True, exist_ok=True)
            
            if rotation not in [90, 180, 270]:
                raise ValueError("Rotation must be 90, 180, or 270 degrees")
            
            # NEW: Run the CPU-bound static worker in the ProcessPoolExecutor
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                self._cpu_executor,
                _rotate_worker_static, 
                str(input_p), 
                str(output_p), 
                rotation, 
                pages
            )
            
            if not result.success:
                raise PDFOperationError(result.error)
            
            return result
            
        except (PDFValidationError, PDFOperationError, ValueError) as e:
            return RotationResult(
                success=False, input_path=input_p,
                rotation_angle=rotation, error=str(e)
            )
        except Exception as e:
            logger.error(f"Unexpected rotation error: {e}", exc_info=True)
            return RotationResult(
                success=False, input_path=input_p,
                rotation_angle=rotation, error=f"An unexpected error occurred: {e}"
            )

    @with_error_handling
    def compress_pdf_sync(
        self,
        input_path: PathOrStr,
        output_path: PathOrStr,
        strategy: CompressionStrategy = 'auto',
        level: CompressionLevel = 'balanced',
        **kwargs
    ) -> CompressionResult:
        """
        Synchronous wrapper for compress_pdf that calls the async version.
        This is provided for compatibility with synchronous frameworks like Flask.
        """
        try:
            # Check if there's already an event loop running
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # No event loop, create one
            loop = None
        
        if loop is None:
            # Use asyncio.run to create a new event loop
            return asyncio.run(self.compress_pdf(input_path, output_path, strategy, level, **kwargs))
        else:
            # There's already a loop, we can't use asyncio.run
            # This shouldn't happen in Flask, but as a fallback, raise an error
            raise PDFOperationError(
                "Cannot call compress_pdf_sync from within an async context. "
                "Use compress_pdf with await instead."
            )

    @with_error_handling
    async def compress_pdf(
        self,
        input_path: PathOrStr,
        output_path: PathOrStr,
        strategy: CompressionStrategy = 'auto',
        level: CompressionLevel = 'balanced',
        gs_timeout: int = 600,
        **kwargs
    ) -> CompressionResult:
        """
        Asynchronously compress a PDF using the best available,
        size-aware, non-blocking strategy.
        
        - 'ghostscript' strategy runs as a non-blocking I/O subprocess.
        - 'pypdf' strategy runs in a ProcessPoolExecutor to avoid
          blocking the event loop.
        """
        input_p = Path(input_path)
        output_p = Path(output_path)
        original_size = 0
        
        try:
            # Use async-native stat
            stat = await asyncio.to_thread(input_p.stat)
            if not stat:
                 raise PDFValidationError(f"Input file not found: {input_p}")
            original_size = stat.st_size
            await asyncio.to_thread(output_p.parent.mkdir, parents=True, exist_ok=True)
            
            is_large_file = original_size > self.LARGE_FILE_THRESHOLD_BYTES
            gs_path = await self._find_ghostscript()

            # --- Sanity Checks ---
            if is_large_file and not gs_path:
                err = f"Ghostscript is required to process files over {self.LARGE_FILE_THRESHOLD_MB}MB."
                return CompressionResult(
                    success=False, input_path=input_p, method_used="none",
                    original_size=original_size, error=err
                )
            
            if is_large_file and strategy == 'pypdf':
                err = f"PyPDF strategy is not supported for files over {self.LARGE_FILE_THRESHOLD_MB}MB."
                return CompressionResult(
                    success=False, input_path=input_p, method_used="pypdf",
                    original_size=original_size, error=err
                )

            # --- Strategy 1: Lossless Optimization (Size-Aware) ---
            if level == 'optimize_only':
                if gs_path: # Use Ghostscript for all sizes if available
                    logger.info(f"Running 'optimize_only' (Ghostscript) on {input_p.name}")
                    return await self._compress_with_ghostscript(
                        input_p, output_p, level, gs_path, gs_timeout
                    )
                else: # Fallback to PyPDF only for small files
                    logger.info(f"Running 'optimize_only' (PyPDF) on {input_p.name}")
                    loop = asyncio.get_running_loop()
                    return await loop.run_in_executor(
                        self._cpu_executor,
                        _pypdf_optimize_worker_static, 
                        str(input_p), str(output_p)
                    )

            # --- Strategy 2: Ghostscript (Lossy) ---
            if strategy in ('auto', 'ghostscript') and gs_path:
                logger.info(f"Running 'ghostscript' (level: {level}) on {input_p.name}")
                return await self._compress_with_ghostscript(
                    input_p, output_p, level, gs_path, gs_timeout
                )

            # --- Strategy 3: PyPDF Fallback (Lossy, small files only) ---
            if strategy in ('auto', 'pypdf'):
                logger.info(f"Running 'pypdf' fallback (level: {level}) on {input_p.name}")
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    self._cpu_executor,
                    _pypdf_compress_worker_static,
                    str(input_p), str(output_p), level
                )
                if not result.success:
                    raise PDFOperationError(result.error)
                return result
            
            return CompressionResult(
                success=False, input_path=input_p, method_used="none",
                original_size=original_size, error="No valid compression strategy was executed."
            )

        except (PDFValidationError, PDFOperationError) as e:
            return CompressionResult(
                success=False, input_path=input_p, method_used="none",
                original_size=original_size, error=str(e)
            )
        except Exception as e:
            logger.error(f"Unexpected compression error: {e}", exc_info=True)
            return CompressionResult(
                success=False, input_path=input_p, method_used="none",
                original_size=original_size, error=f"An unexpected error occurred: {e}"
            )

    async def _compress_with_ghostscript(
        self,
        input_p: Path,
        output_p: Path,
        level: CompressionLevel,
        gs_path: str,
        timeout: int
    ) -> CompressionResult:
        """
        Internal ASYNC method to run Ghostscript.
        Uses asyncio.create_subprocess_exec for non-blocking I/O.
        """
        original_size = (await asyncio.to_thread(input_p.stat)).st_size
        
        common_args = [
            gs_path,
            '-sDEVICE=pdfwrite', '-dCompatibilityLevel=1.5',
            '-dNOPAUSE', '-dQUIET', '-dBATCH',
            '-dDetectDuplicateImages=true', '-dCompressFonts=true',
            '-dSubsetFonts=true',
        ]
        
        if level == 'optimize_only':
            level_args = [
                '-dAutoFilterColorImages=false', '-dAutoFilterGrayImages=false',
                '-dDownsampleColorImages=false', '-dDownsampleGrayImages=false',
                '-dDownsampleMonoImages=false',
                '-dColorImageFilter=/FlateEncode', '-dGrayImageFilter=/FlateEncode',
            ]
        elif level == 'smallest_file':
            level_args = [
                '-dDownsampleColorImages=true', '-dDownsampleGrayImages=true',
                '-dDownsampleMonoImages=true',
                '-dColorImageResolution=100', '-dGrayImageResolution=100',
                '-dMonoImageResolution=100',
                '-dColorImageFilter=/DCTEncode', '-dJPEGQ=70',
            ]
        elif level == 'high_quality':
            level_args = [
                '-dDownsampleColorImages=true', '-dDownsampleGrayImages=true',
                '-dDownsampleMonoImages=true',
                '-dColorImageResolution=300', '-dGrayImageResolution=300',
                '-dMonoImageResolution=300',
                '-dColorImageFilter=/DCTEncode', '-dJPEGQ=90',
            ]
        else: # 'balanced'
            level_args = [
                '-dDownsampleColorImages=true', '-dDownsampleGrayImages=true',
                '-dDownsampleMonoImages=true',
                '-dColorImageResolution=150', '-dGrayImageResolution=150',
                '-dMonoImageResolution=150',
                '-dColorImageFilter=/DCTEncode', '-dJPEGQ=80',
            ]

        # Atomic write: write to a temp file first
        temp_file = await asyncio.to_thread(
            tempfile.NamedTemporaryFile, dir=output_p.parent, delete=False
        )
        temp_file_path = temp_file.name
        await asyncio.to_thread(temp_file.close) # Close the handle

        gs_args = common_args + level_args + [
            f'-sOutputFile={temp_file_path}', str(input_p)
        ]
        
        proc = None
        try:
            proc = await asyncio.create_subprocess_exec(
                *gs_args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Wait for the process with a timeout
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                proc.communicate(), timeout=timeout
            )
            
            if proc.returncode != 0:
                stderr = stderr_bytes.decode('utf-8', errors='ignore')
                err = f"Ghostscript failed (code {proc.returncode}): {stderr[:400]}..."
                await asyncio.to_thread(os.remove, temp_file_path) # Clean up
                return CompressionResult(
                    success=False, input_path=input_p, method_used="ghostscript",
                    original_size=original_size, error=err
                )
            
            # Atomic rename on success
            await asyncio.to_thread(os.replace, temp_file_path, output_p)
            
            compressed_size = (await asyncio.to_thread(output_p.stat)).st_size
            return CompressionResult(
                success=True, input_path=input_p, output_path=output_p,
                method_used="ghostscript", original_size=original_size,
                compressed_size=compressed_size
            )
            
        except asyncio.TimeoutError:
            if proc:
                proc.kill()
                await proc.wait() # Ensure process is reaped
            await asyncio.to_thread(os.remove, temp_file_path) # Clean up
            return CompressionResult(
                success=False, input_path=input_p, method_used="ghostscript",
                original_size=original_size, error=f"Ghostscript timed out after {timeout}s"
            )
        except Exception as e:
            if os.path.exists(temp_file_path):
                 await asyncio.to_thread(os.remove, temp_file_path) # Clean up
            return CompressionResult(
                success=False, input_path=input_p, method_used="ghostscript",
                original_size=original_size, error=f"Ghostscript subprocess failed: {e}"
            )

    # --- Batch Methods (Now simplified with asyncio.gather) ---

    @with_error_handling
    async def rotate_batch_pdf(
        self,
        file_map: Dict[PathOrStr, PathOrStr],
        rotation: int,
        pages: Optional[List[int]] = None,
        **kwargs
    ) -> Dict[Path, RotationResult]:
        """
        Rotates a batch of PDFs in parallel using the async
        rotate_pdf method and asyncio.gather.
        
        The ProcessPoolExecutor manages concurrency.
        """
        tasks = []
        for in_path, out_path in file_map.items():
            tasks.append(
                self.rotate_pdf(in_path, out_path, rotation, pages)
            )
            
        results: List[RotationResult] = await asyncio.gather(*tasks)
        
        return {res.input_path: res for res in results}

    @with_error_handling
    async def compress_batch_pdf(
        self,
        file_map: Dict[PathOrStr, PathOrStr],
        # 'auto' is now supported, as it's handled by the single-file method
        strategy: CompressionStrategy = 'auto',
        level: CompressionLevel = 'balanced',
        gs_timeout: int = 600,
        **kwargs
    ) -> Dict[Path, CompressionResult]:
        """
        Compresses a batch of PDFs in parallel using the async
        compress_pdf method and asyncio.gather.
        
        Concurrency is managed by the asyncio event loop (for GS)
        and the ProcessPoolExecutor (for pypdf).
        """
        tasks = []
        for in_path, out_path in file_map.items():
            tasks.append(
                self.compress_pdf(
                    in_path, out_path, strategy, level, gs_timeout
                )
            )
        
        results: List[CompressionResult] = await asyncio.gather(*tasks)
        
        return {res.input_path: res for res in results}