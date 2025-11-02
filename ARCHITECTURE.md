# Winnow Architecture

## Overview

Winnow is a focused photo culling application for photographers. It provides a
simple two-area interface: a persistent thumbnail strip at the bottom and an
adaptive main viewing area that shows 1 or more photos depending on selection.

## Core Principles

- **Ephemeral state**: Nothing persists between sessions
- **Progressive loading**: Show UI fast, load thumbnails in background
- **Adaptive UI**: Viewing area automatically adapts to selection count
- **Performance focused**: Smooth zoom/pan, responsive selection changes

## Application Architecture

### High-Level Structure

```text
┌─────────────────────────────────────────────────────────┐
│                  Main Viewing Area                      │
│                                                         │
│  • 0 selected: Empty state or welcome message          │
│  • 1 selected: Single large photo view                 │
│  • 2+ selected: Comparison grid (synchronized pan/zoom)│
│                                                         │
├─────────────────────────────────────────────────────────┤
│ [Filter] [Zoom] │ [Thumb] [Thumb] [Thumb] ... >>>     │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Component Hierarchy

```text
QApplication
└── MainWindow
    ├── ViewingArea (main display)
    │   ├── ImageWidget (1 or more, depending on selection)
    │   └── SynchronizedViewController (manages zoom/pan sync)
    └── ThumbnailStrip (bottom fixed-height area)
        ├── FilterControls (show/hide states)
        ├── ZoomControls (thumbnail size)
        └── ThumbnailGrid (scrollable, horizontal)
```

## Core Components

### 1. Session State (`core/session.py`)

**Purpose**: Central state management for the application session.

```python
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum

class PhotoStatus(Enum):
    UNMARKED = "unmarked"
    KEEPER = "keeper"
    DELETE = "delete"

@dataclass
class Session:
    """All session state - nothing persists between runs."""

    directory: Path
    images: list[Path]  # All JPEGs found in directory

    # Photo status tracking
    keepers: set[Path] = field(default_factory=set)
    deletes: set[Path] = field(default_factory=set)

    # UI state
    selected: list[Path] = field(default_factory=list)

    # Filter state
    show_unmarked: bool = True
    show_keepers: bool = True
    show_deletes: bool = True

    # Thumbnail cache (in-memory only)
    thumbnails: dict[Path, QPixmap] = field(default_factory=dict)

    def get_status(self, path: Path) -> PhotoStatus:
        """Get the status of a photo."""
        if path in self.deletes:
            return PhotoStatus.DELETE
        if path in self.keepers:
            return PhotoStatus.KEEPER
        return PhotoStatus.UNMARKED

    def set_status(self, path: Path, status: PhotoStatus):
        """Set the status of a photo."""
        # Remove from other sets
        self.keepers.discard(path)
        self.deletes.discard(path)

        # Add to appropriate set
        if status == PhotoStatus.KEEPER:
            self.keepers.add(path)
        elif status == PhotoStatus.DELETE:
            self.deletes.add(path)

    def filtered_images(self) -> list[Path]:
        """Return images matching current filter settings."""
        result = []
        for img in self.images:
            status = self.get_status(img)

            if status == PhotoStatus.DELETE and not self.show_deletes:
                continue
            if status == PhotoStatus.KEEPER and not self.show_keepers:
                continue
            if status == PhotoStatus.UNMARKED and not self.show_unmarked:
                continue

            result.append(img)
        return result

    def count_deletes(self) -> int:
        """Count photos marked for deletion."""
        return len(self.deletes)
```

### 2. Scanner (`core/scanner.py`)

**Purpose**: Find all JPEG files in a directory.

```python
from pathlib import Path

class Scanner:
    """Find JPEG images in a directory."""

    JPEG_EXTENSIONS = {'.jpg', '.jpeg', '.JPG', '.JPEG'}

    def __init__(self, directory: Path):
        self.directory = directory

    def find_images(self) -> list[Path]:
        """Find all JPEG files in directory (non-recursive)."""
        images = []

        for file in self.directory.iterdir():
            if file.is_file() and file.suffix in self.JPEG_EXTENSIONS:
                images.append(file)

        # Sort by filename for predictable order
        return sorted(images)
