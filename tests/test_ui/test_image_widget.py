"""Tests for ImageWidget and StatusOverlay classes."""

from unittest.mock import Mock

import pytest
from PySide6.QtCore import QPoint, Qt

from winnow.core.session import PhotoStatus, Session
from winnow.ui.image_widget import ImageWidget, StatusOverlay

# ImageWidget Initialization Tests


def test_image_widget_initialization(qapp, portrait_image):
    """Test that ImageWidget initializes correctly."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=False)

    # Check basic properties
    assert widget.path == portrait_image
    assert widget.session == session
    assert widget.synchronized is False
    assert widget.zoom_level == 1.0
    assert widget.pan_offset == QPoint(0, 0)
    assert widget.last_mouse_pos is None


def test_image_widget_loads_pixmap(qapp, portrait_image):
    """Test that ImageWidget loads the image pixmap."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Check pixmap was loaded
    assert widget.original_pixmap is not None
    assert not widget.original_pixmap.isNull()


def test_image_widget_creates_overlay(qapp, portrait_image):
    """Test that ImageWidget creates StatusOverlay at correct position."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Check overlay exists and is positioned
    assert widget.overlay is not None
    assert widget.overlay.pos() == QPoint(10, 10)
    assert widget.overlay.path == portrait_image


def test_image_widget_synchronized_flag(qapp, portrait_image):
    """Test that synchronized flag is stored correctly."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])

    widget_sync = ImageWidget(portrait_image, session, synchronized=True)
    assert widget_sync.synchronized is True

    widget_nosync = ImageWidget(portrait_image, session, synchronized=False)
    assert widget_nosync.synchronized is False


# Zoom Functionality Tests


def test_zoom_wheel_event_zoom_in(qapp, portrait_image):
    """Test that mouse wheel scroll up increases zoom level to next stop."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Initial zoom is 1.0 (100%)
    assert widget.zoom_level == 1.0

    # Simulate wheel scroll up (positive delta)
    # Mock position to be at center of widget
    event = Mock()
    event.angleDelta.return_value = Mock(y=Mock(return_value=120))
    event.position.return_value = Mock(
        x=Mock(return_value=widget.width() / 2), y=Mock(return_value=widget.height() / 2)
    )
    widget.wheelEvent(event)

    # Zoom should jump to next stop: 150% (1.5)
    assert widget.zoom_level == pytest.approx(1.5, rel=0.01)


def test_zoom_wheel_event_zoom_out(qapp, portrait_image):
    """Test that mouse wheel scroll down decreases zoom level to previous stop."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Initial zoom is 1.0 (100%)
    assert widget.zoom_level == 1.0

    # Simulate wheel scroll down (negative delta)
    # Mock position to be at center of widget
    event = Mock()
    event.angleDelta.return_value = Mock(y=Mock(return_value=-120))
    event.position.return_value = Mock(
        x=Mock(return_value=widget.width() / 2), y=Mock(return_value=widget.height() / 2)
    )
    widget.wheelEvent(event)

    # Zoom should jump to previous stop: 75% (0.75)
    assert widget.zoom_level == pytest.approx(0.75, rel=0.01)


def test_zoom_clamps_at_minimum(qapp, portrait_image):
    """Test that zoom level clamps at 0.1x minimum."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Set zoom to near minimum
    widget.set_zoom(0.11, emit_signal=False)

    # Try to zoom out below minimum
    # Mock position to be at center of widget
    event = Mock()
    event.angleDelta.return_value = Mock(y=Mock(return_value=-120))
    event.position.return_value = Mock(
        x=Mock(return_value=widget.width() / 2), y=Mock(return_value=widget.height() / 2)
    )
    widget.wheelEvent(event)

    # Should clamp at 0.1
    assert widget.zoom_level == pytest.approx(0.1, rel=0.01)


def test_zoom_clamps_at_maximum(qapp, portrait_image):
    """Test that zoom level clamps at 10.0x maximum."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Set zoom to near maximum
    widget.set_zoom(9.5, emit_signal=False)

    # Try to zoom in above maximum
    # Mock position to be at center of widget
    event = Mock()
    event.angleDelta.return_value = Mock(y=Mock(return_value=120))
    event.position.return_value = Mock(
        x=Mock(return_value=widget.width() / 2), y=Mock(return_value=widget.height() / 2)
    )
    widget.wheelEvent(event)

    # Should clamp at 4.0 (400% max zoom)
    assert widget.zoom_level == pytest.approx(4.0, rel=0.01)


