"""
PDF Conversion Module - High-Performance API-Driven Conversions

This module provides conversion functionality using official Python APIs
(nbconvert, nbformat, pypandoc) instead of brittle subprocess calls.
"""

import os
import re
import shutil
import asyncio
import tempfile
from pathlib import Path
from typing import Optional, Union, List

from .pdf_base import with_error_handling
from .pdf_validation import PDFValidationMixin

# Type alias for path-like inputs
StrOrPath = Union[str, Path]

# --- Import best-in-class libraries with graceful fallbacks ---
try:
    import nbformat
    from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell
except ImportError:
    nbformat = None
    new_notebook = new_code_cell = new_markdown_cell = None

try:
    from nbconvert.exporters import PDFExporter, PythonExporter, HTMLExporter
except ImportError:
    PDFExporter = PythonExporter = HTMLExporter = None

try:
    import pypandoc
except ImportError:
    pypandoc = None

try:
    import jupytext
except ImportError:
    jupytext = None


# --- Custom Exceptions for granular error handling ---
class ConversionError(RuntimeError):
    """Raised when a file conversion fails."""
    pass


class DependencyError(ImportError):
    """Raised when a required dependency is missing."""
    pass


class InvalidFileTypeError(ValueError):
    """Raised for incorrect file extensions."""
    pass


