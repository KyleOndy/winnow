"""Tests for the ViewingArea widget."""

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget
from winnow.ui.viewing_area import ViewingArea


def test_viewing_area_initial_state(qapp, tmp_path):
    """Test that ViewingArea shows empty label initially."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Empty label should not be hidden initially (it's the default state)
    assert not viewing_area.empty_label.isHidden()
    assert viewing_area.empty_label.text() == "Select photos from thumbnails below"


def test_viewing_area_set_images_empty_list(qapp, tmp_path):
    """Test that set_images with empty list shows empty label."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Hide the label first, then call with empty list to show it
    viewing_area.empty_label.hide()
    viewing_area.set_images([])

    # Empty label should not be hidden
    assert not viewing_area.empty_label.isHidden()


def test_viewing_area_set_images_single_path(qapp, portrait_image):
    """Test that set_images with single path hides empty label."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Call with single path
    viewing_area.set_images([portrait_image])

    # Empty label should be hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_set_images_multiple_paths(qapp, portrait_image, landscape_image):
    """Test that set_images with multiple paths hides empty label."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Create third test path
    path3 = portrait_image.parent / "photo3.jpg"

    # Call with multiple paths
    viewing_area.set_images([portrait_image, landscape_image, path3])

    # Empty label should be hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_toggle_visibility(qapp, portrait_image):
    """Test that toggling between empty and non-empty works correctly."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Start with label not hidden
    assert not viewing_area.empty_label.isHidden()

    # Hide with path
    viewing_area.set_images([portrait_image])
    assert viewing_area.empty_label.isHidden()

    # Show again with empty list
    viewing_area.set_images([])
    assert not viewing_area.empty_label.isHidden()

    # Hide again
    viewing_area.set_images([portrait_image])
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_creates_image_widget_for_single_path(qapp, portrait_image):
    """Test that set_images with single path creates ImageWidget in layout."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Call with single path
    viewing_area.set_images([portrait_image])

    # Check that current_widget is an ImageWidget
    assert viewing_area.current_widget is not None
    assert isinstance(viewing_area.current_widget, ImageWidget)
    assert viewing_area.current_widget.path == portrait_image
    assert viewing_area.current_widget.session == session

    # Check empty label is hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_clears_widget_on_selection_change(qapp, portrait_image, landscape_image):
    """Test that old widget is cleared when selection changes."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Set first image
    viewing_area.set_images([portrait_image])
    first_widget = viewing_area.current_widget
    assert first_widget is not None
    assert first_widget.path == portrait_image

    # Set different image
    viewing_area.set_images([landscape_image])
    second_widget = viewing_area.current_widget
    assert second_widget is not None
    assert second_widget.path == landscape_image
    assert second_widget is not first_widget

    # Set empty list - should clear widget and show empty label
    viewing_area.set_images([])
    assert viewing_area.current_widget is None
    assert not viewing_area.empty_label.isHidden()
