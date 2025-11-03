"""Tests for the ViewingArea widget."""

import pytest

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget
from winnow.ui.viewing_area import ViewingArea, ZoomControlOverlay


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


# ZoomControlOverlay Tests


def test_zoom_overlay_initializes(qapp, tmp_path):
    """Test that ZoomControlOverlay initializes with correct buttons."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Check overlay exists
    assert viewing_area.zoom_overlay is not None
    assert isinstance(viewing_area.zoom_overlay, ZoomControlOverlay)

    # Check buttons exist
    assert viewing_area.zoom_overlay.btn_zoom_100 is not None
    assert viewing_area.zoom_overlay.btn_zoom_fit is not None

    # Check button labels
    assert viewing_area.zoom_overlay.btn_zoom_100.text() == "100%"
    assert viewing_area.zoom_overlay.btn_zoom_fit.text() == "Fit"


def test_zoom_overlay_hidden_when_no_images(qapp, tmp_path):
    """Test that zoom overlay is hidden when no images are displayed."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # Initially hidden
    assert viewing_area.zoom_overlay.isHidden()

    # Still hidden after setting empty list
    viewing_area.set_images([])
    assert viewing_area.zoom_overlay.isHidden()


def test_zoom_overlay_visible_with_single_image(qapp, portrait_image):
    """Test that zoom overlay is visible when single image is displayed."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set single image
    viewing_area.set_images([portrait_image])

    # Overlay should be visible
    assert not viewing_area.zoom_overlay.isHidden()


def test_zoom_overlay_visible_with_multiple_images(qapp, portrait_image, landscape_image):
    """Test that zoom overlay is visible in comparison mode."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Set multiple images
    viewing_area.set_images([portrait_image, landscape_image])

    # Overlay should be visible
    assert not viewing_area.zoom_overlay.isHidden()


def test_zoom_overlay_positioned_bottom_right(qapp, portrait_image):
    """Test that zoom overlay is positioned at bottom-right corner."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Show and resize the widget so it has a real size
    viewing_area.show()
    viewing_area.resize(800, 600)

    # Set image to show overlay
    viewing_area.set_images([portrait_image])

    # Process pending events to ensure layout is updated
    qapp.processEvents()

    # Check position is bottom-right (with 10px margin)
    expected_x = 800 - viewing_area.zoom_overlay.width() - 10
    expected_y = 600 - viewing_area.zoom_overlay.height() - 10

    assert viewing_area.zoom_overlay.x() == expected_x
    assert viewing_area.zoom_overlay.y() == expected_y


def test_zoom_to_fit_button_sets_zoom_one(qapp, portrait_image):
    """Test that Fit button sets zoom to 1.0 on all widgets."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set image
    viewing_area.set_images([portrait_image])
    widget = viewing_area.image_widgets[0]

    # Set a different zoom level first
    widget.set_zoom(2.5, emit_signal=False)
    assert widget.zoom_level == pytest.approx(2.5)

    # Click Fit button
    viewing_area.zoom_overlay.btn_zoom_fit.click()

    # Zoom should be reset to 1.0
    assert widget.zoom_level == pytest.approx(1.0)


def test_zoom_to_100_calculates_correct_zoom(qapp, portrait_image):
    """Test that 100% button calculates correct zoom level for 1:1 pixel ratio."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set image
    viewing_area.set_images([portrait_image])
    widget = viewing_area.image_widgets[0]

    # Calculate expected zoom for 1:1 pixel ratio
    # Since update_display does: new_size = original_size * zoom_level
    # For 1:1 we need: original_size * zoom_level = target_size
    # Therefore: zoom_level = target_size / original_size
    original_size = widget.original_pixmap.size()
    target_size = widget.size()

    # Use the smaller ratio to ensure image fits on screen
    expected_zoom = min(
        target_size.width() / original_size.width(),
        target_size.height() / original_size.height(),
    )

    # Calculate what the overlay will calculate
    calculated_zoom = viewing_area.zoom_overlay.calculate_zoom_to_100()

    # Should match our calculation
    assert calculated_zoom == pytest.approx(expected_zoom)


def test_zoom_to_100_button_applies_zoom(qapp, portrait_image):
    """Test that 100% button applies calculated zoom to widget."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set image
    viewing_area.set_images([portrait_image])
    widget = viewing_area.image_widgets[0]

    # Start at zoom 1.0
    assert widget.zoom_level == pytest.approx(1.0)

    # Click 100% button
    viewing_area.zoom_overlay.btn_zoom_100.click()

    # Calculate expected zoom
    calculated_zoom = viewing_area.zoom_overlay.calculate_zoom_to_100()

    # Zoom should match calculated value
    assert widget.zoom_level == pytest.approx(calculated_zoom)


def test_zoom_buttons_work_comparison_mode(qapp, portrait_image, landscape_image):
    """Test that zoom buttons work in comparison mode with multiple widgets."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Set multiple images
    viewing_area.set_images([portrait_image, landscape_image])

    # Should have 2 widgets
    assert len(viewing_area.image_widgets) == 2

    # Set different zoom on both
    for widget in viewing_area.image_widgets:
        widget.set_zoom(3.0, emit_signal=False)

    # Click Fit button
    viewing_area.zoom_overlay.btn_zoom_fit.click()

    # Both should be at 1.0
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == pytest.approx(1.0)

    # Click 100% button
    viewing_area.zoom_overlay.btn_zoom_100.click()

    # Calculate expected zoom
    calculated_zoom = viewing_area.zoom_overlay.calculate_zoom_to_100()

    # Both should have the calculated zoom
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == pytest.approx(calculated_zoom)


def test_zoom_to_100_clamps_to_maximum(qapp, portrait_image):
    """Test that zoom to 100% respects 10.0x maximum limit."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set image
    viewing_area.set_images([portrait_image])

    # Calculate zoom (should be clamped if > 10.0)
    calculated_zoom = viewing_area.zoom_overlay.calculate_zoom_to_100()

    # Should never exceed 10.0
    assert calculated_zoom <= 10.0


def test_zoom_buttons_handle_empty_widgets(qapp, tmp_path):
    """Test that zoom buttons do nothing when no widgets are present."""
    session = Session(directory=tmp_path, images=[])
    viewing_area = ViewingArea(session)

    # No images set
    assert len(viewing_area.image_widgets) == 0

    # Clicking buttons should not crash
    viewing_area.zoom_overlay.btn_zoom_fit.click()
    viewing_area.zoom_overlay.btn_zoom_100.click()

    # calculate_zoom_to_100 should return None
    assert viewing_area.zoom_overlay.calculate_zoom_to_100() is None


def test_overlay_position_updates_on_resize(qapp, portrait_image):
    """Test that overlay position updates when ViewingArea is resized."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Show widget and set initial size
    viewing_area.show()
    viewing_area.resize(800, 600)

    # Set image to show overlay
    viewing_area.set_images([portrait_image])
    qapp.processEvents()

    # Check initial position
    expected_x_1 = 800 - viewing_area.zoom_overlay.width() - 10
    expected_y_1 = 600 - viewing_area.zoom_overlay.height() - 10
    assert viewing_area.zoom_overlay.x() == expected_x_1
    assert viewing_area.zoom_overlay.y() == expected_y_1

    # Resize viewing area
    viewing_area.resize(1024, 768)
    qapp.processEvents()

    # Position should update
    expected_x_2 = 1024 - viewing_area.zoom_overlay.width() - 10
    expected_y_2 = 768 - viewing_area.zoom_overlay.height() - 10
    assert viewing_area.zoom_overlay.x() == expected_x_2
    assert viewing_area.zoom_overlay.y() == expected_y_2
