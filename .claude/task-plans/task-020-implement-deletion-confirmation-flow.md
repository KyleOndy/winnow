# Task 20: Implement deletion confirmation flow

**Created:** 2025-11-04
**Status:** IN PROGRESS

## Task Description

Add closeEvent() handler to MainWindow that checks session.count_deletes(),
shows QMessageBox confirmation if > 0, calls delete_marked_files() on
confirmation, and handles errors gracefully (print failures, continue with
rest).

## Research Findings

### Existing Code Structure

**MainWindow** (`src/winnow/ui/main_window.py`):

- closeEvent() stub exists at line 277-289 with explicit TODOs for this task
- Already imports QCloseEvent from PySide6.QtGui (line 10)
- Has access to self.session
- QMessageBox NOT imported yet - need to add it
- QMessageBox used elsewhere in codebase based on grep results

**Session** (`src/winnow/core/session.py`):

- count_deletes() method exists at line 126-132, returns len(self.deletes)
- delete_marked_files() method does NOT exist - must implement
- self.deletes is a set[Path] tracking photos marked for deletion
- PhotoStatus.DELETE enum value already defined

**Current State**:

- No actual file deletion happens anywhere in codebase yet
- No Path.unlink() calls found in any existing code
- Photos can be marked for deletion but files remain on disk
- This task adds the actual file deletion functionality

**Test Patterns** (`tests/test_ui/test_main_window.py`):

- Tests use pytest framework with qtbot and qapp fixtures
- Tests use tmp_path fixture for creating temporary test directories
- Tests create actual files with Path.touch()
- Test naming: test_<functionality>_<specific_case>
- QMessageBox testing uses qtbot.waitUntil and clickButton()

## Files to Change

### Modify

**`src/winnow/core/session.py:132`** - Add delete_marked_files() method

- Insert new method after count_deletes() (line 132)
- Implements actual file deletion with error handling
- Returns list of paths that failed to delete

**`src/winnow/ui/main_window.py:11`** - Add QMessageBox import

- Update existing import from PySide6.QtWidgets
- Change: `from PySide6.QtWidgets import QLabel, QMainWindow, QStatusBar, QVBoxLayout, QWidget`
- To: `from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QStatusBar, QVBoxLayout, QWidget`

**`src/winnow/ui/main_window.py:277-289`** - Replace closeEvent() stub

- Replace stub implementation with full deletion confirmation logic
- Check count, show dialog, call delete method, handle errors
- Always accept event to allow window to close

### Create

**`tests/test_ui/test_main_window_close.py`** - New test file

- Tests for closeEvent behavior with/without deletes
- Tests for delete_marked_files() method
- Tests for error handling and partial failures

## Implementation Approach

### Step 1: Add delete_marked_files() to Session class

In `src/winnow/core/session.py` after count_deletes() method (line 132):

```python
def delete_marked_files(self) -> list[Path]:
    """Delete all files marked for deletion.

    Attempts to delete each file in the deletes set. If a file cannot
    be deleted (permission error, file not found, etc.), it is skipped
    and added to the failed list. The session state is not modified.

    Returns:
        List of paths that failed to delete (empty if all succeeded).
    """
    failed = []
    for path in self.deletes:
        try:
            path.unlink()
        except OSError as e:
            failed.append(path)
    return failed
```

Key decisions:

- Use OSError as base exception (catches PermissionError, FileNotFoundError, etc.)
- Don't modify self.deletes - keep session state as-is
- Return failed paths for caller to handle
- Simple, explicit error handling per task requirements

### Step 2: Import QMessageBox in MainWindow

In `src/winnow/ui/main_window.py` line 11, add QMessageBox to imports:

```python
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QStatusBar, QVBoxLayout, QWidget
```

### Step 3: Implement closeEvent() logic

Replace stub at line 277-289 with full implementation:

```python
def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
    """Handle window close event with deletion confirmation.

    If photos are marked for deletion, shows a confirmation dialog.
    On confirmation, attempts to delete the files and reports any failures.
    The window always closes regardless of deletion success.

    Args:
        event: The close event to accept or ignore.
    """
    delete_count = self.session.count_deletes()

    if delete_count > 0:
        # Show confirmation dialog
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Delete {delete_count} marked file{'s' if delete_count != 1 else ''}? "
            "This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No  # Default to No for safety
        )

        if reply == QMessageBox.StandardButton.Yes:
            # Attempt deletion
            failed = self.session.delete_marked_files()

            # Report failures if any
            if failed:
                import sys
                for path in failed:
                    print(f"Failed to delete: {path}", file=sys.stderr)

    # Always accept close event
    event.accept()
```

