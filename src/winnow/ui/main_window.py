"""MainWindow for the Winnow photo culling application.

This module provides the main application window containing the viewing area
and thumbnail strip widgets, along with session state management.
"""

from pathlib import Path

from PySide6.QtCore import QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QStatusBar, QVBoxLayout, QWidget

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
        # Also update viewing area to remove deleted images from display
        self.viewing_area.photo_status_changed.connect(self.viewing_area.on_photo_status_changed)
        # When displayed images change, update pyramid status display
        self.viewing_area.current_images_changed.connect(self._on_current_images_changed)
        # Sync thumbnail selection when viewing area changes (e.g., auto-advance)
        self.viewing_area.current_images_changed.connect(self.thumbnail_strip.set_selection)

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

        # Pyramid status label (shows current image pyramid info)
        self.pyramid_status_label = QLabel("")
        status_bar.addWidget(self.pyramid_status_label)

        # Pyramid statistics label (shows overall pyramid stats)
        self.pyramid_stats_label = QLabel("")
        status_bar.addPermanentWidget(self.pyramid_stats_label)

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
        self.session.image_cache.pyramid_stats_changed.connect(self._on_pyramid_stats_changed)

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

        # Check if upgrades are queued
        if self.session.image_cache and self.session.image_cache._upgrade_queue_size > 0:
            self.loading_label.setText(f"Loaded {total} images - Upgrading pyramids...")
        else:
            self.loading_label.setText(f"Loaded {total} images")

        # Final memory usage update
        if self.session.image_cache:
            memory_mb = self.session.image_cache.get_memory_usage_mb()
            self.memory_label.setText(f"Memory: {memory_mb:.1f} MB")

    @Slot(int, int, int)
    def _on_pyramid_stats_changed(
        self, smooth_count: int, fast_count: int, none_count: int
    ) -> None:
        """Update status bar with pyramid statistics.

        Args:
            smooth_count: Number of pyramids with smooth quality
            fast_count: Number of pyramids with fast quality
            none_count: Number of images without pyramids
        """
        total_pyramids = smooth_count + fast_count

        # Update pyramid stats label
        if total_pyramids == 0:
            self.pyramid_stats_label.setText("")
        else:
            stats_text = f"Pyramids: {smooth_count} smooth | {fast_count} fast"
            if none_count > 0:
                stats_text += f" | {none_count} none"
            self.pyramid_stats_label.setText(stats_text)

        # Update loading label if upgrades are in progress
        if self.session.image_cache:
            cache = self.session.image_cache
            if cache._upgrade_queue_size > 0:
                completed = cache._upgrades_completed
                total_upgrades = cache._upgrade_queue_size
                percentage = (completed / total_upgrades * 100) if total_upgrades > 0 else 0

                if completed < total_upgrades:
                    self.loading_label.setText(
                        f"Upgrading pyramids: {completed}/{total_upgrades} ({percentage:.0f}%)"
                    )
                else:
                    self.loading_label.setText("Ready - All pyramids upgraded")

        # Update memory usage
        if self.session.image_cache:
            memory_mb = self.session.image_cache.get_memory_usage_mb()
            memory_percentage = (
                (memory_mb / self.max_memory_mb * 100) if self.max_memory_mb > 0 else 0
            )

            # Color code based on memory pressure
            if memory_percentage < 75:
                color = "#2d5016"  # Green (dark for status bar)
            elif memory_percentage < 90:
                color = "#8b6914"  # Yellow/amber (dark)
            else:
                color = "#8b0000"  # Red (dark)

            self.memory_label.setText(
                f"<span style='color: {color};'>Memory: {memory_mb:.0f} MB ({memory_percentage:.0f}%)</span>"
            )

    @Slot(list)
    def _on_current_images_changed(self, paths: list[Path]) -> None:
        """Update pyramid status label when displayed images change.

        Args:
            paths: List of paths to currently displayed images
        """
        if not paths or not self.session.image_cache:
            self.pyramid_status_label.setText("")
            return

        # Get pyramid quality for each displayed image
        qualities = []
        for path in paths:
            if path in self.session.image_cache._pyramid_cache:
                quality = self.session.image_cache._pyramid_quality.get(path, "fast")
                qualities.append(quality)
            else:
                qualities.append("none")

        # Format status message with user-friendly labels
        quality_labels = {
            "none": "Standard",
            "fast": "Fast",
            "smooth": "Smooth",
        }

        if len(paths) == 1:
            quality = qualities[0]
            label = quality_labels.get(quality, quality.capitalize())
            status_text = f"Zoom: {label}"
        else:
            # Multiple images - show summary
            smooth_count = qualities.count("smooth")
            fast_count = qualities.count("fast")
            none_count = qualities.count("none")

            parts = []
            if smooth_count > 0:
                parts.append(f"{smooth_count} smooth")
            if fast_count > 0:
                parts.append(f"{fast_count} fast")
            if none_count > 0:
                parts.append(f"{none_count} standard")

            status_text = f"Zoom: {', '.join(parts)}"

        self.pyramid_status_label.setText(status_text)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        """Handle window close event with deletion confirmation.

        If photos are marked for deletion, shows a confirmation dialog.
        On confirmation, attempts to delete the files and reports any failures.
        The window always closes regardless of deletion success.

        Args:
            event: The close event to accept or ignore.
        """
        delete_count = self.session.count_deletes()

        if delete_count > 0:
            # Show confirmation dialog
            reply = QMessageBox.question(
                self,
                "Confirm Deletion",
                f"Delete {delete_count} marked file{'s' if delete_count != 1 else ''}? "
                "This cannot be undone.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,  # Default to No for safety
            )

            if reply == QMessageBox.StandardButton.Yes:
                # Clean up Qt resources before deleting files to avoid QPixmap errors
                # Stop any pending pyramid drop timers
                for timer in self.session._pyramid_drop_timers.values():
                    timer.stop()
                self.session._pyramid_drop_timers.clear()

                # Stop image cache loading and wait for background threads
                if self.session.image_cache is not None:
                    # Clear active images tracking to prevent pyramid operations
                    self.session.image_cache._active_images.clear()

                    # Wait for all background image loading threads to complete
                    # This prevents QPixmap creation errors during shutdown
                    from PySide6.QtCore import QThreadPool

                    thread_pool = QThreadPool.globalInstance()
                    thread_pool.waitForDone()

                # Attempt deletion
                failed = self.session.delete_marked_files()

                # Report failures if any
                if failed:
                    import sys

                    for path in failed:
                        print(f"Failed to delete: {path}", file=sys.stderr)

        # Always accept close event
        event.accept()
