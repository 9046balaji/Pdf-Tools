"""
Unified Exception Classes for PDF Tool Application
Provides a consistent error hierarchy across all modules
"""

import uuid
import traceback
from typing import Optional, Dict, Any


class PDFToolError(Exception):
    """Base exception for all PDF Tool errors"""
    
    def __init__(
        self,
        message: str,
        error_code: str = "GENERAL_ERROR",
        status_code: int = 500,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.context = context or {}
        self.error_id = error_id or str(uuid.uuid4())
        self.cause = cause
        self.traceback = traceback.format_exc()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for JSON serialization"""
        return {
            "error": self.message,
            "error_code": self.error_code,
            "status_code": self.status_code,
            "error_id": self.error_id,
            "context": self.context,
            "cause": str(self.cause) if self.cause else None
        }
    
    def __str__(self) -> str:
        return f"[{self.error_id}] {self.error_code}: {self.message}"


class PDFValidationError(PDFToolError):
    """Raised when PDF or input validation fails"""
    
    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if field:
            ctx["field"] = field
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=400,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class PDFOperationError(PDFToolError):
    """Raised when a PDF operation fails"""
    
    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        file_path: Optional[str] = None,
        details: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if operation:
            ctx["operation"] = operation
        if file_path:
            ctx["file_path"] = file_path
        if details:
            ctx["details"] = details
        super().__init__(
            message=message,
            error_code="OPERATION_ERROR",
            status_code=500,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class PDFToolTimeoutError(PDFOperationError):
    """Raised when an operation times out"""
    
    def __init__(
        self,
        message: str,
        timeout_seconds: Optional[float] = None,
        operation: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if timeout_seconds:
            ctx["timeout_seconds"] = timeout_seconds
        super().__init__(
            message=message,
            operation=operation,
            context=ctx,
            error_id=error_id,
            cause=cause
        )
        self.error_code = "TIMEOUT_ERROR"


class PDFToolDependencyError(PDFOperationError):
    """Raised when a required dependency or tool is missing"""
    
    def __init__(
        self,
        message: str,
        tool_name: Optional[str] = None,
        install_command: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if tool_name:
            ctx["tool_name"] = tool_name
        if install_command:
            ctx["install_command"] = install_command
        super().__init__(
            message=message,
            context=ctx,
            error_id=error_id,
            cause=cause
        )
        self.error_code = "DEPENDENCY_ERROR"
        self.status_code = 502


class AuthenticationError(PDFToolError):
    """Raised when authentication fails"""
    
    def __init__(
        self,
        message: str,
        reason: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if reason:
            ctx["reason"] = reason
        super().__init__(
            message=message,
            error_code="AUTH_ERROR",
            status_code=401,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class NotFoundError(PDFToolError):
    """Raised when a resource is not found"""
    
    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if resource_type:
            ctx["resource_type"] = resource_type
        if resource_id:
            ctx["resource_id"] = resource_id
        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class ProcessingError(PDFToolError):
    """Raised when data processing fails"""
    
    def __init__(
        self,
        message: str,
        processing_stage: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if processing_stage:
            ctx["stage"] = processing_stage
        super().__init__(
            message=message,
            error_code="PROCESSING_ERROR",
            status_code=500,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class ExternalServiceError(PDFToolError):
    """Raised when an external service fails"""
    
    def __init__(
        self,
        message: str,
        service: Optional[str] = None,
        endpoint: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if service:
            ctx["service"] = service
        if endpoint:
            ctx["endpoint"] = endpoint
        super().__init__(
            message=message,
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class FileValidationError(PDFValidationError):
    """Raised when file validation fails (type, size, corruption, etc.)"""
    
    def __init__(
        self,
        message: str,
        filename: Optional[str] = None,
        file_size: Optional[int] = None,
        file_type: Optional[str] = None,
        reason: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if filename:
            ctx["filename"] = filename
        if file_size:
            ctx["file_size"] = file_size
        if file_type:
            ctx["file_type"] = file_type
        if reason:
            ctx["reason"] = reason
        super().__init__(
            message=message,
            field="file",
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class AuthorizationError(PDFToolError):
    """Raised when user lacks required permissions (403 Forbidden)"""
    
    def __init__(
        self,
        message: str = "Access denied",
        resource: Optional[str] = None,
        required_permission: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if resource:
            ctx["resource"] = resource
        if required_permission:
            ctx["required_permission"] = required_permission
        super().__init__(
            message=message,
            status_code=403,
            error_code="AUTHORIZATION_ERROR",
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class ConflictError(PDFToolError):
    """Raised when there's a conflict (409 Conflict)"""
    
    def __init__(
        self,
        message: str = "Conflict occurred",
        resource: Optional[str] = None,
        conflict_reason: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if resource:
            ctx["resource"] = resource
        if conflict_reason:
            ctx["reason"] = conflict_reason
        super().__init__(
            message=message,
            status_code=409,
            error_code="CONFLICT_ERROR",
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class InternalServerError(PDFToolError):
    """Raised for internal server errors (500)"""
    
    def __init__(
        self,
        message: str = "Internal server error",
        error_details: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if error_details:
            ctx["details"] = error_details
        super().__init__(
            message=message,
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class DatabaseError(PDFToolError):
    """Raised when database operations fail"""
    
    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        table: Optional[str] = None,
        constraint: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if operation:
            ctx["operation"] = operation
        if table:
            ctx["table"] = table
        if constraint:
            ctx["constraint"] = constraint
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=500,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class ConfigurationError(PDFToolError):
    """Raised when configuration is invalid or missing"""
    
    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        expected_value: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if config_key:
            ctx["config_key"] = config_key
        if expected_value:
            ctx["expected_value"] = expected_value
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            status_code=500,
            context=ctx,
            error_id=error_id,
            cause=cause
        )


class RateLimitError(PDFToolError):
    """Raised when rate limit is exceeded"""
    
    def __init__(
        self,
        message: str = "Rate limit exceeded",
        limit: Optional[int] = None,
        window_seconds: Optional[int] = None,
        retry_after_seconds: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
        error_id: Optional[str] = None,
        cause: Optional[Exception] = None
    ):
        ctx = context or {}
        if limit:
            ctx["limit"] = limit
        if window_seconds:
            ctx["window_seconds"] = window_seconds
        if retry_after_seconds:
            ctx["retry_after_seconds"] = retry_after_seconds
        super().__init__(
            message=message,
            error_code="RATE_LIMIT_ERROR",
            status_code=429,
            context=ctx,
            error_id=error_id,
            cause=cause
        )
