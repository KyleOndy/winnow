# Task 024: Verify visual polish

**Created:** 2025-11-04
**Status:** IN PROGRESS

## Task Description

Check color scheme consistency (status colors, selection highlights), spacing
and margins, window sizing on different resolutions, and layout with different
photo aspect ratios (portrait, landscape, square).

## Research Findings

### Color Scheme Patterns

- Status colors consistently defined:
  - Blue (#2196F3 selection)
  - Green (#4CAF50 keeper)
  - Red (#F44336 delete)
  - Gray (#757575 unmarked)
- Thumbnail borders: 3-5px varying by selection/status
  (thumbnail_strip.py:99-148)
- Memory status colors: #2d5016 (green <75%), #8b6914 (amber 75-90%),
  #8b0000 (red >90%) (main_window.py:216-226)
- Filter buttons: #2196F3 checked, #f0f0f0 unchecked
  (thumbnail_strip.py:343-363)
- Overlays: rgba(0,0,0,150) semi-transparent backgrounds
  (image_widget.py:574-588, viewing_area.py:140-161)

### Spacing/Margin Patterns

- Main window layout: 0 margins, 0 spacing (main_window.py:57-58)
- Thumbnail strip control bar: 10px H margins, 5px V margins
  (thumbnail_strip.py:324)
- Thumbnail container: 10px margins, 5px spacing
  (thumbnail_strip.py:410-411)
- Viewing area grid: 0 margins, 2px spacing (viewing_area.py:362-363)
- Status overlay position: (10, 10) from top-left (image_widget.py:168)
- Zoom overlay position: 10px from bottom-right corner
  (viewing_area.py:496-498)

### Window Sizing

- Default size: 1200x800 (main_window.py:51)
- Thumbnail strip height: dynamic = 40px (control bar) + thumbnail_size +
  20px margins (thumbnail_strip.py:440-448)
- Fixed button sizes: 30x30 (status overlay), 36x36 (zoom buttons),
  50x36 (zoom fit/100%)

### Layout & Aspect Ratios

- Grid layout algorithm in viewing_area.py:393-443 handles 1-9+ photos
  with centering
- Uniform cell sizing in comparison mode (viewing_area.py:467-491)
- Images maintain aspect ratio via KeepAspectRatio mode

### Test Fixtures

- Existing test fixtures in tests/fixtures/ (found __init__.py)
- Tests use pytest-qt for UI testing (pyproject.toml:66-81)
- Pattern: create fixtures with different aspect ratios

## Files to Change

### Create

- `tests/test_ui/test_visual_polish.py` - Automated visual verification
  tests for colors, spacing, and layout
- `tests/fixtures/aspect_ratio_images.py` - Generate test images with
  portrait/landscape/square aspect ratios
- `docs/visual_verification_checklist.md` - Manual verification checklist
  for subjective visual aspects

## Implementation Approach

### 1. Create Test Fixture for Aspect Ratios

Create `tests/fixtures/aspect_ratio_images.py` that generates:

- Portrait images (e.g., 2000x3000 - 2:3 ratio)
- Landscape images (e.g., 3000x2000 - 3:2 ratio)
- Square images (e.g., 2000x2000 - 1:1 ratio)
- Ultra-wide images (e.g., 4000x1500 - 8:3 ratio)
- Ultra-tall images (e.g., 1500x4000 - 3:8 ratio)

Use PIL to generate colored JPEG test images in a temporary directory.

### 2. Write Automated Visual Verification Tests

Create `tests/test_ui/test_visual_polish.py` with test cases for:

**Color Consistency Tests:**

- Verify status colors match specification across thumbnail borders,
  overlay buttons
- Verify selection highlight color (#2196F3) used consistently
- Verify memory status color thresholds (green <75%, amber 75-90%,
  red >90%)
- Verify filter button checked/unchecked colors

**Spacing & Margin Tests:**

- Verify main window layout margins (0,0,0,0)
- Verify thumbnail strip spacing (control bar 10/5, container 10 margins,
  5 spacing)
- Verify viewing area grid spacing (2px)
- Verify overlay positioning (status at 10,10, zoom at bottom-right
  -10,-10)

**Layout Tests:**

- Test grid layout with 1, 2, 3, 4, 5+ images using aspect_ratio_images
  fixture
- Verify uniform cell sizing in comparison mode
- Verify images maintain aspect ratio in all layouts
- Test mixed aspect ratios (portrait + landscape + square) in comparison
  grid

**Window Sizing Tests:**

- Test resizing from 800x600 up to 1920x1080
- Verify thumbnail strip height updates correctly with zoom slider
- Verify viewing area grid recalculates on resize
- Verify overlays reposition correctly on resize

### 3. Create Manual Verification Checklist

Create `docs/visual_verification_checklist.md` with human-verified items:

**Visual Quality:**

- [ ] Status colors are easily distinguishable (keeper green, delete red,
      selection blue)
- [ ] Thumbnail borders have adequate contrast against images
- [ ] Overlay backgrounds are sufficiently opaque for readability
- [ ] Button hover states provide clear visual feedback
- [ ] Font sizes are readable at default window size

**Spacing & Alignment:**

- [ ] Thumbnails have consistent spacing in strip
- [ ] Grid images are properly centered when row incomplete (5, 7 images)
- [ ] No awkward gaps or overlaps in any layout mode
- [ ] Status overlay doesn't obscure important image areas
- [ ] Zoom overlay positioned comfortably at bottom-right

**Responsiveness:**

- [ ] Test 1024x768 (small laptop)
- [ ] Test 1920x1080 (Full HD)
- [ ] Test 2560x1440 (2K)
- [ ] Test 3840x2160 (4K)
- [ ] Verify text remains readable at all resolutions
- [ ] Verify buttons remain clickable at all resolutions

**Aspect Ratio Handling:**

- [ ] Portrait photos display correctly in single view
- [ ] Landscape photos display correctly in single view
- [ ] Square photos display correctly in single view
- [ ] Mixed aspect ratios in 2-image comparison look balanced
- [ ] Mixed aspect ratios in 3-image comparison look balanced
- [ ] Mixed aspect ratios in 4+ image grid look balanced
- [ ] Images don't appear distorted or incorrectly cropped

**Edge Cases:**

- [ ] Very wide images (panoramas) display reasonably
- [ ] Very tall images display reasonably
- [ ] Single image fills viewing area appropriately
- [ ] 9+ images in grid remain usable

### 4. Run Tests and Document Findings

Execute automated tests with:

```bash
pytest tests/test_ui/test_visual_polish.py -v
```

Manually verify checklist items and document any issues found.

## Testing Strategy

### Automated Tests

- Unit tests for color value verification (compare stylesheet strings)
- Unit tests for spacing/margin values (check layout properties)
- Integration tests for layout with different image counts and aspect
  ratios
- Integration tests for window resizing behavior

### Manual Verification

Run application with test fixtures:

```bash
# Generate test images with varied aspect ratios
python tests/fixtures/aspect_ratio_images.py

# Run application with test directory
uv run winnow /tmp/visual_test_images

# Work through checklist systematically
```

Test on different displays if available (laptop screen, external monitor,
high-DPI display).

### Validation Commands

```bash
# Run automated visual tests
pytest tests/test_ui/test_visual_polish.py -v

# Run all UI tests to ensure no regressions
pytest tests/test_ui/ -v

# Generate test images
python -c "from tests.fixtures.aspect_ratio_images import \
generate_test_images; generate_test_images()"

# Launch app with test images for manual verification
uv run winnow /tmp/visual_test_images
```

## Dependencies

- Uses: existing UI components (main_window, thumbnail_strip,
  image_widget, viewing_area)
- Uses: pytest-qt for UI testing
- Uses: PIL for generating test images
- Affects: no changes to existing code, purely verification

## Risks and Unknowns

### Technical Risks

- Color verification may be affected by Qt styling/theme differences
- Manual verification is subjective and may vary by reviewer
- High-DPI displays may render differently than standard displays

### Coverage Gaps

- Cannot fully automate subjective visual quality checks
- Some aspect ratio edge cases may not be covered by automated tests
- Window manager differences (GNOME, KDE, etc.) may affect appearance

### Performance Notes

- Generating test images may take a few seconds
- Running all visual tests should complete in <10 seconds
- Manual verification may take 15-30 minutes depending on thoroughness

---

Generated by /task:plan
