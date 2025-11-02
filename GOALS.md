# winnow - Goals and Non-Goals

## Project Vision

winnow is a fast, focused Linux photo viewer for culling JPEG photos. It
enables photographers to quickly separate keepers from rejects through
efficient multi-photo comparison with synchronized viewing controls.

## Goals

### Performance (Top Priority)

- Instant photo switching and navigation (<100ms selection to display)
- Smooth, responsive zoom and pan operations (60fps / 16ms per frame)
- Handle a few hundred photos per directory efficiently
- Minimal memory footprint (~150MB for typical 200-photo session)
- Fast startup time (first thumbnails visible <500ms)

### Core Functionality

- View and navigate JPEG photos in a directory
- Thumbnail strip with adjustable zoom and filtering
- Multi-photo comparison (typically 2-5 photos) with dynamic grid layout
- Synchronized zoom and pan across all photos in comparison view
- Mark photos as keepers, deletes, or leave unmarked
- Filter thumbnails by status (show/hide unmarked/keepers/deletes)
- Two-phase deletion: mark in-app, confirm and delete on app closure
- Simple, efficient workflow for batch culling

### User Experience

- Ephemeral state (in-memory only, no session persistence)
  - Thumbnails generated on-demand, not cached to disk
  - No configuration files
  - All state cleared on exit
- Two-area UI layout:
  - Persistent thumbnail strip at bottom (horizontal scroll)
  - Main viewing area above (adapts to 0, 1, or N selected photos)
- Clear visual indication of keeper/delete status (color-coded borders)
- Minimal UI complexity (no mode switching, automatic comparison)
- Mouse-driven workflow for MVP (keyboard shortcuts in future phases)

### Platform

- Linux only
- Native performance and integration

## Workflow

The typical winnow session:

1. **Import photos** (outside winnow scope) - Get JPEGs into directories
2. **Launch winnow** in a directory - Opens with thumbnail view
3. **Browse and filter** - View all photos, toggle filters to show/hide by status
4. **Compare photos** - Select 2-5 similar photos for closer comparison
5. **Mark status** - Mark keepers/deletes via overlay buttons
6. **Iterate** - Return to thumbnails, repeat for next set
7. **Exit and delete** - Confirm deletion of marked files on exit

Key behaviors:

- Selecting 1 photo → shows large single image view
- Selecting 2+ photos → automatic comparison grid with synchronized zoom/pan
- Marking photo as delete in comparison → stays visible until deselected
- Filters control thumbnail visibility, not comparison view

## Non-Goals

### Out of Scope

- Persistent state or session management (thumbnails, config, etc.)
- Thumbnail caching to disk
- RAW file support (JPEG only for now)
- Photo editing capabilities
- Metadata management beyond keeper/delete status
- Catalog or database management
- Collection organization features
- Export functionality
- Cloud sync or sharing
- Support for other platforms (Windows, macOS)
- Video file support
- Printing capabilities
- Full DAM (Digital Asset Management) features

## Design Constraints

- Maximum directory size: a few hundred photos (200-300 typical)
- Maximum comparison size: 5 photos (acceptable performance degradation beyond 5)
- State is completely ephemeral and session-scoped
  - Nothing persists to disk between sessions
  - No database, no config files, no cache
- Deletion is two-phase to prevent accidents:
  1. Mark for deletion in-app
  2. Confirm and actually delete on app closure
- Image format support limited to JPEG initially (PNG/WebP in future phases)

## Success Criteria

winnow succeeds if:

1. Photo navigation and switching feels instant
2. Comparing multiple photos side-by-side is fluid and intuitive
3. The culling workflow is faster than existing alternatives
4. The tool gets out of the photographer's way
