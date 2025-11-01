# winnow - Goals and Non-Goals

## Project Vision

winnow is a fast, focused Linux photo viewer for culling JPEG photos. It
enables photographers to quickly separate keepers from rejects through
efficient multi-photo comparison with synchronized viewing controls.

## Goals

### Performance (Top Priority)

- Instant photo switching and navigation
- Smooth, responsive zoom and pan operations
- Handle a few hundred photos per directory efficiently
- Minimal memory footprint
- Fast startup time

### Core Functionality

- View and navigate JPEG photos in a directory
- Multi-photo side-by-side comparison with flexible grid layout
- Synchronized zoom and pan across all visible photos
- Mark photos as keepers
- Mark photos for deletion (two-phase: mark in-app, delete on closure or manual action)
- Simple, efficient workflow for batch culling

### User Experience

- Ephemeral state (in-memory only, no session persistence)
- Clear visual indication of keeper/delete status
- Minimal UI complexity
- Interaction model TBD (keyboard-driven likely primary)

### Platform

- Linux only
- Native performance and integration

## Non-Goals

### Out of Scope

- Persistent state or session management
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

- Maximum directory size: a few hundred photos
- State is ephemeral and session-scoped
- Deletion is two-phase to prevent accidents:
  1. Mark for deletion in-app
  2. Actually delete on app closure or explicit action
- Image format support limited to JPEG initially

## Success Criteria

winnow succeeds if:

1. Photo navigation and switching feels instant
2. Comparing multiple photos side-by-side is fluid and intuitive
3. The culling workflow is faster than existing alternatives
4. The tool gets out of the photographer's way
