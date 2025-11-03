"""Tests for the MainWindow widget."""

from PySide6.QtWidgets import QPushButton, QScrollArea, QSlider

from winnow.ui.main_window import MainWindow
from winnow.ui.thumbnail_strip import ThumbnailWidget


def test_main_window_initialization(qapp, tmp_path):
    """Test that MainWindow can be initialized with a directory."""
    # Create test directory with JPEG files
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    (test_dir / "photo1.jpg").touch()
    (test_dir / "photo2.jpg").touch()

    # Create MainWindow
    window = MainWindow(test_dir)

    # Verify window was created
    assert window is not None
    assert window.windowTitle() == f"Winnow - {test_dir.name}"


def test_main_window_creates_session(qapp, tmp_path):
    """Test that MainWindow creates a session with correct directory."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    (test_dir / "photo1.jpg").touch()
    (test_dir / "photo2.jpg").touch()

    window = MainWindow(test_dir)

    # Verify session was created with correct directory
    assert window.session is not None
    assert window.session.directory == test_dir


def test_main_window_session_contains_images(qapp, tmp_path):
    """Test that MainWindow session contains scanned images from directory."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    photo1 = test_dir / "photo1.jpg"
    photo2 = test_dir / "photo2.jpg"
    photo3 = test_dir / "photo3.JPG"
    photo1.touch()
    photo2.touch()
    photo3.touch()

    window = MainWindow(test_dir)

    # Verify session contains all JPEG files
    assert len(window.session.images) == 3
    assert photo1 in window.session.images
    assert photo2 in window.session.images
    assert photo3 in window.session.images


def test_main_window_has_viewing_area(qapp, tmp_path):
    """Test that MainWindow has a ViewingArea widget."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()

    window = MainWindow(test_dir)

    # Verify viewing area exists
    assert window.viewing_area is not None


def test_main_window_has_thumbnail_strip(qapp, tmp_path):
    """Test that MainWindow has a ThumbnailStrip widget."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()

    window = MainWindow(test_dir)

    # Verify thumbnail strip exists
    assert window.thumbnail_strip is not None


def test_main_window_with_empty_directory(qapp, tmp_path):
    """Test that MainWindow handles empty directory gracefully."""
    test_dir = tmp_path / "empty"
    test_dir.mkdir()

    window = MainWindow(test_dir)

    # Verify session was created with no images
    assert window.session is not None
    assert len(window.session.images) == 0


def test_main_window_ignores_non_jpeg_files(qapp, tmp_path):
    """Test that MainWindow session only includes JPEG files."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    (test_dir / "photo1.jpg").touch()
    (test_dir / "photo2.png").touch()  # Should be ignored
    (test_dir / "photo3.txt").touch()  # Should be ignored
    (test_dir / "photo4.jpeg").touch()

    window = MainWindow(test_dir)

    # Verify only JPEG files are in session
    assert len(window.session.images) == 2
    # Filenames should be sorted alphabetically
    assert window.session.images[0].name == "photo1.jpg"
    assert window.session.images[1].name == "photo4.jpeg"


def test_main_window_default_size(qapp, tmp_path):
    """Test that MainWindow has a reasonable default size."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()

    window = MainWindow(test_dir)

    # Verify default window size
    assert window.width() == 1200
    assert window.height() == 800


def test_thumbnail_strip_displays_thumbnails(qapp, portrait_image, landscape_image):
    """Test that ThumbnailStrip contains ThumbnailWidget instances for each image."""
    window = MainWindow(portrait_image.parent)

    # Find all ThumbnailWidget instances in the thumbnail strip
    thumbnail_widgets = window.thumbnail_strip.findChildren(ThumbnailWidget)

    # Verify we have widgets for all images
    assert len(thumbnail_widgets) == len(window.session.images)

    # Verify each widget has a pixmap
    for widget in thumbnail_widgets:
        assert widget.pixmap() is not None
        assert not widget.pixmap().isNull()


def test_thumbnail_strip_has_control_bar(qapp, tmp_path):
    """Test that ThumbnailStrip has filter buttons and zoom slider."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    (test_dir / "photo1.jpg").touch()

    window = MainWindow(test_dir)

    # Find control bar elements
    buttons = window.thumbnail_strip.findChildren(QPushButton)
    sliders = window.thumbnail_strip.findChildren(QSlider)

    # Verify we have 3 filter buttons
    assert len(buttons) == 3
    button_texts = [btn.text() for btn in buttons]
    assert "Unmarked" in button_texts
    assert "Keepers" in button_texts
    assert "Deletes" in button_texts

    # Verify buttons are disabled (placeholders)
    for btn in buttons:
        assert not btn.isEnabled()

    # Verify we have a zoom slider
    assert len(sliders) == 1
    slider = sliders[0]
    assert slider.minimum() == 100
    assert slider.maximum() == 400
    assert slider.value() == 150
    assert not slider.isEnabled()


def test_thumbnail_strip_caches_thumbnails(qapp, portrait_image, landscape_image):
    """Test that session.thumbnails is populated with cached pixmaps."""
    window = MainWindow(portrait_image.parent)

    # Verify thumbnails are cached
    assert len(window.session.thumbnails) == len(window.session.images)

    # Verify each image has a cached thumbnail
    for image_path in window.session.images:
        assert image_path in window.session.thumbnails
        pixmap = window.session.thumbnails[image_path]
        assert pixmap is not None
        assert not pixmap.isNull()


def test_thumbnail_strip_horizontal_scroll(qapp, tmp_path):
    """Test that ThumbnailStrip has horizontal scroll area."""
    test_dir = tmp_path / "photos"
    test_dir.mkdir()
    (test_dir / "photo1.jpg").touch()

    window = MainWindow(test_dir)

    # Find scroll area
    scroll_areas = window.thumbnail_strip.findChildren(QScrollArea)
    assert len(scroll_areas) == 1

    scroll_area = scroll_areas[0]

    # Verify scroll policies
    from PySide6.QtCore import Qt

    # Horizontal scrollbar should be available when needed
    assert scroll_area.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded

    # Vertical scrollbar should be disabled
    assert scroll_area.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
