# winnow

**winnow:** _verb_ — to separate the good from the chaff

Fast Linux photo viewer for culling. Compare multiple photos
side-by-side with synchronized zoom and pan. Rate, filter, and quickly
separate keepers from rejects.

Designed for photographers who need efficient batch culling without
the bloat of full DAM software.

## Documentation

- **[GOALS.md](GOALS.md)** - Project vision, goals, workflow, and constraints
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Complete technical architecture and
  component design
- **[SETUP.md](SETUP.md)** - Development environment setup for winnow
- **[PYTHON_UV_NIX_SETUP.md](PYTHON_UV_NIX_SETUP.md)** - General reference for
  Python+uv+Nix projects

## Quick Start

```bash
# Clone and enter directory
cd winnow

# Allow direnv (first time only)
direnv allow

# Development environment auto-loads
# Run the application (once implemented)
uv run winnow /path/to/photos
```

## Project Status

**Phase: Architecture & Planning** - Currently defining architecture and
preparing for implementation.

This is a personal project developed in public. Contributions and feedback
are welcome, but the scope is intentionally focused on my own workflow and
needs.
