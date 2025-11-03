"""Tests for the ViewingArea widget."""

from winnow.core.session import Session
from winnow.ui.viewing_area import ViewingArea


def test_viewing_area_initial_state(qapp, tmp_path):
    """Test that ViewingArea shows empty label initially."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Empty label should not be hidden initially (it's the default state)
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.empty_label.text() == "Select photos from thumbnails below"
    # Photo indicator should be hidden initially
    assert viewing_area.photo_indicator.isHidden()


def test_viewing_area_set_images_empty_list(qapp, tmp_path):
    """Test that set_images with empty list shows empty label."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Hide the label first, then call with empty list to show it
    viewing_area.empty_label.hide()
    viewing_area.photo_indicator.show()
    viewing_area.set_images([])

    # Empty label should not be hidden, photo indicator should be hidden
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.photo_indicator.isHidden()


def test_viewing_area_set_images_single_path(qapp, tmp_path):
    """Test that set_images with single path hides empty label and shows indicator."""
    # Create a test path
    test_path = tmp_path / "photo.jpg"
    session = Session(directory=tmp_path, images=[test_path])
    viewing_area = ViewingArea(session)

    # Call with single path
    viewing_area.set_images([test_path])

    # Empty label should be hidden, indicator should show
    assert viewing_area.empty_label.isHidden()
    assert not viewing_area.photo_indicator.isHidden()
    assert viewing_area.photo_indicator.text() == "1/1"


def test_viewing_area_set_images_multiple_paths(qapp, tmp_path):
    """Test that set_images with multiple paths shows selection count."""
    # Create test paths
    path1 = tmp_path / "photo1.jpg"
    path2 = tmp_path / "photo2.jpg"
    path3 = tmp_path / "photo3.jpg"
    session = Session(directory=tmp_path, images=[path1, path2, path3])
    viewing_area = ViewingArea(session)

    # Call with multiple paths
    viewing_area.set_images([path1, path2, path3])

    # Empty label should be hidden, indicator should show count
    assert viewing_area.empty_label.isHidden()
    assert not viewing_area.photo_indicator.isHidden()
    assert viewing_area.photo_indicator.text() == "1/3 · 3 selected"


def test_viewing_area_toggle_visibility(qapp, tmp_path):
    """Test that toggling between empty and non-empty works correctly."""
    test_path = tmp_path / "photo.jpg"
    session = Session(directory=tmp_path, images=[test_path])
    viewing_area = ViewingArea(session)

    # Start with label not hidden, indicator hidden
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.photo_indicator.isHidden()

    # Hide label, show indicator with path
    viewing_area.set_images([test_path])
    assert viewing_area.empty_label.isHidden()
    assert not viewing_area.photo_indicator.isHidden()

    # Show label again, hide indicator with empty list
    viewing_area.set_images([])
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.photo_indicator.isHidden()

    # Hide label, show indicator again
    viewing_area.set_images([test_path])
    assert viewing_area.empty_label.isHidden()
    assert not viewing_area.photo_indicator.isHidden()
