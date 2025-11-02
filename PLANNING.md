# Winnow Implementation Planning

## Project Overview

Winnow is a fast, focused Linux photo viewer for culling JPEG photos. The goal
is to enable photographers to quickly separate keepers from rejects through
efficient multi-photo comparison with synchronized viewing controls.

**Key Architectural Principles:**

- Ephemeral state - nothing persists between sessions
- Progressive loading - show UI fast, load content in background
- Performance focused - smooth zoom/pan, responsive selection changes
- Simplicity first - avoid over-engineering

## Current Status

### Phase: Architecture & Planning Complete

We have comprehensive documentation defining:

- Project goals and workflow (GOALS.md)
- Complete technical architecture (ARCHITECTURE.md)
- Development environment setup (SETUP.md, PYTHON_UV_NIX_SETUP.md)

### Next Phase: Implementation

Ready to begin building the MVP following the implementation order defined in
ARCHITECTURE.md.

## MVP Scope

### Core Features

- View and navigate JPEG photos in a directory (200-300 photos typical)
- Thumbnail strip at bottom with adjustable zoom and filtering
- Multi-photo comparison (2-5 photos) with dynamic grid layout
- Synchronized zoom and pan across all photos in comparison view
- Mark photos as keepers, deletes, or leave unmarked
- Filter thumbnails by status (show/hide unmarked/keepers/deletes)
- Two-phase deletion: mark in-app, confirm and delete on app closure

### Performance Targets

- Initial load (first thumbnails visible): <500ms
- Selection change (thumbnail → main view): <100ms
- Zoom/pan in comparison mode: 60fps (16ms per frame)
- Filter toggle: <50ms
- Thumbnail zoom change: <2s (regenerate all visible)

### Technical Stack

- **Python 3.11+** with **PySide6** for GUI
- **uv** for Python dependency management
- **Nix flakes** for reproducible system dependencies
- **direnv** for automatic environment activation
- **ruff** for linting and formatting
- **pytest** for testing

## Implementation Order

The implementation follows a bottom-up approach, building foundation first and
adding complexity incrementally.

### Phase 1: Core Logic (No UI)

**Goal:** Establish core business logic and data management without UI
complexity.

**Components to Build:**

1. **Scanner** (`core/scanner.py`) - Find JPEG files in a directory
   - Non-recursive directory scanning
   - Filter by JPEG extensions (.jpg, .jpeg, .JPG, .JPEG)
   - Sort by filename for predictable order

2. **Session State** (`core/session.py`) - Central state management
   - PhotoStatus enum (UNMARKED, KEEPER, DELETE)
   - Session dataclass with:
     - directory: Path to photo directory
     - images: list of found JPEGs
     - keepers/deletes: sets for status tracking
     - selected: list of currently selected photos
     - filter state: show_unmarked/keepers/deletes booleans
     - thumbnails: in-memory QPixmap cache
   - Methods: get_status(), set_status(), filtered_images(), count_deletes()

3. **Thumbnailer** (`core/thumbnailer.py`) - Generate thumbnails
   - Use Pillow for thumbnail generation
   - Convert to QPixmap for Qt display
   - Configurable size (default 150px)
   - No disk caching (memory only)
   - Fast generation (~20ms per image)

**Testing:**

- Unit tests for Scanner: finding images, filtering, sorting
- Unit tests for Session: status management, filtering logic
- Unit tests for Thumbnailer: generation, size handling, error cases

**Completion Criteria:**

- Can scan directory and find JPEGs
- Can track photo status in memory
- Can generate thumbnails efficiently
- All unit tests passing

### Phase 2: Basic UI Shell

**Goal:** Create the main window structure and display thumbnails without
advanced features.

**Components to Build:**

1. **Main Window** (`ui/main_window.py`) - Application container
   - QMainWindow with vertical layout
   - Initialize session from directory path
   - ViewingArea (top, stretch=1)
   - ThumbnailStrip (bottom, fixed height)
   - Connect signals between components
   - Handle window close event (deletion prompt)

2. **Thumbnail Strip** (`ui/thumbnail_strip.py`) - Bottom horizontal strip
   - Fixed height (220px)
   - Control bar: filter buttons + zoom slider
   - Scrollable thumbnail container (horizontal)
   - Simple thumbnail loading (all at once first, progressive later)
   - Click handling: single select (normal click), multi-select (Ctrl+click)
   - Emit selection_changed signal