```

### 3. Thumbnailer (`core/thumbnailer.py`)

**Purpose**: Generate thumbnails from JPEG files. No caching to disk.

```python
from pathlib import Path
from PIL import Image
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt

class Thumbnailer:
    """Generate thumbnails from JPEG images."""

    def __init__(self, size: int = 150):
        self.size = size

    def generate(self, image_path: Path) -> QPixmap:
        """
        Generate a thumbnail for the given image.

        Returns a QPixmap suitable for display in Qt.
        This is relatively fast (~20ms per image).
        """
        try:
            # Open with Pillow
            img = Image.open(image_path)

            # Generate thumbnail (maintains aspect ratio)
            img.thumbnail((self.size, self.size), Image.Resampling.LANCZOS)

            # Convert to QPixmap
            # Convert PIL Image to bytes, then to QImage, then to QPixmap
            img_bytes = img.tobytes("raw", img.mode)
            qimage = QImage(
                img_bytes,
                img.width,
                img.height,
                QImage.Format_RGB888 if img.mode == 'RGB' else QImage.Format_RGBA8888
            )

            return QPixmap.fromImage(qimage)

        except Exception as e:
            # Return a blank pixmap on error
            return QPixmap(self.size, self.size)

    def set_size(self, size: int):
        """Change thumbnail size (for zoom feature)."""
        self.size = size
```

### 4. Main Window (`ui/main_window.py`)

**Purpose**: Application container, orchestrates all components.

```python
from pathlib import Path
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget, QMessageBox
from PySide6.QtCore import Qt

