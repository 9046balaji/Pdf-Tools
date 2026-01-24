"""
Application Health Check System
Comprehensive startup validation for PDF Tool application
"""

import logging
import os
import sys
import subprocess
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timezone
import socket

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)  # Only show warnings and errors, suppress info


class HealthCheckResult:
    """Result of a single health check"""
    
    def __init__(self, name: str, status: bool, message: str = "", duration_ms: float = 0):
        self.name = name
        self.status = status
        self.message = message
        self.duration_ms = duration_ms
        self.timestamp = datetime.now(timezone.utc)
    
    def __repr__(self):
        status_str = "✓ PASS" if self.status else "✗ FAIL"
        return f"{status_str}: {self.name} ({self.duration_ms:.2f}ms) - {self.message}"


class ApplicationHealthCheck:
    """Comprehensive health check for application startup"""
    
    # Timeout for checks (in seconds)
    CHECK_TIMEOUT = 5
    
    def __init__(self):
        self.results: List[HealthCheckResult] = []
        self.critical_checks = [
            'environment_variables',
            # 'database',  # Made optional - checked only if explicitly needed
        ]
        self.optional_checks = [
            'database',
            'redis',
            'external_tools',
        ]
    
    def run_all_checks(self, skip_optional: bool = False) -> Tuple[bool, Dict[str, any]]:
        """
        Run all health checks and return overall status.
        
        Args:
            skip_optional: If True, skip optional checks (Redis, external tools)
            
        Returns:
            Tuple of (overall_status, detailed_results)
        """
        import time
        
        # Silent startup - only log errors
        
        # Run critical checks (silently)
        for check_name in self.critical_checks:
            start = time.time()
            try:
                method = getattr(self, f'check_{check_name}', None)
                if method:
                    status, message = method()
                    duration = (time.time() - start) * 1000
                    result = HealthCheckResult(check_name, status, message, duration)
                    self.results.append(result)
                    
                    # Only log critical failures
                    if not status:
                        logger.error(f"✗ CRITICAL: {check_name} check failed! {message}")
                        return False, self._format_results()
            except Exception as e:
                duration = (time.time() - start) * 1000
                result = HealthCheckResult(check_name, False, f"Exception: {str(e)}", duration)
                self.results.append(result)
                logger.error(f"✗ CRITICAL: {check_name} exception: {e}")
                return False, self._format_results()
        
        # Run optional checks (silently - only log failures)
        if not skip_optional:
            for check_name in self.optional_checks:
                # Skip Redis check - it's not critical and can block the app startup
                if check_name == 'redis':
                    logger.debug("Skipping Redis check during startup")
                    continue
                
                start = time.time()
                try:
                    method = getattr(self, f'check_{check_name}', None)
                    if method:
                        status, message = method()
                        duration = (time.time() - start) * 1000
                        result = HealthCheckResult(check_name, status, message, duration)
                        self.results.append(result)
                        # Only log failures for critical optional checks
                        if not status:
                            logger.warning(f"⚠️ {check_name}: {message}")
                except Exception as e:
                    duration = (time.time() - start) * 1000
                    result = HealthCheckResult(check_name, False, f"Exception: {str(e)}", duration)
                    self.results.append(result)
                    logger.warning(f"⚠️ {check_name} error: {e}")
        
        # No summary logging
        passed = sum(1 for r in self.results if r.status)
        total = len(self.results)
        
        overall_status = all(r.status for r in self.results if r.name in self.critical_checks)
        return overall_status, self._format_results()
    
    def check_database(self) -> Tuple[bool, str]:
        """Check database connection"""
        try:
            from flask import current_app
            from database.db import db
            from sqlalchemy import text
            
            # Try to execute a simple query
            db.session.execute(text('SELECT 1'))
            db.session.commit()
            return True, "Database connection successful"
        except Exception as e:
            return False, f"Database connection failed: {str(e)}"
    
    def check_environment_variables(self) -> Tuple[bool, str]:
        """Check critical environment variables"""
        required_vars = {
            'SECRET_KEY': 'Flask secret key',
            'FLASK_ENV': 'Flask environment',
        }
        
        missing = []
        for var, description in required_vars.items():
            if not os.environ.get(var):
                missing.append(f"{var} ({description})")
        
        if missing:
            return False, f"Missing environment variables: {', '.join(missing)}"
        
        return True, "All required environment variables present"
    
    def check_redis(self) -> Tuple[bool, str]:
        """Check Redis/Celery connection (optional)"""
        try:
            from config import Config
            import redis
            
            # Parse Redis URL
            redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
            
            # Try to connect with a short timeout
            r = redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
            r.ping()
            
            return True, "Redis connection successful"
        except Exception as e:
            # Redis is optional, so just return failure
            return False, f"Redis unavailable: {str(e)[:50]}"
    
    def check_external_tools(self) -> Tuple[bool, str]:
        """Check availability of external tools"""
        tools_to_check = {
            'libreoffice': 'LibreOffice (for document conversion)',
            'wkhtmltopdf': 'wkhtmltopdf (for HTML to PDF)',
            'pdflatex': 'pdflatex (for LaTeX to PDF)',
            'pandoc': 'Pandoc (for document format conversion)',
            'qpdf': 'qpdf (for PDF encryption/decryption)',
        }
        
        missing_tools = []
        
        for tool, description in tools_to_check.items():
            try:
                if self._tool_available(tool):
                    logger.debug(f"  ✓ {tool} available")
                else:
                    missing_tools.append(f"{tool} ({description})")
                    logger.debug(f"  ✗ {tool} not available")
            except Exception as e:
                missing_tools.append(f"{tool} ({description})")
                logger.debug(f"  ✗ {tool} check failed: {str(e)}")
        
        if missing_tools:
            warning = f"Some external tools missing: {', '.join(missing_tools)}. Some features may not work."
            return True, warning  # Return True but with warning - not critical
        
        return True, "All external tools available"
    
    @staticmethod
    def _tool_available(tool_name: str) -> bool:
        """Check if an external tool is available in PATH"""
        try:
            # Different commands for different tools
            if tool_name == 'libreoffice':
                subprocess.run(['libreoffice', '--version'], capture_output=True, timeout=2, check=False)
            elif tool_name == 'wkhtmltopdf':
                subprocess.run(['wkhtmltopdf', '--version'], capture_output=True, timeout=2, check=False)
            elif tool_name == 'pdflatex':
                subprocess.run(['pdflatex', '--version'], capture_output=True, timeout=2, check=False)
            elif tool_name == 'pandoc':
                subprocess.run(['pandoc', '--version'], capture_output=True, timeout=2, check=False)
            elif tool_name == 'qpdf':
                subprocess.run(['qpdf', '--version'], capture_output=True, timeout=2, check=False)
            else:
                subprocess.run([tool_name, '--version'], capture_output=True, timeout=2, check=False)
            
            return True
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            return False
    
    def _format_results(self) -> Dict[str, any]:
        """Format health check results for return value"""
        return {
            'status': all(r.status for r in self.results if r.name in self.critical_checks),
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'checks': {
                r.name: {
                    'status': r.status,
                    'message': r.message,
                    'duration_ms': r.duration_ms,
                }
                for r in self.results
            },
            'summary': {
                'total': len(self.results),
                'passed': sum(1 for r in self.results if r.status),
                'failed': sum(1 for r in self.results if not r.status),
            }
        }


def run_health_checks(app=None, skip_optional: bool = False) -> bool:
    """
    Run application health checks and log results.
    
    Args:
        app: Flask application instance (optional, for context)
        skip_optional: If True, skip optional checks
        
    Returns:
        True if all critical checks passed, False otherwise
    """
    health_check = ApplicationHealthCheck()
    status, results = health_check.run_all_checks(skip_optional=skip_optional)
    
    if status:
        # Silent success - don't log
        pass
    else:
        logger.error("✗ Application health checks FAILED - startup aborted")
        logger.error(f"Details: {results}")
    
    return status


def get_health_status() -> Dict:
    """Get current health status of the application"""
    health_check = ApplicationHealthCheck()
    status, results = health_check.run_all_checks()
    return results


__all__ = [
    'HealthCheckResult',
    'ApplicationHealthCheck',
    'run_health_checks',
    'get_health_status',
]
