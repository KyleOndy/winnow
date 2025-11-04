"""Debug script to understand pan offset coordinate system."""

import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QSize
from PySide6.QtWidgets import QApplication

from winnow.core.session import Session
from winnow.ui.image_widget import ImageWidget

def main():
    """Test pan offset behavior with different viewport sizes."""
    app = QApplication(sys.argv)

    # Use test images
    test_dir = Path("tests/test_data")
    test_image = test_dir / "test_image_1.jpg"

    if not test_image.exists():
        print(f"Test image not found: {test_image}")
        return

    session = Session()

    print("\n=== Testing Pan Offset Coordinate System ===\n")

    # Test 1: Same zoom, different viewport sizes
    print("Test 1: Zoom=2.0, Pan=(200, 100), Different viewports")
    print("-" * 60)

    # Create widget with 600×400 viewport
    widget1 = ImageWidget(test_image, session, synchronized=False, fixed_size=QSize(600, 400))
    widget1.set_zoom(2.0, emit_signal=False)
    widget1.set_pan(200, 100, emit_signal=False)
    widget1.update_display()

    print(f"Widget 1 (600×400):")
    print(f"  Original pixmap size: {widget1.original_pixmap.size()}")
    print(f"  Zoom level: {widget1.zoom_level}")
    if widget1.scaled_pixmap_cache:
        print(f"  Scaled pixmap size: {widget1.scaled_pixmap_cache.size()}")
    print(f"  Pan offset: {widget1.pan_offset}")

    # Create widget with 400×400 viewport
    widget2 = ImageWidget(test_image, session, synchronized=False, fixed_size=QSize(400, 400))
    widget2.set_zoom(2.0, emit_signal=False)
    widget2.set_pan(200, 100, emit_signal=False)
    widget2.update_display()

    print(f"\nWidget 2 (400×400):")
    print(f"  Original pixmap size: {widget2.original_pixmap.size()}")
    print(f"  Zoom level: {widget2.zoom_level}")
    if widget2.scaled_pixmap_cache:
        print(f"  Scaled pixmap size: {widget2.scaled_pixmap_cache.size()}")
    print(f"  Pan offset: {widget2.pan_offset}")

    print("\n" + "=" * 60)
    print("Analysis:")
    if widget1.scaled_pixmap_cache and widget2.scaled_pixmap_cache:
        if widget1.scaled_pixmap_cache.size() == widget2.scaled_pixmap_cache.size():
            print("✓ Scaled image size is SAME for both viewports")
            print("  → Pan offset is in absolute scaled image coordinates")
            print("  → Pan offset should NOT scale with cell size changes")
        else:
            print("✗ Scaled image size is DIFFERENT for different viewports")
            print("  → Pan offset might be viewport-relative")

    app.quit()

if __name__ == "__main__":
    main()