class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, directory: Path):
        super().__init__()

        # Initialize session
        scanner = Scanner(directory)
        images = scanner.find_images()
        self.session = Session(directory=directory, images=images)

        # UI Components
        self.viewing_area = ViewingArea(self.session)
        self.thumbnail_strip = ThumbnailStrip(self.session)

        # Layout
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.viewing_area, stretch=1)
        layout.addWidget(self.thumbnail_strip)

        self.setCentralWidget(central)

        # Connect signals
        self.thumbnail_strip.selection_changed.connect(
            self.on_selection_changed
        )
        self.thumbnail_strip.filter_changed.connect(
            self.on_filter_changed
        )

        # Window setup
        self.setWindowTitle(f"Winnow - {directory.name}")
        self.resize(1400, 900)

        # Start progressive thumbnail loading
        self.thumbnail_strip.start_loading()

    def on_selection_changed(self, selected: list[Path]):
        """Handle selection changes from thumbnail strip."""
        self.session.selected = selected
        self.viewing_area.set_images(selected)

    def on_filter_changed(self):
        """Handle filter changes."""
        self.thumbnail_strip.refresh_thumbnails()

    def closeEvent(self, event):
        """Handle window close - prompt for deletion."""
        delete_count = self.session.count_deletes()

        if delete_count == 0:
            event.accept()
            return

        # Prompt user
        reply = QMessageBox.question(
            self,
            "Delete Files?",
            f"Delete {delete_count} marked file(s)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.delete_marked_files()

        event.accept()

    def delete_marked_files(self):
        """Delete all files marked for deletion."""
        for path in self.session.deletes:
            try:
                path.unlink()
            except Exception as e:
                print(f"Failed to delete {path}: {e}")
```

### 5. Thumbnail Strip (`ui/thumbnail_strip.py`)

**Purpose**: Bottom horizontal strip with filters, zoom, and thumbnails.

```python
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QScrollArea,
    QPushButton, QSlider, QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPixmap

class ThumbnailStrip(QWidget):
    """Horizontal thumbnail strip with filters and zoom controls."""

    selection_changed = Signal(list)  # Emits list[Path]
    filter_changed = Signal()

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.thumbnailer = Thumbnailer(size=150)
        self.selected_paths = []

        # Fixed height for the entire strip
        self.setFixedHeight(220)

        self.setup_ui()

    def setup_ui(self):
        """Build the UI layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Top row: filters and zoom controls
        controls = QHBoxLayout()

        # Filter buttons
        controls.addWidget(QLabel("Show:"))
        self.btn_unmarked = QPushButton("Unmarked")
        self.btn_unmarked.setCheckable(True)
        self.btn_unmarked.setChecked(True)
        self.btn_unmarked.clicked.connect(self.on_filter_toggle)

        self.btn_keepers = QPushButton("Keepers")
        self.btn_keepers.setCheckable(True)
        self.btn_keepers.setChecked(True)
        self.btn_keepers.clicked.connect(self.on_filter_toggle)

        self.btn_deletes = QPushButton("Deletes")
        self.btn_deletes.setCheckable(True)
        self.btn_deletes.setChecked(True)
        self.btn_deletes.clicked.connect(self.on_filter_toggle)

        controls.addWidget(self.btn_unmarked)
        controls.addWidget(self.btn_keepers)
        controls.addWidget(self.btn_deletes)

        controls.addSpacing(20)

        # Zoom slider
        controls.addWidget(QLabel("Size:"))
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(100, 400)
        self.zoom_slider.setValue(150)
        self.zoom_slider.setMaximumWidth(150)
        self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
        controls.addWidget(self.zoom_slider)

        controls.addStretch()

        layout.addLayout(controls)

        # Bottom row: scrollable thumbnail grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.thumbnail_container = QWidget()
        self.thumbnail_layout = QHBoxLayout(self.thumbnail_container)
        self.thumbnail_layout.setSpacing(5)
        self.thumbnail_layout.setContentsMargins(0, 0, 0, 0)
        self.thumbnail_layout.addStretch()

        self.scroll_area.setWidget(self.thumbnail_container)
        layout.addWidget(self.scroll_area)

        self.thumbnail_widgets = []

    def start_loading(self):
        """Start progressive thumbnail loading."""
        self.load_index = 0
        self.images_to_load = self.session.filtered_images()

        # Load first batch immediately (first 50)
        self.load_next_batch(50)

        # Set up timer for background loading
        self.load_timer = QTimer()
        self.load_timer.timeout.connect(lambda: self.load_next_batch(10))
        self.load_timer.start(100)  # Load 10 more every 100ms

    def load_next_batch(self, count: int):
        """Load next batch of thumbnails."""
        end_index = min(self.load_index + count, len(self.images_to_load))

        for i in range(self.load_index, end_index):
            path = self.images_to_load[i]
            self.create_thumbnail_widget(path)

        self.load_index = end_index

        # Stop timer when done
        if self.load_index >= len(self.images_to_load):
            self.load_timer.stop()

    def create_thumbnail_widget(self, path: Path):
        """Create a single thumbnail widget."""
        widget = ThumbnailWidget(path, self.session, self.thumbnailer)
        widget.clicked.connect(self.on_thumbnail_clicked)

        # Insert before the stretch at the end
        self.thumbnail_layout.insertWidget(
            len(self.thumbnail_widgets),
            widget
        )
        self.thumbnail_widgets.append(widget)

    def on_thumbnail_clicked(self, path: Path, ctrl_pressed: bool):
        """Handle thumbnail click."""
        if ctrl_pressed:
            # Multi-select
            if path in self.selected_paths:
                self.selected_paths.remove(path)
            else:
                self.selected_paths.append(path)
        else:
            # Single select
            self.selected_paths = [path]

        # Update visual selection state
        for widget in self.thumbnail_widgets:
            widget.set_selected(widget.path in self.selected_paths)

        self.selection_changed.emit(self.selected_paths)

    def on_filter_toggle(self):
        """Handle filter button toggles."""
        self.session.show_unmarked = self.btn_unmarked.isChecked()
        self.session.show_keepers = self.btn_keepers.isChecked()
        self.session.show_deletes = self.btn_deletes.isChecked()

        self.filter_changed.emit()
        self.refresh_thumbnails()

    def on_zoom_changed(self, value: int):
        """Handle thumbnail zoom slider."""
        self.thumbnailer.set_size(value)

        # Regenerate all thumbnails at new size
        for widget in self.thumbnail_widgets:
            widget.regenerate_thumbnail()

    def refresh_thumbnails(self):
        """Rebuild thumbnail list based on current filter."""
        # Clear existing
        for widget in self.thumbnail_widgets:
            widget.deleteLater()
        self.thumbnail_widgets.clear()

        # Restart loading with filtered list
        self.start_loading()


class ThumbnailWidget(QWidget):
    """Single thumbnail with status indicator."""

    clicked = Signal(Path, bool)  # path, ctrl_pressed

    def __init__(self, path: Path, session: Session, thumbnailer: Thumbnailer):
        super().__init__()
        self.path = path
        self.session = session
        self.thumbnailer = thumbnailer
        self.is_selected = False

        self.setup_ui()
        self.load_thumbnail()

    def setup_ui(self):
        """Build widget UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        # Thumbnail area
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setFixedSize(
            self.thumbnailer.size + 4,
            self.thumbnailer.size + 4
        )

        # Show filename while loading
        self.label.setText(self.path.name)

        layout.addWidget(self.label)

        # Status indicator (colored border)
        self.update_border()

    def load_thumbnail(self):
        """Load the actual thumbnail."""
        pixmap = self.thumbnailer.generate(self.path)
        self.session.thumbnails[self.path] = pixmap
        self.label.setPixmap(pixmap)

    def regenerate_thumbnail(self):
        """Regenerate thumbnail at new size."""
        self.label.setFixedSize(
            self.thumbnailer.size + 4,
            self.thumbnailer.size + 4
        )
        self.load_thumbnail()

    def update_border(self):
        """Update border color based on status."""
        status = self.session.get_status(self.path)

        if self.is_selected:
            border_color = "#2196F3"  # Blue for selected
            border_width = 3
        elif status == PhotoStatus.KEEPER:
            border_color = "#4CAF50"  # Green for keeper
            border_width = 2
        elif status == PhotoStatus.DELETE:
            border_color = "#F44336"  # Red for delete
            border_width = 2
        else:
            border_color = "#CCCCCC"  # Gray for unmarked
            border_width = 1

        self.setStyleSheet(
            f"ThumbnailWidget {{ border: {border_width}px solid {border_color}; }}"
        )

    def set_selected(self, selected: bool):
        """Update selection state."""
        self.is_selected = selected
        self.update_border()

    def mousePressEvent(self, event):
        """Handle mouse clicks."""
        ctrl_pressed = event.modifiers() & Qt.ControlModifier
        self.clicked.emit(self.path, bool(ctrl_pressed))
```

### 6. Viewing Area (`ui/viewing_area.py`)

**Purpose**: Main display area that adapts to 1 or N photos.

```python
from PySide6.QtWidgets import QWidget, QGridLayout, QLabel
from PySide6.QtCore import Qt

class ViewingArea(QWidget):
    """Main viewing area - shows 1 or more photos."""

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.image_widgets = []

        self.layout = QGridLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2)

        # Synchronized zoom/pan controller
        self.sync_controller = SynchronizedViewController()

        # Empty state
        self.empty_label = QLabel("Select photos from thumbnails below")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.empty_label)

    def set_images(self, paths: list[Path]):
        """Display 1 or more images."""
        # Clear existing widgets
        self.clear_widgets()

        if len(paths) == 0:
            # Show empty state
            self.empty_label.show()
            return

        self.empty_label.hide()

        if len(paths) == 1:
            # Single image view
            self.show_single_image(paths[0])
        else:
            # Comparison grid
            self.show_comparison_grid(paths)

    def clear_widgets(self):
        """Remove all image widgets."""
        for widget in self.image_widgets:
            widget.deleteLater()
        self.image_widgets.clear()
        self.sync_controller.clear()

    def show_single_image(self, path: Path):
        """Show a single large image."""
        widget = ImageWidget(path, self.session, synchronized=False)
        self.layout.addWidget(widget, 0, 0)
        self.image_widgets.append(widget)

    def show_comparison_grid(self, paths: list[Path]):
        """Show multiple images in a grid with synchronized zoom/pan."""
        # Calculate grid layout
        grid = self.calculate_grid_layout(paths)

        # Create image widgets
        for i, path in enumerate(paths):
            row, col = grid[i]

            widget = ImageWidget(path, self.session, synchronized=True)
            self.layout.addWidget(widget, row, col)
            self.image_widgets.append(widget)

            # Connect to sync controller
            self.sync_controller.add_widget(widget)

    def calculate_grid_layout(self, paths: list[Path]) -> list[tuple[int, int]]:
        """
        Calculate optimal grid layout based on number of photos,
        viewport size, and photo orientations.

        Returns list of (row, col) positions for each photo.
        """
        count = len(paths)

        # Simple strategy for now:
        # 2 photos: 1x2 (side by side)
        # 3 photos: 1x3 or 2x2 depending on space
        # 4 photos: 2x2
        # 5+ photos: Dynamic based on aspect ratios

        if count == 2:
            return [(0, 0), (0, 1)]
        elif count == 3:
            return [(0, 0), (0, 1), (0, 2)]
        elif count == 4:
            return [(0, 0), (0, 1), (1, 0), (1, 1)]
        else:
            # For 5+, arrange in rows of 3
            positions = []
            for i in range(count):
                row = i // 3
                col = i % 3
                positions.append((row, col))
            return positions


