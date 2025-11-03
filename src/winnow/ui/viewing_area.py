"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget


class ViewingArea(QWidget):
    """Viewing area widget for displaying selected photos.

    Currently shows an empty state message when no photos are selected.
    Will be extended in future tasks to:
    - Display single selected photos with zoom/pan controls
    - Show multiple photos in synchronized comparison grid
    """

    def __init__(self) -> None:
        """Initialize the ViewingArea with grid layout and empty state."""
        super().__init__()

        # Grid layout for future single/multi-image display
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        # Empty state message
        self.empty_label = QLabel("Select photos from thumbnails below")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label, 0, 0)

    def set_images(self, paths: list[Path]) -> None:
        """Update the viewing area based on selected photos.

        This is a placeholder stub that shows/hides the empty state label.
        Future tasks will extend this to create and display ImageWidget instances.

        Args:
            paths: List of Path objects for selected images.
                   Empty list shows the empty state message.
        """
        if len(paths) == 0:
            self.empty_label.show()
        else:
            self.empty_label.hide()
