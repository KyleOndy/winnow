"""Session state management module.

This module provides the core state management for photo culling sessions,
including photo status tracking and session state.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QPixmap

from winnow.core.image_cache import ImageCache


class PhotoStatus(Enum):
    """Enumeration of possible photo states during culling.

    Each photo can be in one of three states:
    - UNMARKED: Photo has not been evaluated yet (default state)
    - KEEPER: Photo has been marked as a keeper to retain
    - DELETE: Photo has been marked for deletion
    """

    UNMARKED = "unmarked"
    KEEPER = "keeper"
    DELETE = "delete"


@dataclass
class Session:
    """All session state - nothing persists between runs.

    This is the central state management for the photo culling application.
    It tracks all photos in the directory, their status (keeper/delete/unmarked),
    selection state, filter settings, and cached thumbnails.
    """

    directory: Path
    images: list[Path]

    # Photo status tracking
    keepers: set[Path] = field(default_factory=set)
    deletes: set[Path] = field(default_factory=set)

    # UI state
    selected: list[Path] = field(default_factory=list)

    # Filter state
    show_unmarked: bool = True
    show_keepers: bool = True
    show_deletes: bool = False  # Hide deleted photos by default

    # Thumbnail cache (in-memory only)
    thumbnails: dict[Path, QPixmap] = field(default_factory=dict)

    # Full-resolution image cache
    image_cache: ImageCache | None = None

    # Pyramid drop timers: path -> QTimer (for delayed dropping after status change)
    _pyramid_drop_timers: dict[Path, QTimer] = field(default_factory=dict)

    def get_status(self, path: Path) -> PhotoStatus:
        """Get the status of a photo.

        Args:
            path: Path to the photo file.

        Returns:
            PhotoStatus enum value (DELETE, KEEPER, or UNMARKED).
        """
        if path in self.deletes:
            return PhotoStatus.DELETE
        if path in self.keepers:
            return PhotoStatus.KEEPER
        return PhotoStatus.UNMARKED

    def set_status(self, path: Path, status: PhotoStatus) -> None:
        """Set the status of a photo.

        Removes the photo from other status sets and adds it to the
        appropriate set based on the new status.

        Args:
            path: Path to the photo file.
            status: New status to set (KEEPER, DELETE, or UNMARKED).
        """
        # Remove from other sets
        self.keepers.discard(path)
        self.deletes.discard(path)

        # Add to appropriate set
        if status == PhotoStatus.KEEPER:
            self.keepers.add(path)
        elif status == PhotoStatus.DELETE:
            self.deletes.add(path)

        # Schedule pyramid dropping for keepers and deletes (after delay)
        if status in (PhotoStatus.KEEPER, PhotoStatus.DELETE):
            self._schedule_pyramid_drop(path)

    def filtered_images(self) -> list[Path]:
        """Return images matching current filter settings.

        Filters the images list based on show_unmarked, show_keepers,
        and show_deletes flags, preserving the original order.

        Returns:
            List of Path objects for photos matching filter criteria.
        """
        result = []
        for img in self.images:
            status = self.get_status(img)

            if status == PhotoStatus.DELETE and not self.show_deletes:
                continue
            if status == PhotoStatus.KEEPER and not self.show_keepers:
                continue
            if status == PhotoStatus.UNMARKED and not self.show_unmarked:
                continue

            result.append(img)
        return result

    def count_deletes(self) -> int:
        """Count photos marked for deletion.

        Returns:
            Number of photos in the deletes set.
        """
        return len(self.deletes)

    def delete_marked_files(self) -> list[Path]:
        """Delete all files marked for deletion.

        Attempts to delete each file in the deletes set. If a file cannot
        be deleted (permission error, file not found, etc.), it is skipped
        and added to the failed list. The session state is not modified.

        Returns:
            List of paths that failed to delete (empty if all succeeded).
        """
        failed = []
        for path in self.deletes:
            try:
                path.unlink()
            except OSError:
                failed.append(path)
        return failed

    def get_full_image(self, path: Path) -> QPixmap | None:
        """Get full-resolution image from cache.

        Args:
            path: Path to the image file.

        Returns:
            Cached QPixmap if available, None otherwise.
        """
        if self.image_cache is None:
            return None
        return self.image_cache.get(path)

    def _schedule_pyramid_drop(self, path: Path) -> None:
        """Schedule delayed pyramid drop for a keeper or delete.

        Drops the pyramid after 10 seconds if the image is no longer being viewed.
        This frees memory while allowing users to quickly review marked images.

        Args:
            path: Path to the image whose pyramid should be dropped.
        """
        if self.image_cache is None:
            return

        # Cancel any existing timer for this path
        if path in self._pyramid_drop_timers:
            self._pyramid_drop_timers[path].stop()
            del self._pyramid_drop_timers[path]

        # Create new timer to drop pyramid after delay
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self._drop_pyramid_if_inactive(path))
        timer.start(10000)  # 10 second delay

        self._pyramid_drop_timers[path] = timer

    def _drop_pyramid_if_inactive(self, path: Path) -> None:
        """Drop pyramid for a path if it's not currently being viewed.

        Args:
            path: Path to the image whose pyramid should be dropped.
        """
        if self.image_cache is None:
            return

        # Don't drop if image is currently being viewed
        if path in self.image_cache._active_images:
            return

        # Drop the pyramid to free memory
        self.image_cache.drop_pyramid(path)

        # Clean up timer reference
        if path in self._pyramid_drop_timers:
            del self._pyramid_drop_timers[path]

    def get_zoom_pyramid(self, path: Path) -> dict[float, QPixmap] | None:
        """Get pre-generated zoom pyramid from cache.

        Args:
            path: Path to the image file.

        Returns:
            Dictionary of zoom levels to QPixmaps, or None if not available.
        """
        if self.image_cache is None:
            return None
        return self.image_cache.get_pyramid(path)
