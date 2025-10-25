"""
Image Processing Module
Handles various image manipulation operations
"""

import logging
import asyncio
from pathlib import Path
from typing import Tuple, Union, TypeAlias, Callable, Generator
from io import BytesIO

# Pillow is the best-in-class for general image manipulation
# For high-performance, see "Deep Reasoning" section for Pillow-SIMD/pyvips
from PIL import Image, ImageCms

# --- Define type aliases for clarity ---
StrOrPath: TypeAlias = Union[str, Path]

# --- Assumed base classes (from original code) ---
# These must exist in your project for the mixin to work.
from .pdf_base import with_error_handling, PDFOperationError, PDFValidationError
from .pdf_validation import PDFValidationMixin

logger = logging.getLogger(__name__)

# --- (RECOMMENDATION) ---
# You should define image-specific exceptions to decouple modules.
# class ImageValidationError(PDFValidationError):
#     """Raised for invalid image inputs or parameters."""
#     pass
# class ImageOperationError(PDFOperationError):
#     """Raised when an image operation fails."""
#     pass
# For this refactor, I will continue to use the provided PDF... exceptions.
# ---

class ImageProcessingMixin(PDFValidationMixin):
    """
    Mixin class for high-performance, flexible image processing.
    
    This mixin uses Pillow and is designed to be:
    1.  **Robust:** Handles color modes (CMYK, RGBA, Palette) correctly.
    2.  **Flexible:** Uses **save_options to pass any Pillow `save()` argument.
    3.  **Chainable:** Returns Path objects instead of success strings.
    """

    # --- Private Helper Methods ---

    def _prepare_output_path(self, output_path: StrOrPath) -> Path:
        """
        Validates output path, creates parent dirs, and returns a Path object.
        """
        output_path_obj = Path(output_path).resolve()
        
        # Validation for output format
        if not output_path_obj.suffix:
            raise PDFValidationError(
                "Output path must include a file extension (e.g., .png, .jpg)"
            )
            
        # Create output directory if needed
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        return output_path_obj

    def _handle_mode_conversion(
        self, 
        img: Image.Image, 
        output_path: Path
    ) -> Image.Image:
        """
        Prepares an image's mode for saving to a specific format.
        
        - Converts CMYK to RGB (as PNG/JPEG often don't support CMYK).
        - Converts P (Palette) with transparency to RGBA for PNG.
        - Converts RGBA to RGB for JPEG (which doesn't support alpha).
        """
        output_suffix = output_path.suffix.lower()
        img_mode = img.mode
        
        # 1. Handle CMYK (common from print)
        if img_mode == "CMYK":
            if self.progress_callback:
                self.progress_callback("Converting CMYK to RGB", -1) # Indeterminate
            # Attempt to use embedded ICC profile for accurate conversion
            icc = img.info.get('icc_profile')
            if icc:
                try:
                    srgb_profile = ImageCms.createProfile("sRGB")
                    in_profile = ImageCms.ImageCmsProfile(BytesIO(icc))
                    xform = ImageCms.buildTransform(in_profile, srgb_profile, "CMYK", "RGB")
                    img = ImageCms.applyTransform(img, xform)
                except Exception:
                    # Fallback to standard (less accurate) conversion
                    img = img.convert("RGB")
            else:
                img = img.convert("RGB")
            img_mode = img.mode # Update mode after conversion
            
        # 2. Handle JPEG output (no transparency)
        if output_suffix in [".jpg", ".jpeg"]:
            if img_mode in ["RGBA", "LA"]:
                if self.progress_callback:
                    self.progress_callback("Converting RGBA to RGB for JPEG", -1)
                # Create a new image with a white background
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, (0, 0), img.getchannel("A"))
                img = background
            elif img_mode != "RGB":
                img = img.convert("RGB")
        
        # 3. Handle P (Palette) with transparency for PNG
        if output_suffix == ".png" and img_mode == "P" and "transparency" in img.info:
             if self.progress_callback:
                self.progress_callback("Converting Palette to RGBA", -1)
             img = img.convert("RGBA")

        return img

    # --- Public API Methods ---
    
    @with_error_handling
    def compress_image(
        self, 
        image_path: StrOrPath, 
        output_path: StrOrPath, 
        **save_options
    ) -> Path:
        """
        Save an image with specific compression options.
        
        This is a flexible wrapper around Pillow's save() method.

        Args:
            image_path: Path to the image file to compress.
            output_path: Path where the compressed image should be saved.
            **save_options: Format-specific save options.
                - For JPEG/WEBP: quality=80 (default in Pillow is 75)
                - For PNG: compress_level=6 (0-9, default 6)
                - Common: optimize=True
        
        Example:
            compress_image(..., quality=75, optimize=True) # For JPEG
            compress_image(..., compress_level=9) # For PNG

        Returns:
            Path object to the compressed image.
        """
        # Set default JPEG quality if not provided
        if Path(output_path).suffix.lower() in [".jpg", ".jpeg"]:
            save_options.setdefault("quality", 80)
            
        save_options.setdefault("optimize", True)

        output_path_obj = self._prepare_output_path(output_path)
        
        if self.progress_callback:
            self.progress_callback("Opening image file", 25)
            
        with Image.open(str(self._validate_file(str(image_path)))) as img:
            
            img_to_save = self._handle_mode_conversion(img, output_path_obj)

            if self.progress_callback:
                self.progress_callback("Compressing and saving image", 60)
            
            img_to_save.save(output_path_obj, **save_options)

        if self.progress_callback:
            self.progress_callback("Image compression completed", 100)
        
        logger.info(f"Successfully saved image to {output_path_obj} (options: {save_options})")
        return output_path_obj

    @with_error_handling
    def resize_image(
        self, 
        image_path: StrOrPath, 
        output_path: StrOrPath, 
        width: int, 
        height: int, 
        **save_options
    ) -> Path:
        """
        Resize an image to specified dimensions using high-quality resampling.

        Args:
            image_path: Path to the image file to resize.
            output_path: Path where the resized image should be saved.
            width: Target width in pixels.
            height: Target height in pixels.
            **save_options: Optional save options (e.g., quality=80).

        Returns:
            Path object to the resized image.
        """
        if width <= 0 or height <= 0:
            raise PDFValidationError("Width and height must be positive integers")
            
        output_path_obj = self._prepare_output_path(output_path)

        if self.progress_callback:
            self.progress_callback("Opening image file", 25)

        with Image.open(str(self._validate_file(str(image_path)))) as img:
            
            if self.progress_callback:
                self.progress_callback(f"Resizing to {width}x{height}", 60)
            
            # Use high-quality downsampling filter
            resample_filter = Image.Resampling.LANCZOS
            if width > img.width or height > img.height:
                 # Use high-quality upsampling filter
                resample_filter = Image.Resampling.BICUBIC

            img_resized = img.resize((width, height), resample_filter)
            
            img_to_save = self._handle_mode_conversion(img_resized, output_path_obj)
            
            if self.progress_callback:
                self.progress_callback("Saving resized image", 80)
                
            img_to_save.save(output_path_obj, **save_options)

        if self.progress_callback:
            self.progress_callback("Image resize completed", 100)
            
        logger.info(f"Successfully resized image to {output_path_obj} ({width}x{height})")
        return output_path_obj

    @with_error_handling
    def crop_image(
        self, 
        image_path: StrOrPath, 
        output_path: StrOrPath, 
        box: Tuple[int, int, int, int], 
        **save_options
    ) -> Path:
        """
        Crop an image to a specified box area.

        Args:
            image_path: Path to the image file to crop.
            output_path: Path where the cropped image should be saved.
            box: Tuple of (left, top, right, bottom) coordinates.
            **save_options: Optional save options (e.g., quality=80).

        Returns:
            Path object to the cropped image.
        """
        if not isinstance(box, (tuple, list)) or len(box) != 4:
            raise PDFValidationError("Box must be a tuple/list of 4 integers")
        if not all(isinstance(x, int) for x in box):
            raise PDFValidationError("Box coordinates must be integers")
        
        left, top, right, bottom = box
        if left >= right or top >= bottom:
            raise PDFValidationError("Invalid box: left < right and top < bottom required")
            
        output_path_obj = self._prepare_output_path(output_path)
        
        if self.progress_callback:
            self.progress_callback("Opening image file", 25)
            
        with Image.open(str(self._validate_file(str(image_path)))) as img:
            
            # Crucial validation: check crop box against image dimensions
            if right > img.width or bottom > img.height:
                raise PDFValidationError(
                    f"Box coordinates {box} exceed image dimensions {img.size}"
                )
                
            if self.progress_callback:
                self.progress_callback(f"Cropping image", 60)
                
            img_cropped = img.crop(box)
            img_to_save = self._handle_mode_conversion(img_cropped, output_path_obj)

            if self.progress_callback:
                self.progress_callback("Saving cropped image", 80)
                
            img_to_save.save(output_path_obj, **save_options)
            
        if self.progress_callback:
            self.progress_callback("Image crop completed", 100)
            
        logger.info(f"Successfully cropped image to {output_path_obj} ({box})")
        return output_path_obj

    @with_error_handling
    def convert_image_format(
        self, 
        image_path: StrOrPath, 
        output_path: StrOrPath, 
        **save_options
    ) -> Path:
        """
        Convert an image to a different format.

        Args:
            image_path: Path to the source image file.
            output_path: Path to save the converted image (format by extension).
            **save_options: Optional save options (e.g., quality=80).

        Returns:
            Path object to the converted image.
        """
        output_path_obj = self._prepare_output_path(output_path) # Validates ext
        
        if self.progress_callback:
            self.progress_callback("Opening image file", 25)
            
        with Image.open(str(self._validate_file(str(image_path)))) as img:
            
            if self.progress_callback:
                self.progress_callback(f"Converting to {output_path_obj.suffix}", 60)
                
            img_to_save = self._handle_mode_conversion(img, output_path_obj)
            
            if self.progress_callback:
                self.progress_callback("Saving converted image", 80)
                
            img_to_save.save(output_path_obj, **save_options)
            
        if self.progress_callback:
            self.progress_callback("Image conversion completed", 100)
            
        logger.info(f"Successfully converted image to {output_path_obj}")
        return output_path_obj

    # --- Asynchronous Methods for Concurrency ---

    @with_error_handling
    async def async_compress_image(self, *args, **kwargs) -> Path:
        """Async version of compress_image. Runs in a thread pool."""
        return await asyncio.to_thread(self.compress_image, *args, **kwargs)

    @with_error_handling
    async def async_resize_image(self, *args, **kwargs) -> Path:
        """Async version of resize_image. Runs in a thread pool."""
        return await asyncio.to_thread(self.resize_image, *args, **kwargs)

    @with_error_handling
    async def async_crop_image(self, *args, **kwargs) -> Path:
        """Async version of crop_image. Runs in a thread pool."""
        return await asyncio.to_thread(self.crop_image, *args, **kwargs)

    @with_error_handling
    async def async_convert_image_format(self, *args, **kwargs) -> Path:
        """Async version of convert_image_format. Runs in a thread pool."""
        return await asyncio.to_thread(self.convert_image_format, *args, **kwargs)