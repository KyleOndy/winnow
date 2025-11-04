"""ViewingArea widget for displaying selected photos.

This module provides the top viewing area widget where selected photos are displayed.
Currently a placeholder, will be extended to show single photos and comparison grids.
"""

from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt, Signal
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
    - "-": Zoom out to previous standard stop
    - "+": Zoom in to next standard stop
    - Zoom level indicator (e.g., "100%")
    - "100%": Zoom to 1:1 pixel ratio (actual size)
    - "Fit": Reset zoom to fit-to-widget mode (zoom_level = 1.0)

    Standard zoom stops: 10%, 25%, 33%, 50%, 67%, 75%, 100%, 150%, 200%, 300%, 400%
    Positioned at bottom-right corner of ViewingArea.
    """

    # Standard zoom stops (as percentages) - common values for image viewers
    ZOOM_STOPS = [10, 25, 33, 50, 67, 75, 100, 150, 200, 300, 400]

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
        """Calculate zoom level for 1:1 pixel ratio (true 100%).

        Returns the zoom level needed to display the image at actual size
        (1 image pixel = 1 screen pixel).

        For TRUE 100%: zoom_level should be 1.0 (since update_display does original_size * zoom_level)
        BUT: zoom_level = 1.0 triggers "fit to widget" mode
        SOLUTION: Use value very close to 1.0 (we use 1.01 for 101% which is close enough)

        Returns:
            Zoom level for 1:1 ratio, or None if no widgets available.
        """
        if not self.viewing_area.image_widgets:
            return None

        # For 100% zoom, use 1.01 to avoid triggering fit mode at exactly 1.0
        # This gives us 101% which is visually close to 100%
        return 1.01

    def get_current_zoom(self) -> float:
        """Get current zoom level from first widget.

        Returns:
            Current zoom level, or 1.0 if no widgets available.
        """
        if not self.viewing_area.image_widgets:
            return 1.0
        return self.viewing_area.image_widgets[0].zoom_level

    def get_fit_percentage(self) -> float:
        """Calculate the percentage when image is fitted to widget (zoom_level=1.0).

        This is the base percentage that zoom_level multiplies against.

        Returns:
            Float percentage of original size when fitted (e.g., 50.0 for 50%).
        """
        if not self.viewing_area.image_widgets:
            return 100.0

        widget = self.viewing_area.image_widgets[0]
        original_size = widget.original_pixmap.size()
        target_size = widget.fixed_size if widget.fixed_size else widget.size()

        # Calculate how much the image is scaled when fitted
        scale_w = target_size.width() / original_size.width()
        scale_h = target_size.height() / original_size.height()
        fit_scale = min(scale_w, scale_h)  # KeepAspectRatio uses minimum

        return fit_scale * 100.0

    def calculate_actual_zoom_percentage(self) -> int:
        """Calculate the actual display percentage relative to original image size.

        Zoom system:
        - zoom_level = 1.0: SPECIAL CASE - fit to widget (might be 7%, 50%, 200% of original)
        - zoom_level != 1.0: DIRECT percentage of original (0.5 = 50%, 2.0 = 200%)

        Returns:
            Integer percentage of original image size currently displayed.
        """
        if not self.viewing_area.image_widgets:
            return 100

        widget = self.viewing_area.image_widgets[0]
        zoom_level = widget.zoom_level

        if zoom_level == 1.0:
            # Special case: fitted to widget - calculate actual percentage
            return int(self.get_fit_percentage())
        else:
            # Direct percentage of original size
            return int(zoom_level * 100)

    def actual_percentage_to_zoom_level(self, percentage: float) -> float:
        """Convert an actual display percentage to a zoom_level value.

        Args:
            percentage: Desired actual percentage (e.g., 100.0 for 1:1 pixel ratio)

        Returns:
            Zoom level that achieves this percentage.
            Note: Returns values close to but not exactly 1.0 to avoid fit mode.
        """
        zoom = percentage / 100.0

        # Avoid exactly 1.0 since that triggers fit mode
        # Use 1.001 for 100% instead of 1.0
        if abs(zoom - 1.0) < 0.001:
            return 1.001

        return zoom

    def update_zoom_label(self) -> None:
        """Update the zoom level label to show actual display percentage."""
        percentage = self.calculate_actual_zoom_percentage()
        self.zoom_label.setText(f"{percentage}%")

    def get_next_zoom_stop(self, current_percentage: int, direction: int) -> float:
        """Get the next zoom stop in the given direction.

        Args:
            current_percentage: Current zoom as integer percentage (e.g., 75 for 75%)
            direction: +1 for zoom in (next higher), -1 for zoom out (next lower)

        Returns:
            Zoom level value that achieves the next stop percentage
        """
        if direction > 0:
            # Zoom in: find next higher stop
            for stop in self.ZOOM_STOPS:
                if stop > current_percentage:
                    # Convert stop percentage to zoom_level
                    return self.actual_percentage_to_zoom_level(float(stop))
            # Max zoom - convert 400% to zoom_level
            return self.actual_percentage_to_zoom_level(float(self.ZOOM_STOPS[-1]))
        else:
            # Zoom out: find next lower stop
            for stop in reversed(self.ZOOM_STOPS):
                if stop < current_percentage:
                    # Convert stop percentage to zoom_level
                    return self.actual_percentage_to_zoom_level(float(stop))
            # Min zoom - convert 10% to zoom_level
            return self.actual_percentage_to_zoom_level(float(self.ZOOM_STOPS[0]))

    def on_zoom_in(self) -> None:
        """Handle zoom in button click - zoom to next standard stop."""
        current_percentage = self.calculate_actual_zoom_percentage()
        new_zoom = self.get_next_zoom_stop(current_percentage, direction=1)

        # Apply zoom to all widgets
        for widget in self.viewing_area.image_widgets:
            widget.set_zoom(new_zoom, emit_signal=False)

        self.update_zoom_label()

    def on_zoom_out(self) -> None:
        """Handle zoom out button click - zoom to previous standard stop."""
        current_percentage = self.calculate_actual_zoom_percentage()
        new_zoom = self.get_next_zoom_stop(current_percentage, direction=-1)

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
        current_images_changed(list): Emitted when displayed images change (list of Paths).
    """

    photo_status_changed = Signal(Path)
    current_images_changed = Signal(list)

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
        - 4 photos: 2x2 grid layout (centered as 2x2)
        - 5+ photos: dynamic grid with rows of 3, with incomplete rows centered

        For grids with incomplete final rows, the items are centered by offsetting
        their column positions. For example:
        - 7 photos: 3x3 grid with last row centered (columns 0,1,2 | 0,1,2 | 1)
        - 5 photos: 2x3 grid with last row left-aligned (columns 0,1,2 | 0,1)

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
            # 5+ photos: rows of 3 with incomplete rows centered
            max_cols = 3
            positions = []

            for i in range(count):
                row = i // max_cols
                col_in_row = i % max_cols

                # Calculate number of items in this row
                items_in_row = min(max_cols, count - row * max_cols)

                # Center incomplete rows by offsetting columns
                col_offset = (max_cols - items_in_row) // 2
                col = col_in_row + col_offset

                positions.append((row, col))

            return positions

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
        # Save current zoom/pan state before clearing widgets
        # Pan offset is in original-image coordinates, so no cell size tracking needed
        saved_zoom_level = None
        saved_pan_offset = None
        saved_individual_pan_offset = None
        if self.image_widgets:
            # Get zoom/pan from first widget to apply to all new widgets
            first_widget = self.image_widgets[0]
            saved_zoom_level = first_widget.zoom_level
            saved_pan_offset = first_widget.pan_offset
            saved_individual_pan_offset = first_widget.individual_pan_offset

        # Clear any existing widgets
        self.clear_widgets()

        # Notify cache about active images (for memory management)
        if hasattr(self.session, "image_cache") and self.session.image_cache is not None:
            self.session.image_cache.set_active_images(set(paths))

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

            # Connect removal signal (Ctrl+click removes from comparison)
            widget.remove_from_comparison.connect(
                lambda p=paths[0]: self.on_remove_from_comparison(p)
            )

            self.layout().addWidget(widget, 0, 0)
            self.image_widgets.append(widget)

            # Apply saved zoom/pan state if available
            # Pan offset is in original-image coordinates - no scaling needed!
            if saved_zoom_level is not None and saved_pan_offset is not None:
                widget.set_zoom(saved_zoom_level, emit_signal=False)
                widget.set_pan(saved_pan_offset.x(), saved_pan_offset.y(), emit_signal=False)
                if saved_individual_pan_offset is not None:
                    widget.individual_pan_offset = QPoint(
                        saved_individual_pan_offset.x(), saved_individual_pan_offset.y()
                    )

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

                # Connect removal signal (Ctrl+click removes from comparison)
                widget.remove_from_comparison.connect(
                    lambda p=path: self.on_remove_from_comparison(p)
                )

                # Add to layout at calculated position
                self.layout().addWidget(widget, row, col)
                self.image_widgets.append(widget)

                # Register with sync controller
                self.sync_controller.add_widget(widget)

                # Apply saved zoom/pan state if available
                # Pan offset is in original-image coordinates - no scaling needed!
                if saved_zoom_level is not None and saved_pan_offset is not None:
                    widget.set_zoom(saved_zoom_level, emit_signal=False)
                    widget.set_pan(saved_pan_offset.x(), saved_pan_offset.y(), emit_signal=False)
                    if saved_individual_pan_offset is not None:
                        widget.individual_pan_offset = QPoint(
                            saved_individual_pan_offset.x(), saved_individual_pan_offset.y()
                        )

            # Show zoom controls for comparison mode
            self.zoom_overlay.show()
            self.zoom_overlay.raise_()
            self.update_zoom_overlay_position()
            self.zoom_overlay.update_zoom_label()

        # Emit signal with current images
        self.current_images_changed.emit(paths)

    def on_photo_status_changed(self, path: Path) -> None:
        """Handle photo status changes to remove deleted images from view.

        When a photo is marked for deletion while being displayed:
        - In comparison mode: Remove from display
        - In single-image mode: Auto-advance to next unmarked/keeper image

        Args:
            path: Path to the photo whose status changed.
        """
        from winnow.core.session import PhotoStatus

        # Check if this photo is currently displayed
        if path not in [w.path for w in self.image_widgets]:
            return

        # Check if it was marked for deletion
        if self.session.get_status(path) != PhotoStatus.DELETE:
            return

        # Get current paths
        current_paths = [w.path for w in self.image_widgets]

        # Special case: Single image marked for deletion
        if len(current_paths) == 1:
            # Find next image to display (skip deletes)
            next_image = self._find_next_undeleted_image(path)
            if next_image is not None:
                # Auto-advance to next image
                # Note: set_images will emit current_images_changed signal
                # which will update the thumbnail selection via connected slot
                self.set_images([next_image])
            else:
                # No more images available - show empty state
                self.set_images([])
        else:
            # Multiple images: just remove the deleted one
            remaining_paths = [p for p in current_paths if p != path]
            self.set_images(remaining_paths)

    def on_remove_from_comparison(self, path: Path) -> None:
        """Handle Ctrl+click removal of image from comparison view.

        Removes the image from the current display and updates the session selection
        without changing its keeper/delete status.

        Args:
            path: Path to the image to remove from comparison.
        """
        # Check if this photo is currently displayed
        if path not in [w.path for w in self.image_widgets]:
            return

        # Get current paths and remove this one
        current_paths = [w.path for w in self.image_widgets]
        remaining_paths = [p for p in current_paths if p != path]

        # Update display with remaining images
        self.set_images(remaining_paths)

        # Update session selection to remove this image
        if path in self.session.selected:
            self.session.selected.remove(path)

    def _find_next_undeleted_image(self, current_path: Path) -> Path | None:
        """Find the next image that isn't marked for deletion.

        Searches forward from the current image, wrapping to beginning if needed.

        Args:
            current_path: Path to the current image.

        Returns:
            Path to the next non-deleted image, or None if all images are deleted.
        """
        from winnow.core.session import PhotoStatus

        # Get all images in session
        all_images = self.session.images
        if not all_images:
            return None

        # Find current index
        try:
            current_index = all_images.index(current_path)
        except ValueError:
            # Current image not in list, start from beginning
            current_index = -1

        # Search forward from current position
        for offset in range(1, len(all_images) + 1):
            next_index = (current_index + offset) % len(all_images)
            next_path = all_images[next_index]

            # Skip deleted images
            if self.session.get_status(next_path) != PhotoStatus.DELETE:
                return next_path

        # All images are deleted
        return None

    def resizeEvent(self, event) -> None:  # noqa: N802, ANN001
        """Handle widget resize, updating overlay position and grid layout.

        When in comparison mode (multiple images), recalculates grid cell sizes
        to fit the new window dimensions.

        Args:
            event: The resize event.
        """
        super().resizeEvent(event)
        self.update_zoom_overlay_position()

        # Recalculate grid layout if in comparison mode
        if len(self.image_widgets) > 1:
            # Recalculate uniform cell size for new viewport dimensions
            cell_size = self.calculate_uniform_cell_size(len(self.image_widgets))

            # Update fixed_size for all widgets and refresh their display
            for widget in self.image_widgets:
                widget.fixed_size = cell_size
                widget.update_display()
