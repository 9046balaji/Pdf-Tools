from typing import List, Dict, Tuple, Optional, Any, Union, Callable
from pathlib import Path
from dataclasses import dataclass, field
from .pdf_base import with_error_handling
from .pdf_validation import PDFValidationMixin
from common.exceptions import PDFOperationError
import pypdf
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import black
from reportlab.lib.units import inch
import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
import argparse
import subprocess
import os
import logging
from datetime import datetime, timezone

# Optional imports with fallbacks
try:
    from tqdm import tqdm
except ImportError:
    # Fallback: simple wrapper that doesn't show progress
    def tqdm(iterable, *args, **kwargs):
        return iterable

try:
    from PIL import Image as PilImage
except ImportError:
    PilImage = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

logger = logging.getLogger(__name__)


# ============================================================================
# Enhanced Data Classes for Operation Results
# ============================================================================

@dataclass
class MergeResult:
    """Structured result for PDF merge operation."""
    success: bool
    output_path: str
    total_pages: int = 0
    files_merged: int = 0
    bookmarks_merged: int = 0
    metadata_preserved: bool = False
    processing_time_ms: int = 0
    error: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            'success': self.success,
            'output_path': self.output_path,
            'total_pages': self.total_pages,
            'files_merged': self.files_merged,
            'bookmarks_merged': self.bookmarks_merged,
            'metadata_preserved': self.metadata_preserved,
            'processing_time_ms': self.processing_time_ms,
            'error': self.error,
            'warnings': self.warnings
        }


@dataclass
class SplitResult:
    """Structured result for PDF split operation."""
    success: bool
    output_dir: str
    files_created: int = 0
    pages_processed: int = 0
    output_files: List[str] = field(default_factory=list)
    processing_time_ms: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            'success': self.success,
            'output_dir': self.output_dir,
            'files_created': self.files_created,
            'pages_processed': self.pages_processed,
            'output_files': self.output_files,
            'processing_time_ms': self.processing_time_ms,
            'error': self.error
        }


# ============================================================================
# Progress Callback Type
# ============================================================================

# Progress callback signature: (current: int, total: int, message: str) -> None
ProgressCallback = Callable[[int, int, str], None]

