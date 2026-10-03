# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_gui.py
# ==============================================================================
import pytest

pytest.importorskip("PySide6")

from numerical_fundamentals.cases import load_cases
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.results import Column, IterationTable

@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    style.apply_style(app, style.LIGHT)
    yield app

def test_every_icon_renders_in_both_themes(qt_app):
    for theme in (style.LIGHT, style.DARK):
        for name in style.ICON_NAMES:
            assert not style.icon(name, theme.text).isNull()
    assert not style.window_icon().isNull()

def test_stepper_moves_and_emits(qt_app):
    from numerical_fundamentals.gui.widgets import Stepper
    stepper = Stepper()
    seen = []
    stepper.step_changed.connect(seen.append)
    stepper.set_range(5)
    assert stepper.step == 4 and seen == []
    stepper.buttons["first"].click()
    stepper.buttons["next"].click()
    assert seen == [0, 1] and stepper.buttons["first"].isEnabled()

def test_book_table_and_core_view(qt_app):
    from numerical_fundamentals.gui.widgets import BookTable, CoreView
    table = BookTable()
    table.set_table(IterationTable("t", (Column("i", "i"), Column("x", "x_i")), ((0, 2.5), (1, 2.25))))
    table.highlight_row(1)
    assert table.rowCount() == 2 and table.item(1, 1).text() == "2.25" and table.currentRow() == 1
    view = CoreView()
    requested = []
    view.case_requested.connect(requested.append)
    view.show_card(CORE_CARDS[2], {c.name: c.title for c in load_cases(2)}, style.LIGHT.text)
    assert view.body.layout().count() > 10

@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    yield w
    w.close()

def test_opens_on_the_core_card_of_chapter_1(window):
    from numerical_fundamentals.gui.main_window import PAGE_CORE
    assert window.chapter == 1 and window.stack.currentIndex() == PAGE_CORE
    assert all(action.isEnabled() for action in window.chapter_actions.values())                # every chapter is built

def test_every_case_opens_and_steps(window):
    from numerical_fundamentals.gui.main_window import PAGE_CASE
    for chapter in (1, 2, 3, 4, 5, 6, 7):
        window.select_chapter(chapter)
        for index in range(1, window.case_box.count()):
            window.case_box.setCurrentIndex(index)
            window.on_case_activated(index)
            assert window.result is not None and window.stack.currentIndex() == PAGE_CASE
            window.stepper.buttons["first"].click()
            assert window.table.currentRow() in (0, -1)          # -1: a method without rows (no sign change)
            assert not window.note_badge.isHidden()

def test_arithmetic_switch_reruns_the_case(window):
    window.select_chapter(2)
    window.open_case_by_name("Bisection_sqrt5")
    window.arithmetic_combo.setCurrentIndex(1)
    window.digits_spin.setValue(2)
    window.run_button.click()
    assert window.result.stop_reason.value == "stalled"

def test_core_links_open_cases(window):
    window.select_chapter(2)
    window.core_view.case_requested.emit("Newton_bad_start")
    assert window.case.name == "Newton_bad_start"

def test_compare_views(window):
    from numerical_fundamentals.gui.main_window import PAGE_COMPARE
    window.select_chapter(2)
    window.compare_action.setChecked(True)
    assert window.stack.currentIndex() == PAGE_COMPARE and window.compare_tabs.count() == 4
    window.select_chapter(1)
    window.compare_action.setChecked(True)
    assert window.compare_tabs.count() == 1

def test_a_table_comparison_has_no_empty_plot(window):
    from numerical_fundamentals.gui.widgets import BookTable, PlotCanvas
    window.select_chapter(2)
    window.compare_action.setChecked(True)
    robustness = window.compare_tabs.widget(2)
    assert window.compare_tabs.tabText(2) == "Robustness"
    assert robustness.findChildren(BookTable) and not robustness.findChildren(PlotCanvas)

def test_theory_note_and_theme(window):
    window.select_chapter(2)
    window.open_case_by_name("Bisection_sqrt5")
    window.show_theory("midpoint")
    assert not window.theory_panel.isHidden()
    window.show_note()
    assert window.theory_panel.title.text() == "Verified"
    window.set_theme(True)
    assert window.theme.name == "dark" and window.settings.value("theme") == "dark"

