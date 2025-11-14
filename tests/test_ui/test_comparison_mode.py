"""Tests for comparison mode in ViewingArea.

These tests verify that ViewingArea correctly handles multiple selected photos
by creating synchronized ImageWidgets in a grid layout with coordinated zoom/pan.
"""

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget
from winnow.ui.viewing_area import ViewingArea


def test_two_images_creates_two_widgets(qapp, portrait_image, landscape_image):
    """Test that set_images with 2 paths creates 2 ImageWidgets."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Call with two paths
    viewing_area.set_images([portrait_image, landscape_image])

    # Should create 2 widgets
    assert len(viewing_area.image_widgets) == 2
    assert isinstance(viewing_area.image_widgets[0], ImageWidget)
    assert isinstance(viewing_area.image_widgets[1], ImageWidget)
    assert viewing_area.image_widgets[0].path == portrait_image
    assert viewing_area.image_widgets[1].path == landscape_image


def test_three_images_creates_three_widgets(qapp, portrait_image, landscape_image, square_image):
    """Test that set_images with 3 paths creates 3 ImageWidgets."""
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)

    # Call with three paths
    viewing_area.set_images([portrait_image, landscape_image, square_image])

    # Should create 3 widgets
    assert len(viewing_area.image_widgets) == 3
    assert all(isinstance(w, ImageWidget) for w in viewing_area.image_widgets)


def test_four_images_creates_four_widgets(qapp, tmp_path):
    """Test that set_images with 4 paths creates 4 ImageWidgets."""
    # Create 4 test images
    from PIL import Image

    images = []
    for i in range(4):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (100, 100), color="red")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)

    # Call with four paths
    viewing_area.set_images(images)

    # Should create 4 widgets
    assert len(viewing_area.image_widgets) == 4
    assert all(isinstance(w, ImageWidget) for w in viewing_area.image_widgets)


def test_five_images_creates_five_widgets(qapp, tmp_path):
    """Test that set_images with 5 paths creates 5 ImageWidgets."""
    # Create 5 test images
    from PIL import Image

    images = []
    for i in range(5):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (100, 100), color="blue")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)

    # Call with five paths
    viewing_area.set_images(images)

    # Should create 5 widgets
    assert len(viewing_area.image_widgets) == 5
    assert all(isinstance(w, ImageWidget) for w in viewing_area.image_widgets)


def test_widgets_have_synchronized_true(qapp, portrait_image, landscape_image):
    """Test that all widgets in comparison mode have synchronized=True."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image])

    # All widgets should have synchronized=True
    assert all(w.synchronized for w in viewing_area.image_widgets)


def test_widgets_added_to_correct_grid_positions(
    qapp, portrait_image, landscape_image, square_image
):
    """Test that widgets are positioned at correct grid coordinates."""
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)

    # Set 3 images - should be laid out as 1x3 (one row, three columns)
    viewing_area.set_images([portrait_image, landscape_image, square_image])

    # Verify widgets are in layout at correct positions
    layout = viewing_area.layout()

    # First widget at (0, 0)
    widget_at_0_0 = layout.itemAtPosition(0, 0)
    assert widget_at_0_0 is not None
    assert widget_at_0_0.widget() is viewing_area.image_widgets[0]

    # Second widget at (0, 1)
    widget_at_0_1 = layout.itemAtPosition(0, 1)
    assert widget_at_0_1 is not None
    assert widget_at_0_1.widget() is viewing_area.image_widgets[1]

    # Third widget at (0, 2)
    widget_at_0_2 = layout.itemAtPosition(0, 2)
    assert widget_at_0_2 is not None
    assert widget_at_0_2.widget() is viewing_area.image_widgets[2]


def test_each_widget_has_own_path(qapp, portrait_image, landscape_image, square_image):
    """Test that each widget displays a different image."""
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)

    paths = [portrait_image, landscape_image, square_image]
    viewing_area.set_images(paths)

    # Each widget should have the corresponding path
    for i, widget in enumerate(viewing_area.image_widgets):
        assert widget.path == paths[i]