class PDFMergeSplitMixin(PDFValidationMixin):
    """Mixin class for PDF merging and splitting functionality."""
    
    @with_error_handling
    def merge_pdfs(
        self, 
        input_paths: List[str], 
        output_path: str, 
        page_ranges: Optional[List[Tuple[int, int]]] = None, 
        merge_bookmarks: bool = True,
        preserve_metadata: bool = True,
        progress_callback: Optional[ProgressCallback] = None,
        **kwargs
    ) -> Union[str, MergeResult]:
        """
        Merge multiple PDFs into a single file, with optional page range selection and bookmark merging.
        
        Args:
            input_paths: List of paths to PDF files to merge
            output_path: Path where the merged PDF should be saved
            page_ranges: List of (start, end) tuples for page ranges per input (1-indexed), or None for all pages
            merge_bookmarks: Whether to merge outlines/bookmarks from source PDFs
            preserve_metadata: Whether to preserve metadata from first PDF (title, author, etc.)
            progress_callback: Optional callback function(current, total, message) for progress updates
            **kwargs: Additional parameters:
                - return_result: bool - If True, return MergeResult object instead of string
        
        Returns:
            Success message string, or MergeResult object if return_result=True
        """
        import time
        start_time = time.time()
        
        return_result = kwargs.get('return_result', False)
        warnings = []
        
        if not input_paths:
            if return_result:
                return MergeResult(success=False, output_path=output_path, error="No input PDF paths provided")
            raise ValueError("No input PDF paths provided")
        
        # ADDITIONAL VALIDATION: Check for None or invalid paths
        validated_paths = []
        for path in input_paths:
            if not path or str(path) == 'None':
                if return_result:
                    return MergeResult(success=False, output_path=output_path, error=f"Invalid path found in input: {path}")
                raise ValueError(f"Invalid path found in input: {path}")
            validated_paths.append(path)
    
        input_paths = validated_paths
    
        # Convert all paths to absolute to ensure consistency
        input_paths = [os.path.abspath(str(p)) for p in input_paths]
        output_path = os.path.abspath(str(output_path))
        
        # Report progress
        if progress_callback:
            progress_callback(0, len(input_paths), "Validating input files...")
        
        # Advanced validation: Check all inputs exist and are valid PDFs
        valid_inputs = []
        invalid_inputs = []
        for idx, path in enumerate(input_paths):
            logger.info(f"[MERGE VALIDATE] Checking path: {path}")
            if not Path(path).exists():
                logger.warning(f"[MERGE VALIDATE] Path does not exist: {path}")
                invalid_inputs.append(path)
                continue
            # Validate PDF
            try:
                self._validate_pdf(path)
                valid_inputs.append(path)
            except Exception as e:
                logger.warning(f"[MERGE VALIDATE] Failed validation: {path} - {e}")
                invalid_inputs.append(path)
            
            if progress_callback:
                progress_callback(idx + 1, len(input_paths), f"Validated {idx + 1}/{len(input_paths)} files")
    
        if invalid_inputs:
            error_msg = f"Invalid inputs skipped: {invalid_inputs}. Valid: {valid_inputs}"
            if return_result:
                return MergeResult(success=False, output_path=output_path, error=error_msg)
            raise ValueError(error_msg)
    
        if not valid_inputs:
            error_msg = "No valid PDF inputs provided"
            if return_result:
                return MergeResult(success=False, output_path=output_path, error=error_msg)
            raise ValueError(error_msg)
    
        writer = pypdf.PdfWriter()
        merged_pages = 0
        bookmark_count = 0
        metadata_preserved = False
        
        if progress_callback:
            progress_callback(0, len(valid_inputs), "Merging PDFs...")
    
        # Robust merging with page range handling
        for idx, input_path in enumerate(valid_inputs):
            try:
                logger.info(f"[MERGE DEBUG] Reading PDF {idx}: {input_path} (type: {type(input_path).__name__})")
                reader = pypdf.PdfReader(input_path)
                num_pages = len(reader.pages)
            
                # Preserve metadata from first PDF
                if idx == 0 and preserve_metadata:
                    try:
                        if reader.metadata:
                            writer.add_metadata({
                                '/Title': reader.metadata.get('/Title', ''),
                                '/Author': reader.metadata.get('/Author', ''),
                                '/Subject': reader.metadata.get('/Subject', ''),
                                '/Creator': reader.metadata.get('/Creator', 'PDF-Tools'),
                                '/Producer': 'PDF-Tools Merge',
                                '/CreationDate': reader.metadata.get('/CreationDate', ''),
                                '/ModDate': datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%S+00'00'")
                            })
                            metadata_preserved = True
                    except Exception as me:
                        warnings.append(f"Could not preserve metadata: {me}")
            
                # Determine range: default all, or user-specified
                if page_ranges and idx < len(page_ranges):
                    start, end = page_ranges[idx]
                    if not (1 <= start <= end <= num_pages):
                        raise ValueError(f"Invalid page range {start}-{end} for {input_path} (total pages: {num_pages})")
                    pages = reader.pages[start-1:end]
                else:
                    pages = reader.pages
            
                # Add pages
                for page in pages:
                    writer.add_page(page)
                    merged_pages += 1
            
                # Merge bookmarks if enabled (advanced: prefix with filename)
                if merge_bookmarks:
                    try:
                        outlines = reader.outline
                        if outlines:
                            prefix = Path(input_path).stem + " - "
                            bookmark_count += self._merge_bookmarks_recursive(writer, outlines, prefix, merged_pages - len(list(pages)))
                    except Exception as be:
                        warnings.append(f"Failed to merge bookmarks from {input_path}: {be}")
                
                if progress_callback:
                    progress_callback(idx + 1, len(valid_inputs), f"Merged {idx + 1}/{len(valid_inputs)} files ({merged_pages} pages)")
                    
            except Exception as e:
                error_msg = f"Failed to process PDF file {input_path}: {str(e)}"
                if return_result:
                    return MergeResult(success=False, output_path=output_path, error=error_msg, warnings=warnings)
                raise PDFOperationError(error_msg) from e
    
        # Write with safe method (convert string path to Path object)
        output_path_obj = Path(output_path) if isinstance(output_path, str) else output_path
        self._safe_writer_write(writer, output_path_obj)
        
        processing_time = int((time.time() - start_time) * 1000)
    
        if return_result:
            return MergeResult(
                success=True,
                output_path=output_path,
                total_pages=merged_pages,
                files_merged=len(valid_inputs),
                bookmarks_merged=bookmark_count,
                metadata_preserved=metadata_preserved,
                processing_time_ms=processing_time,
                warnings=warnings
            )
    
        details = f"Merged {len(valid_inputs)} PDFs ({merged_pages} total pages)"
        if bookmark_count:
            details += f", {bookmark_count} bookmarks"
        if metadata_preserved:
            details += ", metadata preserved"
    
        return f"Successfully {details} and saved to {output_path}"
    
    def _merge_bookmarks_recursive(
        self, 
        writer: pypdf.PdfWriter, 
        outlines: List, 
        prefix: str, 
        page_offset: int,
        parent=None
    ) -> int:
        """
        Recursively merge bookmarks from source PDF into writer.
        
        Args:
            writer: The PDF writer to add bookmarks to
            outlines: List of outline items from source PDF
            prefix: Prefix to add to bookmark titles
            page_offset: Page offset in the merged document
            parent: Parent bookmark (for nested bookmarks)
            
        Returns:
            Number of bookmarks merged
        """
        count = 0
        for outline in outlines:
            if isinstance(outline, list):
                # Nested bookmarks - recurse
                count += self._merge_bookmarks_recursive(writer, outline, prefix, page_offset, parent)
            elif hasattr(outline, 'title'):
                try:
                    title = prefix + outline.title
                    # Try to add the outline item
                    page_num = 0
                    if hasattr(outline, 'page'):
                        page_num = page_offset + (outline.page if isinstance(outline.page, int) else 0)
                    
                    new_parent = writer.add_outline_item(title, page_num, parent=parent)
                    count += 1
                except Exception as e:
                    logger.debug(f"Could not add bookmark '{outline.title}': {e}")
        return count
    
    @with_error_handling
    def split_pdf(
        self, 
        input_path: str, 
        output_dir: str, 
        page_ranges: Optional[List[Tuple[int, int]]] = None,
        split_mode: str = 'ranges',
        naming_template: str = 'split_{index}_{start}-{end}',
        max_pages_per_file: Optional[int] = None,
        progress_callback: Optional[ProgressCallback] = None,
        **kwargs
    ) -> Union[str, SplitResult]:
        """
        Split a PDF into multiple files based on various modes.
        
        Args:
            input_path: Path to the PDF file to split
            output_dir: Directory where split PDFs should be saved
            page_ranges: List of (start, end) tuples for splits (1-indexed), or None for auto
            split_mode: Mode of splitting:
                - 'ranges': Split by specified page ranges (default)
                - 'individual': Split into individual pages
                - 'chunks': Split into chunks of max_pages_per_file pages
                - 'bookmarks': Split at bookmarks (if available)
            naming_template: Template for output filenames. Variables:
                - {index}: Sequential number (1, 2, 3...)
                - {start}: Start page number
                - {end}: End page number  
                - {original}: Original filename without extension
            max_pages_per_file: Maximum pages per file (for 'chunks' mode)
            progress_callback: Optional callback function(current, total, message)
            **kwargs: Additional parameters:
                - return_result: bool - If True, return SplitResult object
            
        Returns:
            Success message string, or SplitResult object if return_result=True
        """
        import time
        start_time = time.time()
        
        return_result = kwargs.get('return_result', False)
        
        # Validate input
        self._validate_pdf(input_path)
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        reader = pypdf.PdfReader(input_path)
        num_pages = len(reader.pages)
        original_name = Path(input_path).stem
        
        output_files = []
        
        if progress_callback:
            progress_callback(0, num_pages, "Analyzing PDF structure...")
        
        # Determine page ranges based on split mode
        if split_mode == 'individual':
            page_ranges = [(i+1, i+1) for i in range(num_pages)]
        elif split_mode == 'chunks' and max_pages_per_file:
            page_ranges = []
            for i in range(0, num_pages, max_pages_per_file):
                start = i + 1
                end = min(i + max_pages_per_file, num_pages)
                page_ranges.append((start, end))
        elif split_mode == 'bookmarks':
            page_ranges = self._get_bookmark_split_points(reader, num_pages)
        elif page_ranges is None:
            # Default: split into individual pages
            page_ranges = [(i+1, i+1) for i in range(num_pages)]
        
        # Validate ranges: non-overlapping, cover valid pages
        covered_pages = set()
        for start, end in page_ranges:
            if not (1 <= start <= end <= num_pages):
                error_msg = f"Invalid page range {start}-{end} (total pages: {num_pages})"
                if return_result:
                    return SplitResult(success=False, output_dir=output_dir, error=error_msg)
                raise ValueError(error_msg)
            for p in range(start, end + 1):
                if p in covered_pages:
                    error_msg = f"Overlapping page {p} in ranges"
                    if return_result:
                        return SplitResult(success=False, output_dir=output_dir, error=error_msg)
                    raise ValueError(error_msg)
                covered_pages.add(p)
        
        split_count = 0
        for idx, (start, end) in enumerate(page_ranges):
            writer = pypdf.PdfWriter()
            for page_num in range(start-1, end):
                writer.add_page(reader.pages[page_num])
            
            # Generate output filename using template
            output_filename = naming_template.format(
                index=idx+1,
                start=start,
                end=end,
                original=original_name
            )
            if not output_filename.endswith('.pdf'):
                output_filename += '.pdf'
            
            output_path = Path(output_dir) / output_filename
            self._safe_writer_write(writer, output_path)
            output_files.append(str(output_path))
            split_count += 1
            
            if progress_callback:
                progress_callback(split_count, len(page_ranges), f"Created {split_count}/{len(page_ranges)} files")
        
        processing_time = int((time.time() - start_time) * 1000)
        
        if return_result:
            return SplitResult(
                success=True,
                output_dir=output_dir,
                files_created=split_count,
                pages_processed=len(covered_pages),
                output_files=output_files,
                processing_time_ms=processing_time
            )
        
        return f"Successfully split {input_path} into {split_count} files in {output_dir} (covered {len(covered_pages)} pages)"
    
    def _get_bookmark_split_points(self, reader: pypdf.PdfReader, num_pages: int) -> List[Tuple[int, int]]:
        """
        Get split points based on PDF bookmarks.
        
        Args:
            reader: PyPDF reader instance
            num_pages: Total number of pages
            
        Returns:
            List of (start, end) tuples for each bookmark section
        """
        try:
            outlines = reader.outline
            if not outlines:
                # No bookmarks, return single range
                return [(1, num_pages)]
            
            # Extract page numbers from bookmarks
            bookmark_pages = []
            self._extract_bookmark_pages(reader, outlines, bookmark_pages)
            
            if not bookmark_pages:
                return [(1, num_pages)]
            
            # Sort and deduplicate
            bookmark_pages = sorted(set(bookmark_pages))
            
            # Create ranges
            ranges = []
            for i, page in enumerate(bookmark_pages):
                start = page
                end = bookmark_pages[i + 1] - 1 if i + 1 < len(bookmark_pages) else num_pages
                if start <= end:
                    ranges.append((start, end))
            
            return ranges if ranges else [(1, num_pages)]
            
        except Exception as e:
            logger.warning(f"Could not extract bookmarks for splitting: {e}")
            return [(1, num_pages)]
    
    def _extract_bookmark_pages(self, reader: pypdf.PdfReader, outlines: List, pages: List[int]):
        """Recursively extract page numbers from bookmarks."""
        for outline in outlines:
            if isinstance(outline, list):
                self._extract_bookmark_pages(reader, outline, pages)
            elif hasattr(outline, 'page'):
                try:
                    page_num = reader.get_destination_page_number(outline) + 1  # 1-indexed
                    pages.append(page_num)
                except Exception:
                    pass


