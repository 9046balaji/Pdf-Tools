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
