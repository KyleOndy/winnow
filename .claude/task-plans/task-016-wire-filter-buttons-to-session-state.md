# Task 016: Wire filter buttons to session state

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Connect filter button toggles in ThumbnailStrip to update session.show_unmarked/keepers/deletes booleans and emit filter_changed signal. This enables filter state tracking.

## Research Findings

**Existing Code Patterns:**
- Session already has filter state fields (session.py:50-52): `show_unmarked`, `show_keepers`, `show_deletes` (all default True)
- Session already has `filtered_images()` method (session.py:95-116) that uses these flags
- ThumbnailStrip uses PySide6 Signal pattern (thumbnail_strip.py:118): `selection_changed = Signal(list)`
- Signal emission pattern from existing code: `self.selection_changed.emit(list(self.session.selected))` (thumbnail_strip.py:205)
- Buttons connected to handlers using `.clicked.connect(handler)` pattern (seen in ARCHITECTURE.md:337-347)
- Filter buttons exist as placeholders (thumbnail_strip.py:219-224) but are disabled

**Architecture Design:**
From ARCHITECTURE.md:334-347, buttons should be:
- Checkable toggle buttons (`setCheckable(True)`)
- Initially checked (all filters on)
- Connected to `on_filter_toggle` handler
- Stored as instance variables (self.btn_unmarked, self.btn_keepers, self.btn_deletes)

**Signal Pattern:**
From ARCHITECTURE.md:442-448, the handler should:
- Read button states with `.isChecked()`
- Update session booleans
- Emit `filter_changed` signal (no arguments)

## Files to Change

### Modify
- `src/winnow/ui/thumbnail_strip.py:118` - Add `filter_changed = Signal()` after selection_changed
- `src/winnow/ui/thumbnail_strip.py:219-224` - Store buttons as instance variables, make checkable, enable them, and connect to handler
- `src/winnow/ui/thumbnail_strip.py:332` - Add `on_filter_toggle()` method after `_update_selection_indicator()`
- `tests/test_ui/test_main_window.py:161-163` - Update test to verify buttons are enabled (not disabled)

### Create
- New test functions in test_main_window.py for filter button functionality

## Implementation Approach

1. **Add filter_changed signal to ThumbnailStrip class**
   - Add `filter_changed = Signal()` at line 119 (after selection_changed signal)

2. **Update _create_control_bar() method to make buttons functional**
   - Store buttons as instance variables: `self.unmarked_btn`, `self.keepers_btn`, `self.deletes_btn`
   - Make buttons checkable: call `.setCheckable(True)` on each
   - Set buttons initially checked: call `.setChecked(True)` on each (all filters on by default)
   - **Remove** `.setEnabled(False)` calls - buttons should be enabled now
   - Connect each button's clicked signal: `button.clicked.connect(self.on_filter_toggle)`

3. **Implement on_filter_toggle() handler method**
   - Add method after `_update_selection_indicator()` (around line 318)
   - Read button states: `self.unmarked_btn.isChecked()`, etc.
   - Update session state: `self.session.show_unmarked = self.unmarked_btn.isChecked()` (and keepers/deletes)
   - Emit signal: `self.filter_changed.emit()`
   - **Do NOT** call refresh_thumbnails() - that's the next task

4. **Update existing test**
   - In test_main_window.py:161-163, change assertion from `assert not btn.isEnabled()` to `assert btn.isEnabled()`
   - Verify buttons are checkable
   - Verify buttons start as checked

5. **Write new tests for filter button functionality**
   - Test: clicking button updates session state
   - Test: clicking button emits filter_changed signal
   - Test: all three buttons update correct session attributes
   - Test: buttons can be toggled on and off
   - Use pytest-qt's `qtbot.waitSignal()` to verify signal emission (pattern from test_main_window.py:767)

## Testing Strategy

### Automated Tests

**Unit Tests (new test function in test_main_window.py):**
```python
def test_filter_buttons_update_session_state(qapp, tmp_path, qtbot):
    """Test filter buttons update session show_* flags."""
    # Create window with test images
    # Verify initial state (all True)
    # Click unmarked button
    # Assert session.show_unmarked is False
    # Click again
    # Assert session.show_unmarked is True
    # Repeat for keepers and deletes buttons
```

**Signal Tests:**
```python
def test_filter_buttons_emit_signal(qapp, tmp_path, qtbot):
    """Test filter buttons emit filter_changed signal."""
    # Create window
    # Use qtbot.waitSignal(window.thumbnail_strip.filter_changed)
    # Click a filter button
    # Signal should be caught by waitSignal
```

### Validation Commands

```bash
# Run all tests
pytest tests/test_ui/test_main_window.py -v

# Run specific filter tests
pytest tests/test_ui/test_main_window.py::test_filter_buttons_update_session_state -v
pytest tests/test_ui/test_main_window.py::test_filter_buttons_emit_signal -v
```

## Dependencies

**Uses:**
- Existing Session.show_unmarked/keepers/deletes fields (session.py:50-52)
- PySide6.QtCore.Signal for filter_changed signal
- QPushButton.isChecked() to read button state
- QPushButton.setCheckable() and .setChecked() for toggle functionality

**Affects:**
- Session filter state is now mutable through UI
- Future task (refresh_thumbnails) will connect to filter_changed signal
- test_main_window.py test expectations change (buttons now enabled)

## Risks and Unknowns

**Technical Considerations:**
- This task intentionally does NOT implement refresh_thumbnails() - that's explicitly the next task
- Need to ensure buttons start in checked state to match session defaults (all True)
- Signal emission should happen after state update, not before
- Must store buttons as instance variables to access in handler

**Performance:**
- No performance concerns - just updating boolean state and emitting signal

---

Generated by /task:plan
