import pypdf
import io
import os
import base64
from pathlib import Path
from enum import Enum
from typing import List, Dict, Optional, Callable, Tuple
from .pdf_base import with_error_handling
from .pdf_validation import PDFValidationMixin
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import Color
from PIL import Image

# --- New Enum for Type-Safe Positions ---

class SignaturePosition(str, Enum):
    """Defines type-safe positions for overlays."""
    BOTTOM_RIGHT = "bottom-right"
    BOTTOM_LEFT = "bottom-left"
    TOP_RIGHT = "top-right"
    TOP_LEFT = "top-left"


class PDFSecurityMixin(PDFValidationMixin):
    """
    Refactored mixin for high-performance, secure PDF functionality.
    
    Changes:
    - Centralized overlay logic in `_apply_overlay_factory`.
    - Optimized `watermark_pdf` with overlay caching.
    - Renamed `sign_pdf` to `add_visual_signature_stamp` for clarity.
    - Consolidated image/drawn signature methods into `add_image_signature`.
    - Made all signature/stamp methods page-specific via `page_number`.
    - Removed insecure password derivation in `protect_pdf`.
    - Made kwargs explicit and added `SignaturePosition` enum.
    """

    # --- New Internal Helper Methods ---

    def _calculate_xy(
        self,
        position: SignaturePosition,
        page_width: float,
        page_height: float,
        obj_width: float,
        obj_height: float,
        margin: float,
    ) -> Tuple[float, float]:
        """Calculates the (x, y) coordinates for an object based on position."""
        if position == SignaturePosition.BOTTOM_LEFT:
            return margin, margin
        if position == SignaturePosition.TOP_LEFT:
            return margin, page_height - obj_height - margin
        if position == SignaturePosition.TOP_RIGHT:
            return page_width - obj_width - margin, page_height - obj_height - margin
        # Default to BOTTOM_RIGHT
        return page_width - obj_width - margin, margin

    def _create_canvas_overlay(
        self,
        page_width: float,
        page_height: float,
        draw_callback: Callable[[canvas.Canvas, float, float], None],
    ) -> io.BytesIO:
        """
        Creates a new PDF overlay in memory and executes a draw callback.
        
        Args:
            page_width: The width of the overlay canvas.
            page_height: The height of the overlay canvas.
            draw_callback: A function(canvas, width, height) that performs
                           reportlab draw operations.
        
        Returns:
            io.BytesIO: A byte buffer containing the new 1-page PDF overlay.
        """
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=(page_width, page_height))
        draw_callback(can, page_width, page_height)
        can.save()
        packet.seek(0)
        return packet

    def _apply_overlay_factory(
        self,
        input_path: str,
        output_path: str,
        overlay_factory: Callable[[pypdf.PageObject, int, int], Optional[pypdf.PageObject]],
    ) -> None:
        """
        Generic helper to read, apply a factory-generated overlay, and write a PDF.

        This function abstracts the entire read/loop/merge/write pattern.

        Args:
            input_path: Source PDF path.
            output_path: Target PDF path.
            overlay_factory: A function(page, page_num, total_pages) 
                             that returns a pypdf.PageObject (the overlay) or None.
        """
        self._validate_pdf(input_path)
        reader = pypdf.PdfReader(input_path)
        writer = pypdf.PdfWriter()
        total_pages = len(reader.pages)

        for i, page in enumerate(reader.pages):
            page_num = i + 1  # 1-indexed
            
            # The factory generates the overlay, allowing for
            # page-specific logic (e.g., page numbers) or
            # caching (e.g., watermarks).
            overlay_page = overlay_factory(page, page_num, total_pages)
            
            if overlay_page:
                page.merge_page(overlay_page)
                
            writer.add_page(page)
        
        self._safe_writer_write(writer, Path(output_path))

    # --- Refactored Public Methods ---

    @with_error_handling
    def protect_pdf(self, input_path: str, output_path: str, user_password: Optional[str] = None, owner_password: Optional[str] = None) -> str:
        """
        Add password protection to a PDF using AES-256 encryption.

        Args:
            input_path: Path to the PDF file to protect.
            output_path: Path where the protected PDF should be saved.
            user_password: Password for opening the PDF.
            owner_password: Password for changing permissions. If None,
                            `user_password` will be used as owner password.
                            
        Returns:
            Success message.
        """
        self._validate_pdf(input_path)
        reader = pypdf.PdfReader(input_path)
        writer = pypdf.PdfWriter()

        # Clone all pages
        writer.clone_document_from_reader(reader)
        
        protection_added = False
        if user_password or owner_password:
            # Removed insecure logic: `owner_password = user_password + "_owner"`
            # pypdf's default (owner_password=None) securely uses the
            # user_password as the owner password.
            writer.encrypt(
                user_password=user_password or "", # Use "" if None
                owner_password=owner_password,      # Pass None if None
                algorithm="AES-256-R5"              # Use strong encryption
            )
            protection_added = True
        
        self._safe_writer_write(writer, Path(output_path))
        
        if protection_added:
            return f"Successfully protected {input_path} with AES-256 and saved to {output_path}"
        else:
            return f"No passwords provided; copied {input_path} to {output_path}"

    @with_error_handling
    def unlock_pdf(self, input_path: str, output_path: str, password: str = "") -> str:
        """
        Remove password protection from a PDF.

        Args:
            input_path: Path to the protected PDF file.
            output_path: Path where the unlocked PDF should be saved.
            password: Password to unlock the PDF.
            
        Returns:
            Success message.
        """
        self._validate_file(input_path)  # Don't validate as PDF yet
        
        reader = pypdf.PdfReader(input_path)
        
        was_encrypted = reader.is_encrypted
        if was_encrypted:
            if not reader.decrypt(password):
                # Try with empty password if one wasn't provided,
                # otherwise fail with a specific error.
                if password:
                    raise ValueError("Invalid password provided for encrypted PDF.")
                else:
                    raise ValueError("PDF is encrypted and requires a password to unlock.")

        writer = pypdf.PdfWriter()
        writer.clone_document_from_reader(reader)
        
        self._safe_writer_write(writer, Path(output_path))
        
        status = "unlocked" if was_encrypted else "copied (was not encrypted)"
        return f"Successfully {status} {input_path} and saved to {output_path}"

    @with_error_handling
    def add_visual_signature_stamp(
        self,
        input_path: str,
        output_path: str,
        page_number: int,
        x: float,
        y: float,
        text_lines: List[str],
        font_name: str = "Helvetica-Bold",
        font_size: int = 10,
    ) -> str:
        """
        Adds a visual-only signature stamp to a specific page.
        This does NOT apply a cryptographic digital signature.

        Args:
            input_path: Path to the PDF file.
            output_path: Path where the stamped PDF should be saved.
            page_number: The 1-indexed page number to add the stamp to.
            x: X coordinate for stamp placement (from bottom-left).
            y: Y coordinate for stamp placement (from bottom-left).
            text_lines: A list of strings to write.
            font_name: Name of the font to use.
            font_size: Font size.
            
        Returns:
            Success message.
        """
        from datetime import datetime
        
        stamp_overlay: Optional[pypdf.PageObject] = None

        def factory(page: pypdf.PageObject, page_num: int, total_pages: int) -> Optional[pypdf.PageObject]:
            nonlocal stamp_overlay
            if page_num != page_number:
                return None
            
            # Create overlay only once
            if stamp_overlay is None:
                width = float(page.mediabox.width)
                height = float(page.mediabox.height)

                def draw(can: canvas.Canvas, w: float, h: float):
                    can.setFont(font_name, font_size)
                    can.setFillColorRGB(0, 0, 0)
                    # Draw lines from bottom up
                    for i, line in enumerate(text_lines):
                        can.drawString(x, y + (i * (font_size * 1.2)), line)
                    
                packet = self._create_canvas_overlay(width, height, draw)
                stamp_overlay = pypdf.PdfReader(packet).pages[0]
                
            return stamp_overlay

        self._apply_overlay_factory(input_path, output_path, factory)
        
        return f"Successfully added visual stamp to page {page_number} of {input_path} and saved to {output_path}"

    @with_error_handling
    def watermark_pdf(
        self,
        input_path: str,
        output_path: str,
        watermark_text: str,
        opacity: float = 0.2,
        font_size: Optional[int] = None,
        font_name: str = "Helvetica-Bold",
    ) -> str:
        """
        Add a diagonal, centered watermark to all pages of a PDF.
        This method is highly optimized and caches overlays per page size.

        Args:
            input_path: Path to the PDF file.
            output_path: Path where the watermarked PDF should be saved.
            watermark_text: Text to use as watermark.
            opacity: Watermark opacity (0.0 to 1.0).
            font_size: Font size. If None, auto-calculated.
            font_name: Name of the font to use.
            
        Returns:
            Success message.
        """
        import html
        
        # Sanitize watermark text to prevent injection and limit length
        watermark_text = html.escape(str(watermark_text).strip())[:200]
        
        # Validate opacity is within range
        opacity = max(0.0, min(1.0, float(opacity)))
        
        # --- Caching Optimization ---
        # Cache overlays based on page size. For a 1000-page doc
        # of the same size, this creates 1 overlay, not 1000.
        overlay_cache: Dict[Tuple[float, float], pypdf.PageObject] = {}

        def factory(page: pypdf.PageObject, page_num: int, total_pages: int) -> pypdf.PageObject:
            width = float(page.mediabox.width)
            height = float(page.mediabox.height)
            cache_key = (width, height)
            
            if cache_key not in overlay_cache:
                # Calculate font size if not provided
                size = font_size or int(min(width, height) / 10)
                
                def draw(can: canvas.Canvas, w: float, h: float):
                    can.saveState()
                    can.translate(w / 2, h / 2)  # Center
                    can.rotate(45)  # Diagonal
                    can.setFont(font_name, size)
                    can.setFillAlpha(opacity)
                    can.setFillColorRGB(0.5, 0.5, 0.5)  # Gray
                    can.drawCentredString(0, 0, watermark_text)
                    can.restoreState()
                    
                packet = self._create_canvas_overlay(width, height, draw)
                overlay_cache[cache_key] = pypdf.PdfReader(packet).pages[0]
            
            return overlay_cache[cache_key]

        self._apply_overlay_factory(input_path, output_path, factory)
        
        return f"Successfully added watermark '{watermark_text}' to {input_path} and saved to {output_path}"

    @with_error_handling
    def add_page_numbers(
        self,
        input_path: str,
        output_path: str,
        format_string: str = "Page {page_num} of {total_pages}",
        font_name: str = "Helvetica",
        font_size: int = 12,
        margin_bottom: float = 30.0,
    ) -> str:
        """
        Add page numbers to all pages of a PDF.

        Args:
            input_path: Path to the PDF file.
            output_path: Path where the numbered PDF should be saved.
            format_string: A format string for the page number text.
            font_name: Name of the font to use.
            font_size: Font size.
            margin_bottom: Distance from the bottom edge.
            
        Returns:
            Success message.
        """
        # No caching here, as each page number overlay is unique.
        
        def factory(page: pypdf.PageObject, page_num: int, total_pages: int) -> pypdf.PageObject:
            width = float(page.mediabox.width)
            height = float(page.mediabox.height)
            
            page_text = format_string.format(page_num=page_num, total_pages=total_pages)

            def draw(can: canvas.Canvas, w: float, h: float):
                can.setFont(font_name, font_size)
                can.setFillColorRGB(0, 0, 0)
                text_width = can.stringWidth(page_text, font_name, font_size)
                can.drawString((w - text_width) / 2, margin_bottom, page_text)  # Bottom center
                
            packet = self._create_canvas_overlay(width, height, draw)
            return pypdf.PdfReader(packet).pages[0]

        self._apply_overlay_factory(input_path, output_path, factory)
        
        return f"Successfully added page numbers to {input_path} and saved to {output_path}"

    @with_error_handling
    def add_image_signature(
        self,
        input_path: str,
        output_path: str,
        *,
        image_data: Optional[bytes] = None,
        image_path: Optional[str] = None,
        base64_data: Optional[str] = None,
        page_number: int = 1,
        position: SignaturePosition = SignaturePosition.BOTTOM_RIGHT,
        scale: float = 0.2,
        margin: float = 10.0,
    ) -> str:
        """
        Adds an image (from bytes, path, or base64) to a specific page.
        This consolidates `add_drawn_signature` and `add_image_signature`.

        Args:
            input_path: Path to the PDF file.
            output_path: Path where the signed PDF should be saved.
            image_data: Raw bytes of the signature image.
            image_path: Path to the signature image file.
            base64_data: Base64-encoded signature image data URI.
            page_number: The 1-indexed page to add the signature to.
            position: Position for signature.
            scale: Fractional width of the page the signature should take (e.g., 0.2 for 20%).
            margin: Margin from the page edges.
            
        Returns:
            Success message.
        """
        if not any([image_data, image_path, base64_data]):
            raise ValueError("Must provide one of image_data, image_path, or base64_data")
        
        img_bytes: bytes
        if image_data:
            img_bytes = image_data
        elif image_path:
            self._validate_file(image_path)
            with open(image_path, "rb") as f:
                img_bytes = f.read()
        elif base64_data:
            if not base64_data.startswith('data:image'):
                    raise ValueError("Invalid base64 data format. Expected 'data:image/...'")
            header, encoded = base64_data.split(',', 1)
            img_bytes = base64.b64decode(encoded)
        
        # --- Caching ---
        # The overlay only needs to be created once.
        sig_overlay: Optional[pypdf.PageObject] = None
        
        def factory(page: pypdf.PageObject, page_num: int, total_pages: int) -> Optional[pypdf.PageObject]:
            nonlocal sig_overlay
            if page_num != page_number:
                return None
            
            if sig_overlay is None:
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)

                try:
                    img_pil = Image.open(io.BytesIO(img_bytes))
                    img_width, img_height = img_pil.size
                    if img_width == 0: raise ValueError("Image width is zero.")
                except Exception as e:
                    raise ValueError(f"Could not read image data: {e}") from e

                sig_width = page_width * scale
                sig_height = sig_width * (img_height / img_width)
                
                x, y = self._calculate_xy(position, page_width, page_height, sig_width, sig_height, margin)

                def draw(can: canvas.Canvas, w: float, h: float):
                    # Use ImageReader on the raw bytes, not the PIL object
                    img_reader = ImageReader(io.BytesIO(img_bytes))
                    # Add mask='auto' to handle transparency in PNGs
                    can.drawImage(img_reader, x, y, width=sig_width, height=sig_height, mask='auto')

                packet = self._create_canvas_overlay(page_width, page_height, draw)
                sig_overlay = pypdf.PdfReader(packet).pages[0]

            return sig_overlay

        self._apply_overlay_factory(input_path, output_path, factory)
        
        return f"Successfully added image signature to page {page_number} of {input_path} and saved to {output_path}"

    @with_error_handling
    def add_text_signature(
        self,
        input_path: str,
        output_path: str,
        signature_text: str,
        page_number: int = 1,
        position: SignaturePosition = SignaturePosition.BOTTOM_RIGHT,
        font_name: str = "Courier-Bold", # A more "signature-like" font
        font_size: int = 16,
        margin: float = 20.0,
    ) -> str:
        """
        Add a text signature to a specific page of a PDF.

        Args:
            input_path: Path to the PDF file.
            output_path: Path where the signed PDF should be saved.
            signature_text: Text to use as signature.
            page_number: The 1-indexed page to add the signature to.
            position: Position for signature.
            font_name: Name of the font to use.
            font_size: Font size.
            margin: Margin from the page edges.
            
        Returns:
            Success message.
        """
        # The overlay only needs to be created once.
        text_overlay: Optional[pypdf.PageObject] = None

        def factory(page: pypdf.PageObject, page_num: int, total_pages: int) -> Optional[pypdf.PageObject]:
            nonlocal text_overlay
            if page_num != page_number:
                return None
            
            if text_overlay is None:
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)

                def draw(can: canvas.Canvas, w: float, h: float):
                    can.setFont(font_name, font_size)
                    can.setFillColorRGB(0, 0, 0)
                    
                    # Calculate text width to be more precise
                    text_width = can.stringWidth(signature_text, font_name, font_size)
                    text_height = font_size
                    
                    x, y = self._calculate_xy(position, w, h, text_width, text_height, margin)
                    # Adjust y slightly as drawString draws from the baseline
                    y_adjusted = y + (text_height * 0.2)
                    
                    can.drawString(x, y_adjusted, signature_text)
                    
                packet = self._create_canvas_overlay(page_width, page_height, draw)
                text_overlay = pypdf.PdfReader(packet).pages[0]

            return text_overlay

        self._apply_overlay_factory(input_path, output_path, factory)
        
        return f"Successfully added text signature to page {page_number} of {input_path} and saved to {output_path}"