def test_all_widgets_registered_with_controller(qapp, portrait_image, landscape_image):
    """Test that all widgets are registered with the sync controller."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image])

    # Sync controller should have both widgets
    assert len(viewing_area.sync_controller.widgets) == 2
    assert viewing_area.sync_controller.widgets[0] is viewing_area.image_widgets[0]
    assert viewing_area.sync_controller.widgets[1] is viewing_area.image_widgets[1]


def test_zooming_one_widget_zooms_all(qapp, portrait_image, landscape_image):
    """Test that zooming one widget synchronizes zoom to all others."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image])

    widget1, widget2 = viewing_area.image_widgets

    # Both start at 1.0 zoom
    assert widget1.zoom_level == 1.0
    assert widget2.zoom_level == 1.0

    # Zoom widget1 to 2.5
    widget1.set_zoom(2.5, emit_signal=True)

    # Widget2 should be synchronized to 2.5
    assert widget1.zoom_level == 2.5
    assert widget2.zoom_level == 2.5


def test_panning_one_widget_pans_all(qapp, portrait_image, landscape_image):
    """Test that panning one widget synchronizes pan to all others."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image])

    widget1, widget2 = viewing_area.image_widgets

    # Both start at (0, 0) pan
    assert widget1.pan_offset.x() == 0
    assert widget1.pan_offset.y() == 0
    assert widget2.pan_offset.x() == 0
    assert widget2.pan_offset.y() == 0

    # Pan widget1 to (100, 50)
    widget1.set_pan(100, 50, emit_signal=True)

    # Widget2 should be synchronized
    assert widget1.pan_offset.x() == 100
    assert widget1.pan_offset.y() == 50
    assert widget2.pan_offset.x() == 100
    assert widget2.pan_offset.y() == 50


def test_zoom_syncs_across_three_widgets(qapp, portrait_image, landscape_image, square_image):
    """Test that zoom synchronizes across 3 widgets."""
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image, square_image])

    widget1, widget2, widget3 = viewing_area.image_widgets

    # Zoom the middle widget
    widget2.set_zoom(3.0, emit_signal=True)

    # All should be at 3.0
    assert widget1.zoom_level == 3.0
    assert widget2.zoom_level == 3.0
    assert widget3.zoom_level == 3.0


def test_pan_syncs_across_three_widgets(qapp, portrait_image, landscape_image, square_image):
    """Test that pan synchronizes across 3 widgets."""
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image, square_image])

    widget1, widget2, widget3 = viewing_area.image_widgets

    # Pan the first widget
    widget1.set_pan(75, 125, emit_signal=True)

    # All should be at (75, 125)
    assert widget1.pan_offset.x() == 75
    assert widget1.pan_offset.y() == 125
    assert widget2.pan_offset.x() == 75
    assert widget2.pan_offset.y() == 125
    assert widget3.pan_offset.x() == 75
    assert widget3.pan_offset.y() == 125


def test_each_widget_has_status_overlay(qapp, portrait_image, landscape_image):
    """Test that each widget has its own status overlay."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    viewing_area.set_images([portrait_image, landscape_image])

    # Each widget should have an overlay
    for widget in viewing_area.image_widgets:
        assert widget.overlay is not None
        assert hasattr(widget.overlay, "status_changed")


def test_switching_from_single_to_comparison_clears(qapp, portrait_image, landscape_image):
    """Test that switching from single to comparison mode clears old widget."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Start with single image
    viewing_area.set_images([portrait_image])
    assert len(viewing_area.image_widgets) == 1
    first_widget = viewing_area.image_widgets[0]
    assert not first_widget.synchronized

    # Switch to comparison mode
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # New widgets should be different instances
    assert viewing_area.image_widgets[0] is not first_widget
    assert viewing_area.image_widgets[1] is not first_widget

    # New widgets should be synchronized
    assert all(w.synchronized for w in viewing_area.image_widgets)


def test_switching_from_comparison_to_single_clears(qapp, portrait_image, landscape_image):
    """Test that switching from comparison to single mode clears old widgets."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Start with comparison mode
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2
    old_widgets = list(viewing_area.image_widgets)

    # Switch to single image
    viewing_area.set_images([landscape_image])
    assert len(viewing_area.image_widgets) == 1

    # New widget should be a different instance
    assert viewing_area.image_widgets[0] not in old_widgets
    assert not viewing_area.image_widgets[0].synchronized

    # Sync controller should be cleared
    assert len(viewing_area.sync_controller.widgets) == 0


