import difflib
import pypdf
import concurrent.futures
from typing import List, Optional, Tuple, Iterable
from dataclasses import dataclass, field
from .pdf_base import with_error_handling  # Assuming this exists
from .pdf_validation import PDFValidationMixin # Assuming this exists

# --- Optional Imports for Visual Mode ---
try:
    import pdf2image
    from PIL import Image
    import numpy as np
    from skimage.metrics import structural_similarity as ssim  # pyright: ignore[reportMissingImports]
    _VISUAL_MODE_ENABLED = True
except ImportError:
    _VISUAL_MODE_ENABLED = False
    # Define dummy types for type hints if imports fail
    class Image:
        class Image:
            pass  # Dummy class for type hints
    class PdfReadError(Exception): pass

# --- Structured Return Type ---

@dataclass
class ComparisonResult:
    """Structured result for a PDF comparison operation."""
    are_identical: bool
    mode: str
    diff_report: str = ""
    pages_with_diffs: List[int] = field(default_factory=list)
    error_message: Optional[str] = None

# --- Refactored Mixin ---

class PDFCompareMixin(PDFValidationMixin):
    """
    Advanced mixin for comparing PDF documents using text or visual analysis.
    
    Visual mode requires `pdf2image` and `scikit-image`.
    It also requires Google's Poppler utility to be installed on the system.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Assuming extract_text is part of the base class
        if not hasattr(self, 'extract_text'):
            raise TypeError(
                "PDFCompareMixin requires 'extract_text(path)' method "
                "in its base class."
            )

    @with_error_handling
    def compare_pdfs(
        self,
        pdf1_path: str,
        pdf2_path: str,
        mode: str = 'text',
        case_insensitive: bool = False,
        ignore_whitespace: bool = False,
        ssim_threshold: float = 0.995,
        max_workers: Optional[int] = None
    ) -> ComparisonResult:
        """
        Compare two PDFs using the specified mode.

        Args:
            pdf1_path: Path to the first PDF file.
            pdf2_path: Path to the second PDF file.
            mode: 'text' or 'visual'. 'visual' is more accurate but slower 
                  and has external dependencies (Poppler, pdf2image, skimage).
            case_insensitive: (text mode only) Ignore case during comparison.
            ignore_whitespace: (text mode only) Ignore all whitespace changes.
            ssim_threshold: (visual mode only) Structural Similarity Index (SSIM)
                            threshold (0.0 to 1.0). 1.0 is a perfect match.
                            0.995 is a good default to allow for minor rendering
                            artifacts.
            max_workers: Number of threads for concurrent processing. 
                         Defaults to system's CPU count.

        Returns:
            A ComparisonResult object.
        """
        try:
            # 1. Validation (from inherited mixin)
            self._validate_pdf(pdf1_path)
            self._validate_pdf(pdf2_path)

            if mode == 'text':
                return self._compare_text(
                    pdf1_path, pdf2_path, 
                    case_insensitive, ignore_whitespace, max_workers
                )
            elif mode == 'visual':
                if not _VISUAL_MODE_ENABLED:
                    return ComparisonResult(
                        are_identical=False,
                        mode=mode,
                        error_message="Visual mode dependencies not installed. "
                                      "Please run: pip install pdf2image scikit-image"
                    )
                return self._compare_visual(
                    pdf1_path, pdf2_path, ssim_threshold, max_workers
                )
            else:
                raise ValueError(f"Unknown comparison mode: '{mode}'. "
                                 "Supported modes are 'text' and 'visual'.")

        except FileNotFoundError as e:
            return ComparisonResult(False, mode, error_message=f"File not found: {e}")
        except pypdf.errors.PdfReadError as e:
            return ComparisonResult(False, mode, error_message=f"Error reading PDF: {e}")
        except Exception as e:
            # Catch-all for other unexpected errors
            return ComparisonResult(False, mode, error_message=f"An unexpected error occurred: {e}")

    def _get_normalized_lines(
        self, 
        text: str, 
        case_insensitive: bool, 
        ignore_whitespace: bool
    ) -> List[str]:
        """Helper to normalize text for comparison."""
        if case_insensitive:
            text = text.lower()
        
        lines = text.splitlines(keepends=True)
        
        if ignore_whitespace:
            return [line.strip() + '\n' for line in lines if line.strip()]
        
        return lines

    def _compare_text(
        self, 
        pdf1_path: str, 
        pdf2_path: str, 
        case_insensitive: bool, 
        ignore_whitespace: bool,
        max_workers: Optional[int]
    ) -> ComparisonResult:
        """Perform a concurrent text-based comparison."""
        
        text1, text2 = "", ""
        
        # Concurrently extract text from both files
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            future_to_pdf = {
                executor.submit(self.extract_text, pdf_path): pdf_path
                for pdf_path in [pdf1_path, pdf2_path]
            }
            results = {}
            for future in concurrent.futures.as_completed(future_to_pdf):
                path = future_to_pdf[future]
                results[path] = future.result()
        
        text1 = results[pdf1_path]
        text2 = results[pdf2_path]

        # Normalize text based on options
        lines1 = self._get_normalized_lines(text1, case_insensitive, ignore_whitespace)
        lines2 = self._get_normalized_lines(text2, case_insensitive, ignore_whitespace)

        diff = list(difflib.unified_diff(
            lines1,
            lines2,
            fromfile=pdf1_path,
            tofile=pdf2_path
        ))

        if diff:
            return ComparisonResult(
                are_identical=False,
                mode='text',
                diff_report="Differences found:\n" + "".join(diff)
            )
        else:
            return ComparisonResult(
                are_identical=True,
                mode='text',
                diff_report="No text differences found."
            )

    def _compare_visual(
        self, 
        pdf1_path: str, 
        pdf2_path: str, 
        threshold: float,
        max_workers: Optional[int]
    ) -> ComparisonResult:
        """Perform a concurrent, page-by-page visual comparison."""
        
        images1, images2 = [], []

        try:
            # Concurrently render *all* pages from *both* files
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                future_to_pdf = {
                    executor.submit(pdf2image.convert_from_path, path, use_threads=True): path
                    for path in [pdf1_path, pdf2_path]
                }
                results = {}
                for future in concurrent.futures.as_completed(future_to_pdf):
                    path = future_to_pdf[future]
                    results[path] = future.result()
            
            images1 = results[pdf1_path]
            images2 = results[pdf2_path]

        except pdf2image.exceptions.PDFInfoNotInstalledError:
            return ComparisonResult(
                are_identical=False,
                mode='visual',
                error_message="Visual comparison failed: Poppler not found. "
                              "Please install Poppler and ensure it's in your system's PATH."
            )

        if len(images1) != len(images2):
            return ComparisonResult(
                are_identical=False,
                mode='visual',
                diff_report=f"Page count differs. "
                            f"{pdf1_path} has {len(images1)} pages, "
                            f"{pdf2_path} has {len(images2)} pages."
            )
        
        pages_with_diffs = []
        page_count = len(images1)
        
        # Use a generator to zip pages with their page number (1-indexed)
        page_tuples = (
            (images1[i], images2[i], i + 1, threshold) for i in range(page_count)
        )

        # Concurrently compare all page pairs
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # map(func, *iterables)
            results = executor.map(self._compare_image_pair, page_tuples)
            
            for page_num, are_identical in results:
                if not are_identical:
                    pages_with_diffs.append(page_num)

        if pages_with_diffs:
            return ComparisonResult(
                are_identical=False,
                mode='visual',
                diff_report=f"Visual differences found on pages: "
                            f"{', '.join(map(str, pages_with_diffs))}",
                pages_with_diffs=sorted(pages_with_diffs)
            )
        else:
            return ComparisonResult(
                are_identical=True,
                mode='visual',
                diff_report=f"No visual differences found across {page_count} pages."
            )

    @staticmethod
    def _compare_image_pair(
        page_tuple: Tuple['Image', 'Image', int, float]
    ) -> Tuple[int, bool]:
        """
        Helper function to compare two PIL Images.
        Designed to be run in a separate thread.
        
        Returns: (page_number, are_identical)
        """
        img1, img2, page_num, threshold = page_tuple
        
        try:
            # 1. Check dimensions
            if img1.size != img2.size:
                return (page_num, False)

            # 2. Convert to grayscale numpy arrays for SSIM
            # L mode = 8-bit pixels, black and white
            gray1 = np.array(img1.convert('L'))
            gray2 = np.array(img2.convert('L'))

            # 3. Calculate Structural Similarity
            # data_range is max-min of pixel values (255 - 0)
            (score, _) = ssim(gray1, gray2, full=True, data_range=255)
            
            return (page_num, score >= threshold)

        except Exception:
            # Catch errors during image processing on a specific page
            return (page_num, False)