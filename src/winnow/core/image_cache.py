"""In-memory cache for full-resolution images with parallel loading.

This module provides high-performance image caching by preloading all images
into RAM at startup. Images are loaded in parallel using multiple threads
for maximum throughput on systems with fast storage and ample memory.
"""

import threading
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

            # Check if we should generate pyramid (memory limit check)
            pyramid = None
            quality = None
            pyramid_requested = self.cache._should_generate_pyramid()
            if pyramid_requested:
                # Use fast transformation for initial load (speed priority)
                pyramid = self._generate_zoom_pyramid(pixmap, use_smooth=False)
                quality = "fast"

            self.cache._on_image_loaded(
                self.path,
                pixmap,
                pyramid,
                quality,
                success=True,
                pyramid_requested=pyramid_requested,
            )
        except Exception as e:
            print(f"Failed to load {self.path}: {e}")
            # If pyramid was requested, we need to decrement counter even on failure
            pyramid_requested = False  # We didn't increment counter if exception occurred before _should_generate_pyramid()
            self.cache._on_image_loaded(
                self.path, None, None, None, success=False, pyramid_requested=pyramid_requested
            )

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

    def _generate_zoom_pyramid(
        self, original_pixmap: QPixmap, use_smooth: bool = False
    ) -> dict[float, QPixmap]:
        """Generate pre-scaled images at standard zoom levels.

        Args:
            original_pixmap: The full-resolution image to scale
            use_smooth: If True, use SmoothTransformation (high quality but slow).
                       If False, use FastTransformation (lower quality but fast).

        Returns:
            Dictionary mapping zoom levels to pre-scaled QPixmaps
        """
        from PySide6.QtCore import Qt

        pyramid = {}
        # Only generate up to 1.0x zoom (90% memory savings vs full pyramid)
        zoom_levels = [0.25, 0.33, 0.5, 0.67, 0.75, 1.0]

        transform_mode = (
            Qt.TransformationMode.SmoothTransformation
            if use_smooth
            else Qt.TransformationMode.FastTransformation
        )

        for zoom_level in zoom_levels:
            new_size = original_pixmap.size() * zoom_level
            scaled = original_pixmap.scaled(
                new_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                transform_mode,
            )
            pyramid[zoom_level] = scaled

        return pyramid