def test_empty_label_hidden_in_comparison_mode(qapp, portrait_image, landscape_image):
    """Test that empty label is hidden when in comparison mode."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)

    # Initially visible
    assert not viewing_area.empty_label.isHidden()

    # Hide when switching to comparison mode
    viewing_area.set_images([portrait_image, landscape_image])
    assert viewing_area.empty_label.isHidden()


def test_four_images_in_2x2_grid(qapp, tmp_path):
    """Test that 4 images are positioned in a 2x2 grid."""
    # Create 4 test images
    from PIL import Image

    images = []
    for i in range(4):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (100, 100), color="green")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)

    viewing_area.set_images(images)

    layout = viewing_area.layout()

    # Verify 2x2 grid positions
    # (0, 0), (0, 1), (1, 0), (1, 1)
    assert layout.itemAtPosition(0, 0).widget() is viewing_area.image_widgets[0]
    assert layout.itemAtPosition(0, 1).widget() is viewing_area.image_widgets[1]
    assert layout.itemAtPosition(1, 0).widget() is viewing_area.image_widgets[2]
    assert layout.itemAtPosition(1, 1).widget() is viewing_area.image_widgets[3]


def test_switching_between_different_comparison_counts(qapp, tmp_path):
    """Test switching between different numbers of images in comparison mode."""
    # Create 5 test images
    from PIL import Image

    images = []
    for i in range(5):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (100, 100), color="purple")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)

    # Start with 2 images
    viewing_area.set_images(images[:2])
    assert len(viewing_area.image_widgets) == 2
    assert len(viewing_area.sync_controller.widgets) == 2

    # Switch to 5 images
    viewing_area.set_images(images)
    assert len(viewing_area.image_widgets) == 5
    assert len(viewing_area.sync_controller.widgets) == 5

    # Switch to 3 images
    viewing_area.set_images(images[:3])
    assert len(viewing_area.image_widgets) == 3
    assert len(viewing_area.sync_controller.widgets) == 3


# Zoom/Pan State Preservation Tests


def test_zoom_pan_preserved_4_to_5_photos(qapp, tmp_path):
    """Test zoom/pan state preserved when adding 5th photo to 4-photo comparison.

    This is the exact scenario mentioned in the task: when selection changes
    during comparison mode (e.g., 4 photos → 5 photos), new ImageWidgets should
    inherit current zoom_level and pan_offset from existing widgets.

    When the grid layout changes (4 images = 2x2, 5 images = 2x3), the
    cell size changes, so pan offset is scaled proportionally to maintain the
    same visual content in view.
    """
    from PIL import Image

    # Create 5 test images
    images = []
    for i in range(5):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (800, 600), color="blue")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)  # Set known size for predictable cell sizes

    # Start with 4 images in 2x2 grid
    viewing_area.set_images(images[:4])
    assert len(viewing_area.image_widgets) == 4

    # Set custom zoom and pan on all widgets
    custom_zoom = 2.5
    custom_pan_x = 150
    custom_pan_y = 100

    for widget in viewing_area.image_widgets:
        widget.set_zoom(custom_zoom, emit_signal=False)
        widget.set_pan(custom_pan_x, custom_pan_y, emit_signal=False)

    # Add 5th image - cell size will change from 600x400 to 400x400
    viewing_area.set_images(images)
    assert len(viewing_area.image_widgets) == 5

    # Pan offset should remain unchanged (original-image coordinates)
    # All 5 widgets should have preserved zoom and pan
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == custom_zoom
        assert widget.pan_offset.x() == custom_pan_x
        assert widget.pan_offset.y() == custom_pan_y


def test_zoom_pan_preserved_2_to_3_photos(qapp, portrait_image, landscape_image, square_image):
    """Test zoom/pan state preserved when transitioning 2→3 photos.

    Pan offset is in original-image coordinates, so it remains constant.
    """
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with 2 images (1x2 layout)
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Set custom zoom and pan
    custom_zoom = 1.5
    custom_pan_x = 75
    custom_pan_y = 125

    for widget in viewing_area.image_widgets:
        widget.set_zoom(custom_zoom, emit_signal=False)
        widget.set_pan(custom_pan_x, custom_pan_y, emit_signal=False)

    # Add 3rd image (1x3 layout)
    viewing_area.set_images([portrait_image, landscape_image, square_image])
    assert len(viewing_area.image_widgets) == 3

    # Pan offset should remain unchanged (original-image coordinates)
    # All 3 widgets should preserve zoom and pan
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == custom_zoom
        assert widget.pan_offset.x() == custom_pan_x
        assert widget.pan_offset.y() == custom_pan_y


def test_zoom_pan_preserved_3_to_2_photos(qapp, portrait_image, landscape_image, square_image):
    """Test zoom/pan state preserved when removing photo from comparison.

    Pan offset is in original-image coordinates, so it remains constant.
    """
    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with 3 images (1x3 layout)
    viewing_area.set_images([portrait_image, landscape_image, square_image])
    assert len(viewing_area.image_widgets) == 3

    # Set custom zoom and pan
    custom_zoom = 3.0
    custom_pan_x = 200
    custom_pan_y = 150

    for widget in viewing_area.image_widgets:
        widget.set_zoom(custom_zoom, emit_signal=False)
        widget.set_pan(custom_pan_x, custom_pan_y, emit_signal=False)

    # Remove one image (back to 1x2 layout)
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Pan offset should remain unchanged (original-image coordinates)
    # Both remaining widgets should preserve zoom and pan
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == custom_zoom
        assert widget.pan_offset.x() == custom_pan_x
        assert widget.pan_offset.y() == custom_pan_y


def test_zoom_pan_preserved_single_to_comparison(qapp, portrait_image, landscape_image):
    """Test zoom/pan state preserved when adding second image.

    Pan offset is in original-image coordinates, so it remains constant.
    """
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with single image (uses full viewport)
    viewing_area.set_images([portrait_image])
    assert len(viewing_area.image_widgets) == 1
    widget = viewing_area.image_widgets[0]

    # Set custom zoom and pan on single image
    custom_zoom = 2.0
    custom_pan_x = 50
    custom_pan_y = 75

    widget.set_zoom(custom_zoom, emit_signal=False)
    widget.set_pan(custom_pan_x, custom_pan_y, emit_signal=False)

    # Add second image for comparison (1x2 layout)
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Pan offset should remain unchanged (original-image coordinates)
    # Both widgets should have preserved zoom and pan
    for widget in viewing_area.image_widgets:
        assert widget.zoom_level == custom_zoom
        assert widget.pan_offset.x() == custom_pan_x
        assert widget.pan_offset.y() == custom_pan_y


def test_zoom_pan_preserved_comparison_to_single(qapp, portrait_image, landscape_image):
    """Test zoom/pan state preserved when switching from comparison to single.

    Pan offset is in original-image coordinates, so it remains constant.
    """
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with comparison mode (1x2 layout)
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Set custom zoom and pan
    custom_zoom = 1.75
    custom_pan_x = 125
    custom_pan_y = 100

    for widget in viewing_area.image_widgets:
        widget.set_zoom(custom_zoom, emit_signal=False)
        widget.set_pan(custom_pan_x, custom_pan_y, emit_signal=False)

    # Switch to single image (full viewport)
    viewing_area.set_images([landscape_image])
    assert len(viewing_area.image_widgets) == 1

    # Pan offset should remain unchanged (original-image coordinates)
    # Single widget should preserve zoom and pan
    widget = viewing_area.image_widgets[0]
    assert widget.zoom_level == custom_zoom
    assert widget.pan_offset.x() == custom_pan_x
    assert widget.pan_offset.y() == custom_pan_y


def test_default_zoom_pan_when_no_previous_state(qapp, portrait_image):
    """Test that default zoom/pan used when no previous state exists."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    viewing_area = ViewingArea(session)

    # Set images for first time (no previous state)
    viewing_area.set_images([portrait_image])
    assert len(viewing_area.image_widgets) == 1

    widget = viewing_area.image_widgets[0]

    # Should have default zoom (1.0) and default pan (0, 0)
    assert widget.zoom_level == 1.0
    assert widget.pan_offset.x() == 0
    assert widget.pan_offset.y() == 0


