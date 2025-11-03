# Task 8: Implement thumbnail selection handling

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Add click handling to ThumbnailStrip for single select (normal click) and multi-select (Ctrl+click), updating session.selected and emitting selection_changed signal. This enables basic photo selection.

## Research Findings

### Existing Structure

- **ThumbnailWidget** (src/winnow/ui/thumbnail_strip.py:25-80):
  - QLabel subclass with path, session, and update_appearance() method
  - Already displays selection state with blue 3px border when path in session.selected
  - No mouse event handling implemented yet

- **ThumbnailStrip** (src/winnow/ui/thumbnail_strip.py:82-200):
  - Already declares `selection_changed = Signal(list)` on line 93
  - Creates ThumbnailWidget instances in _create_thumbnail_scroll_area()
  - Signal is declared but never emitted (this task implements emission)

- **Session** (src/winnow/core/session.py):
  - `Session.selected` is a `list[Path]` for tracking selected photos (line 45)
  - Session instance is shared across all widgets

### PySide6 Patterns

- QLabel can override `mousePressEvent(event: QMouseEvent)` to handle clicks
- `event.modifiers()` provides `Qt.KeyboardModifier.ControlModifier` for Ctrl detection
- Need to track all ThumbnailWidget instances to call update_appearance() on selection changes

### Testing Patterns

- pytest with pytest-qt framework
- qapp fixture provides QApplication instance
- Image fixtures available: portrait_image, landscape_image, square_image
- Tests verify styleSheet content for border validation
- No mouse event testing exists yet in the codebase

## Files to Change

### Modify

- **src/winnow/ui/thumbnail_strip.py**:
  - Add `thumbnail_widgets` list to ThumbnailStrip for tracking widget references
  - Pass ThumbnailStrip reference to ThumbnailWidget.**init**()
  - Add mousePressEvent override to ThumbnailWidget
  - Add handle_thumbnail_click() method to ThumbnailStrip
  - Update all thumbnail borders after selection changes
  - Emit selection_changed signal with current selection

### Create

- No new files needed - tests will extend `tests/test_ui/test_main_window.py` as specified in task description

## Implementation Approach

### 1. Store ThumbnailWidget references in ThumbnailStrip

Add `self.thumbnail_widgets: list[ThumbnailWidget] = []` to ThumbnailStrip.**init**() and append each created widget to this list in _create_thumbnail_scroll_area(). This enables refreshing all thumbnail borders after selection changes.

### 2. Add mousePressEvent to ThumbnailWidget

Override `mousePressEvent(event: QMouseEvent)` method to:

- Detect Ctrl modifier using `event.modifiers() & Qt.KeyboardModifier.ControlModifier`
- Call parent ThumbnailStrip's handle_thumbnail_click() method with path and ctrl state

### 3. Add selection handling method to ThumbnailStrip

Create `handle_thumbnail_click(path: Path, ctrl_pressed: bool)` method:

- **Single select (no Ctrl)**: Clear session.selected, add clicked path
- **Multi-select (Ctrl pressed)**: Toggle path in session.selected (add if absent, remove if present)
- Call update_appearance() on all thumbnail widgets to refresh borders
- Emit selection_changed signal with list(session.selected)

### 4. Connect ThumbnailWidget to ThumbnailStrip

- Pass parent ThumbnailStrip reference to ThumbnailWidget.**init**()
- Store as self.strip attribute
- Call self.strip.handle_thumbnail_click() from mousePressEvent

## Testing Strategy

### Tests to add in tests/test_ui/test_main_window.py

**Single selection:**

- Click thumbnail → session.selected contains only that path
- Click different thumbnail → session.selected replaces with new path
- Verify selection_changed signal emitted with correct list

**Multi-selection:**

- Ctrl+click thumbnail → adds to selection
- Ctrl+click already selected → removes from selection
- Ctrl+click multiple → all added to selection

**Border updates:**

- After single select → only clicked thumbnail has blue border
- After multi-select → all selected thumbnails have blue borders
- After deselecting → border returns to status color (gray/green/red)

**Signal emission:**

- Use pytest-qt's qtbot.waitSignal() to verify selection_changed emitted
- Verify signal payload contains correct Path list

### Testing Tools

- Use QTest.mouseClick() or direct mousePressEvent() calls to simulate clicks
- Create mock Qt.KeyboardModifier for Ctrl detection
- Verify session.selected state after each operation
- Check thumbnail styleSheet for border verification

## Dependencies

### Uses

- PySide6.QtGui.QMouseEvent for click detection
- PySide6.QtCore.Qt.KeyboardModifier for Ctrl detection
- Existing session.selected list
- Existing ThumbnailWidget.update_appearance() method
- Existing ThumbnailStrip.selection_changed signal

### Affects

- Thumbnail border colors (via update_appearance calls)
- Future task "Wire MainWindow components together" will connect this signal

## Risks and Unknowns

### Technical Risks

- Need to handle edge case: clicking already-selected thumbnail without Ctrl should maintain selection (not deselect)
- Multi-select should preserve selection order in list (append to end when adding)
- Must ensure all thumbnail borders update after any selection change

### Performance Considerations

- Calling update_appearance() on all thumbnails might be slow with 200+ photos
- Simple solution: iterate and update all (verify meets < 100ms target)
- If slow: optimize by only updating changed thumbnails (previous + new selection)

### Qt Implementation Notes

- QLabel doesn't naturally receive mouse events by default
- May need to verify mouse events work correctly on QLabel subclass
- If issues arise, may need to set widget to explicitly accept mouse events

---

Generated by /task:plan
