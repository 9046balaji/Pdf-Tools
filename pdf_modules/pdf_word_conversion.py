"""
Word Document to PDF Conversion Module (Updated v4.3)

DEPRECATED: This module is maintained for backward compatibility only.
All Word→PDF conversions now use conversion_suite.office_to_pdf().

v4.3 provides:
- LibreOffice-based high-fidelity conversion
- Sandboxed execution (firejail)
- Quality assurance validation
- Prometheus metrics
- Progress callbacks
"""
import logging
from typing import Dict, Any

from .conversion_suite import office_to_pdf

logger = logging.getLogger(__name__)


class WordConversionMixin:
    """
    Mixin for Word to PDF conversions (v4.3 compatible wrapper).
    
    DEPRECATED: This mixin is maintained for backward compatibility only.
    All Word→PDF conversions now use conversion_suite.office_to_pdf() which provides:
    - LibreOffice-based high-fidelity conversion
    - Sandboxed execution
    - Quality assurance validation
    - Prometheus metrics
    - Progress callbacks
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not hasattr(self, 'progress_callback'):
            self.progress_callback = None

    def docx_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        **kwargs: Any
    ) -> Dict:
        """
        Convert Word document to PDF using v4.3 unified approach.
        
        DEPRECATED: Use conversion_suite.office_to_pdf() directly.
        
        Args:
            input_path: Path to input DOCX file
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            Dict with conversion result
        """
        logger.warning(
            "WordConversionMixin.docx_to_pdf() is deprecated in v4.3. "
            "Use conversion_suite.office_to_pdf() directly instead."
        )
        
        try:
            result = office_to_pdf(
                input_path=input_path,
                output_path=output_path,
                timeout=timeout,
                qa_check=qa_check,
                progress_callback=self.progress_callback
            )
            return result
        except Exception as e:
            logger.error(f"Failed to convert Word to PDF: {e}", exc_info=True)
            return {
                "success": False,
                "output_path": "",
                "error": str(e),
                "method": "error",
                "version": "v4.3"
            }


__all__ = ['WordConversionMixin']
