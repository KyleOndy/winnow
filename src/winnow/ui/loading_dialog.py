"""Loading progress dialog for image cache initialization.

This module provides a modal dialog that displays loading progress when
the application preloads all full-resolution images into memory.
"""

from pathlib import Path

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QDialog, QLabel, QProgressBar, QPushButton, QVBoxLayout

from winnow.core.image_cache import ImageCache


class LoadingDialog(QDialog):
    """Modal dialog showing image loading progress.

    Displays a progress bar, current file name, and estimated completion info
    while images are being loaded into the cache.
    """

    def __init__(self, image_cache: ImageCache, parent=None) -> None:
        """Initialize the loading dialog.

        Args:
            image_cache: ImageCache instance to monitor
            parent: Optional parent widget
        """
        super().__init__(parent)
        self.image_cache = image_cache
        self.setWindowTitle("Loading Images")
        self.setModal(True)
        self.setMinimumWidth(500)

        # Create UI elements
        self._setup_ui()

        # Connect to cache signals
        self.image_cache.progress.connect(self._on_progress)
        self.image_cache.loading_complete.connect(self._on_complete)

        # Update initial progress
        self._update_progress(0, image_cache._total_count, None)

    def _setup_ui(self) -> None:
        """Set up the dialog UI components."""
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # Title label
        self.title_label = QLabel("Loading images into memory...")
        self.title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(self.title_label)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimum(0)
        layout.addWidget(self.progress_bar)

        # Status label (shows current file and progress)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Cancel button
        self.cancel_button = QPushButton("Cancel (Load on Demand)")
        self.cancel_button.clicked.connect(self._on_cancel)
        layout.addWidget(self.cancel_button)

        # Add stretch to push everything to the top
        layout.addStretch()

        self.setLayout(layout)

    @Slot(Path, int, int)
    def _on_progress(self, current_path: Path, loaded_count: int, total_count: int) -> None:
        """Handle progress updates from the image cache.

        Args:
            current_path: Path to the image that was just loaded
            loaded_count: Number of images loaded so far
            total_count: Total number of images to load
        """
        self._update_progress(loaded_count, total_count, current_path)

    def _update_progress(
        self, loaded_count: int, total_count: int, current_path: Path | None
    ) -> None:
        """Update the progress display.

        Args:
            loaded_count: Number of images loaded so far
            total_count: Total number of images to load
            current_path: Path to the current image, or None
        """
        # Update progress bar
        self.progress_bar.setMaximum(total_count)
        self.progress_bar.setValue(loaded_count)

        # Update status text
        if current_path:
            filename = current_path.name
            status_text = f"Loading image {loaded_count} of {total_count}: {filename}"
        else:
            status_text = f"Preparing to load {total_count} images..."

        self.status_label.setText(status_text)

        # Calculate percentage
        if total_count > 0:
            percentage = (loaded_count / total_count) * 100
            self.progress_bar.setFormat(f"{percentage:.1f}% ({loaded_count}/{total_count})")

    @Slot()
    def _on_complete(self) -> None:
        """Handle completion of image loading."""
        self.accept()  # Close the dialog

    @Slot()
    def _on_cancel(self) -> None:
        """Handle cancel button click."""
        self.image_cache.cancel_loading()
        self.reject()  # Close the dialog with reject status
