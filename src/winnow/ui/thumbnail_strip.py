"""ThumbnailStrip widget for displaying photo thumbnails.

This module provides the bottom thumbnail strip widget showing all photos in the session.
Currently a placeholder, will be extended to show scrollable thumbnails with selection handling.
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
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

    Displays all photos in a scrollable horizontal strip with:
    - Control bar with filter buttons and zoom slider (placeholders for future tasks)
    - Scrollable horizontal thumbnail grid
    - Status borders (blue=selected, green=keeper, red=delete, gray=unmarked)
    - Selection change signal emission (click handling to be added in future task)
    """

    # Signal emitted when selection changes (list of selected Paths)
    selection_changed = Signal(list)

    def __init__(self, session: Session, thumbnailer: Thumbnailer) -> None:
        """Initialize the ThumbnailStrip with session and thumbnailer.

        Args:
            session: Session object containing images and state.
            thumbnailer: Thumbnailer instance for generating thumbnails.
        """
        super().__init__()

        self.session = session
        self.thumbnailer = thumbnailer

        # Set fixed height as specified in task requirements
        self.setFixedHeight(220)

        # Main vertical layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Create control bar (~40px height)
        control_bar = self._create_control_bar()
        main_layout.addWidget(control_bar)

        # Create scrollable thumbnail container (~180px height)
        scroll_area = self._create_thumbnail_scroll_area()
        main_layout.addWidget(scroll_area)

    def _create_control_bar(self) -> QWidget:
        """Create the control bar with filter buttons and zoom slider.

        Returns:
            QWidget containing the control bar layout.
        """
        control_widget = QWidget()
        control_widget.setFixedHeight(40)
        control_layout = QHBoxLayout(control_widget)
        control_layout.setContentsMargins(10, 5, 10, 5)

        # Filter buttons (disabled placeholders - will be functional in future task)
        unmarked_btn = QPushButton("Unmarked")
        unmarked_btn.setEnabled(False)
        keepers_btn = QPushButton("Keepers")
        keepers_btn.setEnabled(False)
        deletes_btn = QPushButton("Deletes")
        deletes_btn.setEnabled(False)

        control_layout.addWidget(unmarked_btn)
        control_layout.addWidget(keepers_btn)
        control_layout.addWidget(deletes_btn)

        # Stretch to push zoom slider to the right
        control_layout.addStretch()

        # Zoom slider (disabled placeholder - will be functional in future task)
        zoom_slider = QSlider(Qt.Orientation.Horizontal)
        zoom_slider.setMinimum(100)
        zoom_slider.setMaximum(400)
        zoom_slider.setValue(150)
        zoom_slider.setFixedWidth(200)
        zoom_slider.setEnabled(False)
        control_layout.addWidget(zoom_slider)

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
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(10, 10, 10, 10)
        container_layout.setSpacing(5)
        container_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Generate and display all thumbnails
        for image_path in self.session.images:
            # Generate thumbnail
            pixmap = self.thumbnailer.generate(image_path)

            # Cache in session
            self.session.thumbnails[image_path] = pixmap

            # Create thumbnail widget
            thumbnail_widget = ThumbnailWidget(pixmap, image_path, self.session)

            # Add to layout
            container_layout.addWidget(thumbnail_widget)

        # Add stretch to prevent thumbnails from spreading out
        container_layout.addStretch()

        scroll_area.setWidget(container)
        return scroll_area
