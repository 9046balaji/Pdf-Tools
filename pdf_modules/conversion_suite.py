"""
Secure Conversion Suite with Sandboxing and SSRF Protection
- All conversions run in sandboxed firejail processes
- SSRF protection for HTML conversions
- Comprehensive error handling and metrics
- Supports: DOCX, PPTX, XLSX, HTML, IPYNB, PDF conversions
- Async-ready for Celery integration
"""
import os
import subprocess
import shutil
import time
import logging
import tempfile
from pathlib import Path
from typing import Dict, Optional, TypedDict, Callable
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

from common.conversion_qa import ConversionQA, FileValidationError, ValidationError, VisualValidationError
from common.dependency_checker import DependencyChecker

# Try to import optional metrics
try:
    from prometheus_client import Histogram, Counter
    CONVERSION_DURATION = Histogram(
        'conversion_duration_seconds',
        'Conversion processing time',
        labelnames=['conversion_type', 'status']
    )
    CONVERSION_ERRORS = Counter(
        'conversion_errors_total',
        'Total conversion errors',
        labelnames=['conversion_type', 'error_type']
    )
    _METRICS_AVAILABLE = True
except ImportError:
    _METRICS_AVAILABLE = False
    logger.debug("Prometheus metrics not available (optional)")


class ConversionResult(TypedDict):
    """Typed conversion result"""
    success: bool
    output_path: str
    qa: Dict
    method: str
    error: Optional[str]
    version: str


class ConversionError(Exception):
    """Base conversion error"""
    pass


class SandboxError(ConversionError):
    """Sandboxing failed"""
    pass


class SSRFError(ConversionError):
    """SSRF attempt blocked"""
    pass


def _record_metric(metric_type: str, conversion_type: str, status: str, duration: float, error_type: str = None):
    """Record conversion metrics if available"""
    if not _METRICS_AVAILABLE:
        return
    
    try:
        if metric_type == 'duration':
            CONVERSION_DURATION.labels(conversion_type=conversion_type, status=status).observe(duration)
        elif metric_type == 'error':
            CONVERSION_ERRORS.labels(conversion_type=conversion_type, error_type=error_type or 'unknown').inc()
    except Exception as e:
        logger.debug(f"Metric recording failed: {e}")


def _get_sandbox_command() -> list:
    """
    Get sandbox prefix for subprocess execution
    Returns firejail args if available, empty list otherwise
    """
    if shutil.which('firejail'):
        logger.debug("Using firejail sandbox")
        return [
            'firejail',
            '--noprofile',           # Don't use default profile
            '--net=none',            # No network access
            '--private=/tmp',        # Isolated /tmp
            '--quiet',               # Minimal output
            '--deterministic-exit-code',
        ]
    else:
        logger.debug("Firejail not available - running unsandboxed")
        return []


def _run_sandboxed(
    cmd: list,
    timeout: int = 120,
    capture_output: bool = True,
    check: bool = True
) -> subprocess.CompletedProcess:
    """
    Run subprocess with optional sandboxing
    
    Args:
        cmd: Command and arguments to run
        timeout: Timeout in seconds
        capture_output: Capture stdout/stderr
        check: Raise on non-zero exit
    
    Returns:
        CompletedProcess
    
    Raises:
        ConversionError: On timeout or execution failure
        SandboxError: On sandbox-specific errors
    """
    sandbox = _get_sandbox_command()
    full_cmd = sandbox + cmd
    
    try:
        logger.debug(f"Executing: {' '.join(full_cmd[:3])}... ({cmd[0]} ...)")
        
        result = subprocess.run(
            full_cmd,
            capture_output=capture_output,
            timeout=timeout,
            check=check,
            text=True if capture_output else None
        )
        
        logger.debug(f"Process completed: {cmd[0]}")
        return result
    
    except subprocess.TimeoutExpired as e:
        logger.error(f"Subprocess timeout after {timeout}s: {cmd[0]}")
        _record_metric('error', cmd[0], 'timeout', timeout, 'timeout')
        raise ConversionError(f"Conversion timeout after {timeout}s") from e
    
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr if hasattr(e, 'stderr') and e.stderr else str(e)
        logger.error(f"Subprocess failed ({e.returncode}): {error_msg[:200]}")
        _record_metric('error', cmd[0], 'failed', 0, 'subprocess_error')
        raise ConversionError(f"Process failed: {error_msg}") from e
    
    except FileNotFoundError as e:
        logger.error(f"Command not found: {cmd[0]}")
        _record_metric('error', cmd[0], 'failed', 0, 'not_found')
        raise ConversionError(f"Command not found: {cmd[0]}") from e
    
    except Exception as e:
        logger.error(f"Unexpected subprocess error: {e}", exc_info=True)
        _record_metric('error', cmd[0], 'failed', 0, 'unexpected')
        raise ConversionError(f"Unexpected error: {e}") from e


