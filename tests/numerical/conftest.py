# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: conftest.py
# ==============================================================================
import os
from pathlib import Path

import pytest

ON_CI = bool(os.environ.get("CI"))
TRANSLATED_CHAPTERS = (3, 2, 4, 5, 6, 7)          # the chapters whose Portuguese is complete (the keys of the window's bar), in the order of the story
HERE = Path(__file__).resolve().parent

def pytest_collection_modifyitems(config, items):
    """Tests of this wing that open the window use `qt_app`: mark them `gui` and skip them on CI (no display). pytest
    hands this hook the items of the whole session; the tests of the other wings keep their own rules."""
    for item in items:
        if HERE not in Path(item.path).resolve().parents:
            continue
        item.add_marker(pytest.mark.numerical_wing)
        if "qt_app" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.gui)
        if ON_CI and item.get_closest_marker("gui"):
            item.add_marker(pytest.mark.skip(reason="no display on CI"))

@pytest.fixture(scope="session", autouse=True)
def matplotlib_settings():
    """The figures as the window and the bridge draw them: in matplotlib's own settings, whatever matplotlibrc this
    machine keeps (explorers.lab.matplotlib_defaults)."""
    from numerical_fundamentals.explorers.lab import matplotlib_defaults
    matplotlib_defaults()

@pytest.fixture(scope="package")
def qt_app():
    """The QApplication of this wing's tests, with the wing's style. There is one QApplication per process: the style
    found before is given back at the end, so that the tests of the other wings see the application as they left it."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QFont, QPalette
    from PySide6.QtWidgets import QApplication
    from fundamentals_ui.base_style import apply_base_style
    app = QApplication.instance() or QApplication([])
    before = (app.style().name(), QPalette(app.palette()), QFont(app.font()), app.styleSheet())
    apply_base_style(app)
    yield app
    name, palette, font, sheet = before
    app.setStyle(name)
    app.setPalette(palette)
    app.setFont(font)
    app.setStyleSheet(sheet)
    assert app.styleSheet() == sheet and app.font() == font, "the wing's style was not given back"

def discard(window) -> None:
    """Close a window and destroy it at once. A closed window stays alive (its own signals hold it), and every window
    made after it styles it again: left alone, each test of the window would be slower than the one before."""
    from PySide6.QtCore import QCoreApplication, QEvent
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)

@pytest.fixture(autouse=True)
def english():
    """The language is a global of the package: every test starts, and ends, in English."""
    from numerical_fundamentals import i18n
    i18n.set_language("en")
    yield
    i18n.set_language("en")
