# Winnow Development Setup

This guide covers setting up the development environment for winnow. For
general Python+uv+Nix information, see
[PYTHON_UV_NIX_SETUP.md](PYTHON_UV_NIX_SETUP.md).

## Overview

Winnow uses:

- **Python 3.11+** with **PySide6** for the GUI
- **uv** for fast Python dependency management
- **Nix flakes** for reproducible system dependencies
- **direnv** for automatic environment activation
- **ruff** for linting and formatting
- **pytest** for testing

## Prerequisites

Install on your system (NixOS or with Nix package manager):

```bash
# On NixOS, these should already be available
nix --version
direnv --version
```

## Project Structure

```text
winnow/
├── flake.nix              # Nix development environment
├── flake.lock             # Nix dependency lock
├── .envrc                 # direnv configuration
├── pyproject.toml         # Python project metadata and dependencies
├── uv.lock               # Python dependency lock (auto-generated)
├── README.md
├── GOALS.md              # Project vision and constraints
├── ARCHITECTURE.md       # Technical architecture
├── SETUP.md              # This file
├── src/
│   └── winnow/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── scanner.py
│       │   ├── thumbnailer.py
│       │   └── session.py
│       └── ui/
│           ├── __init__.py
│           ├── main_window.py
│           ├── thumbnail_strip.py
│           ├── viewing_area.py
│           └── image_widget.py
└── tests/
    ├── __init__.py
    ├── test_core/
    │   ├── test_scanner.py
    │   ├── test_thumbnailer.py
    │   └── test_session.py
    └── test_ui/
        └── test_main_window.py
```

## Initial Setup

### 1. Clone and Enter Directory

```bash
git clone <repo-url>
cd winnow
```

### 2. Allow direnv

```bash
direnv allow
```

This automatically:

- Enters the Nix development shell
- Creates a Python virtual environment with uv
- Installs dependencies
- Activates the environment

You'll see output like:

```text
direnv: loading ~/winnow/.envrc
Creating Python virtual environment with uv...
Installing dependencies...
Winnow development environment loaded
```

### 3. Verify Setup

```bash
# Check Python version
python --version  # Should be 3.11+

# Check uv is available
uv --version

# Check dependencies are installed
uv pip list
```

## Development Workflow

### Running the Application

```bash
# Run from source (during development)
uv run python -m winnow /path/to/photos

# Or once installed in dev mode
uv run winnow /path/to/photos
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=winnow --cov-report=term-missing

# Run specific test file
uv run pytest tests/test_core/test_scanner.py

# Run tests matching pattern
uv run pytest -k "thumbnail"
```

### Code Quality

```bash
# Format code
ruff format src/ tests/

# Lint code
ruff check src/ tests/

# Fix auto-fixable issues
ruff check --fix src/ tests/
```

### Adding Dependencies

```bash
# Add runtime dependency
uv add package-name

# Add development dependency
uv add --dev package-name

# This updates pyproject.toml and uv.lock automatically
```

### Managing the Environment

```bash
# Update dependencies after changing pyproject.toml
uv sync

# Regenerate lock file
uv lock

# Clean and recreate virtual environment
rm -rf .venv
direnv reload  # Will recreate .venv
```

## Configuration Files

### flake.nix

Provides the Nix development environment with:

- Python 3.11 interpreter
- Qt6 libraries for PySide6
- JPEG libraries (libjpeg-turbo)
- X11 libraries for GUI
- Development tools (uv, ruff, git)

Key dependencies:

```nix
systemDeps = with pkgs; [
  qt6.full           # Qt6 framework
  libGL              # OpenGL support
  libjpeg_turbo      # Fast JPEG decoding
  xorg.libX11        # X11 support
  xorg.libxcb        # X11 protocol
];

devTools = with pkgs; [
  uv                 # Python package manager
  python311          # Python interpreter
  ruff               # Linter and formatter
  git                # Version control
];
```

### pyproject.toml

Python project configuration:

```toml
[project]
name = "winnow"
version = "0.1.0"
description = "A focused image curator"
requires-python = ">=3.11"

dependencies = [
    "PySide6>=6.6.0",   # Qt6 GUI framework
    "Pillow>=10.0.0",   # Image processing
]

[project.optional-dependencies]
test = [
    "pytest>=7.0.0",
    "pytest-qt>=4.2.0",
    "pytest-cov>=4.0.0",
]
dev = [
    "ruff>=0.1.0",
]

[project.scripts]
winnow = "winnow.app:main"
```