class SynchronizedViewController:
    """Manages synchronized zoom and pan across multiple ImageWidgets."""

    def __init__(self):
        self.widgets = []

    def add_widget(self, widget):
        """Add a widget to synchronized control."""
        self.widgets.append(widget)

        # Connect signals
        widget.zoom_changed.connect(self.on_zoom_changed)
        widget.pan_changed.connect(self.on_pan_changed)

    def clear(self):
        """Clear all widgets."""
        self.widgets.clear()

    def on_zoom_changed(self, zoom_level: float):
        """Apply zoom to all widgets."""
        for widget in self.widgets:
            widget.set_zoom(zoom_level, emit_signal=False)

    def on_pan_changed(self, offset_x: int, offset_y: int):
        """Apply pan to all widgets."""
        for widget in self.widgets:
            widget.set_pan(offset_x, offset_y, emit_signal=False)
```

### 7. Image Widget (`ui/image_widget.py`)

**Purpose**: Single zoomable/pannable image with status overlay.

```python
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QPixmap, QPainter, QWheelEvent, QMouseEvent
from PIL import Image

class ImageWidget(QWidget):
    """Single zoomable/pannable image with status overlay."""

    zoom_changed = Signal(float)
    pan_changed = Signal(int, int)  # offset_x, offset_y

    def __init__(self, path: Path, session: Session, synchronized: bool = False):
        super().__init__()
        self.path = path
        self.session = session
        self.synchronized = synchronized

        # Zoom/pan state
        self.zoom_level = 1.0
        self.pan_offset = QPoint(0, 0)
        self.last_mouse_pos = None

        # Load image
        self.original_pixmap = self.load_full_image()

        self.setup_ui()

    def setup_ui(self):
        """Build widget UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Image display
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMouseTracking(True)
        layout.addWidget(self.image_label)

        # Status overlay (top-left corner)
        self.overlay = StatusOverlay(self.path, self.session)
        self.overlay.status_changed.connect(self.on_status_changed)
        self.overlay.setParent(self)
        self.overlay.move(10, 10)
        self.overlay.raise_()

        self.update_display()

    def load_full_image(self) -> QPixmap:
        """Load full-resolution image."""
        # Use Qt's built-in JPEG loader (faster than Pillow for display)
        pixmap = QPixmap(str(self.path))
        return pixmap

    def update_display(self):
        """Update the displayed image based on zoom/pan."""
        if self.zoom_level == 1.0:
            # Fit to widget
            scaled = self.original_pixmap.scaled(
                self.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        else:
            # Zoomed view
            scaled = self.original_pixmap.scaled(
                self.original_pixmap.size() * self.zoom_level,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )

        self.image_label.setPixmap(scaled)

    def wheelEvent(self, event: QWheelEvent):
        """Handle mouse wheel for zoom."""
        # Zoom in/out
        delta = event.angleDelta().y()
        zoom_factor = 1.1 if delta > 0 else 0.9

        new_zoom = self.zoom_level * zoom_factor
        new_zoom = max(0.1, min(10.0, new_zoom))  # Clamp to 0.1x - 10x

        self.set_zoom(new_zoom, emit_signal=True)

    def mousePressEvent(self, event: QMouseEvent):
        """Start panning."""
        if event.button() == Qt.LeftButton:
            self.last_mouse_pos = event.pos()

    def mouseMoveEvent(self, event: QMouseEvent):
        """Handle panning."""
        if self.last_mouse_pos is not None:
            delta = event.pos() - self.last_mouse_pos
            self.pan_offset += delta
            self.last_mouse_pos = event.pos()

            if self.synchronized:
                self.pan_changed.emit(self.pan_offset.x(), self.pan_offset.y())

            self.update_display()

    def mouseReleaseEvent(self, event: QMouseEvent):
        """Stop panning."""
        if event.button() == Qt.LeftButton:
            self.last_mouse_pos = None

    def set_zoom(self, zoom_level: float, emit_signal: bool = True):
        """Set zoom level (used for synchronization)."""
        self.zoom_level = zoom_level
        self.update_display()

        if emit_signal and self.synchronized:
            self.zoom_changed.emit(zoom_level)

    def set_pan(self, offset_x: int, offset_y: int, emit_signal: bool = True):
        """Set pan offset (used for synchronization)."""
        self.pan_offset = QPoint(offset_x, offset_y)
        self.update_display()

        if emit_signal and self.synchronized:
            self.pan_changed.emit(offset_x, offset_y)

    def on_status_changed(self):
        """Handle status change from overlay."""
        # If marked as delete in comparison mode, could auto-deselect
        # For now, just update the overlay appearance
        self.overlay.update_appearance()

    def resizeEvent(self, event):
        """Handle widget resize."""
        super().resizeEvent(event)
        self.update_display()


class StatusOverlay(QWidget):
    """Small overlay widget in corner for marking keeper/delete."""

    status_changed = Signal()

    def __init__(self, path: Path, session: Session):
        super().__init__()
        self.path = path
        self.session = session

        self.setup_ui()
        self.update_appearance()

    def setup_ui(self):
        """Build overlay UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        self.btn_keeper = QPushButton("K")
        self.btn_keeper.setFixedSize(30, 30)
        self.btn_keeper.clicked.connect(self.mark_keeper)

        self.btn_delete = QPushButton("D")
        self.btn_delete.setFixedSize(30, 30)
        self.btn_delete.clicked.connect(self.mark_delete)

        self.btn_clear = QPushButton("X")
        self.btn_clear.setFixedSize(30, 30)
        self.btn_clear.clicked.connect(self.clear_status)

        layout.addWidget(self.btn_keeper)
        layout.addWidget(self.btn_delete)
        layout.addWidget(self.btn_clear)

        # Semi-transparent background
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

    def mark_keeper(self):
        """Mark photo as keeper."""
        self.session.set_status(self.path, PhotoStatus.KEEPER)
        self.status_changed.emit()
        self.update_appearance()

    def mark_delete(self):
        """Mark photo as delete."""
        self.session.set_status(self.path, PhotoStatus.DELETE)
        self.status_changed.emit()
        self.update_appearance()

    def clear_status(self):
        """Clear status (unmarked)."""
        self.session.set_status(self.path, PhotoStatus.UNMARKED)
        self.status_changed.emit()
        self.update_appearance()

    def update_appearance(self):
        """Update button appearance based on current status."""
        status = self.session.get_status(self.path)

        if status == PhotoStatus.KEEPER:
            self.btn_keeper.setStyleSheet("background-color: #4CAF50; color: white;")
            self.btn_delete.setStyleSheet("")
        elif status == PhotoStatus.DELETE:
            self.btn_delete.setStyleSheet("background-color: #F44336; color: white;")
            self.btn_keeper.setStyleSheet("")
        else:
            self.btn_keeper.setStyleSheet("")
            self.btn_delete.setStyleSheet("")
