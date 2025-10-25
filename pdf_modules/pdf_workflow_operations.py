"""
Workflow Operations Module
Handles batch processing and workflow execution for PDF operations
"""

import logging
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import List, Dict, Any, Optional, Callable, Generator

from pydantic import BaseModel, Field, validator  # Cite: Pydantic for schema validation (docs.pydantic.dev)
from structlog import get_logger  # Cite: Structured logging best practice (realpython.com/python-logging/)

from .pdf_base import with_error_handling, PDFOperationError, PDFValidationError
from .pdf_validation import PDFValidationMixin


# Structured return type for PDF operations (enforce in parent methods)
PDFResult = Dict[str, Any]  # {'success': bool, 'output_path': str, 'message': str, ...}

# Pydantic models for validation
class Operation(BaseModel):
    method: str = Field(..., description="Name of the PDF method to call")
    args: Dict[str, Any] = Field(default_factory=dict, description="Arguments for the method")

    @validator('method')
    def method_exists(cls, v, values):
        # Note: Full validation deferred to runtime in execute_workflow
        if not v:
            raise ValueError('Method name cannot be empty')
        return v

class WorkflowOperations(BaseModel):
    operations: List[Operation] = Field(..., min_items=1, description="List of operations")


logger = get_logger(__name__)  # Structured logger


@contextmanager
def temp_pdf_dir() -> Generator[Path, None, None]:
    """Context manager for temporary PDF directory with auto-cleanup."""
    with TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


