"""
Unified Progress Reporting System
Provides a single unified interface for progress tracking across all modules.
Consolidates progress reporting from:
- utils.py (ProgressContext, progress_callback_safe)
- tasks.py (Celery task progress)
- pdf_base.py (PDFProcessor progress_callback)
- subprocess_utils.py (subprocess progress)
"""

import logging
from typing import Optional, Callable, Dict, Any, List
from contextlib import contextmanager
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ProgressStatus(str, Enum):
    """Enumeration of progress statuses"""
    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ProgressUpdate:
    """
    Standard progress update message.
    Can be used across all progress reporting systems.
    """
    message: str  # Human-readable message
    current: int = 0  # Current progress (0-100 percentage)
    total: Optional[int] = None  # Total units of work (if known)
    status: ProgressStatus = ProgressStatus.IN_PROGRESS  # Current status
    operation: Optional[str] = None  # Operation name
    timestamp: Optional[datetime] = None  # When the update occurred
    metadata: Optional[Dict[str, Any]] = None  # Additional context
    
    def __post_init__(self):
        """Set default timestamp"""
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['status'] = self.status.value
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())


class ProgressCallback:
    """
    Base class for progress callbacks.
    Can be subclassed for custom progress handling.
    """
    
    def __call__(self, update: ProgressUpdate) -> None:
        """Called when progress is updated. Override in subclasses."""
        raise NotImplementedError
    
    def on_start(self, operation: str, total: Optional[int] = None) -> None:
        """Called when operation starts"""
        pass
    
    def on_complete(self, operation: str, result: Any = None) -> None:
        """Called when operation completes"""
        pass
    
    def on_error(self, operation: str, error: Exception) -> None:
        """Called when operation fails"""
        pass


class SimpleProgressCallback(ProgressCallback):
    """Simple callback that just logs progress"""
    
    def __call__(self, update: ProgressUpdate) -> None:
        """Log the progress update"""
        logger.info(f"{update.operation}: {update.message} ({update.current}%)")
    
    def on_start(self, operation: str, total: Optional[int] = None) -> None:
        """Log operation start"""
        logger.info(f"Starting operation: {operation}" + (f" ({total} units)" if total else ""))
    
    def on_complete(self, operation: str, result: Any = None) -> None:
        """Log operation completion"""
        logger.info(f"Completed operation: {operation}")
    
    def on_error(self, operation: str, error: Exception) -> None:
        """Log operation error"""
        logger.error(f"Operation {operation} failed: {error}")


class CollectingProgressCallback(ProgressCallback):
    """Callback that collects all progress updates for later inspection"""
    
    def __init__(self):
        """Initialize with empty updates list"""
        self.updates: List[ProgressUpdate] = []
    
    def __call__(self, update: ProgressUpdate) -> None:
        """Collect the update"""
        self.updates.append(update)
    
    def get_updates(self) -> List[ProgressUpdate]:
        """Get all collected updates"""
        return self.updates.copy()
    
    def clear(self) -> None:
        """Clear collected updates"""
        self.updates.clear()


class MultiProgressCallback(ProgressCallback):
    """Callback that delegates to multiple callbacks"""
    
    def __init__(self, *callbacks: ProgressCallback):
        """Initialize with multiple callbacks"""
        self.callbacks = list(callbacks)
    
    def add_callback(self, callback: ProgressCallback) -> None:
        """Add another callback"""
        self.callbacks.append(callback)
    
    def __call__(self, update: ProgressUpdate) -> None:
        """Call all callbacks"""
        for callback in self.callbacks:
            try:
                callback(update)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    def on_start(self, operation: str, total: Optional[int] = None) -> None:
        """Notify all callbacks of operation start"""
        for callback in self.callbacks:
            try:
                callback.on_start(operation, total)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    def on_complete(self, operation: str, result: Any = None) -> None:
        """Notify all callbacks of operation completion"""
        for callback in self.callbacks:
            try:
                callback.on_complete(operation, result)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    def on_error(self, operation: str, error: Exception) -> None:
        """Notify all callbacks of operation error"""
        for callback in self.callbacks:
            try:
                callback.on_error(operation, error)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)