def test_set_zoom_updates_level(qapp, portrait_image):
    """Test that set_zoom() updates the zoom level."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    widget.set_zoom(2.5, emit_signal=False)
    assert widget.zoom_level == 2.5

    widget.set_zoom(0.5, emit_signal=False)
    assert widget.zoom_level == 0.5


# Pan Functionality Tests


def test_pan_mouse_press_captures_position(qapp, portrait_image):
    """Test that mouse press captures the starting position."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Simulate mouse press
    event = Mock()
    event.button.return_value = Qt.MouseButton.LeftButton
    event.pos.return_value = QPoint(100, 150)
    event.modifiers.return_value = Qt.KeyboardModifier.NoModifier

    widget.mousePressEvent(event)

    assert widget.last_mouse_pos == QPoint(100, 150)


def test_pan_mouse_move_updates_offset(qapp, portrait_image):
    """Test that mouse move updates pan offset."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=False)

    # Start pan at (100, 100)
    widget.last_mouse_pos = QPoint(100, 100)

    # Initial offset is (0, 0)
    assert widget.pan_offset == QPoint(0, 0)

    # Simulate mouse move to (120, 130) - delta of (20, 30)
    event = Mock()
    event.pos.return_value = QPoint(120, 130)

    widget.mouseMoveEvent(event)

    # Pan offset should be (0, 0) + (20, 30) = (20, 30)
    assert widget.pan_offset.x() == 20
    assert widget.pan_offset.y() == 30
    assert widget.last_mouse_pos == QPoint(120, 130)


def test_pan_mouse_release_clears_tracking(qapp, portrait_image):
    """Test that mouse release clears position tracking."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Set up tracking
    widget.last_mouse_pos = QPoint(100, 100)

    # Simulate mouse release
    event = Mock()
    event.button.return_value = Qt.MouseButton.LeftButton

    widget.mouseReleaseEvent(event)

    assert widget.last_mouse_pos is None


def test_pan_only_works_with_left_button(qapp, portrait_image):
    """Test that pan only activates with left mouse button."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Try to start pan with right button
    event = Mock()
    event.button.return_value = Qt.MouseButton.RightButton
    event.pos.return_value = QPoint(100, 100)

    widget.mousePressEvent(event)

    # Should not capture position
    assert widget.last_mouse_pos is None


def test_set_pan_updates_offset(qapp, portrait_image):
    """Test that set_pan() updates the pan offset."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    widget.set_pan(50, 75, emit_signal=False)
    assert widget.pan_offset == QPoint(50, 75)

    widget.set_pan(-20, 100, emit_signal=False)
    assert widget.pan_offset == QPoint(-20, 100)


# Synchronization Signal Tests


def test_zoom_signal_emitted_when_synchronized(qapp, portrait_image):
    """Test that zoom_changed signal is emitted when synchronized=True."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=True)

    # Connect signal spy
    signal_received = []
    widget.zoom_changed.connect(lambda level: signal_received.append(level))

    # Change zoom
    widget.set_zoom(2.0, emit_signal=True)

    # Signal should be emitted
    assert len(signal_received) == 1
    assert signal_received[0] == 2.0


def test_zoom_signal_not_emitted_when_not_synchronized(qapp, portrait_image):
    """Test that zoom_changed signal is NOT emitted when synchronized=False."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=False)

    # Connect signal spy
    signal_received = []
    widget.zoom_changed.connect(lambda level: signal_received.append(level))

    # Change zoom
    widget.set_zoom(2.0, emit_signal=True)

    # Signal should NOT be emitted
    assert len(signal_received) == 0


