"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ViewingArea(QWidget):
    """Viewing area widget for displaying selected photos.

    This is a placeholder widget that will be extended in future tasks to:
    - Display single selected photos with zoom/pan controls
    - Show multiple photos in synchronized comparison grid
    - Handle empty state when no photos are selected
    """

    def __init__(self) -> None:
        """Initialize the ViewingArea placeholder widget."""
        super().__init__()

        # Simple placeholder layout
        layout = QVBoxLayout(self)
        placeholder = QLabel("ViewingArea Placeholder")
        placeholder.setStyleSheet("background-color: #2a2a2a; color: #ffffff;")
        layout.addWidget(placeholder)
