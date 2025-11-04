"""ThumbnailStrip widget for displaying photo thumbnails.

This module provides the bottom thumbnail strip widget showing all photos in the session.
Currently a placeholder, will be extended to show scrollable thumbnails with selection handling.
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPixmap
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from winnow.core.session import PhotoStatus, Session
from winnow.core.thumbnailer import Thumbnailer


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

    def __init__(
        self, pixmap: QPixmap, path: Path, session: Session, strip: "ThumbnailStrip"
    ) -> None:
        """Initialize the ThumbnailWidget.

        Args:
            pixmap: The thumbnail QPixmap to display.
            path: Path to the image file this thumbnail represents.
            session: Session object containing status and selection state.
            strip: Parent ThumbnailStrip for handling click events.
        """
        super().__init__()
        self.path = path
        self.session = session
        self.strip = strip

        # Display the thumbnail
        self.setPixmap(pixmap)

        # Set fixed size to match pixmap for consistent layout
        self.setFixedSize(pixmap.size())

        # Apply initial border styling
        self.update_appearance()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Handle mouse click events for thumbnail selection.

        Single click (no modifiers): Select only this thumbnail
        Ctrl+click: Toggle this thumbnail in multi-selection
        Shift+click: Select range from last clicked to this thumbnail (replaces selection)
        Ctrl+Shift+click: Add range to existing selection (preserves previous selection)

        Args:
            event: The mouse event containing click information.
        """
        # Check if modifier keys are pressed
        ctrl_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        shift_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)

        # Delegate selection handling to parent strip
        self.strip.handle_thumbnail_click(self.path, ctrl_pressed, shift_pressed)

        # Call parent implementation
        super().mousePressEvent(event)

    def update_appearance(self) -> None:
        """Update the widget's border based on current session state.

        Shows dual borders when both selected and has status:
        - Outer border: selection (blue 5px) or status color (green/red 4px)
        - Outline: status color (green/red 3px) when selected
        - Shadow: matching the primary color

        Uses QGraphicsDropShadowEffect for proper Qt-compatible shadows.
        """
        is_selected = self.path in self.session.selected
        status = self.session.get_status(self.path)

        # Determine border, outline, and shadow based on selection + status
        if is_selected:
            # Selected: blue outer border
            border = "5px solid #2196F3"
            shadow_color = QColor(33, 150, 243, 153)  # Blue shadow
            shadow_blur = 8

            # Add status outline if not unmarked
            if status == PhotoStatus.KEEPER:
                outline = "3px solid #4CAF50"  # Green inner
            elif status == PhotoStatus.DELETE:
                outline = "3px solid #F44336"  # Red inner
            else:
                outline = None
        elif status == PhotoStatus.KEEPER:
            # Keeper: green border with shadow
            border = "4px solid #4CAF50"
            shadow_color = QColor(76, 175, 80, 128)
            shadow_blur = 6
            outline = None
        elif status == PhotoStatus.DELETE:
            # Delete: red border with shadow
            border = "4px solid #F44336"
            shadow_color = QColor(244, 67, 54, 128)
            shadow_blur = 6
            outline = None
        else:
            # Unmarked: gray border (no shadow)
            border = "3px solid #757575"
            shadow_color = None
            shadow_blur = 0
            outline = None

        # Apply styles
        if outline:
            style = f"border: {border}; outline: {outline}; outline-offset: -4px;"
        else:
            style = f"border: {border};"

        self.setStyleSheet(style)

        # Apply shadow effect if needed
        if shadow_color:
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(shadow_blur)
            shadow.setColor(shadow_color)
            shadow.setOffset(0, 0)
            self.setGraphicsEffect(shadow)
        else:
            self.setGraphicsEffect(None)

    def regenerate_thumbnail(self, pixmap: QPixmap) -> None:
        """Update the thumbnail with a new pixmap at a different size.

        This method is used when the zoom level changes to update the thumbnail
        in-place without destroying and recreating the widget.

        Args:
            pixmap: New QPixmap at updated size.
        """
        self.setPixmap(pixmap)
        self.setFixedSize(pixmap.size())
        # Reapply appearance to preserve border styling after size change
        self.update_appearance()


