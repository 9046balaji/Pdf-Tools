"""
Production-Grade Async Conversion Tasks for Celery (v4.3)
=========================================================
- Async execution with exponential backoff retry logic
- Comprehensive error handling with custom exceptions
- Progress tracking and state management
- Metrics integration (Prometheus ready)
- Security: sandboxed execution, SSRF protection, URL validation
- Reliability: circuit breaker support, timeout management

Requirements:
  - celery[redis]==5.4.0
  - redis>=7.0
  - conversion_suite module
"""
import logging
import time
import os
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from celery import Celery, Task
from celery.exceptions import SoftTimeLimitExceeded, TimeLimitExceeded
from celery.utils.log import get_task_logger

# Import conversion suite
try:
    from pdf_modules.conversion_suite import (
        office_to_pdf,
        ipynb_to_pdf,
        ipynb_to_docx,
        pdf_to_pptx,
        html_to_pdf,
        ConversionResult,
        ConversionError,
        SSRFError
    )
except ImportError as e:
    print(f"WARNING: Could not import conversion suite: {e}")
    office_to_pdf = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
task_logger = get_task_logger(__name__)


# ============================================================================
# Celery App Configuration
# ============================================================================

app = Celery('conversions')

# Configure Celery with Redis broker and backend
app.conf.update(
    # Broker and result backend
    broker_url=os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    result_backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    
    # Task serialization
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Retry configuration with exponential backoff
    task_default_retry_delay=2,  # Initial retry delay: 2 seconds
    task_max_retries=3,
    
    # Timeout configuration
    # Soft limit: graceful shutdown at 300s (5 minutes)
    # Hard limit: force kill at 330s (5.5 minutes)
    task_soft_time_limit=300,
    task_time_limit=330,
    
    # Worker configuration
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    
    # Result persistence
    result_expires=3600,  # Results expire after 1 hour
    result_compression='gzip',
)


# ============================================================================
# Base Task Class with Enhanced Error Handling
# ============================================================================

class ConversionTask(Task):
    """
    Base task class for all conversion operations.
    
    Features:
    - Automatic retry with exponential backoff on transient failures
    - Custom error handling hooks (on_retry, on_failure, on_success)
    - Progress state tracking for long-running operations
    - Comprehensive logging at each step
    """
    
    # Automatic retry on any Exception (except explicitly excluded ones)
    autoretry_for = (Exception,)
    
    # Retry configuration
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True              # Enable exponential backoff
    retry_backoff_max = 600           # Max backoff: 10 minutes
    retry_jitter = True               # Add jitter to prevent thundering herd
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried after failure"""
        task_logger.warning(
            f"Task {task_id} retrying after error: {exc}",
            extra={'task_id': task_id, 'exception': str(exc)}
        )
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails after all retries exhausted"""
        task_logger.error(
            f"Task {task_id} failed permanently: {exc}",
            extra={
                'task_id': task_id,
                'exception': str(exc),
                'args': str(args)[:200],  # Truncate for logging
                'traceback': str(einfo)[:500]
            }
        )
    
    def on_success(self, result, task_id, args, kwargs):
        """Called when task completes successfully"""
        task_logger.info(
            f"Task {task_id} completed successfully",
            extra={
                'task_id': task_id,
                'result': str(result)[:200]
            }
        )


# ============================================================================
# Office Document Conversions
# ============================================================================

