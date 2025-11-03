"""ThumbnailStrip widget for displaying photo thumbnails.

This module provides the bottom thumbnail strip widget showing all photos in the session.
Currently a placeholder, will be extended to show scrollable thumbnails with selection handling.
"""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ThumbnailStrip(QWidget):
    """Thumbnail strip widget for displaying photo thumbnails.

    This is a placeholder widget that will be extended in future tasks to:
    - Display scrollable horizontal thumbnail grid
    - Show status borders (blue=selected, green=keeper, red=delete, gray=unmarked)
    - Handle click selection (single and multi-select with Ctrl)
    - Include filter buttons and zoom slider controls
    """

    def __init__(self) -> None:
        """Initialize the ThumbnailStrip placeholder widget."""
        super().__init__()

        # Simple placeholder layout
        layout = QVBoxLayout(self)
        placeholder = QLabel("ThumbnailStrip Placeholder")
        placeholder.setStyleSheet("background-color: #3a3a3a; color: #ffffff;")
        layout.addWidget(placeholder)

        # Set fixed height as specified in task requirements
        self.setFixedHeight(220)
