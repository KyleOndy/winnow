"""Pytest configuration for winnow tests."""

import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    """Create QApplication instance for Qt tests.

    This fixture is session-scoped to ensure a single QApplication
    instance is created for all tests. QPixmap and other Qt GUI
    classes require an active QApplication instance.
    """
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    # QApplication cleanup happens automatically
