"""MainWindow for the Winnow photo culling application.

This module provides the main application window containing the viewing area
and thumbnail strip widgets, along with session state management.
"""

from pathlib import Path

from PySide6.QtCore import QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QLabel, QMainWindow, QStatusBar, QVBoxLayout, QWidget

from winnow.core.image_cache import ImageCache
from winnow.core.scanner import scan_directory
from winnow.core.session import Session
from winnow.core.thumbnailer import Thumbnailer
from winnow.ui.thumbnail_strip import ThumbnailStrip
from winnow.ui.viewing_area import ViewingArea


class MainWindow(QMainWindow):
    """Main application window for photo culling.

    This window serves as the primary container for the application, managing:
    - Session initialization and state
    - Layout of ViewingArea (top) and ThumbnailStrip (bottom)
    - Window lifecycle events (close handling)
    """

    def __init__(self, directory: Path, max_memory_mb: float = 4096.0) -> None:
        """Initialize the MainWindow with a photo directory.

        Scans the directory for JPEG files and initializes a new session.

        Args:
            directory: Path to the directory containing JPEG photos to cull.
            max_memory_mb: Maximum memory (MB) for image pyramid cache.
        """
        super().__init__()
        self.max_memory_mb = max_memory_mb

        # Scan directory and initialize session
        images = scan_directory(directory)
        self.session = Session(directory=directory, images=images)

        # Create thumbnailer for generating thumbnails
        self.thumbnailer = Thumbnailer()

        # Set window properties
        self.setWindowTitle(f"Winnow - {directory.name}")
        self.resize(1200, 800)

        # Create central widget with vertical layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Create and add widgets
        self.viewing_area = ViewingArea(self.session)
        self.thumbnail_strip = ThumbnailStrip(self.session, self.thumbnailer)

        # Connect signals
        self.thumbnail_strip.selection_changed.connect(self.viewing_area.set_images)
        # When photo status changes, update display (refreshes if filtering affected)
        self.viewing_area.photo_status_changed.connect(self.thumbnail_strip.on_photo_status_changed)

        layout.addWidget(self.viewing_area)
        layout.addWidget(self.thumbnail_strip)

        # Create status bar for displaying loading progress and memory usage
        self._setup_status_bar()

        # Initialize image cache and start loading after window is shown
        # Use QTimer to defer loading until after the window is visible
        QTimer.singleShot(0, self._start_image_loading)

    def _setup_status_bar(self) -> None:
        """Create and configure the status bar with loading and memory indicators."""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)

        # Loading progress label
        self.loading_label = QLabel("Ready")
        status_bar.addWidget(self.loading_label)

        # Memory usage label (permanent widget on the right)
        self.memory_label = QLabel("Memory: 0 MB")
        status_bar.addPermanentWidget(self.memory_label)

    def _start_image_loading(self) -> None:
        """Initialize and start the image cache loading process asynchronously.

        Creates the image cache and starts preloading all full-resolution images
        into RAM in the background. The UI remains responsive during loading.
        """
        # Skip if there are no images
        if not self.session.images:
            return

        # Skip loading in test environment to avoid threading issues
        # Tests will run without cache, using on-demand loading
        if not self.isVisible():
            return

        # Create image cache
        self.session.image_cache = ImageCache(
            self.session.images, max_threads=6, max_memory_mb=self.max_memory_mb, parent=self
        )

        # Connect progress signals to update status bar
        self.session.image_cache.progress.connect(self._on_cache_progress)
        self.session.image_cache.loading_complete.connect(self._on_cache_complete)

        # Start loading in background (non-blocking)
        self.session.image_cache.start_loading()

        # Update initial status
        self.loading_label.setText(f"Loading images: 0/{len(self.session.images)} (0.0%)")

    @Slot(Path, int, int)
    def _on_cache_progress(self, _path: Path, loaded: int, total: int) -> None:
        """Update status bar with cache loading progress.

        Args:
            _path: Path to the image that was just loaded (unused)
            loaded: Number of images loaded so far
            total: Total number of images to load
        """
        percentage = (loaded / total * 100) if total > 0 else 0
        self.loading_label.setText(
            f"Loading images + pyramids: {loaded}/{total} ({percentage:.1f}%)"
        )

        # Update memory usage
        if self.session.image_cache:
            memory_mb = self.session.image_cache.get_memory_usage_mb()
            self.memory_label.setText(f"Memory: {memory_mb:.1f} MB")

    @Slot()
    def _on_cache_complete(self) -> None:
        """Update status bar when cache loading is complete."""
        total = len(self.session.images)
        self.loading_label.setText(f"Loaded {total} images")

        # Final memory usage update
        if self.session.image_cache:
            memory_mb = self.session.image_cache.get_memory_usage_mb()
            self.memory_label.setText(f"Memory: {memory_mb:.1f} MB")

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        """Handle window close event.

        This is a stub that will be extended in future tasks to:
        - Check for photos marked for deletion
        - Show confirmation dialog if deletes exist
        - Perform actual file deletion on confirmation

        Args:
            event: The close event to accept or ignore.
        """
        # Accept the close event (stub implementation)
        event.accept()
