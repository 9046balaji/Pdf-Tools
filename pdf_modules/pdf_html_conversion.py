"""
HTML to PDF Conversion Module (Updated v4.3)

This module provides backward-compatible HTML to PDF conversion.
All implementations now use conversion_suite.html_to_pdf() for:
- WeasyPrint with SSRF protection
- Sandboxed execution (firejail)
- Quality assurance validation
- Prometheus metrics
- Comprehensive error handling
- Progress callbacks

DEPRECATED: Direct usage of this module is deprecated.
Use conversion_suite.html_to_pdf() instead.
"""
import logging
from pathlib import Path
from typing import Optional, Union, Callable

# Import new consolidated conversion function
from .conversion_suite import html_to_pdf

logger = logging.getLogger(__name__)


class HTMLConversionMixin:
    """
    Mixin class for HTML to PDF conversion functionality.
    
    DEPRECATED in v4.3: This mixin is maintained for backward compatibility only.
    All HTML→PDF conversions now use conversion_suite.html_to_pdf() which provides:
    - WeasyPrint conversion with SSRF protection
    - Sandboxed execution (firejail isolation)
    - Quality assurance validation
    - Prometheus metrics collection
    - Comprehensive error handling
    - Progress callbacks for UI updates
    
    The old fallback strategy (WeasyPrint → wkhtmltopdf → text) has been replaced
    with a unified, secure, validated approach in conversion_suite.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not hasattr(self, 'progress_callback'):
            self.progress_callback = None

    def html_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 60,
        qa_check: bool = True,
        progress_callback: Optional[Callable] = None
    ) -> dict:
        """
        Convert HTML file to PDF using the v4.3 unified approach.
        
        DEPRECATED: Direct method call is deprecated.
        Use conversion_suite.html_to_pdf() instead.
        
        Args:
            input_path: Path to the HTML file
            output_path: Path where the PDF should be saved
            timeout: Timeout in seconds (default 60)
            qa_check: Run quality assurance checks (default True)
            progress_callback: Optional callback for progress updates
        
        Returns:
            Dict with conversion result and metadata
        
        Note:
            This now delegates to conversion_suite.html_to_pdf() which provides
            unified, secure, validated HTML→PDF conversion.
        """
        logger.warning(
            "HTMLConversionMixin.html_to_pdf() is deprecated in v4.3. "
            "Use conversion_suite.html_to_pdf() directly instead."
        )
        
        try:
            # Use the new unified conversion function
            result = html_to_pdf(
                input_path=input_path,
                output_path=output_path,
                timeout=timeout,
                qa_check=qa_check,
                progress_callback=progress_callback or self.progress_callback
            )
            
            # Return dict format for backward compatibility
            return {
                "success": result["success"],
                "output_path": result["output_path"],
                "error": result["error"],
                "method": result["method"],
                "qa": result.get("qa", {}),
                "version": "v4.3"
            }
        
        except Exception as e:
            logger.error(f"HTML to PDF conversion failed: {e}", exc_info=True)
            return {
                "success": False,
                "output_path": "",
                "error": str(e),
                "method": "error",
                "version": "v4.3"
            }


__all__ = ['HTMLConversionMixin']