Key decisions:

- Use QMessageBox.question() for Yes/No dialog
- Default to "No" button for safety (prevents accidental deletion)
- Plural handling: "1 file" vs "2 files"
- Print failures to stderr as per task requirements
- Always accept event (window closes even if deletion fails)

### Step 4: Write comprehensive tests

Create `tests/test_ui/test_main_window_close.py`:

Tests to write:

1. `test_close_event_no_deletes_no_dialog()` - Closes without dialog when no deletes
2. `test_close_event_with_deletes_shows_dialog()` - Dialog appears when deletes exist
3. `test_close_event_cancel_still_closes()` - Window closes even if user cancels
4. `test_close_event_confirm_deletes_files()` - Files actually deleted on confirmation
5. `test_delete_marked_files_success()` - All files deleted successfully
6. `test_delete_marked_files_permission_error()` - Handles permission errors gracefully
7. `test_delete_marked_files_mixed_results()` - Partial success/failure handling

## Testing Strategy

### Automated Tests

**Unit tests for Session.delete_marked_files()**:

- Test successful deletion of all marked files
- Test handling of readonly/permission-denied files
- Test handling of already-deleted files (FileNotFoundError)
- Test returning correct list of failed paths

**Integration tests for MainWindow.closeEvent()**:

- Test dialog appears only when count_deletes() > 0
- Test dialog has correct message and button setup
- Test clicking "No" closes window without deleting files
- Test clicking "Yes" calls delete_marked_files() and deletes files
- Test window always closes regardless of deletion outcome
- Use qtbot.waitUntil() to wait for dialog appearance
- Use QMessageBox.button().click() to simulate user interaction

### Manual Verification

- [ ] Launch app with test images: `python -m winnow tests/fixtures/test_images/`
- [ ] Mark 3-4 photos for deletion using D button
- [ ] Close window - confirmation dialog should appear
- [ ] Verify dialog message shows correct count
- [ ] Click "No" - window closes, check files still exist on disk
- [ ] Reopen app, mark same photos for deletion
- [ ] Close window, click "Yes" - window closes
- [ ] Check file system - marked photos should be deleted
- [ ] Test with readonly file - verify graceful handling (error printed, continues)

### Validation Commands

```bash
# Run the new closeEvent tests
pytest tests/test_ui/test_main_window_close.py -v

# Run all main window tests
pytest tests/test_ui/test_main_window.py -v

# Run session tests (includes new delete_marked_files)
pytest tests/test_core/test_session.py -v

# Run all tests to ensure no regressions
pytest tests/ -v

# Test with actual app (manual verification)
python -m winnow tests/fixtures/test_images/
```

## Dependencies

**Uses:**

- Session.count_deletes() - existing method at session.py:126
- Session.deletes - existing set attribute
- PySide6.QtWidgets.QMessageBox - for confirmation dialog
- PySide6.QtGui.QCloseEvent - already imported
- Path.unlink() - standard library pathlib method

**Affects:**

- Application shutdown behavior when photos marked for deletion
- Files on disk (actual deletion now occurs)
- User workflow - adds safety confirmation before destructive action

## Risks and Considerations

**Critical UX concern:**

- File deletion is irreversible
- Confirmation dialog must be clear and default to safe option (No)
- Error messages should be informative

**Error handling:**

- Permission errors must not crash the application
- Failed deletions should be reported but not block window close
- Edge case: file deleted between marking and closeEvent (handle FileNotFoundError)

**Testing:**

- Must test actual file deletion (not just mocking)
- Must test permission errors (create readonly files in tests)
- Must verify window always closes (even on errors)

**Performance:**

- Deletion is synchronous (blocks close momentarily)
- Acceptable for MVP - typically small number of files
- Future enhancement: async deletion with progress indicator

## Questions for User

None - ready to implement. The task description is clear and all requirements are well-defined.

---

Generated by /task:plan