def test_individual_pan_offset_preserved_when_adding_image(
    qapp, portrait_image, landscape_image, square_image
):
    """Test that individual_pan_offset is preserved when adding images to comparison.

    This tests the scenario where a user has used Shift+drag to pan individual
    images differently, then adds another image to the comparison set. Both
    the synchronized pan_offset and the individual_pan_offset should be preserved.
    """
    from PySide6.QtCore import QPoint

    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with 2 images in comparison mode
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Set synchronized pan (simulating normal pan/drag)
    synchronized_pan_x = 100
    synchronized_pan_y = 75
    for widget in viewing_area.image_widgets:
        widget.set_pan(synchronized_pan_x, synchronized_pan_y, emit_signal=False)

    # Set individual pan offset (simulating Shift+drag on first widget)
    individual_pan_x = 50
    individual_pan_y = 30
    viewing_area.image_widgets[0].individual_pan_offset = QPoint(individual_pan_x, individual_pan_y)

    # Add 3rd image to comparison
    viewing_area.set_images([portrait_image, landscape_image, square_image])
    assert len(viewing_area.image_widgets) == 3

    # All widgets should preserve the synchronized pan_offset
    for widget in viewing_area.image_widgets:
        assert widget.pan_offset.x() == synchronized_pan_x
        assert widget.pan_offset.y() == synchronized_pan_y

    # All widgets should preserve the individual_pan_offset
    for widget in viewing_area.image_widgets:
        assert widget.individual_pan_offset.x() == individual_pan_x
        assert widget.individual_pan_offset.y() == individual_pan_y


