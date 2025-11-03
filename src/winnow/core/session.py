"""Session state management module.

This module provides the core state management for photo culling sessions,
including photo status tracking and session state.
"""

from enum import Enum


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