class ThumbnailStrip(QWidget):
    """Thumbnail strip widget for displaying photo thumbnails.

    Displays all photos in a scrollable horizontal strip with:
    - Control bar with filter buttons and zoom slider (placeholders for future tasks)
    - Scrollable horizontal thumbnail grid
    - Status borders (blue=selected, green=keeper, red=delete, gray=unmarked)
    - Selection change signal emission (click handling to be added in future task)
    """

    # Signal emitted when selection changes (list of selected Paths)
    selection_changed = Signal(list)
    # Signal emitted when filter buttons are toggled
    filter_changed = Signal()

    def __init__(self, session: Session, thumbnailer: Thumbnailer) -> None:
        """Initialize the ThumbnailStrip with session and thumbnailer.

        Args:
            session: Session object containing images and state.
            thumbnailer: Thumbnailer instance for generating thumbnails.
        """
        super().__init__()

        self.session = session
        self.thumbnailer = thumbnailer
        self.thumbnail_widgets: list[ThumbnailWidget] = []
        self.last_clicked_path: Path | None = None

        # Calculate initial height based on thumbnail size
        # Control bar: 40px + thumbnail size + margins (20px)
        self._update_strip_height()

        # Main vertical layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Create control bar (~40px height)
        control_bar = self._create_control_bar()
        main_layout.addWidget(control_bar)

        # Create scrollable thumbnail container (~180px height)
        self.scroll_area = self._create_thumbnail_scroll_area()
        main_layout.addWidget(self.scroll_area)

    def handle_thumbnail_click(self, path: Path, ctrl_pressed: bool, shift_pressed: bool) -> None:
        """Handle thumbnail click for single, multi, or range selection.

        Args:
            path: Path to the clicked thumbnail image.
            ctrl_pressed: True if Ctrl key was held during click.
            shift_pressed: True if Shift key was held during click.
        """
        if shift_pressed and self.last_clicked_path is not None:
            # Range select: select all thumbnails between last clicked and this one
            # IMPORTANT: Use filtered_images() to only select visible thumbnails
            try:
                # Get currently filtered/visible images
                visible_images = self.session.filtered_images()

                # Find indices in the visible images list (not all images)
                start_idx = visible_images.index(self.last_clicked_path)
                end_idx = visible_images.index(path)

                # Ensure start is before end
                if start_idx > end_idx:
                    start_idx, end_idx = end_idx, start_idx

                # If Ctrl is also pressed, add range to existing selection
                # Otherwise, replace selection with range
                if not ctrl_pressed:
                    self.session.selected.clear()

                # Add all visible images in the range to selection
                for i in range(start_idx, end_idx + 1):
                    img_path = visible_images[i]
                    if img_path not in self.session.selected:
                        self.session.selected.append(img_path)
            except ValueError:
                # If either path is not found, fall back to single select
                self.session.selected.clear()
                self.session.selected.append(path)
        elif ctrl_pressed:
            # Multi-select: toggle the clicked thumbnail
            if path in self.session.selected:
                self.session.selected.remove(path)
            else:
                self.session.selected.append(path)
        else:
            # Single select: replace selection with just this thumbnail
            self.session.selected.clear()
            self.session.selected.append(path)

        # Update last clicked path for future range selections
        self.last_clicked_path = path

        # Update all thumbnail borders to reflect new selection state
        for widget in self.thumbnail_widgets:
            widget.update_appearance()

        # Update selection indicator
        self._update_selection_indicator()

        # Emit signal with current selection
        self.selection_changed.emit(list(self.session.selected))

    def set_selection(self, paths: list[Path]) -> None:
        """Programmatically update selection without emitting signals.

        This method is used when selection changes come from external sources
        (e.g., auto-advance in viewing area) to keep the thumbnail strip in sync.

        Args:
            paths: List of paths to select. Empty list clears selection.
        """
        # Check if selection is already correct (avoid circular updates)
        if list(self.session.selected) == paths:
            return

        # Update session selection
        self.session.selected.clear()
        self.session.selected.extend(paths)

        # Update last_clicked_path to the first selected item for future Shift+click
        self.last_clicked_path = paths[0] if paths else None

        # Update all thumbnail borders to reflect new selection state
        for widget in self.thumbnail_widgets:
            widget.update_appearance()

        # Update selection indicator
        self._update_selection_indicator()

        # Scroll to make the first selected thumbnail visible
        if paths:
            self._scroll_to_path(paths[0])

    def _scroll_to_path(self, path: Path) -> None:
        """Scroll the thumbnail strip to make a specific path visible.

        Args:
            path: Path to the thumbnail to scroll to.
        """
        # Find the thumbnail widget for this path
        for widget in self.thumbnail_widgets:
            if widget.path == path:
                # Ensure the widget is visible in the scroll area
                self.scroll_area.ensureWidgetVisible(widget)
                break

    def _create_control_bar(self) -> QWidget:
        """Create the control bar with filter buttons and zoom slider.

        Returns:
            QWidget containing the control bar layout.
        """
        control_widget = QWidget()
        control_widget.setFixedHeight(40)
        control_layout = QHBoxLayout(control_widget)
        control_layout.setContentsMargins(10, 5, 10, 5)

        # Filter buttons - checkable toggles that update session filter state
        self.unmarked_btn = QPushButton("Unmarked")
        self.unmarked_btn.setCheckable(True)
        self.unmarked_btn.setChecked(True)  # Show unmarked by default
        self.unmarked_btn.clicked.connect(self.on_filter_toggle)

        self.keepers_btn = QPushButton("Keepers")
        self.keepers_btn.setCheckable(True)
        self.keepers_btn.setChecked(True)  # Show keepers by default
        self.keepers_btn.clicked.connect(self.on_filter_toggle)

        self.deletes_btn = QPushButton("Deletes")
        self.deletes_btn.setCheckable(True)
        self.deletes_btn.setChecked(False)  # Hide deletes by default
        self.deletes_btn.clicked.connect(self.on_filter_toggle)

        # Apply styling to make checked/unchecked state more obvious
        button_style = """
            QPushButton {
                padding: 5px 10px;
                border: 2px solid #999;
                border-radius: 4px;
                background-color: #f0f0f0;
                color: #666;
            }
            QPushButton:checked {
                background-color: #2196F3;
                color: white;
                border-color: #1976D2;
                font-weight: bold;
            }
            QPushButton:hover {
                border-color: #666;
            }
            QPushButton:checked:hover {
                background-color: #1976D2;
            }
        """
        self.unmarked_btn.setStyleSheet(button_style)
        self.keepers_btn.setStyleSheet(button_style)
        self.deletes_btn.setStyleSheet(button_style)

        control_layout.addWidget(self.unmarked_btn)
        control_layout.addWidget(self.keepers_btn)
        control_layout.addWidget(self.deletes_btn)

        # Selection indicator label (e.g., "34/113" or "34/113 · 3 selected")
        self.selection_indicator = QLabel()
        self.selection_indicator.hide()  # Hidden until selection is made
        control_layout.addWidget(self.selection_indicator)

        # Stretch to push zoom slider to the right
        control_layout.addStretch()

        # Zoom slider - adjusts thumbnail size (100-400px)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(100)
        self.zoom_slider.setMaximum(400)
        self.zoom_slider.setValue(150)
        self.zoom_slider.setFixedWidth(200)
        # Use sliderReleased to only regenerate when user finishes dragging
        # (prevents UI freeze from continuous regeneration during drag)
        self.zoom_slider.sliderReleased.connect(self.on_zoom_changed)
        control_layout.addWidget(self.zoom_slider)

        return control_widget

    def _create_thumbnail_scroll_area(self) -> QScrollArea:
        """Create the scrollable horizontal thumbnail container.

        Generates all thumbnails at once and displays them in a horizontal layout.

        Returns:
            QScrollArea containing all thumbnails.
        """
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Create container widget for thumbnails
        container = QWidget()
        self.container_layout = QHBoxLayout(container)
        self.container_layout.setContentsMargins(10, 10, 10, 10)
        self.container_layout.setSpacing(5)
        self.container_layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        # Generate and display all thumbnails
        for image_path in self.session.images:
            # Generate thumbnail
            pixmap = self.thumbnailer.generate(image_path)

            # Cache in session
            self.session.thumbnails[image_path] = pixmap

            # Create thumbnail widget with strip reference
            thumbnail_widget = ThumbnailWidget(pixmap, image_path, self.session, self)

            # Track widget for selection updates
            self.thumbnail_widgets.append(thumbnail_widget)

            # Add to layout
            self.container_layout.addWidget(thumbnail_widget)

        # Add stretch to prevent thumbnails from spreading out
        self.container_layout.addStretch()

        scroll_area.setWidget(container)
        return scroll_area

    def _update_strip_height(self) -> None:
        """Update thumbnail strip height based on current thumbnail size.

        Calculates required height as: control bar (40px) + thumbnail size + margins (20px).
        This allows the strip to dynamically resize when zoom changes.
        """
        control_bar_height = 40
        margins = 20  # 10px top + 10px bottom from container layout
        total_height = control_bar_height + self.thumbnailer.size + margins
        self.setFixedHeight(total_height)

    def _update_selection_indicator(self) -> None:
        """Update the selection indicator label based on current selection."""
        if len(self.session.selected) == 0:
            # No selection - hide indicator
            self.selection_indicator.hide()
        else:
            # Calculate position of first selected photo
            total_photos = len(self.session.images)
            first_photo_path = self.session.selected[0]

            try:
                position = self.session.images.index(first_photo_path) + 1  # 1-indexed
            except ValueError:
                position = 0  # Photo not found in session

            # Build indicator text
            if len(self.session.selected) == 1:
                indicator_text = f"{position}/{total_photos}"
            else:
                indicator_text = (
                    f"{position}/{total_photos} · {len(self.session.selected)} selected"
                )

            self.selection_indicator.setText(indicator_text)
            self.selection_indicator.show()

    def on_filter_toggle(self) -> None:
        """Handle filter button toggles.

        Updates session filter state based on button checked states,
        emits filter_changed signal, and refreshes the thumbnail display.
        """
        # Update session filter state from button states
        self.session.show_unmarked = self.unmarked_btn.isChecked()
        self.session.show_keepers = self.keepers_btn.isChecked()
        self.session.show_deletes = self.deletes_btn.isChecked()

        # Emit signal to notify listeners that filters have changed
        self.filter_changed.emit()

        # Refresh thumbnail display based on new filter state
        self.refresh_thumbnails()

    def on_zoom_changed(self) -> None:
        """Handle zoom slider changes by regenerating thumbnails at new size.

        Updates thumbnailer size and regenerates all visible thumbnails with
        updated dimensions. Preserves selection state and filter settings.

        Uses in-place widget updates when possible for better performance,
        falling back to widget recreation only when filter state has changed.

        Called when slider is released (not during drag) to prevent UI freeze.
        """
        # Show busy cursor during regeneration
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        try:
            # Get new size from slider
            value = self.zoom_slider.value()

            # Update thumbnailer size
            self.thumbnailer.set_size(value)

            # Get currently visible images based on filters
            visible_images = self.session.filtered_images()

            # Check if visible images match current widgets
            current_paths = [w.path for w in self.thumbnail_widgets]

            if current_paths == visible_images:
                # Optimized path: update widgets in place
                # This is much faster than destroying and recreating all widgets
                for widget in self.thumbnail_widgets:
                    # Generate new thumbnail at updated size
                    pixmap = self.thumbnailer.generate(widget.path)

                    # Update session cache with new size
                    self.session.thumbnails[widget.path] = pixmap

                    # Update widget in place (no widget destruction)
                    widget.regenerate_thumbnail(pixmap)
            else:
                # Filters changed - need to recreate widgets
                # Clear existing thumbnail widgets from layout
                while self.container_layout.count():
                    item = self.container_layout.takeAt(0)
                    if item.widget():
                        item.widget().deleteLater()

                self.thumbnail_widgets.clear()

                # Regenerate thumbnails at new size
                for image_path in visible_images:
                    # Generate new thumbnail at updated size
                    pixmap = self.thumbnailer.generate(image_path)

                    # Update session cache with new size
                    self.session.thumbnails[image_path] = pixmap

                    # Create new widget at new size
                    thumbnail_widget = ThumbnailWidget(pixmap, image_path, self.session, self)
                    self.thumbnail_widgets.append(thumbnail_widget)
                    self.container_layout.addWidget(thumbnail_widget)

                # Add stretch
                self.container_layout.addStretch()

            # Maintain selection indicator
            self._update_selection_indicator()

            # Update strip height to match new thumbnail size
            self._update_strip_height()
        finally:
            # Restore normal cursor
            QApplication.restoreOverrideCursor()

    def refresh_thumbnail_border(self, path: Path) -> None:
        """Refresh the border appearance for a specific thumbnail.

        Updates the thumbnail's border color to reflect its current status
        in the session (keeper, delete, or unmarked).

        Args:
            path: Path to the photo whose thumbnail border should be refreshed.
        """
        for widget in self.thumbnail_widgets:
            if widget.path == path:
                widget.update_appearance()
                break

    def on_photo_status_changed(self, path: Path) -> None:
        """Handle photo status changes, refreshing display if filtering is affected.

        When a photo's status changes, check if it should now be hidden or shown
        based on current filter settings. If so, refresh the entire display.
        Otherwise, just update the thumbnail border.

        Args:
            path: Path to the photo whose status changed.
        """
        # Check if photo is currently visible
        was_visible = path in [w.path for w in self.thumbnail_widgets]

        # Check if photo should be visible with current filters
        should_be_visible = path in self.session.filtered_images()

        # If visibility changed, refresh entire display
        if was_visible != should_be_visible:
            self.refresh_thumbnails()
        else:
            # Just update the border color
            self.refresh_thumbnail_border(path)

    def refresh_thumbnails(self) -> None:
        """Refresh thumbnail display based on current filter settings.

        Clears existing thumbnail widgets and recreates only those matching
        the current filter criteria. Preserves selection state for photos
        that remain visible after filtering.
        """
        # Get filtered images
        filtered = self.session.filtered_images()

        # Preserve selection only for still-visible images
        self.session.selected = [p for p in self.session.selected if p in filtered]

        # Clear all widgets from layout
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Clear widget tracking list
        self.thumbnail_widgets.clear()

        # Recreate thumbnails for filtered images
        for image_path in filtered:
            # Reuse cached thumbnail if available, otherwise generate
            if image_path in self.session.thumbnails:
                pixmap = self.session.thumbnails[image_path]
            else:
                pixmap = self.thumbnailer.generate(image_path)
                self.session.thumbnails[image_path] = pixmap

            # Create and add thumbnail widget
            thumbnail_widget = ThumbnailWidget(pixmap, image_path, self.session, self)
            self.thumbnail_widgets.append(thumbnail_widget)
            self.container_layout.addWidget(thumbnail_widget)

        # Add stretch to push thumbnails to the left
        self.container_layout.addStretch()

        # Update selection indicator
        self._update_selection_indicator()
