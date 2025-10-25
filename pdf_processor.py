"""
PDF Processor - Public API

This module provides the main entry point for PDF processing operations.
The actual implementation is in pdf_modules.pdf_processor.

Example:
    from pdf_processor import PDFProcessor, PDFValidationError
    processor = PDFProcessor()
    result = processor.merge_pdfs(['file1.pdf', 'file2.pdf'], 'merged.pdf')
"""

# Import and re-export all public APIs from the implementation
from pdf_modules.pdf_processor import (
    PDFProcessor,
    PDFValidationError,
    PDFOperationError,
    PDFToolError,
    PDFToolTimeoutError,
    PDFToolDependencyError,
    PDFToolkit,
)

__all__ = [
    'PDFProcessor',
    'PDFValidationError',
    'PDFOperationError',
    'PDFToolError',
    'PDFToolTimeoutError',
    'PDFToolDependencyError',
    'PDFToolkit',
]
