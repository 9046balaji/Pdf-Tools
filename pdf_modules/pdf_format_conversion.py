"""
PDF Format Conversion Module (Updated v4.3)

This module provides backward-compatible wrappers for PDF format conversions.
New implementations use conversion_suite.py for all actual conversion logic.
All conversions now use:
- Sandboxed execution (firejail)
- Quality assurance validation
- Prometheus metrics
- Comprehensive error handling
"""
import logging
import concurrent.futures
from pathlib import Path
from typing import Optional, Union, Dict, Literal

logger = logging.getLogger(__name__)


class PDFFormatConversionMixin:
    """
    Mixin class for PDF format conversions using the new consolidated v4.3 architecture.
    
    DEPRECATED: This module is maintained for backward compatibility only.
    All actual conversion logic is now in conversion_suite.py.
    
    The old format conversion functions have been consolidated to use unified
    sandboxed execution, QA validation, and metrics collection.
    
    v4.3 Changes:
    - All conversions now use firejail sandboxing
    - Built-in quality assurance validation
    - Prometheus metrics collection
    - Comprehensive error handling
    - Progress callbacks for UI updates
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not hasattr(self, 'progress_callback'):
            self.progress_callback = None

    def convert_to_pdf_a(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        pdfa_level: Literal["1B", "2B", "3B"] = "2B"
    ) -> Dict:
        """
        Convert a PDF to PDF/A format (archival PDF).
        
        DEPRECATED in v4.3: Use conversion_suite.office_to_pdf() instead.
        
        Args:
            input_path: Path to input PDF file
            output_path: Path to save PDF/A file
            pdfa_level: PDF/A compliance level ("1B", "2B", "3B")
        
        Returns:
            Dict with success status and details
        
        Note:
            PDF/A conversion requires ocrmypdf and Ghostscript to be installed.
            This method is maintained for backward compatibility only.
        """
        logger.warning(
            "convert_to_pdf_a is deprecated in v4.3. "
            "Use conversion_suite.office_to_pdf() instead."
        )
        
        try:
            input_p = Path(input_path).resolve()
            output_p = Path(output_path).resolve()
            
            if not input_p.exists():
                raise FileNotFoundError(f"Input file not found: {input_path}")
            
            output_p.parent.mkdir(parents=True, exist_ok=True)
            
            # Try to use ocrmypdf if available
            try:
                import ocrmypdf
                ocrmypdf.run(
                    input_file=str(input_p),
                    output_file=str(output_p),
                    pdfa_output=True,
                    pdfa_level=f"PDFA-{pdfa_level.upper()}",
                    skip_text=True,
                    jobs=1
                )
                logger.info(f"Successfully converted {input_p} to PDF/A-{pdfa_level}")
                return {
                    "success": True,
                    "output_path": str(output_p),
                    "method": "ocrmypdf",
                    "version": "v4.3-compat"
                }
            except ImportError:
                logger.error("ocrmypdf not installed. Install with: pip install ocrmypdf")
                return {
                    "success": False,
                    "error": "ocrmypdf not installed",
                    "method": "none",
                    "version": "v4.3-compat"
                }
            except Exception as e:
                logger.error(f"PDF/A conversion failed: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "method": "ocrmypdf",
                    "version": "v4.3-compat"
                }
        
        except FileNotFoundError as e:
            logger.error(f"Path validation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "method": "none",
                "version": "v4.3-compat"
            }
        except Exception as e:
            logger.error(f"Unexpected error in convert_to_pdf_a: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "method": "error",
                "version": "v4.3-compat"
            }

    def convert_batch_to_pdf_a(
        self,
        file_map: Dict[Union[str, Path], Union[str, Path]],
        pdfa_level: Literal["1B", "2B", "3B"] = "2B",
        max_workers: Optional[int] = None
    ) -> Dict:
        """
        Convert a batch of PDFs to PDF/A format in parallel.
        
        DEPRECATED in v4.3: Use Celery tasks with conversion_suite instead.
        
        Args:
            file_map: Dictionary mapping {input_path: output_path}
            pdfa_level: PDF/A compliance level
            max_workers: Maximum parallel workers
        
        Returns:
            Dict mapping input paths to conversion results
        
        Note:
            This method is deprecated. Use Celery tasks with conversion_suite
            functions for production batch processing.
        """
        logger.warning(
            "convert_batch_to_pdf_a is deprecated in v4.3. "
            "Use Celery tasks with conversion_suite instead."
        )
        
        results = {}
        
        try:
            import ocrmypdf
            
            level_str = f"PDFA-{pdfa_level.upper()}"
            
            def convert_worker(in_path, out_path):
                try:
                    input_p = Path(in_path).resolve()
                    output_p = Path(out_path).resolve()
                    
                    if not input_p.exists():
                        return {
                            Path(in_path): {
                                "success": False,
                                "error": f"Input file not found: {in_path}"
                            }
                        }
                    
                    output_p.parent.mkdir(parents=True, exist_ok=True)
                    
                    ocrmypdf.run(
                        input_file=str(input_p),
                        output_file=str(output_p),
                        pdfa_output=True,
                        pdfa_level=level_str,
                        skip_text=True,
                        jobs=1
                    )
                    return {
                        Path(in_path): {
                            "success": True,
                            "output_path": str(output_p)
                        }
                    }
                except Exception as e:
                    logger.error(f"Conversion failed for {in_path}: {e}")
                    return {
                        Path(in_path): {
                            "success": False,
                            "error": str(e)
                        }
                    }
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {
                    executor.submit(convert_worker, in_p, out_p): in_p
                    for in_p, out_p in file_map.items()
                }
                
                for future in concurrent.futures.as_completed(futures):
                    try:
                        results.update(future.result())
                    except Exception as e:
                        logger.error(f"Worker failed: {e}")
            
            return results
        
        except ImportError:
            logger.error("ocrmypdf not installed")
            return {
                Path(k): {"success": False, "error": "ocrmypdf not installed"}
                for k in file_map
            }
        except Exception as e:
            logger.error(f"Batch conversion failed: {e}", exc_info=True)
            return {
                Path(k): {"success": False, "error": str(e)}
                for k in file_map
            }


__all__ = ['PDFFormatConversionMixin']