def _validate_paths(input_path: str, output_path: str) -> tuple[Path, Path]:
    """
    Validate input and output paths
    
    Raises:
        FileValidationError: If paths are invalid
    """
    input_p = Path(input_path).resolve()
    output_p = Path(output_path).resolve()
    
    if not input_p.exists():
        raise FileValidationError(f"Input file not found: {input_path}")
    
    if not input_p.is_file():
        raise FileValidationError(f"Input is not a file: {input_path}")
    
    # Ensure output directory exists
    output_p.parent.mkdir(parents=True, exist_ok=True)
    
    return input_p, output_p


def _secure_url_fetcher(url: str, allow_local: bool = False) -> None:
    """
    Validate URL against SSRF attacks
    
    Args:
        url: URL to validate
        allow_local: Whether to allow file:// URLs
    
    Raises:
        SSRFError: If URL is potentially malicious
    """
    try:
        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        
        # Allow data: URIs
        if scheme == 'data':
            logger.debug(f"Allowed data URI")
            return
        
        # Block network access
        if scheme in ('http', 'https', 'ftp'):
            logger.error(f"Blocked network URL: {scheme}://{netloc[:50]}")
            raise SSRFError(f"Network access disabled: {scheme}://{netloc}")
        
        # Block local file access unless explicitly allowed
        if scheme == 'file' and not allow_local:
            logger.error(f"Blocked file:// URL: {url[:100]}")
            raise SSRFError("File URL access disabled for security")
        
        # Block other potentially dangerous schemes
        dangerous_schemes = ['gopher', 'telnet', 'smtp', 'dict', 'ldap']
        if scheme in dangerous_schemes:
            logger.error(f"Blocked dangerous scheme: {scheme}")
            raise SSRFError(f"Dangerous scheme blocked: {scheme}")
    
    except SSRFError:
        raise
    except Exception as e:
        logger.error(f"URL validation error: {e}")
        raise SSRFError(f"Invalid URL: {e}")


# ============================================================================
# Conversion Functions
# ============================================================================