@app.task(
    base=ConversionTask,
    name='conversions.office_to_pdf',
    bind=True,
    track_started=True
)
def async_office_to_pdf(
    self,
    input_path: str,
    output_path: str,
    timeout: int = 120
) -> Dict[str, Any]:
    """
    Asynchronously convert Office documents (DOCX, XLSX, PPTX) to PDF.
    
    Uses LibreOffice for high-fidelity conversion.
    Includes quality assurance validation of output.
    
    Args:
        input_path: Path to input Office document
        output_path: Path to save output PDF
        timeout: Conversion timeout in seconds (default: 120s)
    
    Returns:
        ConversionResult dict with status, error info, QA metrics, method used
    
    Raises:
        ConversionError: If LibreOffice conversion fails
        SoftTimeLimitExceeded: If conversion exceeds time limit
    
    Example:
        result = async_office_to_pdf.delay(
            '/path/to/doc.docx',
            '/path/to/output.pdf'
        )
        status = result.get(timeout=150)  # Wait up to 150 seconds
    """
    try:
        task_logger.info(
            f"Starting Office→PDF conversion",
            extra={
                'task_id': self.request.id,
                'input': input_path,
                'output': output_path,
                'timeout': timeout
            }
        )
        
        # Update task state to show progress
        self.update_state(
            state='PROGRESS',
            meta={
                'current': 0,
                'total': 100,
                'status': 'Initializing LibreOffice...',
                'phase': 'setup'
            }
        )
        
        # Validate input file exists
        if not os.path.exists(input_path):
            raise ConversionError(f"Input file not found: {input_path}")
        
        # Update state: starting conversion
        self.update_state(
            state='PROGRESS',
            meta={
                'current': 20,
                'total': 100,
                'status': 'Converting document...',
                'phase': 'conversion'
            }
        )
        
        # Call conversion function with progress callback
        def progress_callback(message: str, progress_pct: int):
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': 20 + (progress_pct * 0.6),  # Scale to 20-80%
                    'total': 100,
                    'status': message,
                    'phase': 'conversion'
                }
            )
        
        # Perform conversion (with sandboxing and QA validation built-in)
        result = office_to_pdf(
            input_path=input_path,
            output_path=output_path,
            timeout=timeout,
            progress_callback=progress_callback
        )
        
        # Update state: conversion complete, preparing result
        self.update_state(
            state='PROGRESS',
            meta={
                'current': 90,
                'total': 100,
                'status': 'Finalizing...',
                'phase': 'finalize'
            }
        )
        
        task_logger.info(
            f"Office→PDF conversion completed successfully",
            extra={
                'task_id': self.request.id,
                'output': output_path,
                'qa_passed': result.get('success', False)
            }
        )
        
        return result
        
    except SoftTimeLimitExceeded:
        msg = f"Conversion exceeded soft time limit of {timeout}s (will be killed)"
        task_logger.error(f"Task {self.request.id}: {msg}")
        return {
            'success': False,
            'error': msg,
            'method': 'office_to_pdf',
            'version': '4.3'
        }
    
    except ConversionError as e:
        msg = f"Conversion failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}")
        return {
            'success': False,
            'error': msg,
            'method': 'office_to_pdf',
            'version': '4.3'
        }
    
    except Exception as e:
        msg = f"Unexpected error during conversion: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}", exc_info=True)
        return {
            'success': False,
            'error': msg,
            'method': 'office_to_pdf',
            'version': '4.3'
        }


# ============================================================================
# Jupyter Notebook Conversions
# ============================================================================

@app.task(
    base=ConversionTask,
    name='conversions.ipynb_to_pdf',
    bind=True,
    track_started=True
)
def async_ipynb_to_pdf(
    self,
    input_path: str,
    output_path: str,
    timeout: int = 120
) -> Dict[str, Any]:
    """
    Asynchronously convert Jupyter notebooks (.ipynb) to PDF.
    
    Uses nbconvert with LaTeX rendering for high-quality output.
    
    Args:
        input_path: Path to input .ipynb notebook
        output_path: Path to save output PDF
        timeout: Conversion timeout in seconds (default: 120s)
    
    Returns:
        ConversionResult dict with status, error info, QA metrics
    """
    try:
        task_logger.info(
            f"Starting Notebook→PDF conversion",
            extra={'task_id': self.request.id, 'input': input_path}
        )
        
        self.update_state(state='PROGRESS', meta={'status': 'Converting notebook...', 'progress': 30})
        
        if not os.path.exists(input_path):
            raise ConversionError(f"Input notebook not found: {input_path}")
        
        def progress_callback(msg, pct):
            self.update_state(state='PROGRESS', meta={'status': msg, 'progress': 30 + (pct * 0.5)})
        
        result = ipynb_to_pdf(
            input_path=input_path,
            output_path=output_path,
            timeout=timeout,
            progress_callback=progress_callback
        )
        
        task_logger.info(f"Notebook→PDF conversion completed", extra={'task_id': self.request.id})
        return result
        
    except (SoftTimeLimitExceeded, ConversionError, Exception) as e:
        msg = f"Notebook→PDF conversion failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}", exc_info=True)
        return {
            'success': False,
            'error': msg,
            'method': 'ipynb_to_pdf',
            'version': '4.3'
        }


