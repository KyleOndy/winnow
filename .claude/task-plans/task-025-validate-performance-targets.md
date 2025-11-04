# Task 25: Validate performance targets

**Created:** 2025-11-04
**Status:** IN PROGRESS

## Task Description

Measure and verify: initial load time < 500ms, selection change < 100ms, zoom/pan frame rate at 60fps, and smooth handling of 300 photos. Profile any bottlenecks found.

## Research Findings

**Existing Performance Testing:**

- One performance test exists in `tests/test_ui/test_thumbnail_strip.py:287-348` (`test_zoom_performance_200_thumbnails`)
- Uses `time.perf_counter()` for timing measurements
- Marked with `@pytest.mark.slow` decorator
- Asserts performance targets with clear error messages

**Performance Targets (from GOALS.md and TASKS.md):**

- Initial load time < 500ms (first thumbnails visible)
- Selection change < 100ms (selection to display in viewing area)
- Zoom/pan at 60fps (16ms per frame target)
- Handle 300 photos smoothly

**Key Components:**

- `MainWindow.__init__()` - initializes session and loads thumbnails (initial load)
- `ThumbnailStrip.handle_thumbnail_click()` → `ViewingArea.set_images()` (selection change)
- `ImageWidget.update_display()` - handles pan operations
- `ImageWidget.set_zoom()` - handles zoom operations
- `ThumbnailStrip` - manages thumbnail display and filtering

**Test Patterns:**

- `conftest.py` provides fixtures: `qapp`, `session`, `thumbnailer`, `main_window`
- Test images in `tests/fixtures/` (portrait.jpg, landscape.jpg, square.jpg)
- `tests/fixtures/aspect_ratio_images.py` can generate test images
- Uses `shutil.copy()` to create large test sets (see test_thumbnail_strip.py:306-321)

## Files to Change

### Create

- `tests/test_ui/test_performance.py` - New comprehensive performance validation test suite

## Implementation Approach

### 1. Create performance test file structure

Create `tests/test_ui/test_performance.py` with:

- Import necessary modules (pytest, time, shutil, Path)
- Import application components (MainWindow, Session, ViewingArea, ImageWidget, etc.)
- Mark all tests with `@pytest.mark.slow` since they involve timing measurements

### 2. Test initial load time (< 500ms target)

**Test: `test_initial_load_performance_300_photos()`**

Measures time from MainWindow initialization to first thumbnails being displayed.

Implementation:

1. Create temp directory with 300 test images (copy fixture images)
2. Measure: `start = time.perf_counter()`
3. Create MainWindow: `window = MainWindow(test_dir)`
4. Wait for initial thumbnail generation (check `len(window.thumbnail_strip.thumbnail_widgets)`)
5. Calculate: `elapsed = time.perf_counter() - start`
6. Assert: `elapsed < 0.5` (500ms target)

**Notes:**

- Need to process Qt events to allow thumbnail generation: `qapp.processEvents()`
- May need to wait for thumbnails to be created in a loop
- The 500ms target is for "first thumbnails visible", not all thumbnails loaded

### 3. Test selection change time (< 100ms target)

**Test: `test_selection_change_performance()`**

Measures time from thumbnail selection to viewing area display update.

Implementation:

1. Create MainWindow with ~10-20 test images (enough to be realistic)
2. Select first image to warm up caches
3. Measure selection change:
   - `start = time.perf_counter()`
   - `window.thumbnail_strip.handle_thumbnail_click(image_path, False, False)`
   - `qapp.processEvents()` to process signals
   - `elapsed = time.perf_counter() - start`
4. Verify viewing area updated: check `window.viewing_area.current_paths`
5. Assert: `elapsed < 0.1` (100ms target)
6. Repeat for multiple images to get average

**Test multiple scenarios:**

- Single image selection
- Switching between images (cache warm)
- Comparison mode (2-4 images selected)

### 4. Test zoom/pan frame rate (60fps / 16ms target)

**Test: `test_zoom_pan_frame_rate()`**

Measures pan operation time per frame at various zoom levels.

Implementation:

1. Create MainWindow with single large test image
2. Load image in viewing area
3. Set zoom to 2.0x (200%)
4. Simulate pan operations:
   - For 10 iterations:
     - `start = time.perf_counter()`
     - Update pan offset: `image_widget.set_pan(x, y)`
     - `qapp.processEvents()`
     - `elapsed = time.perf_counter() - start`
     - Track max elapsed time
5. Assert: `max_elapsed < 0.017` (16.67ms for 60fps)

**Test at multiple zoom levels:**

- 1.0x (fit to window)
- 2.0x (200%)
- 4.0x (400%)

**Note:** The existing cache architecture (task-019) already optimizes this, so test should pass.

### 5. Test handling 300 photos

**Test: `test_300_photo_handling()`**

Validates that all operations remain smooth with 300 photos loaded.

Implementation:

1. Create temp directory with 300 test images
2. Create MainWindow and wait for initial load
3. Test key operations with timing:
   - Scroll through thumbnails
   - Select/deselect images
   - Filter toggle (show/hide deletes)
   - Multiple selection (comparison mode)
