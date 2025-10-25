"""
Comprehensive Dependency Checker with Observability
- Validates all required tools are installed
- Initializes Prometheus metrics
- Provides detailed error messages and installation guidance
- Robust error handling for missing dependencies
"""
import shutil
import sys
import logging
import subprocess
from typing import Dict, Tuple, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

# Lazy import for metrics (optional)
_PROMETHEUS_INITIALIZED = False

def _init_prometheus():
    """Safely initialize Prometheus exporter if available"""
    global _PROMETHEUS_INITIALIZED
    if _PROMETHEUS_INITIALIZED:
        return
    
    try:
        from prometheus_client import start_http_server, Histogram, Counter
        start_http_server(8001)
        _PROMETHEUS_INITIALIZED = True
        logger.info("✓ Prometheus metrics enabled on :8001")
    except ImportError:
        logger.debug("prometheus-client not installed (optional)")
    except Exception as e:
        logger.warning(f"Prometheus init failed (optional): {e}")


# Global metrics (initialized on first use)
_CONVERSION_DURATION = None
_CONVERSION_ERRORS = None

def get_metrics():
    """Lazy-load metrics only when needed"""
    global _CONVERSION_DURATION, _CONVERSION_ERRORS
    if _CONVERSION_DURATION is None:
        try:
            from prometheus_client import Histogram, Counter
            _CONVERSION_DURATION = Histogram(
                'conversion_duration_seconds',
                'Conversion processing time',
                labelnames=['conversion_type', 'status']
            )
            _CONVERSION_ERRORS = Counter(
                'conversion_errors_total',
                'Total conversion errors',
                labelnames=['conversion_type', 'error_type']
            )
            logger.debug("Metrics initialized")
        except ImportError:
            logger.debug("Metrics unavailable (prometheus-client not installed)")
            return None, None
    return _CONVERSION_DURATION, _CONVERSION_ERRORS


class DependencyError(Exception):
    """Raised when required dependencies are missing"""
    pass