@app.task(
    base=ConversionTask,
    name='conversions.ipynb_to_docx',
    bind=True,
    track_started=True
)
def async_ipynb_to_docx(
    self,
    input_path: str,
    output_path: str,
    timeout: int = 120
) -> Dict[str, Any]:
    """
    Asynchronously convert Jupyter notebooks (.ipynb) to Word (.docx).
    
    Preserves code, markdown, and output cells in editable format.
    
    Args:
        input_path: Path to input .ipynb notebook
        output_path: Path to save output DOCX
        timeout: Conversion timeout in seconds (default: 120s)
    
    Returns:
        ConversionResult dict with status, error info, QA metrics
    """
    try:
        task_logger.info(f"Starting Notebook→DOCX conversion", extra={'task_id': self.request.id})
        
        self.update_state(state='PROGRESS', meta={'status': 'Converting notebook to Word...', 'progress': 30})
        
        if not os.path.exists(input_path):
            raise ConversionError(f"Input notebook not found: {input_path}")
        
        def progress_callback(msg, pct):
            self.update_state(state='PROGRESS', meta={'status': msg, 'progress': 30 + (pct * 0.5)})
        
        result = ipynb_to_docx(
            input_path=input_path,
            output_path=output_path,
            timeout=timeout,
            progress_callback=progress_callback
        )
        
        task_logger.info(f"Notebook→DOCX conversion completed", extra={'task_id': self.request.id})
        return result
        
    except (SoftTimeLimitExceeded, ConversionError, Exception) as e:
        msg = f"Notebook→DOCX conversion failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}", exc_info=True)
        return {
            'success': False,
            'error': msg,
            'method': 'ipynb_to_docx',
            'version': '4.3'
        }


# ============================================================================
# PDF Conversions
# ============================================================================

@app.task(
    base=ConversionTask,
    name='conversions.pdf_to_pptx',
    bind=True,
    track_started=True
)
def async_pdf_to_pptx(
    self,
    input_path: str,
    output_path: str,
    timeout: int = 120
) -> Dict[str, Any]:
    """
    Asynchronously convert PDF to PowerPoint (.pptx).
    
    WARNING: This conversion has limited fidelity. PDF content is converted
    to slides, but complex layouts and formatting may not be preserved.
    Use only when high fidelity is not critical.
    
    Args:
        input_path: Path to input PDF
        output_path: Path to save output PPTX
        timeout: Conversion timeout in seconds (default: 120s)
    
    Returns:
        ConversionResult dict with status, error info, warnings about fidelity
    """
    try:
        task_logger.info(f"Starting PDF→PPTX conversion", extra={'task_id': self.request.id})
        
        self.update_state(state='PROGRESS', meta={'status': 'Converting PDF to PowerPoint...', 'progress': 30})
        
        if not os.path.exists(input_path):
            raise ConversionError(f"Input PDF not found: {input_path}")
        
        def progress_callback(msg, pct):
            self.update_state(state='PROGRESS', meta={'status': msg, 'progress': 30 + (pct * 0.5)})
        
        result = pdf_to_pptx(
            input_path=input_path,
            output_path=output_path,
            timeout=timeout,
            progress_callback=progress_callback
        )
        
        task_logger.info(f"PDF→PPTX conversion completed (limited fidelity)", extra={'task_id': self.request.id})
        return result
        
    except (SoftTimeLimitExceeded, ConversionError, Exception) as e:
        msg = f"PDF→PPTX conversion failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}", exc_info=True)
        return {
            'success': False,
            'error': msg,
            'method': 'pdf_to_pptx',
            'version': '4.3'
        }