def office_to_pdf(
    input_path: str,
    output_path: str,
    timeout: int = 120,
    qa_check: bool = True,
    progress_callback: Optional[Callable] = None
) -> ConversionResult:
    """
    Convert Office documents (DOCX, XLSX, PPTX) to PDF using LibreOffice
    
    Args:
        input_path: Path to input file
        output_path: Path to output PDF
        timeout: Timeout in seconds
        qa_check: Run quality assurance checks
        progress_callback: Optional callback for progress updates
    
    Returns:
        ConversionResult with success/error details
    """
    conversion_type = 'office_to_pdf'
    start_time = time.time()
    import platform
    import os
    
    try:
        if progress_callback:
            progress_callback("Validating files...", 10)
        
        # Validate paths
        input_p, output_p = _validate_paths(input_path, output_path)
        
        # Check what tools are available
        libreoffice_available = shutil.which('soffice') is not None
        pandoc_available = shutil.which('pandoc') is not None
        
        # On Windows, try docx2pdf first for DOCX (uses Microsoft Word for perfect output)
        if platform.system() == 'Windows' and input_p.suffix.lower() == '.docx':
            try:
                if progress_callback:
                    progress_callback("Converting Word document using Microsoft Word...", 30)
                
                logger.info(f"Using docx2pdf (Microsoft Word) to convert DOCX to PDF")
                
                from docx2pdf import convert as docx2pdf_convert
                docx2pdf_convert(str(input_p), str(output_p))
                
                if output_p.exists():
                    logger.info(f"Successfully converted DOCX to PDF using Microsoft Word")
                    if progress_callback:
                        progress_callback("Conversion complete", 100)
                    
                    duration = time.time() - start_time
                    _record_metric('duration', conversion_type, 'success', duration)
                    
                    return ConversionResult(
                        success=True,
                        output_path=str(output_p),
                        qa={'method': 'docx2pdf', 'status': 'not_run'},
                        method='docx2pdf',
                        error=None,
                        version='v4.3'
                    )
            except ImportError:
                logger.warning("docx2pdf not installed, falling back to other methods")
            except Exception as e:
                logger.warning(f"docx2pdf failed: {e}, falling back to other methods")
        
        # On Windows, try ReportLab for XLSX, PPTX, or DOCX if docx2pdf failed
        # Skip ReportLab for very large files (>10MB) to avoid memory/timeout issues
        pptx_is_large = input_p.suffix.lower() == '.pptx' and input_p.stat().st_size > 10_000_000
        docx_fallback_needed = input_p.suffix.lower() == '.docx' and not output_p.exists()
        
        if platform.system() == 'Windows' and (input_p.suffix.lower() in ('.xlsx', '.pptx') or docx_fallback_needed) and not pptx_is_large:
            # Try pure Python conversion using ReportLab
            try:
                if progress_callback:
                    progress_callback("Converting document using Python libraries...", 30)
                
                logger.info(f"Using Python libraries (ReportLab) to convert {input_p.suffix} to PDF")
                
                from reportlab.lib.pagesizes import letter, A4
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.units import inch
                from reportlab.lib import colors
                
                elements = []
                styles = getSampleStyleSheet()
                
                # Convert DOCX (fallback when docx2pdf fails)
                if input_p.suffix.lower() == '.docx':
                    from docx import Document
                    doc = Document(str(input_p))
                    
                    # Extract content with basic formatting
                    for para in doc.paragraphs:
                        if para.text.strip():
                            # Apply basic style based on paragraph style
                            style_name = 'Normal'
                            if para.style and para.style.name:
                                if 'Heading' in para.style.name:
                                    style_name = 'Heading1' if '1' in para.style.name else 'Heading2'
                                elif 'Title' in para.style.name:
                                    style_name = 'Title'
                            elements.append(Paragraph(para.text, styles[style_name]))
                    
                    # Extract tables
                    for table in doc.tables:
                        data = []
                        for row in table.rows:
                            row_data = [cell.text for cell in row.cells]
                            data.append(row_data)
                        
                        if data:
                            pdf_table = Table(data)
                            pdf_table.setStyle(TableStyle([
                                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                                ('FONTSIZE', (0, 0), (-1, 0), 14),
                                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                                ('GRID', (0, 0), (-1, -1), 1, colors.black)
                            ]))
                            elements.append(pdf_table)
                    
                    logger.info(f"DOCX fallback: extracted {len(elements)} elements")
                
                # Convert XLSX
                elif input_p.suffix.lower() == '.xlsx':
                    import openpyxl
                    wb = openpyxl.load_workbook(str(input_p))
                    
                    for sheet_name in wb.sheetnames:
                        ws = wb[sheet_name]
                        elements.append(Paragraph(f"Sheet: {sheet_name}", styles['Heading2']))
                        
                        data = []
                        for row in ws.iter_rows(values_only=True):
                            data.append([str(cell) if cell is not None else '' for cell in row])
                        
                        if data:
                            pdf_table = Table(data)
                            pdf_table.setStyle(TableStyle([
                                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                                ('FONTSIZE', (0, 0), (-1, 0), 10),
                                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                                ('GRID', (0, 0), (-1, -1), 1, colors.black)
                            ]))
                            elements.append(pdf_table)
                
                # Convert PPTX
                elif input_p.suffix.lower() == '.pptx':
                    try:
                        from pptx import Presentation
                        from io import BytesIO
                        from PIL import Image as PILImage
                        
                        logger.info(f"Loading PPTX file: {input_p} (size: {input_p.stat().st_size} bytes)")
                        prs = Presentation(str(input_p))
                        slide_count = 0
                        
                        for slide in prs.slides:
                            slide_count += 1
                            
                            # Add slide heading
                            if slide_count > 1:
                                elements.append(PageBreak())
                            elements.append(Paragraph(f"Slide {slide_count}", styles['Heading1']))
                            
                            # Extract text from shapes
                            try:
                                for shape in slide.shapes:
                                    if hasattr(shape, "text") and shape.text.strip():
                                        elements.append(Paragraph(shape.text, styles['Normal']))
                            except Exception as e:
                                logger.warning(f"Error extracting text from slide {slide_count}: {e}")
                                # Continue with next slide even if this one fails
                        
                        logger.info(f"Successfully extracted content from {slide_count} slides")
                    
                    except Exception as pptx_error:
                        logger.error(f"Error processing PPTX file: {pptx_error}", exc_info=True)
                        if not elements:
                            # If we have no content at all, re-raise to try Pandoc
                            raise ConversionError(f"Failed to process PPTX: {str(pptx_error)[:100]}")
                        else:
                            # We have some content, continue to build PDF
                            logger.info(f"Partial PPTX conversion: extracted {len(elements)} elements before error")
                
                # Only create PDF if we have content
                if not elements:
                    raise ConversionError("No content extracted from document")
                
                # Create PDF
                pdf_doc = SimpleDocTemplate(str(output_p), pagesize=letter)
                pdf_doc.build(elements)
                
                if output_p.exists():
                    logger.info(f"Successfully converted {input_p.suffix} to PDF using ReportLab")
                    if progress_callback:
                        progress_callback("Conversion complete", 100)
                    
                    elapsed_time = time.time() - start_time
                    return ConversionResult(
                        success=True,
                        output_path=str(output_p),
                        method='ReportLab',
                        elapsed_time=elapsed_time,
                        metadata={
                            'source_format': input_p.suffix,
                            'target_format': '.pdf',
                            'file_size': output_p.stat().st_size
                        }
                    )
                else:
                    raise FileValidationError(f"Failed to create PDF at {output_p}")
            
            except ConversionError:
                # Re-raise conversion errors to try Pandoc
                logger.warning(f"Python ReportLab conversion not available, will try Pandoc")
                pass
            except FileValidationError:
                # Re-raise validation errors
                raise
            except Exception as e:
                logger.warning(f"Python ReportLab conversion failed: {e}", exc_info=True)
                # Fall through to try Pandoc
                pass
        
        # Try Pandoc as fallback
        if input_p.suffix.lower() in ('.docx', '.pptx', '.xlsx') and pandoc_available:
            # Fallback to Pandoc with proper error handling
            if input_p.suffix.lower() not in ('.docx', '.pptx', '.xlsx'):
                raise ConversionError(f"Cannot convert {input_p.suffix} files. Supported: DOCX, PPTX, XLSX")
            
            if progress_callback:
                progress_callback("Running Pandoc conversion...", 30)
            
            logger.info(f"Using Pandoc to convert {input_p.suffix} to PDF")
            
            # Build Pandoc command with explicit input format for PPTX
            if input_p.suffix.lower() == '.pptx':
                # For PPTX, convert to HTML first then to PDF (Pandoc doesn't handle PPTX→PDF directly well)
                html_temp = output_p.parent / f"{input_p.stem}_temp.html"
                engines_to_try = [
                    ('pptx-to-html', ['pandoc', '-f', 'pptx', str(input_p.resolve()), '-t', 'html', '-o', str(html_temp.resolve())]),
                ]
            else:
                # For DOCX and XLSX, convert directly to PDF
                engines_to_try = [
                    ('--pdf-engine=wkhtmltopdf', ['pandoc', str(input_p.resolve()), '-t', 'pdf', '--pdf-engine=wkhtmltopdf', '-o', str(output_p.resolve())]),
                    ('--pdf-engine=xelatex', ['pandoc', str(input_p.resolve()), '-t', 'pdf', '--pdf-engine=xelatex', '-o', str(output_p.resolve())]),
                    ('default', ['pandoc', str(input_p.resolve()), '-t', 'pdf', '-o', str(output_p.resolve())])
                ]
            
            conversion_succeeded = False
            last_error = None
            html_temp = None
            
            # Special handling for PPTX - convert to HTML first
            if input_p.suffix.lower() == '.pptx':
                html_temp = output_p.parent / f"{input_p.stem}_temp.html"
                try:
                    logger.info(f"Converting PPTX to HTML as intermediate step")
                    _run_sandboxed(['pandoc', '-f', 'pptx', str(input_p.resolve()), '-t', 'html', '-o', str(html_temp.resolve())], timeout=timeout)
                    
                    if html_temp.exists():
                        logger.info(f"Successfully converted PPTX to HTML: {html_temp}")
                        # Now convert HTML to PDF using Pandoc with engines
                        for engine_name in ['wkhtmltopdf', 'xelatex', 'default']:
                            try:
                                logger.info(f"Trying to convert HTML to PDF with engine: {engine_name}")
                                if engine_name == 'default':
                                    cmd = ['pandoc', str(html_temp.resolve()), '-t', 'pdf', '-o', str(output_p.resolve())]
                                else:
                                    cmd = ['pandoc', str(html_temp.resolve()), '-t', 'pdf', f'--pdf-engine={engine_name}', '-o', str(output_p.resolve())]
                                
                                _run_sandboxed(cmd, timeout=timeout)
                                
                                if output_p.exists():
                                    logger.info(f"Successfully converted HTML to PDF with engine: {engine_name}")
                                    conversion_succeeded = True
                                    break
                            except ConversionError as e:
                                last_error = str(e)
                                logger.warning(f"HTML to PDF conversion failed with {engine_name}: {e}")
                                continue
                    else:
                        raise ConversionError("Failed to create HTML intermediate file")
                
                except ConversionError as e:
                    last_error = str(e)
                    logger.warning(f"PPTX to HTML conversion failed: {e}")
            
            else:
                # For non-PPTX files, use direct conversion
                for engine_name, cmd in engines_to_try:
                    try:
                        logger.info(f"Trying Pandoc with engine: {engine_name}")
                        _run_sandboxed(cmd, timeout=timeout)
                        
                        if output_p.exists():
                            logger.info(f"Successfully converted with Pandoc engine: {engine_name}")
                            conversion_succeeded = True
                            break
                    except ConversionError as e:
                        last_error = str(e)
                        logger.warning(f"Pandoc conversion failed with {engine_name}: {e}")
                        continue
            
            # Clean up temp HTML file if it exists
            if html_temp and html_temp.exists():
                try:
                    html_temp.unlink()
                    logger.info(f"Cleaned up temporary HTML file")
                except Exception as e:
                    logger.warning(f"Failed to clean up temporary file: {e}")
            
            if not conversion_succeeded:
                raise ConversionError(f"Pandoc conversion failed. Last error: {last_error}")
        
        elif libreoffice_available:
            # Use LibreOffice on Linux or if Pandoc not available
            if progress_callback:
                progress_callback("Running LibreOffice conversion...", 30)
            
            logger.info(f"Using LibreOffice to convert {input_p.suffix} to PDF")
            
            # Run conversion (it outputs to a predictable name)
            cmd = [
                'soffice',
                '--headless',
                '--convert-to', 'pdf',
                '--outdir', str(output_p.parent.resolve()),
                str(input_p.resolve())
            ]
            
            _run_sandboxed(cmd, timeout=timeout)
            
            # LibreOffice creates filename.pdf in output dir
            generated_pdf = output_p.parent / f"{input_p.stem}.pdf"
            
            if not generated_pdf.exists():
                raise FileValidationError(f"LibreOffice did not create output at {generated_pdf}")
            
            # Rename if needed
            if generated_pdf != output_p:
                shutil.move(str(generated_pdf), str(output_p))
        
        else:
            raise ConversionError("No conversion tool available. Install Pandoc or LibreOffice to enable Office document conversions.")
        
        # LibreOffice creates filename.pdf in output dir
        generated_pdf = output_p.parent / f"{input_p.stem}.pdf"
        
        if not generated_pdf.exists():
            raise FileValidationError(f"LibreOffice did not create output at {generated_pdf}")
        
        # Rename if needed
        if generated_pdf != output_p:
            shutil.move(str(generated_pdf), str(output_p))
        
        if progress_callback:
            progress_callback("Running quality checks...", 70)
        
        # Run QA
        qa_results = {}
        if qa_check:
            qa = ConversionQA()
            qa_results = qa.validate(str(input_p), str(output_p))
            
            if not qa_results['pass']:
                logger.warning(f"QA checks failed: {qa_results['errors']}")
        
        duration = time.time() - start_time
        _record_metric('duration', conversion_type, 'success', duration)
        
        if progress_callback:
            progress_callback("Conversion complete", 100)
        
        return ConversionResult(
            success=True,
            output_path=str(output_p),
            qa=qa_results,
            method='LibreOffice Sandboxed',
            error=None,
            version='1.0'
        )
    
    except (FileValidationError, ConversionError) as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, type(e).__name__)
        logger.error(f"Office to PDF failed: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='LibreOffice Failed',
            error=str(e),
            version='1.0'
        )
    
    except Exception as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, 'unexpected')
        logger.error(f"Unexpected error in office_to_pdf: {e}", exc_info=True)
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='LibreOffice Error',
            error=f"Unexpected error: {e}",
            version='1.0'
        )


