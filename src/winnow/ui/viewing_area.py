"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QWidget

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


class ZoomControlOverlay(QWidget):
    """Semi-transparent overlay with zoom control buttons.

    Displays zoom controls in a horizontal layout:
    - "-": Zoom out (multiply by 0.9)
    - "+": Zoom in (multiply by 1.1)
    - Zoom level indicator (e.g., "100%")
    - "100%": Zoom to 1:1 pixel ratio (actual size)
    - "Fit": Reset zoom to fit-to-widget mode (zoom_level = 1.0)

    Positioned at bottom-right corner of ViewingArea.
    """

    def __init__(self, viewing_area: "ViewingArea") -> None:
        """Initialize the ZoomControlOverlay.

        Args:
            viewing_area: Parent ViewingArea for accessing image widgets.
        """
        super().__init__()
        self.viewing_area = viewing_area

        self.setup_ui()

    def setup_ui(self) -> None:
        """Build the overlay UI with zoom control buttons and level indicator."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Zoom out button
        self.btn_zoom_out = QPushButton("-")
        self.btn_zoom_out.setFixedSize(36, 36)
        self.btn_zoom_out.clicked.connect(self.on_zoom_out)

        # Zoom in button
        self.btn_zoom_in = QPushButton("+")
        self.btn_zoom_in.setFixedSize(36, 36)
        self.btn_zoom_in.clicked.connect(self.on_zoom_in)

        # Zoom level label
        self.zoom_label = QLabel("100%")
        self.zoom_label.setFixedSize(60, 36)
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_label.setStyleSheet("""
            color: white;
            font-weight: bold;
            font-size: 12px;
            background-color: transparent;
        """)

        # Zoom to 100% button
        self.btn_zoom_100 = QPushButton("100%")
        self.btn_zoom_100.setFixedSize(50, 36)
        self.btn_zoom_100.clicked.connect(self.on_zoom_to_100)

        # Zoom to fit button
        self.btn_zoom_fit = QPushButton("Fit")
        self.btn_zoom_fit.setFixedSize(50, 36)
        self.btn_zoom_fit.clicked.connect(self.on_zoom_to_fit)

        layout.addWidget(self.btn_zoom_out)
        layout.addWidget(self.btn_zoom_in)
        layout.addWidget(self.zoom_label)
        layout.addWidget(self.btn_zoom_100)
        layout.addWidget(self.btn_zoom_fit)

        # Set fixed size for the overlay
        self.setFixedSize(268, 52)

        # Semi-transparent background with styled buttons - more visible
        self.setStyleSheet("""
            ZoomControlOverlay {
                background-color: rgba(0, 0, 0, 180);
                border-radius: 6px;
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
            QPushButton {
                background-color: white;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                color: #333;
            }
            QPushButton:hover {
                background-color: #e8e8e8;
                border-color: #999;
            }
            QPushButton:pressed {
                background-color: #d0d0d0;
            }
        """)

    def calculate_zoom_to_100(self) -> float | None:
        """Calculate zoom level for 1:1 pixel ratio.

        Returns the zoom level needed to display the image at actual size
        (1 image pixel = 1 screen pixel).

        Since zoom_level is multiplied by original_size (see ImageWidget.update_display),
        for 1:1 we need: original_size * zoom_level = target_size
        Therefore: zoom_level = target_size / original_size

        For images smaller than screen, this will be > 1.0 (zoom in)
        For images larger than screen, this will be < 1.0 (zoom out)

        Returns:
            Zoom level for 1:1 ratio, or None if no widgets available.
        """
        if not self.viewing_area.image_widgets:
            return None

        # Get first widget for calculations
        widget = self.viewing_area.image_widgets[0]
        original_size = widget.original_pixmap.size()

        # Determine target size (fixed_size in comparison mode, widget size otherwise)
        target_size = widget.fixed_size if widget.fixed_size else widget.size()

        # For 1:1 pixel ratio, we need the zoom that makes:
        # original_size * zoom_level = screen_size (for constraining dimension)
        # Use the smaller ratio to ensure image fits on screen
        zoom_100 = min(
            target_size.width() / original_size.width(),
            target_size.height() / original_size.height(),
        )

        # Clamp to maximum zoom limit (4.0x = 400%)
        return min(zoom_100, 4.0)

    def get_current_zoom(self) -> float:
        """Get current zoom level from first widget.

        Returns:
            Current zoom level, or 1.0 if no widgets available.
        """
        if not self.viewing_area.image_widgets:
            return 1.0
        return self.viewing_area.image_widgets[0].zoom_level

    def calculate_actual_zoom_percentage(self) -> int:
        """Calculate the actual display percentage relative to original image size.

        When zoom_level is 1.0, the image is "fit to widget" which may display
        at less than 100% of original size. This calculates the actual percentage
        by comparing the displayed size to the original image size.

        Returns:
            Integer percentage of original image size currently displayed.
        """
        if not self.viewing_area.image_widgets:
            return 100

        widget = self.viewing_area.image_widgets[0]
        zoom_level = widget.zoom_level
        original_size = widget.original_pixmap.size()
        target_size = widget.fixed_size if widget.fixed_size else widget.size()

        if zoom_level == 1.0:
            # Calculate the actual display size when fit to widget
            scale_w = target_size.width() / original_size.width()
            scale_h = target_size.height() / original_size.height()
            actual_scale = min(scale_w, scale_h)  # KeepAspectRatio uses minimum
            return int(actual_scale * 100)
        else:
            # Direct zoom level applies to original size
            return int(zoom_level * 100)

    def update_zoom_label(self) -> None:
        """Update the zoom level label to show actual display percentage."""
        percentage = self.calculate_actual_zoom_percentage()
        self.zoom_label.setText(f"{percentage}%")

    def on_zoom_in(self) -> None:
        """Handle zoom in button click - increase zoom by 10% (0.1 absolute)."""
        current_zoom = self.get_current_zoom()
        new_zoom = min(4.0, current_zoom + 0.1)  # Clamp to max 4.0x

        # Apply zoom to all widgets
        for widget in self.viewing_area.image_widgets:
            widget.set_zoom(new_zoom, emit_signal=False)

        self.update_zoom_label()

    def on_zoom_out(self) -> None:
        """Handle zoom out button click - decrease zoom by 10% (0.1 absolute)."""
        current_zoom = self.get_current_zoom()
        new_zoom = max(0.1, current_zoom - 0.1)  # Clamp to min 0.1x

        # Apply zoom to all widgets
        for widget in self.viewing_area.image_widgets:
            widget.set_zoom(new_zoom, emit_signal=False)

        self.update_zoom_label()

    def on_zoom_to_100(self) -> None:
        """Handle 100% button click - zoom to 1:1 pixel ratio."""
        zoom_level = self.calculate_zoom_to_100()
        if zoom_level is None:
            return

        # Apply zoom to all widgets (emit_signal=False to prevent sync loops)
        for widget in self.viewing_area.image_widgets:
            widget.set_zoom(zoom_level, emit_signal=False)

        self.update_zoom_label()

    def on_zoom_to_fit(self) -> None:
        """Handle Fit button click - reset to fit-to-widget mode."""
        # Apply zoom 1.0 to all widgets
        for widget in self.viewing_area.image_widgets:
            widget.set_zoom(1.0, emit_signal=False)

        self.update_zoom_label()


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

        # Zoom control overlay (positioned at bottom-right)
        self.zoom_overlay = ZoomControlOverlay(self)
        self.zoom_overlay.setParent(self)
        self.zoom_overlay.hide()  # Hidden until images displayed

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

    def update_zoom_overlay_position(self) -> None:
        """Position zoom overlay at bottom-right corner."""
        if self.zoom_overlay.isVisible():
            x = self.width() - self.zoom_overlay.width() - 10
            y = self.height() - self.zoom_overlay.height() - 10
            self.zoom_overlay.move(x, y)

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
            # Hide zoom overlay when no images
            self.zoom_overlay.hide()
        elif len(paths) == 1:
            # Single image: create ImageWidget and display full-screen
            self.empty_label.hide()
            widget = ImageWidget(paths[0], self.session, synchronized=False)

            # Connect overlay status changes to emit our signal
            widget.overlay.status_changed.connect(lambda: self.photo_status_changed.emit(paths[0]))

            # Connect zoom changes to update overlay label
            widget.zoom_changed.connect(lambda _: self.zoom_overlay.update_zoom_label())

            self.layout().addWidget(widget, 0, 0)
            self.image_widgets.append(widget)

            # Show zoom controls for single image
            self.zoom_overlay.show()
            self.zoom_overlay.raise_()
            self.update_zoom_overlay_position()
            self.zoom_overlay.update_zoom_label()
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

                # Connect zoom changes to update overlay label (only need one connection)
                if i == 0:
                    widget.zoom_changed.connect(lambda _: self.zoom_overlay.update_zoom_label())

                # Add to layout at calculated position
                self.layout().addWidget(widget, row, col)
                self.image_widgets.append(widget)

                # Register with sync controller
                self.sync_controller.add_widget(widget)

            # Show zoom controls for comparison mode
            self.zoom_overlay.show()
            self.zoom_overlay.raise_()
            self.update_zoom_overlay_position()
            self.zoom_overlay.update_zoom_label()

    def resizeEvent(self, event) -> None:  # noqa: N802, ANN001
        """Handle widget resize, updating overlay position.

        Args:
            event: The resize event.
        """
        super().resizeEvent(event)
        self.update_zoom_overlay_position()