def test_zoom_signal_not_emitted_when_emit_false(qapp, portrait_image):
    """Test that zoom_changed signal respects emit_signal parameter."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=True)

    # Connect signal spy
    signal_received = []
    widget.zoom_changed.connect(lambda level: signal_received.append(level))

    # Change zoom with emit_signal=False
    widget.set_zoom(2.0, emit_signal=False)

    # Signal should NOT be emitted
    assert len(signal_received) == 0


def test_pan_signal_emitted_when_synchronized(qapp, portrait_image):
    """Test that pan_changed signal is emitted when synchronized=True."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=True)

    # Connect signal spy
    signal_received = []
    widget.pan_changed.connect(lambda x, y: signal_received.append((x, y)))

    # Change pan
    widget.set_pan(50, 100, emit_signal=True)

    # Signal should be emitted
    assert len(signal_received) == 1
    assert signal_received[0] == (50, 100)


def test_pan_signal_not_emitted_when_not_synchronized(qapp, portrait_image):
    """Test that pan_changed signal is NOT emitted when synchronized=False."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=False)

    # Connect signal spy
    signal_received = []
    widget.pan_changed.connect(lambda x, y: signal_received.append((x, y)))

    # Change pan
    widget.set_pan(50, 100, emit_signal=True)

    # Signal should NOT be emitted
    assert len(signal_received) == 0


def test_pan_signal_not_emitted_when_emit_false(qapp, portrait_image):
    """Test that pan_changed signal respects emit_signal parameter."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session, synchronized=True)

    # Connect signal spy
    signal_received = []
    widget.pan_changed.connect(lambda x, y: signal_received.append((x, y)))

    # Change pan with emit_signal=False
    widget.set_pan(50, 100, emit_signal=False)

    # Signal should NOT be emitted
    assert len(signal_received) == 0


# StatusOverlay Tests


def test_status_overlay_initialization(qapp, portrait_image):
    """Test that StatusOverlay initializes correctly."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    assert overlay.path == portrait_image
    assert overlay.session == session


def test_status_overlay_has_three_buttons(qapp, portrait_image):
    """Test that StatusOverlay has K, D, and X buttons."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    assert overlay.btn_keeper is not None
    assert overlay.btn_keeper.text() == "K"

    assert overlay.btn_delete is not None
    assert overlay.btn_delete.text() == "D"

    assert overlay.btn_clear is not None
    assert overlay.btn_clear.text() == "X"


def test_status_overlay_mark_keeper(qapp, portrait_image):
    """Test that clicking K button marks photo as keeper."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Initial status is unmarked
    assert session.get_status(portrait_image) == PhotoStatus.UNMARKED

    # Click keeper button
    overlay.mark_keeper()

    # Status should change to keeper
    assert session.get_status(portrait_image) == PhotoStatus.KEEPER


def test_status_overlay_mark_delete(qapp, portrait_image):
    """Test that clicking D button marks photo for deletion."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Initial status is unmarked
    assert session.get_status(portrait_image) == PhotoStatus.UNMARKED

    # Click delete button
    overlay.mark_delete()

    # Status should change to delete
    assert session.get_status(portrait_image) == PhotoStatus.DELETE


def test_status_overlay_clear_status(qapp, portrait_image):
    """Test that clicking X button clears status."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Mark as keeper first
    session.set_status(portrait_image, PhotoStatus.KEEPER)
    assert session.get_status(portrait_image) == PhotoStatus.KEEPER

    # Click clear button
    overlay.clear_status()

    # Status should return to unmarked
    assert session.get_status(portrait_image) == PhotoStatus.UNMARKED


def test_status_overlay_emits_signal_on_change(qapp, portrait_image):
    """Test that status_changed signal is emitted on status change."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Connect signal spy
    signal_count = [0]
    overlay.status_changed.connect(lambda: signal_count.__setitem__(0, signal_count[0] + 1))

    # Change status multiple times
    overlay.mark_keeper()
    assert signal_count[0] == 1

    overlay.mark_delete()
    assert signal_count[0] == 2

    overlay.clear_status()
    assert signal_count[0] == 3