```

## Performance Targets

| Operation | Target | Notes |
|-----------|--------|-------|
| Initial load (first thumbnails visible) | <500ms | Progressive loading |
| All thumbnails generated | <5s | 200 photos @ ~20ms each |
| Selection change (thumbnail → main view) | <100ms | Load full-res image |
| Zoom/pan in comparison mode | 60fps (16ms) | Smooth interaction |
| Filter toggle | <50ms | Update visibility |
| Thumbnail zoom change | <2s | Regenerate all visible |

## Memory Management

### Expected Memory Usage

- **Thumbnails** (200 @ 150px): ~50MB
- **Full-res images** (5 @ 10MB): ~50MB
- **Qt overhead**: ~50MB
- **Total**: ~150MB for typical session

### Strategies

1. **Thumbnails**: Keep all in memory (session-scoped)
2. **Full-res images**: Only load selected photos (1-5 typically)
3. **On selection change**: Release previous full-res images
4. **No disk caching**: Everything is ephemeral

## Progressive Loading Strategy

```text
Time 0ms:    Show window with empty thumbnail strip
Time 50ms:   First 50 thumbnail placeholders (filenames) visible
Time 100ms:  First 10 thumbnails rendered
Time 200ms:  20 thumbnails rendered
Time 300ms:  30 thumbnails rendered
...
Time 4000ms: All 200 thumbnails rendered
```

Benefits:

- App feels fast (window opens immediately)
- User can start browsing while remaining thumbnails load
- Non-blocking UI

## Grid Layout Algorithm

For comparison view with N photos:

```python
def calculate_grid_layout(count: int, viewport_size: QSize,
                         orientations: list[str]) -> list[tuple[int, int]]:
    """
    Calculate optimal grid layout.

    Factors:
    - Number of photos
    - Viewport aspect ratio
    - Photo orientations (landscape vs portrait)

    Goals:
    - Maximize photo size
    - Minimize wasted space
    - Keep aspect ratios
    """

    # Simple heuristics:
    if count == 2:
        if mostly_landscape(orientations):
            return vertical_split()  # Stack vertically
        else:
            return horizontal_split()  # Side by side

    elif count == 3:
        if viewport_wide(viewport_size):
            return horizontal_row()  # 1x3
        else:
            return two_over_one()  # 2 on top, 1 on bottom

    elif count == 4:
        return two_by_two()  # Always 2x2

    else:
        # 5+: Use dynamic grid
        return dynamic_grid(count, viewport_size)
