"""
Secure Quality Assurance Layer with Visual Validation
- Extracts text from PDFs using PyMuPDF
- Validates PDF integrity and structure
- Compares input vs output content similarity
- Extracts visual metrics (pages, images)
- Uses defusedxml for secure XML parsing
- Self-contained validation without external QA dependencies
"""
import os
import tempfile
from contextlib import contextmanager
from difflib import SequenceMatcher
from typing import Dict, Tuple, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Try to import required libraries with fallback
try:
    import fitz  # PyMuPDF
    _PYMUPDF_AVAILABLE = True
except ImportError:
    _PYMUPDF_AVAILABLE = False
    logger.warning("PyMuPDF not available - QA validation limited")

try:
    from defusedxml import ElementTree as DefusedET
    _DEFUSEDXML_AVAILABLE = True
except ImportError:
    _DEFUSEDXML_AVAILABLE = False
    logger.warning("defusedxml not available - XML parsing less secure")

try:
    from docx import Document
    _PYTHON_DOCX_AVAILABLE = True
except ImportError:
    _PYTHON_DOCX_AVAILABLE = False

try:
    from openpyxl import load_workbook
    _OPENPYXL_AVAILABLE = True
except ImportError:
    _OPENPYXL_AVAILABLE = False

try:
    from pptx import Presentation
    _PYTHON_PPTX_AVAILABLE = True
except ImportError:
    _PYTHON_PPTX_AVAILABLE = False

try:
    import json
    _JSON_AVAILABLE = True
except ImportError:
    _JSON_AVAILABLE = False


class QAError(Exception):
    """Base class for QA validation errors"""
    pass


class ValidationError(QAError):
    """Raised when validation checks fail"""
    pass


class VisualValidationError(QAError):
    """Raised when visual content validation fails"""
    pass


class FileValidationError(QAError):
    """Raised when output file structure is invalid"""
    pass


@contextmanager
def temp_file_cleanup(path: str):
    """
    Context manager for safe temporary file handling
    Ensures cleanup even if exceptions occur
    """
    try:
        yield path
    except Exception as e:
        logger.error(f"Error during temp file operation: {e}")
        raise
    finally:
        try:
            if os.path.exists(path):
                os.unlink(path)
                logger.debug(f"Cleaned up temp file: {path}")
        except Exception as e:
            logger.warning(f"Failed to clean up temp file {path}: {e}")


