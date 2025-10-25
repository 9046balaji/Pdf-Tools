"""
PowerPoint to/from PDF Conversion Module (Updated v4.3)

DEPRECATED: This module is maintained for backward compatibility only.
All PowerPoint→PDF and PDF→PowerPoint conversions now use:
- conversion_suite.office_to_pdf() for PPTX→PDF
- conversion_suite.pdf_to_pptx() for PDF→PPTX

v4.3 provides:
- LibreOffice-based high-fidelity conversion
- Pandoc-based PDF→PPTX conversion (limited fidelity)
- Sandboxed execution (firejail)
- Quality assurance validation
- Prometheus metrics
- Progress callbacks
"""
import logging
from typing import Dict, Any

from .conversion_suite import office_to_pdf, pdf_to_pptx

logger = logging.getLogger(__name__)


class PowerPointConversionMixin:
    """
    Mixin for PowerPoint to/from PDF conversions (v4.3 compatible wrapper).
    
    DEPRECATED: This mixin is maintained for backward compatibility only.
    All conversions now use conversion_suite functions which provide:
    - LibreOffice-based PPTX→PDF conversion
    - Pandoc-based PDF→PPTX conversion (limited fidelity)
    - Sandboxed execution
    - Quality assurance validation
    - Prometheus metrics
    - Progress callbacks
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not hasattr(self, 'progress_callback'):
            self.progress_callback = None

    def pptx_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        **kwargs: Any
    ) -> Dict:
        """
        Convert PowerPoint to PDF using v4.3 unified approach.
        
        DEPRECATED: Use conversion_suite.office_to_pdf() directly.
        
        Args:
            input_path: Path to input PPTX file
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            Dict with conversion result
        """
        logger.warning(
            "PowerPointConversionMixin.pptx_to_pdf() is deprecated in v4.3. "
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
            logger.error(f"Failed to convert PowerPoint to PDF: {e}", exc_info=True)
            return {
                "success": False,
                "output_path": "",
                "error": str(e),
                "method": "error",
                "version": "v4.3"
            }

    def pdf_to_pptx(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        **kwargs: Any
    ) -> Dict:
        """
        Convert PDF to PowerPoint using v4.3 unified approach (limited fidelity).
        
        DEPRECATED: Use conversion_suite.pdf_to_pptx() directly.
        
        Args:
            input_path: Path to input PDF file
            output_path: Path to save output PPTX
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            Dict with conversion result
        
        Note:
            PDF→PPTX is a lossy conversion. The result may not preserve
            slide structure, layout, or other presentation-specific elements.
        """
        logger.warning(
            "PowerPointConversionMixin.pdf_to_pptx() is deprecated in v4.3. "
            "Use conversion_suite.pdf_to_pptx() directly instead."
        )
        
        try:
            result = pdf_to_pptx(
                input_path=input_path,
                output_path=output_path,
                timeout=timeout,
                qa_check=qa_check,
                progress_callback=self.progress_callback
            )
            return result
        except Exception as e:
            logger.error(f"Failed to convert PDF to PowerPoint: {e}", exc_info=True)
            return {
                "success": False,
                "output_path": "",
                "error": str(e),
                "method": "error",
                "version": "v4.3"
            }


__all__ = ['PowerPointConversionMixin']
