"""
PDF to DOCX Conversion Module

This module provides high-fidelity PDF to Word document conversion
that preserves layout, formatting, tables, and images.

Uses pdf2docx library for accurate conversion.
"""
import logging
import os
from typing import Dict, Any, Optional, Callable

logger = logging.getLogger(__name__)


class PDFToDocxConversionMixin:
    """
    Mixin for PDF to DOCX conversions using pdf2docx library.
    
    This provides layout-preserving conversion from PDF to Word documents,
    maintaining:
    - Text formatting and fonts
    - Tables and their structure
    - Images and graphics
    - Page layout and margins (matching original PDF dimensions)
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not hasattr(self, 'progress_callback'):
            self.progress_callback = None

    def pdf_to_docx(
        self,
        input_path: str,
        output_path: str,
        start_page: int = 0,
        end_page: Optional[int] = None,
        timeout: int = 300,
        progress_callback: Optional[Callable] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Convert PDF to Word document with layout preservation.
        
        Args:
            input_path: Path to input PDF file
            output_path: Path to save output DOCX file
            start_page: First page to convert (0-indexed, default 0)
            end_page: Last page to convert (None for all pages)
            timeout: Timeout in seconds (default 300 for complex PDFs)
            progress_callback: Optional callback for progress updates
            **kwargs: Additional arguments for pdf2docx
        
        Returns:
            Dict with conversion result including:
            - success: bool
            - output_path: str
            - pages_converted: int
            - method: str
            - error: str (if failed)
        """
        try:
            from pdf2docx import Converter
        except ImportError as e:
            logger.error("pdf2docx library not installed")
            return {
                "success": False,
                "output_path": "",
                "error": "pdf2docx library not installed. Please run: pip install pdf2docx",
                "method": "pdf2docx",
                "pages_converted": 0
            }
        
        # Validate input file
        if not os.path.exists(input_path):
            logger.error(f"Input PDF file not found: {input_path}")
            return {
                "success": False,
                "output_path": "",
                "error": f"Input file not found: {input_path}",
                "method": "pdf2docx",
                "pages_converted": 0
            }
        
        # Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        callback = progress_callback or self.progress_callback
        
        try:
            logger.info(f"Starting PDF to DOCX conversion: {input_path}")
            
            if callback:
                callback(0.1, "Initializing converter...")
            
            # Create converter instance
            cv = Converter(input_path)
            
            # Get total pages for progress tracking
            total_pages = len(cv.pages) if hasattr(cv, 'pages') else 0
            
            if callback:
                callback(0.2, f"Converting {total_pages} pages...")
            
            # Convert with page range and layout settings
            # These settings help maintain the original PDF page layout
            cv.convert(
                output_path,
                start=start_page,
                end=end_page,
                # Layout settings to maintain original page dimensions
                multi_processing=False,  # More consistent results
                # Improve text and layout handling
                connected_border_tolerance=0.5,
                min_section_height=20,
                line_overlap_threshold=0.9,
                line_break_width_ratio=0.5,
                line_break_free_space_ratio=0.1,
                # Preserve original page size
                new_paragraph_free_space_ratio=0.85,
                block_merging_threshold=5,
            )
            
            if callback:
                callback(0.9, "Finalizing document...")
            
            cv.close()
            
            # Verify output file was created
            if not os.path.exists(output_path):
                raise Exception("Output file was not created")
            
            output_size = os.path.getsize(output_path)
            pages_converted = (end_page or total_pages) - start_page if total_pages else "unknown"
            
            logger.info(f"PDF to DOCX conversion completed: {output_path} ({output_size} bytes)")
            
            if callback:
                callback(1.0, "Conversion complete!")
            
            return {
                "success": True,
                "output_path": output_path,
                "pages_converted": pages_converted,
                "output_size": output_size,
                "method": "pdf2docx",
                "message": f"Successfully converted PDF to DOCX: {os.path.basename(output_path)}"
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"PDF to DOCX conversion failed: {error_msg}", exc_info=True)
            
            # Clean up partial output if it exists
            if os.path.exists(output_path):
                try:
                    os.remove(output_path)
                except Exception:
                    pass
            
            return {
                "success": False,
                "output_path": "",
                "error": error_msg,
                "method": "pdf2docx",
                "pages_converted": 0
            }

    def pdf_to_docx_batch(
        self,
        input_paths: list,
        output_dir: str,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Convert multiple PDFs to DOCX.
        
        Args:
            input_paths: List of input PDF file paths
            output_dir: Directory to save output DOCX files
            **kwargs: Additional arguments passed to pdf_to_docx
        
        Returns:
            Dict with batch conversion results
        """
        os.makedirs(output_dir, exist_ok=True)
        
        results = []
        successful = 0
        failed = 0
        
        for i, input_path in enumerate(input_paths):
            # Generate output filename
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_path = os.path.join(output_dir, f"{base_name}.docx")
            
            # Convert
            result = self.pdf_to_docx(input_path, output_path, **kwargs)
            result["input_path"] = input_path
            results.append(result)
            
            if result.get("success"):
                successful += 1
            else:
                failed += 1
            
            logger.info(f"Batch conversion progress: {i + 1}/{len(input_paths)}")
        
        return {
            "success": failed == 0,
            "total": len(input_paths),
            "successful": successful,
            "failed": failed,
            "results": results,
            "method": "pdf2docx_batch"
        }


__all__ = ['PDFToDocxConversionMixin']