3. **Thumbnail Widget** (`ui/thumbnail_strip.py`) - Individual thumbnail
   - Display QPixmap from session cache
   - Color-coded border based on status:
     - Blue (3px): selected
     - Green (2px): keeper
     - Red (2px): delete
     - Gray (1px): unmarked
   - Update border on selection/status changes

4. **Viewing Area Skeleton** (`ui/viewing_area.py`) - Main display area
   - Start with empty state message
   - "Select photos from thumbnails below"
   - Grid layout for future multi-image display

**Testing:**

- UI tests: window opens, thumbnails display
- UI tests: selection changes (single, multi)
- UI tests: filter buttons toggle correctly
- Integration: session state updates on selection

**Completion Criteria:**

- Window opens with two-area layout
- Thumbnails display in bottom strip
- Can select thumbnails (single and multi)
- Selection state visually indicated
- Filter buttons toggle (no filtering logic yet)

### Phase 3: Single Image Viewing

**Goal:** Display full-resolution images when one photo is selected, with zoom
and pan.

**Components to Build:**

1. **Image Widget** (`ui/image_widget.py`) - Zoomable/pannable image
   - Load full-resolution image with QPixmap
   - Display in QLabel with proper scaling
   - Zoom controls: mouse wheel
   - Pan controls: click and drag
   - Zoom range: 0.1x to 10x
   - Fit-to-widget at 1.0x zoom
   - Smooth 60fps updates

2. **Status Overlay** (`ui/image_widget.py`) - Keeper/delete buttons
   - Semi-transparent background
   - Three buttons: K (keeper), D (delete), X (clear)
   - Position: top-left corner (10, 10)
   - Visual feedback: highlight active status
   - Connect to session.set_status()

3. **Viewing Area Single Image** (`ui/viewing_area.py`) - Show single image
   - set_images() method handles selection changes
   - 0 selected: show empty state
   - 1 selected: create ImageWidget, display full screen
   - Clear previous widgets on selection change

**Testing:**

- UI tests: single image displays when selected
- UI tests: zoom in/out with mouse wheel
- UI tests: pan with click and drag
- UI tests: status overlay buttons work
- Integration: status changes update session and thumbnail borders

**Completion Criteria:**

- Single image view displays full-resolution photo
- Zoom and pan work smoothly (60fps)
- Can mark as keeper/delete via overlay
- Status changes reflected in thumbnail strip
- Empty state shows when nothing selected

### Phase 4: Comparison Mode

**Goal:** Display multiple photos side-by-side with synchronized zoom and pan.

**Components to Build:**

1. **Grid Layout Algorithm** (`ui/viewing_area.py`) - Calculate photo positions
   - 2 photos: 1x2 (side by side)
   - 3 photos: 1x3 (horizontal row)
   - 4 photos: 2x2 (grid)
   - 5+ photos: dynamic grid (rows of 3)
   - Return list of (row, col) positions

2. **Synchronized View Controller** (`ui/viewing_area.py`) - Manage sync
   - Track multiple ImageWidget instances
   - Connect to each widget's zoom_changed and pan_changed signals
   - Broadcast zoom changes to all widgets (except sender)
   - Broadcast pan changes to all widgets (except sender)
   - Handle widget addition and clearing

3. **Synchronized Image Widget** (`ui/image_widget.py`) - Emit sync signals
   - Add synchronized flag (True for comparison mode)
   - Emit zoom_changed signal when zoom changes
   - Emit pan_changed signal when pan changes
   - Receive set_zoom() and set_pan() without re-emitting
   - Each widget has own status overlay

4. **Viewing Area Comparison** (`ui/viewing_area.py`) - Multi-image layout
   - 2+ selected: calculate grid layout
   - Create ImageWidget for each photo with synchronized=True
   - Add widgets to grid at calculated positions
   - Register all widgets with SynchronizedViewController

**Testing:**

- UI tests: 2-5 photos display in grid
- UI tests: zooming one photo zooms all
- UI tests: panning one photo pans all
- UI tests: each photo has own status overlay
- Integration: grid layout correct for different counts

**Completion Criteria:**

- Can select 2-5 photos and see comparison grid
- Zoom synchronized across all photos
- Pan synchronized across all photos
- Each photo independently markable as keeper/delete
- Grid layout adapts to photo count

### Phase 5: Filtering and State Management

**Goal:** Complete the keeper/delete workflow with filtering and deletion.

**Components to Build:**