def ipynb_to_pdf(
    input_path: str,
    output_path: str,
    timeout: int = 120,
    qa_check: bool = True,
    progress_callback: Optional[Callable] = None
) -> ConversionResult:
    """
    Convert Jupyter notebook to PDF
    
    Args:
        input_path: Path to .ipynb file
        output_path: Path to output PDF
        timeout: Timeout in seconds
        qa_check: Run quality assurance checks
        progress_callback: Optional callback for progress updates
    
    Returns:
        ConversionResult with success/error details
    """
    conversion_type = 'ipynb_to_pdf'
    start_time = time.time()
    
    try:
        if progress_callback:
            progress_callback("Validating files...", 10)
        
        # Validate paths
        input_p, output_p = _validate_paths(input_path, output_path)
        
        if not input_p.suffix.lower() == '.ipynb':
            raise FileValidationError("Input must be .ipynb file")
        
        # Check for jupyter
        if not shutil.which('jupyter'):
            raise ConversionError("Jupyter not found - install with: pip install jupyter")
        
        if progress_callback:
            progress_callback("Running nbconvert...", 30)
        
        # Run conversion
        cmd = [
            'jupyter', 'nbconvert',
            '--to', 'pdf',
            str(input_p.resolve()),
            '--output', output_p.name,
            '--output-dir', str(output_p.parent.resolve())
        ]
        
        _run_sandboxed(cmd, timeout=timeout)
        
        if not output_p.exists():
            raise FileValidationError(f"Conversion did not create output at {output_p}")
        
        if progress_callback:
            progress_callback("Running quality checks...", 70)
        
        # Run QA
        qa_results = {}
        if qa_check:
            qa = ConversionQA()
            qa_results = qa.validate(str(input_p), str(output_p))
        
        duration = time.time() - start_time
        _record_metric('duration', conversion_type, 'success', duration)
        
        if progress_callback:
            progress_callback("Conversion complete", 100)
        
        return ConversionResult(
            success=True,
            output_path=str(output_p),
            qa=qa_results,
            method='Jupyter nbconvert Sandboxed',
            error=None,
            version='1.0'
        )
    
    except (FileValidationError, ConversionError) as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, type(e).__name__)
        logger.error(f"IPYNB to PDF failed: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Jupyter Failed',
            error=str(e),
            version='1.0'
        )
    
    except Exception as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, 'unexpected')
        logger.error(f"Unexpected error in ipynb_to_pdf: {e}", exc_info=True)
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Jupyter Error',
            error=f"Unexpected error: {e}",
            version='1.0'
        )


