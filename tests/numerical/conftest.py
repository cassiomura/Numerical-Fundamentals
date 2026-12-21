# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: conftest.py
# ==============================================================================
from pathlib import Path

import pytest

TRANSLATED_CHAPTERS = (3, 2, 4, 5, 6, 7)          # the chapters whose Portuguese is complete (the keys of the chapter bar), in the order of the story
HERE = Path(__file__).resolve().parent

def pytest_collection_modifyitems(config, items):
    """Tests of this wing are marked `numerical_wing`; pytest hands this hook the items of the whole session."""
    for item in items:
        if HERE in Path(item.path).resolve().parents:
            item.add_marker(pytest.mark.numerical_wing)

@pytest.fixture(scope="session", autouse=True)
def matplotlib_settings():
    """The figures as the bridge draws them: in matplotlib's own settings, whatever matplotlibrc this
    machine keeps (explorers.lab.matplotlib_defaults)."""
    from numerical_fundamentals.explorers.lab import matplotlib_defaults
    matplotlib_defaults()

@pytest.fixture(autouse=True)
def english():
    """The language is a global of the package: every test starts, and ends, in English."""
    from numerical_fundamentals import i18n
    i18n.set_language("en")
    yield
    i18n.set_language("en")
