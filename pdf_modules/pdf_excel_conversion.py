"""
Excel to PDF Conversion Module (Updated v4.3)

DEPRECATED: This module is maintained for backward compatibility only.
All Excel to PDF conversions now use conversion_suite.office_to_pdf().

v4.3 provides:
- LibreOffice-based high-fidelity conversion with sandboxing
- SSRF protection and security validation
- Quality assurance (QA) pipeline validation
- Prometheus metrics collection
- Progress callbacks for user feedback
"""
import logging
from typing import Dict, Any, Optional, Callable

from .conversion_suite import office_to_pdf

logger = logging.getLogger(__name__)


class ExcelConversionMixin:
    """
    Mixin for Excel to PDF conversions (v4.3 compatible wrapper).
    
    DEPRECATED: This mixin is maintained for backward compatibility only.
    All Excel to PDF conversions now use conversion_suite.office_to_pdf() which provides:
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

    def excel_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        progress_callback: Optional[Callable] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Convert Excel file (.xlsx) to PDF using v4.3 unified architecture.
        
        DEPRECATED: Use conversion_suite.office_to_pdf() directly.
        
        This method delegates to the consolidated office_to_pdf() function which provides:
        - LibreOffice CLI for high-fidelity conversion
        - Sandboxed execution via firejail for security
        - Quality assurance validation via ConversionQA
        - Prometheus metrics for observability
        - Progress callbacks for UI updates
        
        Args:
            input_path: Absolute or relative path to input Excel file (.xlsx)
            output_path: Absolute or relative path to save output PDF
            timeout: Conversion timeout in seconds (default 120, max 300)
            qa_check: Run QA validation post-conversion (default True)
            progress_callback: Optional callback function(message: str, progress: int) for UI updates
            **kwargs: Additional arguments for compatibility (ignored in v4.3)
        
        Returns:
            Dict[str, Any] with keys:
                - success (bool): Conversion succeeded
                - output_path (str): Path to generated PDF
                - method (str): Conversion method used ('LibreOffice Sandboxed', etc.)
                - error (Optional[str]): Error message if failed
                - qa (Dict): Quality assurance results
                - version (str): "v4.3"
        
        Raises:
            Logs errors but returns error dict instead of raising exceptions
        
        Example:
            result = converter.excel_to_pdf(
                input_path='c:/uploads/data.xlsx',
                output_path='c:/conversions/data.pdf',
                timeout=120,
                qa_check=True,
                progress_callback=lambda msg, pct: print(f"{pct}% - {msg}")
            )
            if result['success']:
                print(f"PDF saved to {result['output_path']}")
            else:
                print(f"Error: {result['error']}")
        """
        logger.warning(
            "ExcelConversionMixin.excel_to_pdf() is deprecated in v4.3. "
            "Use conversion_suite.office_to_pdf() directly instead."
        )
        
        try:
            # Use progress_callback parameter if provided, otherwise fall back to instance attribute
            callback = progress_callback or getattr(self, 'progress_callback', None)
            
            result = office_to_pdf(
                input_path=input_path,
                output_path=output_path,
                timeout=timeout,
                qa_check=qa_check,
                progress_callback=callback
            )
            return result
        except Exception as e:
            logger.error(f"Failed to convert Excel to PDF: {e}", exc_info=True)
            return {
                "success": False,
                "output_path": "",
                "error": str(e),
                "method": "LibreOffice Failed",
                "qa": {},
                "version": "v4.3"
            }


__all__ = ['ExcelConversionMixin']