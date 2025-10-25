"""
Subprocess Utilities for Safe Command Execution
Provides centralized subprocess handling with consistent error handling and timeouts
"""

import subprocess
import logging
import shutil
from typing import List, Optional, Dict, Any
from common.exceptions import (
    PDFToolTimeoutError,
    PDFToolDependencyError,
    PDFOperationError
)

logger = logging.getLogger(__name__)


def check_tool_available(
    tool_name: str,
    install_hint: Optional[str] = None
) -> bool:
    """
    Check if a command-line tool is available on the system.
    
    Args:
        tool_name: Name of the tool (e.g., 'pdflatex', 'pandoc')
        install_hint: Optional hint for installation (e.g., 'pip install pandoc')
        
    Returns:
        True if tool is available, False otherwise
        
    Raises:
        PDFToolDependencyError: If tool is required but not found
    """
    if not shutil.which(tool_name):
        logger.warning(f"Tool not found: {tool_name}")
        return False
    logger.debug(f"Tool found: {tool_name}")
    return True


def require_tool(
    tool_name: str,
    install_hint: Optional[str] = None
) -> None:
    """
    Require a tool to be available, raise error if not.
    
    Args:
        tool_name: Name of the tool (e.g., 'pdflatex', 'pandoc')
        install_hint: Optional installation command/hint
        
    Raises:
        PDFToolDependencyError: If tool is not available
    """
    if not check_tool_available(tool_name):
        install_cmd = install_hint or f"Install {tool_name} and add to PATH"
        error_id = None
        logger.error(f"Required tool missing: {tool_name}. {install_cmd}")
        raise PDFToolDependencyError(
            f"Required tool '{tool_name}' not found on system",
            tool_name=tool_name,
            install_command=install_cmd,
            error_id=error_id
        )


def safe_subprocess_run(
    command: List[str],
    timeout: Optional[float] = 120,
    operation_name: str = "Subprocess operation",
    capture_output: bool = True,
    text: bool = True,
    check: bool = True,
    context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None,
    cwd: Optional[str] = None
) -> subprocess.CompletedProcess:
    """
    Safely run a subprocess command with consistent error handling.
    
    Args:
        command: Command as list of strings (e.g., ['pandoc', 'input.md', '-o', 'output.pdf'])
        timeout: Timeout in seconds (default: 120)
        operation_name: Human-readable name for logging
        capture_output: Capture stdout/stderr (default: True)
        text: Return output as strings (default: True)
        check: Raise on non-zero return (default: True)
        context: Additional context for errors
        error_id: Optional error ID for tracking
        cwd: Working directory for the command
        
    Returns:
        CompletedProcess object with stdout, stderr, returncode
        
    Raises:
        PDFToolDependencyError: If command is not available
        PDFToolTimeoutError: If operation times out
        PDFOperationError: If operation fails (check=True)
    """
    try:
        logger.info(
            f"Executing: {operation_name}",
            extra={
                "command": " ".join(command),
                "timeout": timeout,
                "cwd": cwd
            }
        )
        
        result = subprocess.run(
            command,
            timeout=timeout,
            capture_output=capture_output,
            text=text,
            check=False,  # We handle errors ourselves
            cwd=cwd
        )
        
        # Handle non-zero return code if check=True
        if check and result.returncode != 0:
            error_msg = result.stderr or result.stdout or f"Command failed with code {result.returncode}"
            logger.error(
                f"{operation_name} failed: {error_msg}",
                extra={
                    "command": " ".join(command),
                    "return_code": result.returncode,
                    "error_output": error_msg[:500]  # Limit log size
                }
            )
            raise PDFOperationError(
                f"{operation_name} failed: {error_msg.strip()}",
                operation=operation_name,
                context=context or {},
                error_id=error_id,
                cause=None
            )
        
        logger.info(
            f"{operation_name} completed successfully",
            extra={"return_code": result.returncode}
        )
        
        return result
        
    except FileNotFoundError as e:
        tool_name = command[0]
        logger.error(f"Command not found: {tool_name}")
        raise PDFToolDependencyError(
            f"Command '{tool_name}' not found. Please install it and add to PATH.",
            tool_name=tool_name,
            context=context or {},
            error_id=error_id,
            cause=e
        ) from e
        
    except subprocess.TimeoutExpired as e:
        logger.error(
            f"{operation_name} timed out after {timeout}s",
            extra={"command": " ".join(command), "timeout": timeout}
        )
        raise PDFToolTimeoutError(
            f"{operation_name} timed out after {timeout} seconds",
            timeout_seconds=timeout,
            operation=operation_name,
            context=context or {},
            error_id=error_id,
            cause=e
        ) from e
        
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr or e.stdout or str(e)
        logger.error(
            f"{operation_name} returned error code {e.returncode}: {error_msg}",
            extra={
                "command": " ".join(command),
                "return_code": e.returncode,
                "error_output": error_msg[:500]
            }
        )
        raise PDFOperationError(
            f"{operation_name} failed: {error_msg.strip()}",
            operation=operation_name,
            context=context or {},
            error_id=error_id,
            cause=e
        ) from e
        
    except Exception as e:
        logger.error(
            f"Unexpected error during {operation_name}: {str(e)}",
            extra={"command": " ".join(command), "error_type": type(e).__name__},
            exc_info=True
        )
        raise PDFOperationError(
            f"Unexpected error during {operation_name}: {str(e)}",
            operation=operation_name,
            context=context or {},
            error_id=error_id,
            cause=e
        ) from e