def test_a_bad_case_file_is_logged_not_fatal(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    bad = tmp_path / "cases" / "ch1_floating_point" / "Bad"
    bad.mkdir(parents=True)
    (bad / "case.toml").write_text("order = ", encoding="utf-8")
    worse = tmp_path / "cases" / "ch1_floating_point" / "Worse"         # a number that cannot be computed
    worse.mkdir(parents=True)
    worse_text = "order = 2\ntitle = \"t\"\n[problem]\nkind = \"root\"\nf = \"x\"\npoints = [1, 2]\nexact = \"1/0\"\n[method]\nname = \"isolate_by_table\"\n[note]\nkind = \"verified\"\nsummary = \"s\"\n"
    (worse / "case.toml").write_text(worse_text, encoding="utf-8")
    w = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat), cases_root=tmp_path / "cases")
    assert w.log_view.toPlainText().count("error") >= 2 and w.case_box.count() == 1
    w.close()

def test_the_note_applies_only_to_the_case_arithmetic(window):
    window.select_chapter(2)
    window.open_case_by_name("Bisection_sqrt5")
    assert window.note_badge.note is not None
    window.arithmetic_combo.setCurrentIndex(1)
    window.digits_spin.setValue(2)
    window.run()
    assert window.note_badge.note is None and "own arithmetic" in window.note_text.text()
    window.arithmetic_combo.setCurrentIndex(0)
    window.run()
    assert window.note_badge.note is window.case.note

def test_the_side_panel_is_never_cut(window):
    """No horizontal scroll bar: the side panel widens to its widest content, also after a theme change."""
    from PySide6.QtCore import Qt
    window.select_chapter(2)
    window.set_theme(True)
    window.open_case_by_name("Newton_bad_start")
    side = window.side_scroll
    assert side.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    assert side.minimumWidth() >= side.widget().minimumSizeHint().width()

def test_a_new_chapter_forgets_the_previous_case(window):
    window.open_case_by_name("Sum_left_first")
    window.select_chapter(2)
    assert window.problem_info.text() == "" and window.view_combo.count() == 0

def test_the_theory_panel_opens_with_a_width(window, qt_app):
    window.show()
    window.select_chapter(2)
    window.open_case_by_name("Fixed_point_two_over_x_plus_one")
    window.show_theory(window.method_block.rows[0].equation.key)
    qt_app.processEvents()
    assert window.splitter.sizes()[2] > 0

def test_choosing_no_case_returns_to_the_core_card(window):
    from numerical_fundamentals.gui.main_window import PAGE_CORE
    window.select_chapter(2)
    window.open_case_by_name("Bisection_sqrt5")
    window.case_box.setCurrentIndex(0)
    window.on_case_activated(0)
    assert window.case is None and window.stack.currentIndex() == PAGE_CORE and window.note_badge.note is None

def test_the_case_base_and_exponent_range_are_kept(window):
    import dataclasses
    window.select_chapter(1)
    window.open_case_by_name("Sum_left_first")
    window.case = dataclasses.replace(window.case, arithmetic={"digits": 3, "base": 2, "min_exponent": -4, "max_exponent": 4})
    arithmetic = window.current_arithmetic()
    assert (arithmetic.base, arithmetic.digits, arithmetic.max_exponent) == (2, 3, 4)

def test_chapter_3_and_exact_arithmetic(window):
    window.select_chapter(3)
    assert window.case_box.count() >= 5
    window.open_case_by_name("Ill_conditioned")
    assert window.arithmetic_combo.currentText().startswith("Exact") and window.note_badge.note is not None
    assert [v.fraction() for v in window.result.value] == [2.5, 2.5]
    window.arithmetic_combo.setCurrentIndex(1)
    window.digits_spin.setValue(3)
    window.run()
    assert window.note_badge.note is None

def test_compare_closes_the_note_of_the_previous_case(window):
    window.select_chapter(3)
    window.open_case_by_name("Gauss_Seidel_positive_definite")
    window.show_note()
    window.compare_action.setChecked(True)
    assert window.theory_panel.isHidden()

def test_exact_fractions_only_where_they_stay_small(window):
    """phi = 2 - x^2 doubles the digits of a fraction at every iteration: exact arithmetic would hang the window."""
    from numerical_fundamentals.gui.main_window import EXACT_INDEX
    window.select_chapter(2)
    window.open_case_by_name("Fixed_point_two_over_x_plus_one")
    assert not window.arithmetic_combo.model().item(EXACT_INDEX).isEnabled()
    window.select_chapter(3)
    window.open_case_by_name("Gauss_three_digits")
    assert window.arithmetic_combo.model().item(EXACT_INDEX).isEnabled()

def test_opening_a_case_closes_the_previous_note(window):
    window.select_chapter(3)
    window.open_case_by_name("Gauss_three_digits")
    window.show_note()
    window.open_case_by_name("Ill_conditioned")
    assert window.theory_panel.isHidden()