class PDFConvertMixin(PDFValidationMixin):
    """
    Mixin class for high-performance, API-driven file conversions.

    This class uses the official Python APIs for nbconvert, nbformat, 
    and pandoc (via pypandoc) instead of brittle subprocess calls.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Proactively check for TeX, a common silent failure point for PDF export
        self._tex_path = shutil.which('xelatex') or shutil.which('pdflatex')

    # --- Private Helper Methods for DRY & Robustness ---

    def _prepare_io_paths(
        self,
        input_file: StrOrPath,
        output_file: Optional[StrOrPath],
        expected_input_ext: str,
        default_output_ext: str
    ) -> tuple:
        """
        Validates input and generates a concrete output path.
        
        - Validates existence using self._validate_file
        - Enforces input file extension
        - Creates output directory if it doesn't exist
        """
        input_path = Path(input_file).resolve()
        
        # Use str() for compatibility with the assumed _validate_file API
        self._validate_file(str(input_path))

        if input_path.suffix.lower() != expected_input_ext:
            raise InvalidFileTypeError(
                f"Input file must be a '{expected_input_ext}' file, "
                f"but got: {input_path.name}"
            )

        if output_file:
            output_path = Path(output_file).resolve()
        else:
            # Replaces .ipynb with .pdf, etc.
            output_path = input_path.with_suffix(default_output_ext)

        # Ensure the output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        return input_path, output_path

    def _run_nbconvert_export(
        self,
        ExporterClass: type,
        input_path: Path,
        output_path: Path,
        write_mode: str = "wb"
    ):
        """
        Generic helper to run an nbconvert Exporter.
        """
        if ExporterClass is None:
            raise DependencyError(
                "nbconvert is not installed. "
                "Please run 'pip install nbconvert'"
            )
        
        try:
            exporter = ExporterClass()
            (body, resources) = exporter.from_filename(str(input_path))
            
            with open(output_path, write_mode, encoding=None if 'b' in write_mode else 'utf-8') as f:
                f.write(body)
        except Exception as e:
            # Catch all exceptions from the exporter
            raise ConversionError(
                f"nbconvert export to {output_path.suffix} failed: {e}"
            ) from e

    # --- Public Conversion Methods ---

    @with_error_handling
    def ipynb_to_pdf(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None, **kwargs) -> Path:
        """
        Convert Jupyter notebook to PDF using the nbconvert Python API.

        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .pdf file (optional)
            **kwargs: Additional parameters (for backward compatibility)

        Returns:
            Path to the generated .pdf file.
        """
        if not self._tex_path:
            raise DependencyError(
                "PDF conversion requires a TeX distribution (like TeX Live or MiKTeX). "
                "'xelatex' or 'pdflatex' not found in system PATH."
            )
            
        input_path, output_path = self._prepare_io_paths(
            input_file, output_file, ".ipynb", ".pdf"
        )
        
        self._run_nbconvert_export(PDFExporter, input_path, output_path, "wb")
        return output_path

    @with_error_handling
    def ipynb_to_py(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None, **kwargs) -> Path:
        """
        Convert Jupyter notebook to Python script using the nbconvert Python API.

        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .py file (optional)
            **kwargs: Additional parameters (for backward compatibility)

        Returns:
            Path to the generated .py file.
        """
        input_path, output_path = self._prepare_io_paths(
            input_file, output_file, ".ipynb", ".py"
        )
        
        self._run_nbconvert_export(PythonExporter, input_path, output_path, "w")
        return output_path

    @with_error_handling
    def ipynb_to_docx(
        self, 
        input_file: StrOrPath, 
        output_file: Optional[StrOrPath] = None, 
        cleanup: bool = True,
        **kwargs
    ) -> Path:
        """
        Convert Jupyter notebook to DOCX via an intermediate HTML step.
        This uses nbconvert (for best HTML output) and pypandoc.

        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .docx file (optional)
            cleanup: If True (default), the intermediate .html file is deleted.
            **kwargs: Additional parameters (for backward compatibility)

        Returns:
            Path to the generated .docx file.
        """
        if pypandoc is None:
            raise DependencyError(
                "pypandoc is not installed. "
                "Please run 'pip install pypandoc'"
            )
            
        input_path, output_path = self._prepare_io_paths(
            input_file, output_file, ".ipynb", ".docx"
        )
        
        # Step 1: Export to HTML via nbconvert API
        html_path = output_path.with_suffix(".html")
        self._run_nbconvert_export(HTMLExporter, input_path, html_path, "w")
        
        # Step 2: Convert HTML to DOCX via pypandoc API
        try:
            pypandoc.convert_file(
                str(html_path), 
                'docx', 
                outputfile=str(output_path)
            )
        except Exception as e:
            raise ConversionError(f"pypandoc HTML->DOCX failed: {e}") from e
        finally:
            # Step 3: Cleanup
            if cleanup and html_path.exists():
                html_path.unlink()
                
        return output_path

    @with_error_handling
    def py_to_ipynb(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None, **kwargs) -> Path:
        """
        Convert a Python script to a Jupyter Notebook.
        Uses jupytext if available (preserves cell structure markers),
        otherwise falls back to a simple single-cell conversion.

        Args:
            input_file: Path to the input .py file
            output_file: Path to the output .ipynb file (optional)
            **kwargs: Additional parameters (for backward compatibility)

        Returns:
            Path to the generated .ipynb file.
        """
        if nbformat is None:
            raise DependencyError(
                "nbformat is not installed. "
                "Please run 'pip install nbformat'"
            )

        input_path, output_path = self._prepare_io_paths(
            input_file, output_file, ".py", ".ipynb"
        )

        # Strategy 1: Use jupytext for intelligent parsing
        if jupytext is not None:
            try:
                notebook = jupytext.read(input_path)
                nbformat.write(notebook, str(output_path))
                return output_path
            except Exception:
                pass  # Fall through to fallback strategy

        # Strategy 2: Fallback - parse basic cell markers
        py_code = input_path.read_text(encoding='utf-8')
        notebook = self._parse_py_to_notebook(py_code)
        
        try:
            nbformat.write(notebook, str(output_path))
        except Exception as e:
            raise ConversionError(f"nbformat failed to write notebook: {e}") from e
            
        return output_path
    
    def _parse_py_to_notebook(self, py_code: str):
        """
        Parse Python code into notebook cells using cell markers.
        Supports # %% for code cells and # %% [markdown] for markdown cells.
        """
        if nbformat is None or new_notebook is None:
            raise DependencyError("nbformat is not installed.")
        
        notebook = new_notebook(metadata=self._get_default_notebook_metadata())
        
        # Split by cell markers: # %% or # %% [markdown]
        cell_splits = re.split(r'^\s*#\s*%%\s*(\[markdown\])?\s*$', py_code, flags=re.MULTILINE)
        
        # Handle case with no markers - single code cell
        if len(cell_splits) == 1:
            notebook.cells.append(new_code_cell(source=py_code.strip()))
            return notebook
        
        # Process split content
        i = 0
        while i < len(cell_splits):
            content = cell_splits[i].strip() if cell_splits[i] else ""
            
            # Check if next marker indicates markdown
            is_markdown = (i + 1 < len(cell_splits) and cell_splits[i + 1] == '[markdown]')
            
            if content:
                if is_markdown:
                    # Remove leading # from each line for markdown
                    lines = content.split('\n')
                    md_content = '\n'.join(
                        line[2:] if line.startswith('# ') else line[1:] if line.startswith('#') else line
                        for line in lines
                    )
                    notebook.cells.append(new_markdown_cell(source=md_content))
                else:
                    notebook.cells.append(new_code_cell(source=content))
            
            i += 2 if is_markdown else 1
        
        return notebook
    
    def _get_default_notebook_metadata(self) -> dict:
        """Returns a default metadata dict for new notebooks."""
        import sys
        py_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        return {
            "kernelspec": {
                "display_name": "Python 3 (ipykernel)",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python",
                "version": py_version,
                "mimetype": "text/x-python",
                "file_extension": ".py"
            }
        }
        
    # --- Async Methods ---
    
    @with_error_handling
    async def async_ipynb_to_pdf(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Asynchronously convert Jupyter notebook to PDF.

        This wraps the synchronous, CPU/IO-bound conversion logic in
        a separate thread to avoid blocking an asyncio event loop.
        """
        output_path = await asyncio.to_thread(
            self.ipynb_to_pdf,
            input_file,
            output_file
        )
        return output_path
    
    @with_error_handling
    async def async_ipynb_to_docx(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Asynchronously convert Jupyter notebook to DOCX.
        """
        output_path = await asyncio.to_thread(
            self.ipynb_to_docx,
            input_file,
            output_file
        )
        return output_path
    
    @with_error_handling
    async def async_py_to_ipynb(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Asynchronously convert Python script to Jupyter notebook.
        """
        output_path = await asyncio.to_thread(
            self.py_to_ipynb,
            input_file,
            output_file
        )
        return output_path

    # --- PDF to Image Conversion ---
    
    @with_error_handling
    def pdf_to_jpg(
        self, 
        input_path: StrOrPath, 
        output_dir: StrOrPath, 
        dpi: int = 150,
        pages: Optional[str] = None,
        output_format: str = 'jpg'
    ) -> dict:
        """
        Convert PDF pages to JPG/PNG images.
        
        Uses pdf2image (Poppler) for high-quality rendering.
        
        Args:
            input_path: Path to the input PDF file
            output_dir: Directory to save output images
            dpi: Image resolution (default 150, higher = better quality but larger files)
            pages: Page specification (e.g., "1,3,5-7" or None for all pages)
            output_format: Output format ('jpg' or 'png')
        
        Returns:
            dict with success status, output files, and any errors
        
        Example:
            result = processor.pdf_to_jpg('document.pdf', './images/', dpi=300)
        """
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            from pdf2image import convert_from_path
            from pdf2image.exceptions import PDFInfoNotInstalledError, PDFPageCountError
        except ImportError:
            return {
                'success': False,
                'error': 'pdf2image not installed. Run: pip install pdf2image',
                'output_files': [],
                'method': 'pdf2image'
            }
        
        input_p = Path(input_path)
        output_d = Path(output_dir)
        
        # Validate input
        if not input_p.exists():
            return {
                'success': False,
                'error': f'Input file not found: {input_path}',
                'output_files': [],
                'method': 'pdf2image'
            }
        
        if not input_p.suffix.lower() == '.pdf':
            return {
                'success': False,
                'error': 'Input must be a PDF file',
                'output_files': [],
                'method': 'pdf2image'
            }
        
        # Create output directory
        output_d.mkdir(parents=True, exist_ok=True)
        
        # Parse pages specification
        page_list = None
        if pages:
            page_list = self._parse_page_range(pages)
        
        try:
            # Convert PDF to images
            logger.info(f"Converting PDF to {output_format.upper()} at {dpi} DPI")
            
            if page_list:
                # Convert specific pages
                images = []
                for page_num in page_list:
                    try:
                        page_images = convert_from_path(
                            str(input_p),
                            dpi=dpi,
                            first_page=page_num,
                            last_page=page_num,
                            fmt=output_format,
                            thread_count=2
                        )
                        images.extend([(page_num, img) for img in page_images])
                    except Exception as e:
                        logger.warning(f"Failed to convert page {page_num}: {e}")
            else:
                # Convert all pages
                raw_images = convert_from_path(
                    str(input_p),
                    dpi=dpi,
                    fmt=output_format,
                    thread_count=2
                )
                images = [(i + 1, img) for i, img in enumerate(raw_images)]
            
            # Save images
            output_files = []
            base_name = input_p.stem
            
            for page_num, image in images:
                output_filename = f"{base_name}_page_{page_num}.{output_format}"
                output_path = output_d / output_filename
                
                if output_format.lower() in ['jpg', 'jpeg']:
                    image.save(str(output_path), 'JPEG', quality=95)
                else:
                    image.save(str(output_path), 'PNG')
                
                output_files.append(str(output_path))
                logger.info(f"Saved page {page_num} to {output_path}")
            
            return {
                'success': True,
                'output_files': output_files,
                'pages_converted': len(output_files),
                'dpi': dpi,
                'format': output_format,
                'method': 'pdf2image'
            }
        
        except PDFInfoNotInstalledError:
            return {
                'success': False,
                'error': 'Poppler not installed. Please install Poppler: https://poppler.freedesktop.org/',
                'output_files': [],
                'method': 'pdf2image'
            }
        except PDFPageCountError as e:
            return {
                'success': False,
                'error': f'Failed to read PDF page count: {e}',
                'output_files': [],
                'method': 'pdf2image'
            }
        except Exception as e:
            logger.error(f"PDF to {output_format.upper()} conversion failed: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'output_files': [],
                'method': 'pdf2image'
            }
    
    def _parse_page_range(self, pages_str: str) -> List[int]:
        """
        Parse a page range string like "1,3,5-7" into a list of page numbers.
        
        Args:
            pages_str: String like "1,3,5-7" or "1-10"
        
        Returns:
            List of page numbers (1-indexed)
        """
        pages = []
        parts = pages_str.replace(' ', '').split(',')
        
        for part in parts:
            if '-' in part:
                try:
                    start, end = part.split('-', 1)
                    start_num = int(start)
                    end_num = int(end)
                    pages.extend(range(start_num, end_num + 1))
                except ValueError:
                    continue
            else:
                try:
                    pages.append(int(part))
                except ValueError:
                    continue
        
        return sorted(set(pages))  # Remove duplicates and sort
    
    @with_error_handling
    async def async_pdf_to_jpg(
        self, 
        input_path: StrOrPath, 
        output_dir: StrOrPath, 
        dpi: int = 150,
        pages: Optional[str] = None,
        output_format: str = 'jpg'
    ) -> dict:
        """
        Asynchronously convert PDF pages to JPG images.
        """
        return await asyncio.to_thread(
            self.pdf_to_jpg,
            input_path,
            output_dir,
            dpi,
            pages,
            output_format
        )

    @with_error_handling
    def py_to_pdf(
        self,
        input_file: StrOrPath,
        output_file: Optional[StrOrPath] = None,
        style: str = 'monokai',
        **kwargs
    ) -> dict:
        """
        Convert a Python script to PDF with syntax highlighting.
        
        Args:
            input_file: Path to the input .py file
            output_file: Path to the output .pdf file (optional)
            style: Pygments style for syntax highlighting (default: monokai)
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and output path
        """
        try:
            from pygments import highlight
            from pygments.lexers import PythonLexer
            from pygments.formatters import HtmlFormatter
        except ImportError:
            return {
                'success': False,
                'error': 'pygments is not installed. Please run pip install pygments'
            }
        
        try:
            from weasyprint import HTML
        except ImportError:
            return {
                'success': False,
                'error': 'weasyprint is not installed. Please run pip install weasyprint'
            }
        
        input_path = Path(input_file)
        if output_file:
            output_path = Path(output_file)
        else:
            output_path = input_path.with_suffix('.pdf')
        
        # Read Python code
        py_code = input_path.read_text(encoding='utf-8')
        
        # Generate HTML with syntax highlighting
        formatter = HtmlFormatter(style=style, full=True, linenos=True)
        html_content = highlight(py_code, PythonLexer(), formatter)
        
        # Convert HTML to PDF
        try:
            HTML(string=html_content).write_pdf(str(output_path))
            return {
                'success': True,
                'output_path': str(output_path),
                'message': f'Successfully converted {input_path.name} to PDF'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to convert to PDF: {str(e)}'
            }

    @with_error_handling
    def py_to_docx(
        self,
        input_file: StrOrPath,
        output_file: Optional[StrOrPath] = None,
        style: str = 'monokai',
        **kwargs
    ) -> dict:
        """
        Convert a Python script to DOCX with syntax highlighting.
        
        Args:
            input_file: Path to the input .py file
            output_file: Path to the output .docx file (optional)
            style: Pygments style for syntax highlighting (default: monokai)
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and output path
        """
        try:
            from pygments import highlight
            from pygments.lexers import PythonLexer
            from pygments.formatters import HtmlFormatter
        except ImportError:
            return {
                'success': False,
                'error': 'pygments is not installed. Please run pip install pygments'
            }
        
        try:
            from docx import Document
            from docx.shared import Pt, RGBColor
            from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
        except ImportError:
            return {
                'success': False,
                'error': 'python-docx is not installed. Please run pip install python-docx'
            }
        
        input_path = Path(input_file)
        if output_file:
            output_path = Path(output_file)
        else:
            output_path = input_path.with_suffix('.docx')
        
        # Read Python code
        py_code = input_path.read_text(encoding='utf-8')
        
        # Create a new DOCX document
        doc = Document()
        
        # Add title
        title = doc.add_heading(f'Python Script: {input_path.name}', 0)
        title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        
        # Add code with monospace font
        para = doc.add_paragraph()
        run = para.add_run(py_code)
        run.font.name = 'Courier New'
        run.font.size = Pt(10)
        
        # Save document
        try:
            doc.save(str(output_path))
            return {
                'success': True,
                'output_path': str(output_path),
                'message': f'Successfully converted {input_path.name} to DOCX'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to convert to DOCX: {str(e)}'
            }