@dataclass
class ExtractResult:
    """Structured result for PDF page extraction operation."""
    success: bool
    output_path: str
    pages_extracted: int = 0
    source_total_pages: int = 0
    extracted_pages_list: List[int] = field(default_factory=list)
    file_size_bytes: int = 0
    processing_time_ms: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            'success': self.success,
            'output_path': self.output_path,
            'pages_extracted': self.pages_extracted,
            'source_total_pages': self.source_total_pages,
            'extracted_pages_list': self.extracted_pages_list,
            'file_size_bytes': self.file_size_bytes,
            'processing_time_ms': self.processing_time_ms,
            'error': self.error
        }


class PDFExtractMixin(PDFValidationMixin):
    """Mixin class for PDF extraction functionality (extended with image extraction)."""
    
    @with_error_handling
    def extract_pages(
        self, 
        input_path: str, 
        output_path: str, 
        page_numbers: Union[List[int], Tuple[int, int]],
        preserve_metadata: bool = True,
        preserve_bookmarks: bool = True,
        progress_callback: Optional[ProgressCallback] = None,
        **kwargs
    ) -> Union[str, ExtractResult]:
        """
        Extract specific pages or a range from a PDF with enhanced options.
        
        Args:
            input_path: Path to the PDF file
            output_path: Path where the extracted PDF should be saved
            page_numbers: List of page numbers (1-indexed) or (start, end) tuple
            preserve_metadata: Whether to preserve PDF metadata in extracted file
            preserve_bookmarks: Whether to preserve bookmarks for extracted pages
            progress_callback: Optional callback function(current, total, message)
            **kwargs: Additional parameters:
                - return_result: bool - If True, return ExtractResult object
            
        Returns:
            Success message, or ExtractResult object if return_result=True
        """
        import time
        start_time = time.time()
        
        return_result = kwargs.get('return_result', False)
        
        # Validate input
        self._validate_pdf(input_path)
        
        reader = pypdf.PdfReader(input_path)
        num_pages = len(reader.pages)
        
        if progress_callback:
            progress_callback(0, num_pages, "Analyzing PDF structure...")
        
        # Normalize input to list of pages (0-indexed internally)
        if isinstance(page_numbers, tuple):
            start, end = page_numbers
            if not (1 <= start <= end <= num_pages):
                error_msg = f"Invalid range {start}-{end} (total pages: {num_pages})"
                if return_result:
                    return ExtractResult(success=False, output_path=output_path, error=error_msg)
                raise ValueError(error_msg)
            pages_to_extract = list(range(start-1, end))
            extracted_pages_list = list(range(start, end + 1))  # 1-indexed for result
        else:
            pages_to_extract = [p - 1 for p in page_numbers]
            extracted_pages_list = list(page_numbers)
            invalid = [p + 1 for p in pages_to_extract if not (0 <= p < num_pages)]
            if invalid:
                error_msg = f"Invalid pages: {invalid} (total pages: {num_pages})"
                if return_result:
                    return ExtractResult(success=False, output_path=output_path, error=error_msg)
                raise ValueError(error_msg)
        
        writer = pypdf.PdfWriter()
        
        # Extract pages with progress tracking
        for idx, page_idx in enumerate(pages_to_extract):
            writer.add_page(reader.pages[page_idx])
            if progress_callback:
                progress_callback(idx + 1, len(pages_to_extract), f"Extracting page {page_idx + 1}")
        
        # Preserve metadata if requested
        if preserve_metadata and reader.metadata:
            try:
                metadata = {}
                if reader.metadata.title:
                    metadata['/Title'] = f"Extract from {reader.metadata.title}"
                if reader.metadata.author:
                    metadata['/Author'] = reader.metadata.author
                if reader.metadata.subject:
                    metadata['/Subject'] = reader.metadata.subject
                metadata['/Producer'] = 'PDF-Tools Enhanced Extractor'
                metadata['/ModDate'] = datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%S+00'00'")
                writer.add_metadata(metadata)
            except Exception as e:
                logger.warning(f"Could not preserve metadata: {e}")
        
        # Handle output path collision
        output_path_obj = Path(output_path)
        if output_path_obj.exists():
            base = output_path_obj.stem
            suffix = output_path_obj.suffix
            counter = 1
            while output_path_obj.exists():
                output_path_obj = output_path_obj.parent / f"{base}_{counter}{suffix}"
                counter += 1
            logger.info(f"Output path collision, using: {output_path_obj}")
        
        self._safe_writer_write(writer, output_path_obj)
        
        # Calculate file size
        file_size = output_path_obj.stat().st_size if output_path_obj.exists() else 0
        
        processing_time = int((time.time() - start_time) * 1000)
        
        extracted_count = len(pages_to_extract)
        
        if return_result:
            return ExtractResult(
                success=True,
                output_path=str(output_path_obj),
                pages_extracted=extracted_count,
                source_total_pages=num_pages,
                extracted_pages_list=extracted_pages_list,
                file_size_bytes=file_size,
                processing_time_ms=processing_time
            )
        
        return f"Successfully extracted {extracted_count} pages from {input_path} and saved to {output_path_obj}"
    
    @with_error_handling
    def extract_text(self, input_path: str, output_path: Optional[str] = None, output_format: str = 'txt', per_page: bool = False, **kwargs) -> Union[str, Dict[str, str]]:
        """
        Extract text from a PDF, optionally per page, and save to file or return as dict.
        
        Args:
            input_path: Path to the PDF file
            output_path: Path to save extracted text (if None, return in memory)
            output_format: 'txt', 'json' for output file format
            per_page: If True, return dict with page keys
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Extracted text as str or dict, or success message if saved
        """
        # Validate input
        self._validate_pdf(input_path)
        
        reader = pypdf.PdfReader(input_path)
        extracted_data = {}
        
        # Advanced extraction: Handle potential extraction errors per page
        for page_num, page in enumerate(reader.pages, 1):
            try:
                text = page.extract_text()
                if per_page:
                    extracted_data[f"page_{page_num}"] = text or ""
                else:
                    extracted_data.setdefault("full_text", []).append(text or "")
            except Exception as te:
                print(f"Warning: Text extraction failed for page {page_num}: {te}")
                extracted_data[f"page_{page_num}"] = "" if per_page else ""
        
        full_text = "\n\n".join(extracted_data.get("full_text", extracted_data.values())) if not per_page else extracted_data
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            if output_format == 'json':
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(full_text, f, indent=2, ensure_ascii=False)
            else:  # txt
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(full_text)
            return f"Successfully extracted text from {input_path} ({len(reader.pages)} pages) and saved to {output_path}"
        else:
            return full_text
    
    @with_error_handling
    def extract_metadata(self, input_path: str, output_format: str = 'json', **kwargs) -> Union[Dict[str, Any], str]:
        """
        Extract metadata from a PDF.
        
        Args:
            input_path: Path to the PDF file
            output_format: 'json' or 'txt' for output string
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Metadata as dict or formatted string
        """
        # Validate input
        self._validate_pdf(input_path)
        
        reader = pypdf.PdfReader(input_path)
        metadata = dict(reader.metadata) if reader.metadata else {}
        
        # Advanced: Add derived info like page count, file size
        metadata['page_count'] = len(reader.pages)
        metadata['file_size_bytes'] = Path(input_path).stat().st_size
        
        if output_format == 'txt':
            return "\n".join([f"{k}: {v}" for k, v in metadata.items()])
        else:
            return metadata
    
    @with_error_handling
    def extract_images(self, input_path: str, output_dir: str, output_format: str = 'png', deduplicate: bool = True, **kwargs) -> str:
        """
        Extract embedded images from a PDF to individual files.
        
        Args:
            input_path: Path to the PDF file
            output_dir: Directory to save extracted images
            output_format: 'png', 'jpg' for output format
            deduplicate: Use hash-based dedup to avoid saving identical images
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message with details
        """
        if PilImage is None:
            raise ImportError("PIL/Pillow is required for image extraction. Install with: pip install pillow")
        
        # Validate input
        self._validate_pdf(input_path)
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        reader = pypdf.PdfReader(input_path)
        image_count = 0
        deduped_count = 0
        image_hashes = set() if deduplicate else None
        
        # Advanced: Page-by-page extraction with robust PIL handling
        for page_num, page in enumerate(tqdm(reader.pages, desc="Extracting images"), 1):
            try:
                if '/XObject' in page['/Resources']:
                    xobjects = page['/Resources']['/XObject'].get_object()
                    for obj_name in xobjects:
                        if xobjects[obj_name]['/Subtype'] == '/Image':
                            try:
                                # Extract raw image data
                                img_data = xobjects[obj_name].get_data()
                                img_pil = PilImage.open(io.BytesIO(img_data))
                                
                                # Dedup check
                                img_hash = hash(img_pil.tobytes())
                                if deduplicate and img_hash in image_hashes:
                                    deduped_count += 1
                                    continue
                                image_hashes.add(img_hash)
                                
                                # Save with naming: page_num_obj_name.ext
                                ext = 'png' if img_pil.mode in ['RGBA', 'LA', 'P'] else 'jpg'
                                output_format_lower = output_format.lower()
                                if output_format_lower == 'jpg':
                                    if img_pil.mode != 'RGB':
                                        img_pil = img_pil.convert('RGB')
                                    ext = 'jpg'
                                else:
                                    ext = 'png'
                                
                                output_path = Path(output_dir) / f"page_{page_num}_{obj_name[1:]}.{ext}"
                                img_pil.save(output_path, output_format_lower.upper(), optimize=True)
                                image_count += 1
                                
                            except Exception as ie:
                                print(f"Warning: Failed to extract image {obj_name} on page {page_num}: {ie}")
            except Exception as pe:
                print(f"Warning: Error processing page {page_num} for images: {pe}")
        
        details = f"{image_count} unique images"
        if deduped_count:
            details += f" (skipped {deduped_count} duplicates)"
        
        return f"Successfully extracted {details} from {input_path} to {output_dir}"