class WorkflowOperationsMixin(PDFValidationMixin):
    """Mixin class for workflow and batch processing functionality."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.progress_callback: Optional[Callable[[str, int], None]] = None

    @with_error_handling
    def execute_workflow(self, operations: List[Dict[str, Any]], **kwargs) -> str:
        """
        Execute a sequence of PDF operations as a workflow.
        
        Each operation uses the output of the previous as input.
        
        Args:
            operations: List of operation dicts (validated via Pydantic)
            **kwargs: Additional parameters (e.g., base_output_dir)
            
        Returns:
            Success message with final output path
            
        Raises:
            PDFValidationError: Invalid operations
            PDFOperationError: Any operation fails
        """
        try:
            # Validate operations schema
            workflow = WorkflowOperations(operations=operations)
            operations = [op.dict() for op in workflow.operations]  # Normalized

            base_output_dir = kwargs.get('base_output_dir', Path.cwd())
            base_output_dir = Path(base_output_dir).resolve()

            if self.progress_callback:
                self.progress_callback("Starting workflow execution", 0)

            current_input: Optional[Path] = None
            final_output: Optional[Path] = None

            start_time = time.perf_counter()

            with temp_pdf_dir() as temp_dir:  # Atomic cleanup
                temp_dir = Path(temp_dir).resolve()

                for step_idx, op in enumerate(operations):
                    method_name = op['method']
                    args = op.get('args', {}).copy()

                    # Resolve paths
                    if 'input_path' in args:
                        args['input_path'] = Path(args['input_path']).resolve()
                    elif current_input:
                        args['input_path'] = current_input
                    else:
                        raise PDFValidationError(f"Step {step_idx}: Missing input_path")

                    if 'output_path' not in args:
                        temp_output = temp_dir / f"temp_step_{step_idx}_{uuid.uuid4()}.pdf"
                        args['output_path'] = temp_output
                    else:
                        args['output_path'] = (base_output_dir / args['output_path']).resolve()

                    if self.progress_callback:
                        progress = int((step_idx / len(operations)) * 100)
                        self.progress_callback(
                            f"Executing step {step_idx + 1}/{len(operations)}: {method_name}",
                            progress
                        )

                    # Execute with timing
                    step_start = time.perf_counter()
                    logger.info("Executing workflow step", step=step_idx + 1, method=method_name)
                    result: PDFResult = getattr(self, method_name)(**args)

                    step_duration = time.perf_counter() - step_start
                    logger.info("Workflow step completed", step=step_idx + 1, duration=step_duration)

                    if not result.get('success', False):
                        raise PDFOperationError(
                            f"Step {step_idx + 1} failed: {result.get('message', 'Unknown error')}"
                        )

                    current_input = Path(result['output_path']).resolve()
                    final_output = current_input

            duration = time.perf_counter() - start_time
            logger.info("Workflow completed", duration=duration, final_output=str(final_output))

            if self.progress_callback:
                self.progress_callback("Workflow execution completed", 100)

            return f"Workflow completed successfully: final output {final_output}"

        except (PDFValidationError, PDFOperationError):
            raise
        except Exception as e:
            logger.error("Workflow execution failed", error=str(e), exc_info=True)
            raise PDFOperationError(f"Workflow execution failed: {str(e)}") from e

    @with_error_handling
    def process_workflow(self, input_path: str, output_path: str, operations: List[Dict[str, Any]], **kwargs) -> str:
        """
        Wrapper around execute_workflow with input validation.
        
        Args:
            input_path: Input PDF path
            output_path: Final output path
            operations: List of operations
            **kwargs: Passed to execute_workflow
            
        Returns:
            Success message
            
        Raises:
            PDFValidationError, PDFOperationError
        """
        try:
            input_p = Path(input_path).resolve()
            self._validate_file(str(input_p))  # Assumes _validate_file takes str

            # Inject input/output into first/last ops if needed
            if operations:
                if 'input_path' not in operations[0].get('args', {}):
                    operations[0]['args'] = operations[0].get('args', {}) | {'input_path': str(input_p)}
                if 'output_path' not in operations[-1].get('args', {}):
                    operations[-1]['args'] = operations[-1].get('args', {}) | {'output_path': output_path}

            kwargs['base_output_dir'] = Path(output_path).parent
            result = self.execute_workflow(operations, **kwargs)

            logger.info("Workflow processed", input=str(input_p), output=output_path)
            return result

        except (PDFValidationError, PDFOperationError):
            raise
        except Exception as e:
            logger.error("Workflow processing failed", error=str(e), exc_info=True)
            raise PDFOperationError(f"Workflow processing failed: {str(e)}") from e

    @with_error_handling
    def bulk_process(self, method_name: str, file_list: List[str], output_dir: str, **kwargs) -> str:
        """
        Batch apply operation to multiple files, with optional concurrency.
        
        Args:
            method_name: Method name
            file_list: Input paths
            output_dir: Output directory
            **kwargs: Method args; 'max_workers': int (default: min(4, len(file_list)))
            
        Returns:
            Summary of processed files
            
        Raises:
            PDFValidationError, PDFOperationError
        """
        try:
            if not file_list:
                raise PDFValidationError("File list cannot be empty")
            if not method_name:
                raise PDFValidationError("Method name cannot be empty")

            output_dir = Path(output_dir).resolve()
            output_dir.mkdir(parents=True, exist_ok=True)

            if not hasattr(self, method_name):
                raise PDFOperationError(f"Unknown method: {method_name}")

            method = getattr(self, method_name)
            max_workers = kwargs.pop('max_workers', min(4, len(file_list)))
            output_prefix = kwargs.pop('output_prefix', 'processed')

            if self.progress_callback:
                self.progress_callback("Starting bulk processing", 0)

            results: List[str] = []

            # Special case: merge_pdfs (sequential, multi-input)
            if method_name == 'merge_pdfs':
                output_path = output_dir / f"{output_prefix}_merged.pdf"
                start_time = time.perf_counter()
                result: PDFResult = method(pdf_list=[Path(f).resolve() for f in file_list],
                                          output_path=str(output_path), **kwargs)
                duration = time.perf_counter() - start_time
                if result.get('success', False):
                    results.append(f"SUCCESS: {result['message']}")
                    logger.info("Bulk merge completed", files=len(file_list), output=str(output_path), duration=duration)
                else:
                    results.append(f"ERROR: {result.get('message', 'Unknown error')}")
                    logger.error("Bulk merge failed", error=result.get('message'))

                if self.progress_callback:
                    self.progress_callback("Bulk merge completed", 100)

            else:
                # Parallel processing for individual files
                def process_single(file_path: str, idx: int) -> str:
                    file_p = Path(file_path).resolve()
                    if not file_p.exists():
                        return f"SKIPPED (not found): {file_path}"
                    try:
                        # Generate output
                        base_name = file_p.name
                        if method_name == 'compress_pdf':
                            output_name = f"{output_prefix}_{idx}_{base_name}"
                        else:
                            name, ext = file_p.stem, file_p.suffix
                            output_name = f"{name}_{output_prefix}_{idx}{ext}"
                        output_path = output_dir / output_name

                        start_time = time.perf_counter()
                        result: PDFResult = method(input_path=str(file_p), output_path=str(output_path), **kwargs)
                        duration = time.perf_counter() - start_time

                        if result.get('success', False):
                            logger.info("File processed", file=str(file_p), output=str(output_path), duration=duration)
                            return f"SUCCESS: {result['message']}"
                        else:
                            logger.error("File processing failed", file=str(file_p), error=result.get('message'))
                            return f"ERROR processing {file_path}: {result.get('message', 'Unknown error')}"
                    except Exception as e:
                        logger.error("File processing exception", file=file_path, error=str(e), exc_info=True)
                        return f"ERROR processing {file_path}: {str(e)}"

                start_time = time.perf_counter()
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    future_to_idx = {
                        executor.submit(process_single, file_path, idx): idx
                        for idx, file_path in enumerate(file_list)
                    }
                    completed = 0
                    for future in as_completed(future_to_idx):
                        completed += 1
                        result_str = future.result()
                        results.append(result_str)
                        if self.progress_callback:
                            progress = int((completed / len(file_list)) * 100)
                            self.progress_callback(f"Bulk progress: {completed}/{len(file_list)}", progress)

                duration = time.perf_counter() - start_time
                logger.info("Bulk processing completed", files=len(file_list), workers=max_workers, duration=duration)

            successful = len([r for r in results if 'SUCCESS' in r])
            skipped_errors = len(file_list) - len(results) + len([r for r in results if 'SKIPPED' in r or 'ERROR' in r])
            summary = f"Bulk processed {len(file_list)} files: {successful} successful, {skipped_errors} skipped/failed"
            return summary

        except (PDFValidationError, PDFOperationError):
            raise
        except Exception as e:
            logger.error("Bulk processing failed", error=str(e), exc_info=True)
            raise PDFOperationError(f"Bulk processing failed: {str(e)}") from e