# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_gui.py
# ==============================================================================
"""Window checks for the laboratory/code model.

Former theory-page/card/inspector routes were deliberately replaced after the user
review; their numerical laboratories retain separate non-GUI tests. Here we exercise
the remaining public routes, language/state preservation and widget lifecycle.
"""
import pytest

pytest.importorskip("PySide6")

from .conftest import discard
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS

pytestmark = pytest.mark.gui

def test_every_icon_renders(qt_app):
    names = sorted(path.stem for path in style.ICON_DIR.glob("*.svg"))
    assert names == ["book", "idea", "reset"]                       # the code panel, the note's lamp, Restore: no icon unused
    for name in names:
        assert not style.icon(name, style.THEME.text).isNull()
    assert not style.window_icon().isNull()


def test_the_code_is_coloured_as_in_vs_code(qt_app):
    from PySide6.QtGui import QColor
    from numerical_fundamentals.gui.code_notes import TOPIC_CODE
    from numerical_fundamentals.gui.widgets import CodePanel
    panel = CodePanel()
    panel.show_code(TOPIC_CODE["newton"], "Newton", style.CODE_COLORS["line"])
    first = panel.source.document().firstBlock()                           # def <function>(...): def, the name, its parameters
    colors = {first.text()[f.start:f.start + f.length]: f.format.foreground().color() for f in first.layout().formats()}
    name = first.text().split("(")[0].removeprefix("def ")
    assert colors["def"] == QColor(style.CODE_COLORS["keyword"]) and colors[name] == QColor(style.CODE_COLORS["function"])


@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w.select_chapter(next(iter(CHAPTERS)))       # past the cover the window opens on (tests/test_cover.py)
    w.show()
    yield w
    discard(w)


def test_the_window_draws_with_matplotlibs_own_settings(qt_app, tmp_path):
    """The figures are laid out for matplotlib's own settings (DejaVu Sans, its sizes, its hinting): the window sets
    them back, whatever matplotlibrc the reader keeps."""
    import matplotlib
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    foreign = {"font.family": ["serif"], "font.size": 14.0, "text.hinting": "no_hinting", "figure.dpi": 200.0}
    with matplotlib.rc_context(foreign):
        w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
        assert {key: matplotlib.rcParams[key] for key in foreign} == {key: matplotlib.rcParamsDefault[key] for key in foreign}
    discard(w)


def test_the_first_chapter_opens_on_its_overview(window):
    from numerical_fundamentals.gui.page_views import OverviewView
    assert window.chapter == 3                                                       # Linear systems, chapter 1 of the story
    assert isinstance(window.page_view, OverviewView) and "linear.overview" in window.page_view.labs
    assert list(window.chapter_actions) == [3, 2, 4, 5, 6, 7]
    assert window.chapter_actions[3].text().startswith("1  Linear systems")


def test_every_chapter_is_redesigned(window):
    assert set(CHAPTER_DESIGNS) == set(CHAPTERS)


def test_the_language_box_is_in_the_chapter_bar(window):
    from numerical_fundamentals import i18n
    box = window.language_box
    assert [box.itemText(i) for i in range(box.count())] == ["English", "Português (Brasil)"]
    assert box.currentData() == "en" and i18n.current_language() == "en" and box.toolTip() == "Language"
    box.setCurrentIndex(box.findData("pt_BR"))
    box.activated.emit(box.currentIndex())
    assert i18n.current_language() == "pt_BR" and window.settings.value("language") == "pt_BR"
    assert window.chapter_actions[3].text().startswith("1  Sistemas lineares") and box.toolTip() == "Idioma"