### .envrc

Direnv configuration for automatic environment loading:

```bash
#!/usr/bin/env bash
# Load Nix development environment
use flake

# Activate Python virtual environment
if [ -f .venv/bin/activate ]; then
  source .venv/bin/activate
fi
```

## Architecture Principles

### Ephemeral State

Winnow has **completely ephemeral state**:

- ✅ Thumbnails generated on-demand (not cached to disk)
- ✅ Session state in memory only
- ✅ No configuration files
- ✅ Clean slate on every run

This simplifies the codebase and aligns with the "one-time culling" workflow.

### Performance Targets

From [ARCHITECTURE.md](ARCHITECTURE.md):

| Operation | Target |
|-----------|--------|
| Initial load (first thumbnails) | <500ms |
| Selection change | <100ms |
| Zoom/pan | 60fps (16ms) |
| Filter toggle | <50ms |

### JPEG Only (MVP)

Phase 1 focuses exclusively on JPEG:

- Simpler dependencies
- Faster implementation
- Matches 90% use case

RAW support is planned for Phase 2.

## Troubleshooting

### Qt Platform Plugin Issues

**Error:** `Could not load the Qt platform plugin "xcb"`

**Solution:** The Nix shell sets `LD_LIBRARY_PATH` automatically. If you see
this error, ensure you're inside the direnv shell:

```bash
echo $LD_LIBRARY_PATH  # Should include Qt libraries
direnv reload          # Reload if needed
```

### uv Command Not Found

**Error:** `bash: uv: command not found`

**Solution:** You're not in the Nix development shell:

```bash
direnv allow  # Or direnv reload
```

### Virtual Environment Issues

**Error:** Dependencies not found or version conflicts

**Solution:** Recreate the virtual environment:

```bash
rm -rf .venv uv.lock
direnv reload
```

### PySide6 Import Errors

**Error:** `ImportError: cannot import name 'QApplication'`

**Solution:** Qt6 libraries missing from Nix environment:

```bash
# Verify Qt is in the environment
nix develop -c python -c "from PySide6.QtWidgets import QApplication"

# If fails, check flake.nix includes qt6.full
```

## Development Tips

### Progressive Implementation

Follow the implementation order from
[ARCHITECTURE.md](ARCHITECTURE.md#implementation-order):

1. **Week 1:** Core logic (scanner, session, thumbnailer) + tests
2. **Week 2:** Basic UI (main window, thumbnail strip)
3. **Week 3:** Single image view with zoom/pan
4. **Week 4:** Comparison mode with synchronized viewing
5. **Week 5:** Status management (mark keeper/delete, filters)
6. **Week 6:** Polish and performance optimization

### Testing Strategy

- Write tests **as you implement** each component
- Use `pytest-qt` for GUI testing
- Test business logic separately from UI
- Aim for >80% coverage on core logic

### Code Style

- Follow PEP 8 (enforced by ruff)
- Use type hints for public interfaces
- Keep functions small and focused
- Document complex algorithms

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/thumbnail-strip

# Make changes, test, format
ruff format src/ tests/
ruff check --fix src/ tests/
uv run pytest

# Commit
git add .
git commit -m "feat: implement thumbnail strip component"

# Push
git push origin feature/thumbnail-strip
```

## Next Steps

1. **Read [ARCHITECTURE.md](ARCHITECTURE.md)** - Understand component design
2. **Start with core logic** - Implement scanner, session, thumbnailer
3. **Write tests** - Ensure components work in isolation
4. **Build UI incrementally** - One component at a time
5. **Test with real photos** - Use actual culling workflow

## Reference

- [GOALS.md](GOALS.md) - Project vision and constraints
- [ARCHITECTURE.md](ARCHITECTURE.md) - Complete technical architecture
- [PYTHON_UV_NIX_SETUP.md](PYTHON_UV_NIX_SETUP.md) - General Python+uv+Nix
  reference
- [PySide6 Documentation](https://doc.qt.io/qtforpython-6/)
- [Pillow Documentation](https://pillow.readthedocs.io/)