1. **Filter Controls** (`ui/thumbnail_strip.py`) - Wire up filter buttons
   - Connect button toggles to session state
   - Update session.show_unmarked/keepers/deletes
   - Emit filter_changed signal
   - Refresh thumbnail display based on filters

2. **Filtered Thumbnail Display** (`ui/thumbnail_strip.py`) - Apply filters
   - refresh_thumbnails() method
   - Clear existing thumbnail widgets
   - Get session.filtered_images()
   - Recreate only visible thumbnails
   - Preserve selection state if still visible

3. **Deletion Flow** (`ui/main_window.py`) - Confirm and delete on exit
   - closeEvent() handler
   - Check session.count_deletes()
   - If > 0: show QMessageBox confirmation dialog
   - If confirmed: call delete_marked_files()
   - delete_marked_files(): path.unlink() for each in session.deletes
   - Error handling: print failures, continue with rest

**Testing:**

- UI tests: filter buttons hide/show thumbnails
- UI tests: marked photos hide when filter toggled
- UI tests: close event shows confirmation if deletes marked
- Integration: actual file deletion on confirmation
- Edge cases: filter with no matches, delete failures

**Completion Criteria:**

- Filter buttons show/hide thumbnails by status
- Can mark photos as keeper/delete in comparison mode
- Filter state persists during session
- Confirmation dialog on exit if files marked for delete
- Files actually deleted on confirmation
- Clean exit on cancel

### Phase 6: Progressive Loading

**Goal:** Make the app feel fast by loading thumbnails progressively.

**Components to Build:**

1. **Progressive Thumbnail Loading** (`ui/thumbnail_strip.py`) - Background
   loading
   - start_loading() method called from MainWindow
   - Load first 50 thumbnails immediately (placeholders show filenames)
   - Use QTimer to load remaining in batches of 10
   - Timer interval: 100ms (10 thumbnails per 100ms)
   - Stop timer when all loaded
   - Track load_index to resume batching

2. **Loading Indicators** (`ui/thumbnail_strip.py`) - Show progress
   - Thumbnail widgets show filename while loading
   - Replace with actual QPixmap when generated
   - No spinner needed (fast enough)

**Testing:**

- Performance tests: first thumbnails visible < 500ms
- Performance tests: all 200 thumbnails loaded < 5s
- UI tests: thumbnails populate progressively
- Verify: UI remains responsive during loading

**Completion Criteria:**

- First thumbnails visible under 500ms
- Can interact with UI while thumbnails load
- All thumbnails eventually load in background
- Smooth user experience (no freezing)

### Phase 7: Thumbnail Zoom

**Goal:** Allow user to adjust thumbnail size for better viewing.

**Components to Build:**

1. **Zoom Slider** (`ui/thumbnail_strip.py`) - Size control
   - QSlider (horizontal, range 100-400, default 150)
   - Connect valueChanged to on_zoom_changed()
   - Update thumbnailer.set_size(value)
   - Regenerate all visible thumbnails at new size

2. **Thumbnail Regeneration** (`ui/thumbnail_strip.py`) - Handle resize
   - For each visible ThumbnailWidget: call regenerate_thumbnail()
   - regenerate_thumbnail(): update label size, call thumbnailer.generate()
   - Update QPixmap in session cache
   - ~2 seconds for 200 thumbnails (acceptable)

**Testing:**

- UI tests: slider changes thumbnail size
- Performance tests: regeneration under 2s for 200 thumbnails
- UI tests: thumbnails maintain aspect ratio
- Edge cases: zoom at min/max values

**Completion Criteria:**

- Zoom slider adjusts thumbnail size (100-400px)
- Thumbnails regenerate at new size smoothly
- Performance meets target (<2s for 200 photos)
- Aspect ratios preserved

### Phase 8: Polish and Testing

**Goal:** Ensure quality, fix bugs, optimize performance.

**Tasks:**

1. **Visual Polish**
   - Verify color scheme (status colors, selection highlights)
   - Ensure consistent spacing and margins
   - Check window sizing and layout on different resolutions
   - Test with different photo aspect ratios (portrait, landscape, square)

2. **Performance Validation**
   - Measure initial load time (target: <500ms)
   - Measure selection change time (target: <100ms)
   - Profile zoom/pan frame rate (target: 60fps)
   - Test with maximum directory size (300 photos)

3. **Edge Case Testing**
   - Empty directory
   - Directory with 1 photo
   - Directory with 1000 photos (acceptable degradation)
   - Very large photos (>50MB)
   - Mixed orientations in comparison mode

