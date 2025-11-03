# Task 12: Update ViewingArea for single image display

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Modify ViewingArea.set_images() to handle: 0 selected (show empty state), 1 selected (create ImageWidget and display full screen), clearing previous widgets on selection change. Enables single photo viewing. Note: ImageWidget and StatusOverlay are already implemented with comprehensive tests.

## Research Findings

- **ViewingArea** (src/winnow/ui/viewing_area.py:13-50): Currently only shows/hides empty label, has QGridLayout ready for image display with 0 margins and 2px spacing
- **ImageWidget** (src/winnow/ui/image_widget.py:16-214): Fully implemented with zoom/pan functionality, takes `path`, `session`, and `synchronized` parameters
- **StatusOverlay** (src/winnow/ui/image_widget.py:216-322): Fully implemented status marking buttons (K/D/X) with colored highlights
- **MainWindow** (src/winnow/ui/main_window.py:57-61): Creates ViewingArea and connects to ThumbnailStrip.selection_changed signal
- **Signal connection**: ThumbnailStrip emits `selection_changed(list[Path])` → ViewingArea.set_images(list[Path])
- **Testing pattern**: Tests in test_viewing_area.py follow standard pytest-qt patterns with qapp and tmp_path fixtures
- **Layout already configured**: QGridLayout with proper margins/spacing at lines 27-29

## Files to Change

### Modify

- `src/winnow/ui/viewing_area.py:22-49` - Add session parameter to **init**, store current widget reference, implement widget clearing and ImageWidget creation in set_images()
- `src/winnow/ui/main_window.py:57` - Pass session to ViewingArea constructor
- `tests/test_ui/test_viewing_area.py:6-76` - Update all test fixtures to pass session, add tests for ImageWidget creation and clearing

## Implementation Approach

1. **Update ViewingArea imports and **init**()** (viewing_area.py:1-35):
   - Add imports: `from winnow.ui.image_widget import ImageWidget` and `from winnow.core.session import Session`
   - Add `session: Session` parameter to **init**
   - Store as `self.session`
   - Add `self.current_widget: ImageWidget | None = None` instance variable to track displayed widget

2. **Add clear_widgets() helper method** (new method after **init**):
   - Check if `self.current_widget` exists
   - If exists: call `self.layout().removeWidget(self.current_widget)`, then `self.current_widget.deleteLater()`, set to None
   - Ensures proper widget cleanup and prevents memory leaks

3. **Update set_images() implementation** (viewing_area.py:36-49):
   - Call `self.clear_widgets()` at the start to remove any existing widget
   - If `len(paths) == 0`: show empty_label (existing logic)
   - If `len(paths) == 1`:
     - Hide empty_label
     - Create `ImageWidget(paths[0], self.session, synchronized=False)`
     - Add to layout: `self.layout().addWidget(widget, 0, 0)`
     - Store reference: `self.current_widget = widget`
   - If `len(paths) > 1`: hide empty_label only (stub for future comparison mode task)

4. **Update MainWindow instantiation** (main_window.py:57):
   - Change `self.viewing_area = ViewingArea()` to `self.viewing_area = ViewingArea(self.session)`

5. **Update test fixtures and add new tests** (test_viewing_area.py):
   - Import Session and test fixtures needed
   - Create helper that instantiates ViewingArea with a test session
   - Update all existing tests to pass session parameter
   - Add `test_viewing_area_creates_image_widget_for_single_path`: verify ImageWidget created and added to layout at (0, 0)
   - Add `test_viewing_area_clears_widget_on_selection_change`: verify old widget removed and new widget created when selection changes

## Testing Strategy

### Automated Tests

**Updated existing tests (6 tests)**:

- `test_viewing_area_initial_state` - Pass session to constructor
- `test_viewing_area_set_images_empty_list` - Pass session to constructor
- `test_viewing_area_set_images_single_path` - Pass session to constructor, verify ImageWidget created
- `test_viewing_area_set_images_multiple_paths` - Pass session to constructor
- `test_viewing_area_toggle_visibility` - Pass session to constructor
- All tests should continue passing with session parameter added

**New tests**:

- `test_viewing_area_creates_image_widget_for_single_path`:
  - Create ViewingArea with session
  - Create test image path using portrait_image fixture
  - Call set_images([portrait_image])
  - Verify layout.itemAtPosition(0, 0) returns a widget
  - Verify widget is instance of ImageWidget
  - Verify widget.path == portrait_image
  - Verify empty_label is hidden

- `test_viewing_area_clears_widget_on_selection_change`:
  - Create ViewingArea with session
  - Set first image, verify widget exists in layout
  - Set different image, verify new widget created
  - Verify new widget has different path
  - Set empty list, verify widget cleared and empty_label shown

### Manual Verification

- [ ] Run application with test photo directory
- [ ] Verify empty state message displays on startup
- [ ] Click single thumbnail in bottom strip
- [ ] Verify large image displays in viewing area
- [ ] Verify zoom works (mouse wheel)
- [ ] Verify pan works (click and drag)
- [ ] Verify status overlay buttons appear (K/D/X)
- [ ] Click K button, verify green highlight
- [ ] Click D button, verify red highlight
- [ ] Click X button, verify highlight clears
- [ ] Click different thumbnail, verify image changes smoothly
- [ ] Click empty area, verify returns to empty state
- [ ] Monitor memory usage for leaks (run for a few minutes clicking different images)

### Validation Commands

```bash
# Run ViewingArea tests specifically
pytest tests/test_ui/test_viewing_area.py -v

# Run all UI tests
pytest tests/test_ui/ -v

# Run with coverage
pytest tests/test_ui/test_viewing_area.py --cov=winnow.ui.viewing_area

# Lint the modified file
ruff check src/winnow/ui/viewing_area.py

# Format both modified files
ruff format src/winnow/ui/viewing_area.py tests/test_ui/test_viewing_area.py src/winnow/ui/main_window.py
```

## Dependencies

- **Uses**:
  - `ImageWidget` from winnow.ui.image_widget (already fully implemented and tested)
  - `Session` from winnow.core.session (core state management)
  - `Path` from pathlib (standard library)

- **Affects**:
  - MainWindow initialization must pass session to ViewingArea
  - ThumbnailStrip already emits selection_changed signal with list[Path]

- **Test dependencies**:
  - portrait_image fixture (provides test JPEG file)
  - landscape_image fixture (provides second test JPEG file)
  - qapp fixture (Qt application instance for testing)
  - Session class for creating test sessions

## Risks and Unknowns

**Technical Risks:**

- **Widget lifecycle management**: Must properly remove widgets from layout and call deleteLater() to avoid memory leaks. Qt's deleteLater() queues deletion for next event loop cycle, which is safe.
- **Layout state**: Must ensure layout properly updates when widgets are added/removed. QGridLayout.addWidget() and removeWidget() handle this automatically.

**Performance Considerations:**

- Loading full-resolution images via QPixmap is fast (ImageWidget.load_full_image uses Qt's optimized loader)
- Widget creation/destruction should be fast enough for responsive UI

**Future Extension:**

- Code structure supports adding comparison mode (2+ images) in next task
- The `if len(paths) > 1` branch is a clear extension point

**None of these are blocking** - all risks are well understood and have standard solutions.

## Questions for User

None - ready to implement.

The approach:

- Follows existing Qt widget patterns in the codebase
- Uses already-tested ImageWidget component
- Has clear test coverage strategy
- Properly manages widget lifecycle

---

Generated by /task:plan