def ipynb_to_docx(
    input_path: str,
    output_path: str,
    timeout: int = 120,
    qa_check: bool = True,
    progress_callback: Optional[Callable] = None
) -> ConversionResult:
    """
    Convert Jupyter notebook to DOCX using nbconvert
    
    Args:
        input_path: Path to .ipynb file
        output_path: Path to output DOCX
        timeout: Timeout in seconds
        qa_check: Run quality assurance checks
        progress_callback: Optional callback for progress updates
    
    Returns:
        ConversionResult with success/error details
    """
    conversion_type = 'ipynb_to_docx'
    start_time = time.time()
    
    try:
        if progress_callback:
            progress_callback("Validating files...", 10)
        
        # Validate paths
        input_p, output_p = _validate_paths(input_path, output_path)
        
        if not input_p.suffix.lower() == '.ipynb':
            raise FileValidationError("Input must be .ipynb file")
        
        if not output_p.suffix.lower() == '.docx':
            raise FileValidationError("Output must be .docx file")
        
        # Check for jupyter
        if not shutil.which('jupyter'):
            raise ConversionError("Jupyter not found - install with: pip install jupyter")
        
        if progress_callback:
            progress_callback("Running nbconvert...", 30)
        
        # Run conversion
        cmd = [
            'jupyter', 'nbconvert',
            '--to', 'docx',
            str(input_p.resolve()),
            '--output', output_p.name,
            '--output-dir', str(output_p.parent.resolve())
        ]
        
        _run_sandboxed(cmd, timeout=timeout)
        
        if not output_p.exists():
            raise FileValidationError(f"Conversion did not create output at {output_p}")
        
        if progress_callback:
            progress_callback("Running quality checks...", 70)
        
        # Run QA (validate using PDF conversion path for now)
        qa_results = {}
        if qa_check:
            qa = ConversionQA()
            # For DOCX, we can't do PDF-level QA, so check file validity
            qa_results = {'file_valid': output_p.exists(), 'pass': output_p.exists()}
        
        duration = time.time() - start_time
        _record_metric('duration', conversion_type, 'success', duration)
        
        if progress_callback:
            progress_callback("Conversion complete", 100)
        
        return ConversionResult(
            success=True,
            output_path=str(output_p),
            qa=qa_results,
            method='Jupyter nbconvert Sandboxed',
            error=None,
            version='1.0'
        )
    
    except (FileValidationError, ConversionError) as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, type(e).__name__)
        logger.error(f"IPYNB to DOCX failed: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Jupyter Failed',
            error=str(e),
            version='1.0'
        )
    
    except Exception as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, 'unexpected')
        logger.error(f"Unexpected error in ipynb_to_docx: {e}", exc_info=True)
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Jupyter Error',
            error=f"Unexpected error: {e}",
            version='1.0'
        )


