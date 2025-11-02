# PYTHON_UV_NIX_SETUP.md Review and Recommendations

## Executive Summary

The PYTHON_UV_NIX_SETUP.md document is **comprehensive but over-engineered**
for Winnow's actual requirements. Based on the clarified workflow (ephemeral
state, JPEG-only, 5 photos max in comparison), significant simplification is
recommended.

## ✅ What to Keep

These sections are valuable and should remain:

1. **Overview** (lines 1-11) - Clear introduction to the stack
2. **Philosophy** (lines 13-21) - Good explanation of Nix/uv separation
3. **Project Structure** (lines 23-55) - With modifications (see below)
4. **Key Design Decisions** (lines 58-123) - Core architectural rationale
5. **flake.nix** (lines 127-245) - With simplifications (see below)
6. **pyproject.toml** (lines 247-351) - With simplifications
7. **Development Workflow** (lines 461-509) - Essential setup instructions
8. **Testing Strategy** (lines 534-572) - Good test examples

## ❌ What to Remove

These sections add unnecessary complexity for Winnow's MVP:

### 1. Configuration Management (lines 761-798)

**Remove entirely.** Winnow has no persistent configuration.

```markdown
## Configuration Management

### User Configuration
[entire section about Config class with JSON persistence]
```

**Reason:** Contradicts GOALS.md "ephemeral state" requirement.

### 2. Thumbnail Caching (lines 685-714)

**Remove the cache persistence example.** The thumbnailer is useful, but the
cache-to-disk strategy doesn't match the architecture.

```python
# Remove this part:
def get_thumbnail(self, image_path: Path, size: int = 256) -> Path:
    # Use file hash for cache key
    cache_key = sha256(str(image_path).encode()).hexdigest()
    cache_file = self.cache_dir / f"{cache_key}_{size}.jpg"

    if cache_file.exists():
        # Check if source is newer
        if cache_file.stat().st_mtime > image_path.stat().st_mtime:
            return cache_file
```

**Keep only:** In-memory thumbnail generation (as shown in ARCHITECTURE.md).

### 3. Monitoring and Logging (lines 800-822)

**Simplify or remove.** File-based logging is overkill for a photo viewer.

**Replace with:** Simple console logging for debugging.

### 4. KDE-Specific Integration (lines 627-681)

**Simplify significantly.** The desktop entry and file dialog sections are
premature for MVP.

**Keep only:** Note that PySide6 automatically uses system themes.

### 5. Lazy Loading with Qt (lines 716-743)

**Remove this specific implementation.** It conflicts with the progressive
loading strategy defined in ARCHITECTURE.md.

The example shows on-demand lazy loading per scroll, but Winnow uses batch
progressive loading (first 50, then background).

### 6. Concurrent Thumbnail Generation (lines 745-759)

**Remove.** The progressive loading in ARCHITECTURE.md handles this better
with QTimer-based batching.

### 7. Future Enhancements (lines 824-887)

**Move to ARCHITECTURE.md or separate ROADMAP.md.** These don't belong in a
setup document.

## 🔧 What to Simplify

### 1. Project Structure (lines 32-55)

**Current structure is too complex:**

```text
src/winnow/
├── ui/
│   ├── main_window.py
│   ├── image_grid.py          ← Not needed
│   └── widgets/               ← Not needed
├── core/
│   ├── scanner.py
│   ├── thumbnailer.py
│   └── curator.py             ← Unclear purpose
└── resources/                 ← Not needed for MVP
```

**Replace with ARCHITECTURE.md structure:**

```text
src/winnow/
├── core/
│   ├── scanner.py
│   ├── thumbnailer.py
│   └── session.py             ← Clear name for state
└── ui/
    ├── main_window.py
    ├── thumbnail_strip.py
    ├── viewing_area.py
    └── image_widget.py
```

### 2. System Dependencies in flake.nix (lines 142-157)

**Current: Too many image formats**

```nix
systemDeps = with pkgs; [
  qt6.full
  libGL

  # Image format support
  libjpeg
  libpng        # Remove for JPEG-only MVP
  libtiff       # Remove for JPEG-only MVP
  libwebp       # Remove for JPEG-only MVP

  xorg.libX11
  xorg.libxcb
  wayland       # Remove - not tested yet
];
```

**Simplify to:**

```nix
systemDeps = with pkgs; [
  qt6.full
  libGL
  libjpeg_turbo  # Fast JPEG decoding
  xorg.libX11
  xorg.libxcb
];
```

### 3. pyproject.toml Dependencies (lines 270-283)

**Current: Development dependencies mixed with optional**

```toml
[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-qt>=4.2.0",
    "pytest-cov>=4.0.0",
    "ruff>=0.1.0",
    "pre-commit>=3.0.0",
]
```

