# Tasks

## Implement error handling

Add proper error handling for: corrupt JPEG files, files deleted while app
running, permission errors during deletion, and invalid directory paths. Ensure
graceful degradation without crashes.

## Run code quality checks

Execute `ruff format` and `ruff check`, ensure all tests passing, review code
for dead code or TODO comments, and verify type hints on all public interfaces.
Ensures clean, maintainable code.

## Review pytest configuration

Review existing pytest configuration in pyproject.toml. Configuration includes
test discovery patterns, pytest-qt plugin settings, coverage reporting, and
markers. Verify all settings are appropriate and add any missing options.

## Validate MVP success criteria

Confirm all functional requirements met (open directory, view/select/compare
photos, zoom/pan sync, mark/filter/delete), all performance targets achieved,
all tests passing, and user experience is intuitive with clear visual feedback.