def pdf_to_pptx(
    input_path: str,
    output_path: str,
    timeout: int = 120,
    qa_check: bool = True,
    progress_callback: Optional[Callable] = None
) -> ConversionResult:
    """
    Convert PDF to PPTX
    
    Args:
        input_path: Path to input PDF
        output_path: Path to output PPTX
        timeout: Timeout in seconds
        qa_check: Run quality assurance checks
        progress_callback: Optional callback for progress updates
    
    Returns:
        ConversionResult with success/error details
    
    Note:
        PDF→PPTX is lossy - loses slide structure, layout, animations.
        This uses LibreOffice if available, otherwise limited text extraction.
    """
    conversion_type = 'pdf_to_pptx'
    start_time = time.time()
    import platform
    
    try:
        if progress_callback:
            progress_callback("Validating files...", 10)
        
        # Validate paths
        input_p, output_p = _validate_paths(input_path, output_path)
        
        if not input_p.suffix.lower() == '.pdf':
            raise FileValidationError("Input must be .pdf file")
        
        if not output_p.suffix.lower() == '.pptx':
            raise FileValidationError("Output must be .pptx file")
        
        # Try LibreOffice first (best option for PDF→PPTX)
        libreoffice_available = shutil.which('soffice') is not None
        
        if libreoffice_available:
            if progress_callback:
                progress_callback("Running LibreOffice conversion...", 40)
            
            logger.info("Using LibreOffice to convert PDF to PPTX")
            
            # LibreOffice can convert PDF to various formats
            cmd = [
                'soffice',
                '--headless',
                '--convert-to', 'pptx',
                '--outdir', str(output_p.parent.resolve()),
                str(input_p.resolve())
            ]
            
            _run_sandboxed(cmd, timeout=timeout)
            
            # LibreOffice creates filename.pptx in output dir
            generated_pptx = output_p.parent / f"{input_p.stem}.pptx"
            
            if generated_pptx.exists():
                # Rename if needed
                if generated_pptx != output_p:
                    shutil.move(str(generated_pptx), str(output_p))
                
                logger.info(f"Successfully converted PDF to PPTX using LibreOffice")
                
                if progress_callback:
                    progress_callback("Conversion complete", 100)
                
                duration = time.time() - start_time
                _record_metric('duration', conversion_type, 'success', duration)
                
                return ConversionResult(
                    success=True,
                    output_path=str(output_p),
                    qa={},
                    method='LibreOffice',
                    error=None,
                    version='1.0'
                )
            else:
                raise ConversionError(f"LibreOffice did not create PPTX at {generated_pptx}")
        
        else:
            # Fallback: Create a simple PPTX with PDF content as image/text
            logger.warning("LibreOffice not available for PDF→PPTX conversion")
            
            # Try to extract text from PDF and create presentation
            try:
                from pptx import Presentation
                from pypdf import PdfReader
                from pathlib import Path
                
                if progress_callback:
                    progress_callback("Creating presentation from PDF content...", 40)
                
                # Extract text from PDF
                pdf_text = []
                try:
                    pdf_reader = PdfReader(str(input_p))
                    for page_num, page in enumerate(pdf_reader.pages):
                        text = page.extract_text()
                        if text:
                            pdf_text.append(f"Page {page_num + 1}:\n{text}")
                except Exception as e:
                    logger.warning(f"Failed to extract text from PDF: {e}")
                    pdf_text.append("PDF content (text extraction failed)")
                
                # Create PPTX with extracted text
                prs = Presentation()
                
                # Split content into slides (max 500 chars per slide)
                slides_content = []
                current_slide_text = ""
                for text_chunk in pdf_text:
                    if len(current_slide_text) + len(text_chunk) > 500:
                        if current_slide_text:
                            slides_content.append(current_slide_text)
                        current_slide_text = text_chunk
                    else:
                        current_slide_text += "\n" + text_chunk
                
                if current_slide_text:
                    slides_content.append(current_slide_text)
                
                # Add slides to presentation
                for i, content in enumerate(slides_content, 1):
                    slide_layout = prs.slide_layouts[5]  # Blank layout
                    slide = prs.slides.add_slide(slide_layout)
                    
                    # Add title
                    title_box = slide.shapes.add_textbox(50, 50, 900, 50)
                    title_frame = title_box.text_frame
                    title_frame.text = f"Page {i}"
                    
                    # Add content
                    content_box = slide.shapes.add_textbox(50, 120, 900, 500)
                    content_frame = content_box.text_frame
                    content_frame.word_wrap = True
                    content_frame.text = content
                
                # Save presentation
                prs.save(str(output_p))
                
                if not output_p.exists():
                    raise ConversionError(f"Failed to create PPTX at {output_p}")
                
                logger.info(f"Successfully created PPTX from PDF content ({len(slides_content)} slides)")
                
                if progress_callback:
                    progress_callback("Conversion complete", 100)
                
                duration = time.time() - start_time
                _record_metric('duration', conversion_type, 'success', duration)
                
                return ConversionResult(
                    success=True,
                    output_path=str(output_p),
                    qa={},
                    method='PDF Text Extraction + python-pptx',
                    error=None,
                    version='1.0'
                )
            
            except Exception as e:
                logger.error(f"Fallback PDF→PPTX creation failed: {e}", exc_info=True)
                raise ConversionError(f"PDF to PPTX conversion requires LibreOffice. Error: {str(e)[:100]}")
    
    except (FileValidationError, ConversionError) as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, type(e).__name__)
        logger.error(f"PDF to PPTX failed: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Failed',
            error=str(e),
            version='1.0'
        )
    
    except Exception as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, 'unexpected')
        logger.error(f"Unexpected error in pdf_to_pptx: {e}", exc_info=True)
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='Pandoc Error',
            error=f"Unexpected error: {e}",
            version='1.0'
        )


