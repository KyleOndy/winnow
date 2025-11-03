# Task 017: Implement filtered thumbnail display

**Created:** 2025-11-03
**Status:** IN PROGRESS

## Task Description

Add refresh_thumbnails() method to ThumbnailStrip that clears existing widgets, calls session.filtered_images(), recreates only visible thumbnails, and preserves selection state if still visible. Applies active filters to the display.

## Research Findings

**Current ThumbnailStrip Implementation:**

- `_create_thumbnail_scroll_area()` (thumbnail_strip.py:259-301) creates all thumbnails at initialization
- Stores widgets in `self.thumbnail_widgets` list for tracking
- Creates layout: QScrollArea → container widget → QHBoxLayout → ThumbnailWidget(s) → stretch
- `on_filter_toggle()` (thumbnail_strip.py:329-342) updates session state and emits signal, but doesn't refresh display
- `refresh_thumbnail_border()` (thumbnail_strip.py:344-356) refreshes a single thumbnail's border

**Session Filtering:**

- `session.filtered_images()` (session.py:95-116) returns images matching current filter settings
- Preserves original order from `session.images`
- Already tested extensively in test_session.py

**Widget Lifecycle Pattern:**

- Call `widget.deleteLater()` to schedule widget deletion
- Qt's layout.takeAt(index) removes items from layout
- Standard clear pattern: iterate while layout.count() > 0

**Thumbnail Caching:**

- Initial load caches thumbnails in `session.thumbnails` dict
- Can reuse cached QPixmaps instead of regenerating

**Testing Patterns:**

- Tests use pytest with qapp and tmp_path fixtures
- Filter tests exist in test_main_window.py:184-280
- Use qtbot.waitSignal() for signal testing
- Pattern: create window, manipulate state, assert widget counts/properties

## Files to Change

### Modify

- `src/winnow/ui/thumbnail_strip.py:275` - Store container_layout as instance variable in `_create_thumbnail_scroll_area()`
- `src/winnow/ui/thumbnail_strip.py:342` - Update `on_filter_toggle()` to call `refresh_thumbnails()`
- `src/winnow/ui/thumbnail_strip.py:357` - Add new `refresh_thumbnails()` method after `refresh_thumbnail_border()`

### Create

- New test functions in `tests/test_ui/test_main_window.py` for filtered display functionality

## Implementation Approach

1. **Store layout reference in _create_thumbnail_scroll_area()**
   - Find line 275: `container_layout = QHBoxLayout(container)`
   - Change to: `self.container_layout = QHBoxLayout(container)`
   - Update all references in the method to use `self.container_layout`
   - This allows refresh_thumbnails() to access the layout

2. **Implement refresh_thumbnails() method** (add after refresh_thumbnail_border at line 357)

   ```python
   def refresh_thumbnails(self) -> None:
       """Refresh thumbnail display based on current filter settings.

       Clears existing thumbnail widgets and recreates only those matching
       the current filter criteria. Preserves selection state for photos
       that remain visible after filtering.
       """
       # Get filtered images
       filtered = self.session.filtered_images()

       # Preserve selection only for still-visible images
       self.session.selected = [p for p in self.session.selected if p in filtered]

       # Clear all widgets from layout
       while self.container_layout.count():
           item = self.container_layout.takeAt(0)
           if item.widget():
               item.widget().deleteLater()

       # Clear widget tracking list
       self.thumbnail_widgets.clear()

       # Recreate thumbnails for filtered images
       for image_path in filtered:
           # Reuse cached thumbnail if available, otherwise generate
           if image_path in self.session.thumbnails:
               pixmap = self.session.thumbnails[image_path]
           else:
               pixmap = self.thumbnailer.generate(image_path)
               self.session.thumbnails[image_path] = pixmap

           # Create and add thumbnail widget
           thumbnail_widget = ThumbnailWidget(pixmap, image_path, self.session, self)
           self.thumbnail_widgets.append(thumbnail_widget)
           self.container_layout.addWidget(thumbnail_widget)

       # Add stretch to push thumbnails to the left
       self.container_layout.addStretch()

       # Update selection indicator
       self._update_selection_indicator()
   ```

3. **Call refresh_thumbnails() from on_filter_toggle()**
   - In `on_filter_toggle()` method (line 329-342)
   - After `self.filter_changed.emit()`, add: `self.refresh_thumbnails()`

