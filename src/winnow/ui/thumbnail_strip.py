"""ThumbnailStrip widget for displaying photo thumbnails.

This module provides the bottom thumbnail strip widget showing all photos in the session.
Currently a placeholder, will be extended to show scrollable thumbnails with selection handling.
"""

from pathlib import Path

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from winnow.core.session import PhotoStatus, Session


class ThumbnailWidget(QLabel):
    """Widget displaying a single thumbnail with status-colored border.

    Displays a QPixmap thumbnail with a color-coded border indicating the photo's
    status and selection state:
    - Blue (3px): Selected photo (highest priority)
    - Green (2px): Marked as keeper
    - Red (2px): Marked for deletion
    - Gray (1px): Unmarked (default state)

    The border updates when update_appearance() is called after session state changes.
    """

    def __init__(self, pixmap: QPixmap, path: Path, session: Session) -> None:
        """Initialize the ThumbnailWidget.

        Args:
            pixmap: The thumbnail QPixmap to display.
            path: Path to the image file this thumbnail represents.
            session: Session object containing status and selection state.
        """
        super().__init__()
        self.path = path
        self.session = session

        # Display the thumbnail
        self.setPixmap(pixmap)

        # Set fixed size to match pixmap for consistent layout
        self.setFixedSize(pixmap.size())

        # Apply initial border styling
        self.update_appearance()

    def update_appearance(self) -> None:
        """Update the widget's border based on current session state.

        Checks the photo's selection and status state, then applies the
        appropriate border color and width. Selection takes priority over status.
        """
        # Priority order: selected > keeper > delete > unmarked
        if self.path in self.session.selected:
            # Selected: blue 3px border
            border_style = "border: 3px solid #2196F3;"
        elif self.session.get_status(self.path) == PhotoStatus.KEEPER:
            # Keeper: green 2px border
            border_style = "border: 2px solid #4CAF50;"
        elif self.session.get_status(self.path) == PhotoStatus.DELETE:
            # Delete: red 2px border
            border_style = "border: 2px solid #F44336;"
        else:
            # Unmarked: gray 1px border
            border_style = "border: 1px solid #757575;"

        self.setStyleSheet(border_style)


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