class ProgressTracker:
    """
    Unified progress tracker for all operations.
    Replaces separate progress systems throughout the codebase.
    """
    
    def __init__(self, callback: Optional[ProgressCallback] = None):
        """
        Initialize progress tracker.
        
        Args:
            callback: Optional callback for progress updates. If None, uses SimpleProgressCallback.
        """
        self.callback = callback or SimpleProgressCallback()
        self.current_operation: Optional[str] = None
        self.current_progress: int = 0
        self.total_units: Optional[int] = None
        self.metadata: Dict[str, Any] = {}
    
    def start(self, operation: str, total: Optional[int] = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Start tracking a new operation.
        
        Args:
            operation: Name of the operation
            total: Total units of work (if known)
            metadata: Additional context metadata
        """
        self.current_operation = operation
        self.current_progress = 0
        self.total_units = total
        self.metadata = metadata or {}
        
        if callable(self.callback) and hasattr(self.callback, 'on_start'):
            self.callback.on_start(operation, total)
    
    def update(self, message: str, current: int = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Update progress.
        
        Args:
            message: Human-readable progress message
            current: Current progress percentage (0-100) or units completed
            metadata: Additional context metadata
        """
        if current is not None:
            self.current_progress = current
        
        if metadata:
            self.metadata.update(metadata)
        
        update = ProgressUpdate(
            message=message,
            current=self.current_progress,
            total=self.total_units,
            status=ProgressStatus.IN_PROGRESS,
            operation=self.current_operation,
            metadata=self.metadata
        )
        
        if callable(self.callback):
            try:
                self.callback(update)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    def complete(self, message: str = "Completed", result: Any = None) -> None:
        """
        Mark operation as completed.
        
        Args:
            message: Completion message
            result: Optional result data
        """
        update = ProgressUpdate(
            message=message,
            current=100,
            total=self.total_units,
            status=ProgressStatus.COMPLETED,
            operation=self.current_operation,
            metadata=self.metadata
        )
        
        if callable(self.callback):
            try:
                self.callback(update)
                if hasattr(self.callback, 'on_complete'):
                    self.callback.on_complete(self.current_operation, result)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    def fail(self, error: Exception, message: Optional[str] = None) -> None:
        """
        Mark operation as failed.
        
        Args:
            error: The exception that caused the failure
            message: Optional error message
        """
        error_msg = message or str(error)
        update = ProgressUpdate(
            message=error_msg,
            current=self.current_progress,
            total=self.total_units,
            status=ProgressStatus.FAILED,
            operation=self.current_operation,
            metadata=self.metadata
        )
        
        if callable(self.callback):
            try:
                self.callback(update)
                if hasattr(self.callback, 'on_error'):
                    self.callback.on_error(self.current_operation, error)
            except Exception as e:
                logger.warning(f"Error in progress callback: {e}", exc_info=False)
    
    @contextmanager
    def track(self, operation: str, total: Optional[int] = None, metadata: Optional[Dict[str, Any]] = None):
        """
        Context manager for tracking an operation.
        
        Args:
            operation: Name of the operation
            total: Total units of work
            metadata: Additional context metadata
            
        Usage:
            with tracker.track("merge_pdfs") as progress:
                progress.update("Merging page 1", current=10)
                progress.update("Merging page 2", current=20)
        """
        self.start(operation, total, metadata)
        try:
            yield self
            self.complete()
        except Exception as e:
            self.fail(e)
            raise


def progress_callback_safe(
    callback: Optional[Callable],
    message: str,
    progress: int,
    operation: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    Safely call a progress callback if it exists.
    Backwards compatible with old-style callbacks that take (message, progress).
    
    Args:
        callback: Progress callback function or None
        message: Progress message
        progress: Progress percentage (0-100) or units completed
        operation: Optional operation name
        metadata: Optional additional context
    """
    if callback is None:
        return
    
    if not callable(callback):
        logger.warning(f"Progress callback is not callable: {type(callback)}")
        return
    
    try:
        # Check if callback is a ProgressCallback instance
        if isinstance(callback, ProgressCallback):
            # New-style callback
            update = ProgressUpdate(
                message=message,
                current=progress,
                operation=operation,
                metadata=metadata
            )
            callback(update)
        else:
            # Old-style callback that takes (message, progress)
            # Try calling with new signature first, fall back to old
            import inspect
            sig = inspect.signature(callback)
            params = list(sig.parameters.keys())
            
            if len(params) >= 2:
                # Has at least message and progress parameters
                if len(params) >= 3:
                    # Has optional third parameter, try passing it
                    try:
                        callback(message, progress, operation)
                    except TypeError:
                        # Fall back to two parameters
                        callback(message, progress)
                else:
                    # Just message and progress
                    callback(message, progress)
            else:
                logger.warning(f"Progress callback has unexpected signature: {sig}")
    except Exception as e:
        logger.warning(f"Error calling progress callback: {e}", exc_info=False)


class ProgressContext:
    """
    Legacy context manager for progress reporting.
    Kept for backwards compatibility, but uses new ProgressTracker internally.
    """
    
    def __init__(
        self,
        callback: Optional[Callable] = None,
        operation_name: str = "operation",
        start_pct: int = 0,
        end_pct: int = 100
    ):
        """
        Initialize progress context.
        
        Args:
            callback: Progress callback function or None
            operation_name: Name of the operation
            start_pct: Starting progress percentage
            end_pct: Ending progress percentage
        """
        self.callback = callback
        self.operation_name = operation_name
        self.start_pct = start_pct
        self.end_pct = end_pct
        self.current_pct = start_pct
    
    def __enter__(self):
        """Called when entering context"""
        progress_callback_safe(self.callback, f"{self.operation_name} starting", self.start_pct)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Called when exiting context"""
        if exc_type is None:
            progress_callback_safe(self.callback, f"{self.operation_name} completed", self.end_pct)
        else:
            progress_callback_safe(self.callback, f"{self.operation_name} failed", self.end_pct)
        return False
    
    def update(self, message: str, progress: Optional[int] = None) -> None:
        """
        Update progress with message.
        
        Args:
            message: Progress message
            progress: Optional progress percentage (if None, uses current)
        """
        if progress is not None:
            self.current_pct = progress
        progress_callback_safe(
            self.callback,
            f"{self.operation_name}: {message}",
            self.current_pct,
            operation=self.operation_name
        )


# Global progress tracker instance (optional singleton)
_global_tracker: Optional[ProgressTracker] = None


def get_global_tracker() -> ProgressTracker:
    """Get or create the global progress tracker instance"""
    global _global_tracker
    if _global_tracker is None:
        _global_tracker = ProgressTracker()
    return _global_tracker


def set_global_callback(callback: Optional[ProgressCallback]) -> None:
    """Set the global progress tracker callback"""
    tracker = get_global_tracker()
    tracker.callback = callback or SimpleProgressCallback()


def reset_progress() -> None:
    """Reset the global progress tracker"""
    global _global_tracker
    _global_tracker = None
