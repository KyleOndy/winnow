# Task 015: Update ViewingArea for comparison mode

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Modify ViewingArea.set_images() to handle 2+ selected photos by calculating
grid layout, creating ImageWidget for each with synchronized=True, adding to
grid at calculated positions, and registering all with
SynchronizedViewController.

## Research Findings

### Current Implementation Status

**ViewingArea.set_images() (viewing_area.py:144-175):**

- ✅ 0 images: Shows empty label (working)
- ✅ 1 image: Creates single ImageWidget with synchronized=False (working)
- ❌ 2+ images: STUB IMPLEMENTATION - only hides empty label, no widgets created

**Already Complete Components:**

- `calculate_grid_layout()` fully implemented (viewing_area.py:113-142)
- `SynchronizedViewController` fully implemented (viewing_area.py:16-63)
- `ImageWidget` supports synchronized=True parameter (image_widget.py:35)
- Comprehensive tests exist for grid layout algorithm
- Comprehensive tests exist for synchronization controller

### Existing Pattern to Follow

The single image case (lines 162-171) provides the exact pattern:

1. Hide empty label
2. Create ImageWidget with path, session, synchronized flag
3. Connect overlay.status_changed signal to photo_status_changed
4. Add widget to layout at grid position
5. Append widget to image_widgets list
6. **NEW:** Register with sync_controller (only for comparison mode)

### Test Infrastructure

**Existing test fixtures available (conftest.py):**

- `qapp`: QApplication instance (session-scoped)
- `portrait_image`: 100x200px portrait JPEG
- `landscape_image`: 200x100px landscape JPEG
- `square_image`: 100x100px square JPEG

**Test patterns to follow:**

- Use existing fixtures for test images
- Follow test structure in test_viewing_area.py
- Integration tests similar to test_synchronized_view_controller.py

## Files to Change

### Modify

- `src/winnow/ui/viewing_area.py:172-175` - Replace stub with full comparison
  mode implementation

### Create

- `tests/test_ui/test_comparison_mode.py` - New comprehensive test file for
  comparison mode integration

## Implementation Approach

### Step 1: Implement Comparison Mode Logic

Replace the stub at lines 172-175 with complete implementation:

```python
else:
    # Multiple images: comparison mode with synchronized zoom/pan
    self.empty_label.hide()

    # Calculate grid layout
    grid = self.calculate_grid_layout(len(paths))

    # Create ImageWidget for each path
    for i, path in enumerate(paths):
        row, col = grid[i]

        # Create widget with synchronization enabled
        widget = ImageWidget(path, self.session, synchronized=True)

        # Connect overlay status changes
        widget.overlay.status_changed.connect(
            lambda p=path: self.photo_status_changed.emit(p)
        )

        # Add to layout at calculated position
        self.layout().addWidget(widget, row, col)
        self.image_widgets.append(widget)

        # Register with sync controller
        self.sync_controller.add_widget(widget)
```

**Key implementation details:**

- Lambda capture uses `lambda p=path:` to correctly capture loop variable
- synchronized=True enables zoom/pan signal emission
- Grid positions from calculate_grid_layout() used directly
- Each widget gets independent status overlay
- All widgets registered with single sync_controller instance

### Step 2: Write Comprehensive Tests

Create `tests/test_ui/test_comparison_mode.py` with these test cases:

**Basic Widget Creation:**

1. `test_two_images_creates_two_widgets` - Verify 2 widgets created
2. `test_three_images_creates_three_widgets` - Verify 3 widgets created
3. `test_four_images_creates_four_widgets` - Verify 4 widgets created
4. `test_five_images_creates_five_widgets` - Verify 5 widgets created

**Widget Configuration:**

5. `test_widgets_have_synchronized_true` - All widgets have synchronized=True
6. `test_widgets_added_to_correct_grid_positions` - Verify layout positions
7. `test_each_widget_has_own_path` - Each widget displays different image

**Synchronization Controller:**

8. `test_all_widgets_registered_with_controller` - Verify registration
9. `test_zooming_one_widget_zooms_all` - Integration test for zoom sync
10. `test_panning_one_widget_pans_all` - Integration test for pan sync

**Status Overlay:**

11. `test_each_widget_has_status_overlay` - Each has independent overlay
12. `test_overlay_status_changes_emit_signal` - Signal connection works

**Widget Lifecycle:**

13. `test_switching_from_single_to_comparison_clears` - Old widgets cleaned
14. `test_switching_from_comparison_to_single_clears` - Reverse transition
15. `test_empty_label_hidden_in_comparison_mode` - UI state correct

### Step 3: Run Tests and Validation

```bash
# Run new comparison mode tests
pytest tests/test_ui/test_comparison_mode.py -v

# Run all viewing area tests (ensure no regressions)
pytest tests/test_ui/test_viewing_area.py -v

# Run all sync controller tests (ensure no regressions)
pytest tests/test_ui/test_synchronized_view_controller.py -v

# Run full test suite
pytest tests/ -v

# Apply code formatting
ruff format src/ tests/
ruff check src/ tests/
```

## Testing Strategy

### Automated Tests

**Unit Tests:**

- Widget creation for 2-5 images
- Widget configuration (synchronized=True)
- Grid layout position verification
- Status overlay independence

**Integration Tests:**

- Zoom synchronization across multiple widgets
- Pan synchronization across multiple widgets
- Status overlay signal emissions
- Widget lifecycle (creation, switching, cleanup)

**Regression Tests:**

- All existing test_viewing_area.py tests must pass
- All existing test_synchronized_view_controller.py tests must pass
- Single image mode still works correctly
- Empty state still works correctly

### Manual Verification

Not required - implementation is fully testable with automated tests.

## Dependencies

### Uses (Existing Code)

- `self.calculate_grid_layout(count)` - viewing_area.py:113-142
- `ImageWidget(path, session, synchronized)` - image_widget.py:35
- `self.sync_controller.add_widget(widget)` - viewing_area.py:27-35
- `widget.overlay.status_changed` signal - image_widget.py:260
- `self.photo_status_changed` signal - viewing_area.py:77

### Affects

- **ViewingArea.set_images()** - Completes comparison mode stub
- **MainWindow.on_selection_changed()** - Will now properly display 2+ photos
- **User experience** - Users can now compare multiple photos with synced
  zoom/pan
- **No changes** to single-image mode or empty-state behavior

## Risks and Unknowns

### Technical Considerations

**Lambda Capture:**

- Using `lambda p=path:` correctly captures loop variable
- Without `p=path`, lambda would reference last loop value
- This is standard Python pattern for loop variable capture

**Performance:**

- Multiple ImageWidget instances load multiple full-resolution images
- Expected behavior per ARCHITECTURE.md memory management section
- Acceptable for comparison mode (typical 2-5 images)

**Memory:**

- Each widget loads full-res image into memory
- Cleared when selection changes via clear_widgets()
- Matches architecture design for comparison view

### Risk Level

**Low Risk** - Implementation follows established patterns:

- Similar to single image code (just in a loop)
- All components already tested independently
- Comprehensive test coverage planned

## Questions for User

None - implementation approach is clear and well-defined.

---

Generated by /task:plan