def test_the_mouse_wheel_never_changes_the_language(window):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication
    from numerical_fundamentals import i18n
    box = window.language_box
    for delta in (120, -120, 120, -120):
        event = QWheelEvent(QPointF(box.rect().center()), QPointF(box.mapToGlobal(QPoint(5, 5))), QPoint(0, 0),
                            QPoint(0, delta), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        QApplication.sendEvent(box, event)
        assert box.currentData() == "en" and i18n.current_language() == "en", delta


def test_the_first_run_follows_the_system(qt_app, tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui import main_window
    monkeypatch.setattr(main_window, "system_language", lambda: "pt_BR")
    settings = QSettings(str(tmp_path / "fresh.ini"), QSettings.IniFormat)
    main_window.first_run_language(settings)
    assert settings.value("language") == "pt_BR"
    settings.setValue("language", "en")                            # chosen in the bar: kept
    main_window.first_run_language(settings)
    assert settings.value("language") == "en"


def test_the_window_opens_in_the_language_it_stored(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals import i18n
    from numerical_fundamentals.gui.main_window import MainWindow
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    first = MainWindow(settings=settings)
    assert i18n.current_language() == "en"
    discard(first)
    settings.setValue("language", "pt_BR")
    second = MainWindow(settings=settings)
    assert i18n.current_language() == "pt_BR" and second.chapter_actions[3].text().startswith("1  Sistemas lineares")
    discard(second)
    settings.setValue("language", "klingon")                       # a setting that names no language: English
    third = MainWindow(settings=settings)
    assert i18n.current_language() == "en"
    discard(third)


def test_the_lab_opens_with_few_controls(window):
    window.select_chapter(5)
    view = window.page_view.labs["interpolation.overview"]
    assert set(view.groups) == {"n", "strategy", "distribution"} and not view.checks
    assert [b.text() for b in view.shortcuts["n"]] == ["5", "11", "21"]
    assert view.sliders["n"].width() <= 64 and view.sliders["n"].objectName() == "LabSliderQuiet"   # small, after them
    assert not view.groups["distribution"].isHidden()
    view.choices["strategy"].button(1).click()                             # lines in pieces: no distribution to choose
    assert view.groups["distribution"].isHidden() and view.state.strategy == "linear"


def test_the_chosen_segment_is_a_pill_under_its_button(window):
    from numerical_fundamentals.gui.lab_views import Segmented
    window.select_chapter(5)
    view = window.page_view.labs["interpolation.overview"]
    strategy = view.choices["strategy"].button(2).parentWidget()
    assert isinstance(strategy, Segmented)
    view.choices["strategy"].button(2).click()
    strategy.slide.stop()
    strategy.set_pill(strategy.target())
    assert strategy.pill == strategy.buttons[2].geometry().toRectF()
    view.shortcuts["n"][1].click()                                         # 11: its shortcut is chosen
    shortcuts = view.shortcuts["n"][0].parentWidget()
    view.sliders["n"].setValue(view.sliders["n"].value() + 1)             # 12: no shortcut, no pill
    shortcuts.slide.stop()
    assert shortcuts.target().isNull() and not any(b.isChecked() for b in view.shortcuts["n"])


@pytest.mark.parametrize("chapter", [2, 4, 5, 6, 7])
def test_every_redesigned_page_reads_in_portuguese(window, chapter):
    import re
    from PySide6.QtWidgets import QAbstractButton, QLabel
    window.set_language("pt_BR")
    window.select_chapter(chapter)
    left_over = re.compile(r"\[[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+\]")
    english = ("Overview", "Fundamentals", "FEA application", "Restore", "Fit to the curve", "Largest sampled error",
               "Observe", "Explain", "Python code", "Nodes", "Function evaluations", "Error against", "Trapezoids", "Gauss points",
               "Evaluations of f", "Reference", "Points m", "Exact integral", "Next iteration", "To the end", "Stopping test",
               "Iterations", "Tangent", "Load increments", "Show best", "Line height", "Slope", "Change the basis",
               "Manipulate coefficients", "Add φ", "Canonical", "Orthogonal", "Samples", "Weights", "Elements", "Family", "Basis",
               "Sum of squares", "Integrated squared error", "Approximation laboratory", "Step h", "Smaller steps", "Larger steps",
               "Decay rate", "Explore accuracy", "Explore stability", "Examine a step", "Fit to the trajectory",
               "Largest error", "Evaluations of F", "Observed behaviour", "Decays", "Error measured", "First step", "Observed order",
               "Slopes evaluated", "Implicit Euler", "Exact factor", "Product", "Steps per period", "Amplitude at", "Phase error",
               "Time evolution laboratory")
    page = window.page_view
    texts = [label.text() for label in page.findChildren(QLabel) if label.isVisibleTo(page)]
    texts += [button.text() for button in page.findChildren(QAbstractButton) if button.isVisibleTo(page)]
    for text in texts:
        assert not left_over.search(text), text
        assert not any(re.match(re.escape(word) + r"(?![A-Za-zÀ-ÿ])", text) for word in english), text


def test_settings_that_cannot_be_computed_are_said_on_the_figure(qt_app):
    """The note of a lab is a tooltip: a state that fails must not fail in silence."""
    from numerical_fundamentals.explorers import lab_for
    from numerical_fundamentals.gui.lab_views import LabView
    view = LabView(lab_for("integration.overview"))
    assert view.alert.isHidden()

    def fails(settings):
        raise ZeroDivisionError("division by zero")
    view.lab.state = fails
    view.refresh()
    assert not view.alert.isHidden() and "division by zero" in view.alert.text()
    assert view.alert.property("kind") == "warning"


def test_an_error_nothing_handled_opens_the_log_and_the_window_goes_on(window):
    import sys
    assert window.log_view.isHidden()
    try:
        raise RuntimeError("a lab went wrong")
    except RuntimeError:
        window.report_error(*sys.exc_info())
    assert not window.log_view.isHidden()
    assert window.log_view.parentWidget() is window.centralWidget()     # under the cover too, not inside a chapter
    assert "[error]" in window.log_view.toPlainText() and "RuntimeError: a lab went wrong" in window.log_view.toPlainText()
    window.select_chapter(2)                                            # the window still answers
    assert window.chapter == 2


def test_a_laboratory_destroyed_before_its_redraw_fails_nowhere(qt_app):
    """matplotlib queues a redraw with a timer of its own, which outlives the canvas: the redraw must give up."""
    from PySide6.QtCore import QCoreApplication, QEvent
    from numerical_fundamentals.explorers import lab_for
    from numerical_fundamentals.gui.lab_views import LabView
    view = LabView(lab_for("integration.overview"))
    canvas = view.plot.canvas
    view.redraw()
    assert canvas._draw_pending                                         # what widgets.forget_pending_draw relies on
    view.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not canvas._draw_pending
    qt_app.processEvents()                                              # the timer fires on a canvas that is gone


def test_choosing_portuguese_changes_the_window_at_once(window):
    window.set_language("pt_BR")
    assert window.chapter_actions[3].text().startswith("1  Sistemas lineares")
    window.select_chapter(7)
    assert window.chapter_actions[7].text().startswith("6  Equações diferenciais ordinárias")

@pytest.mark.parametrize("chapter", list(CHAPTERS))
def test_the_overview_is_the_only_destination(window, chapter):
    """No FEA application page and no column of pages (user, 2026-10-29): a chapter is its laboratory."""
    from PySide6.QtWidgets import QLabel, QPushButton
    from numerical_fundamentals.gui.page_views import OverviewView
    window.select_chapter(chapter)
    assert isinstance(window.page_view, OverviewView) and window.page_key == f"{chapter}.overview"
    assert not window.page_view.findChildren(QLabel, "JourneyLine")
    assert not window.page_view.findChildren(QPushButton, "FeaToggle") and not hasattr(window, "topic_list")

@pytest.mark.parametrize("chapter", list(CHAPTERS))
def test_lab_state_survives_code_chapters_and_language(window, chapter):
    window.select_chapter(chapter)
    key = CHAPTER_DESIGNS[chapter].overview.lab
    view = window.page_view.labs[key]
    if view.sliders:
        slider = next(iter(view.sliders.values()))
        slider.setValue(min(slider.value() + 1, slider.maximum()))
    before = view.snapshot()
    view.action_buttons["why"].click()
    assert view.snapshot() == before
    window.set_language("pt_BR")
    assert window.page_view.labs[key].snapshot() == before
    window.select_chapter(2 if chapter != 2 else 3)
    window.select_chapter(chapter)
    assert window.page_view.labs[key].snapshot() == before

def test_linear_controls_keep_elimination_and_reused_factors(window, qt_app):
    window.select_chapter(3)
    view = window.page_view.labs["linear.overview"]
    assert view.state.A.tolist() == [[1.0, 0.5], [0.5, 1.0]]
    assert "data" not in view.action_buttons and "quality" not in view.action_buttons
    view.sliders["b1"].setValue(view.sliders["b1"].value() + 10)
    assert view.state.b.tolist() == [2.0, 1.5]
    view.choices["stage"].button(1).click()
    view.choices["method"].button(1).click()
    view.pace = 0
    for _ in range(3):
        view.action_buttons["next"].click()
        for _ in range(100):
            if view.motion is None:
                break
            qt_app.processEvents()
    assert view.state.ended
    view.sliders["b2"].setValue(view.sliders["b2"].value() + 4)
    assert view.state.factorizations == 1 and view.state.solved == 2
    view.choices["stage"].button(2).click()
    assert view.state.stage == "assess"
    view.action_buttons["why"].click()
    assert "def condition_number" in window.code_panel.source.toPlainText()

def test_roots_compare_both_methods_and_the_code_selector_follows(window):
    window.select_chapter(2)
    view = window.page_view.labs["roots.overview"]
    assert view.state.fixed.last and view.state.newton.last and "pos" not in view.sliders     # both complete runs
    assert "play" not in view.action_buttons and "compare" not in view.action_buttons
    view.action_buttons["why"].click()
    assert "def newton_phi" in window.code_panel.source.toPlainText()
    view.choices["method"].button(0).click()
    assert view.state.newton.last and "def fixed_point_iteration" in window.code_panel.source.toPlainText()

def test_automatic_basis_code_uses_the_selected_basis_solver(window):
    window.select_chapter(4)
    view = window.page_view.labs["least_squares.overview"]
    view.choose("mode", "basis")
    view.action_buttons["why"].click()
    assert "def normal_equations" in window.code_panel.source.toPlainText()
    curve = view.state.curve
    view.choose("kind", "orthogonal")
    assert view.state.curve == pytest.approx(curve, abs=1e-13)
    assert "def orthogonal_coefficients" in window.code_panel.source.toPlainText()

def test_quadrature_code_follows_the_chosen_rule_and_errors_stay_visible(window):
    window.select_chapter(6)
    view = window.page_view.labs["integration.overview"]
    view.action_buttons["why"].click()
    assert "def trapezoidal" in window.code_panel.source.toPlainText()
    view.choices["method"].button(2).click()
    assert "def gauss_legendre" in window.code_panel.source.toPlainText()
    assert "def legendre_rule" not in window.code_panel.source.toPlainText()
    assert len(view.plot.figure.axes) == 2
    view.action_buttons["errors"].click()
    assert view.state.view == "errors" and len(view.plot.figure.axes) == 2

def test_ode_selection_keeps_both_trajectories_and_no_step_inspector(window, qt_app):
    from matplotlib.backend_bases import MouseEvent
    window.select_chapter(7)
    view = window.page_view.labs["ode.overview"]
    assert [run.method for run in view.state.active] == ["euler", "rk4"]
    assert set(view.groups) == {"N", "rate"} and "inspect" not in view.action_buttons
    view.sliders["rate"].setValue(view.sliders["rate"].maximum())
    view.action_buttons["fit"].click()
    qt_app.processEvents()
    view.plot.canvas.draw()
    area = view.plot.figure.axes[0].get_legend().get_window_extent(view.plot.canvas.get_renderer())
    x, y = (area.x0 + area.x1) / 2, area.y1 - area.height * 2.5 / 3
    event = MouseEvent("button_press_event", view.plot.canvas, x, y, button=1)
    view.on_press(event)
    view.on_release(event)
    assert view.state.focus == "rk4" and view.state.fit
    view.action_buttons["why"].click()
    assert "def runge_kutta4_step" in window.code_panel.source.toPlainText()
    assert len(view.state.runs) == 2

@pytest.mark.parametrize("chapter", list(CHAPTERS))
def test_narrow_window_places_code_below_the_experiment(window, qt_app, chapter):
    from PySide6.QtCore import QPoint, Qt
    window.select_chapter(chapter)
    window.resize(950, 850)
    window.page_view.labs[CHAPTER_DESIGNS[chapter].overview.lab].action_buttons["why"].click()
    qt_app.processEvents()
    assert window.splitter.orientation() == Qt.Vertical
    assert window.code_panel.width() <= window.width()
    assert window.design_holder.width() > 800
    assert window.design_holder.height() >= 500
    view = next(iter(window.page_view.labs.values()))
    assert view.plot.mapTo(window.page_view.viewport(), QPoint(0, 0)).y() < 200

def test_pages_replaced_in_one_event_loop_take_their_timers_along(window, qt_app):
    window.select_chapter(5)
    window.select_chapter(7)
    window.select_chapter(6)
    window.select_chapter(7)
    qt_app.processEvents()
    assert window.page_key == "7.overview" and window.log_view.isHidden()

def test_chapters_remain_reachable_in_a_narrow_toolbar(window, qt_app):
    from PySide6.QtCore import QPoint
    window.resize(950, 850)
    qt_app.processEvents()
    bar = window.chapter_bar
    for action in window.chapter_actions.values():
        assert bar.widgetForAction(action).isVisibleTo(window)
    last = bar.widgetForAction(list(window.chapter_actions.values())[-1])
    assert last.mapTo(window, QPoint(last.width(), 0)).x() <= window.width()


def test_the_wing_wears_the_labs_colours_on_itself_only(window, qt_app):
    from fundamentals_ui import theme as lab
    from fundamentals_ui.base_style import BASE_SHEET
    from numerical_fundamentals import palette
    from numerical_fundamentals.gui import style
    assert palette.BACKGROUND == lab.SURFACE and style.THEME.surface == lab.SURFACE
    assert (style.THEME.accent, style.THEME.window, style.THEME.raised) == (lab.ACCENT, lab.DEEP, lab.RAISED)
    assert (palette.BLUE, palette.RED, palette.TEAL) == ("#58C4DD", "#FC6255", "#5CD0B3")    # the curves keep theirs
    assert palette.CARD == palette.tone(5, 6, 6) and palette.PILL == palette.tone(33, 39, 43)
    assert window.styleSheet() == style.style_sheet(style.THEME) and qt_app.styleSheet() == BASE_SHEET


def test_the_window_is_an_application_of_its_own(window):
    from numerical_fundamentals import __version__
    assert window.windowTitle() == f"Numerical Fundamentals {__version__}"
    window.select_chapter(5)
    window.shutdown()
    assert window.page_key in window.scroll_states


def test_ctrl_q_closes_the_window(window, qt_app):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    window.show()
    window.activateWindow()
    for _ in range(50):
        if QApplication.activeWindow() is window:
            break
        qt_app.processEvents()
    QTest.keyClick(window, Qt.Key_Q, Qt.ControlModifier)
    assert not window.isVisible()


def test_arrow_keys_never_move_a_hidden_slider(qt_app):
    """After the last step of an elimination, → has no step to give: no slider is on show there, so nothing moves (the
    right-hand side b is hidden while elimination runs)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from numerical_fundamentals.explorers import lab_for
    from numerical_fundamentals.explorers.linear_systems import LAST_STEP
    from numerical_fundamentals.gui.lab_views import LabView
    view = LabView(lab_for("linear.overview"))
    view.settings.update(stage="methods", method="elimination", elim=LAST_STEP, phase=0)
    view.sync_widgets()
    view.refresh()
    assert view.state.ended and not view.groups["b1"].isVisibleTo(view)
    before = dict(view.settings)
    QTest.keyClick(view.plot.canvas, Qt.Key_Right)
    assert view.settings == before