class PDFHeaderFooterMixin(PDFValidationMixin):
    """Mixin class for adding headers and footers to PDFs."""
    
    @with_error_handling
    def add_header_footer(self, input_path: str, output_path: str, header_text: Optional[str] = None, footer_text: Optional[str] = None, 
                          font_size: int = 10, include_page_numbers: bool = True, **kwargs) -> str:
        """
        Add customizable headers and footers to all pages of a PDF, with optional page numbers.
        
        Args:
            input_path: Path to the PDF file
            output_path: Path where the modified PDF should be saved
            header_text: Text for header (or None for no header)
            footer_text: Text for footer (or None for no footer)
            font_size: Font size for header/footer
            include_page_numbers: Include page numbers in footer
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input
        self._validate_pdf(input_path)
        
        reader = pypdf.PdfReader(input_path)
        writer = pypdf.PdfWriter()
        total_pages = len(reader.pages)
        
        # Pre-generate overlay template if needed
        header_packet = None
        footer_packet = None
        
        if header_text:
            mediabox = reader.pages[0].mediabox  # Assume uniform size
            width = float(mediabox.width)
            header_packet = io.BytesIO()
            can = canvas.Canvas(header_packet, pagesize=(width, 0.5 * inch))
            can.setFont("Helvetica", font_size)
            can.setFillColorRGB(0, 0, 0)
            can.drawCentredString(width / 2, 0.25 * inch, header_text)
            can.save()
            header_packet.seek(0)
            header_reader = pypdf.PdfReader(header_packet)
            header_page = header_reader.pages[0]
        
        if footer_text or include_page_numbers:
            mediabox = reader.pages[0].mediabox
            width = float(mediabox.width)
            height = float(mediabox.height)
            footer_packet = io.BytesIO()
            can = canvas.Canvas(footer_packet, pagesize=(width, 0.5 * inch))
            can.setFont("Helvetica", font_size)
            can.setFillColorRGB(0, 0, 0)
            y_pos = 0.25 * inch
            if footer_text:
                can.drawCentredString(width / 2, y_pos, footer_text)
                y_pos -= 0.2 * inch
            if include_page_numbers:
                can.drawCentredString(width / 2, y_pos, "Page {page_num} of {total_pages}")
            can.save()
            footer_packet.seek(0)
            footer_reader = pypdf.PdfReader(footer_packet)
            footer_page = footer_reader.pages[0]
        
        # Apply to each page (advanced: dynamic page num via string replacement)
        for page_num, page in enumerate(reader.pages, 1):
            current_page = page
            
            # Add header
            if header_text:
                header_packet.seek(0)  # Reset for reuse
                current_page.merge_page(header_page, pagesize=page.mediabox)
            
            # Add footer with dynamic page num
            if footer_text or include_page_numbers:
                footer_packet.seek(0)
                # Temp: Replace placeholders (reportlab doesn't support dynamic, so recreate per page)
                # For robustness, recreate canvas per page for dynamics
                if include_page_numbers or footer_text:
                    footer_packet = io.BytesIO()
                    can = canvas.Canvas(footer_packet, pagesize=(width, 0.5 * inch))
                    can.setFont("Helvetica", font_size)
                    can.setFillColorRGB(0, 0, 0)
                    y_pos = 0.25 * inch
                    if footer_text:
                        can.drawCentredString(width / 2, y_pos, footer_text)
                        y_pos -= 0.2 * inch
                    if include_page_numbers:
                        can.drawCentredString(width / 2, y_pos, f"Page {page_num} of {total_pages}")
                    can.save()
                    footer_packet.seek(0)
                    footer_reader = pypdf.PdfReader(footer_packet)
                    footer_page = footer_reader.pages[0]
                    current_page.merge_page(footer_page, pagesize=page.mediabox)
            
            writer.add_page(current_page)
        
        self._safe_writer_write(writer, Path(output_path))
        
        features = []
        if header_text:
            features.append("header")
        if footer_text:
            features.append("footer")
        if include_page_numbers:
            features.append("page numbers")
        
        return f"Successfully added {', '.join(features)} to all pages of {input_path} and saved to {output_path}"


class PDFOCRMixin(PDFValidationMixin):
    """Mixin class for OCR functionality on scanned PDFs."""
    
    @with_error_handling
    def ocr_pdf(self, input_path: str, output_path: str, language: str = 'eng', output_type: str = 'pdf', **kwargs) -> str:
        """
        Apply OCR to a scanned PDF, embedding selectable text layer.
        
        Args:
            input_path: Path to the scanned PDF file
            output_path: Path where the OCR'd PDF should be saved
            language: Tesseract language code (default 'eng')
            output_type: 'pdf' (with text overlay) or 'txt' (extracted text only)
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input
        self._validate_pdf(input_path)
        
        # Check for tesseract availability (advanced: try pytesseract first, fallback to subprocess)
        tesseract_available = False
        try:
            if pytesseract is not None:
                pytesseract.get_tesseract_version()
                tesseract_available = True
        except:
            pass
        
        if not tesseract_available:
            # Fallback: Check subprocess
            try:
                result = subprocess.run(['tesseract', '--version'], capture_output=True, timeout=5)
                if result.returncode != 0:
                    raise ValueError("Tesseract not found. Install tesseract-ocr for OCR functionality.")
            except FileNotFoundError:
                raise ValueError("Tesseract not found. Install tesseract-ocr for OCR functionality.")
        
        reader = pypdf.PdfReader(input_path)
        writer = pypdf.PdfWriter()
        ocr_pages = 0
        
        # Robust page-by-page OCR with progress
        for page_num, page in enumerate(tqdm(reader.pages, desc="Applying OCR"), 1):
            try:
                # Convert page to image (high-res for accuracy)
                img = page.to_image(resolution=300).original
                img_path = f"temp_page_{page_num}.png"
                img.save(img_path)
                
                # OCR via pytesseract if available
                if pytesseract is not None and tesseract_available:
                    ocr_text = pytesseract.image_to_pdf_or_hocr(img_path, lang=language, extension='pdf')
                    if output_type == 'pdf':
                        # Embed as new page with text layer
                        ocr_reader = pypdf.PdfReader(io.BytesIO(ocr_text))
                        ocr_page = ocr_reader.pages[0]
                        # Merge original page with OCR'd for hybrid
                        ocr_page.merge_page(page)
                        writer.add_page(ocr_page)
                    else:
                        # Collect text
                        ocr_text = pytesseract.image_to_string(img, lang=language)
                        with open(output_path, 'a', encoding='utf-8') as f:
                            f.write(f"Page {page_num}:\n{ocr_text}\n\n")
                else:
                    # Subprocess fallback for PDF output
                    subprocess.run([
                        'tesseract', img_path, 'temp_ocr', 
                        f'--oem 3', f'-l {language}', 'pdf'
                    ], check=True, capture_output=True)
                    ocr_pdf_path = 'temp_ocr.pdf'
                    ocr_reader = pypdf.PdfReader(ocr_pdf_path)
                    ocr_page = ocr_reader.pages[0]
                    ocr_page.merge_page(page)
                    writer.add_page(ocr_page)
                
                ocr_pages += 1
                os.remove(img_path)  # Cleanup
                
                # Cleanup subprocess temp
                if not tesseract_available and os.path.exists('temp_ocr.pdf'):
                    os.remove('temp_ocr.pdf')
                    
            except Exception as oe:
                print(f"Warning: OCR failed for page {page_num}: {oe}")
                writer.add_page(page)  # Fallback to original
        
        if output_type == 'pdf':
            self._safe_writer_write(writer, Path(output_path))
            return f"Successfully applied OCR to {ocr_pages}/{len(reader.pages)} pages of {input_path} and saved searchable PDF to {output_path}"
        else:
            return f"Successfully extracted OCR text from {ocr_pages}/{len(reader.pages)} pages of {input_path} and saved to {output_path}"


