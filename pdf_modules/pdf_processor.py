"""
PDF Processor - Main Implementation using Mixin Architecture

This module consolidates all PDF processing functionality through a linear
inheritance chain of mixin classes. Each mixin provides specific features:

- PDFProcessorBase: Core initialization and logging
- PDFValidationMixin: File validation operations
- PDFEditMixin: Merge, split, extract, header/footer, OCR
- PDFSecurityMixin: Encryption/decryption
- PDFTransformMixin: Rotation, resizing, optimization
- PDFCompareMixin: PDF comparison operations
- PDFRepairMixin: PDF repair and recovery
- PDFConvertMixin: Legacy conversion operations
- PDFFormatConversionMixin: PDF/A format conversions
- DocumentToPDFMixin: Document conversions (Office/HTML)
- WordConversionMixin: DOCX to PDF (backward compat)
- PowerPointConversionMixin: PPTX to PDF / PDF to PPTX
- ExcelConversionMixin: XLSX to PDF (backward compat)
- HTMLConversionMixin: HTML to PDF with SSRF protection
- ImageProcessingMixin: Image-related PDF operations
- WorkflowOperationsMixin: Complex workflow orchestration

v4.3 Architecture:
All conversions now delegate to conversion_suite.py which provides:
- Unified conversion pipeline
- Sandboxed execution (firejail)
- Quality assurance validation (75%+ similarity)
- SSRF protection for URLs
- Prometheus metrics collection
- Progress callbacks for UI updates
"""

from .pdf_base import PDFProcessorBase
from .pdf_validation import PDFValidationMixin
from .pdf_edit import PDFEditMixin, PDFToolkit
from .pdf_security import PDFSecurityMixin
from .pdf_transform import PDFTransformMixin
from .pdf_compare import PDFCompareMixin
from .pdf_repair import PDFRepairMixin
from .pdf_convert import PDFConvertMixin
from .pdf_format_conversion import PDFFormatConversionMixin
from .pdf_document_conversion import DocumentToPDFMixin
from .pdf_word_conversion import WordConversionMixin
from .pdf_powerpoint_conversion import PowerPointConversionMixin
from .pdf_excel_conversion import ExcelConversionMixin
from .pdf_html_conversion import HTMLConversionMixin
from .pdf_image_processing import ImageProcessingMixin
from .pdf_workflow_operations import WorkflowOperationsMixin
from .pdf_to_docx_conversion import PDFToDocxConversionMixin

# Import exception classes for re-export
from common.exceptions import (
    PDFValidationError,
    PDFOperationError,
    PDFToolError,
    PDFToolTimeoutError,
    PDFToolDependencyError,
)

# Create a linear inheritance chain to avoid MRO issues
class PDFProcessor(
    WorkflowOperationsMixin,
    ImageProcessingMixin,
    HTMLConversionMixin,
    ExcelConversionMixin,
    PowerPointConversionMixin,
    WordConversionMixin,
    PDFToDocxConversionMixin,
    DocumentToPDFMixin,
    PDFFormatConversionMixin,
    PDFConvertMixin,
    PDFRepairMixin,
    PDFCompareMixin,
    PDFTransformMixin,
    PDFSecurityMixin,
    PDFEditMixin,
    PDFValidationMixin,
    PDFProcessorBase
):
    """
    Comprehensive PDF Processor - Main Implementation
    
    This class provides a complete interface for all PDF operations through
    multiple inheritance of specialized mixin classes.
    
    All conversions now use the v4.3 unified architecture:
    - conversion_suite.py for core conversion functions
    - Sandboxed execution via firejail
    - Quality assurance validation (75%+ similarity threshold)
    - SSRF protection for HTML/URL inputs
    - Prometheus metrics collection
    - Progress callbacks for UI integration
    
    Features:
    - Merge, split, extract PDF pages
    - Encrypt/decrypt PDF documents
    - Convert documents (DOCX, XLSX, PPTX) to PDF
    - HTML to PDF with SSRF protection
    - PDF to PowerPoint (limited fidelity via Pandoc)
    - Format conversions (PDF/A archival format)
    - Comparison and repair operations
    - Image processing and OCR
    - Complex workflow orchestration
    
    Args:
        max_file_size_mb: Maximum file size in MB (default 100)
    
    Example:
        processor = PDFProcessor(max_file_size_mb=500)
        result = processor.merge_pdfs(['file1.pdf', 'file2.pdf'], 'output.pdf')
    """
    
    def __init__(self, max_file_size_mb: int = 100):
        super().__init__(max_file_size_mb)
    
    # Alias methods for API compatibility (v4.3)
    # These provide alternative method names that the API expects
    def word_to_pdf(self, input_path: str, output_path: str, **kwargs):
        """Alias for docx_to_pdf() for API compatibility"""
        return self.docx_to_pdf(input_path, output_path, **kwargs)
    
    def powerpoint_to_pdf(self, input_path: str, output_path: str, **kwargs):
        """Alias for pptx_to_pdf() for API compatibility"""
        return self.pptx_to_pdf(input_path, output_path, **kwargs)
    
    def pdf_to_powerpoint(self, input_path: str, output_path: str, **kwargs):
        """Alias for pdf_to_pptx() for API compatibility"""
        return self.pdf_to_pptx(input_path, output_path, **kwargs)


# Public API exports
__all__ = [
    'PDFProcessor',
    'PDFValidationError',
    'PDFOperationError',
    'PDFToolError',
    'PDFToolTimeoutError',
    'PDFToolDependencyError',
    'PDFToolkit',  # Utility from pdf_edit
]