4. **Write comprehensive tests** (add to end of test_main_window.py)
   - Test refresh clears and recreates widgets
   - Test only filtered images are displayed
   - Test selection preserved when image still visible
   - Test selection cleared when image filtered out
   - Test integration with filter button toggles
   - Test edge case: all filters disabled

## Testing Strategy

### Automated Tests

**Test Functions to Add:**

```python
def test_refresh_thumbnails_filters_display(qapp, tmp_path):
    """Test refresh_thumbnails only shows filtered images."""
    # Create session with 6 photos: 2 keepers, 2 deletes, 2 unmarked
    # Set show_keepers=True, show_deletes=False, show_unmarked=False
    # Call refresh_thumbnails()
    # Assert only 2 thumbnail widgets exist (the keepers)

def test_refresh_thumbnails_preserves_visible_selection(qapp, tmp_path):
    """Test selection preserved for visible photos after filter."""
    # Create session with 4 photos, select all 4
    # Mark 2 as keepers, 2 as deletes
    # Set filters to hide deletes
    # Call refresh_thumbnails()
    # Assert only 2 keepers remain selected

def test_refresh_thumbnails_clears_hidden_selection(qapp, tmp_path):
    """Test selection cleared for photos filtered out."""
    # Create session, select a photo, mark it for deletion
    # Set show_deletes=False
    # Call refresh_thumbnails()
    # Assert selection is empty

def test_filter_button_triggers_refresh(qapp, tmp_path):
    """Test clicking filter button refreshes display."""
    # Create session with mix of statuses
    # Count initial widgets
    # Toggle deletes button (show → hide)
    # Count widgets again
    # Assert count decreased

def test_refresh_with_all_filters_disabled(qapp, tmp_path):
    """Test refresh with all filters off shows no thumbnails."""
    # Set all show_* flags to False
    # Call refresh_thumbnails()
    # Assert thumbnail_widgets is empty
```

### Manual Verification

- [ ] Open app with directory containing mixed photos
- [ ] Mark some photos as keepers, some as deletes
- [ ] Toggle "Unmarked" filter off - verify unmarked photos disappear
- [ ] Toggle "Keepers" filter off - verify keeper photos disappear
- [ ] Toggle "Deletes" filter on - verify delete photos appear
- [ ] Select multiple photos across different statuses
- [ ] Filter out some selected photos - verify selection updates correctly
- [ ] Check selection indicator updates correctly
- [ ] Verify thumbnail borders show correct colors after refresh

### Validation Commands

```bash
# Run all UI tests
pytest tests/test_ui/test_main_window.py -v

# Run specific filtering tests
pytest tests/test_ui/test_main_window.py -k "refresh_thumbnails" -v

# Run with coverage
pytest tests/test_ui/test_main_window.py --cov=winnow.ui.thumbnail_strip -v

# Run formatter and linter
ruff format src/winnow/ui/thumbnail_strip.py
ruff check src/winnow/ui/thumbnail_strip.py

# Run all tests to ensure no regressions
pytest tests/ -v
```

## Dependencies

**Uses:**

- `session.filtered_images()` - returns filtered list preserving order
- `session.selected` - list of selected paths (mutable)
- `session.thumbnails` - cached QPixmap dictionary
- `self.thumbnail_widgets` - widget tracking list
- `self.container_layout` - QHBoxLayout containing thumbnails (to be stored)
- `ThumbnailWidget` - constructor and widget lifecycle
- `_update_selection_indicator()` - updates selection count display

**Affects:**

- Thumbnail display updates when filters change
- Selection state auto-cleaned when filtered photos hidden
- ViewingArea receives updated selection via selection_changed signal
- User can now effectively filter photos by status
- on_filter_toggle() now has side effect of refreshing display

## Risks and Unknowns

**Technical Considerations:**

- Widget deletion via `deleteLater()` is asynchronous - Qt handles cleanup on next event loop
- Clearing layout while widgets exist is safe - Qt maintains proper lifecycle
- Reusing cached thumbnails improves performance vs regenerating
- Selection preservation uses `in` operator on list (O(n) but lists are small ~100-300 items)

**Edge Cases:**

- Empty filtered list (all filters off) → should show no thumbnails ✓
- All photos filtered out while some selected → selection becomes empty ✓
- Rapid filter toggling → Qt queues deleteLater() calls safely ✓

**Performance:**

- Clearing and recreating widgets is fast for typical counts (50-300 thumbnails)
- Reusing cached thumbnails avoids regeneration overhead
- Expected refresh time: <50ms for 200 photos

**None identified** - ready to implement

## Questions for User

None - ready to implement

---

Generated by /task:plan
