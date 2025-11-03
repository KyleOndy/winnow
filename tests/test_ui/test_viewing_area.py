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

    # Check that image_widgets list has one widget
    assert len(viewing_area.image_widgets) == 1
    assert isinstance(viewing_area.image_widgets[0], ImageWidget)
    assert viewing_area.image_widgets[0].path == portrait_image
    assert viewing_area.image_widgets[0].session == session

    # Check empty label is hidden
    assert viewing_area.empty_label.isHidden()


def test_viewing_area_clears_widget_on_selection_change(qapp, portrait_image, landscape_image):
    """Test that old widget is cleared when selection changes."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Set first image
    viewing_area.set_images([portrait_image])
    assert len(viewing_area.image_widgets) == 1
    first_widget = viewing_area.image_widgets[0]
    assert first_widget.path == portrait_image

    # Set different image
    viewing_area.set_images([landscape_image])
    assert len(viewing_area.image_widgets) == 1
    second_widget = viewing_area.image_widgets[0]
    assert second_widget.path == landscape_image
    assert second_widget is not first_widget

    # Set empty list - should clear widget list and show empty label
    viewing_area.set_images([])
    assert len(viewing_area.image_widgets) == 0
    assert not viewing_area.empty_label.isHidden()


def test_calculate_grid_layout_zero_photos(qapp, tmp_path):
    """Test grid layout with zero photos returns empty list."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(0)

    assert layout == []
    assert isinstance(layout, list)


def test_calculate_grid_layout_one_photo(qapp, tmp_path):
    """Test grid layout with one photo returns single position."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(1)

    assert layout == [(0, 0)]
    assert len(layout) == 1


def test_calculate_grid_layout_two_photos(qapp, tmp_path):
    """Test grid layout with two photos returns 1x2 horizontal layout."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(2)

    assert layout == [(0, 0), (0, 1)]
    assert len(layout) == 2


def test_calculate_grid_layout_three_photos(qapp, tmp_path):
    """Test grid layout with three photos returns 1x3 horizontal layout."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(3)

    assert layout == [(0, 0), (0, 1), (0, 2)]
    assert len(layout) == 3


def test_calculate_grid_layout_four_photos(qapp, tmp_path):
    """Test grid layout with four photos returns 2x2 grid layout."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(4)

    assert layout == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert len(layout) == 4


def test_calculate_grid_layout_five_photos(qapp, tmp_path):
    """Test grid layout with five photos returns dynamic grid with rows of 3."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(5)

    assert layout == [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)]
    assert len(layout) == 5


def test_calculate_grid_layout_six_photos(qapp, tmp_path):
    """Test grid layout with six photos returns 2 rows of 3."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(6)

    assert layout == [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
    assert len(layout) == 6


def test_calculate_grid_layout_seven_photos(qapp, tmp_path):
    """Test grid layout with seven photos continues pattern (3 rows)."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(7)

    expected = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0)]
    assert layout == expected
    assert len(layout) == 7


def test_calculate_grid_layout_eight_photos(qapp, tmp_path):
    """Test grid layout with eight photos continues pattern."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(8)

    expected = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1)]
    assert layout == expected
    assert len(layout) == 8


def test_calculate_grid_layout_nine_photos(qapp, tmp_path):
    """Test grid layout with nine photos returns 3x3 grid."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    layout = viewing_area.calculate_grid_layout(9)

    expected = [
        (0, 0),
        (0, 1),
        (0, 2),
        (1, 0),
        (1, 1),
        (1, 2),
        (2, 0),
        (2, 1),
        (2, 2),
    ]
    assert layout == expected
    assert len(layout) == 9