**Simplify:** Remove pre-commit from Python deps (it's in Nix), split testing
from dev tools:

```toml
[project.optional-dependencies]
test = [
    "pytest>=7.0.0",
    "pytest-qt>=4.2.0",
    "pytest-cov>=4.0.0",
]
dev = [
    "ruff>=0.1.0",
]
```

### 4. Performance Considerations (lines 683-759)

**Current:** Three separate sections with conflicting approaches

**Consolidate into:** Single "Progressive Thumbnail Loading" section referencing
ARCHITECTURE.md for details.

## 📝 What to Add

### 1. Link to ARCHITECTURE.md

Add at the beginning after "Overview":

```markdown
> **Note:** This document covers the Python/Nix/uv setup. For application
> architecture, component design, and workflow details, see
> [ARCHITECTURE.md](./ARCHITECTURE.md).
```

### 2. Ephemeral State Clarification

Add a note in the "Philosophy" section:

```markdown
### State Management

Winnow uses **completely ephemeral state**:
- No configuration files persist between runs
- No thumbnail cache saved to disk
- All state is in-memory only

This simplifies the architecture and aligns with the "one-time culling"
workflow.
```

### 3. Entry Point Example

The current entry point is fine, but add a note about directory argument:

```python
# src/winnow/__main__.py
import sys
from pathlib import Path
from winnow.app import main

if __name__ == "__main__":
    # Expect current directory or path argument
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    main(directory)
```

## 🎯 Recommended Changes Summary

| Section | Action | Reason |
|---------|--------|--------|
| Overview | Keep | Good intro |
| Philosophy | Add state note | Clarify ephemeral approach |
| Project Structure | Simplify | Match ARCHITECTURE.md |
| Key Design Decisions | Keep | Core rationale |
| flake.nix | Simplify deps | JPEG-only, no Wayland yet |
| pyproject.toml | Simplify deps | Remove redundancy |
| .envrc | Keep | Essential |
| .pre-commit-config.yaml | Keep | Good automation |
| .gitignore | Update | Remove cache references |
| Development Workflow | Keep | Essential instructions |
| Adding Dependencies | Keep | Clear guidance |
| Testing Strategy | Keep | Good examples |
| Performance Considerations | Replace | Link to ARCHITECTURE.md |
| Configuration Management | Remove | No persistent config |
| Monitoring and Logging | Remove/Simplify | Overkill |
| KDE Integration | Simplify | Defer to later |
| Future Enhancements | Move | Separate document |
| CI/CD | Keep | Good for future |
| Troubleshooting | Keep | Helpful |
| Summary | Update | Reflect changes |

## 💡 Additional Recommendations

### 1. Create a ROADMAP.md

Move "Future Enhancements" and create phases:

- **Phase 1 (MVP):** JPEG, basic culling, 1-5 photo comparison
- **Phase 2:** RAW support, keyboard shortcuts, ratings
- **Phase 3:** EXIF display, sorting, batch operations

### 2. Update .gitignore

```gitignore
# Remove this line (thumbnails not cached):
.winnow/

# Add if needed:
*.pyc
.venv/
result
result-*
```

### 3. Simplify README.md

Current README is minimal. After MVP implementation, add:

- Screenshot
- Quick start guide
- Link to GOALS.md and ARCHITECTURE.md

## ✅ Implementation Priority

Now that architecture is clear, recommended implementation order:

### Week 1: Core Logic (No UI)

1. `scanner.py` - Find JPEGs in directory
2. `session.py` - State management
3. `thumbnailer.py` - Generate thumbnails
4. Write unit tests for all three

**Acceptance:** Can scan directory, generate thumbnails, track state

### Week 2: Basic UI

5. `main_window.py` - Skeleton window with two areas
6. `thumbnail_strip.py` - Display thumbnails (static list first)
7. Connect selection to print selected paths

**Acceptance:** Can see thumbnails, select them, see selection

### Week 3: Single Image View

8. `viewing_area.py` - Show/hide based on selection
9. `image_widget.py` - Display one full-res image
10. Add zoom/pan to single image

**Acceptance:** Can select one photo and view/zoom/pan it

### Week 4: Comparison Mode

11. Multi-image layout in `viewing_area.py`
12. Grid layout algorithm
13. Synchronized zoom/pan controller

**Acceptance:** Can compare 2-5 photos with synchronized viewing

### Week 5: Status Management

14. Status overlay in `image_widget.py`
15. Keeper/delete marking
16. Filter controls in thumbnail strip
17. Deletion on exit

**Acceptance:** Can mark photos, filter view, delete on exit

### Week 6: Polish and Performance

18. Progressive thumbnail loading
19. Thumbnail zoom slider
20. Visual polish (colors, borders, layout)
21. Performance testing and optimization

**Acceptance:** App feels fast, looks professional

## 🤔 Final Thoughts

The current PYTHON_UV_NIX_SETUP.md is **excellent reference material** but too
comprehensive for the actual MVP requirements. The main issues:

1. **Scope creep:** Features that aren't needed (persistent config, KDE
   integration details)
2. **Conflicting patterns:** Multiple thumbnail loading approaches
3. **Missing link:** No reference to the actual application architecture

**Recommendation:** Either:

- **Option A:** Heavily edit PYTHON_UV_NIX_SETUP.md to remove unnecessary parts
- **Option B:** Keep it as a "comprehensive reference" and create a shorter
  SETUP.md for the actual Winnow project

I recommend **Option B** - keep the current document as a general-purpose
reference for Python+uv+Nix projects, and create a focused `SETUP.md` specific
to Winnow that references both PYTHON_UV_NIX_SETUP.md and ARCHITECTURE.md.
