from typing import List, Dict, Tuple, Optional, Any, Union
from pathlib import Path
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

class PDFMergeSplitMixin(PDFValidationMixin):
    """Mixin class for PDF merging and splitting functionality."""
    
    @with_error_handling
    def merge_pdfs(self, input_paths: List[str], output_path: str, page_ranges: Optional[List[Tuple[int, int]]] = None, merge_bookmarks: bool = True, **kwargs) -> str:
        """
        Merge multiple PDFs into a single file, with optional page range selection and bookmark merging.
        
        Args:
            input_paths: List of paths to PDF files to merge
            output_path: Path where the merged PDF should be saved
            page_ranges: List of (start, end) tuples for page ranges per input (1-indexed), or None for all pages
            merge_bookmarks: Whether to merge outlines/bookmarks from source PDFs
            **kwargs: Additional parameters (ignored)
        
        Returns:
            Success message with details
        """
        if not input_paths:
            raise ValueError("No input PDF paths provided")
        
        # ADDITIONAL VALIDATION: Check for None or invalid paths
        validated_paths = []
        for path in input_paths:
            if not path or str(path) == 'None':
                raise ValueError(f"Invalid path found in input: {path}")
            validated_paths.append(path)
    
        input_paths = validated_paths
    
        # Convert all paths to absolute to ensure consistency
        input_paths = [os.path.abspath(str(p)) for p in input_paths]
        output_path = os.path.abspath(str(output_path))
        
        # Advanced validation: Check all inputs exist and are valid PDFs
        valid_inputs = []
        invalid_inputs = []
        for path in input_paths:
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
    
        if invalid_inputs:
            raise ValueError(f"Invalid inputs skipped: {invalid_inputs}. Valid: {valid_inputs}")
    
        if not valid_inputs:
            raise ValueError("No valid PDF inputs provided")
    
        writer = pypdf.PdfWriter()
        merged_pages = 0
        bookmark_count = 0
    
        # Robust merging with page range handling
        for idx, input_path in enumerate(valid_inputs):
            try:
                logger.info(f"[MERGE DEBUG] Reading PDF {idx}: {input_path} (type: {type(input_path).__name__})")
                reader = pypdf.PdfReader(input_path)
                num_pages = len(reader.pages)
            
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
                if merge_bookmarks and '/Outlines' in reader.trailer.get('/Root', {}):
                    try:
                        outlines = reader.get_outlines()
                        if outlines:
                            prefix = Path(input_path).stem + " - "
                            for outline in outlines:
                                if isinstance(outline, dict) and '/Title' in outline:
                                    outline['/Title'] = prefix + outline['/Title']
                                writer.add_outline_item(outline['/Title'], writer._pages[-1], parent=None)  # Simplified; full tree merge needs recursion
                            bookmark_count += len(outlines)
                    except Exception as be:
                        print(f"Warning: Failed to merge bookmarks from {input_path}: {be}")
            except Exception as e:
                raise PDFOperationError(f"Failed to process PDF file {input_path}: {str(e)}") from e
    
        # Write with safe method (convert string path to Path object)
        output_path_obj = Path(output_path) if isinstance(output_path, str) else output_path
        self._safe_writer_write(writer, output_path_obj)
    
        details = f"Merged {len(valid_inputs)} PDFs ({merged_pages} total pages)"
        if bookmark_count:
            details += f", {bookmark_count} bookmarks"
    
        return f"Successfully {details} and saved to {output_path}"
    
    @with_error_handling
    def split_pdf(self, input_path: str, output_dir: str, page_ranges: Optional[List[Tuple[int, int]]] = None, **kwargs) -> str:
        """
        Split a PDF into multiple files based on page ranges, or into individual pages if no ranges specified.
        
        Args:
            input_path: Path to the PDF file to split
            output_dir: Directory where split PDFs should be saved
            page_ranges: List of (start, end) tuples for splits (1-indexed), or None to split into individual pages
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message with details
        """
        # Validate input
        self._validate_pdf(input_path)
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        reader = pypdf.PdfReader(input_path)
        num_pages = len(reader.pages)
        
        # If no page ranges specified, split into individual pages
        if page_ranges is None:
            page_ranges = [(i+1, i+1) for i in range(num_pages)]
        
        # Validate ranges: non-overlapping, cover valid pages
        covered_pages = set()
        for start, end in page_ranges:
            if not (1 <= start <= end <= num_pages):
                raise ValueError(f"Invalid page range {start}-{end} (total pages: {num_pages})")
            for p in range(start, end + 1):
                if p in covered_pages:
                    raise ValueError(f"Overlapping page {p} in ranges")
                covered_pages.add(p)
        
        split_count = 0
        for idx, (start, end) in enumerate(page_ranges):
            writer = pypdf.PdfWriter()
            for page_num in range(start-1, end):
                writer.add_page(reader.pages[page_num])
            
            output_path = Path(output_dir) / f"split_{idx+1}_{start}-{end}.pdf"
            self._safe_writer_write(writer, output_path)
            split_count += 1
        
        return f"Successfully split {input_path} into {split_count} files in {output_dir} (covered {len(covered_pages)} pages)"


class PDFExtractMixin(PDFValidationMixin):
    """Mixin class for PDF extraction functionality (extended with image extraction)."""
    
    @with_error_handling
    def extract_pages(self, input_path: str, output_path: str, page_numbers: Union[List[int], Tuple[int, int]], **kwargs) -> str:
        """
        Extract specific pages or a range from a PDF.
        
        Args:
            input_path: Path to the PDF file
            output_path: Path where the extracted PDF should be saved
            page_numbers: List of page numbers (1-indexed) or (start, end) tuple
            **kwargs: Additional parameters (ignored)
            
        Returns:
            Success message
        """
        # Validate input
        self._validate_pdf(input_path)
        
        reader = pypdf.PdfReader(input_path)
        num_pages = len(reader.pages)
        
        # Normalize input to list of pages
        if isinstance(page_numbers, tuple):
            start, end = page_numbers
            if not (1 <= start <= end <= num_pages):
                raise ValueError(f"Invalid range {start}-{end} (total pages: {num_pages})")
            pages_to_extract = list(range(start-1, end))
        else:
            pages_to_extract = [p - 1 for p in page_numbers]
            invalid = [p + 1 for p in pages_to_extract if not (0 <= p < num_pages)]
            if invalid:
                raise ValueError(f"Invalid pages: {invalid} (total pages: {num_pages})")
        
        writer = pypdf.PdfWriter()
        for page_idx in pages_to_extract:
            writer.add_page(reader.pages[page_idx])
        
        self._safe_writer_write(writer, Path(output_path))
        
        extracted_count = len(pages_to_extract)
        return f"Successfully extracted {extracted_count} pages from {input_path} and saved to {output_path}"
    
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
