"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget


class SynchronizedViewController:
    """Manages synchronized zoom and pan across multiple ImageWidgets.

    Tracks multiple ImageWidget instances and broadcasts zoom/pan changes
    to all widgets except the sender to prevent feedback loops.
    """

    def __init__(self) -> None:
        """Initialize with empty widget list."""
        self.widgets: list[ImageWidget] = []

    def add_widget(self, widget: ImageWidget) -> None:
        """Add widget to synchronization group and connect signals.

        Args:
            widget: ImageWidget to add to synchronized group.
        """
        self.widgets.append(widget)
        widget.zoom_changed.connect(lambda level: self.on_zoom_changed(widget, level))
        widget.pan_changed.connect(lambda x, y: self.on_pan_changed(widget, x, y))

    def clear(self) -> None:
        """Clear all tracked widgets."""
        self.widgets.clear()

    def on_zoom_changed(self, sender: ImageWidget, zoom_level: float) -> None:
        """Broadcast zoom change to all widgets except sender.

        Args:
            sender: Widget that initiated the zoom change.
            zoom_level: New zoom level to apply.
        """
        for widget in self.widgets:
            if widget is not sender:
                widget.set_zoom(zoom_level, emit_signal=False)

    def on_pan_changed(self, sender: ImageWidget, offset_x: int, offset_y: int) -> None:
        """Broadcast pan change to all widgets except sender.

        Args:
            sender: Widget that initiated the pan change.
            offset_x: Horizontal pan offset.
            offset_y: Vertical pan offset.
        """
        for widget in self.widgets:
            if widget is not sender:
                widget.set_pan(offset_x, offset_y, emit_signal=False)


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
        self.image_widgets: list[ImageWidget] = []
        self.sync_controller = SynchronizedViewController()

        # Grid layout for future single/multi-image display
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        # Empty state message
        self.empty_label = QLabel("Select photos from thumbnails below")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label, 0, 0)

    def clear_widgets(self) -> None:
        """Clear all currently displayed image widgets.

        Removes all widgets from the layout and schedules them for deletion.
        Also clears the synchronization controller. The empty label is removed
        from layout if present to allow image widgets to occupy grid positions.
        """
        # Remove empty label from layout if present
        if self.layout().indexOf(self.empty_label) >= 0:
            self.layout().removeWidget(self.empty_label)

        # Clear all image widgets
        for widget in self.image_widgets:
            self.layout().removeWidget(widget)
            widget.deleteLater()
        self.image_widgets.clear()
        self.sync_controller.clear()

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

    def calculate_grid_dimensions(self, count: int) -> tuple[int, int]:
        """Calculate grid dimensions (rows, cols) for a given photo count.

        Args:
            count: Number of photos to display.

        Returns:
            Tuple of (rows, cols) for the grid.
        """
        if count == 0 or count == 1:
            return (1, 1)
        elif count == 2:
            return (1, 2)
        elif count == 3:
            return (1, 3)
        elif count == 4:
            return (2, 2)
        else:
            # 5+ photos: rows of 3
            rows = (count + 2) // 3  # Ceiling division
            return (rows, 3)

    def calculate_uniform_cell_size(self, count: int) -> QSize:
        """Calculate uniform cell size for grid layout.

        All cells get exactly the same size regardless of image aspect ratios.
        Size is calculated based on viewport dimensions and grid structure.

        Args:
            count: Number of photos to display.

        Returns:
            QSize representing the uniform size for each grid cell.
        """
        if count <= 1:
            # Single image gets full viewport
            return self.size()

        # Get grid dimensions
        rows, cols = self.calculate_grid_dimensions(count)

        # Calculate uniform cell size based on viewport
        viewport = self.size()
        cell_width = viewport.width() // cols
        cell_height = viewport.height() // rows

        return QSize(cell_width, cell_height)

    def set_images(self, paths: list[Path]) -> None:
        """Update the viewing area based on selected photos.

        Handles three cases:
        - 0 selected: Shows empty state message
        - 1 selected: Creates and displays ImageWidget full-screen
        - 2+ selected: Creates grid with uniform cell sizing

        Args:
            paths: List of Path objects for selected images.
                   Empty list shows the empty state message.
        """
        # Clear any existing widgets
        self.clear_widgets()

        if len(paths) == 0:
            # Show empty state - add back to layout if not present
            if self.layout().indexOf(self.empty_label) < 0:
                self.layout().addWidget(self.empty_label, 0, 0)
            self.empty_label.show()
        elif len(paths) == 1:
            # Single image: create ImageWidget and display full-screen
            self.empty_label.hide()
            widget = ImageWidget(paths[0], self.session, synchronized=False)

            # Connect overlay status changes to emit our signal
            widget.overlay.status_changed.connect(lambda: self.photo_status_changed.emit(paths[0]))

            self.layout().addWidget(widget, 0, 0)
            self.image_widgets.append(widget)
        else:
            # Multiple images: comparison mode with synchronized zoom/pan
            self.empty_label.hide()

            # Calculate uniform cell size for all images
            cell_size = self.calculate_uniform_cell_size(len(paths))

            # Calculate grid layout
            grid = self.calculate_grid_layout(len(paths))

            # Create ImageWidget for each path with uniform size constraint
            for i, path in enumerate(paths):
                row, col = grid[i]

                # Create widget with synchronization enabled and fixed size
                widget = ImageWidget(path, self.session, synchronized=True, fixed_size=cell_size)

                # Connect overlay status changes to emit our signal
                widget.overlay.status_changed.connect(
                    lambda p=path: self.photo_status_changed.emit(p)
                )

                # Add to layout at calculated position
                self.layout().addWidget(widget, row, col)
                self.image_widgets.append(widget)

                # Register with sync controller
                self.sync_controller.add_widget(widget)
