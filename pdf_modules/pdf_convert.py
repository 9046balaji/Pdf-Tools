import os
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
from .pdf_base import with_error_handling
from .pdf_validation import PDFValidationMixin

class PDFConvertMixin(PDFValidationMixin):
    """Mixin class for PDF conversion functionality."""
    
    @with_error_handling
    def ipynb_to_pdf(self, input_file: str, output_file: Optional[str] = None, cleanup: bool = True, **kwargs) -> str:
        """
        Convert Jupyter notebook to PDF.
        
        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .pdf file (optional)
            cleanup: Whether to remove temporary files
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input file
        self._validate_file(input_file)
        
        # Check that input file has .ipynb extension
        if not input_file.endswith('.ipynb'):
            raise ValueError("Input file must have .ipynb extension")
        
        # Determine output file path
        if output_file is None:
            output_file = input_file.replace('.ipynb', '.pdf')
        
        # Try to convert using nbconvert
        try:
            # Use subprocess to call nbconvert
            cmd = [
                'jupyter', 'nbconvert',
                '--to', 'pdf',
                '--output', output_file,
                input_file
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                return f"Successfully converted {input_file} to {output_file}"
            else:
                raise RuntimeError(f"nbconvert failed: {result.stderr}")
                
        except FileNotFoundError:
            # nbconvert not found, try alternative approach
            raise RuntimeError("jupyter nbconvert not found. Please install it with 'pip install nbconvert'")
        except subprocess.TimeoutExpired:
            raise RuntimeError("nbconvert timed out")
    
    @with_error_handling
    def ipynb_to_docx(self, input_file: str, output_file: Optional[str] = None, cleanup: bool = True, **kwargs) -> str:
        """
        Convert Jupyter notebook to Word document.
        
        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .docx file (optional)
            cleanup: Whether to remove temporary files
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input file
        self._validate_file(input_file)
        
        # Check that input file has .ipynb extension
        if not input_file.endswith('.ipynb'):
            raise ValueError("Input file must have .ipynb extension")
        
        # Determine output file path
        if output_file is None:
            output_file = input_file.replace('.ipynb', '.docx')
        
        # Try to convert using nbconvert
        try:
            # Use subprocess to call nbconvert
            cmd = [
                'jupyter', 'nbconvert',
                '--to', 'html',
                '--output', output_file.replace('.docx', '.html'),
                input_file
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                # Convert HTML to DOCX using pandoc
                html_file = output_file.replace('.docx', '.html')
                cmd = [
                    'pandoc',
                    html_file,
                    '-o', output_file
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                
                if cleanup and os.path.exists(html_file):
                    os.remove(html_file)
                
                if result.returncode == 0:
                    return f"Successfully converted {input_file} to {output_file}"
                else:
                    raise RuntimeError(f"pandoc failed: {result.stderr}")
            else:
                raise RuntimeError(f"nbconvert failed: {result.stderr}")
                
        except FileNotFoundError:
            # nbconvert or pandoc not found
            raise RuntimeError("jupyter nbconvert or pandoc not found. Please install them with 'pip install nbconvert pandoc'")
        except subprocess.TimeoutExpired:
            raise RuntimeError("Conversion timed out")
    
    @with_error_handling
    def py_to_ipynb(self, input_file: str, output_file: Optional[str] = None, **kwargs) -> str:
        """
        Convert Python script to Jupyter notebook.
        
        Args:
            input_file: Path to the input .py file
            output_file: Path to the output .ipynb file (optional)
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input file
        self._validate_file(input_file)
        
        # Check that input file has .py extension
        if not input_file.endswith('.py'):
            raise ValueError("Input file must have .py extension")
        
        # Determine output file path
        if output_file is None:
            output_file = input_file.replace('.py', '.ipynb')
        
        # Create a simple conversion by wrapping Python code in notebook format
        with open(input_file, 'r', encoding='utf-8') as f:
            py_code = f.read()
        
        # Create notebook structure
        notebook = {
            "cells": [
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "outputs": [],
                    "source": py_code.splitlines(keepends=True)
                }
            ],
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3"
                },
                "language_info": {
                    "name": "python",
                    "version": "3.8.0"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 4
        }
        
        # Write notebook to file
        import json
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(notebook, f, indent=2)
        
        return f"Successfully converted {input_file} to {output_file}"
    
    @with_error_handling
    def ipynb_to_py(self, input_file: str, output_file: Optional[str] = None, **kwargs) -> str:
        """
        Convert Jupyter notebook to Python script.
        
        Args:
            input_file: Path to the input .ipynb file
            output_file: Path to the output .py file (optional)
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input file
        self._validate_file(input_file)
        
        # Check that input file has .ipynb extension
        if not input_file.endswith('.ipynb'):
            raise ValueError("Input file must have .ipynb extension")
        
        # Determine output file path
        if output_file is None:
            output_file = input_file.replace('.ipynb', '.py')
        
        # Try to convert using nbconvert
        try:
            # Use subprocess to call nbconvert
            cmd = [
                'jupyter', 'nbconvert',
                '--to', 'python',
                '--output', output_file,
                input_file
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                return f"Successfully converted {input_file} to {output_file}"
            else:
                raise RuntimeError(f"nbconvert failed: {result.stderr}")
                
        except FileNotFoundError:
            # nbconvert not found
            raise RuntimeError("jupyter nbconvert not found. Please install it with 'pip install nbconvert'")
        except subprocess.TimeoutExpired:
            raise RuntimeError("nbconvert timed out")


import os
import re
import shutil
import asyncio
import tempfile
from pathlib import Path
from typing import Optional, Union, TypeAlias

# --- Define type aliases for clarity ---
StrOrPath: TypeAlias = Union[str, Path]

# --- Import best-in-class libraries ---
# These are the official APIs, replacing subprocess calls
try:
    import nbformat
    from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell
except ImportError:
    nbformat = None  # Handle missing dependency

try:
    from nbconvert.exporters import PDFExporter, PythonExporter, HTMLExporter
except ImportError:
    PDFExporter, PythonExporter, HTMLExporter = None, None, None  # Handle missing

try:
    import pypandoc
except ImportError:
    pypandoc = None  # Handle missing

try:
    import jupytext
except ImportError:
    jupytext = None  # Handle missing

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

# --- Assumed base classes (from original code) ---
# This code must be present in your project for the mixin to work.
class PDFValidationMixin:
    def _validate_file(self, file_path: str):
        # Placeholder for the validation logic you already have.
        print(f"Validating file: {file_path}")
        if not Path(file_path).exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")

def with_error_handling(func):
    # Placeholder for the decorator you already have.
    # It should be updated to catch ConversionError, DependencyError, etc.
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (ConversionError, DependencyError, InvalidFileTypeError, FileNotFoundError) as e:
            # Your existing logic for logging or re-raising
            print(f"Error in {func.__name__}: {e}")
            raise  # Re-raise the specific, typed exception
    
    # Handle async functions
    if asyncio.iscoroutinefunction(func):
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except (ConversionError, DependencyError, InvalidFileTypeError, FileNotFoundError) as e:
                print(f"Error in {func.__name__}: {e}")
                raise
        return async_wrapper
    
    return wrapper
# --- End of assumed base classes ---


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
    ) -> tuple[Path, Path]:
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
    def ipynb_to_pdf(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Convert Jupyter notebook to PDF using the nbconvert Python API.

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
    def ipynb_to_py(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Convert Jupyter notebook to Python script using the nbconvert Python API.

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
        cleanup: bool = True
    ) -> Path:
        """
        Convert Jupyter notebook to DOCX via an intermediate HTML step.
        This uses nbconvert (for best HTML output) and pypandoc.

        Args:
            cleanup: If True (default), the intermediate .html file is deleted.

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
        
        # Use a context manager for reliable cleanup of the temp file
        with tempfile.NamedTemporaryFile(suffix=".html", delete=cleanup) as tmp_html:
            html_path = Path(tmp_html.name)
            
            # 1. Convert IPYNB -> HTML (using nbconvert for rich output)
            self._run_nbconvert_export(HTMLExporter, input_path, html_path, "w")

            # 2. Convert HTML -> DOCX (using pandoc)
            try:
                # pypandoc will find the binary.
                # ensure_pandoc_installed() can be used to auto-download.
                pypandoc.convert_file(
                    str(html_path),
                    'docx',
                    format='html',
                    outputfile=str(output_path),
                    extra_args=['--standalone']
                )
            except OSError:
                raise DependencyError(
                    "pandoc binary not found and pypandoc auto-install failed. "
                    "Please install pandoc manually."
                )
            except Exception as e:
                raise ConversionError(f"pandoc (HTML->DOCX) failed: {e}") from e

        return output_path

    @with_error_handling
    def py_to_ipynb(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Convert Python script to Jupyter notebook.
        
        Uses jupytext (best-in-class) if available, falling back to a
        robust manual parser that recognizes '# %%' and '# %% [markdown]' cells.

        Returns:
            Path to the generated .ipynb file.
        """
        input_path, output_path = self._prepare_io_paths(
            input_file, output_file, ".py", ".ipynb"
        )
        
        # --- Strategy 1: Best-in-Class (jupytext) ---
        if jupytext:
            try:
                nb = jupytext.read(str(input_path))
                jupytext.write(nb, str(output_path))
                return output_path
            except Exception as e:
                # Log warning and fall back to manual parser
                print(f"Warning: jupytext conversion failed ({e}), "
                      "falling back to simple parser.")

        # --- Strategy 2: Robust Fallback (nbformat) ---
        if nbformat is None:
            raise DependencyError(
                "nbformat is not installed. "
                "Please run 'pip install nbformat'"
            )
            
        with open(input_path, 'r', encoding='utf-8') as f:
            py_code = f.read()

        # Regex to split on lines that start with '# %%' or '# %% [markdown]'
        # This is the standard VS Code/Spyder/Jupyter cell marker
        cell_splits = re.split(r'^\s*#\s*%%\s*(\[markdown\])?\s*$', py_code, flags=re.MULTILINE)
        
        cells = []
        # The first split is code before the first marker
        if cell_splits[0].strip():
            cells.append(new_code_cell(cell_splits[0]))

        # re.split captures the group, so we get [code, marker, code, marker, ...]
        it = iter(cell_splits[1:])
        for marker, source in zip(it, it):
            source = source.lstrip('\n') # Remove leading newline
            if marker == '[markdown]':
                # For markdown, strip the comment '#' from each line
                markdown_source = '\n'.join(
                    line.lstrip('#').lstrip(' ') for line in source.splitlines()
                )
                cells.append(new_markdown_cell(markdown_source))
            else:
                cells.append(new_code_cell(source))

        # If no markers were found, 'cells' is empty and cell_splits just has
        # the original code. Fall back to the original single-cell logic.
        if not cells and not any(it):
            cells.append(new_code_cell(py_code))

        # Create the notebook structure
        notebook = new_notebook(cells=cells, metadata=self._get_default_notebook_metadata())
        
        try:
            nbformat.write(notebook, str(output_path))
        except Exception as e:
            raise ConversionError(f"nbformat failed to write notebook: {e}") from e
            
        return output_path
    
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
        
    # --- Async Method Demonstration ---
    
    @with_error_handling
    async def async_ipynb_to_pdf(self, input_file: StrOrPath, output_file: Optional[StrOrPath] = None) -> Path:
        """
        Asynchronously convert Jupyter notebook to PDF.

        This wraps the synchronous, CPU/IO-bound conversion logic in
        a separate thread to avoid blocking an asyncio event loop.
        """
        # asyncio.to_thread (Python 3.9+) is the correct way to
        # run blocking sync code in an async context.
        try:
            output_path = await asyncio.to_thread(
                self.ipynb_to_pdf,  # Pass the bound sync method
                input_file,
                output_file
            )
            return output_path
        except Exception as e:
            # The exception from the thread will be re-raised here.
            # We let the @with_error_handling decorator manage it.
            raise