4. Assert all operations complete in reasonable time
5. Check memory usage doesn't exceed expected bounds

### 6. Add profiling utilities

If any test fails, include profiling helpers:

**Function: `profile_bottlenecks(func, *args, **kwargs)`**

Uses Python's `cProfile` to identify bottlenecks:

```python
import cProfile
import pstats
from io import StringIO

profiler = cProfile.Profile()
profiler.enable()
result = func(*args, **kwargs)
profiler.disable()
# Print stats showing top time consumers
```

This helps identify specific bottlenecks when targets aren't met.

### 7. Structure the test file

```python
"""Performance validation tests for Winnow.

Tests validate performance targets:
- Initial load time < 500ms
- Selection change < 100ms
- Zoom/pan at 60fps (16ms per frame)
- Smooth handling of 300 photos

All tests marked as slow since they involve timing measurements
and large test datasets.
"""

# Imports...

@pytest.fixture
def large_image_set(tmp_path, portrait_image, landscape_image, square_image):
    """Create directory with 300 test images."""
    # Implementation...

@pytest.mark.slow
def test_initial_load_performance_300_photos(...):
    # Implementation...

@pytest.mark.slow
def test_selection_change_performance(...):
    # Implementation...

# ... more tests
```

## Testing Strategy

### Automated Tests

All tests are automated performance measurements in the new test file:

- `test_initial_load_performance_300_photos()` - Validates < 500ms initial load
- `test_selection_change_performance()` - Validates < 100ms selection change
- `test_selection_change_comparison_mode()` - Validates multi-select performance
- `test_zoom_pan_frame_rate_2x()` - Validates 60fps at 200% zoom
- `test_zoom_pan_frame_rate_4x()` - Validates 60fps at 400% zoom
- `test_300_photo_handling()` - Validates smooth operation with 300 photos
- `test_thumbnail_strip_scroll_performance()` - Validates smooth scrolling

Each test:

- Uses `time.perf_counter()` for high-resolution timing
- Processes Qt events properly with `qapp.processEvents()`
- Includes clear assertion messages with actual vs target time
- Marked with `@pytest.mark.slow`

### Manual Verification

After running automated tests:

- [ ] Run tests with `-v` flag to see timing details for each test
- [ ] If any test fails, examine the failure message for actual timing
- [ ] Run tests multiple times to ensure consistent results (not flaky)
- [ ] Review profiling output if bottlenecks are found
- [ ] Manually test the application with a directory of 300+ real photos

### Validation Commands

```bash
# Run all performance tests
pytest tests/test_ui/test_performance.py -v -s -m slow

# Run specific performance test
pytest tests/test_ui/test_performance.py::test_initial_load_performance_300_photos -v -s

# Run all slow tests (includes existing thumbnail zoom test)
pytest -m slow -v -s

# Run tests and show timing for all operations
pytest tests/test_ui/test_performance.py -v -s --tb=short
```

## Dependencies

**Uses:**

- Existing test fixtures from `conftest.py` (qapp, portrait_image, landscape_image, square_image)
- `time.perf_counter()` for high-resolution timing (same as existing performance test)
- `shutil.copy()` for creating large test datasets
- `tmp_path` pytest fixture for temporary directories
- Qt event processing: `qapp.processEvents()`

**Follows patterns from:**

- `tests/test_ui/test_thumbnail_strip.py:287-348` (existing performance test)
- Test fixture usage across all test files

**Tests these components:**

- `MainWindow` initialization and loading
- `ThumbnailStrip` display and selection
- `ViewingArea.set_images()` selection handling
- `ImageWidget` zoom and pan operations
- `Session` state management with large datasets

## Risks and Considerations

**Technical Risks:**

- **Timing variance**: Test execution time can vary based on system load
  - Mitigation: Use generous margins, run multiple iterations, mark as `@pytest.mark.slow`
  - Accept that CI systems may be slower than development machines

- **Qt event processing**: Must properly wait for signals/slots to complete
  - Mitigation: Use `qapp.processEvents()` after operations that trigger signals
  - May need `QTest.qWait()` for operations that update asynchronously

- **Test fixture size**: Creating 300 images takes disk space and time
  - Mitigation: Use `tmp_path` for automatic cleanup
  - Copy small test images (portrait.jpg is ~1KB) rather than generating large ones

- **Image cache initialization**: Cache loading happens asynchronously in background
  - Mitigation: Initial load test measures "first thumbnails visible", not full cache load
  - May need to disable cache in some tests to measure component-specific performance

**Performance Notes:**

- Initial load test measures thumbnail generation only (not full image cache)
- Selection change should be fast due to existing thumbnail cache
- Zoom/pan performance already validated by task-019 (should pass easily)
- 300 photo test validates memory usage and UI responsiveness

**Test Environment:**

- Tests run in-memory with small test images (~100-200px)
- Real-world performance may differ with actual camera JPEGs (4000x3000+)
- Consider this validation of architectural performance, not absolute guarantees

## Questions for User

None - ready to implement. This follows established test patterns and measures all specified performance targets systematically.

---

Generated by /task:plan
