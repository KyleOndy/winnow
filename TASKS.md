# Tasks

## Create project directory structure

Set up the initial directory structure for winnow with src/winnow/core,
src/winnow/ui, tests/test_core, and tests/test_ui directories. This
establishes the foundation for organizing code and tests according to the
planned architecture.

## Add __init__.py files to all packages

Create __init__.py files in src/winnow, src/winnow/core, src/winnow/ui,
tests/test_core, and tests/test_ui to make them proper Python packages.

## Create app.py entry point

Implement app.py with main() function that will serve as the application entry
point. This will handle command-line argument parsing for directory path and
application initialization.

## Create __main__.py for module execution

Add __main__.py to enable running the application via `python -m winnow`. This
provides a convenient execution method during development.

## Configure pyproject.toml

Set up pyproject.toml with project metadata, dependencies (PySide6, Pillow),
and tool configurations for ruff, pytest, and pytest-cov. This defines the
project structure and development tooling.

## Verify Nix development environment

Confirm that flake.nix provides all required dependencies: Python 3.11,
PySide6, Qt6, libjpeg-turbo, ruff, and pytest. Test that `direnv allow`
activates the environment correctly.

## Implement Scanner module

Create core/scanner.py with scan_directory() function that finds JPEG files
non-recursively, filters by extensions (.jpg, .jpeg, .JPG, .JPEG), and sorts
by filename. This is the first core component needed for finding photos.

## Write Scanner unit tests

Create tests/test_core/test_scanner.py with tests for finding images, filtering
by extension, sorting, and edge cases like empty directories. Validates the
Scanner implementation.

## Implement PhotoStatus enum

Create core/session.py with PhotoStatus enum (UNMARKED, KEEPER, DELETE) to
represent the three possible states for photos. This is needed before building
the Session class.

## Implement Session state management class

Build the Session dataclass in core/session.py with directory, images list,
keepers/deletes sets, selected list, filter state booleans
(show_unmarked/keepers/deletes), and thumbnails cache. Include methods:
get_status(), set_status(), filtered_images(), count_deletes(). This is the
central state management for the application.

## Write Session unit tests

Create tests/test_core/test_session.py testing status management (marking
photos, getting status), filtering logic (various filter combinations),
selection state, and edge cases. Ensures Session state management works
correctly.

## Implement Thumbnailer module

Create core/thumbnailer.py with thumbnail generation using Pillow, converting
to QPixmap for Qt display, configurable size (default 150px), and memory-only
caching. Target ~20ms per image generation time.

## Write Thumbnailer unit tests

Create tests/test_core/test_thumbnailer.py testing thumbnail generation, size
handling, aspect ratio preservation, QPixmap conversion, and error cases like
corrupt images. Validates thumbnail generation.

## Create test fixtures for sample images

Set up tests/fixtures directory with small sample JPEG images (portrait,
landscape, square) for use in unit and integration tests. Keeps test suite
fast with small files.

## Implement MainWindow skeleton

Create ui/main_window.py with QMainWindow containing vertical layout, session
initialization from directory path, placeholder ViewingArea (top), placeholder
ThumbnailStrip (bottom), and window close event handler stub. This establishes
the main application container.

## Implement ThumbnailWidget with status borders

Create ThumbnailWidget class in ui/thumbnail_strip.py that displays QPixmap
from session cache with color-coded borders: blue (3px) for selected, green
(2px) for keeper, red (2px) for delete, gray (1px) for unmarked. The widget
updates border on selection/status changes.

## Implement ThumbnailStrip with basic layout

Create ui/thumbnail_strip.py with fixed height (220px), control bar containing
filter button placeholders and zoom slider placeholder, scrollable horizontal
thumbnail container, and selection_changed signal emission. Start with simple
all-at-once thumbnail loading.

## Implement thumbnail selection handling

Add click handling to ThumbnailStrip for single select (normal click) and
multi-select (Ctrl+click), updating session.selected and emitting
selection_changed signal. This enables basic photo selection.

## Implement ViewingArea empty state

