"""Session state management module.

This module provides the core state management for photo culling sessions,
including photo status tracking and session state.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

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
