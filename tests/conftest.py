# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: conftest.py
# ==============================================================================
import os

import pytest

ON_CI = bool(os.environ.get("CI"))
TRANSLATED_CHAPTERS = (3, 2, 4, 5, 6, 7)          # the chapters whose Portuguese is complete (the keys of the window's bar), in the order of the story

def pytest_collection_modifyitems(config, items):
    """Tests that open the window use the `qt_app` fixture: mark them `gui` and skip them on CI (no display)."""
    for item in items:
        if "qt_app" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.gui)
        if ON_CI and item.get_closest_marker("gui"):
            item.add_marker(pytest.mark.skip(reason="no display on CI"))

@pytest.fixture(autouse=True)
def english():
    """The language is a global of the package: every test starts, and ends, in English."""
    from numerical_fundamentals import i18n
    i18n.set_language("en")
    yield
    i18n.set_language("en")