class PyramidUpgradeTask(QRunnable):
    """Background task for upgrading a pyramid from fast to smooth quality."""

    def __init__(self, path: Path, original_pixmap: QPixmap, cache: "ImageCache") -> None:
        """Initialize the pyramid upgrade task.

        Args:
            path: Path to the image
            original_pixmap: Full-resolution pixmap to scale
            cache: ImageCache instance to update
        """
        super().__init__()
        self.path = path
        self.original_pixmap = original_pixmap
        self.cache = cache
        self.setAutoDelete(True)

    def run(self) -> None:
        """Generate smooth-quality pyramid and replace fast pyramid."""
        try:
            # Only upgrade if image still has a pyramid (not dropped)
            if self.path not in self.cache._pyramid_cache:
                self.cache._on_upgrade_complete(self.path, success=False)
                return

            # Generate high-quality pyramid
            from PySide6.QtCore import Qt

            smooth_pyramid = {}
            zoom_levels = [0.25, 0.33, 0.5, 0.67, 0.75, 1.0]

            for zoom_level in zoom_levels:
                new_size = self.original_pixmap.size() * zoom_level
                scaled = self.original_pixmap.scaled(
                    new_size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                smooth_pyramid[zoom_level] = scaled

            # Replace fast pyramid with smooth pyramid
            self.cache._pyramid_cache[self.path] = smooth_pyramid
            self.cache._pyramid_quality[self.path] = "smooth"

            # Notify cache of successful upgrade
            self.cache._on_upgrade_complete(self.path, success=True)

        except Exception as e:
            print(f"Failed to upgrade pyramid for {self.path}: {e}")
            self.cache._on_upgrade_complete(self.path, success=False)


class ImageCache(QObject):
    """In-memory cache for full-resolution images with parallel loading.

    Loads all images into RAM at startup using multiple threads for fast access.
    Provides progress signals for UI feedback during loading.
    """

    # Signal emitted when an image is loaded: (path, current_count, total_count)
    progress = Signal(Path, int, int)

    # Signal emitted when all images are loaded
    loading_complete = Signal()

    # Signal emitted when a pyramid is upgraded to smooth quality: (path, quality)
    pyramid_upgraded = Signal(Path, str)

    # Signal emitted when pyramid statistics change: (smooth_count, fast_count, none_count)
    pyramid_stats_changed = Signal(int, int, int)

    def __init__(
        self,
        image_paths: list[Path],
        max_threads: int = 6,
        max_memory_mb: float = 4096.0,
        parent: QObject | None = None,
    ) -> None:
        """Initialize the image cache.

        Args:
            image_paths: List of image file paths to cache
            max_threads: Maximum number of parallel loading threads
            max_memory_mb: Maximum memory budget in MB for pyramid cache
            parent: Optional parent QObject
        """
        super().__init__(parent)
        self.image_paths = image_paths
        self.max_threads = max_threads
        self.max_memory_mb = max_memory_mb

        # Scale thread count for low memory limits
        # For every 512MB, allow 1 thread (minimum 2, maximum max_threads)
        scaled_threads = max(2, min(max_threads, int(max_memory_mb / 512)))

        self.thread_pool = QThreadPool.globalInstance()
        self.thread_pool.setMaxThreadCount(scaled_threads)

        # Cache storage: path -> pixmap
        self._cache: dict[Path, QPixmap] = {}

        # Pyramid cache: path -> {zoom_level -> pixmap}
        # Pre-generated zoom levels up to 1.0x: 0.25, 0.33, 0.5, 0.67, 0.75, 1.0
        self._pyramid_cache: dict[Path, dict[float, QPixmap]] = {}

        # Track pyramid quality: path -> 'fast' or 'smooth'
        self._pyramid_quality: dict[Path, str] = {}

        # Track actively viewed images (set by ViewingArea)
        self._active_images: set[Path] = set()

        # LRU tracking: path -> last access timestamp
        self._last_accessed: dict[Path, float] = {}

        # Upgrade tracking
        self._upgrade_queue_size = 0
        self._upgrades_completed = 0

        # Loading state
        self._loaded_count = 0
        self._total_count = len(image_paths)
        self._is_loading = False
        self._is_cancelled = False

        # Thread synchronization for memory management
        self._memory_lock = threading.Lock()
        # Track in-flight pyramid generation (estimated memory not yet accounted)
        self._inflight_pyramid_count = 0
        # Estimate average pyramid size in MB (conservative)
        self._avg_pyramid_size_mb = 30.0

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
        quality: str | None,
        success: bool,
        pyramid_requested: bool = False,
    ) -> None:
        """Callback when an image load task completes.

        Args:
            path: Path to the loaded image
            pixmap: Loaded QPixmap, or None if loading failed
            pyramid: Pre-generated zoom pyramid, or None if loading failed
            quality: Pyramid quality ('fast' or 'smooth'), or None if no pyramid
            success: Whether the load was successful
            pyramid_requested: Whether pyramid generation was requested (counter was incremented)
        """
        if self._is_cancelled:
            return

        if success and pixmap is not None:
            self._cache[path] = pixmap
            if pyramid is not None:
                self._pyramid_cache[path] = pyramid
                self._pyramid_quality[path] = quality or "fast"

        # Decrement in-flight counter if a pyramid was requested (counter was incremented)
        # This fixes the counter leak bug where failed pyramid generation wouldn't decrement
        if pyramid_requested:
            with self._memory_lock:
                self._inflight_pyramid_count = max(0, self._inflight_pyramid_count - 1)

        self._loaded_count += 1

        # Emit progress signal
        self.progress.emit(path, self._loaded_count, self._total_count)

        # Check if loading is complete
        if self._loaded_count >= self._total_count:
            self._is_loading = False
            self.loading_complete.emit()
            # Emit initial pyramid stats
            self._emit_pyramid_stats()
            # Start background pyramid quality upgrades
            self._start_pyramid_upgrades()

    def get_pyramid(self, path: Path) -> dict[float, QPixmap] | None:
        """Get pre-generated zoom pyramid for an image.

        Updates LRU tracking when pyramid is accessed.

        Args:
            path: Path to the image file

        Returns:
            Dictionary of zoom levels to pixmaps, or None if not cached
        """
        import time

        pyramid = self._pyramid_cache.get(path)
        if pyramid is not None:
            # Update LRU tracking
            self._last_accessed[path] = time.time()
        return pyramid

    def clear(self) -> None:
        """Clear all cached images and pyramids from memory."""
        self._cache.clear()
        self._pyramid_cache.clear()
        self._pyramid_quality.clear()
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

    def _should_generate_pyramid(self) -> bool:
        """Check if we should generate a pyramid for the next image.

        Thread-safe with mutex protection. Attempts smart replacement if memory
        limit is reached, accounting for in-flight pyramid generation.

        Attempts smart replacement if memory limit is reached:
        1. Try to replace oldest fast pyramid with smooth version
        2. Try to drop oldest non-active pyramid

        Returns:
            True if within memory budget or replacement successful, False otherwise
        """
        with self._memory_lock:
            current_usage = self.get_memory_usage_mb()
            # Add estimated memory for in-flight pyramids
            estimated_usage = current_usage + (
                self._inflight_pyramid_count * self._avg_pyramid_size_mb
            )

            if estimated_usage < self.max_memory_mb:
                # Reserve space for this pyramid
                self._inflight_pyramid_count += 1
                return True

            # Memory limit reached - try smart replacement
            replacement_candidate = self._find_replacement_candidate()
            if replacement_candidate is not None:
                self.drop_pyramid(replacement_candidate)
                # Reserve space for this pyramid
                self._inflight_pyramid_count += 1
                return True

            return False

    def _find_replacement_candidate(self) -> Path | None:
        """Find the best pyramid to drop for replacement.

        Priority order:
        1. Oldest fast-quality pyramid (not currently viewed)
        2. Oldest smooth-quality pyramid (not currently viewed)

        Returns:
            Path to the pyramid to drop, or None if no candidate found
        """
        # Separate fast and smooth pyramids
        fast_pyramids = []
        smooth_pyramids = []

        for path in self._pyramid_cache:
            # Skip actively viewed images
            if path in self._active_images:
                continue

            quality = self._pyramid_quality.get(path, "fast")
            last_access = self._last_accessed.get(path, 0.0)

            if quality == "fast":
                fast_pyramids.append((last_access, path))
            else:
                smooth_pyramids.append((last_access, path))

        # Prioritize replacing fast pyramids first (lower quality)
        if fast_pyramids:
            # Sort by access time (oldest first)
            fast_pyramids.sort()
            return fast_pyramids[0][1]

        # Fall back to smooth pyramids if no fast pyramids available
        if smooth_pyramids:
            smooth_pyramids.sort()
            return smooth_pyramids[0][1]

        return None

    def set_active_images(self, paths: set[Path]) -> None:
        """Update the set of actively viewed images.

        Called by ViewingArea when the displayed images change.

        Args:
            paths: Set of paths to images currently being displayed
        """
        self._active_images = paths.copy()

    def drop_pyramid(self, path: Path) -> None:
        """Drop pyramid for a specific image to free memory.

        Keeps the full-resolution image but drops pre-scaled pyramid.
        Pyramid can be regenerated on-demand if needed later.

        Args:
            path: Path to the image whose pyramid should be dropped
        """
        if path in self._pyramid_cache:
            self._pyramid_cache.pop(path)
            self._pyramid_quality.pop(path, None)

    def _start_pyramid_upgrades(self) -> None:
        """Start background tasks to upgrade pyramids from fast to smooth quality.

        Priority order:
        1. Currently active (visible) images
        2. Recently viewed images
        3. Other images with pyramids
        """
        # Prioritize active images first
        active_paths = list(self._active_images)
        other_paths = [p for p in self._pyramid_cache if p not in self._active_images]

        # Reset upgrade tracking
        self._upgrade_queue_size = 0
        self._upgrades_completed = 0

        # Queue upgrades in priority order
        for path in active_paths + other_paths:
            # Only upgrade if still fast quality
            if self._pyramid_quality.get(path) == "fast":
                pixmap = self._cache.get(path)
                if pixmap is not None:
                    self._upgrade_queue_size += 1
                    task = PyramidUpgradeTask(path, pixmap, self)
                    # Use lower priority for background tasks
                    self.thread_pool.start(task, priority=-1)

    def _on_upgrade_complete(self, path: Path, success: bool) -> None:
        """Callback when a pyramid upgrade task completes.

        Args:
            path: Path to the upgraded image
            success: Whether the upgrade was successful
        """
        if success:
            self._upgrades_completed += 1
            # Emit signal for UI update
            self.pyramid_upgraded.emit(path, "smooth")

        # Emit pyramid stats update
        self._emit_pyramid_stats()

    def _emit_pyramid_stats(self) -> None:
        """Emit current pyramid statistics signal."""
        smooth_count = 0
        fast_count = 0
        none_count = 0

        for path in self._cache:
            if path in self._pyramid_cache:
                quality = self._pyramid_quality.get(path, "fast")
                if quality == "smooth":
                    smooth_count += 1
                else:
                    fast_count += 1
            else:
                none_count += 1

        self.pyramid_stats_changed.emit(smooth_count, fast_count, none_count)
