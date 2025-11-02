# Tasks

## Create repository directory structure

Set up the winnow package structure with core and ui modules, test directories, and entry points. This establishes the foundation for all subsequent code.

## Configure development environment with Nix flake

Create flake.nix with Python 3.11, PySide6, Qt6, libjpeg-turbo, ruff, and pytest. This provides reproducible development environment for the project.

## Set up direnv integration

Create .envrc file to enable automatic environment activation when entering the project directory.

## Configure pyproject.toml

Define project metadata, dependencies, and tool configurations for ruff and pytest. This enables proper package management and code quality tooling.

## Create pytest infrastructure and test fixtures

Set up pytest configuration and create test fixtures for sample images. This enables test-driven development for all subsequent components.

## Implement Scanner for JPEG file discovery

Build core/scanner.py to find JPEG files in a directory, filter by extensions, and sort by filename. This is the entry point for loading photos.

## Write unit tests for Scanner

Test JPEG discovery, filtering, sorting, and edge cases like empty directories. Validates the scanner works correctly before building on it.

## Implement PhotoStatus enum and Session dataclass

Build core/session.py with PhotoStatus enum and Session state management including status tracking, selection, and filtering. This is the central state management system.

## Write unit tests for Session state management

Test status changes, filtered_images(), selection tracking, and filter state. Ensures session logic is correct before UI integration.

## Implement Thumbnailer for thumbnail generation

Build core/thumbnailer.py using Pillow to generate thumbnails and convert to QPixmap. This provides the thumbnail images for the UI.

## Write unit tests for Thumbnailer

Test thumbnail generation, size handling, error cases, and performance. Validates thumbnails are generated correctly and efficiently.

## Create MainWindow application container

Build ui/main_window.py with QMainWindow, vertical layout, and session initialization. This is the main application entry point and container.

## Implement ThumbnailStrip UI component

Build ui/thumbnail_strip.py with control bar, scrollable container, and click handling for single and multi-select. This displays the bottom thumbnail strip.

## Implement ThumbnailWidget for individual thumbnails

Build thumbnail widget with QPixmap display and color-coded borders based on status and selection state. This provides visual feedback for photo status.

## Create ViewingArea skeleton with empty state

Build ui/viewing_area.py with empty state message and grid layout container. This prepares the main viewing area for image display.

## Write UI tests for basic window and thumbnail display

Test window opening, thumbnail display, selection changes, and filter button toggles. Validates the basic UI shell works correctly.

## Implement ImageWidget for zoomable/pannable single images

Build ui/image_widget.py with full-resolution display, mouse wheel zoom, and click-drag pan. This enables viewing individual photos.

## Add status overlay buttons to ImageWidget

Implement keeper/delete/clear buttons with semi-transparent background and visual feedback. This allows marking photos directly from the main view.

## Update ViewingArea for single image display

Implement set_images() to handle single selection and display ImageWidget full screen. This connects thumbnail selection to image viewing.

## Write UI tests for single image viewing

Test image display, zoom/pan functionality, status overlay buttons, and status synchronization with thumbnails. Validates single image workflow.

## Implement grid layout algorithm for comparison mode

Build algorithm in viewing_area.py to calculate 1x2, 1x3, 2x2, and dynamic grid positions. This determines how multiple photos are arranged.

## Add synchronization signals to ImageWidget

Emit zoom_changed and pan_changed signals, and add set_zoom() and set_pan() methods for receiving updates. This enables synchronized viewing.

## Implement SynchronizedViewController for multi-image sync

Build controller to track multiple ImageWidgets and broadcast zoom/pan changes to all except sender. This coordinates synchronized viewing.

## Update ViewingArea for comparison mode

Implement multi-image layout with grid positioning and SynchronizedViewController integration. This enables side-by-side photo comparison.

## Write UI tests for comparison mode

Test 2-5 photo display, synchronized zoom/pan, individual status overlays, and grid layouts. Validates comparison workflow works correctly.

## Wire up filter buttons to session state

Connect filter button toggles to session.show_unmarked/keepers/deletes and emit filter_changed signal. This enables filtering control.

## Implement filtered thumbnail display refresh

Build refresh_thumbnails() to clear and recreate thumbnails based on session.filtered_images(). This applies the active filters to the thumbnail strip.

## Implement deletion confirmation flow

Build closeEvent() handler with QMessageBox confirmation and delete_marked_files() implementation. This completes the delete workflow on exit.

## Write tests for filtering and deletion

Test filter toggles, thumbnail visibility, confirmation dialog, file deletion, and error handling. Validates complete keeper/delete workflow.

## Implement progressive thumbnail loading

Build start_loading() with immediate first 50 thumbnails and QTimer-based batching for remaining. This makes the app feel fast on startup.

## Add loading indicators to thumbnail widgets

Show filename while loading, replace with QPixmap when ready. This provides visual feedback during progressive loading.

## Write performance tests for progressive loading

Test first thumbnails visible under 500ms and all 200 thumbnails loaded under 5s. Validates performance targets are met.

## Implement thumbnail zoom slider

Add QSlider to control bar with 100-400px range and connect to thumbnailer.set_size(). This allows adjusting thumbnail size.

## Implement thumbnail regeneration on zoom change

Build regenerate_thumbnail() to update all visible thumbnails at new size. This applies the zoom slider changes.

## Write tests for thumbnail zoom functionality

Test slider changes thumbnail size, regeneration performance, and aspect ratio preservation. Validates thumbnail zoom works correctly.

## Perform visual polish pass

Verify color scheme, spacing, margins, window sizing, and test with different photo aspect ratios. This ensures professional appearance.

## Run performance validation tests

Measure and validate initial load, selection change, zoom/pan frame rate, and maximum directory size. This confirms performance targets are met.

## Test edge cases

Test empty directory, single photo, 1000 photos, very large files, and mixed orientations. This ensures robustness.

## Implement error handling for common failures

Handle corrupt JPEGs, deleted files, permission errors, and invalid paths. This prevents crashes and provides good error messages.

## Run code quality checks

Execute ruff format, ruff check, verify all tests passing, and review for dead code. This ensures clean, maintainable code.

## Create main entry point in app.py

Build main() function to parse directory argument and launch MainWindow. This provides the application entry point.

## Create __main__.py for module execution

Enable running with `python -m winnow` by creating __main__.py. This provides standard Python module execution.

## Write end-to-end integration test

Test complete workflow from directory scan through comparison to deletion. This validates the full application works together.

## Document installation and usage

Create minimal README with installation steps and basic usage instructions. This helps users get started with the application.
