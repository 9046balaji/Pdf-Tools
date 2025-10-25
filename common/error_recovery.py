"""
Error Recovery and Retry Utilities
Provides utilities for handling recoverable errors and retry logic with exponential backoff
"""

import logging
import time
import traceback
from typing import Callable, TypeVar, Optional, Any, Tuple
from functools import wraps
from .exceptions import PDFToolError, PDFToolTimeoutError

logger = logging.getLogger(__name__)

T = TypeVar('T')


class RetryConfig:
    """Configuration for retry behavior"""
    
    def __init__(
        self,
        max_attempts: int = 3,
        initial_delay_seconds: float = 1.0,
        max_delay_seconds: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        backoff_factor: float = 1.0
    ):
        """
        Initialize retry configuration
        
        Args:
            max_attempts: Maximum number of retry attempts
            initial_delay_seconds: Initial delay between retries
            max_delay_seconds: Maximum delay between retries
            exponential_base: Base for exponential backoff
            jitter: Whether to add randomness to delays
            backoff_factor: Factor to multiply delay by
        """
        self.max_attempts = max_attempts
        self.initial_delay_seconds = initial_delay_seconds
        self.max_delay_seconds = max_delay_seconds
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.backoff_factor = backoff_factor
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number"""
        delay = self.initial_delay_seconds * (self.exponential_base ** (attempt - 1))
        delay = min(delay, self.max_delay_seconds)
        delay *= self.backoff_factor
        
        if self.jitter:
            import random
            delay *= random.uniform(0.8, 1.2)
        
        return delay


class CircuitBreaker:
    """
    Circuit breaker pattern implementation
    Prevents repeated calls to failing operations
    """
    
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject calls
    HALF_OPEN = "half_open"  # Testing if service recovered
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout_seconds: float = 60.0,
        name: str = "CircuitBreaker"
    ):
        """
        Initialize circuit breaker
        
        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout_seconds: Time to wait before attempting recovery
            name: Name of the circuit breaker (for logging)
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self.name = name
        
        self.state = self.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.last_state_change = time.time()
    
    def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Execute function with circuit breaker protection
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            PDFToolError: If circuit is open
        """
        if self.state == self.OPEN:
            if self._should_attempt_reset():
                self.state = self.HALF_OPEN
                self.success_count = 0
                logger.info(f"{self.name} circuit breaker entering HALF_OPEN state")
            else:
                raise PDFToolError(
                    message=f"{self.name} circuit breaker is OPEN - service unavailable",
                    error_code="CIRCUIT_BREAKER_OPEN",
                    status_code=503,
                    context={
                        "circuit_breaker": self.name,
                        "time_since_failure": time.time() - self.last_failure_time,
                        "recovery_timeout": self.recovery_timeout_seconds
                    }
                )
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        time_since_failure = time.time() - self.last_failure_time
        return time_since_failure >= self.recovery_timeout_seconds
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        
        if self.state == self.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= 2:  # 2 successful calls = circuit closed
                self.state = self.CLOSED
                self.success_count = 0
                logger.info(f"{self.name} circuit breaker is CLOSED - service recovered")
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == self.HALF_OPEN:
            self.state = self.OPEN
            logger.warning(f"{self.name} circuit breaker entering OPEN state - reset failed")
        elif self.failure_count >= self.failure_threshold:
            self.state = self.OPEN
            logger.error(
                f"{self.name} circuit breaker entering OPEN state - "
                f"failure threshold ({self.failure_threshold}) reached"
            )


def retry_with_backoff(
    config: Optional[RetryConfig] = None,
    retryable_exceptions: Tuple[type, ...] = (Exception,)
):
    """
    Decorator for retrying functions with exponential backoff
    
    Args:
        config: RetryConfig instance (uses defaults if None)
        retryable_exceptions: Tuple of exception types to retry on
        
    Example:
        @retry_with_backoff(
            config=RetryConfig(max_attempts=3),
            retryable_exceptions=(IOError, TimeoutError)
        )
        def read_file(path):
            return open(path).read()
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception = None
            
            for attempt in range(1, config.max_attempts + 1):
                try:
                    logger.debug(f"Calling {func.__name__} (attempt {attempt}/{config.max_attempts})")
                    return func(*args, **kwargs)
                
                except retryable_exceptions as e:
                    last_exception = e
                    
                    if attempt >= config.max_attempts:
                        logger.error(
                            f"All {config.max_attempts} attempts failed for {func.__name__}: {e}",
                            exc_info=True
                        )
                        raise
                    
                    delay = config.get_delay(attempt)
                    logger.warning(
                        f"Attempt {attempt} failed for {func.__name__}: {e}. "
                        f"Retrying in {delay:.2f}s..."
                    )
                    time.sleep(delay)
        
        return wrapper
    return decorator


