"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from winnow.core.session import Session


class ViewingArea(QWidget):
    """Viewing area widget for displaying selected photos.

    Currently shows an empty state message when no photos are selected,
    and displays a photo position indicator when photos are selected.
    Will be extended in future tasks to:
    - Display single selected photos with zoom/pan controls
    - Show multiple photos in synchronized comparison grid
    """

    def __init__(self, session: Session) -> None:
        """Initialize the ViewingArea with grid layout and empty state.

        Args:
            session: Session object containing images and selection state.
        """
        super().__init__()

        self.session = session

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Photo position indicator (e.g., "34/113 · 3 selected")
        self.photo_indicator = QLabel()
        self.photo_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_indicator.setStyleSheet(
            "padding: 5px; background-color: rgba(0, 0, 0, 0.7); color: white;"
        )
        self.photo_indicator.hide()
        layout.addWidget(self.photo_indicator)

        # Grid layout for future single/multi-image display
        image_layout = QGridLayout()
        image_layout.setContentsMargins(0, 0, 0, 0)
        image_layout.setSpacing(2)
        layout.addLayout(image_layout)

        # Empty state message
        self.empty_label = QLabel("Select photos from thumbnails below")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_layout.addWidget(self.empty_label, 0, 0)

    def set_images(self, paths: list[Path]) -> None:
        """Update the viewing area based on selected photos.

        This is a placeholder stub that shows/hides the empty state label
        and updates the photo position indicator.
        Future tasks will extend this to create and display ImageWidget instances.

        Args:
            paths: List of Path objects for selected images.
                   Empty list shows the empty state message.
        """
        if len(paths) == 0:
            self.empty_label.show()
            self.photo_indicator.hide()
        else:
            self.empty_label.hide()

            # Calculate position of first selected photo
            total_photos = len(self.session.images)
            first_photo_path = paths[0]

            try:
                position = self.session.images.index(first_photo_path) + 1  # 1-indexed
            except ValueError:
                position = 0  # Photo not found in session

            # Build indicator text
            if len(paths) == 1:
                indicator_text = f"{position}/{total_photos}"
            else:
                indicator_text = f"{position}/{total_photos} · {len(paths)} selected"

            self.photo_indicator.setText(indicator_text)
            self.photo_indicator.show()
