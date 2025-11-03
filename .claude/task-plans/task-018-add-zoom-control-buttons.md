# Task 18: Add zoom control buttons to ViewingArea

**Created:** 2025-11-03T12:45:00-05:00
**Status:** IN PROGRESS

## Task Description

Add "Zoom to 100%" and "Zoom to Fit" buttons to ViewingArea overlay or control
bar. "Zoom to 100%" sets zoom_level to achieve 1:1 pixel ratio (actual pixels =
screen pixels). "Zoom to Fit" resets zoom_level to 1.0. Both buttons sync across
all images in comparison mode.

## Research Findings

**Existing zoom implementation:**

- ImageWidget has `zoom_level` (float) where 1.0 = fit-to-widget
- `set_zoom(level, emit_signal)` method exists for programmatic zoom control (image_widget.py:245)
- SynchronizedViewController broadcasts zoom changes across all widgets in comparison mode
- Zoom range is clamped to 0.1x - 10.0x in image_widget.py:207

**UI patterns found:**

- StatusOverlay in ImageWidget uses semi-transparent background (rgba(0, 0, 0, 150))
- QPushButton styling with hover states in thumbnail_strip.py:241-264
- Blue theme color: #2196F3 (used for active states)
- Fixed-size buttons (30x30) used in StatusOverlay (image_widget.py:330)
- Overlay positioning: `move()` and `raise_()` to position and bring to front

**Zoom calculation for 1:1 pixel ratio:**

- At zoom_level 1.0, image is scaled to fit widget/fixed_size
- For 1:1 (100%), need: `zoom_100 = original_pixmap.width() / fitted_width`
- Must account for aspect ratio scaling in the calculation
- Calculation in ImageWidget.update_display() shows how fit works (image_widget.py:155-161)

**ViewingArea structure:**

- Contains `self.image_widgets` list for accessing all displayed images (viewing_area.py:88)
- Contains `self.sync_controller` for managing synchronization (viewing_area.py:89)
- Can hide/show overlays based on whether images are displayed
- set_images() method manages widget lifecycle (viewing_area.py:198)

## Files to Change

### Modify

- `src/winnow/ui/viewing_area.py` - Add ZoomControlOverlay class (similar to StatusOverlay pattern) and integrate into ViewingArea
- `tests/test_ui/test_viewing_area.py` - Add tests for zoom control buttons functionality

## Implementation Approach

### 1. Create ZoomControlOverlay class in viewing_area.py

Following the StatusOverlay pattern from image_widget.py:295-422:

- Inherit from QWidget
- Constructor takes reference to parent ViewingArea: `__init__(self, viewing_area: ViewingArea)`
- Create horizontal layout with two QPushButtons:
  - "100%" button (30x30, calls `on_zoom_to_100`)
  - "Fit" button (30x30, calls `on_zoom_to_fit`)
- Apply semi-transparent background stylesheet matching StatusOverlay
- Use fixed size for consistent appearance (~80px wide, 40px tall)
- Store reference to viewing_area for accessing image_widgets

### 2. Add zoom calculation logic

In ZoomControlOverlay:

- `calculate_zoom_to_100()` method:
  - Return None if no widgets: `if not self.viewing_area.image_widgets: return None`
  - Get first image widget's original_pixmap size
  - Get current display size (use widget.fixed_size if set, otherwise widget.size())
  - Calculate fitted size using Qt.AspectRatioMode.KeepAspectRatio logic:

    ```python
    original_size = widget.original_pixmap.size()
    target_size = widget.fixed_size if widget.fixed_size else widget.size()
    # Calculate aspect-ratio-preserving fit
    scale = min(target_size.width() / original_size.width(),
                target_size.height() / original_size.height())
    fitted_width = original_size.width() * scale
    # Calculate zoom for 1:1 pixel ratio
    zoom_100 = original_size.width() / fitted_width
    ```

  - Clamp to 10.0x maximum: `return min(zoom_100, 10.0)`

### 3. Implement button handlers

- `on_zoom_to_100()`:
  - Calculate target zoom using `calculate_zoom_to_100()`
  - If None (no widgets), return early
  - For each widget in `self.viewing_area.image_widgets`:
    - Call `widget.set_zoom(zoom_level, emit_signal=False)`
  - This applies zoom uniformly without triggering sync loops

- `on_zoom_to_fit()`:
  - For each widget in `self.viewing_area.image_widgets`:
    - Call `widget.set_zoom(1.0, emit_signal=False)`
  - Sets zoom back to fit-to-widget mode

### 4. Integrate overlay into ViewingArea

In ViewingArea.**init**() after line 99:

```python
# Zoom control overlay (positioned at bottom-right)
self.zoom_overlay = ZoomControlOverlay(self)
self.zoom_overlay.setParent(self)
self.zoom_overlay.hide()  # Hidden until images displayed
```

In ViewingArea.set_images():

- After creating widgets (around line 255), show overlay if paths > 0:

  ```python
  # Show zoom controls when images are displayed
  if len(paths) > 0:
      self.zoom_overlay.show()
      self.zoom_overlay.raise_()
      self.update_zoom_overlay_position()
  else:
      self.zoom_overlay.hide()
  ```

Add ViewingArea.update_zoom_overlay_position() method:

```python
def update_zoom_overlay_position(self) -> None:
    """Position zoom overlay at bottom-right corner."""
    if self.zoom_overlay.isVisible():
        x = self.width() - self.zoom_overlay.width() - 10
        y = self.height() - self.zoom_overlay.height() - 10
        self.zoom_overlay.move(x, y)
```

Add/update ViewingArea.resizeEvent() override:

```python
def resizeEvent(self, event) -> None:
    """Handle widget resize, updating overlay position."""
    super().resizeEvent(event)
    self.update_zoom_overlay_position()
```

### 5. Handle edge cases

- If image_widgets list is empty, button handlers return early
- If original image is smaller than display, zoom_to_100 might be < 1.0 (this is correct)
- Both synchronized and non-synchronized modes work correctly (we bypass sync by using emit_signal=False)

### 6. Styling

Button stylesheet (in ZoomControlOverlay.setup_ui()):

```python
self.setStyleSheet("""
    ZoomControlOverlay {
        background-color: rgba(0, 0, 0, 150);
        border-radius: 5px;
    }
    QPushButton {
        background-color: white;
        border: none;
        border-radius: 3px;
        font-weight: bold;
        font-size: 11px;
    }
    QPushButton:hover {
        background-color: #f0f0f0;
    }
""")
```

## Testing Strategy

### Automated Tests

In `tests/test_ui/test_viewing_area.py`:

**Unit tests:**

- `test_zoom_overlay_initializes` - Test ZoomControlOverlay creates with 2 buttons
- `test_zoom_overlay_hidden_when_no_images` - Test overlay hidden when no images
- `test_zoom_overlay_visible_with_images` - Test overlay shown when images displayed
- `test_zoom_overlay_positioned_bottom_right` - Test position calculation

**Integration tests:**

- `test_zoom_to_fit_button_sets_zoom_one` - Test "Fit" sets zoom to 1.0 on all widgets
- `test_zoom_to_100_calculates_correct_zoom` - Test "100%" calculates correct zoom level
- `test_zoom_buttons_work_single_image` - Test buttons in single image mode
- `test_zoom_buttons_work_comparison_mode` - Test buttons in comparison mode (2+ images)
- `test_zoom_to_100_clamps_to_maximum` - Test zoom respects 10.0x limit
- `test_zoom_buttons_handle_empty_widgets` - Test buttons do nothing with no widgets

**Edge cases:**

- `test_zoom_to_100_small_image` - Test with image smaller than display (zoom < 1.0)
- `test_zoom_to_100_large_image` - Test with very large image (zoom would be > 10.0)
- `test_overlay_position_updates_on_resize` - Test position updates on resize event

### Manual Verification

After implementation:

- [ ] Buttons visible when 1 image selected
- [ ] Buttons visible when multiple images selected
- [ ] "Zoom to Fit" resets view to fit entire image
- [ ] "Zoom to 100%" shows image at actual pixel size
- [ ] Buttons work correctly after window resize
- [ ] Zoom syncs across all images in comparison mode
- [ ] Overlay positioned correctly at bottom-right
- [ ] Buttons have proper hover states

### Validation Commands

```bash
# Run all ViewingArea tests
pytest tests/test_ui/test_viewing_area.py -v

# Run specific zoom control tests
pytest tests/test_ui/test_viewing_area.py -k zoom_overlay -v

# Run all tests to ensure no regressions
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=winnow.ui.viewing_area --cov-report=term-missing

# Manual visual test (requires test images)
python -m winnow tests/fixtures/images/
```

## Dependencies

**Uses:**

- ImageWidget.set_zoom() method (image_widget.py:245)
- ImageWidget.original_pixmap attribute for size calculation
- ImageWidget.fixed_size attribute for comparison mode sizing
- SynchronizedViewController pattern (though we apply zoom directly to avoid sync loops)
- QPushButton and QHBoxLayout from PySide6.QtWidgets

**Affects:**

- ViewingArea appearance (adds visible overlay at bottom-right)
- All ImageWidget zoom states when buttons are clicked
- No changes to existing zoom behavior via mouse wheel

## Risks and Considerations

**Technical considerations:**

- Zoom calculation must account for aspect ratio (images might not fill full widget width/height)
- Need to handle both fixed_size (comparison mode) and dynamic size (single image mode)
- Overlay positioning must update on window resize to stay at bottom-right
- Must preserve existing zoom limits (0.1x - 10.0x from wheelEvent)
- Setting zoom with emit_signal=False prevents synchronization loops

**UI/UX considerations:**

- Overlay position (bottom-right) shouldn't obscure important image areas
- Button size (30x30) matches StatusOverlay for visual consistency
- Semi-transparent background (same as StatusOverlay) ensures readability
- Font size (11px) fits within 30x30 button for "100%" and "Fit" labels

**Testing complexity:**

- Need proper QApplication initialization (qapp fixture)
- Need test image fixtures with known dimensions
- Resize events require widget to be properly sized in tests
- Mock objects might be needed for complex zoom calculations

**Performance:**

- Zoom changes trigger update_display() which rescales pixmaps
- No performance concerns - same as existing mouse wheel zoom
- No caching needed as zoom is applied directly via existing methods

## Questions for User

None - ready to implement based on existing patterns.

---

Generated by /task:plan
