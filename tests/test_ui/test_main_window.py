"""Tests for the MainWindow widget."""

from winnow.ui.main_window import MainWindow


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
