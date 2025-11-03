# Tasks

## Add zoom control buttons to ViewingArea

Add "Zoom to 100%" and "Zoom to Fit" buttons to ViewingArea overlay or control
bar. "Zoom to 100%" sets zoom_level to achieve 1:1 pixel ratio (actual pixels =
screen pixels). "Zoom to Fit" resets zoom_level to 1.0. Both buttons sync across
all images in comparison mode.

## Fix zoom/pan performance issues

Profile and optimize zoom/pan operations. Current issue: rescaling full-res
images on every mouse move. Solution: Cache scaled pixmaps at current zoom level
and only regenerate on zoom change, not on pan. Target: 60fps pan performance
even with large images. Consider using QPixmapCache or similar.

## Support synced zoom/pan when adding photos to comparison

When selection changes during comparison mode (e.g., 4 photos → 5 photos), new
ImageWidgets should inherit current zoom_level and pan_offset from existing
widgets. Check ViewingArea.set_images() and ensure new widgets sync to current
state before display.

## Implement per-image pan offsets in comparison mode

Add "offset mode" toggled by modifier key (Alt or Cmd). When enabled, panning
affects only the focused image and stores an offset relative to synchronized
position. When disabled, all images pan together but respect their individual
offsets. Enables alignment of differently-framed photos for comparison.

## Implement deletion confirmation flow

Add closeEvent() handler to MainWindow that checks session.count_deletes(),
shows QMessageBox confirmation if > 0, calls delete_marked_files() on
confirmation, and handles errors gracefully (print failures, continue with
rest).

## Write filtering and deletion tests

Create tests for filter buttons hiding/showing thumbnails correctly, marked
photos hiding when filter toggled, close event showing confirmation when
deletes marked, and actual file deletion on confirmation. Validates Phase 5
completion.

## Implement thumbnail zoom slider

Add functional QSlider to ThumbnailStrip control bar (horizontal, range
100-400px, default 150px) connected to on_zoom_changed() that updates
thumbnailer.set_size(value) and triggers regeneration.

## Implement thumbnail regeneration on zoom

Add regenerate_thumbnail() method that updates ThumbnailWidget label size,
calls thumbnailer.generate() at new size, and updates QPixmap in session cache.
Target ~2 seconds for 200 thumbnails.

## Write thumbnail zoom tests

Create tests for slider changing thumbnail size, regeneration completing under
2s for 200 thumbnails, thumbnails maintaining aspect ratio at different sizes,
and edge cases at min/max zoom values. Validates Phase 7 completion.

## Verify visual polish

Check color scheme consistency (status colors, selection highlights), spacing
and margins, window sizing on different resolutions, and layout with different
photo aspect ratios (portrait, landscape, square).

## Validate performance targets

Measure and verify: initial load time < 500ms, selection change < 100ms,
zoom/pan frame rate at 60fps, and smooth handling of 300 photos. Profile any
bottlenecks found.

## Test edge cases

Write and run tests for edge cases: empty directory, directory with 1 photo,
directory with 1000 photos (acceptable degradation), very large photos (>50MB),
and mixed orientations in comparison mode.

## Implement error handling

Add proper error handling for: corrupt JPEG files, files deleted while app
running, permission errors during deletion, and invalid directory paths. Ensure
graceful degradation without crashes.

## Run code quality checks

Execute `ruff format` and `ruff check`, ensure all tests passing, review code
for dead code or TODO comments, and verify type hints on all public interfaces.
Ensures clean, maintainable code.

## Create pytest configuration

Configure pytest in pyproject.toml with test discovery patterns, pytest-qt
plugin settings, and coverage reporting options. Ensures tests run
consistently.

## Validate MVP success criteria

Confirm all functional requirements met (open directory, view/select/compare
photos, zoom/pan sync, mark/filter/delete), all performance targets achieved,
all tests passing, and user experience is intuitive with clear visual feedback.
