# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_lab_code_navigation.py
# ==============================================================================
"""A code curiosity alongside the experiment, with session-only FEA access."""
import pytest

from .conftest import discard
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS

pytestmark = pytest.mark.gui

@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "panel.ini"), QSettings.IniFormat))
    w.show()
    yield w
    discard(w)

@pytest.mark.parametrize("chapter", list(CHAPTERS))
def test_code_opens_alongside_the_same_lab_and_auxiliaries_are_optional(window, qt_app, chapter):
    window.select_chapter(chapter)
    view = window.page_view.labs[CHAPTER_DESIGNS[chapter].overview.lab]
    before, page = view.snapshot(), window.page_view
    qt_app.processEvents()
    assert view.action_buttons["why"].isVisibleTo(window)
    view.action_buttons["why"].click()
    qt_app.processEvents()
    assert window.page_view is page and view.snapshot() == before
    assert not window.code_panel.isHidden()
    assert window.code_panel.source.toPlainText().count("\ndef ") == 0
    assert window.code_panel.reference.text()
    assert window.code_panel.functions.count() >= 1
    assert window.splitter.sizes()[-1] > 0

def test_method_changes_refresh_the_open_code_without_changing_the_lab(window, qt_app):
    window.select_chapter(7)
    view = window.page_view.labs["ode.overview"]
    view.action_buttons["why"].click()
    assert "def euler_step" in window.code_panel.source.toPlainText()
    view.settings["focus"] = "rk4"
    view.refresh()
    qt_app.processEvents()
    assert "def runge_kutta4_step" in window.code_panel.source.toPlainText()
    assert "def march" not in window.code_panel.source.toPlainText()

def test_auxiliary_selection_is_a_real_function_and_does_not_change_state(window):
    window.select_chapter(7)
    view = window.page_view.labs["ode.overview"]
    view.action_buttons["why"].click()
    before = view.snapshot()
    index = window.code_panel.functions.findText("march")
    assert index > 0
    window.code_panel.functions.setCurrentIndex(index)
    assert "def march" in window.code_panel.source.toPlainText()
    assert "def euler_step" not in window.code_panel.source.toPlainText()
    assert view.snapshot() == before

def test_conditioning_measures_are_visible_in_the_figure_without_a_duplicate_strip(window, qt_app):
    from PySide6.QtWidgets import QLabel
    window.select_chapter(3)
    view = window.page_view.labs["linear.overview"]
    view.choose("stage", "assess")
    qt_app.processEvents()
    values = [label for label in view.strip.findChildren(QLabel)
              if label.objectName() == "MetricValue" and label.isVisibleTo(window)]
    assert values == []
    assert len(view.lab.metrics(view.state)) == 3
    assert any("199" in item.get_text() or "3" == item.get_text() for axes in view.plot.figure.axes for item in axes.texts)

def test_fea_is_gated_everywhere_and_toggle_is_only_for_this_session(window, qt_app):
    for chapter in CHAPTERS:
        window.select_chapter(chapter)
        assert window.topic_list.isHidden()
        window.show_page("fea")
        assert window.page_key.endswith(".overview")
    window.fea_action.setChecked(True)
    qt_app.processEvents()
    window.topic_list.select("fea")
    assert window.page_key.endswith(".fea")
    window.fea_action.setChecked(False)
    assert window.page_key.endswith(".overview") and window.topic_list.isHidden()
    assert window.settings.value("fea_enabled") is None
    assert all(not design.fundamentals for design in CHAPTER_DESIGNS.values())

def test_language_change_keeps_open_code_and_experiment_and_removed_pages_stay_inaccessible(window, qt_app):
    window.select_chapter(7)
    view = window.page_view.labs["ode.overview"]
    view.action_buttons["why"].click()
    before = view.snapshot()
    window.change_language("pt_BR")
    qt_app.processEvents()
    assert not window.code_panel.isHidden()
    assert window.page_view.labs["ode.overview"].snapshot() == before
    assert "Aprofundar no Humes" in window.code_panel.reference.text()
    page = window.page_view
    window.show_page("euler")
    assert window.page_view is page