```

## File Operations

### Directory Structure

No persistence, everything is ephemeral:

```text
/home/user/Photos/2024-05-15/
├── IMG_001.jpg  ← Keeper
├── IMG_002.jpg  ← Delete (marked in-memory)
├── IMG_003.jpg  ← Unmarked
└── ...
```

### Deletion

On app exit, if files marked for deletion:

1. Show confirmation dialog
2. If confirmed, delete files from filesystem
3. No undo, no recycle bin (permanent deletion)

## Testing Strategy

### Unit Tests

- `test_scanner.py`: Directory scanning logic
- `test_session.py`: State management
- `test_thumbnailer.py`: Thumbnail generation

### Integration Tests

- `test_progressive_loading.py`: Thumbnail loading pipeline
- `test_filtering.py`: Filter combinations
- `test_status_changes.py`: Keeper/delete marking

### UI Tests (pytest-qt)

- `test_main_window.py`: Window initialization
- `test_thumbnail_strip.py`: Selection, filtering, zoom
- `test_viewing_area.py`: Layout calculations
- `test_image_widget.py`: Zoom/pan synchronization

### Performance Tests

- `test_load_performance.py`: Time to first thumbnail
- `test_zoom_performance.py`: Zoom/pan frame rate
- `test_memory_usage.py`: Memory footprint with 200 photos

## Future Considerations

### Phase 1 MVP (Current)

- JPEG only
- Mouse-driven workflow
- Basic filtering (show/hide by status)
- Fixed thumbnail strip location

### Phase 2 (Potential)

- Keyboard shortcuts for power users
- RAW file support (read-only, via libraw)
- Rating system (1-5 stars)
- Configurable thumbnail strip (top/bottom/side)

### Phase 3 (Potential)

- EXIF data display
- Basic sort options (date, filename, size)
- Batch operations (mark all visible as...)
- Configurable grid layouts

## Implementation Order

Recommended build order:

1. **Core logic** (no UI):
   - `scanner.py`
   - `session.py`
   - `thumbnailer.py`

2. **Basic UI**:
   - `main_window.py` (skeleton)
   - `thumbnail_strip.py` (basic list)
   - Simple selection

3. **Viewing area**:
   - `viewing_area.py`
   - `image_widget.py` (single image only)
   - Load and display full-res

4. **Comparison mode**:
   - Multi-image layout in `viewing_area.py`
   - Synchronized zoom/pan
   - Grid layout algorithm

5. **Status management**:
   - Status overlay in `image_widget.py`
   - Keeper/delete marking
   - Deletion on exit

6. **Filtering and polish**:
   - Filter controls
   - Thumbnail zoom
   - Progressive loading
   - Visual polish

7. **Testing and optimization**:
   - Performance testing
   - Memory profiling
   - Bug fixes
