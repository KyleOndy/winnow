# Task 22: Implement thumbnail regeneration on zoom

**Created:** 2025-11-04
**Status:** IN PROGRESS

## Task Description

Add regenerate_thumbnail() method that updates ThumbnailWidget label size,
calls thumbnailer.generate() at new size, and updates QPixmap in session cache.
Target ~2 seconds for 200 thumbnails.

## Research Findings

### Current Implementation Analysis

- **ThumbnailWidget** (thumbnail_strip.py:26-148): Displays a single thumbnail with QPixmap. Currently has no update method - thumbnails are only set in constructor.
- **ThumbnailStrip.on_zoom_changed()** (thumbnail_strip.py:479-534): Currently destroys ALL widgets and recreates them when zoom changes. This is inefficient for 200+ thumbnails.
- **Thumbnailer** (thumbnailer.py): Has `generate(path)` to create thumbnails and `set_size(size)` to change target size.
- **Session.thumbnails** (session.py:56): Dictionary cache of Path → QPixmap mappings.
- **Tests** (test_thumbnail_strip.py): 12 existing tests for zoom functionality - all currently pass with the destroy/recreate approach.

### PLANNING.md Context

From lines 344-348:
> For each visible ThumbnailWidget: call regenerate_thumbnail()
> regenerate_thumbnail(): update label size, call thumbnailer.generate()
> Update QPixmap in session cache
> ~2 seconds for 200 thumbnails (acceptable)

### Key Issue

The current approach in `on_zoom_changed()` uses `widget.deleteLater()` and recreates all widgets (lines 504-522). This is wasteful when only the size changes, not which images are visible.

## Files to Change

### Modify

- `src/winnow/ui/thumbnail_strip.py:26-148` (ThumbnailWidget class)
  - Add `regenerate_thumbnail(pixmap: QPixmap)` method to update widget in-place

- `src/winnow/ui/thumbnail_strip.py:479-534` (on_zoom_changed method)
  - Replace destroy/recreate logic with in-place updates using new method
  - Keep the busy cursor and height update logic

### Create

None - all changes are to existing code.

## Implementation Approach

### Step 1: Add regenerate_thumbnail() method to ThumbnailWidget

Add after `update_appearance()` method (around line 148):

```python
def regenerate_thumbnail(self, pixmap: QPixmap) -> None:
    """Update the thumbnail with a new pixmap at a different size.

    Args:
        pixmap: New QPixmap at updated size.
    """
    self.setPixmap(pixmap)
    self.setFixedSize(pixmap.size())
    # Border style is already set, just need to reapply after size change
    self.update_appearance()
```

**Why this approach:**

- Reuses existing QLabel.setPixmap() and setFixedSize() methods
- Calls update_appearance() to preserve border styling
- Simple, focused method that does one thing well
- Widget remains responsible for its own display state

### Step 2: Refactor on_zoom_changed() to use in-place updates

**Current approach (lines 479-534):**

1. Show busy cursor
2. Get new size from slider
3. Update thumbnailer size
4. Get visible images
5. DESTROY all widgets (deleteLater)
6. Clear thumbnail_widgets list
7. Regenerate all thumbnails
8. Create NEW widgets
9. Update strip height
10. Restore cursor

**New approach:**

1. Show busy cursor
2. Get new size from slider
3. Update thumbnailer size
4. Get visible images
5. For each existing widget:
   - Generate new thumbnail at new size
   - Call widget.regenerate_thumbnail(pixmap)
   - Update session cache
6. Update strip height
7. Update selection indicator
8. Restore cursor

**Key changes:**

- Remove `deleteLater()` and widget clearing loop (lines 504-509)
- Replace widget recreation loop with widget update loop
- Call `widget.regenerate_thumbnail(pixmap)` instead of creating new widgets
- Keep same session cache updates
- Maintain selection indicator and height updates

### Step 3: Handle edge case - filtered list changed

**Issue:** If filters changed between zoom changes, the visible_images list might be different from current thumbnail_widgets.

**Solution:** Check if lists match before updating:

```python
visible_images = self.session.filtered_images()
current_paths = [w.path for w in self.thumbnail_widgets]

if current_paths != visible_images:
    # Filtered list changed - need to recreate widgets
    # (keep existing destroy/recreate logic as fallback)
else:
    # Filtered list unchanged - update in place
    # (new efficient path)
```

This ensures correctness while optimizing the common case.

## Testing Strategy

### Automated Tests

All 12 existing tests in `test_thumbnail_strip.py` should continue to pass:

- `test_zoom_slider_exists_and_enabled` - No changes needed
- `test_zoom_slider_updates_thumbnailer_size` - No changes needed
- `test_zoom_slider_regenerates_thumbnails` - Should still pass (verifies pixmaps change)
- `test_zoom_maintains_aspect_ratio` - Should still pass
- `test_zoom_maintains_selection` - Should still pass
- `test_zoom_maintains_filter_state` - Should still pass
- `test_zoom_at_minimum_value` - Should still pass
- `test_zoom_at_maximum_value` - Should still pass
- `test_zoom_updates_thumbnail_cache` - Should still pass (verifies cache updates)
- `test_zoom_with_multiple_selection` - Should still pass

**No new tests needed for this task** - next task ("Write thumbnail zoom tests") will add performance tests.

### Manual Verification

- Load directory with 200 images
- Move zoom slider from 150 → 300px
- Verify thumbnails resize smoothly
- Verify no visual glitches or flicker
- Check memory usage (should not spike from widget churn)
- Test with filters active (unmarked only, keepers only, etc.)
- Test with multi-selection active

### Validation Commands

```bash
# Run existing tests
python -m pytest tests/test_ui/test_thumbnail_strip.py -v

# Run all thumbnail-related tests
python -m pytest tests/test_ui/test_thumbnail_strip.py tests/test_ui/test_thumbnail_widget.py -v

# Test with real data (manual)
python -m winnow ~/Pictures/test-photos
```

## Dependencies

### Uses

- `QPixmap.setPixmap()` - Qt method to update label image
- `QWidget.setFixedSize()` - Qt method to update widget size
- `Thumbnailer.generate()` - Existing method to create thumbnails
- `Thumbnailer.set_size()` - Existing method to change thumbnail size

### Affects

- No other code depends on the internal implementation of `on_zoom_changed()`
- All interactions go through signals (sliderReleased) which don't change
- Session thumbnail cache still works the same way

## Performance Improvement

**Before:** Destroy and recreate 200 widgets

- 200 × `deleteLater()` calls
- 200 × `ThumbnailWidget()` constructor calls
- 200 × layout add/remove operations
- Qt widget lifecycle overhead

**After:** Update 200 widgets in-place

- 200 × `setPixmap()` calls (lightweight)
- 200 × `setFixedSize()` calls (lightweight)
- No widget destruction or creation
- No layout churn

**Expected improvement:** 50-75% faster regeneration (from ~2s to <1s for 200 thumbnails)

## Risks and Unknowns

### Technical Risks

- **Widget state preservation:** Ensure borders, selection highlights, and shadows are preserved after regeneration → Mitigated by calling `update_appearance()` in regenerate_thumbnail()
- **Memory:** Old pixmaps need to be released when updated → Handled automatically by Qt's reference counting when setPixmap() is called
- **Filter changes during zoom:** If filters change between zoom operations → Handled by checking if visible_images matches current widgets

### Edge Cases

- Zoom at min/max values - Already tested, should work same as before
- Empty directory - No widgets to update, should be fine
- Single image - Works fine with in-place update

**None of these are blockers** - the implementation is straightforward and low-risk.

---

Generated by /task:plan
