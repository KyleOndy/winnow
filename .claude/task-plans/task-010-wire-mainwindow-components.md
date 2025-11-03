# Task 10: Wire MainWindow components together

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Add set_images() method to ViewingArea (placeholder that just shows/hides empty
label for now) and connect ThumbnailStrip's selection_changed signal to it in
MainWindow. This establishes the signal connection for thumbnail selection to
update the viewing area.

## Research Findings

**Current Implementation:**

- **ViewingArea** (viewing_area.py:11-33):
  - Has QGridLayout with `empty_label` showing "Select photos from thumbnails below"
  - No `set_images()` method exists yet
  - Label is already stored as `self.empty_label` instance variable (from task 009)

- **ThumbnailStrip** (thumbnail_strip.py:118, 202):
  - Has `selection_changed = Signal(list)` defined at line 118
  - Emits signal with list of Path objects in
    `handle_thumbnail_click()` at line 202
  - Already functional and tested (task 008)

- **MainWindow** (main_window.py:57-61):
  - Creates both widgets but NO signal connections exist
  - Both widgets are stored as instance variables
  - Ready for signal connection

**Testing Patterns:**

- Test file: `tests/test_ui/test_main_window.py`
- Uses `qapp`, `portrait_image`, `landscape_image` fixtures from conftest.py
- Test pattern: Create MainWindow, interact with widgets, verify behavior
- Signal testing uses `qtbot.waitSignal()` (example at line 766)

## Files to Change

### Modify

- `src/winnow/ui/viewing_area.py` - Add `set_images()` method
  - Add method that takes `paths: list[Path]` parameter
  - Show `empty_label` when paths list is empty
  - Hide `empty_label` when paths list has items
  - Add type hints and docstring
  - Add Path import from pathlib

- `src/winnow/ui/main_window.py:62` - Connect signal after creating widgets
  - Add signal connection: `thumbnail_strip.selection_changed.connect(viewing_area.set_images)`
  - Place after widget creation (line 61), before layout.addWidget calls

### Create

- `tests/test_ui/test_viewing_area.py` - New test file for ViewingArea
  - Test `set_images()` with empty list shows label
  - Test `set_images()` with paths hides label
  - Test initial state (label visible)

- Update `tests/test_ui/test_main_window.py` - Add integration tests
  - Test signal connection exists
  - Test clicking thumbnail triggers viewing area update
  - Test empty label visibility changes with selection

## Implementation Approach

1. **Add `set_images()` method to ViewingArea** (viewing_area.py)
   - Add `from pathlib import Path` to imports (after line 6)
   - Add method after `__init__` (after line 33)
   - Method signature: `def set_images(self, paths: list[Path]) -> None:`
   - Logic:

     ```python
     if len(paths) == 0:
         self.empty_label.show()
     else:
         self.empty_label.hide()
     ```

   - Docstring explaining this is a placeholder stub for future extension
   - Type hints required per Kyle's guidelines

2. **Connect signal in MainWindow** (main_window.py)
   - After line 61 (after creating thumbnail_strip), add:

     ```python
     # Connect thumbnail selection to viewing area
     self.thumbnail_strip.selection_changed.connect(self.viewing_area.set_images)
     ```

   - Place before layout.addWidget calls

3. **Write ViewingArea unit tests** (create test_viewing_area.py)
   - Import ViewingArea from winnow.ui.viewing_area
   - Test initial state (label visible)
   - Test with empty list (label shown)
   - Test with single path (label hidden)
   - Test with multiple paths (label hidden)
   - Use tmp_path fixture for creating test paths

4. **Write MainWindow integration tests** (extend test_main_window.py)
   - Test clicking thumbnail hides empty label
   - Test deselecting (Ctrl+click) shows label when selection becomes empty
   - Use existing test patterns with QMouseEvent

5. **Run tests and verify**
   - `pytest tests/test_ui/test_viewing_area.py -v`
   - `pytest tests/test_ui/test_main_window.py -v`
   - Ensure all tests pass

## Testing Strategy

### Automated Tests

**Unit Tests** (`test_viewing_area.py` - new file):

- `test_viewing_area_initial_state` - Label visible on creation
- `test_viewing_area_set_images_empty_list` - Empty list shows label
- `test_viewing_area_set_images_single_path` - One path hides label
- `test_viewing_area_set_images_multiple_paths` - Multiple paths hides label
- `test_viewing_area_toggle_visibility` - Hide then show works correctly

**Integration Tests** (add to `test_main_window.py`):

- `test_thumbnail_selection_hides_empty_label` - Click thumbnail,
  label hidden
- `test_thumbnail_deselection_shows_empty_label` - Ctrl+click to
  deselect, label shown

### Manual Verification

Not needed - comprehensive automated tests cover all behavior.
The change is internal wiring only.

## Dependencies

- Uses: `Path` from pathlib (need to add import to viewing_area.py)
- Affects: ViewingArea now responds to ThumbnailStrip selection changes
- Integration: Signal-slot connection between ThumbnailStrip and ViewingArea
- Next task: Will extend `set_images()` to create and display ImageWidget instances

## Risks and Unknowns

**None identified** - Straightforward implementation:

- Both widgets already exist and are tested
- Signal already emits correct data type (`list[Path]`)
- Method signature matches signal signature (PySide6 handles conversion)
- Following established Qt signal/slot patterns from existing codebase
- Simple show/hide logic with no complex state

---

Generated by /task:plan
