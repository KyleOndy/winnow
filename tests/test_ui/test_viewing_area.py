"""Tests for the ViewingArea widget."""

from winnow.ui.viewing_area import ViewingArea


def test_viewing_area_initial_state(qapp):
    """Test that ViewingArea shows empty label initially."""
    viewing_area = ViewingArea()

    # Empty label should not be hidden initially (it's the default state)
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.empty_label.text() == "Select photos from thumbnails below"


def test_viewing_area_set_images_empty_list(qapp):
    """Test that set_images with empty list shows empty label."""
    viewing_area = ViewingArea()

    # Hide the label first, then call with empty list to show it
    viewing_area.empty_label.hide()
    viewing_area.set_images([])

    # Empty label should not be hidden
    assert not viewing_area.empty_label.isHidden()


def test_viewing_area_set_images_single_path(qapp, tmp_path):
    """Test that set_images with single path hides empty label."""
    viewing_area = ViewingArea()

    # Create a test path
    test_path = tmp_path / "photo.jpg"

    # Call with single path
    viewing_area.set_images([test_path])

    # Empty label should be hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_set_images_multiple_paths(qapp, tmp_path):
    """Test that set_images with multiple paths hides empty label."""
    viewing_area = ViewingArea()

    # Create test paths
    path1 = tmp_path / "photo1.jpg"
    path2 = tmp_path / "photo2.jpg"
    path3 = tmp_path / "photo3.jpg"

    # Call with multiple paths
    viewing_area.set_images([path1, path2, path3])

    # Empty label should be hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_toggle_visibility(qapp, tmp_path):
    """Test that toggling between empty and non-empty works correctly."""
    viewing_area = ViewingArea()
    test_path = tmp_path / "photo.jpg"

    # Start with label not hidden
    assert not viewing_area.empty_label.isHidden()

    # Hide with path
    viewing_area.set_images([test_path])
    assert viewing_area.empty_label.isHidden()

    # Show again with empty list
    viewing_area.set_images([])
    assert not viewing_area.empty_label.isHidden()

    # Hide again
    viewing_area.set_images([test_path])
    assert viewing_area.empty_label.isHidden()
