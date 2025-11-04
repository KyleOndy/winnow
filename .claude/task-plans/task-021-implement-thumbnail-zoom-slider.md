# Task 21: Implement thumbnail zoom slider

**Created:** 2025-11-04
**Status:** IN PROGRESS

## Task Description

Add functional QSlider to ThumbnailStrip control bar (horizontal, range
100-400px, default 150px) connected to on_zoom_changed() that updates
thumbnailer.set_size(value) and triggers regeneration.

## Research Findings

**Existing Structure:**

- ThumbnailStrip already has a **disabled** zoom slider in
  `_create_control_bar()` (thumbnail_strip.py:365-372)
- Slider configured correctly: horizontal, range 100-400px, default
  150px, width 200px
- Slider is NOT stored as instance variable - just added to layout
- Thumbnailer has `set_size(size)` method ready (thumbnailer.py:101-114)
- Thumbnails are cached in `session.thumbnails` dictionary
- `refresh_thumbnails()` method exists for updating display
  (thumbnail_strip.py:502-542)

**Testing Pattern:**

- Tests use pytest with pytest-qt plugin
- Fixtures: `qapp`, `portrait_image`, `landscape_image`, `square_image`
- Test directory: `tests/test_ui/`
- No existing test file for ThumbnailStrip (will create new file)

## Files to Change

### Modify

- `src/winnow/ui/thumbnail_strip.py:365-372` - Store slider as instance
  variable, enable it, and connect signal
- `src/winnow/ui/thumbnail_strip.py` - Add new `on_zoom_changed(value)`
  method after `on_filter_toggle()` (~line 463)

### Create

- `tests/test_ui/test_thumbnail_strip.py` - New test file for zoom
  slider functionality

## Implementation Approach

### Step 1: Modify `_create_control_bar()` method

Store slider as instance variable and connect signal:

```python
# Store as instance variable and enable
self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
self.zoom_slider.setMinimum(100)
self.zoom_slider.setMaximum(400)
self.zoom_slider.setValue(150)
self.zoom_slider.setFixedWidth(200)
# Remove: zoom_slider.setEnabled(False)
self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
control_layout.addWidget(self.zoom_slider)
```

### Step 2: Add `on_zoom_changed(value)` method

Add after `on_filter_toggle()` method:

```python
def on_zoom_changed(self, value: int) -> None:
    """Handle zoom slider changes.

    Updates thumbnailer size and regenerates all visible thumbnails
    with updated dimensions. Preserves selection and filter state.

    Args:
        value: New thumbnail size in pixels (100-400).
    """
    # Update thumbnailer size
    self.thumbnailer.set_size(value)

    # Get currently visible images based on filters
    visible_images = self.session.filtered_images()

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
        thumbnail_widget = ThumbnailWidget(
            pixmap, image_path, self.session, self
        )
        self.thumbnail_widgets.append(thumbnail_widget)
        self.container_layout.addWidget(thumbnail_widget)

    # Add stretch
    self.container_layout.addStretch()

    # Maintain selection indicator
    self._update_selection_indicator()
```

### Step 3: Create test file

Create `tests/test_ui/test_thumbnail_strip.py` with tests:

- `test_zoom_slider_exists_and_enabled()` - Verify slider accessible
- `test_zoom_slider_updates_thumbnailer_size()` - Verify size change
- `test_zoom_slider_regenerates_thumbnails()` - Verify regeneration
- `test_zoom_maintains_aspect_ratio()` - Verify aspect maintained
- `test_zoom_maintains_selection()` - Verify selection preserved
- `test_zoom_at_minimum_value()` - Edge case at 100px
- `test_zoom_at_maximum_value()` - Edge case at 400px

### Step 4: Run tests and verify

```bash
python -m pytest tests/test_ui/test_thumbnail_strip.py -v
ruff format src/ tests/
ruff check src/ tests/
```

## Testing Strategy

### Automated Tests

**Unit Tests:**

- Test slider changes thumbnailer.size to new value
- Test thumbnails regenerate with correct pixmap dimensions
- Test aspect ratio maintained at 100px, 150px, 400px sizes
- Test selection state preserved after zoom change
- Test filter state preserved (only visible thumbnails regenerate)
- Test edge cases: minimum (100px) and maximum (400px) zoom

### Manual Verification

UI feature with visual feedback requires manual testing:

- [ ] Run: `python -m winnow /path/to/photos`
- [ ] Verify zoom slider enabled (not grayed out)
- [ ] Drag slider left - thumbnails shrink smoothly
- [ ] Drag slider right - thumbnails grow smoothly
- [ ] Verify aspect ratio maintained at all zoom levels
- [ ] Test at minimum (100px) - small but visible thumbnails
- [ ] Test at maximum (400px) - large detailed thumbnails
- [ ] Verify selected thumbnail border visible at all sizes
- [ ] Verify scrolling works after zoom
- [ ] Check performance: 200 thumbnails should feel responsive

### Validation Commands

```bash
# Run all tests
python -m pytest tests/test_ui/test_thumbnail_strip.py -v

# Run with coverage
python -m pytest tests/test_ui/test_thumbnail_strip.py \
  --cov=src/winnow/ui/thumbnail_strip \
  --cov-report=term-missing

# Format and lint
ruff format src/ tests/
ruff check src/ tests/

# Manual visual verification
python -m winnow ~/Pictures/test-photos
```

## Dependencies

**Uses:**

- Existing `Thumbnailer.set_size()` (thumbnailer.py:101-114)
- Existing `Thumbnailer.generate()` (thumbnailer.py:35-99)
- Existing `self.session.thumbnails` cache dictionary
- Existing `self.session.filtered_images()` for filter respect
- Existing `_update_selection_indicator()` method
- Qt's `QSlider.valueChanged` signal

**Affects:**

- All cached thumbnails in `session.thumbnails` (regenerated)
- Visual layout of thumbnail strip (widgets resize)
- Memory usage (larger thumbnails = more memory per cached pixmap)

## Risks and Considerations

**Performance:**

- Regenerating 200 thumbnails takes ~4 seconds (20ms × 200)
- This task focuses on functionality; next task optimizes performance
- User experiences brief delay when dragging slider
- No debouncing required by task spec

**Memory:**

- Larger thumbnails use more memory (400px vs 150px = ~7x pixels)
- Not major concern for typical use (200 photos at 400px)

**Selection State:**

- Must preserve `session.selected` list during regeneration
- Must maintain `last_clicked_path` for Shift+click behavior

**Filter State:**

- Only regenerate visible thumbnails (respect current filters)
- Handled by using `session.filtered_images()`

## Questions for User

None - ready to implement. Task requirements are clear.

---

Generated by /task:plan
