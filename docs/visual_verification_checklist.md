# Visual Verification Checklist

This checklist covers subjective visual quality aspects that cannot be
fully automated. Work through systematically after running automated tests.

## Setup

Generate test images with various aspect ratios:

```bash
python tests/fixtures/aspect_ratio_images.py
```

Launch application with test images:

```bash
uv run winnow /tmp/visual_test_images_*
```

## Visual Quality

Check that colors are easily distinguishable and provide clear feedback:

- [ ] Status colors are easily distinguishable
  - [ ] Keeper green (#4CAF50) is clearly green and positive
  - [ ] Delete red (#F44336) is clearly red and negative
  - [ ] Selection blue (#2196F3) is clearly blue and stands out
  - [ ] Unmarked gray (#757575) is neutral and understated

- [ ] Thumbnail borders have adequate contrast
  - [ ] Borders visible against light images
  - [ ] Borders visible against dark images
  - [ ] Selected thumbnails clearly stand out from unselected

- [ ] Overlay backgrounds are sufficiently opaque
  - [ ] Status overlay (K/D/X) readable over all image types
  - [ ] Zoom overlay readable over all image types
  - [ ] Semi-transparent backgrounds don't obscure critical image areas

- [ ] Button hover states provide clear visual feedback
  - [ ] Filter buttons show clear hover state
  - [ ] Status overlay buttons show hover feedback
  - [ ] Zoom control buttons show hover feedback

- [ ] Font sizes are readable at default window size
  - [ ] Zoom percentage label readable
  - [ ] Selection indicator readable
  - [ ] Memory usage label readable
  - [ ] Filter button text readable

## Spacing & Alignment

Verify consistent spacing and proper alignment across all layouts:

- [ ] Thumbnails have consistent spacing in strip
  - [ ] 5px spacing between thumbnails looks balanced
  - [ ] 10px margins at strip edges look appropriate
  - [ ] Control bar spacing (buttons, slider) looks balanced

- [ ] Grid images are properly centered
  - [ ] 5 images: Last row (2 images) centered correctly
  - [ ] 7 images: Last row (1 image) centered correctly
  - [ ] 8 images: Last row (2 images) centered correctly

- [ ] No awkward gaps or overlaps
  - [ ] Viewing area grid has clean 2px spacing
  - [ ] No overlapping thumbnails in strip
  - [ ] No gaps between main window components

- [ ] Status overlay doesn't obscure important image areas
  - [ ] Positioned at (10, 10) from top-left
  - [ ] Readable but not intrusive
  - [ ] Doesn't cover faces in typical portrait photos

- [ ] Zoom overlay positioned comfortably at bottom-right
  - [ ] 10px from bottom-right corner
  - [ ] Doesn't interfere with image viewing
  - [ ] Doesn't overlap with status overlay

## Responsiveness

Test window sizing at various resolutions. The application should remain
usable and visually balanced at all supported screen sizes.

### Small Laptop (1024x768)

- [ ] Window fits on screen at default size
- [ ] Text remains readable
- [ ] Buttons remain clickable (not too small)
- [ ] Thumbnails visible and usable
- [ ] Grid layout works with reduced space
- [ ] Overlays don't obscure too much of viewing area

### Full HD (1920x1080)

- [ ] Default window size (1200x800) looks balanced
- [ ] Text size appropriate (not too small)
- [ ] Thumbnails scale well with zoom slider
- [ ] Grid layout uses space efficiently
- [ ] No excessive empty space

### 2K (2560x1440)

- [ ] Application scales appropriately
- [ ] Text remains readable (not too small)
- [ ] Grid layout handles larger viewport well
- [ ] Thumbnails scale up appropriately with zoom

### 4K (3840x2160)

- [ ] Application usable at 4K resolution
- [ ] Text readable (check DPI scaling)
- [ ] Buttons adequately sized for clicking
- [ ] Grid layout doesn't look sparse
- [ ] Images display at good quality

### Window Resizing

- [ ] Resize from small to large smoothly
- [ ] Thumbnail strip height updates correctly with zoom
- [ ] Grid recalculates cell sizes correctly
- [ ] Overlays reposition correctly
- [ ] No flickering or layout glitches during resize

## Aspect Ratio Handling

Test with the generated test images to verify all aspect ratios display
correctly without distortion.

### Single Image View

- [ ] Portrait photos display correctly
  - [ ] Not stretched or distorted
  - [ ] Fills viewing area appropriately
  - [ ] Maintains 2:3 aspect ratio

- [ ] Landscape photos display correctly
  - [ ] Not stretched or distorted
  - [ ] Fills viewing area appropriately
  - [ ] Maintains 3:2 aspect ratio

- [ ] Square photos display correctly
  - [ ] Not stretched or distorted
  - [ ] Fills viewing area appropriately
  - [ ] Maintains 1:1 aspect ratio

### Two-Image Comparison (1x2 horizontal layout)

- [ ] Portrait + Portrait: Both visible and balanced
- [ ] Landscape + Landscape: Both visible and balanced
- [ ] Portrait + Landscape: Both visible despite different ratios
- [ ] Square + Portrait: Both visible and balanced
- [ ] Images don't appear stretched or distorted
- [ ] Uniform cell sizes maintain aspect ratios

### Three-Image Comparison (1x3 horizontal layout)

- [ ] All three images visible at once
- [ ] Mixed aspect ratios (portrait, landscape, square) balanced
- [ ] Uniform cell sizes work with varied ratios
- [ ] No distortion in any image
- [ ] Zoom and pan work smoothly across all three

### Four+ Image Grid

- [ ] 4 images (2x2): All visible and balanced
- [ ] 5 images: Last row (2 images) centered properly
- [ ] 6 images (2x3): Grid fills space well
- [ ] 7 images: Last row (1 image) centered properly
- [ ] 9 images (3x3): Grid fills space efficiently
- [ ] Mixed aspect ratios in grid look reasonable
- [ ] Synchronized zoom/pan works across all images

## Edge Cases

Test unusual scenarios to ensure graceful degradation:

### Extreme Aspect Ratios

- [ ] Ultra-wide panorama (4:1 ratio)
  - [ ] Displays without distortion
  - [ ] Not cropped inappropriately
  - [ ] Usable in both single and comparison mode

- [ ] Ultra-tall image (1:3 ratio)
  - [ ] Displays without distortion
  - [ ] Not cropped inappropriately
  - [ ] Usable in both single and comparison mode

### Large Grid

- [ ] 9+ images in grid remain usable
  - [ ] All images visible
  - [ ] Cell size adequate for comparison
  - [ ] Zoom controls still accessible
  - [ ] Thumbnail strip still functional

### Single Photo Edge Cases

- [ ] Single image fills viewing area appropriately
  - [ ] Not too small (wasted space)
  - [ ] Not too large (cropping important areas)
  - [ ] Overlay positioning still works

## Overall Assessment

After completing the checklist:

- [ ] **Overall visual quality**: Professional and polished
- [ ] **Color scheme**: Consistent and intuitive
- [ ] **Spacing**: Balanced and appropriate
- [ ] **Responsiveness**: Works well at tested resolutions
- [ ] **Aspect ratios**: All display correctly without distortion

## Issues Found

Document any issues discovered during manual verification:

```
Issue 1:
- Description:
- Severity: (Critical/Major/Minor/Cosmetic)
- Steps to reproduce:
- Expected vs Actual:

Issue 2:
...
```

## Sign-off

- Verified by: _______________
- Date: _______________
- Test environment:
  - OS: _______________
  - Screen resolution: _______________
  - Window manager: _______________
  - Qt version: _______________
