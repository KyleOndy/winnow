# Task 11: Implement ImageWidget with zoom and pan

**Created:** 2025-11-03T11:28:51-05:00
**Status:** IN PROGRESS

## Task Description

Create ui/image_widget.py that loads full-resolution QPixmap, displays in
QLabel with scaling, handles mouse wheel zoom (range 0.1x to 10x),
click-and-drag pan, fit-to-widget at 1.0x, and smooth 60fps updates. This is
the core zoomable image viewer.

## Research Findings

**Existing Qt/PySide6 patterns:**

- All UI widgets inherit from Qt classes (QWidget, QLabel, etc.)
- Use Signal for events, follow Qt naming conventions (wheelEvent, mousePressEvent)
- Type hints used consistently throughout
- Session object holds all state (images, status, selection, thumbnails)
- PhotoStatus enum for tracking keeper/delete/unmarked states

**Image loading patterns:**

- Thumbnailer uses PIL/Pillow to load and resize images for thumbnails
- Architecture spec (ARCHITECTURE.md:743) shows full-res loading via `QPixmap(str(path))` which is faster for display
- QPixmap is the standard display format

**Session pattern:**

- Widgets take `session: Session` as constructor parameter
- Use `session.get_status()` and `session.set_status()` for state management
- PhotoStatus enum values: UNMARKED, KEEPER, DELETE

**Existing widget patterns:**

- ThumbnailWidget provides pattern for status-based styling
- `update_appearance()` method pattern for refreshing visual state
- Mouse event handlers follow Qt naming (mousePressEvent, wheelEvent, etc.)
- Signals used for communication between components

**Test fixtures available:**

- `qapp` fixture provides QApplication instance (required for Qt GUI tests)
- `portrait_image`, `landscape_image`, `square_image` fixtures provide test images
- Mock objects pattern for parent widgets (see test_thumbnail_widget.py)
- Tests verify both functionality and visual styling (styleSheet checks)

**Architecture specification:**

- ARCHITECTURE.md lines 688-909 contain detailed spec for ImageWidget
- Two classes needed: ImageWidget (main viewer) and StatusOverlay (buttons)
- ImageWidget should emit zoom_changed and pan_changed signals
- StatusOverlay positioned at (10, 10) with semi-transparent background
- Synchronization support via `synchronized` flag parameter

## Files to Change

### Create

- `src/winnow/ui/image_widget.py` - Core zoomable image viewer module containing:
  - `ImageWidget`: Main viewer class with zoom/pan functionality and synchronization signals
  - `StatusOverlay`: Semi-transparent button overlay widget for marking keeper/delete

## Implementation Approach

### 1. Create ImageWidget class

Following ARCHITECTURE.md:688-824 as reference:

- Constructor: `__init__(self, path: Path, session: Session, synchronized: bool = False)`
- Load full-resolution image using `QPixmap(str(path))` (fast Qt loader)
- Store state: `zoom_level` (float, 1.0 = fit-to-widget), `pan_offset` (QPoint)
- Use QLabel for image display with center alignment
- Define signals: `zoom_changed = Signal(float)` and `pan_changed = Signal(int, int)`
- Store `synchronized` flag to control signal emission

### 2. Implement zoom functionality

- `wheelEvent(event: QWheelEvent)` handler:
  - Check event.angleDelta().y() for direction
  - Multiply zoom by 1.1 (scroll up) or 0.9 (scroll down)
  - Clamp to range 0.1x - 10.0x using max/min
  - Call `set_zoom(new_zoom, emit_signal=True)`
- `update_display()` method:
  - At zoom_level == 1.0: scale pixmap to fit widget size with `scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)`
  - At other levels: scale by factor `self.original_pixmap.size() * zoom_level`
  - Set scaled pixmap on label with `self.image_label.setPixmap(scaled)`
- `set_zoom(level: float, emit_signal: bool = True)` method:
  - Update `self.zoom_level`
  - Call `update_display()`
  - Emit `zoom_changed` signal if `emit_signal` and `synchronized`

### 3. Implement pan functionality

- `mousePressEvent(event: QMouseEvent)`:
  - If left button: store `self.last_mouse_pos = event.pos()`
- `mouseMoveEvent(event: QMouseEvent)`:
  - If `last_mouse_pos` is not None:
    - Calculate delta: `event.pos() - self.last_mouse_pos`
    - Update `self.pan_offset += delta`
    - Update `self.last_mouse_pos = event.pos()`
    - Call `update_display()`
    - Emit `pan_changed` signal if synchronized
- `mouseReleaseEvent(event: QMouseEvent)`:
  - If left button: clear `self.last_mouse_pos = None`
- `set_pan(offset_x: int, offset_y: int, emit_signal: bool = True)` method:
  - Update `self.pan_offset = QPoint(offset_x, offset_y)`
  - Call `update_display()`
  - Emit `pan_changed` signal if `emit_signal` and `synchronized`

### 4. Create StatusOverlay class

Following ARCHITECTURE.md:826-909:

- Constructor: `__init__(self, path: Path, session: Session)`
- Create horizontal layout with 3 buttons: K (keeper), D (delete), X (clear)
- Each button: fixed size (30x30), connected to handler method
- Apply semi-transparent background stylesheet: `background-color: rgba(0, 0, 0, 150); border-radius: 5px;`
- Button handlers call `session.set_status(path, PhotoStatus.XXX)` and emit `status_changed` signal
- `update_appearance()` method highlights active button with colored background:
  - Keeper: green (#4CAF50)
  - Delete: red (#F44336)
  - Unmarked: default white background

### 5. Integrate StatusOverlay into ImageWidget

- In ImageWidget.setup_ui():
  - Create StatusOverlay instance as `self.overlay`
  - Set parent: `self.overlay.setParent(self)`
  - Position: `self.overlay.move(10, 10)`
  - Raise to front: `self.overlay.raise_()`
  - Connect signal: `self.overlay.status_changed.connect(self.on_status_changed)`
- `on_status_changed()` handler:
  - Call `self.overlay.update_appearance()` to refresh button highlighting

### 6. Handle widget resize

- Override `resizeEvent(self, event)`:
  - Call `super().resizeEvent(event)`
  - Call `self.update_display()` to rescale image to new size

### 7. Module structure

```python
# Imports
from pathlib import Path
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QPixmap, QWheelEvent, QMouseEvent
from winnow.core.session import Session, PhotoStatus

# ImageWidget class (~150 lines)
# StatusOverlay class (~80 lines)
```

## Testing Strategy

### Automated Tests

Create `tests/test_ui/test_image_widget.py` with comprehensive test coverage:

**Initialization tests:**

- Widget loads pixmap successfully
- Starts at zoom level 1.0
- StatusOverlay is positioned correctly at (10, 10)
- Image label is centered

**Zoom tests:**

- Mouse wheel scroll up increases zoom
- Mouse wheel scroll down decreases zoom
- Zoom clamps at 0.1x minimum
- Zoom clamps at 10.0x maximum
- update_display() scales pixmap correctly at various zoom levels

**Pan tests:**

- Mouse press captures start position
- Mouse drag updates pan offset
- Mouse release clears tracking
- Pan only works with left button

**Synchronization tests:**

- zoom_changed signal emitted when synchronized=True
- zoom_changed NOT emitted when synchronized=False
- pan_changed signal emitted when synchronized=True
- pan_changed NOT emitted when synchronized=False
- set_zoom() and set_pan() work without re-emitting signals

**StatusOverlay tests:**

- Clicking K button marks photo as keeper
- Clicking D button marks photo as delete
- Clicking X button clears status (unmarked)
- update_appearance() highlights active button correctly
- Keeper shows green background (#4CAF50)
- Delete shows red background (#F44336)
- Unmarked shows white background

**Resize tests:**

- resizeEvent triggers update_display()
- Image scales to fit new widget size at 1.0x zoom

**Use existing test fixtures:**

- `qapp` for Qt application context
- `portrait_image`, `landscape_image`, `square_image` for test images
- Create Session objects with test images for state management
- Use QTest utilities for mouse events if available

### Manual Verification

Will be performed in future task when wired into ViewingArea:

- [ ] Load image and verify full-screen display at 1.0x
- [ ] Mouse wheel zooms in/out smoothly
- [ ] Click and drag pans the image
- [ ] Zoom clamps at 0.1x and 10.0x
- [ ] Status overlay buttons visible at top-left
- [ ] K/D/X buttons change photo status correctly
- [ ] Active button shows colored highlight

## Dependencies

**Uses:**

- `Session` from `winnow.core.session`
- `PhotoStatus` enum from `winnow.core.session`
- `Path` from `pathlib`
- Qt imports from PySide6:
  - QtWidgets: QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout
  - QtCore: Qt, Signal, QPoint
  - QtGui: QPixmap, QWheelEvent, QMouseEvent

**Affects:**

- None yet (standalone component)
- Will be integrated by ViewingArea in next task ("Update ViewingArea for single image display")

## Risks and Unknowns

**Technical Risks:**

- **Performance**: Loading full-resolution images (>50MB) could be slow
  - Mitigation: Qt's QPixmap loader is optimized, and architecture notes this is acceptable for typical photos
- **Memory**: Keeping full-res pixmaps in memory for multiple images
  - Mitigation: Only 1-5 images typically displayed (per architecture), ~50MB for 5 images is within acceptable range (~150MB total budget)
- **Pan offset tracking**: Risk of pan drift when zooming in/out
  - Mitigation: Keep pan_offset as absolute QPoint, recalculate positioning on zoom if needed
- **Smooth 60fps updates**: Need to ensure update_display() is fast enough
  - Mitigation: QPixmap.scaled() is hardware-accelerated on most platforms

**Implementation Notes:**

- The update_display() method is critical - it handles both scaling the pixmap and applying pan offset
- For 1.0x zoom: use `scaled()` with `Qt.KeepAspectRatio` to fit to widget
- For other zoom levels: scale by `self.original_pixmap.size() * zoom_level`
- Pan with QLabel.setPixmap: simplest approach is to offset label position within widget for MVP
- Can optimize later with QScrollArea or manual painting if performance issues arise

**Unknowns:**
None - implementation approach is clear from architecture specification

---

Generated by /task:plan