class DependencyChecker:
    """Validates and reports on system and Python dependencies"""
    
    DEPENDENCIES = {
        # System tools
        'soffice': {
            'type': 'executable',
            'alternative_names': ['soffice.exe', 'soffice.bin'],
            'purpose': 'LibreOffice - High-fidelity document conversions',
            'critical': True,
            'install_linux': 'apt-get install -y libreoffice',
            'install_macos': 'brew install libreoffice',
            'install_windows': 'Download from https://www.libreoffice.org/download/',
            'install_url': 'https://www.libreoffice.org/download/',
        },
        'pandoc': {
            'type': 'executable',
            'alternative_names': ['pandoc.exe'],
            'purpose': 'Pandoc - Document format conversions',
            'critical': True,
            'install_linux': 'apt-get install -y pandoc',
            'install_macos': 'brew install pandoc',
            'install_windows': 'Download from https://pandoc.org/installing.html',
            'install_url': 'https://pandoc.org/installing.html',
        },
        'jupyter': {
            'type': 'executable',
            'alternative_names': ['jupyter.exe'],
            'purpose': 'Jupyter - Notebook conversions',
            'critical': True,
            'install_linux': 'pip install jupyter',
            'install_macos': 'pip install jupyter',
            'install_windows': 'pip install jupyter',
        },
        'firejail': {
            'type': 'executable',
            'alternative_names': ['firejail.exe'],
            'purpose': 'Firejail - Process sandboxing (recommended)',
            'critical': False,
            'install_linux': 'apt-get install -y firejail',
            'install_macos': 'brew install firejail',
            'install_windows': 'Not available on Windows',
        },
        # Python packages
        'weasyprint': {
            'type': 'module',
            'module_name': 'weasyprint',
            'purpose': 'WeasyPrint - HTML/CSS to PDF conversion',
            'critical': True,
            'install_cmd': 'pip install weasyprint==52.7',
        },
        'defusedxml': {
            'type': 'module',
            'module_name': 'defusedxml',
            'purpose': 'DefusedXML - Secure XML parsing',
            'critical': True,
            'install_cmd': 'pip install defusedxml==0.7.1',
        },
        'celery': {
            'type': 'module',
            'module_name': 'celery',
            'purpose': 'Celery - Task queue',
            'critical': True,
            'install_cmd': 'pip install celery[redis]==5.4.0',
        },
        'pymupdf': {
            'type': 'module',
            'module_name': 'fitz',
            'purpose': 'PyMuPDF - PDF text extraction & validation',
            'critical': True,
            'install_cmd': 'pip install pymupdf==1.24.7',
        },
        'redis': {
            'type': 'module',
            'module_name': 'redis',
            'purpose': 'Redis - Cache and broker',
            'critical': True,
            'install_cmd': 'pip install redis==5.1.1',
        },
        'pybreaker': {
            'type': 'module',
            'module_name': 'pybreaker',
            'purpose': 'PyBreaker - Circuit breaker pattern',
            'critical': True,
            'install_cmd': 'pip install pybreaker==0.4.0',
        },
        'fastapi': {
            'type': 'module',
            'module_name': 'fastapi',
            'purpose': 'FastAPI - Web framework',
            'critical': True,
            'install_cmd': 'pip install fastapi==0.115.0',
        },
        'uvicorn': {
            'type': 'module',
            'module_name': 'uvicorn',
            'purpose': 'Uvicorn - ASGI server',
            'critical': True,
            'install_cmd': 'pip install uvicorn[standard]==0.32.0',
        },
        'docx': {
            'type': 'module',
            'module_name': 'docx',
            'purpose': 'python-docx - Word document handling',
            'critical': True,
            'install_cmd': 'pip install python-docx==1.1.0',
        },
        'openpyxl': {
            'type': 'module',
            'module_name': 'openpyxl',
            'purpose': 'openpyxl - Excel file handling',
            'critical': True,
            'install_cmd': 'pip install openpyxl==3.1.2',
        },
        'pptx': {
            'type': 'module',
            'module_name': 'pptx',
            'purpose': 'python-pptx - PowerPoint handling',
            'critical': True,
            'install_cmd': 'pip install python-pptx==1.0.2',
        },
        'prometheus-client': {
            'type': 'module',
            'module_name': 'prometheus_client',
            'purpose': 'Prometheus - Metrics (optional)',
            'critical': False,
            'install_cmd': 'pip install prometheus-client==0.20.0',
        },
    }
    
    @classmethod
    def check_executable(cls, exe_name: str) -> Tuple[bool, Optional[str]]:
        """Check if executable exists in PATH"""
        try:
            path = shutil.which(exe_name)
            return bool(path), path
        except Exception as e:
            logger.debug(f"Failed to check executable {exe_name}: {e}")
            return False, None
    
    @classmethod
    def check_python_module(cls, module_name: str) -> bool:
        """Check if Python module can be imported"""
        try:
            __import__(module_name)
            return True
        except ImportError:
            return False
        except Exception as e:
            logger.debug(f"Failed to import {module_name}: {e}")
            return False
    
    @classmethod
    def check_all(cls) -> Dict[str, Dict]:
        """Check all dependencies and return detailed status"""
        results = {}
        
        for dep_name, dep_info in cls.DEPENDENCIES.items():
            results[dep_name] = {
                'installed': False,
                'location': None,
                'purpose': dep_info.get('purpose', ''),
                'critical': dep_info.get('critical', False),
                'type': dep_info.get('type', 'unknown'),
            }
            
            try:
                if dep_info['type'] == 'executable':
                    # Try primary name
                    found, location = cls.check_executable(dep_name)
                    
                    # Try alternatives
                    if not found and 'alternative_names' in dep_info:
                        for alt_name in dep_info['alternative_names']:
                            found, location = cls.check_executable(alt_name)
                            if found:
                                break
                    
                    results[dep_name]['installed'] = found
                    results[dep_name]['location'] = location
                
                elif dep_info['type'] == 'module':
                    found = cls.check_python_module(dep_info['module_name'])
                    results[dep_name]['installed'] = found
            
            except Exception as e:
                logger.warning(f"Check for {dep_name} failed: {e}")
                results[dep_name]['installed'] = False
        
        return results
    
    @classmethod
    def get_installation_command(cls, dep_name: str) -> str:
        """Get installation command for a dependency"""
        if dep_name not in cls.DEPENDENCIES:
            return ""
        
        dep = cls.DEPENDENCIES[dep_name]
        if 'install_cmd' in dep:
            return dep['install_cmd']
        return f"See {dep.get('install_url', 'dependency website')}"
    
    @classmethod
    def generate_report(cls, verbose: bool = False) -> str:
        """Generate human-readable dependency report"""
        results = cls.check_all()
        lines = []
        
        lines.append("=" * 70)
        lines.append("DEPENDENCY CHECK REPORT")
        lines.append("=" * 70)
        
        # Separate by status
        installed = {k: v for k, v in results.items() if v['installed']}
        missing_critical = {k: v for k, v in results.items() if not v['installed'] and v['critical']}
        missing_optional = {k: v for k, v in results.items() if not v['installed'] and not v['critical']}
        
        # Summary
        lines.append(f"\n✓ INSTALLED: {len(installed)}/{len(results)}")
        lines.append(f"✗ MISSING (CRITICAL): {len(missing_critical)}")
        lines.append(f"ℹ MISSING (OPTIONAL): {len(missing_optional)}")
        
        # Installed (if verbose)
        if verbose and installed:
            lines.append("\n" + "-" * 70)
            lines.append("INSTALLED DEPENDENCIES:")
            lines.append("-" * 70)
            for name, info in installed.items():
                lines.append(f"  ✓ {name}")
                lines.append(f"    Purpose: {info['purpose']}")
                if info['location']:
                    lines.append(f"    Location: {info['location']}")
        
        # Missing critical
        if missing_critical:
            lines.append("\n" + "=" * 70)
            lines.append("⚠ CRITICAL MISSING DEPENDENCIES")
            lines.append("=" * 70)
            for name, info in missing_critical.items():
                lines.append(f"\n  ✗ {name}")
                lines.append(f"    Purpose: {info['purpose']}")
                cmd = cls.get_installation_command(name)
                if cmd:
                    lines.append(f"    Install: {cmd}")
        
        # Missing optional
        if missing_optional:
            lines.append("\n" + "-" * 70)
            lines.append("ℹ OPTIONAL MISSING DEPENDENCIES")
            lines.append("-" * 70)
            for name, info in missing_optional.items():
                lines.append(f"  ℹ {name}")
                lines.append(f"    Purpose: {info['purpose']}")
                cmd = cls.get_installation_command(name)
                if cmd:
                    lines.append(f"    Install: {cmd}")
        
        lines.append("\n" + "=" * 70)
        
        return "\n".join(lines)
    
    @classmethod
    def assert_critical_installed(cls) -> None:
        """Assert all critical dependencies are installed, raise otherwise"""
        results = cls.check_all()
        missing = [
            name for name, info in results.items()
            if not info['installed'] and info['critical']
        ]
        
        if missing:
            report = cls.generate_report(verbose=True)
            error_msg = f"\n{report}\n\nCannot start: Missing critical dependencies: {', '.join(missing)}"
            logger.error(error_msg)
            raise DependencyError(error_msg)
        
        logger.info("✓ All critical dependencies available")
    
    @classmethod
    def warn_optional_missing(cls) -> None:
        """Log warning for any missing optional dependencies"""
        results = cls.check_all()
        missing_optional = [
            name for name, info in results.items()
            if not info['installed'] and not info['critical']
        ]
        
        if missing_optional:
            logger.warning(f"Optional dependencies missing: {', '.join(missing_optional)}")
            logger.warning("Some features may have reduced functionality")


def check_dependencies_on_startup(verbose: bool = False) -> Dict[str, Dict]:
    """
    Check dependencies at application startup
    
    Args:
        verbose: If True, print detailed report
    
    Returns:
        Dictionary of dependency check results
    
    Raises:
        DependencyError: If critical dependencies are missing
    """
    try:
        results = DependencyChecker.check_all()
        
        if verbose:
            report = DependencyChecker.generate_report(verbose=True)
            logger.info(report)
        
        # Assert critical dependencies
        DependencyChecker.assert_critical_installed()
        
        # Warn about optional
        DependencyChecker.warn_optional_missing()
        
        # Initialize observability
        _init_prometheus()
        
        return results
    
    except DependencyError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during dependency check: {e}", exc_info=True)
        raise DependencyError(f"Dependency check failed: {e}") from e


if __name__ == '__main__':
    # For standalone usage: python -m common.dependency_checker
    import sys
    logging.basicConfig(level=logging.INFO)
    
    try:
        verbose = '--verbose' in sys.argv or '-v' in sys.argv
        results = check_dependencies_on_startup(verbose=verbose)
        sys.exit(0)
    except DependencyError as e:
        print(f"\n{e}\n", file=sys.stderr)
        sys.exit(1)
