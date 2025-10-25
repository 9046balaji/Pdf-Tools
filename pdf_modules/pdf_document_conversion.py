"""
Document to PDF Conversion Module (Updated v4.3)

This module provides backward-compatible wrappers for document-to-PDF conversions.
All implementations now use conversion_suite functions for:
- office_to_pdf() for DOCX, XLSX, PPTX conversions
- html_to_pdf() for HTML conversions
- Sandboxed execution (firejail)
- Quality assurance validation
- SSRF protection (HTML)
- Prometheus metrics
- Comprehensive error handling

DEPRECATED: Direct usage of this module is deprecated.
Use conversion_suite functions instead.
"""
import logging
from pathlib import Path
from typing import Optional, Callable

# Import new consolidated conversion functions
from .conversion_suite import office_to_pdf, html_to_pdf

logger = logging.getLogger(__name__)


class DocumentToPDFMixin:
    """
    Mixin class for converting documents to PDF format.
    
    DEPRECATED in v4.3: This mixin is maintained for backward compatibility only.
    All document→PDF conversions now use conversion_suite functions which provide:
    - LibreOffice-based conversions with sandboxing
    - Quality assurance validation
    - Prometheus metrics
    - Progress callbacks
    - Comprehensive error handling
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
        **kwargs
    ) -> str:
        """
        Convert Excel to PDF using the v4.3 unified approach.
        
        DEPRECATED: Direct method call is deprecated.
        Use conversion_suite.office_to_pdf() instead.
        
        Args:
            input_path: Path to input Excel file (.xlsx)
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            str: Success message with output path
        
        Raises:
            FileNotFoundError: If input file doesn't exist
            Exception: If conversion fails
        
        Note:
            This now delegates to conversion_suite.office_to_pdf() which uses
            LibreOffice with sandboxing, QA validation, and metrics.
        """
        logger.warning(
            "DocumentToPDFMixin.excel_to_pdf() is deprecated in v4.3. "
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
            
            if result["success"]:
                return f"Excel converted to PDF: {result['output_path']}"
            else:
                raise Exception(f"Excel conversion failed: {result['error']}")
        
        except Exception as e:
            logger.error(f"Failed to convert Excel to PDF: {e}", exc_info=True)
            raise
    
    def docx_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        **kwargs
    ) -> str:
        """
        Convert Word document to PDF using the v4.3 unified approach.
        
        DEPRECATED: Direct method call is deprecated.
        Use conversion_suite.office_to_pdf() instead.
        
        Args:
            input_path: Path to input DOCX file
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            str: Success message with output path
        """
        logger.warning(
            "DocumentToPDFMixin.docx_to_pdf() is deprecated in v4.3. "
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
            
            if result["success"]:
                return f"Word document converted to PDF: {result['output_path']}"
            else:
                raise Exception(f"Document conversion failed: {result['error']}")
        
        except Exception as e:
            logger.error(f"Failed to convert DOCX to PDF: {e}", exc_info=True)
            raise
    
    def pptx_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 120,
        qa_check: bool = True,
        **kwargs
    ) -> str:
        """
        Convert PowerPoint to PDF using the v4.3 unified approach.
        
        DEPRECATED: Direct method call is deprecated.
        Use conversion_suite.office_to_pdf() instead.
        
        Args:
            input_path: Path to input PPTX file
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 120)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            str: Success message with output path
        """
        logger.warning(
            "DocumentToPDFMixin.pptx_to_pdf() is deprecated in v4.3. "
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
            
            if result["success"]:
                return f"PowerPoint converted to PDF: {result['output_path']}"
            else:
                raise Exception(f"PowerPoint conversion failed: {result['error']}")
        
        except Exception as e:
            logger.error(f"Failed to convert PPTX to PDF: {e}", exc_info=True)
            raise
    
    def html_to_pdf(
        self,
        input_path: str,
        output_path: str,
        timeout: int = 60,
        qa_check: bool = True,
        **kwargs
    ) -> str:
        """
        Convert HTML file to PDF using the v4.3 unified approach.
        
        DEPRECATED: Direct method call is deprecated.
        Use conversion_suite.html_to_pdf() instead.
        
        Args:
            input_path: Path to input HTML file
            output_path: Path to save output PDF
            timeout: Timeout in seconds (default 60)
            qa_check: Run quality assurance checks (default True)
            **kwargs: Additional arguments (for compatibility)
        
        Returns:
            str: Success message with output path
        
        Note:
            This now uses WeasyPrint with SSRF protection, sandboxing,
            QA validation, and metrics collection.
        """
        logger.warning(
            "DocumentToPDFMixin.html_to_pdf() is deprecated in v4.3. "
            "Use conversion_suite.html_to_pdf() directly instead."
        )
        
        try:
            result = html_to_pdf(
                input_path=input_path,
                output_path=output_path,
                timeout=timeout,
                qa_check=qa_check,
                progress_callback=self.progress_callback
            )
            
            if result["success"]:
                return f"HTML converted to PDF: {result['output_path']}"
            else:
                raise Exception(f"HTML conversion failed: {result['error']}")
        
        except Exception as e:
            logger.error(f"Failed to convert HTML to PDF: {e}", exc_info=True)
            raise


__all__ = ['DocumentToPDFMixin']