def test_status_overlay_appearance_keeper(qapp, portrait_image):
    """Test that keeper status highlights K button with green."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Mark as keeper
    session.set_status(portrait_image, PhotoStatus.KEEPER)
    overlay.update_appearance()

    # Check keeper button has green background
    assert "#4CAF50" in overlay.btn_keeper.styleSheet()
    assert "color: white" in overlay.btn_keeper.styleSheet()


def test_status_overlay_appearance_delete(qapp, portrait_image):
    """Test that delete status highlights D button with red."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Mark as delete
    session.set_status(portrait_image, PhotoStatus.DELETE)
    overlay.update_appearance()

    # Check delete button has red background
    assert "#F44336" in overlay.btn_delete.styleSheet()
    assert "color: white" in overlay.btn_delete.styleSheet()


def test_status_overlay_appearance_unmarked(qapp, portrait_image):
    """Test that unmarked status has no button highlighting."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Ensure unmarked
    session.set_status(portrait_image, PhotoStatus.UNMARKED)
    overlay.update_appearance()

    # Check buttons have default white background styling
    assert "background-color: white" in overlay.btn_keeper.styleSheet()
    assert "background-color: white" in overlay.btn_delete.styleSheet()
    assert "background-color: white" in overlay.btn_clear.styleSheet()


def test_status_overlay_appearance_updates_on_change(qapp, portrait_image):
    """Test that appearance updates when status changes."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    overlay = StatusOverlay(portrait_image, session)

    # Start unmarked - should have default white background
    assert "background-color: white" in overlay.btn_keeper.styleSheet()
    assert "background-color: white" in overlay.btn_delete.styleSheet()

    # Change to keeper - keeper highlighted green, others white
    session.set_status(portrait_image, PhotoStatus.KEEPER)
    overlay.update_appearance()
    assert "#4CAF50" in overlay.btn_keeper.styleSheet()
    assert "background-color: white" in overlay.btn_delete.styleSheet()
    assert "#4CAF50" not in overlay.btn_delete.styleSheet()

    # Change to delete - delete highlighted red, others white
    session.set_status(portrait_image, PhotoStatus.DELETE)
    overlay.update_appearance()
    assert "background-color: white" in overlay.btn_keeper.styleSheet()
    assert "#F44336" in overlay.btn_delete.styleSheet()
    assert "#F44336" not in overlay.btn_keeper.styleSheet()

    # Clear status - all buttons back to white
    session.set_status(portrait_image, PhotoStatus.UNMARKED)
    overlay.update_appearance()
    assert "background-color: white" in overlay.btn_keeper.styleSheet()
    assert "background-color: white" in overlay.btn_delete.styleSheet()
    assert "#4CAF50" not in overlay.btn_keeper.styleSheet()
    assert "#F44336" not in overlay.btn_delete.styleSheet()


# Integration Tests


def test_image_widget_overlay_integration(qapp, portrait_image):
    """Test that ImageWidget and StatusOverlay work together."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Mark via overlay
    widget.overlay.mark_keeper()

    # Check session was updated
    assert session.get_status(portrait_image) == PhotoStatus.KEEPER

    # Check overlay appearance updated
    assert "#4CAF50" in widget.overlay.btn_keeper.styleSheet()


def test_image_widget_with_different_images(qapp, portrait_image, landscape_image):
    """Test that multiple ImageWidgets can coexist with different images."""
    session = Session(directory=portrait_image.parent, images=[portrait_image, landscape_image])

    widget1 = ImageWidget(portrait_image, session)
    widget2 = ImageWidget(landscape_image, session)

    # Mark one as keeper
    widget1.overlay.mark_keeper()

    # Check only one is marked
    assert session.get_status(portrait_image) == PhotoStatus.KEEPER
    assert session.get_status(landscape_image) == PhotoStatus.UNMARKED

    # Check appearances are independent
    assert "#4CAF50" in widget1.overlay.btn_keeper.styleSheet()
    assert "background-color: white" in widget2.overlay.btn_keeper.styleSheet()
    assert "#4CAF50" not in widget2.overlay.btn_keeper.styleSheet()


def test_image_widget_resize_updates_display(qapp, portrait_image):
    """Test that resize event triggers display update."""
    session = Session(directory=portrait_image.parent, images=[portrait_image])
    widget = ImageWidget(portrait_image, session)

    # Resize widget
    widget.resize(800, 600)

    # Display should update (pixmap may change size due to scaling)
    # We can't directly test that update_display was called, but we can
    # verify the widget accepted the resize
    assert widget.width() == 800
    assert widget.height() == 600