def handle_with_fallback(
    primary_func: Callable[..., T],
    fallback_func: Callable[..., T],
    fallback_exceptions: Tuple[type, ...] = (Exception,),
    log_fallback: bool = True
) -> Callable[..., T]:
    """
    Call primary function and fall back to alternative on error
    
    Args:
        primary_func: Primary function to call
        fallback_func: Fallback function if primary fails
        fallback_exceptions: Exceptions that trigger fallback
        log_fallback: Whether to log fallback invocation
        
    Returns:
        Result from primary or fallback function
    """
    try:
        return primary_func()
    except fallback_exceptions as e:
        if log_fallback:
            logger.warning(
                f"Primary function failed: {e}. Using fallback function.",
                exc_info=True
            )
        return fallback_func()


def validate_and_recover(
    value: Any,
    validator: Callable[[Any], bool],
    default_value: Any,
    error_message: str = None
) -> Any:
    """
    Validate a value and return default if invalid
    
    Args:
        value: Value to validate
        validator: Function that returns True if valid
        default_value: Value to return if validation fails
        error_message: Message to log on validation failure
        
    Returns:
        Original value if valid, otherwise default_value
    """
    try:
        if not validator(value):
            if error_message:
                logger.warning(error_message)
            return default_value
        return value
    except Exception as e:
        logger.warning(f"Validation error: {e}. Returning default value.")
        return default_value


class ErrorContext:
    """Context manager for collecting error information"""
    
    def __init__(self, operation_name: str):
        """
        Initialize error context
        
        Args:
            operation_name: Name of the operation for logging
        """
        self.operation_name = operation_name
        self.errors = []
        self.warnings = []
        self.start_time = time.time()
    
    def add_error(self, error: Exception, context: dict = None):
        """Add an error to the context"""
        error_info = {
            "error": str(error),
            "type": type(error).__name__,
            "timestamp": time.time(),
            "traceback": traceback.format_exc(),
            "context": context or {}
        }
        self.errors.append(error_info)
        logger.error(f"[{self.operation_name}] Error: {error}", exc_info=True)
    
    def add_warning(self, message: str, context: dict = None):
        """Add a warning to the context"""
        warning_info = {
            "message": message,
            "timestamp": time.time(),
            "context": context or {}
        }
        self.warnings.append(warning_info)
        logger.warning(f"[{self.operation_name}] Warning: {message}")
    
    def has_errors(self) -> bool:
        """Check if any errors have been recorded"""
        return len(self.errors) > 0
    
    def get_summary(self) -> dict:
        """Get summary of all errors and warnings"""
        duration = time.time() - self.start_time
        return {
            "operation": self.operation_name,
            "duration_seconds": duration,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
            "success": not self.has_errors()
        }
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if exc_type is not None:
            self.add_error(exc_val)
        return False


__all__ = [
    'RetryConfig',
    'CircuitBreaker',
    'retry_with_backoff',
    'handle_with_fallback',
    'validate_and_recover',
    'ErrorContext',
]