Create ui/viewing_area.py with QWidget containing grid layout and initial empty
state message "Select photos from thumbnails below". This provides the top
viewing area skeleton.

## Wire MainWindow components together

Connect ThumbnailStrip's selection_changed signal to ViewingArea's set_images()
method in MainWindow. Initialize session, pass to both components, and set up
basic signal flow.

## Write basic UI integration tests

Create tests/test_ui/test_main_window.py with pytest-qt tests for window
opening, thumbnails displaying, selection changes (single and multi), and
session state updates on selection. Validates Phase 2 completion.

## Implement ImageWidget with zoom and pan

Create ui/image_widget.py that loads full-resolution QPixmap, displays in
QLabel with scaling, handles mouse wheel zoom (range 0.1x to 10x),
click-and-drag pan, fit-to-widget at 1.0x, and smooth 60fps updates. This is
the core zoomable image viewer.

## Implement status overlay buttons

Add status overlay to ImageWidget with semi-transparent background, three
buttons (K for keeper, D for delete, X for clear), positioned at top-left (10,
10), visual feedback for active status, and connection to session.set_status().

## Update ViewingArea for single image display

Modify ViewingArea.set_images() to handle: 0 selected (show empty state), 1
selected (create ImageWidget and display full screen), clearing previous
widgets on selection change. Enables single photo viewing.

## Write single image view tests

Create tests/test_ui/test_image_widget.py and extend test_main_window.py with
tests for single image display, zoom in/out with mouse wheel, pan with
click-and-drag, and status overlay button functionality. Validates Phase 3
completion.

## Test status changes update thumbnails

Write integration test verifying that marking a photo as keeper/delete via
ImageWidget overlay updates the session state and refreshes the corresponding
thumbnail border color in the strip.

## Implement grid layout algorithm

Add calculate_grid_layout() method to ViewingArea that returns list of (row,
col) positions for photo count: 2 photos (1x2 side-by-side), 3 photos (1x3
horizontal), 4 photos (2x2 grid), 5+ photos (dynamic grid with rows of 3).

## Add synchronization signals to ImageWidget

Extend ImageWidget with synchronized flag, zoom_changed and pan_changed signals
emitted on changes, and set_zoom()/set_pan() methods that update without
re-emitting signals. Needed for comparison mode coordination.

## Implement SynchronizedViewController

Create SynchronizedViewController class in ui/viewing_area.py that tracks
multiple ImageWidget instances, connects to zoom_changed/pan_changed signals,
broadcasts zoom/pan changes to all widgets except sender, and handles widget
addition and clearing.

## Update ViewingArea for comparison mode

Modify ViewingArea.set_images() to handle 2+ selected photos by calculating
grid layout, creating ImageWidget for each with synchronized=True, adding to
grid at calculated positions, and registering all with
SynchronizedViewController.

## Write comparison mode tests

Create tests for 2-5 photos displaying in grid, zooming one photo zooms all,
panning one photo pans all, each photo having own status overlay, and grid
layout correctness for different counts. Validates Phase 4 completion.

## Wire filter buttons to session state

Connect filter button toggles in ThumbnailStrip to update
session.show_unmarked/keepers/deletes booleans and emit filter_changed signal.
This enables filter state tracking.

## Implement filtered thumbnail display

Add refresh_thumbnails() method to ThumbnailStrip that clears existing widgets,
calls session.filtered_images(), recreates only visible thumbnails, and
preserves selection state if still visible. Applies active filters to the
display.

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

## Implement progressive thumbnail loading

Add start_loading() method to ThumbnailStrip that loads first 50 thumbnails
immediately (showing filename placeholders for rest), uses QTimer to load
remaining in batches of 10 every 100ms, and tracks load_index to resume
batching. Makes app feel fast.

## Add loading indicators to thumbnails

Update ThumbnailWidget to show filename text while QPixmap is loading,
replacing with actual image when generated. Provides visual feedback during
progressive loading.

## Write progressive loading tests

Create performance tests verifying first thumbnails visible < 500ms, all 200
thumbnails loaded < 5s, UI remaining responsive during loading, and thumbnails
populating progressively. Validates Phase 6 completion.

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
