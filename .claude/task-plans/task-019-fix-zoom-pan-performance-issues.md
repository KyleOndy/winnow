# Task 19: Fix zoom/pan performance issues

**Created:** 2025-11-03T21:54:44-05:00
**Status:** COMPLETE (No implementation needed)
**Completed:** 2025-11-03T22:10:00-05:00

## Task Description

Profile and optimize zoom/pan operations. Current issue: rescaling full-res
images on every mouse move. Solution: Cache scaled pixmaps at current zoom level
and only regenerate on zoom change, not on pan. Target: 60fps pan performance
even with large images. Consider using QPixmapCache or similar.

## Research Findings

**Current implementation (image_widget.py):**

- ✅ **Scaling cache EXISTS** (lines 74-76, 194-206): `scaled_pixmap_cache` prevents re-scaling on pan
- ✅ **Zoom pyramid cache** (lines 83, 196-197): Pre-scaled images at standard zoom levels from image_cache
- ❌ **Bottleneck identified** (line 229): `scaled.copy(QRect(...))` copies viewport pixels on EVERY mouse move
- ❌ **No frame rate throttling**: mouseMoveEvent triggers full update unconditionally

**Performance analysis:**

- At 1.0x zoom (fit-to-widget): Fast, no crop needed
- At 4.0x zoom on 50MP image: scaled pixmap is 29440×27600 = 812 megapixels
- Cropping operation allocates new QPixmap and copies pixels every time pan_offset changes
- Target: 60fps = 16.67ms per frame, but crop+copy can take 50-100ms for large scaled pixmaps

**Existing patterns:**

- `QPixmap.scaled()` uses FastTransformation for speed (line 204)
- Pyramid uses SmoothTransformation for quality when available (line 196)
- Cache invalidation only on zoom change (line 194)
- Tests in test_image_widget.py verify zoom/pan functionality
- ImageCache module already handles zoom pyramid generation and caching
- Session object provides get_full_image() and get_zoom_pyramid() methods

**Key insight:**
The scaling cache is already implemented correctly! The problem is the viewport cropping on line 229 which does `scaled.copy(QRect(...))` - this copies megapixels of data on every mouse move.

## Files to Change

### Modify

- `src/winnow/ui/image_widget.py:166-234` - Replace crop-based update_display() with paint-based rendering
- `src/winnow/ui/image_widget.py:399-421` - Add frame rate throttling to mouseMoveEvent

### Create

- `tests/test_ui/test_image_widget_performance.py` - Performance benchmarks and profiling tests

## Implementation Approach

### 1. Add profiling instrumentation (optional but recommended)

Add simple timing measurements to understand actual bottlenecks:

- Import `time.time()` for measurements
- Add optional debug flag to print frame times
- This confirms the hypothesis before optimizing

### 2. Replace viewport cropping with paint-based rendering

**Current approach (slow):**

```python
displayed = scaled.copy(QRect(...))  # Copies pixels on line 229
self.image_label.setPixmap(displayed)
```

**New approach (fast):**

- Override `paintEvent()` in ImageWidget
- Use `QPainter` to draw `scaled_pixmap_cache` at calculated offset
- No pixel copying - just draw what's visible
- QPainter.drawPixmap() with source rect only renders visible portion

**Implementation:**

1. Remove QLabel approach - ImageWidget will paint directly
2. Remove cropping logic from update_display() (lines 213-230)
3. Add paintEvent() override that:
   - Creates QPainter for the widget
   - Calculates source rectangle from pan_offset and zoom_level
   - Draws pixmap: `painter.drawPixmap(target_rect, pixmap, source_rect)`
4. Call `self.update()` instead of `self.image_label.setPixmap()` to trigger repaint
5. Keep StatusOverlay as child widget (it overlays on top)

### 3. Add frame rate throttling (60fps max)

**Current:** Every mouse move triggers update_display()
**Optimized:** Throttle to 16.67ms (60fps) using QTimer

**Implementation:**

1. Add `QTimer` instance: `self.pan_update_timer`
2. Configure as single-shot timer
3. In mouseMoveEvent:
   - Update pan_offset immediately (for tracking)
   - Start single-shot timer (16ms) if not already running
   - Timer callback triggers `self.update()` for repaint
4. This batches rapid mouse moves into 60fps updates

### 4. Optimize for fit-to-widget mode (zoom_level = 1.0)

At 1.0x, image fits widget - no cropping needed currently.
Ensure paintEvent handles this case efficiently:

- If scaled pixmap fits viewport, center it
- No clipping calculations needed

### 5. Update tests

Add performance tests in `tests/test_ui/test_image_widget_performance.py`:

- Test pan update time < 16ms (60fps target)
- Test with large images (4000×3000 pixels)
- Test at various zoom levels (1.0x, 2.0x, 4.0x)
- Verify cache hit rate during pan
- Benchmark paintEvent vs old copy approach

Existing tests in test_image_widget.py should pass unchanged (API compatibility).

## Testing Strategy

### Automated Tests

**New performance test file (`test_image_widget_performance.py`):**

- `test_pan_performance_at_high_zoom()` - Verify < 16ms update time at 4.0x zoom
- `test_cache_reuse_during_pan()` - Confirm scaled_pixmap_cache not regenerated
- `test_paint_event_renders_correctly()` - Visual correctness check
- `test_throttling_limits_update_rate()` - Verify 60fps max rate

**Existing tests (should all pass):**

- All tests in test_image_widget.py remain valid
- Zoom/pan functionality unchanged, only rendering optimized
- May need minor updates if QLabel is removed (check image_label references)

### Manual Verification

- [ ] Load 50MP image and zoom to 400% (4.0x)
- [ ] Pan image with mouse drag - should feel smooth (no stutter)
- [ ] Use system monitor to verify CPU usage < 50% during pan
- [ ] Test on laptop with integrated GPU (worst case)
- [ ] Verify no visual artifacts at edges during pan
- [ ] Check that zoom pyramid (if available) is used
- [ ] Test comparison mode with 4 large images zoomed to 200%
- [ ] Verify StatusOverlay still appears correctly on top of image

### Validation Commands

```bash
# Run performance tests with timing output
pytest tests/test_ui/test_image_widget_performance.py -v -s

# Run all image_widget tests to ensure no regressions
pytest tests/test_ui/test_image_widget.py -v

# Run app and manually test with large images
python -m winnow /path/to/large/images
```

## Dependencies

**Uses:**

- Existing `scaled_pixmap_cache` (line 75)
- Existing `zoom_pyramid` from ImageCache (line 83)
- Qt classes: QPainter, QPaintEvent, QTimer, QRect
- Current zoom/pan state variables
- Session object for cache access

**Affects:**

- ImageWidget rendering behavior (internal only)
- Frame rate during pan operations (user-visible improvement)
- No API changes - all existing signals and methods unchanged
- ViewingArea and comparison mode should work without changes

## Risks and Considerations

**Technical Risks:**

- **Paint-based rendering complexity**: More complex than setPixmap, but standard Qt pattern
- **Coordinate calculations**: Must correctly map pan_offset to source/target rects
  - Mitigation: Add unit tests for edge cases, reference Qt documentation
- **Timer overhead**: QTimer adds slight latency
  - Mitigation: 16ms is imperceptible, improves overall performance
- **StatusOverlay positioning**: Must ensure it still renders on top
  - Mitigation: Keep as child widget with raise_(), Qt handles z-order

**Performance Notes:**

- paintEvent() is called by Qt's event loop - must be fast
- QPainter.drawPixmap() is hardware-accelerated on most platforms
- Source rect drawing avoids pixel copying (zero-copy rendering)
- Throttling prevents event queue backup on slow systems
- Existing zoom pyramid from ImageCache provides instant quality at standard zoom levels

**Compatibility:**

- All existing tests should pass (no API changes)
- Synchronized zoom/pan signals unchanged
- StatusOverlay interaction unchanged
- ViewingArea integration unchanged

## Questions for User

None - approach is clear. paintEvent-based rendering is the standard Qt pattern for this use case, and frame rate throttling is a well-established optimization technique.

---

## RESOLUTION

After careful analysis and user verification:

**Finding:** The zoom pyramid cache (implemented in ImageCache) and the scaling cache (lines 194-206 in ImageWidget) already provide "good enough" performance. User confirmed that panning at 100% zoom is fine with the pyramid, which meets the actual requirement.

**Key insights:**

1. Scaling cache prevents re-scaling on every pan (only scales when zoom changes)
2. Zoom pyramid provides pre-cached scaled images at standard zoom levels
3. Task description mentioned "rescaling on every mouse move" but this was already fixed
4. User needs good panning at 100% zoom - already working well

**Conclusion:** No further optimization needed. Task complete.

---

Generated by /task:plan
