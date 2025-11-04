"""ImageWidget module for displaying zoomable/pannable photos with status overlay.

This module provides the core image viewing functionality with zoom and pan controls,
plus a status overlay for marking photos as keeper/delete/unmarked.
"""

from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QImage, QMouseEvent, QPixmap, QWheelEvent
from PySide6.QtWidgets import (
    QGestureEvent,
    QHBoxLayout,
    QLabel,
    QPinchGesture,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from winnow.core.session import PhotoStatus, Session


class ImageWidget(QWidget):
    """Zoomable/pannable image viewer with status overlay.

    Displays a full-resolution image with mouse wheel zoom (0.1x to 10x range)
    and click-and-drag pan functionality. At 1.0x zoom, the image fits the widget
    while maintaining aspect ratio.

    Coordinate System:
        - zoom_level: Multiplier of original image size (e.g., 2.0 = 200% of original)
        - pan_offset: Position in ORIGINAL image pixels (not scaled)
        - During rendering, pan_offset is multiplied by zoom_level to get scaled position
        - This makes pan_offset independent of viewport size changes

    When synchronized=True, emits zoom_changed and pan_changed signals for
    coordinating multiple viewers in comparison mode.

    Signals:
        zoom_changed(float): Emitted when zoom level changes (if synchronized)
        pan_changed(int, int): Emitted when pan offset changes (if synchronized)
        remove_from_comparison: Emitted when Ctrl+click to remove from comparison
    """

    zoom_changed = Signal(float)
    pan_changed = Signal(int, int)
    remove_from_comparison = Signal()

    def __init__(
        self,
        path: Path,
        session: Session,
        synchronized: bool = False,
        fixed_size: QSize | None = None,
    ) -> None:
        """Initialize the ImageWidget.

        Args:
            path: Path to the image file to display.
            session: Session object for status tracking.
            synchronized: If True, emit signals for zoom/pan synchronization.
            fixed_size: If provided, constrain display to this uniform size.
        """
        super().__init__()
        self.path = path
        self.session = session
        self.synchronized = synchronized
        self.fixed_size = fixed_size

        # Zoom/pan state
        self.zoom_level = 1.0
        self.pan_offset = QPoint(0, 0)  # Synchronized pan offset (shared across images)
        self.individual_pan_offset = QPoint(0, 0)  # Individual pan offset (this image only)
        self.last_mouse_pos: QPoint | None = None
        self.is_shift_panning = False  # Track if currently shift-panning
        self.is_ctrl_click = False  # Track if Ctrl was pressed on mouse down

        # Scaled image cache - prevents re-scaling on every pan
        self.scaled_pixmap_cache: QPixmap | None = None
        self.cached_zoom_level: float | None = None

        # Load full-resolution image (from cache if available, otherwise from disk)
        self.original_pixmap = self.load_full_image()

        # Load pre-generated zoom pyramid from cache (generated during initial load)
        # Falls back to empty dict if not available (will generate on-demand)
        self.zoom_pyramid = self.session.get_zoom_pyramid(self.path) or {}

        # Build UI
        self.setup_ui()

        # Enable pinch gesture for trackpad support
        self.grabGesture(Qt.GestureType.PinchGesture)

        # Initial display
        self.update_display()

    def load_full_image(self) -> QPixmap:
        """Load full-resolution image from cache or disk with EXIF orientation applied.

        First attempts to load from the session's image cache for instant access.
        Falls back to loading from disk if cache is not available.

        Returns:
            QPixmap containing the full-resolution image with correct orientation.
        """
        # Try to load from cache first
        cached_pixmap = self.session.get_full_image(self.path)
        if cached_pixmap is not None:
            return cached_pixmap

        # Cache miss or not initialized - load from disk
        try:
            # Open image with PIL to handle EXIF orientation
            img = Image.open(self.path)

            # Apply EXIF orientation to rotate image correctly
            img = ImageOps.exif_transpose(img) or img

            # Convert to RGB if needed (handles RGBA, grayscale, etc.)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            # Convert PIL Image to QPixmap
            img_bytes = img.tobytes("raw", img.mode)

            # Select appropriate QImage format
            qimage_format = QImage.Format_RGB888 if img.mode == "RGB" else QImage.Format_RGBA8888

            # Calculate bytes per line
            bytes_per_line = img.width * len(img.getbands())

            qimage = QImage(
                img_bytes,
                img.width,
                img.height,
                bytes_per_line,
                qimage_format,
            )

            return QPixmap.fromImage(qimage)

        except Exception:
            # Fallback to Qt's loader if PIL fails
            return QPixmap(str(self.path))

    def setup_ui(self) -> None:
        """Build the widget UI with image label and status overlay."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Image display label
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Enable clipping so zoomed images don't expand the widget
        self.image_label.setScaledContents(False)
        # Set maximum size policy to prevent expansion
        from PySide6.QtWidgets import QSizePolicy

        self.image_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        layout.addWidget(self.image_label)

        # Status overlay (positioned at top-left)
        self.overlay = StatusOverlay(self.path, self.session)
        self.overlay.setParent(self)
        self.overlay.move(10, 10)
        self.overlay.raise_()
        self.overlay.status_changed.connect(self.on_status_changed)

    def update_display(self) -> None:
        """Update the displayed image based on current zoom and pan state.

        PERFORMANCE OPTIMIZED: Caches the scaled image to avoid re-scaling on every pan.
        - At zoom_level 1.0: fits image to widget, uses SmoothTransformation
        - At other zoom levels: scales once and caches, reuses cache for panning
        - Only re-scales when zoom level changes

        If fixed_size is set, constrains the image to fit within that uniform size,
        ensuring all images in a grid have the same display dimensions.
        """
        # Determine the target size to fit within
        target_size = self.fixed_size if self.fixed_size is not None else self.size()

        if self.zoom_level == 1.0:
            # Fit to target size - use SmoothTransformation for initial fit
            # (only done once, not during interactive zoom)
            scaled = self.original_pixmap.scaled(
                target_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Reset cache since we're at fit-to-widget mode
            self.scaled_pixmap_cache = None
            self.cached_zoom_level = None
            self.image_label.setPixmap(scaled)
        else:
            # Check if we need to re-scale (zoom level changed)
            if self.cached_zoom_level != self.zoom_level:
                # Try to use pre-cached zoom pyramid first (instant + high quality!)
                if self.zoom_level in self.zoom_pyramid:
                    self.scaled_pixmap_cache = self.zoom_pyramid[self.zoom_level]
                else:
                    # Not in pyramid, scale on-demand with FastTransformation
                    new_size = self.original_pixmap.size() * self.zoom_level
                    self.scaled_pixmap_cache = self.original_pixmap.scaled(
                        new_size,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.FastTransformation,
                    )
                self.cached_zoom_level = self.zoom_level

            # Use cached scaled image for display (FAST - no scaling!)
            scaled = self.scaled_pixmap_cache

            # When zoomed, crop the cached pixmap to viewport
            # This is MUCH faster than scaling because we're just copying pixels
            if scaled.width() > target_size.width() or scaled.height() > target_size.height():
                from PySide6.QtCore import QRect

                # Convert pan offset from original-image space to scaled-image space
                # pan_offset is in original image pixels, multiply by zoom to get scaled pixels
                total_pan_x_original = self.pan_offset.x() + self.individual_pan_offset.x()
                total_pan_y_original = self.pan_offset.y() + self.individual_pan_offset.y()
                total_pan_x_scaled = total_pan_x_original * self.zoom_level
                total_pan_y_scaled = total_pan_y_original * self.zoom_level
                center_x = scaled.width() // 2 - total_pan_x_scaled
                center_y = scaled.height() // 2 - total_pan_y_scaled

                # Crop rectangle
                crop_x = max(0, center_x - target_size.width() // 2)
                crop_y = max(0, center_y - target_size.height() // 2)
                crop_width = min(target_size.width(), scaled.width() - crop_x)
                crop_height = min(target_size.height(), scaled.height() - crop_y)

                # Crop the cached pixmap (FAST operation)
                displayed = scaled.copy(QRect(crop_x, crop_y, crop_width, crop_height))
                self.image_label.setPixmap(displayed)
            else:
                # Scaled image fits in viewport, display directly
                self.image_label.setPixmap(scaled)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        """Handle mouse wheel for zoom.

        Scroll up zooms in to next stop, scroll down zooms out to previous stop.
        Uses standard zoom stops: 10%, 25%, 33%, 50%, 67%, 75%, 100%, 150%, 200%, 300%, 400%

        The zoom is centered on the mouse cursor position, keeping the point under
        the cursor fixed as the zoom changes.

        Args:
            event: The wheel event containing scroll direction and position.
        """
        # Standard zoom stops (as percentages)
        zoom_stops = [10, 25, 33, 50, 67, 75, 100, 150, 200, 300, 400]

        # Get current zoom as percentage
        current_percentage = int(self.zoom_level * 100)

        # Determine zoom direction
        delta = event.angleDelta().y()
        direction = 1 if delta > 0 else -1

        # Find next zoom stop
        if direction > 0:
            # Zoom in: find next higher stop
            new_zoom = zoom_stops[-1] / 100.0  # Default to max
            for stop in zoom_stops:
                if stop > current_percentage:
                    new_zoom = stop / 100.0
                    break
        else:
            # Zoom out: find next lower stop
            new_zoom = zoom_stops[0] / 100.0  # Default to min
            for stop in reversed(zoom_stops):
                if stop < current_percentage:
                    new_zoom = stop / 100.0
                    break

        # Adjust pan offset to keep point under mouse cursor fixed during zoom
        # With original-image coordinates, we convert mouse position to original coords
        old_zoom = self.zoom_level
        if old_zoom != new_zoom and old_zoom > 0:
            # Get mouse position relative to widget center
            target_size = self.fixed_size if self.fixed_size is not None else self.size()
            mouse_pos = event.position()  # Mouse position in widget coordinates
            mouse_offset_x = mouse_pos.x() - (target_size.width() / 2)
            mouse_offset_y = mouse_pos.y() - (target_size.height() / 2)

            # Convert mouse viewport offset to original-image offset at old zoom
            mouse_in_original_x = mouse_offset_x / old_zoom
            mouse_in_original_y = mouse_offset_y / old_zoom

            # Adjust pan to keep the same point under the mouse
            # The point under mouse = pan_offset + mouse_in_original
            # This should remain constant, so we adjust pan by the change in mouse position
            delta_x = mouse_in_original_x - (mouse_offset_x / new_zoom)
            delta_y = mouse_in_original_y - (mouse_offset_y / new_zoom)

            from PySide6.QtCore import QPoint

            self.pan_offset = QPoint(
                int(self.pan_offset.x() + delta_x), int(self.pan_offset.y() + delta_y)
            )

            # Emit pan change signal if synchronized
            if self.synchronized:
                self.pan_changed.emit(self.pan_offset.x(), self.pan_offset.y())

        self.set_zoom(new_zoom, emit_signal=True)

    def event(self, event: QEvent) -> bool:  # noqa: N802
        """Override event() to intercept gesture events.

        Args:
            event: The event to process.

        Returns:
            True if the event was handled, False otherwise.
        """
        if event.type() == QEvent.Type.Gesture:
            return self.gestureEvent(event)
        return super().event(event)

    def gestureEvent(self, event: QGestureEvent) -> bool:  # noqa: N802
        """Handle gesture events for pinch-to-zoom.

        Args:
            event: The gesture event to process.

        Returns:
            True if the gesture was handled, False otherwise.
        """
        gesture = event.gesture(Qt.GestureType.PinchGesture)
        if gesture:
            return self.pinch_triggered(gesture)
        return False

    def pinch_triggered(self, gesture: QPinchGesture) -> bool:
        """Handle pinch gesture for trackpad zoom.

        Args:
            gesture: The pinch gesture containing scale and center point.

        Returns:
            True if the gesture was handled.
        """
        if gesture.state() == Qt.GestureState.GestureUpdated:
            # Get scale factor (relative change since last update)
            scale_factor = gesture.scaleFactor()

            # Calculate new zoom level
            new_zoom = self.zoom_level * scale_factor

            # Standard zoom stops (as percentages)
            zoom_stops = [0.10, 0.25, 0.33, 0.50, 0.67, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]

            # Snap to nearest zoom stop for cleaner feel
            new_zoom = min(zoom_stops, key=lambda x: abs(x - new_zoom))

            # Clamp to valid range
            new_zoom = max(0.10, min(4.0, new_zoom))

            # Adjust pan offset to keep pinch center fixed during zoom
            # With original-image coordinates, we convert pinch center to original coords
            old_zoom = self.zoom_level
            if old_zoom != new_zoom and old_zoom > 0:
                # Get pinch center position relative to widget center
                target_size = self.fixed_size if self.fixed_size is not None else self.size()
                center_point = gesture.centerPoint()
                center_offset_x = center_point.x() - (target_size.width() / 2)
                center_offset_y = center_point.y() - (target_size.height() / 2)

                # Convert pinch center viewport offset to original-image offset at old zoom
                center_in_original_x = center_offset_x / old_zoom
                center_in_original_y = center_offset_y / old_zoom

                # Adjust pan to keep the same point under the pinch center
                delta_x = center_in_original_x - (center_offset_x / new_zoom)
                delta_y = center_in_original_y - (center_offset_y / new_zoom)

                self.pan_offset = QPoint(
                    int(self.pan_offset.x() + delta_x), int(self.pan_offset.y() + delta_y)
                )

                # Emit pan change signal if synchronized
                if self.synchronized:
                    self.pan_changed.emit(self.pan_offset.x(), self.pan_offset.y())

            self.set_zoom(new_zoom, emit_signal=True)

        return True

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Start panning on left button press.

        Special behaviors:
        - Ctrl+click: Remove from comparison (no panning)
        - Shift+drag: Pan only this image (individual pan offset)
        - Normal drag: Pan all synchronized images together

        Args:
            event: The mouse event containing button and position info.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            # Check for Ctrl modifier (for removal from comparison)
            self.is_ctrl_click = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)

            # If Ctrl is pressed, don't start panning
            if self.is_ctrl_click:
                return

            self.last_mouse_pos = event.pos()
            # Check if Shift key is pressed for individual panning
            self.is_shift_panning = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Handle panning during mouse drag.

        If Shift key was pressed on mouse down, pan only this image individually.
        Otherwise, pan all synchronized images together.

        Args:
            event: The mouse event containing current position.
        """
        if self.last_mouse_pos is not None:
            delta = event.pos() - self.last_mouse_pos
            self.last_mouse_pos = event.pos()

            # Convert viewport delta to original-image delta
            # pan_offset is in original image pixels, so divide by zoom
            delta_in_original_x = delta.x() / self.zoom_level
            delta_in_original_y = delta.y() / self.zoom_level

            if self.is_shift_panning:
                # Shift panning: update individual offset only (no sync signal)
                self.individual_pan_offset += QPoint(
                    int(delta_in_original_x), int(delta_in_original_y)
                )
            else:
                # Normal panning: update synchronized offset
                self.pan_offset += QPoint(int(delta_in_original_x), int(delta_in_original_y))
                if self.synchronized:
                    self.pan_changed.emit(self.pan_offset.x(), self.pan_offset.y())

            self.update_display()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        """Stop panning on left button release.

        If Ctrl was pressed on mouse down, emit signal to remove from comparison.

        Args:
            event: The mouse event containing button info.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            # If this was a Ctrl+click, emit removal signal
            if self.is_ctrl_click:
                self.remove_from_comparison.emit()
                self.is_ctrl_click = False
                return

            self.last_mouse_pos = None
            self.is_shift_panning = False

    def set_zoom(self, zoom_level: float, emit_signal: bool = True) -> None:
        """Set zoom level programmatically.

        Used for synchronization - allows setting zoom without re-emitting signals.

        Args:
            zoom_level: New zoom level (0.1 to 4.0).
            emit_signal: If True, emit zoom_changed signal (if synchronized).
        """
        self.zoom_level = zoom_level
        self.update_display()

        if emit_signal and self.synchronized:
            self.zoom_changed.emit(zoom_level)

    def set_pan(self, offset_x: int, offset_y: int, emit_signal: bool = True) -> None:
        """Set pan offset programmatically.

        Used for synchronization - allows setting pan without re-emitting signals.

        Args:
            offset_x: Horizontal pan offset in pixels.
            offset_y: Vertical pan offset in pixels.
            emit_signal: If True, emit pan_changed signal (if synchronized).
        """
        self.pan_offset = QPoint(offset_x, offset_y)
        self.update_display()

        if emit_signal and self.synchronized:
            self.pan_changed.emit(offset_x, offset_y)

    def on_status_changed(self) -> None:
        """Handle status change from overlay buttons.

        Updates the overlay appearance to reflect the new status.
        """
        self.overlay.update_appearance()

    def resizeEvent(self, event) -> None:  # noqa: N802, ANN001
        """Handle widget resize.

        Updates display to fit the new widget size.

        Args:
            event: The resize event.
        """
        super().resizeEvent(event)
        self.update_display()


class StatusOverlay(QWidget):
    """Semi-transparent overlay widget with status marking buttons.

    Displays three buttons (K=keeper, D=delete, X=clear) in the top-left corner
    of the image for quick status marking. The active button is highlighted
    with a colored background.

    Signals:
        status_changed(): Emitted when the photo status changes.
    """

    status_changed = Signal()

    def __init__(self, path: Path, session: Session) -> None:
        """Initialize the StatusOverlay.

        Args:
            path: Path to the photo this overlay controls.
            session: Session object for status tracking.
        """
        super().__init__()
        self.path = path
        self.session = session

        self.setup_ui()
        self.update_appearance()

    def setup_ui(self) -> None:
        """Build the overlay UI with three status buttons."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Keeper button
        self.btn_keeper = QPushButton("K")
        self.btn_keeper.setFixedSize(30, 30)
        self.btn_keeper.clicked.connect(self.mark_keeper)

        # Delete button
        self.btn_delete = QPushButton("D")
        self.btn_delete.setFixedSize(30, 30)
        self.btn_delete.clicked.connect(self.mark_delete)

        # Clear button
        self.btn_clear = QPushButton("X")
        self.btn_clear.setFixedSize(30, 30)
        self.btn_clear.clicked.connect(self.clear_status)

        layout.addWidget(self.btn_keeper)
        layout.addWidget(self.btn_delete)
        layout.addWidget(self.btn_clear)

        # Set fixed size for the overlay to ensure background renders correctly
        self.setFixedSize(110, 40)

        # Semi-transparent background with styled buttons
        self.setStyleSheet("""
            StatusOverlay {
                background-color: rgba(0, 0, 0, 150);
                border-radius: 5px;
            }
            QPushButton {
                background-color: white;
                border: none;
                border-radius: 3px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)

    def mark_keeper(self) -> None:
        """Mark photo as keeper."""
        self.session.set_status(self.path, PhotoStatus.KEEPER)
        self.status_changed.emit()
        self.update_appearance()

    def mark_delete(self) -> None:
        """Mark photo as delete."""
        self.session.set_status(self.path, PhotoStatus.DELETE)
        self.status_changed.emit()
        self.update_appearance()

    def clear_status(self) -> None:
        """Clear status (set to unmarked)."""
        self.session.set_status(self.path, PhotoStatus.UNMARKED)
        self.status_changed.emit()
        self.update_appearance()

    def update_appearance(self) -> None:
        """Update button appearance based on current photo status.

        Highlights the active button with a colored background:
        - Keeper: green (#4CAF50)
        - Delete: red (#F44336)
        - Unmarked: default white
        """
        status = self.session.get_status(self.path)

        # Default button style (white background)
        default_style = """
            background-color: white;
            border: none;
            border-radius: 3px;
            font-weight: bold;
            color: black;
        """

        if status == PhotoStatus.KEEPER:
            self.btn_keeper.setStyleSheet(
                "background-color: #4CAF50; color: white; border: none; "
                "border-radius: 3px; font-weight: bold;"
            )
            self.btn_delete.setStyleSheet(default_style)
            self.btn_clear.setStyleSheet(default_style)
        elif status == PhotoStatus.DELETE:
            self.btn_delete.setStyleSheet(
                "background-color: #F44336; color: white; border: none; "
                "border-radius: 3px; font-weight: bold;"
            )
            self.btn_keeper.setStyleSheet(default_style)
            self.btn_clear.setStyleSheet(default_style)
        else:  # UNMARKED
            self.btn_keeper.setStyleSheet(default_style)
            self.btn_delete.setStyleSheet(default_style)
            self.btn_clear.setStyleSheet(default_style)
