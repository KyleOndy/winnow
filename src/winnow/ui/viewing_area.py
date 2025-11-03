"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget


class ViewingArea(QWidget):
    """Viewing area widget for displaying selected photos.

    Currently shows an empty state message when no photos are selected.
    Will be extended in future tasks to:
    - Display single selected photos with zoom/pan controls
    - Show multiple photos in synchronized comparison grid

    Signals:
        photo_status_changed(Path): Emitted when a photo's status changes via overlay.
    """

    photo_status_changed = Signal(Path)

    def __init__(self, session: Session) -> None:
        """Initialize the ViewingArea with grid layout and empty state.

        Args:
            session: Session object for photo state management.
        """
        super().__init__()

        self.session = session
        self.current_widget: ImageWidget | None = None

        # Grid layout for future single/multi-image display
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        # Empty state message
        self.empty_label = QLabel("Select photos from thumbnails below")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label, 0, 0)

    def clear_widgets(self) -> None:
        """Clear any currently displayed image widgets.

        Removes the widget from the layout and schedules it for deletion.
        """
        if self.current_widget is not None:
            self.layout().removeWidget(self.current_widget)
            self.current_widget.deleteLater()
            self.current_widget = None

    def calculate_grid_layout(self, count: int) -> list[tuple[int, int]]:
        """Calculate grid positions for displaying multiple photos.

        Implements fixed layout rules for comparison mode:
        - 0 photos: empty list
        - 1 photo: single position at (0, 0)
        - 2 photos: 1x2 horizontal layout
        - 3 photos: 1x3 horizontal layout
        - 4 photos: 2x2 grid layout
        - 5+ photos: dynamic grid with rows of 3

        Args:
            count: Number of photos to display.

        Returns:
            List of (row, col) tuples for each photo position.
        """
        if count == 0:
            return []
        elif count == 1:
            return [(0, 0)]
        elif count == 2:
            return [(0, 0), (0, 1)]
        elif count == 3:
            return [(0, 0), (0, 1), (0, 2)]
        elif count == 4:
            return [(0, 0), (0, 1), (1, 0), (1, 1)]
        else:
            # 5+ photos: rows of 3
            return [(i // 3, i % 3) for i in range(count)]

    def set_images(self, paths: list[Path]) -> None:
        """Update the viewing area based on selected photos.

        Handles three cases:
        - 0 selected: Shows empty state message
        - 1 selected: Creates and displays ImageWidget full-screen
        - 2+ selected: Hides empty state (stub for future comparison mode)

        Args:
            paths: List of Path objects for selected images.
                   Empty list shows the empty state message.
        """
        # Clear any existing widget
        self.clear_widgets()

        if len(paths) == 0:
            # Show empty state
            self.empty_label.show()
        elif len(paths) == 1:
            # Single image: create ImageWidget and display full-screen
            self.empty_label.hide()
            widget = ImageWidget(paths[0], self.session, synchronized=False)

            # Connect overlay status changes to emit our signal
            widget.overlay.status_changed.connect(lambda: self.photo_status_changed.emit(paths[0]))

            self.layout().addWidget(widget, 0, 0)
            self.current_widget = widget
        else:
            # Multiple images: hide empty state (future comparison mode)
            self.empty_label.hide()