def test_individual_pan_offset_preserved_when_removing_image(
    qapp, portrait_image, landscape_image, square_image
):
    """Test that individual_pan_offset is preserved when removing images from comparison.

    This ensures that when reducing the comparison set, both pan offsets are maintained.
    """
    from PySide6.QtCore import QPoint

    session = Session(
        directory=portrait_image.parent, images=[portrait_image, landscape_image, square_image]
    )
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with 3 images in comparison mode
    viewing_area.set_images([portrait_image, landscape_image, square_image])
    assert len(viewing_area.image_widgets) == 3

    # Set synchronized pan
    synchronized_pan_x = 150
    synchronized_pan_y = 125
    for widget in viewing_area.image_widgets:
        widget.set_pan(synchronized_pan_x, synchronized_pan_y, emit_signal=False)

    # Set individual pan offset
    individual_pan_x = 75
    individual_pan_y = 50
    viewing_area.image_widgets[0].individual_pan_offset = QPoint(individual_pan_x, individual_pan_y)

    # Remove one image (back to 2 images)
    viewing_area.set_images([portrait_image, landscape_image])
    assert len(viewing_area.image_widgets) == 2

    # Both widgets should preserve the synchronized pan_offset
    for widget in viewing_area.image_widgets:
        assert widget.pan_offset.x() == synchronized_pan_x
        assert widget.pan_offset.y() == synchronized_pan_y

    # Both widgets should preserve the individual_pan_offset
    for widget in viewing_area.image_widgets:
        assert widget.individual_pan_offset.x() == individual_pan_x
        assert widget.individual_pan_offset.y() == individual_pan_y


