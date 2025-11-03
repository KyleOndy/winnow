"""Thumbnailer module for generating Qt-compatible thumbnails from images.

This module provides functionality to generate thumbnails from JPEG images using
Pillow, converting them to QPixmap format for display in Qt applications.
Thumbnails are generated with configurable size and maintain aspect ratio.
"""

from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtGui import QImage, QPixmap


class Thumbnailer:
    """Generate thumbnails from JPEG images.

    This class handles thumbnail generation using Pillow for image processing
    and converts the results to Qt-compatible QPixmap format. Thumbnails
    maintain the original aspect ratio and use high-quality LANCZOS resampling.

    Attributes:
        size: Maximum dimension (width or height) for generated thumbnails in pixels.
    """

    def __init__(self, size: int = 150) -> None:
        """Initialize the Thumbnailer with a target size.

        Args:
            size: Maximum dimension for thumbnails in pixels. Defaults to 150.
                  Thumbnails will be scaled to fit within a size×size box
                  while maintaining aspect ratio.
        """
        self.size = size

    def generate(self, image_path: Path) -> QPixmap:
        """Generate a thumbnail for the given image.

        Opens the image file, generates a thumbnail at the configured size,
        and converts it to a QPixmap suitable for display in Qt widgets.
        This operation is relatively fast (~20ms per image for typical JPEGs).

        The thumbnail maintains the original aspect ratio - it will fit within
        a size×size box but may be smaller in one dimension.

        Args:
            image_path: Path to the image file to thumbnail.

        Returns:
            QPixmap containing the thumbnail image. On error (corrupt file,
            unsupported format, etc.), returns a blank QPixmap of the
            configured size.

        Example:
            >>> thumbnailer = Thumbnailer(size=200)
            >>> pixmap = thumbnailer.generate(Path("photo.jpg"))
            >>> label.setPixmap(pixmap)  # Display in Qt label
        """
        try:
            # Open image with Pillow
            img = Image.open(image_path)

            # Apply EXIF orientation to rotate image correctly
            img = ImageOps.exif_transpose(img) or img

            # Generate thumbnail (maintains aspect ratio)
            img.thumbnail((self.size, self.size), Image.Resampling.LANCZOS)

            # Convert PIL Image to QPixmap
            # First convert to bytes, then to QImage, then to QPixmap
            img_bytes = img.tobytes("raw", img.mode)

            # Select appropriate QImage format based on image mode
            if img.mode == "RGB":
                qimage_format = QImage.Format_RGB888
            elif img.mode == "RGBA":
                qimage_format = QImage.Format_RGBA8888
            else:
                # Convert other modes to RGB
                img = img.convert("RGB")
                img_bytes = img.tobytes("raw", "RGB")
                qimage_format = QImage.Format_RGB888

            # Calculate bytes per line (stride) for proper QImage construction
            bytes_per_line = img.width * len(img.getbands())

            qimage = QImage(
                img_bytes,
                img.width,
                img.height,
                bytes_per_line,
                qimage_format,
            )

            return QPixmap.fromImage(qimage)

        except Exception:
            # Return a blank pixmap on any error
            # (corrupt file, unsupported format, permission denied, etc.)
            return QPixmap(self.size, self.size)

    def set_size(self, size: int) -> None:
        """Change the thumbnail size.

        This method updates the target size for future thumbnail generation.
        It does not regenerate existing thumbnails - that must be done
        separately by calling generate() again.

        This is used for the thumbnail zoom feature, allowing users to
        dynamically adjust thumbnail size in the UI.

        Args:
            size: New maximum dimension for thumbnails in pixels.
        """
        self.size = size