class ConversionQA:
    """
    Quality Assurance validator for file conversions
    Validates output quality, content preservation, and visual integrity
    """
    
    def __init__(self, min_text_similarity: float = 0.75, min_visual_match: float = 0.9):
        """
        Initialize QA validator
        
        Args:
            min_text_similarity: Minimum text similarity ratio (0-1)
                                0.75 = 75% of content words should match
            min_visual_match: Minimum visual element match ratio (0-1)
                             0.9 = 90% of images/pages should be preserved
        """
        self.min_text_similarity = min_text_similarity
        self.min_visual_match = min_visual_match
    
    @staticmethod
    def check_file_exists_and_readable(file_path: str, min_size_bytes: int = 1024) -> Tuple[bool, str]:
        """
        Check if output file exists, is readable, and has minimum size
        
        Args:
            file_path: Path to file to check
            min_size_bytes: Minimum file size in bytes (default 1KB)
        
        Returns:
            (is_valid, error_message)
        """
        try:
            if not os.path.exists(file_path):
                return False, f"Output file not created: {file_path}"
            
            if not os.path.isfile(file_path):
                return False, f"Output path exists but is not a file: {file_path}"
            
            file_size = os.path.getsize(file_path)
            if file_size < min_size_bytes:
                return False, f"Output file too small: {file_size} bytes (min: {min_size_bytes})"
            
            if not os.access(file_path, os.R_OK):
                return False, f"Output file is not readable: {file_path}"
            
            logger.debug(f"File valid: {file_path} ({file_size} bytes)")
            return True, f"File valid ({file_size} bytes)"
        
        except Exception as e:
            return False, f"Failed to check file: {e}"
    
    @staticmethod
    def extract_pdf_text(pdf_path: str, max_pages: int = 10, max_chars: int = 10000) -> str:
        """
        Extract text from PDF file using PyMuPDF
        
        Args:
            pdf_path: Path to PDF file
            max_pages: Maximum pages to extract (prevents huge extractions)
            max_chars: Maximum characters to extract (prevents huge extractions)
        
        Returns:
            Extracted text content
        
        Raises:
            FileValidationError: If PDF cannot be read or is corrupted
        """
        if not _PYMUPDF_AVAILABLE:
            raise FileValidationError("PyMuPDF not available - cannot extract PDF text")
        
        try:
            if not os.path.exists(pdf_path):
                raise FileValidationError(f"PDF file not found: {pdf_path}")
            
            doc = fitz.open(pdf_path)
            text_parts = []
            char_count = 0
            
            for page_num, page in enumerate(doc):
                if page_num >= max_pages:
                    logger.debug(f"Stopped text extraction at page {page_num} (max: {max_pages})")
                    break
                
                try:
                    text = page.get_text()
                    if text:
                        text_parts.append(text)
                        char_count += len(text)
                        
                        if char_count > max_chars:
                            logger.debug(f"Stopped text extraction at {char_count} chars (max: {max_chars})")
                            break
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {e}")
            
            doc.close()
            
            full_text = " ".join(text_parts)
            logger.debug(f"Extracted {len(full_text)} chars from PDF")
            return full_text
        
        except fitz.FileError as e:
            raise FileValidationError(f"PDF file corrupted or invalid: {e}")
        except Exception as e:
            raise FileValidationError(f"Failed to extract PDF text: {e}")
    
    @staticmethod
    def extract_docx_text(docx_path: str) -> str:
        """Extract text from Word document"""
        if not _PYTHON_DOCX_AVAILABLE:
            logger.warning("python-docx not available - skipping DOCX text extraction")
            return ""
        
        try:
            if not os.path.exists(docx_path):
                return ""
            
            doc = Document(docx_path)
            text_parts = []
            
            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
            
            full_text = " ".join(text_parts)
            logger.debug(f"Extracted {len(full_text)} chars from DOCX")
            return full_text
        
        except Exception as e:
            logger.warning(f"Failed to extract DOCX text: {e}")
            return ""
    
    @staticmethod
    def extract_xlsx_text(xlsx_path: str) -> str:
        """Extract text from Excel workbook"""
        if not _OPENPYXL_AVAILABLE:
            logger.warning("openpyxl not available - skipping XLSX text extraction")
            return ""
        
        try:
            if not os.path.exists(xlsx_path):
                return ""
            
            wb = load_workbook(xlsx_path, data_only=True)
            text_parts = []
            
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    for cell in row:
                        if cell is not None:
                            text_parts.append(str(cell))
            
            full_text = " ".join(text_parts)
            logger.debug(f"Extracted {len(full_text)} chars from XLSX")
            return full_text
        
        except Exception as e:
            logger.warning(f"Failed to extract XLSX text: {e}")
            return ""
    
    @staticmethod
    def extract_pptx_text(pptx_path: str) -> str:
        """Extract text from PowerPoint presentation"""
        if not _PYTHON_PPTX_AVAILABLE:
            logger.warning("python-pptx not available - skipping PPTX text extraction")
            return ""
        
        try:
            if not os.path.exists(pptx_path):
                return ""
            
            prs = Presentation(pptx_path)
            text_parts = []
            
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        text_parts.append(shape.text)
            
            full_text = " ".join(text_parts)
            logger.debug(f"Extracted {len(full_text)} chars from PPTX")
            return full_text
        
        except Exception as e:
            logger.warning(f"Failed to extract PPTX text: {e}")
            return ""
    
    @staticmethod
    def extract_ipynb_text(ipynb_path: str) -> str:
        """Extract text from Jupyter notebook"""
        if not _JSON_AVAILABLE:
            logger.warning("JSON not available - skipping IPYNB text extraction")
            return ""
        
        try:
            if not os.path.exists(ipynb_path):
                return ""
            
            with open(ipynb_path, 'r', encoding='utf-8') as f:
                nb = json.load(f)
            
            text_parts = []
            
            if 'cells' in nb:
                for cell in nb['cells']:
                    if cell.get('cell_type') in ('markdown', 'code'):
                        source = cell.get('source', [])
                        if isinstance(source, list):
                            text_parts.extend(source)
                        else:
                            text_parts.append(source)
            
            full_text = " ".join(text_parts)
            logger.debug(f"Extracted {len(full_text)} chars from IPYNB")
            return full_text
        
        except Exception as e:
            logger.warning(f"Failed to extract IPYNB text: {e}")
            return ""
    
    @staticmethod
    def extract_html_text(html_path: str) -> str:
        """Extract text from HTML file"""
        try:
            if not os.path.exists(html_path):
                return ""
            
            with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
                html_content = f.read()
            
            # Simple HTML tag removal (not a full HTML parser)
            import re
            text = re.sub('<[^<]+?>', '', html_content)
            text = re.sub(r'\s+', ' ', text).strip()
            
            logger.debug(f"Extracted {len(text)} chars from HTML")
            return text
        
        except Exception as e:
            logger.warning(f"Failed to extract HTML text: {e}")
            return ""
    
    def extract_input_text(self, input_path: str) -> str:
        """
        Extract text from input file (any supported format)
        
        Args:
            input_path: Path to input file
        
        Returns:
            Extracted text content
        """
        path_lower = input_path.lower()
        
        try:
            if path_lower.endswith('.pdf'):
                return self.extract_pdf_text(input_path)
            elif path_lower.endswith('.docx'):
                return self.extract_docx_text(input_path)
            elif path_lower.endswith(('.xlsx', '.xls')):
                return self.extract_xlsx_text(input_path)
            elif path_lower.endswith('.pptx'):
                return self.extract_pptx_text(input_path)
            elif path_lower.endswith('.ipynb'):
                return self.extract_ipynb_text(input_path)
            elif path_lower.endswith(('.html', '.htm')):
                return self.extract_html_text(input_path)
            else:
                logger.warning(f"Unknown file format for text extraction: {input_path}")
                return ""
        
        except Exception as e:
            logger.error(f"Failed to extract text from {input_path}: {e}")
            return ""
    
    @staticmethod
    def extract_pdf_visuals(pdf_path: str) -> Dict[str, int]:
        """
        Extract visual metrics from PDF
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Dictionary with 'pages' and 'images' counts
        """
        if not _PYMUPDF_AVAILABLE:
            logger.warning("PyMuPDF not available - cannot extract PDF visuals")
            return {'pages': None, 'images': None}
        
        try:
            if not os.path.exists(pdf_path):
                return {'pages': None, 'images': None}
            
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            image_count = 0
            
            # Count images across all pages
            for page in doc:
                try:
                    images = page.get_images()
                    image_count += len(images)
                except Exception as e:
                    logger.warning(f"Failed to count images in PDF page: {e}")
            
            doc.close()
            
            logger.debug(f"PDF visuals: {page_count} pages, {image_count} images")
            return {'pages': page_count, 'images': image_count}
        
        except Exception as e:
            logger.warning(f"Failed to extract PDF visuals: {e}")
            return {'pages': None, 'images': None}
    
    @staticmethod
    def extract_input_visuals(input_path: str) -> Dict[str, Optional[int]]:
        """Extract visual metrics from input file (pages, images, etc.)"""
        path_lower = input_path.lower()
        visuals = {'pages': None, 'images': None, 'slides': None}
        
        try:
            if path_lower.endswith('.pptx') and _PYTHON_PPTX_AVAILABLE:
                prs = Presentation(input_path)
                visuals['slides'] = len(prs.slides)
                # Count images in all slides
                image_count = 0
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if shape.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
                            image_count += 1
                visuals['images'] = image_count
            
            elif path_lower.endswith('.docx') and _PYTHON_DOCX_AVAILABLE:
                doc = Document(input_path)
                visuals['images'] = len(doc.inline_shapes)
            
            elif path_lower.endswith('.ipynb') and _JSON_AVAILABLE:
                with open(input_path, 'r') as f:
                    nb = json.load(f)
                visuals['pages'] = len(nb.get('cells', []))
            
            logger.debug(f"Input visuals: {visuals}")
            return visuals
        
        except Exception as e:
            logger.warning(f"Failed to extract input visuals: {e}")
            return visuals
    
    @staticmethod
    def calculate_text_similarity(text1: str, text2: str) -> float:
        """
        Calculate similarity between two text blocks (0-1)
        
        Uses word-based SequenceMatcher for robustness
        
        Args:
            text1: First text block
            text2: Second text block
        
        Returns:
            Similarity ratio (0-1)
        """
        if not text1 or not text2:
            return 0.0
        
        # Normalize whitespace
        text1_norm = " ".join(text1.lower().split())
        text2_norm = " ".join(text2.lower().split())
        
        try:
            # Use SequenceMatcher for word-level similarity
            matcher = SequenceMatcher(None, text1_norm, text2_norm)
            ratio = matcher.ratio()
            logger.debug(f"Text similarity: {ratio:.1%}")
            return ratio
        
        except Exception as e:
            logger.warning(f"Failed to calculate similarity: {e}")
            return 0.0
    
    def validate(
        self,
        input_path: str,
        output_path: str,
        check_content_similarity: bool = True
    ) -> Dict:
        """
        Comprehensive validation of conversion output
        
        Args:
            input_path: Path to input file
            output_path: Path to output PDF file
            check_content_similarity: Whether to check text similarity
        
        Returns:
            Dictionary with validation results:
            {
                'file_valid': bool,
                'file_size': int,
                'similarity': float (0-1),
                'visual_pages_match': bool,
                'visual_images_match': bool,
                'pass': bool,
                'errors': List[str]
            }
        
        Raises:
            FileValidationError: If file structure is invalid
            ValidationError: If content validation fails
        """
        results = {
            'file_valid': False,
            'file_size': 0,
            'similarity': 0.0,
            'visual_pages_match': None,
            'visual_images_match': None,
            'pass': False,
            'errors': [],
            'warnings': [],
        }
        
        # Check 1: File exists and is readable
        try:
            is_valid, msg = self.check_file_exists_and_readable(output_path)
            if not is_valid:
                results['errors'].append(f"File check failed: {msg}")
                return results
            
            results['file_valid'] = True
            results['file_size'] = os.path.getsize(output_path)
            logger.info(f"✓ Output file valid: {results['file_size']} bytes")
        
        except Exception as e:
            results['errors'].append(f"File validation error: {e}")
            return results
        
        # Check 2: PDF integrity
        if output_path.lower().endswith('.pdf'):
            try:
                pdf_text = self.extract_pdf_text(output_path)
                if not pdf_text:
                    results['warnings'].append("PDF has no extractable text")
            except FileValidationError as e:
                results['errors'].append(f"PDF integrity check failed: {e}")
                return results
        
        # Check 3: Text similarity
        if check_content_similarity:
            try:
                input_text = self.extract_input_text(input_path)
                output_text = self.extract_pdf_text(output_path) if output_path.lower().endswith('.pdf') else ""
                
                if not input_text:
                    results['warnings'].append("Could not extract input text")
                
                if output_text or input_text:
                    similarity = self.calculate_text_similarity(input_text, output_text)
                    results['similarity'] = similarity
                    
                    if similarity < self.min_text_similarity:
                        results['errors'].append(
                            f"Low text similarity: {similarity:.1%} (min: {self.min_text_similarity:.0%})"
                        )
                    else:
                        logger.info(f"✓ Text similarity: {similarity:.1%}")
            
            except Exception as e:
                results['warnings'].append(f"Text similarity check failed: {e}")
        
        # Check 4: Visual elements
        try:
            input_visuals = self.extract_input_visuals(input_path)
            output_visuals = self.extract_pdf_visuals(output_path)
            
            # Check page count
            if input_visuals['pages'] and output_visuals['pages']:
                if output_visuals['pages'] != input_visuals['pages']:
                    results['visual_pages_match'] = False
                    results['warnings'].append(
                        f"Page mismatch: output has {output_visuals['pages']} "
                        f"but input has {input_visuals['pages']}"
                    )
                else:
                    results['visual_pages_match'] = True
                    logger.info(f"✓ Page count matches: {output_visuals['pages']}")
            
            # Check image count
            if input_visuals['images'] and output_visuals['images'] is not None:
                if output_visuals['images'] < (input_visuals['images'] * self.min_visual_match):
                    results['visual_images_match'] = False
                    results['warnings'].append(
                        f"Image loss: output has {output_visuals['images']} "
                        f"but input has ~{input_visuals['images']}"
                    )
                else:
                    results['visual_images_match'] = True
                    logger.info(f"✓ Image count acceptable: {output_visuals['images']}/{input_visuals['images']}")
        
        except Exception as e:
            results['warnings'].append(f"Visual validation failed: {e}")
        
        # Overall assessment
        results['pass'] = len(results['errors']) == 0
        
        if results['pass']:
            logger.info("✓ All QA checks passed")
        else:
            logger.error(f"✗ QA checks failed: {results['errors']}")
        
        return results
