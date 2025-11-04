"""In-memory cache for full-resolution images with parallel loading.

This module provides high-performance image caching by preloading all images
into RAM at startup. Images are loaded in parallel using multiple threads
for maximum throughput on systems with fast storage and ample memory.
"""

from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtGui import QImage, QPixmap


class ImageLoadTask(QRunnable):
    """Runnable task for loading a single image in a background thread."""

    def __init__(self, path: Path, cache: "ImageCache") -> None:
        """Initialize the image load task.

        Args:
            path: Path to the image file to load
            cache: ImageCache instance to notify on completion
        """
        super().__init__()
        self.path = path
        self.cache = cache
        self.setAutoDelete(True)

    def run(self) -> None:
        """Load the image, generate zoom pyramid, and notify the cache."""
        try:
            pixmap = self._load_image()
            pyramid = self._generate_zoom_pyramid(pixmap)
            self.cache._on_image_loaded(self.path, pixmap, pyramid, success=True)
        except Exception as e:
            print(f"Failed to load {self.path}: {e}")
            self.cache._on_image_loaded(self.path, None, None, success=False)

    def _load_image(self) -> QPixmap:
        """Load full-resolution image with EXIF orientation applied.

        Returns:
            QPixmap containing the loaded image

        Raises:
            Exception: If image loading fails
        """
        # Open image with PIL to handle EXIF orientation
        img = Image.open(self.path)

        # Apply EXIF orientation to rotate image correctly
        img = ImageOps.exif_transpose(img) or img

        # Convert to RGB if needed
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")

        # Convert PIL Image to QPixmap
        if img.mode == "RGB":
            data = img.tobytes("raw", "RGB")
            qimage = QImage(data, img.width, img.height, img.width * 3, QImage.Format.Format_RGB888)
        else:  # RGBA
            data = img.tobytes("raw", "RGBA")
            qimage = QImage(
                data,
                img.width,
                img.height,
                img.width * 4,
                QImage.Format.Format_RGBA8888,
            )

        # Keep reference to data to prevent garbage collection
        qimage.data = data

        return QPixmap.fromImage(qimage)

    def _generate_zoom_pyramid(self, original_pixmap: QPixmap) -> dict[float, QPixmap]:
        """Generate pre-scaled images at standard zoom levels.

        Args:
            original_pixmap: The full-resolution image to scale

        Returns:
            Dictionary mapping zoom levels to pre-scaled QPixmaps
        """
        from PySide6.QtCore import Qt

        pyramid = {}
        zoom_levels = [0.25, 0.33, 0.5, 0.67, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]

        for zoom_level in zoom_levels:
            new_size = original_pixmap.size() * zoom_level
            scaled = original_pixmap.scaled(
                new_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            pyramid[zoom_level] = scaled

        return pyramid


class ImageCache(QObject):
    """In-memory cache for full-resolution images with parallel loading.

    Loads all images into RAM at startup using multiple threads for fast access.
    Provides progress signals for UI feedback during loading.
    """

    # Signal emitted when an image is loaded: (path, current_count, total_count)
    progress = Signal(Path, int, int)

    # Signal emitted when all images are loaded
    loading_complete = Signal()

    def __init__(
        self, image_paths: list[Path], max_threads: int = 6, parent: QObject | None = None
    ) -> None:
        """Initialize the image cache.

        Args:
            image_paths: List of image file paths to cache
            max_threads: Maximum number of parallel loading threads
            parent: Optional parent QObject
        """
        super().__init__(parent)
        self.image_paths = image_paths
        self.max_threads = max_threads
        self.thread_pool = QThreadPool.globalInstance()
        self.thread_pool.setMaxThreadCount(max_threads)

        # Cache storage: path -> pixmap
        self._cache: dict[Path, QPixmap] = {}

        # Pyramid cache: path -> {zoom_level -> pixmap}
        # Pre-generated zoom levels: 0.25, 0.33, 0.5, 0.67, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0
        self._pyramid_cache: dict[Path, dict[float, QPixmap]] = {}

        # Loading state
        self._loaded_count = 0
        self._total_count = len(image_paths)
        self._is_loading = False
        self._is_cancelled = False

    def start_loading(self) -> None:
        """Start loading all images in parallel.

        Images are loaded using QThreadPool with multiple worker threads.
        Progress signals are emitted as each image completes.
        """
        if self._is_loading:
            return

        self._is_loading = True
        self._is_cancelled = False
        self._loaded_count = 0

        # Queue all image load tasks
        for path in self.image_paths:
            if self._is_cancelled:
                break
            task = ImageLoadTask(path, self)
            self.thread_pool.start(task)

    def cancel_loading(self) -> None:
        """Cancel ongoing loading operations.

        Note: Already queued tasks will complete, but no new tasks will be started.
        """
        self._is_cancelled = True

    def get(self, path: Path) -> QPixmap | None:
        """Get a cached image by path.

        Args:
            path: Path to the image file

        Returns:
            Cached QPixmap if available, None otherwise
        """
        return self._cache.get(path)

    def is_loaded(self, path: Path) -> bool:
        """Check if an image is loaded in cache.

        Args:
            path: Path to the image file

        Returns:
            True if the image is cached, False otherwise
        """
        return path in self._cache

    def is_loading_complete(self) -> bool:
        """Check if all images have been loaded.

        Returns:
            True if loading is complete, False otherwise
        """
        return self._loaded_count >= self._total_count

    def get_progress(self) -> tuple[int, int]:
        """Get current loading progress.

        Returns:
            Tuple of (loaded_count, total_count)
        """
        return (self._loaded_count, self._total_count)

    def _on_image_loaded(
        self,
        path: Path,
        pixmap: QPixmap | None,
        pyramid: dict[float, QPixmap] | None,
        success: bool,
    ) -> None:
        """Callback when an image load task completes.

        Args:
            path: Path to the loaded image
            pixmap: Loaded QPixmap, or None if loading failed
            pyramid: Pre-generated zoom pyramid, or None if loading failed
            success: Whether the load was successful
        """
        if self._is_cancelled:
            return

        if success and pixmap is not None:
            self._cache[path] = pixmap
            if pyramid is not None:
                self._pyramid_cache[path] = pyramid

        self._loaded_count += 1

        # Emit progress signal
        self.progress.emit(path, self._loaded_count, self._total_count)

        # Check if loading is complete
        if self._loaded_count >= self._total_count:
            self._is_loading = False
            self.loading_complete.emit()

    def get_pyramid(self, path: Path) -> dict[float, QPixmap] | None:
        """Get pre-generated zoom pyramid for an image.

        Args:
            path: Path to the image file

        Returns:
            Dictionary of zoom levels to pixmaps, or None if not cached
        """
        return self._pyramid_cache.get(path)

    def clear(self) -> None:
        """Clear all cached images and pyramids from memory."""
        self._cache.clear()
        self._pyramid_cache.clear()
        self._loaded_count = 0
        self._is_loading = False

    def get_memory_usage_mb(self) -> float:
        """Estimate memory usage of cached images and pyramids in megabytes.

        Returns:
            Estimated memory usage in MB
        """
        total_bytes = 0

        # Count original images
        for pixmap in self._cache.values():
            # Estimate: width * height * bytes_per_pixel
            # Assuming RGB888 (3 bytes per pixel) or RGBA8888 (4 bytes per pixel)
            total_bytes += pixmap.width() * pixmap.height() * 4

        # Count pyramid images
        for pyramid in self._pyramid_cache.values():
            for pixmap in pyramid.values():
                total_bytes += pixmap.width() * pixmap.height() * 4

        return total_bytes / (1024 * 1024)
