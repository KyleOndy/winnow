"""MainWindow for the Winnow photo culling application.

This module provides the main application window containing the viewing area
and thumbnail strip widgets, along with session state management.
"""

from pathlib import Path

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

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

    def __init__(self, directory: Path) -> None:
        """Initialize the MainWindow with a photo directory.

        Scans the directory for JPEG files and initializes a new session.

        Args:
            directory: Path to the directory containing JPEG photos to cull.
        """
        super().__init__()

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
        self.viewing_area.photo_status_changed.connect(
            self.thumbnail_strip.refresh_thumbnail_border
        )

        layout.addWidget(self.viewing_area)
        layout.addWidget(self.thumbnail_strip)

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