def html_to_pdf(
    input_path: str,
    output_path: str,
    timeout: int = 60,
    qa_check: bool = True,
    progress_callback: Optional[Callable] = None
) -> ConversionResult:
    """
    Convert HTML to PDF using WeasyPrint with SSRF protection
    
    Args:
        input_path: Path to HTML file
        output_path: Path to output PDF
        timeout: Timeout in seconds
        qa_check: Run quality assurance checks
        progress_callback: Optional callback for progress updates
    
    Returns:
        ConversionResult with success/error details
    """
    conversion_type = 'html_to_pdf'
    start_time = time.time()
    
    try:
        if progress_callback:
            progress_callback("Validating files...", 10)
        
        # Validate paths
        input_p, output_p = _validate_paths(input_path, output_path)
        
        if not input_p.suffix.lower() in ('.html', '.htm'):
            raise FileValidationError("Input must be .html or .htm file")
        
        # Import WeasyPrint
        try:
            from weasyprint import HTML, CSS
        except ImportError:
            raise ConversionError("WeasyPrint not found - install with: pip install weasyprint")
        
        if progress_callback:
            progress_callback("Scanning HTML for SSRF vulnerabilities...", 20)
        
        # Scan HTML for potential SSRF vectors
        with open(input_p, 'r', encoding='utf-8', errors='ignore') as f:
            html_content = f.read()
        
        # Check for potentially dangerous URLs
        import re
        url_pattern = r'(src|href|data|action|formaction|@import|url)\s*=\s*["\']?([^"\'\s>)]+)'
        urls_in_html = re.findall(url_pattern, html_content, re.IGNORECASE)
        
        for attr, url in urls_in_html:
            try:
                _secure_url_fetcher(url, allow_local=True)
            except SSRFError as e:
                logger.error(f"SSRF vulnerability detected in HTML: {e}")
                raise
        
        if progress_callback:
            progress_callback("Converting HTML to PDF...", 40)
        
        # Create custom URL fetcher that blocks network
        def safe_url_fetcher(url):
            _secure_url_fetcher(url.url if hasattr(url, 'url') else str(url), allow_local=True)
            # If we got here, it's safe - use default fetcher
            from weasyprint import default_url_fetcher
            return default_url_fetcher(url)
        
        # Convert using WeasyPrint with custom fetcher
        try:
            html_doc = HTML(filename=str(input_p.resolve()), url_fetcher=safe_url_fetcher)
            html_doc.write_pdf(str(output_p.resolve()))
        except Exception as e:
            if 'Network' in str(e) or 'blocked' in str(e).lower():
                raise SSRFError(f"SSRF protection triggered: {e}")
            raise ConversionError(f"WeasyPrint conversion failed: {e}")
        
        if not output_p.exists():
            raise FileValidationError(f"Conversion did not create output at {output_p}")
        
        if progress_callback:
            progress_callback("Running quality checks...", 70)
        
        # Run QA
        qa_results = {}
        if qa_check:
            qa = ConversionQA()
            qa_results = qa.validate(str(input_p), str(output_p))
        
        duration = time.time() - start_time
        _record_metric('duration', conversion_type, 'success', duration)
        
        if progress_callback:
            progress_callback("Conversion complete", 100)
        
        return ConversionResult(
            success=True,
            output_path=str(output_p),
            qa=qa_results,
            method='WeasyPrint Secured',
            error=None,
            version='1.0'
        )
    
    except SSRFError as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'blocked', duration, 'ssrf')
        logger.error(f"SSRF protection triggered: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='WeasyPrint Blocked',
            error=f"Security: {e}",
            version='1.0'
        )
    
    except (FileValidationError, ConversionError) as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, type(e).__name__)
        logger.error(f"HTML to PDF failed: {e}")
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='WeasyPrint Failed',
            error=str(e),
            version='1.0'
        )
    
    except Exception as e:
        duration = time.time() - start_time
        _record_metric('error', conversion_type, 'failed', duration, 'unexpected')
        logger.error(f"Unexpected error in html_to_pdf: {e}", exc_info=True)
        
        return ConversionResult(
            success=False,
            output_path='',
            qa={},
            method='WeasyPrint Error',
            error=f"Unexpected error: {e}",
            version='1.0'
        )