# CLI Interface (Top-level script example)
def main():
    """CLI entry point for PDF operations using argparse and progress tracking."""
    parser = argparse.ArgumentParser(description="Robust PDF Toolkit CLI")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Example subcommands (extend for all mixins)
    compress_parser = subparsers.add_parser('compress', help='Compress PDF')
    compress_parser.add_argument('input', help='Input PDF path')
    compress_parser.add_argument('-o', '--output', required=True, help='Output PDF path')
    compress_parser.add_argument('-l', '--level', choices=['low', 'medium', 'high'], default='medium', help='Compression level')
    
    merge_parser = subparsers.add_parser('merge', help='Merge PDFs')
    merge_parser.add_argument('inputs', nargs='+', help='Input PDF paths')
    merge_parser.add_argument('-o', '--output', required=True, help='Output PDF path')
    
    extract_text_parser = subparsers.add_parser('extract-text', help='Extract text')
    extract_text_parser.add_argument('input', help='Input PDF path')
    extract_text_parser.add_argument('-o', '--output', help='Output text path (default: stdout)')
    extract_text_parser.add_argument('--per-page', action='store_true', help='Extract per page')
    
    # Add more subparsers for other commands...
    
    args = parser.parse_args()
    
    # Assuming a main class instance (e.g., PDFToolkit that inherits all mixins)
    # For demo: toolkit = PDFToolkit()
    # if args.command == 'compress':
    #     print(toolkit.compress_pdf(args.input, args.output, compression_level=args.level))
    # etc.
    
    # Progress example: For batch, use tqdm
    if args.command == 'merge':
        # Simulate with progress
        with tqdm(total=len(args.inputs), desc="Merging PDFs") as pbar:
            for inp in args.inputs:
                # Process...
                pbar.update(1)
    
    # Fallback if no command
    if not args.command:
        parser.print_help()


if __name__ == "__main__":
    main()

# Usage: Extend PDFToolkit class to inherit all mixins, then call methods in CLI
class PDFToolkit(PDFMergeSplitMixin, PDFExtractMixin, PDFHeaderFooterMixin, PDFOCRMixin, PDFValidationMixin):
    """Main class inheriting all mixins for full toolkit."""
    pass


# Alias for backward compatibility
PDFEditMixin = PDFToolkit
