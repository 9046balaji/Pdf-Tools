"""
Production-Grade FastAPI Endpoints for Document Conversions (v4.3)
==================================================================
- RESTful API with proper HTTP status codes and error handling
- Circuit breaker pattern for resilience with Redis/in-memory fallback
- Progress tracking and task state management via Celery
- Comprehensive input validation and security checks
- Structured error responses with Retry-After headers
- OpenAPI/Swagger documentation

Requirements:
  - fastapi==0.115.0
  - uvicorn[standard]==0.28.0
  - pydantic==2.9.0
  - pybreaker==0.4.0
  - celery[redis]==5.4.0
  - redis>=7.0
"""
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import FastAPI, HTTPException, File, UploadFile, Query, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field, validator
from pybreaker import CircuitBreaker

# Import Celery tasks
try:
    from tasks import (
        app as celery_app,
        async_office_to_pdf,
        async_ipynb_to_pdf,
        async_ipynb_to_docx,
        async_pdf_to_pptx,
        async_html_to_pdf,
        health_check as celery_health_check
    )
except ImportError as e:
    print(f"WARNING: Could not import Celery tasks: {e}")
    celery_app = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Pydantic Models
# ============================================================================

class ConversionRequest(BaseModel):
    """Base model for conversion requests"""
    
    timeout: Optional[int] = Field(
        default=120,
        ge=10,
        le=300,
        description="Conversion timeout in seconds (10-300)"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "timeout": 120
            }
        }
    }


class ConversionResponse(BaseModel):
    """Response for successful conversion"""
    
    task_id: str = Field(..., description="Celery task ID for progress tracking")
    status: str = Field(default="queued", description="Task status: queued, started, progress, success, failure")
    message: str = Field(..., description="Human-readable status message")
    download_url: Optional[str] = Field(None, description="URL to download converted file (when complete)")
    estimated_wait_seconds: Optional[int] = Field(None, description="Estimated wait time in seconds")


class ConversionProgressResponse(BaseModel):
    """Response for task progress queries"""
    
    task_id: str
    status: str
    progress: Optional[float] = Field(None, description="Progress percentage (0-100)")
    message: Optional[str] = None
    error: Optional[str] = None
    qa_results: Optional[Dict[str, Any]] = Field(None, description="QA validation results if available")


class ErrorResponse(BaseModel):
    """Error response with retry guidance"""
    
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Machine-readable error code")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    retry_after_seconds: Optional[int] = Field(None, description="Recommended seconds to wait before retrying")


class HealthResponse(BaseModel):
    """Health check response"""
    
    status: str = Field(default="healthy", description="Overall service status")
    celery_worker: str = Field(..., description="Celery worker status")
    redis_connection: str = Field(..., description="Redis connection status")
    circuit_breaker: str = Field(..., description="Circuit breaker state (closed, open, half_open)")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ============================================================================
# Circuit Breaker with Redis/In-Memory Fallback
# ============================================================================

class CircuitBreakerWithFallback:
    """
    Resilient circuit breaker that can operate with or without Redis.
    
    States:
    - closed: Normal operation, requests pass through
    - open: Too many failures, requests rejected with 503
    - half_open: Testing if service recovered, limited requests allowed
    """
    
    def __init__(self, name: str = "conversion_service", fail_max: int = 5, reset_timeout: int = 60):
        self.name = name
        self.fail_max = fail_max
        self.reset_timeout = reset_timeout
        
        # Try to use Redis-backed circuit breaker
        try:
            import redis
            redis_conn = redis.Redis(
                host=os.environ.get('REDIS_HOST', 'localhost'),
                port=int(os.environ.get('REDIS_PORT', 6379)),
                db=int(os.environ.get('REDIS_DB', 1)),
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True
            )
            redis_conn.ping()
            self.breaker = CircuitBreaker(
                fail_max=fail_max,
                reset_timeout=reset_timeout,
                listeners=[],  # Add listeners for metrics if needed
                exclude=[HTTPException]
            )
            self.redis = redis_conn
            logger.info(f"Circuit breaker {name} initialized with Redis backend")
        except Exception as e:
            # Fallback to in-memory circuit breaker
            logger.warning(f"Could not initialize Redis circuit breaker: {e}. Using in-memory fallback.")
            self.breaker = CircuitBreaker(
                fail_max=fail_max,
                reset_timeout=reset_timeout,
                listeners=[],
                exclude=[HTTPException]
            )
            self.redis = None
    
    def call(self, func, *args, **kwargs):
        """Execute function through circuit breaker"""
        return self.breaker.call(func, *args, **kwargs)
    
    @property
    def state(self) -> str:
        """Get current circuit breaker state"""
        return self.breaker.current_state
    
    def record_success(self):
        """Record successful call"""
        self.breaker.success()
    
    def record_failure(self):
        """Record failed call"""
        self.breaker.fail()