4. **Error Handling**
   - Corrupt JPEG files
   - Deleted files while app running
   - Permission errors during deletion
   - Invalid directory paths

5. **Code Quality**
   - Run ruff format and ruff check
   - Ensure all tests passing
   - Review for dead code or TODO comments
   - Check type hints on public interfaces

**Completion Criteria:**

- All performance targets met
- No crashes on edge cases
- Clean linter output
- 100% of written tests passing
- Code is simple and maintainable

## Development Environment Setup

Before implementation begins, ensure development environment is ready:

1. **Repository Structure**
   - Create required directories: src/winnow/core, src/winnow/ui,
     tests/test_core, tests/test_ui
   - Set up **init**.py files in all packages
   - Create app.py with main() entry point
   - Create **main**.py to enable `python -m winnow`

2. **Development Tools**
   - Verify flake.nix provides: Python 3.11, PySide6, Qt6, libjpeg-turbo,
     ruff, pytest
   - Set up .envrc for direnv integration
   - Configure pyproject.toml with dependencies and tool settings
   - Test `direnv allow` activates environment correctly

3. **Testing Infrastructure**
   - Install pytest, pytest-qt, pytest-cov
   - Configure pytest in pyproject.toml
   - Create test fixtures for sample images
   - Set up coverage reporting

## Non-Goals for MVP

These are explicitly OUT OF SCOPE for the initial implementation:

- RAW file support (JPEG only)
- Persistent configuration or session state
- Thumbnail caching to disk
- Keyboard shortcuts (mouse-driven only)
- Editing capabilities
- Metadata display (EXIF)
- Multiple directory support
- Cloud sync or export
- Cross-platform support (Linux only)

## Success Criteria

The MVP is complete when:

1. **Functional Requirements:**
   - Can open a directory of JPEGs
   - Can view thumbnails and select photos
   - Can compare 2-5 photos side-by-side
   - Zoom and pan work smoothly and are synchronized
   - Can mark photos as keeper/delete
   - Can filter thumbnails by status
   - Files are deleted on exit after confirmation

2. **Performance Requirements:**
   - Initial load < 500ms (first thumbnails visible)
   - Selection change < 100ms
   - Zoom/pan at 60fps
   - Handles 200-300 photos smoothly

3. **Code Quality:**
   - All tests passing
   - Linter passes (ruff)
   - Code follows existing conventions
   - No obvious bugs or crashes

4. **User Experience:**
   - Interface is intuitive (no mode switching)
   - Visual feedback is clear (status colors, selection)
   - Workflow is faster than alternatives

## Future Phases (Post-MVP)

After MVP is complete and validated:

**Phase 2 Potential Features:**

- Keyboard shortcuts for power users
- RAW file support (read-only via libraw)
- Rating system (1-5 stars)
- Configurable thumbnail strip position
- PNG/WebP support

**Phase 3 Potential Features:**

- EXIF data display
- Sort options (date, filename, size)
- Batch operations (mark all visible)
- Configurable grid layouts
- Move files (not just delete)

## Risk Mitigation

**Performance Risks:**

- If thumbnail generation is slow: Consider using Qt's built-in JPEG decoder
  instead of Pillow
- If zoom/pan is choppy: Profile and optimize QPixmap scaling, consider
  caching scaled versions
- If memory usage is high: Implement LRU cache for full-res images (currently
  loads all selected)

**UI Complexity Risks:**

- If grid layout is complex: Start with simple fixed layouts, add dynamic
  calculation later
- If synchronization is buggy: Thoroughly test signal emission and blocking
  logic
- If filter performance is poor: Consider incremental updates instead of full
  rebuild

**Testing Challenges:**

- UI testing can be brittle: Focus on business logic tests, use pytest-qt
  sparingly
- Image fixture size: Use small test images to keep test suite fast
- Platform-specific issues: Test on actual Linux desktop environment, not
  just headless

## Getting Started

To begin implementation:

1. Read this PLANNING.md thoroughly
2. Run `/task:decompose` to generate TASKS.md with granular implementation tasks
3. Run `/task:sync` to validate task list
4. Run `/task:plan` to begin deep research for first task
5. Implement task following the plan
6. Run `/task:done` to commit and move to next task

Each phase should result in working, tested code before moving to the next
phase. The implementation order is designed to build complexity incrementally
while maintaining a working application at each step.