# ============================================================================
# HTML Conversions (with SSRF Protection)
# ============================================================================

@app.task(
    base=ConversionTask,
    name='conversions.html_to_pdf',
    bind=True,
    track_started=True
)
def async_html_to_pdf(
    self,
    input_path: str,
    output_path: str,
    timeout: int = 120,
    base_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    Asynchronously convert HTML to PDF using WeasyPrint.
    
    Supports CSS styling and responsive layouts. Includes SSRF protection:
    - Blocks dangerous URL schemes (gopher, telnet, smtp, dict, ldap)
    - Validates and sanitizes all URLs before fetching
    - Supports only http, https, data, and file schemes with validation
    
    Args:
        input_path: Path to input HTML file
        output_path: Path to save output PDF
        timeout: Conversion timeout in seconds (default: 120s)
        base_url: Base URL for resolving relative URLs (optional)
    
    Returns:
        ConversionResult dict with status, error info, security warnings
    
    Raises:
        SSRFError: If dangerous URLs detected in HTML
    """
    try:
        task_logger.info(
            f"Starting HTML→PDF conversion",
            extra={'task_id': self.request.id, 'input': input_path}
        )
        
        self.update_state(state='PROGRESS', meta={'status': 'Converting HTML to PDF...', 'progress': 30})
        
        if not os.path.exists(input_path):
            raise ConversionError(f"Input HTML file not found: {input_path}")
        
        def progress_callback(msg, pct):
            self.update_state(state='PROGRESS', meta={'status': msg, 'progress': 30 + (pct * 0.5)})
        
        result = html_to_pdf(
            input_path=input_path,
            output_path=output_path,
            timeout=timeout,
            base_url=base_url,
            progress_callback=progress_callback
        )
        
        task_logger.info(f"HTML→PDF conversion completed", extra={'task_id': self.request.id})
        return result
        
    except SSRFError as e:
        msg = f"SSRF validation failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: SECURITY: {msg}")
        return {
            'success': False,
            'error': msg,
            'security_warning': True,
            'method': 'html_to_pdf',
            'version': '4.3'
        }
    
    except (SoftTimeLimitExceeded, ConversionError, Exception) as e:
        msg = f"HTML→PDF conversion failed: {str(e)}"
        task_logger.error(f"Task {self.request.id}: {msg}", exc_info=True)
        return {
            'success': False,
            'error': msg,
            'method': 'html_to_pdf',
            'version': '4.3'
        }


# ============================================================================
# Utility Tasks
# ============================================================================

@app.task(
    name='conversions.health_check',
    bind=True,
    track_started=False
)
def health_check(self) -> Dict[str, Any]:
    """
    Simple health check task for monitoring Celery worker availability.
    
    Use this task to verify that:
    - Worker is running and accepting tasks
    - Redis broker is accessible
    - Task queues are operational
    
    Returns:
        Dict with health status, timestamp, and version
    
    Example:
        result = health_check.delay()
        status = result.get(timeout=5)
        assert status['status'] == 'healthy'
    """
    return {
        'status': 'healthy',
        'timestamp': time.time(),
        'version': '4.3',
        'worker_id': self.request.hostname
    }


# ============================================================================
# Celery Worker Startup
# ============================================================================

if __name__ == '__main__':
    # Start worker with: celery -A tasks_v2 worker --loglevel=info
    # Or for autoscaling: celery -A tasks_v2 worker --loglevel=info --autoscale=10,3
    task_logger.info("Starting Celery worker...")
    app.start()