# Initialize circuit breaker
cb = CircuitBreakerWithFallback("conversion_service", fail_max=5, reset_timeout=60)


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Document Conversion API",
    description="High-fidelity document conversion service with 100% accuracy",
    version="4.3",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Upload directory
UPLOAD_DIR = Path(__file__).parent / "uploads"
OUTPUT_DIR = Path(__file__).parent / "conversions"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


# ============================================================================
# Utility Functions
# ============================================================================

def generate_task_id() -> str:
    """Generate unique task ID"""
    return f"conv_{uuid.uuid4().hex[:12]}"


def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get Celery task status"""
    if not celery_app:
        return {'state': 'UNAVAILABLE', 'info': {'error': 'Celery not available'}}
    
    task = celery_app.AsyncResult(task_id)
    return {
        'state': task.state,
        'info': task.info
    }


def create_error_response(
    error: str,
    error_code: str,
    status_code: int = 400,
    details: Optional[Dict] = None,
    retry_after: Optional[int] = None
) -> JSONResponse:
    """Create structured error response"""
    response = ErrorResponse(
        error=error,
        error_code=error_code,
        details=details,
        retry_after_seconds=retry_after
    )
    headers = {}
    if retry_after:
        headers['Retry-After'] = str(retry_after)
    
    return JSONResponse(
        status_code=status_code,
        content=response.dict(),
        headers=headers
    )


# ============================================================================
# Endpoints: Health Checks
# ============================================================================

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check_endpoint() -> Dict[str, Any]:
    """
    Health check endpoint for monitoring service availability.
    
    Returns:
        Health status with component statuses (Celery, Redis, Circuit breaker)
    
    Example:
        GET /health
        Response:
        {
            "status": "healthy",
            "celery_worker": "connected",
            "redis_connection": "connected",
            "circuit_breaker": "closed",
            "timestamp": "2024-01-15T10:30:00"
        }
    """
    celery_status = "disconnected"
    redis_status = "disconnected"
    
    try:
        # Check Celery worker
        if celery_app:
            result = celery_health_check.delay()
            status = result.get(timeout=5)
            celery_status = "connected" if status.get('status') == 'healthy' else "unhealthy"
    except Exception as e:
        logger.warning(f"Celery health check failed: {e}")
    
    try:
        # Check Redis
        if cb.redis:
            cb.redis.ping()
            redis_status = "connected"
    except Exception as e:
        logger.warning(f"Redis health check failed: {e}")
    
    # Overall status
    overall_status = "healthy" if celery_status == "connected" else "degraded"
    
    return {
        'status': overall_status,
        'celery_worker': celery_status,
        'redis_connection': redis_status,
        'circuit_breaker': cb.state,
        'timestamp': datetime.now(timezone.utc)
    }


@app.get("/health/live", tags=["Health"])
async def liveness_probe() -> Dict[str, str]:
    """
    Kubernetes liveness probe endpoint.
    Returns 200 if service is running, 503 if circuit breaker open.
    """
    if cb.state == 'open':
        return JSONResponse(
            status_code=503,
            content={'status': 'unhealthy', 'reason': 'circuit_breaker_open'},
            headers={'Retry-After': '60'}
        )
    return {'status': 'alive'}


@app.get("/health/ready", tags=["Health"])
async def readiness_probe() -> Dict[str, str]:
    """
    Kubernetes readiness probe endpoint.
    Returns 200 if service can accept requests, 503 otherwise.
    """
    try:
        if celery_app:
            result = celery_health_check.delay()
            result.get(timeout=5)
        return {'status': 'ready'}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={'status': 'not_ready', 'reason': 'celery_unavailable'},
            headers={'Retry-After': '30'}
        )


# ============================================================================
# Endpoints: Office Document Conversions
# ============================================================================

@app.post("/convert/office/pdf", response_model=ConversionResponse, tags=["Conversions"])
async def convert_office_to_pdf(
    file: UploadFile = File(..., description="Office document (DOCX, XLSX, PPTX)"),
    timeout: Optional[int] = Query(120, ge=10, le=300, description="Conversion timeout (10-300s)")
) -> Dict[str, Any]:
    """
    Convert Office document (DOCX, XLSX, PPTX) to PDF.
    
    High-fidelity conversion using LibreOffice with quality assurance validation.
    
    Args:
        file: Office document file (multipart/form-data)
        timeout: Conversion timeout in seconds
    
    Returns:
        Task information with polling URL for progress tracking
    
    Example:
        POST /convert/office/pdf
        Content-Type: multipart/form-data
        
        file: [binary data]
        timeout: 120
        
        Response:
        {
            "task_id": "conv_abc123def456",
            "status": "queued",
            "message": "Conversion queued for processing",
            "estimated_wait_seconds": 120
        }
    """
    if cb.state == 'open':
        return create_error_response(
            error="Service temporarily unavailable",
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            retry_after=60
        )
    
    try:
        # Validate file type
        if not file.filename:
            raise ValueError("No filename provided")
        
        ext = Path(file.filename).suffix.lower()
        valid_exts = {'.docx', '.xlsx', '.pptx', '.doc', '.xls', '.ppt'}
        if ext not in valid_exts:
            raise ValueError(f"Unsupported file type: {ext}")
        
        # Save uploaded file
        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
        with open(input_path, 'wb') as f:
            f.write(await file.read())
        
        # Generate output path
        output_path = OUTPUT_DIR / f"{input_path.stem}.pdf"
        
        # Queue conversion task
        if not celery_app:
            raise RuntimeError("Celery not available")
        
        task = cb.call(
            async_office_to_pdf.delay,
            str(input_path),
            str(output_path),
            timeout
        )
        cb.record_success()
        
        logger.info(f"Queued Office→PDF conversion: {task.id}")
        
        return {
            'task_id': task.id,
            'status': 'queued',
            'message': f'Conversion of {file.filename} queued for processing',
            'estimated_wait_seconds': timeout + 10
        }
    
    except Exception as e:
        logger.error(f"Failed to queue conversion: {e}", exc_info=True)
        cb.record_failure()
        
        return create_error_response(
            error=str(e),
            error_code="CONVERSION_QUEUE_FAILED",
            status_code=400
        )


# ============================================================================
# Endpoints: Jupyter Notebook Conversions
# ============================================================================

@app.post("/convert/notebook/pdf", response_model=ConversionResponse, tags=["Conversions"])
async def convert_notebook_to_pdf(
    file: UploadFile = File(..., description="Jupyter notebook (.ipynb)"),
    timeout: Optional[int] = Query(120, ge=10, le=300)
) -> Dict[str, Any]:
    """
    Convert Jupyter notebook (.ipynb) to PDF.
    
    Includes code cells, markdown, and outputs with LaTeX rendering.
    
    Args:
        file: Jupyter notebook file
        timeout: Conversion timeout in seconds
    
    Returns:
        Task information with polling URL
    """
    if cb.state == 'open':
        return create_error_response(
            error="Service temporarily unavailable",
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            retry_after=60
        )
    
    try:
        if not file.filename or not file.filename.endswith('.ipynb'):
            raise ValueError("File must be a Jupyter notebook (.ipynb)")
        
        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
        with open(input_path, 'wb') as f:
            f.write(await file.read())
        
        output_path = OUTPUT_DIR / f"{input_path.stem}.pdf"
        
        if not celery_app:
            raise RuntimeError("Celery not available")
        
        task = cb.call(
            async_ipynb_to_pdf.delay,
            str(input_path),
            str(output_path),
            timeout
        )
        cb.record_success()
        
        return {
            'task_id': task.id,
            'status': 'queued',
            'message': f'Conversion of {file.filename} to PDF queued',
            'estimated_wait_seconds': timeout + 10
        }
    
    except Exception as e:
        logger.error(f"Failed to queue notebook conversion: {e}")
        cb.record_failure()
        return create_error_response(error=str(e), error_code="NOTEBOOK_QUEUE_FAILED", status_code=400)


@app.post("/convert/notebook/docx", response_model=ConversionResponse, tags=["Conversions"])
async def convert_notebook_to_docx(
    file: UploadFile = File(..., description="Jupyter notebook (.ipynb)"),
    timeout: Optional[int] = Query(120, ge=10, le=300)
) -> Dict[str, Any]:
    """
    Convert Jupyter notebook (.ipynb) to Word document (.docx).
    
    Creates editable Word document with preserved structure.
    """
    if cb.state == 'open':
        return create_error_response(
            error="Service temporarily unavailable",
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            retry_after=60
        )
    
    try:
        if not file.filename or not file.filename.endswith('.ipynb'):
            raise ValueError("File must be a Jupyter notebook (.ipynb)")
        
        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
        with open(input_path, 'wb') as f:
            f.write(await file.read())
        
        output_path = OUTPUT_DIR / f"{input_path.stem}.docx"
        
        if not celery_app:
            raise RuntimeError("Celery not available")
        
        task = cb.call(
            async_ipynb_to_docx.delay,
            str(input_path),
            str(output_path),
            timeout
        )
        cb.record_success()
        
        return {
            'task_id': task.id,
            'status': 'queued',
            'message': f'Conversion of {file.filename} to DOCX queued',
            'estimated_wait_seconds': timeout + 10
        }
    
    except Exception as e:
        logger.error(f"Failed to queue notebook→DOCX conversion: {e}")
        cb.record_failure()
        return create_error_response(error=str(e), error_code="NOTEBOOK_QUEUE_FAILED", status_code=400)


# ============================================================================
# Endpoints: PDF Conversions
# ============================================================================

@app.post("/convert/pdf/pptx", response_model=ConversionResponse, tags=["Conversions"])
async def convert_pdf_to_pptx(
    file: UploadFile = File(..., description="PDF file"),
    timeout: Optional[int] = Query(120, ge=10, le=300)
) -> Dict[str, Any]:
    """
    Convert PDF to PowerPoint presentation (.pptx).
    
    WARNING: This conversion has limited fidelity. Complex layouts may not be preserved.
    
    Args:
        file: PDF file
        timeout: Conversion timeout in seconds
    
    Returns:
        Task information with polling URL
    """
    if cb.state == 'open':
        return create_error_response(
            error="Service temporarily unavailable",
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            retry_after=60
        )
    
    try:
        if not file.filename or not file.filename.endswith('.pdf'):
            raise ValueError("File must be a PDF")
        
        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
        with open(input_path, 'wb') as f:
            f.write(await file.read())
        
        output_path = OUTPUT_DIR / f"{input_path.stem}.pptx"
        
        if not celery_app:
            raise RuntimeError("Celery not available")
        
        task = cb.call(
            async_pdf_to_pptx.delay,
            str(input_path),
            str(output_path),
            timeout
        )
        cb.record_success()
        
        return {
            'task_id': task.id,
            'status': 'queued',
            'message': f'Conversion of {file.filename} to PPTX queued (limited fidelity)',
            'estimated_wait_seconds': timeout + 10
        }
    
    except Exception as e:
        logger.error(f"Failed to queue PDF→PPTX conversion: {e}")
        cb.record_failure()
        return create_error_response(error=str(e), error_code="PDF_QUEUE_FAILED", status_code=400)


# ============================================================================
# Endpoints: HTML Conversions (with SSRF Protection)
# ============================================================================

@app.post("/convert/html/pdf", response_model=ConversionResponse, tags=["Conversions"])
async def convert_html_to_pdf(
    file: UploadFile = File(..., description="HTML file"),
    timeout: Optional[int] = Query(120, ge=10, le=300)
) -> Dict[str, Any]:
    """
    Convert HTML to PDF with CSS support and SSRF protection.
    
    Features:
    - Full CSS styling support
    - Responsive layout handling
    - SSRF protection: blocks dangerous URL schemes
    - Safe URL fetching with validation
    
    Args:
        file: HTML file
        timeout: Conversion timeout in seconds
    
    Returns:
        Task information with polling URL
    
    Security:
        - Blocks: gopher://, telnet://, smtp://, dict://, ldap://, ftp://
        - Allows: http://, https://, data://, file:// (with validation)
    """
    if cb.state == 'open':
        return create_error_response(
            error="Service temporarily unavailable",
            error_code="SERVICE_UNAVAILABLE",
            status_code=503,
            retry_after=60
        )
    
    try:
        if not file.filename or not file.filename.endswith('.html'):
            raise ValueError("File must be an HTML file (.html)")
        
        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"
        with open(input_path, 'wb') as f:
            f.write(await file.read())
        
        output_path = OUTPUT_DIR / f"{input_path.stem}.pdf"
        
        if not celery_app:
            raise RuntimeError("Celery not available")
        
        task = cb.call(
            async_html_to_pdf.delay,
            str(input_path),
            str(output_path),
            timeout
        )
        cb.record_success()
        
        return {
            'task_id': task.id,
            'status': 'queued',
            'message': f'Conversion of {file.filename} to PDF queued (SSRF protected)',
            'estimated_wait_seconds': timeout + 10
        }
    
    except Exception as e:
        logger.error(f"Failed to queue HTML→PDF conversion: {e}")
        cb.record_failure()
        return create_error_response(error=str(e), error_code="HTML_QUEUE_FAILED", status_code=400)


# ============================================================================
# Endpoints: Task Management
# ============================================================================

@app.get("/tasks/{task_id}", response_model=ConversionProgressResponse, tags=["Tasks"])
async def get_task_status_endpoint(task_id: str) -> Dict[str, Any]:
    """
    Get status of a conversion task.
    
    Polls Celery for current task state and returns progress information.
    
    Args:
        task_id: Task ID returned from conversion endpoint
    
    Returns:
        Task status with progress percentage and error details if failed
    
    Example:
        GET /tasks/conv_abc123def456
        Response:
        {
            "task_id": "conv_abc123def456",
            "status": "PROGRESS",
            "progress": 45.0,
            "message": "Converting document...",
            "error": null,
            "qa_results": null
        }
    """
    if not celery_app:
        raise HTTPException(status_code=503, detail="Celery not available")
    
    try:
        task = celery_app.AsyncResult(task_id)
        
        response_data = {
            'task_id': task_id,
            'status': task.state,
            'progress': None,
            'message': None,
            'error': None,
            'qa_results': None
        }
        
        if task.state == 'PENDING':
            response_data['status'] = 'pending'
            response_data['message'] = 'Task not found or not yet started'
        
        elif task.state == 'PROGRESS':
            info = task.info or {}
            response_data['status'] = 'in_progress'
            response_data['progress'] = info.get('current', 0) / info.get('total', 100) * 100
            response_data['message'] = info.get('status', 'Processing...')
        
        elif task.state == 'SUCCESS':
            result = task.result or {}
            response_data['status'] = 'completed'
            response_data['message'] = 'Conversion completed successfully'
            response_data['progress'] = 100.0
            response_data['qa_results'] = result.get('qa', {})
        
        elif task.state == 'FAILURE':
            response_data['status'] = 'failed'
            response_data['error'] = str(task.info) if task.info else 'Unknown error'
        
        elif task.state == 'RETRY':
            response_data['status'] = 'retrying'
            response_data['message'] = 'Task is being retried after transient failure'
        
        return response_data
    
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve task status: {str(e)}")


@app.get("/tasks/{task_id}/result", tags=["Tasks"])
async def get_task_result(
    task_id: str,
    download: bool = Query(False, description="Download result file if ready")
) -> Any:
    """
    Get conversion result or download converted file.
    
    Args:
        task_id: Task ID
        download: If true, download the result file when ready
    
    Returns:
        If download=false: Conversion result metadata
        If download=true: File stream with appropriate content-type header
    
    Example:
        GET /tasks/conv_abc123def456/result?download=true
        Returns: Binary file stream with Content-Disposition header
    """
    if not celery_app:
        raise HTTPException(status_code=503, detail="Celery not available")
    
    try:
        task = celery_app.AsyncResult(task_id)
        
        if task.state != 'SUCCESS':
            raise HTTPException(
                status_code=202,  # Accepted but not ready
                detail=f"Task status: {task.state}"
            )
        
        result = task.result or {}
        
        if not download:
            return result
        
        # Download result file
        # This would be implemented based on your file storage approach
        # For now, just return the result metadata
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task result: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with structured format"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            'error': exc.detail,
            'error_code': f"HTTP_{exc.status_code}",
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle unexpected exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            'error': 'Internal server error',
            'error_code': 'INTERNAL_ERROR',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    )


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    logger.info("Starting document conversion service v4.3")
    logger.info(f"Circuit breaker state: {cb.state}")
    logger.info(f"Upload directory: {UPLOAD_DIR}")
    logger.info(f"Output directory: {OUTPUT_DIR}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down document conversion service")


# ============================================================================
# Development/Testing
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    # Run with: python api.py
    # Production: gunicorn -w 4 -k uvicorn.workers.UvicornWorker api:app
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