# Center Point Preservation Tests


def calculate_center_point_in_original_coords(widget: ImageWidget) -> tuple[float, float]:
    """Calculate what point in the original image is at the center of the viewport.

    The center point in original image coordinates is determined by:
    - center_x = original_width / 2 - pan_offset_x
    - center_y = original_height / 2 - pan_offset_y

    This calculation is independent of viewport/cell size, which is why the center
    point is preserved when the grid is resized.

    Args:
        widget: The ImageWidget to analyze.

    Returns:
        Tuple of (center_x, center_y) in original image pixel coordinates.
    """
    original_size = widget.original_pixmap.size()
    center_x = original_size.width() / 2.0 - widget.pan_offset.x()
    center_y = original_size.height() / 2.0 - widget.pan_offset.y()
    return (center_x, center_y)


def test_center_point_preserved_when_adding_fifth_image(qapp, tmp_path):
    """Test that the visual center point is preserved when grid changes from 2x2 to 2x3.

    This explicitly verifies the scenario: when adding a 5th photo to a 4-photo
    comparison, the same point in the original image remains centered even though
    the cell size changes from 600x400 to 400x400.
    """
    from PIL import Image

    # Create 5 test images (800x600 each)
    images = []
    for i in range(5):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (800, 600), color="blue")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)  # Known size: 4 images = 600x400 cells, 5 images = 400x400

    # Start with 4 images in 2x2 grid (each cell is 600x400)
    viewing_area.set_images(images[:4])

    # Zoom in and pan to focus on a specific region
    zoom_level = 2.5
    pan_x = 150  # Pan 150 pixels right in original image coords
    pan_y = 100  # Pan 100 pixels down in original image coords

    for widget in viewing_area.image_widgets:
        widget.set_zoom(zoom_level, emit_signal=False)
        widget.set_pan(pan_x, pan_y, emit_signal=False)

    # Calculate what point is centered before grid resize
    center_before = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

    # The centered point should be:
    # center_x = 800/2 - 150 = 250 (original image pixel x)
    # center_y = 600/2 - 100 = 200 (original image pixel y)
    assert center_before == (250.0, 200.0)

    # Add 5th image - grid changes to 2x3, cells become 400x400
    viewing_area.set_images(images)

    # Calculate what point is centered after grid resize
    center_after = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

    # The centered point should be EXACTLY the same
    assert center_after == center_before
    assert center_after == (250.0, 200.0)

    # Verify this holds for all widgets
    for widget in viewing_area.image_widgets:
        assert calculate_center_point_in_original_coords(widget) == (250.0, 200.0)


def test_center_point_preserved_when_removing_third_image(qapp, tmp_path):
    """Test that center point is preserved when reducing from 3 images to 2.

    Grid changes from 1x3 to 1x2, which changes cell width. The same point
    in the original image should remain centered.
    """
    from PIL import Image

    # Create 3 test images of same size
    images = []
    for i in range(3):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (600, 400), color="blue")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)  # 3 images = 400x800 cells, 2 images = 600x800

    # Start with 3 images in 1x3 layout
    viewing_area.set_images(images)

    # Set zoom and pan
    zoom_level = 1.8
    pan_x = 75
    pan_y = 125

    for widget in viewing_area.image_widgets:
        widget.set_zoom(zoom_level, emit_signal=False)
        widget.set_pan(pan_x, pan_y, emit_signal=False)

    # Calculate center point before resize
    center_before = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

    # Expected: center_x = 600/2 - 75 = 225, center_y = 400/2 - 125 = 75
    assert center_before == (225.0, 75.0)

    # Remove one image (grid changes to 1x2, cell width increases)
    viewing_area.set_images(images[:2])

    # Calculate center point after resize
    center_after = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

    # Center point should be preserved
    assert center_after == center_before
    assert center_after == (225.0, 75.0)

    # Verify both widgets show the same center point
    for widget in viewing_area.image_widgets:
        assert calculate_center_point_in_original_coords(widget) == (225.0, 75.0)


def test_center_point_preserved_single_to_comparison(qapp, tmp_path):
    """Test that center point is preserved when going from single image to comparison.

    Cell size changes from full viewport (1200x800) to half width (600x800).
    """
    from PIL import Image

    # Create 2 test images of same size
    images = []
    for i in range(2):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (1000, 800), color="green")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with single image (full viewport)
    viewing_area.set_images([images[0]])

    # Zoom and pan to specific region
    zoom_level = 3.0
    pan_x = 200
    pan_y = 150

    widget = viewing_area.image_widgets[0]
    widget.set_zoom(zoom_level, emit_signal=False)
    widget.set_pan(pan_x, pan_y, emit_signal=False)

    # Calculate center point
    center_before = calculate_center_point_in_original_coords(widget)

    # Expected: center_x = 1000/2 - 200 = 300, center_y = 800/2 - 150 = 250
    assert center_before == (300.0, 250.0)

    # Add second image (viewport splits in half)
    viewing_area.set_images(images)

    # Verify center point preserved in both widgets
    for widget in viewing_area.image_widgets:
        center_after = calculate_center_point_in_original_coords(widget)
        assert center_after == center_before
        assert center_after == (300.0, 250.0)


def test_center_point_with_different_zoom_levels(qapp, tmp_path):
    """Test center point preservation works correctly at various zoom levels.

    Verifies that the calculation works at different zoom levels, not just one.
    """
    from PIL import Image

    # Create test images
    images = []
    for i in range(5):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (1000, 800), color="green")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Test at different zoom levels
    test_zoom_levels = [1.5, 2.0, 3.0, 4.0]

    for zoom_level in test_zoom_levels:
        # Start with 4 images
        viewing_area.set_images(images[:4])

        # Set zoom and pan
        pan_x = 100
        pan_y = 80

        for widget in viewing_area.image_widgets:
            widget.set_zoom(zoom_level, emit_signal=False)
            widget.set_pan(pan_x, pan_y, emit_signal=False)

        # Calculate center at this zoom level
        center_before = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

        # Expected: center_x = 1000/2 - 100 = 400, center_y = 800/2 - 80 = 320
        assert center_before == (400.0, 320.0)

        # Change to 5 images (different grid)
        viewing_area.set_images(images)

        # Verify center preserved at this zoom level
        for widget in viewing_area.image_widgets:
            center_after = calculate_center_point_in_original_coords(widget)
            assert center_after == center_before
            assert center_after == (400.0, 320.0)


def test_center_point_with_extreme_pan_offsets(qapp, tmp_path):
    """Test center point preservation with large pan offsets.

    Verifies the calculation works correctly even when panned far from center.
    """
    from PIL import Image

    # Create large test images to allow extreme panning
    images = []
    for i in range(4):
        path = tmp_path / f"img{i}.jpg"
        img = Image.new("RGB", (4000, 3000), color="red")
        img.save(path)
        images.append(path)

    session = Session(directory=tmp_path, images=images)
    viewing_area = ViewingArea(session)
    viewing_area.resize(1200, 800)

    # Start with 2 images
    viewing_area.set_images(images[:2])

    # Extreme pan (far right and down in the image)
    zoom_level = 2.0
    pan_x = 800  # Panned far to the right
    pan_y = 600  # Panned far down

    for widget in viewing_area.image_widgets:
        widget.set_zoom(zoom_level, emit_signal=False)
        widget.set_pan(pan_x, pan_y, emit_signal=False)

    # Calculate center
    center_before = calculate_center_point_in_original_coords(viewing_area.image_widgets[0])

    # Expected: center_x = 4000/2 - 800 = 1200, center_y = 3000/2 - 600 = 900
    assert center_before == (1200.0, 900.0)

    # Change to 4 images (different grid layout)
    viewing_area.set_images(images)

    # Verify center preserved with extreme offsets
    for widget in viewing_area.image_widgets:
        center_after = calculate_center_point_in_original_coords(widget)
        assert center_after == center_before
        assert center_after == (1200.0, 900.0)
