# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_gui.py
# ==============================================================================
import pytest

pytest.importorskip("PySide6")

from numerical_fundamentals.cases import CHAPTERS, load_topics
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.core import CORE_CARDS, CoreCard, CoreItem
from numerical_fundamentals.results import Column, IterationTable


pytestmark = pytest.mark.gui

@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    style.apply_style(app)
    yield app

def test_every_icon_renders(qt_app):
    for name in style.ICON_NAMES:
        assert not style.icon(name, style.THEME.text).isNull()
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

def test_book_table_and_overview(qt_app):
    from numerical_fundamentals.gui.widgets import BookTable, CoreView
    table = BookTable()
    table.set_table(IterationTable("t", (Column("i", "i"), Column("x", "x_i")), ((0, 2.5), (1, 2.25))))
    table.highlight_row(1)
    assert table.rowCount() == 2 and table.item(1, 1).text() == "2.25" and table.currentRow() == 1
    view = CoreView()
    topics = load_topics(7)                              # no chapter has an old card any more: one made here, of its topics
    assert CORE_CARDS == {}
    card = CoreCard(7, "Ordinary differential equations",
                    tuple(CoreItem(t.name, t.title, "Why the topic exists.", (r"$y' = F(t, y)$",), "Its idea in plain words.")
                          for t in topics), ("In a solver.",), ("Next.",))
    view.show_card(card, "Chapter 6", {t.name: t.title for t in topics}, style.THEME.text, ())
    assert view.column.layout().count() > 10

def test_the_code_is_coloured_as_in_vs_code(qt_app):
    from PySide6.QtGui import QColor
    from numerical_fundamentals.gui.code_notes import METHOD_CODE
    from numerical_fundamentals.gui.widgets import DetailsPanel
    panel = DetailsPanel()
    panel.show_code(METHOD_CODE["newton"], "Newton", style.CODE_COLORS["line"])
    first = panel.source.document().firstBlock().layout().formats()        # def newton(...): def, newton, f, df, ...
    colors = {panel.source.document().firstBlock().text()[f.start:f.start + f.length]: f.format.foreground().color()
              for f in first}
    assert colors["def"] == QColor(style.CODE_COLORS["keyword"]) and colors["newton"] == QColor(style.CODE_COLORS["function"])

@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w.select_chapter(next(iter(CHAPTERS)))       # past the cover the window opens on (tests/test_cover.py)
    yield w
    w.close()

@pytest.fixture
def old_window(window, monkeypatch):
    """Every chapter is redesigned. The older page kind (a topic with its method, its equations, its example and Run) is
    still in the window: here chapter 7 is shown that way, by taking it out of the registered designs."""
    monkeypatch.delitem(CHAPTER_DESIGNS, 7)
    return window

def test_the_first_chapter_opens_on_its_overview(window):
    from numerical_fundamentals.gui.main_window import PAGE_DESIGN
    from numerical_fundamentals.gui.page_views import OverviewView
    assert window.chapter == 3 and window.stack.currentIndex() == PAGE_DESIGN        # Linear systems, chapter 1 of the story
    assert isinstance(window.page_view, OverviewView) and "linear.overview" in window.page_view.labs
    assert list(window.chapter_actions) == [3, 2, 4, 5, 6, 7]
    assert window.chapter_actions[3].text().startswith("1  Linear systems")

def test_every_chapter_is_redesigned(window):
    assert set(CHAPTER_DESIGNS) == set(CHAPTERS)

def test_the_column_of_an_older_page_lists_overview_and_topics(old_window):
    from numerical_fundamentals.gui.widgets import TopicList
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    keys = [window.topic_list.key(window.topic_list.item(row)) for row in range(window.topic_list.count())]
    assert keys[1] == TopicList.OVERVIEW and TopicList.COMPARE not in keys and TopicList.FEA not in keys   # no chapter has a Compare
    assert [k for k in keys if k not in (None, TopicList.OVERVIEW)] == [t.name for t in load_topics(7)]

def test_every_example_of_an_older_page_opens_with_run(old_window):
    """No topic has an interactive view of the old kind any more (they became laboratories): the example waits for Run,
    which computes its table and its result."""
    from numerical_fundamentals.gui.main_window import OUTPUT_RESULT, PAGE_TOPIC
    window = old_window
    window.select_chapter(7)
    for topic in window.topics:
        window.topic_list.select(topic.name)
        assert window.stack.currentIndex() == PAGE_TOPIC and window.topic is topic
        for case in window.examples:
            window.open_example(case)
            assert window.explorer is None and not window.run_button.isHidden() and window.output.isHidden(), case.name
            window.run()
            assert window.output.currentIndex() == OUTPUT_RESULT and window.table.rowCount() > 1 and not window.note_badge.isHidden()

def test_the_code_button_shows_the_core_that_runs(old_window):
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    window.topic_list.select("euler")
    window.code_button.click()
    assert not window.details.isHidden() and window.details.kind == "code"
    assert "y_next = y + h * k1" in window.details.source.toPlainText() and "def march" in window.details.source.toPlainText()
    assert '"""' not in window.details.source.toPlainText()                    # the code explains itself: no docstring
    window.details.mark_part(window.details.parts[0])
    assert window.details.source.extraSelections()
    window.select_chapter(3)                                                    # a redesigned page: its topic's own code
    window.topic_list.select("conditioning")
    window.show_page_code("conditioning", "Conditioning")
    assert "def condition_number" in window.details.source.toPlainText() and "def singular_values" in window.details.source.toPlainText()

def test_the_topic_page_of_an_older_chapter_shows_its_principle(old_window):
    from PySide6.QtWidgets import QLabel
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    window.core_view.topic_requested.emit("runge_kutta")                         # the link of an Overview block
    assert window.topic is not None and window.topic.name == "runge_kutta" and window.topic_picture is None
    texts = [window.hero.itemAt(i).widget().text() for i in range(window.hero.count()) if isinstance(window.hero.itemAt(i).widget(), QLabel)]
    assert any("Several slopes inside the step" in text for text in texts)

def test_theory_and_note(old_window):
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    from numerical_fundamentals.gui.widgets import Illustration
    window.topic_list.select("euler")
    window.show_theory("euler")
    assert not window.details.isHidden() and window.details.kind == "theory"
    assert not window.details.findChildren(Illustration)       # the topic's picture already stands beside the equations
    window.run()
    window.show_note()
    assert window.details.title.text() == "Verified"

def test_the_details_panel_opens_with_a_width(old_window, qt_app):
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    window.show()
    window.topic_list.select("euler")
    window.show_theory("euler")
    qt_app.processEvents()
    assert window.splitter.sizes()[2] > 0

def test_another_entry_closes_the_details(old_window):
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    window.topic_list.select("euler")
    window.show_theory("euler")
    window.topic_list.select("runge_kutta")
    assert window.details.isHidden()

def test_a_bad_case_file_is_logged_not_fatal(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    bad = tmp_path / "cases" / "ch2_roots" / "Bad"
    bad.mkdir(parents=True)
    (bad / "case.toml").write_text("order = ", encoding="utf-8")
    worse = tmp_path / "cases" / "ch2_roots" / "Worse"                       # a number that cannot be computed
    worse.mkdir(parents=True)
    worse_text = ("order = 2\ntitle = \"t\"\n[problem]\nkind = \"root\"\nf = \"x\"\ndf = \"1\"\nx0 = 1\nexact = \"1/0\"\n"
                  "[method]\nname = \"newton\"\nprecision = 0.1\n[note]\nkind = \"verified\"\nsummary = \"s\"\n")
    (worse / "case.toml").write_text(worse_text, encoding="utf-8")
    (tmp_path / "cases" / "ch2_roots" / "chapter.toml").write_text('title = "t"\n[[topics]]\nname = "x"\n', encoding="utf-8")
    w = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat), cases_root=tmp_path / "cases")
    w.select_chapter(2)                                                      # the one chapter of this folder
    assert w.log_view.toPlainText().count("error") >= 3 and w.topics == []
    w.close()

def test_the_composite_lab_answers_the_shortcuts_the_mouse_and_the_keys(window):
    from matplotlib.backend_bases import MouseEvent
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication
    window.select_chapter(6)
    window.topic_list.select("newton_cotes")
    view = window.page_view.labs["integration.composite"]
    assert view.state.run.subintervals == 4 and [b.text() for b in view.shortcuts["n"]] == ["2", "4", "8", "16"]
    view.shortcuts["n"][0].click()                                                  # N = 2
    assert view.state.run.subintervals == 2 and view.state.run.evaluations == 3
    ax = view.plot.figure.axes[0]
    x, y = ax.transData.transform((0.75, 1.0))                                      # over the second trapezoid
    view.on_move(MouseEvent("motion_notify_event", view.plot.canvas, x, y))
    assert view.hovered == 1
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier))
    assert view.state.run.subintervals == 4                                         # the arrows move N, even values only



# ------------------------------------------------------------------------------ the language
def _visible_texts(window) -> list[str]:
    """Every text on the page and in the column, the tooltips of the equations included."""
    from PySide6.QtWidgets import QLabel, QToolButton
    texts = [label.text() for label in window.findChildren(QLabel) if label.isVisibleTo(window)]     # not the ones deleted later
    texts += [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    texts += [button.toolTip() for button in window.findChildren(QToolButton)]
    return texts

def test_the_language_box_offers_both_and_starts_in_english(window):
    from numerical_fundamentals import i18n
    assert [window.language_box.itemText(i) for i in range(window.language_box.count())] == ["English", "Português (Brasil)"]
    assert window.language_box.currentData() == "en" and i18n.current_language() == "en"

def test_choosing_portuguese_changes_the_window_at_once(window):
    window.change_language("pt_BR")
    assert window.chapter_actions[3].text().startswith("1  Sistemas lineares")
    assert window.chapter_actions[2].text().startswith("2  Raízes de equações")
    assert window.run_button.text() == "Executar" and window.language_label.text() == "Idioma"
    entries = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "Visão geral" in entries and "Aplicação em MEF" in entries and any("Cholesky" in e for e in entries)
    window.select_chapter(7)
    entries = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "Visão geral" in entries and "Aplicação em MEF" in entries and "03   Precisão e estabilidade" in entries
    assert window.chapter_actions[7].text().startswith("6  Equações diferenciais ordinárias")
    window.change_language("en")
    assert window.chapter_actions[3].text().startswith("1  Linear systems") and window.run_button.text() == "Run"

def test_the_choice_is_remembered_and_the_default_is_english(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals import i18n
    from numerical_fundamentals.gui.main_window import MainWindow
    path = str(tmp_path / "settings.ini")
    first = MainWindow(settings=QSettings(path, QSettings.IniFormat))
    assert i18n.current_language() == "en"
    first.change_language("pt_BR")
    first.close()
    second = MainWindow(settings=QSettings(path, QSettings.IniFormat))
    assert i18n.current_language() == "pt_BR" and second.language_box.currentData() == "pt_BR"
    assert second.chapter_actions[3].text().startswith("1  Sistemas lineares")
    second.close()
    broken = QSettings(path, QSettings.IniFormat)
    broken.setValue("language", "klingon")                 # a setting that names no language: English
    assert MainWindow(settings=broken).language_box.currentData() == "en"

def test_the_topic_and_the_variant_stay_when_the_language_changes(old_window):
    from numerical_fundamentals import i18n
    window = old_window
    window.select_chapter(7)                                                    # an older page: differential equations
    window.topic_list.select("stability")
    variant = next(c for c in window.examples if c.name == "Oscillator_euler")
    window.open_example(variant)
    window.change_language("pt_BR")
    assert window.topic.name == "stability" and window.case.name == "Oscillator_euler"
    title = i18n.get_text("case.Oscillator_euler.title")
    assert not title.startswith("[") and window.example_box.currentText() == "Variante: " + title
    assert window.method_heading.label.text() == "Método: " + i18n.get_text("method.euler")
    assert window.view_title.title.text() == i18n.get_text("topic.7.stability.title") == "Precisão e estabilidade"
    assert title in window.view_title.subtitle.text()

@pytest.mark.parametrize("chapter", [7])
def test_every_page_of_a_translated_chapter_reads_in_portuguese(old_window, chapter):
    """Every page, example, theory, code and note of a chapter shown as the older page kind: no key shown instead of a
    text, none of the English sentences of the interface left."""
    import re
    from numerical_fundamentals.gui.widgets import EquationRow
    window = old_window
    window.change_language("pt_BR")
    window.select_chapter(chapter)
    left_over = re.compile(r"\[[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+\]")
    english = ("Overview", "Example", "Method:", "Run", "Open the topic", "Next in Quarteroni", "In a finite element solver",
               "Click for the theory", "Move the mouse")
    entries = [window.topic_list.key(window.topic_list.item(r)) for r in range(window.topic_list.count())]
    for key in [k for k in entries if k]:
        window.topic_list.select(key)
        pages = [_visible_texts(window)]
        for case in (window.examples if window.topic is not None else ()):
            window.open_example(case)
            pages.append(_visible_texts(window))
            for layout in (window.method_equations, window.problem_equations):
                for i in range(layout.count()):
                    row = layout.itemAt(i).widget()
                    assert isinstance(row, EquationRow)
                    window.show_theory(row.equation.key)
                    pages.append(_visible_texts(window) + [window.details.title.text()])
            window.code_button.click()
            pages.append(_visible_texts(window))
            window.show_note()
            pages.append(_visible_texts(window) + [window.details.title.text()])
        for texts in pages:
            for text in texts:
                assert not left_over.search(text), (key, text)
                assert not any(re.match(re.escape(sentence) + r"(?![A-Za-zÀ-ÿ])", text) for sentence in english), (key, text)
    assert key == "stability"                                                   # the last entry: no chapter has a Compare page


# ------------------------------------------------------------------------------ a redesigned chapter (Interpolation)
def _design_entries(window) -> list[str | None]:
    return [window.topic_list.key(window.topic_list.item(row)) for row in range(window.topic_list.count())]

def test_a_redesigned_chapter_has_fundamentals_and_an_fea_page_in_its_column(window):
    from numerical_fundamentals.gui.main_window import PAGE_DESIGN
    from numerical_fundamentals.gui.page_views import OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(5)
    keys = [k for k in _design_entries(window) if k]
    assert keys == [TopicList.OVERVIEW, "polynomial", "interpolation_error", "hermite", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "FUNDAMENTALS" in texts and "01   Polynomial interpolation" in texts and "FEA application" in texts
    assert "Separator" in [window.topic_list.item(r).data(0x0101) for r in range(window.topic_list.count())]
    assert window.stack.currentIndex() == PAGE_DESIGN and isinstance(window.page_view, OverviewView)
    assert window.view_title.isHidden() and window.topic_list.key(window.topic_list.currentItem()) == TopicList.OVERVIEW

def test_a_chapter_out_of_the_registered_designs_keeps_the_older_pages(old_window):
    from numerical_fundamentals.gui.main_window import PAGE_OVERVIEW
    old_window.select_chapter(7)
    assert not old_window.view_title.isHidden() and old_window.stack.currentIndex() == PAGE_OVERVIEW
    old_window.select_chapter(5)                                         # and the others their new ones
    assert old_window.view_title.isHidden()

def test_the_overview_cards_and_the_fea_link_open_their_pages(window):
    from numerical_fundamentals.gui.page_views import DocumentView
    window.select_chapter(5)
    cards = window.page_view.cards
    assert [card.page for card in cards] == ["polynomial", "interpolation_error", "hermite"]
    cards[1].clicked.emit(cards[1].page)
    assert isinstance(window.page_view, DocumentView) and window.page_view.page.name == "interpolation_error"
    assert window.topic_list.key(window.topic_list.currentItem()) == "interpolation_error"
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"interpolation.shape", "interpolation.bar", "interpolation.beam"}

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

def test_the_shortcuts_the_keyboard_and_the_scale(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication
    window.select_chapter(5)
    view = window.page_view.labs["interpolation.overview"]
    view.shortcuts["n"][2].click()                                         # 21 nodes
    assert view.state.n == 21 and view.shortcuts["n"][2].isChecked() and not view.shortcuts["n"][0].isChecked()
    assert not view.alert.isHidden() and "outside the window" in view.alert.text()
    view.action_buttons["fit"].click()
    assert view.state.custom and view.action_buttons["fit"].isChecked()
    assert view.alert.property("kind") == "info" and view.alert.text() == "Scale fitted to the curve"
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
    assert view.state.n == 20 and view.state.custom                       # the scale chosen stays
    view.reset()
    assert view.state.n == 5 and not view.state.custom and not view.action_buttons["fit"].isChecked()

def test_the_state_of_a_lab_is_kept_between_pages_and_languages(window):
    window.select_chapter(5)
    view = window.page_view.labs["interpolation.overview"]
    view.shortcuts["n"][1].click()                                         # 11 nodes
    view.choices["distribution"].button(1).click()                         # Chebyshev
    view.action_buttons["fit"].click()
    window.topic_list.select("hermite")
    window.page_view.labs["interpolation.hermite"].choices["mode"].button(1).click()
    window.topic_list.select("overview")
    view = window.page_view.labs["interpolation.overview"]
    assert (view.state.n, view.state.distribution) == (11, "chebyshev") and view.action_buttons["fit"].isChecked()
    window.change_language("pt_BR")
    view = window.page_view.labs["interpolation.overview"]
    assert (view.state.n, view.state.distribution) == (11, "chebyshev")
    assert view.note.text() == "O número de nós é o mesmo. O que mudou foi onde a função foi amostrada."
    window.topic_list.select("hermite")
    assert window.page_view.labs["interpolation.hermite"].state.mode == "two"     # its own lab, its own state
    window.select_chapter(2)
    window.select_chapter(5)
    assert window.page_view.labs["interpolation.overview"].state.n == 11

def test_a_fundamentals_page_shows_its_code_and_its_details(window):
    window.select_chapter(5)
    window.topic_list.select("hermite")
    page = window.page_view
    page.code_requested.emit("hermite", page.title)
    assert not window.details.isHidden() and window.details.kind == "code"
    assert "def cubic_hermite" in window.details.source.toPlainText()
    for block in page.expandables:
        block.button.click()
    assert all(not block.body.isHidden() for block in page.expandables)
    window.topic_list.select("polynomial")
    assert window.details.isHidden()                                       # another page closes the Details panel

@pytest.mark.parametrize("chapter", [2, 4, 5, 6, 7])
def test_every_redesigned_page_reads_in_portuguese(window, chapter):
    import re
    from PySide6.QtWidgets import QAbstractButton, QLabel
    window.change_language("pt_BR")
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
    for key in [k for k in _design_entries(window) if k]:
        window.topic_list.select(key)
        page = window.page_view
        for block in getattr(page, "expandables", ()):
            block.button.click()
        texts = [label.text() for label in page.findChildren(QLabel) if label.isVisibleTo(page)]
        texts += [button.text() for button in page.findChildren(QAbstractButton) if button.isVisibleTo(page)]
        texts += [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
        for text in texts:
            assert not left_over.search(text), (key, text)
            assert not any(re.match(re.escape(word) + r"(?![A-Za-zÀ-ÿ])", text) for word in english), (key, text)

# ------------------------------------------------------------------------------ a redesigned chapter (Numerical integration)
def test_the_integration_chapter_has_two_fundamentals_and_its_fea_page(window):
    from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(6)
    assert [k for k in _design_entries(window) if k] == [TopicList.OVERVIEW, "newton_cotes", "gauss_legendre", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "01   Trapezoids and Simpson" in texts and "02   Gauss-Legendre" in texts
    assert not any("Legendre polynomials" in t or "Compare" in t for t in texts)        # Legendre lives inside Gauss
    assert isinstance(window.page_view, OverviewView) and set(window.page_view.labs) == {"integration.overview"}
    cards = window.page_view.cards
    assert [card.page for card in cards] == ["newton_cotes", "gauss_legendre"]
    cards[1].clicked.emit(cards[1].page)
    assert isinstance(window.page_view, DocumentView) and window.page_view.page.name == "gauss_legendre"
    assert set(window.page_view.labs) == {"integration.gauss_rule", "integration.exactness", "integration.legendre"}
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"integration.element"}

def test_the_quadrature_lab_keeps_its_state_between_pages_and_languages(window):
    window.select_chapter(6)
    view = window.page_view.labs["integration.overview"]
    assert set(view.groups) == {"integrand", "method", "m"} and not view.sliders
    view.choices["integrand"].button(1).click()                                      # 1/(1 + 25x^2)
    view.choices["method"].button(2).click()                                         # Gauss-Legendre
    view.choices["m"].button(2).click()                                              # m = 9
    view.action_buttons["errors"].click()
    assert (view.state.item.key, view.state.m, view.state.view) == ("runge", 9, "errors")
    window.topic_list.select("gauss_legendre")
    window.page_view.labs["integration.legendre"].choices["n"].button(5).click()      # n = 6
    window.topic_list.select("overview")
    view = window.page_view.labs["integration.overview"]
    assert (view.state.item.key, view.state.m, view.state.view) == ("runge", 9, "errors")
    window.change_language("pt_BR")
    view = window.page_view.labs["integration.overview"]
    assert (view.state.item.key, view.state.m) == ("runge", 9) and view.note.text().startswith("Nenhuma regra vence")
    window.topic_list.select("gauss_legendre")
    assert window.page_view.labs["integration.legendre"].state.n == 6                 # its own lab, its own state
    window.select_chapter(2)
    window.select_chapter(6)
    assert window.page_view.labs["integration.overview"].state.m == 9
    view = window.page_view.labs["integration.overview"]
    view.reset()
    assert (view.state.item.key, view.state.method, view.state.m, view.state.view) == ("exp", "trapezoidal", 5, "rules")

def test_the_gauss_rule_table_follows_the_pointer(window):
    window.select_chapter(6)
    window.topic_list.select("gauss_legendre")
    view = window.page_view.labs["integration.gauss_rule"]
    assert not view.table.isHidden() and view.table.text().count("<tr") == 5      # heading, three points, the sum
    view.set_hovered(1)
    assert "bgcolor" in view.table.text()
    page = window.page_view
    page.code_requested.emit("gauss_legendre", page.title)
    assert "def gauss_points" in window.details.source.toPlainText()

# ------------------------------------------------------------------------------ a redesigned chapter (Roots of equations)
def test_the_roots_chapter_has_two_fundamentals_and_its_fea_page(window):
    from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(2)
    assert [k for k in _design_entries(window) if k] == [TopicList.OVERVIEW, "fixed_point", "newton", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "01   Fixed-point iteration" in texts and "02   Newton's method" in texts
    assert not any("systems" in t or "Compare" in t for t in texts)               # Newton for systems lives inside Newton
    assert isinstance(window.page_view, OverviewView) and set(window.page_view.labs) == {"roots.overview"}
    cards = window.page_view.cards
    assert [card.page for card in cards] == ["fixed_point", "newton"]
    cards[1].clicked.emit(cards[1].page)
    assert isinstance(window.page_view, DocumentView) and window.page_view.page.name == "newton"
    assert set(window.page_view.labs) == {"roots.newton"}
    window.page_view.code_requested.emit("newton", window.page_view.title)
    assert "def newton_phi" in window.details.source.toPlainText()
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"roots.truss"}

def test_the_main_command_of_a_lab_stands_out_from_the_others(window):
    """The command that moves the lab on (Factor, Next step) is the largest control of the lab, filled with the accent;
    the toggles beside it are large enough to read and to hit."""
    from PySide6.QtWidgets import QApplication
    for chapter, lab, main_key, others in ((3, "linear.overview", "next", ("restore",)),
                                           (2, "roots.overview", "play", ("compare", "why"))):
        window.select_chapter(chapter)
        view = window.page_view.labs[lab]
        if chapter == 3:
            view.choose("stage", "methods")
            view.sync_widgets()
        QApplication.processEvents()
        main = view.action_buttons[main_key]
        assert main.objectName() == "PrimaryAction" and main.isVisibleTo(window)
        assert main.minimumHeight() >= 48 and main.sizeHint().width() >= 120 and main.fontInfo().pointSizeF() >= 13
        for key in others:
            other = view.action_buttons[key]
            if other.isVisibleTo(window):
                assert other.objectName() in ("ToolChip", "PlotAction")
                assert 34 <= other.minimumHeight() < main.minimumHeight()

def test_the_root_lab_slider_builds_the_step_and_keeps_its_progress(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

    from numerical_fundamentals.gui import style
    window.select_chapter(2)
    QApplication.processEvents()
    view = window.page_view.labs["roots.overview"]
    slider = view.sliders["pos"]
    assert (view.state.method, view.state.x0, view.state.k) == ("newton", 3.0, 0)
    assert view.lead.text() == "The tangent points to the next guess." and not view.reset_button.isVisibleTo(window)
    assert slider.isVisibleTo(window) and slider.objectName() == "LabScrub" and slider.height() >= 24
    assert slider.maximum() == view.state.count - 1 and view.action_buttons["compare"].isVisibleTo(window)
    assert "next" not in view.action_buttons and "restart" not in view.action_buttons      # no buttons that advance
    view.pace = 0.0                                                                  # the frames, without their pauses
    slider.setValue(3)                                                               # the third stage of the first step
    assert (view.state.k, view.state.phase) == (0, 3)
    slider.setValue(slider.maximum())
    assert view.state.ended and view.state.k == 5 and view.action_buttons["play"].text() == "Replay"
    slider.setValue(5)
    assert (view.state.k, view.state.phase) == (1, 1) and view.action_buttons["play"].text() == "Animate"

    def played() -> None:
        for _ in range(5000):
            if view.motion is None:
                return
            QApplication.processEvents()
    view.action_buttons["play"].click()                                              # plays from the slider's place
    if style.motion_allowed():
        assert view.motion == "run" and view.action_buttons["play"].text() == "Pause"
        view.action_buttons["play"].click()                                          # Pause
        assert view.motion is None and view.action_buttons["play"].text() in ("Animate", "Replay")
        view.action_buttons["play"].click()
    played()
    assert view.state.ended and slider.value() == slider.maximum()                  # the slider followed the frames
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
    assert slider.value() == slider.maximum() - 1
    view.choices["method"].button(0).click()                                         # Fixed point: its own place and range
    assert (view.state.method, view.state.x0, view.state.index) == ("fixed", 3.0, 0)
    assert slider.value() == 0 and slider.maximum() == view.state.count - 1
    assert view.lead.text() == "Use the result as the new input."
    view.action_buttons["why"].click()
    assert window.page_view.page.name == "fixed_point"
    window.topic_list.select("overview")
    view = window.page_view.labs["roots.overview"]
    assert (view.state.method, view.state.x0) == ("fixed", 3.0)
    assert view.settings["pos_newton"] > 0                                           # progress kept across pages
    view.action_buttons["compare"].click()
    QApplication.processEvents()
    assert view.state.compare and not view.sliders["pos"].isVisibleTo(window) and not view.action_buttons["play"].isVisibleTo(window)
    window.change_language("pt_BR")
    view = window.page_view.labs["roots.overview"]
    assert view.state.compare and view.action_buttons["compare"].text() == "Comparar métodos"
    view.action_buttons["compare"].click()
    assert view.action_buttons["play"].text() == "Animar" and view.lead.text() == "Use o resultado como nova entrada."

# ------------------------------------------------------------------------------ the Linear systems chapter
def test_the_linear_systems_chapter_has_three_fundamentals_and_its_fea_page(window):
    from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(3)
    assert [k for k in _design_entries(window) if k] == [TopicList.OVERVIEW, "lu_factorization", "cholesky", "conditioning", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert "01   LU with pivoting" in texts and "02   Cholesky" in texts and "03   Conditioning" in texts
    assert not any("Elimination" in t or "Compare" in t for t in texts)          # elimination is an experiment of the lab
    assert isinstance(window.page_view, OverviewView) and set(window.page_view.labs) == {"linear.overview"}
    assert [card.page for card in window.page_view.cards] == ["lu_factorization", "cholesky", "conditioning"]
    pages = {"lu_factorization": {"linear.pivoting"}, "cholesky": {"linear.cholesky"},
             "conditioning": {"linear.sensitivity", "linear.hilbert"}}
    for page, labs in pages.items():
        window.topic_list.select("overview")
        card = next(c for c in window.page_view.cards if c.page == page)
        card.clicked.emit(card.page)
        assert isinstance(window.page_view, DocumentView) and window.page_view.page.name == page
        assert set(window.page_view.labs) == labs
        window.page_view.code_requested.emit(page, window.page_view.title)
        assert not window.details.isHidden() and "def " in window.details.source.toPlainText()
    assert "def singular_values" in window.details.source.toPlainText() and "linalg" not in window.details.source.toPlainText()
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"linear.bar"}

def test_the_linear_lab_goes_through_its_three_stages(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication, QLabel
    window.select_chapter(3)
    window.show()
    view = window.page_view.labs["linear.overview"]
    titles = [label.text() for label in window.page_view.findChildren(QLabel) if label.objectName() == "LabTitle"]
    assert titles == ["Linear systems laboratory"]

    def shown(widgets: dict) -> list[str]:
        QApplication.processEvents()                                           # a page just built shows its widgets
        return [key for key, widget in widgets.items() if widget.isVisibleTo(window)]

    def values() -> list[str]:
        QApplication.processEvents()                                           # the strip's new labels are shown, the old ones gone
        return [label.text() for label in view.strip.findChildren(QLabel) if label.objectName() == "MetricValue" and label.isVisibleTo(window)]
    assert view.state.stage == "understand" and shown(view.groups) == ["stage", "b1", "b2"]      # only the controls of this stage
    assert shown(view.action_buttons) == ["restore", "data", "quality"] and not view.reset_button.isVisibleTo(window)
    assert view.extras.parentWidget() is not view                              # the secondary commands, beside the title
    view.sliders["b1"].setValue(view.sliders["b1"].value() + 10)               # b1 = 2: a line moved without the mouse
    assert view.state.b.tolist() == [2.0, 1.5] and view.shown["b1"].text() == "2.00"
    view.choices["stage"].button(1).click()                                    # explore the methods: elimination first
    assert shown(view.groups) == ["stage", "method"] and shown(view.action_buttons) == ["next", "restore"]
    assert view.action_buttons["next"].text() == "Eliminate x from E₂" and view.state.b.tolist() == [2.0, 1.5]

    view.pace = 0.0                                                            # the frames, without their pauses

    def played() -> None:
        import time
        deadline = time.monotonic() + 20
        while view.motion is not None and time.monotonic() < deadline:
            QApplication.processEvents()
    view.action_buttons["next"].click()
    played()
    assert (view.state.step, view.state.phase) == (1, 0) and view.action_buttons["next"].text() == "Identify y"
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier))
    assert view.state.step == 2
    view.choices["method"].button(1).click()                                   # LU with pivoting, on the same system
    assert view.state.method == "lu" and view.action_buttons["next"].text() == "Factor" and "why" in shown(view.action_buttons)
    for label in ("Solve Ly = Pb", "Solve Ux = y"):
        view.action_buttons["next"].click()
        played()
        assert view.action_buttons["next"].text() == label
    view.action_buttons["next"].click()
    played()
    assert view.state.ended and shown(view.groups) == ["stage", "method", "b1", "b2"] and "next" not in shown(view.action_buttons)
    view.sliders["b2"].setValue(view.sliders["b2"].value() + 4)
    assert (view.state.factorizations, view.state.solved) == (1, 2) and view.note.text().startswith("Same matrix. Same factors.")
    assert values() == ["1", "2"]
    view.action_buttons["why"].click()                                         # why swap rows? -> the LU page
    assert window.page_view.page.name == "lu_factorization"
    window.topic_list.select("overview")
    view = window.page_view.labs["linear.overview"]
    assert (view.state.method, view.state.step, view.state.b.tolist()) == ("lu", 3, [2.0, 1.7])    # the state was kept
    view.choices["stage"].button(2).click()                                    # assess: the controlled experiment
    assert shown(view.groups) == ["stage", "eps", "delta"]
    assert shown(view.action_buttons) == ["less", "more", "restore", "quality", "fit"]
    view.action_buttons["more"].click()
    assert view.state.eps == 0.01 and values() == ["0.1%", "19.9%", "199"]
    view.sliders["delta"].setValue(view.sliders["delta"].value() + 3)          # 1%: the perturbed solution leaves the window
    def on_the_plot() -> list[str]:
        return [text.get_text() for text in view.plot.figure.axes[0].texts]
    assert any("is outside the window" in text for text in on_the_plot()) and view.alert.isHidden()
    view.action_buttons["fit"].click()
    assert "Window ×2 wider around x*" in on_the_plot() and view.action_buttons["fit"].isChecked()
    view.action_buttons["restore"].click()
    assert (view.state.eps, view.state.delta, view.state.fit) == (0.5, 1e-3, False)
    view.choices["stage"].button(0).click()
    assert view.state.b.tolist() == [2.0, 1.7]                                 # the first stages kept their system
    window.change_language("pt_BR")
    view = window.page_view.labs["linear.overview"]
    assert view.state.b.tolist() == [2.0, 1.7] and view.note.text() == "O encontro das retas é a solução do sistema."
    assert [b.text() for b in view.choices["stage"].buttons()] == ["Entender o sistema", "Explorar os métodos", "Avaliar a solução"]

def test_the_pivoting_lab_steps_with_its_commands_under_the_figure(window):
    window.select_chapter(3)
    window.topic_list.select("lu_factorization")
    view = window.page_view.labs["linear.pivoting"]
    assert view.plot.maximumHeight() == view.plot.minimumHeight()               # a sheet of matrices keeps its height
    assert view.action_buttons["next"].text() == "Choose the pivot" and not view.action_buttons["back"].isEnabled()
    labels = []
    while view.action_buttons["next"].isEnabled():
        labels.append(view.action_buttons["next"].text())
        view.action_buttons["next"].click()
    assert labels[1] == "Swap the rows" and labels[-1] == "Solve Ux = y" and view.action_buttons["next"].text() == "Solved"
    assert view.state.x.tolist() == [1.0, 1.0] and view.action_buttons["other"].isEnabled()
    view.action_buttons["other"].click()
    assert view.state.solved == 2 and "1 factorization, 2 right-hand sides solved" in view.note.text()
    view.choices["example"].button(1).click()                                   # the tiny pivot, back at its first action
    assert view.state.step == 0 and view.state.example == "tiny"
    view.checks["partial"].setChecked(False)
    view.settings = view.settings | {"step": 99}
    view.refresh()
    assert view.state.x.tolist() == [0.0, 1.0] and "the trouble came from the algorithm" in view.note.text()

@pytest.mark.parametrize("chapter", sorted(CHAPTER_DESIGNS))
def test_the_overview_cards_stack_in_a_narrow_window_instead_of_being_clipped(window, chapter):
    import time

    from PySide6.QtWidgets import QApplication, QBoxLayout

    def settled(width: int, height: int):
        window.resize(width, height)
        deadline = time.monotonic() + 0.4                                      # the page fits itself after the resize
        while time.monotonic() < deadline:
            QApplication.processEvents()
        page = window.page_view
        patience = time.monotonic() + 3.0                                      # a scroll bar that appears last (a loaded
        while page.body.width() > page.viewport().width() and time.monotonic() < patience:   # machine) shrinks the viewport
            QApplication.processEvents()
        return page
    window.change_language("pt_BR")                                            # the longer words
    window.select_chapter(chapter)
    window.show()
    page = settled(1000, 700)
    assert page.body.width() <= page.viewport().width()                        # nothing beyond the right edge
    if chapter == 3:                                                           # three cards with long titles: one per row
        assert page.cards_layout.direction() == QBoxLayout.TopToBottom
    page = settled(1500, 900)
    assert page.cards_layout.direction() == QBoxLayout.LeftToRight and page.body.width() <= page.viewport().width()
# ------------------------------------------------------------------------------ a redesigned chapter (Least squares)
def test_the_least_squares_chapter_has_three_fundamentals_and_its_fea_page(window):
    from PySide6.QtWidgets import QLabel
    from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(4)
    assert [k for k in _design_entries(window) if k] == [TopicList.OVERVIEW, "discrete", "continuous", "orthogonal_basis", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert {"01   Fitting points", "02   Approximating functions", "03   Orthogonal bases"} <= set(texts)
    assert not any("Compare" in t or "Gram" in t or "QR" in t for t in texts)          # they live inside the three pages
    assert isinstance(window.page_view, OverviewView) and set(window.page_view.labs) == {"least_squares.overview"}
    titles = [label.text() for label in window.page_view.findChildren(QLabel) if label.objectName() == "PageTitle"]
    assert titles == ["Least squares and orthogonal bases"]                            # the Overview's own title
    assert window.chapter_actions[4].text().endswith("Least squares")                  # the bar keeps the short name
    cards = window.page_view.cards
    assert [card.page for card in cards] == ["discrete", "continuous", "orthogonal_basis"]
    cards[2].clicked.emit(cards[2].page)
    assert isinstance(window.page_view, DocumentView) and window.page_view.page.name == "orthogonal_basis"
    assert set(window.page_view.labs) == {"least_squares.coupling", "least_squares.enlarge"}
    window.page_view.code_requested.emit("orthogonal_basis", window.page_view.title)
    assert "def orthogonal_coefficients" in window.details.source.toPlainText()
    window.topic_list.select("discrete")
    assert set(window.page_view.labs) == {"least_squares.fitting"} and "<tr" in window.page_view.labs["least_squares.fitting"].table.text()
    window.topic_list.select("continuous")
    assert set(window.page_view.labs) == {"least_squares.sampling"}
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"least_squares.recovery"}

def test_the_approximation_lab_is_moved_by_sliders_and_keeps_its_state(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication
    window.select_chapter(4)
    view = window.page_view.labs["least_squares.overview"]
    assert view.state.mode == "points" and (view.state.a, view.state.b) == (0.0, 1.0)
    assert not view.groups["a"].isHidden() and not view.groups["b"].isHidden()
    assert all(view.groups[key].isHidden() for key in ("t", "side", "c0", "c1", "q"))    # never every control at once
    assert all(slider.focusPolicy() != Qt.NoFocus for slider in view.sliders.values())    # the keyboard reaches the sliders
    view.sliders["a"].setValue(view.sliders["a"].value() + 10)                            # at once: line, residuals, sum
    assert view.state.a == 0.1 and view.shown["a"].text() == "a = 0.10" and view.state.S == pytest.approx(0.3869)
    assert not view.action_buttons["best_fit"].isHidden() and view.action_buttons["best_approximation"].isHidden()
    view.action_buttons["best_fit"].click()
    assert view.state.a == pytest.approx(-0.17) and view.control("a").values[view.sliders["a"].value()] == -0.17
    view.choices["mode"].button(1).click()                                                # the second mode: the line stays
    assert view.state.mode == "function" and view.state.a == pytest.approx(-0.17) and not view.state.optimal
    view.action_buttons["best_approximation"].click()
    assert view.state.E == pytest.approx(1 / 180) and view.shown["a"].text() == "a = −0.1667"   # between two slider values
    view.sliders["b"].setValue(view.sliders["b"].value() - 20)                            # and it can still be moved
    assert view.state.b == 0.8 and view.state.a == pytest.approx(-1 / 6)
    view.choices["mode"].button(2).click()
    curve = view.state.curve
    assert not view.groups["t"].isHidden() and view.groups["a"].isHidden()
    view.sliders["t"].setValue(20)                                                        # canonical -> orthogonal
    assert view.state.t == 1.0 and view.state.curve == pytest.approx(curve, abs=1e-15) and view.shown["t"].text() == "φ₁ = 2x − 1"
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
    assert view.state.t == 0.95
    view.action_buttons["coefficients"].click()
    assert view.state.experiment == "coefficients" and view.groups["t"].isHidden() and not view.groups["c0"].isHidden()
    assert view.state.curve == pytest.approx(curve, abs=1e-15) and view.choices["side"].checkedId() == 1
    view.action_buttons["extend"].click()
    assert not view.action_buttons["coefficients"].isChecked() and not view.groups["q"].isHidden() and view.groups["c0"].isHidden()
    view.sliders["q"].setValue(10)
    assert view.state.share == 0.5 and view.state.E == pytest.approx(0.25 / 180)
    window.topic_list.select("orthogonal_basis")                                          # a subpage and back: nothing restored
    window.topic_list.select("overview")
    view = window.page_view.labs["least_squares.overview"]
    assert (view.state.mode, view.state.experiment, view.state.share) == ("basis", "extend", 0.5)
    assert (view.state.a, view.state.b) == pytest.approx((-1 / 6, 0.8)) and view.action_buttons["extend"].isChecked()
    window.change_language("pt_BR")
    view = window.page_view.labs["least_squares.overview"]
    assert view.state.share == 0.5 and view.action_buttons["extend"].text() == "Acrescentar φ₂"
    view.action_buttons["extend"].click()
    assert view.state.curve == pytest.approx(curve, abs=1e-15)                            # the line explored was kept
    view.reset()
    assert (view.state.mode, view.state.a, view.state.b) == ("points", 0.0, 1.0)

def test_the_pages_of_least_squares_keep_their_laboratories(window):
    window.select_chapter(4)
    window.topic_list.select("continuous")
    view = window.page_view.labs["least_squares.sampling"]
    assert view.state.count == 5 and [b.text() for b in view.shortcuts["count"]] == ["5", "10", "20", "40"]
    view.shortcuts["count"][2].click()
    view.choices["line"].button(2).click()
    assert (view.state.count, view.state.line) == (20, "each")
    window.topic_list.select("fea")
    recovery = window.page_view.labs["least_squares.recovery"]
    recovery.choices["weights"].button(1).click()
    assert recovery.state.weights[0] == 1.0 and "<tr" in recovery.table.text()
    window.topic_list.select("continuous")
    assert (window.page_view.labs["least_squares.sampling"].state.count, window.page_view.labs["least_squares.sampling"].state.line) == (20, "each")
    window.topic_list.select("fea")
    assert window.page_view.labs["least_squares.recovery"].state.weights[0] == 1.0

# ------------------------------------------------------------------------------ a redesigned chapter (Ordinary differential equations)
def test_the_ode_chapter_has_three_fundamentals_and_its_fea_page(window):
    from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
    from numerical_fundamentals.gui.widgets import TopicList
    window.select_chapter(7)
    assert [k for k in _design_entries(window) if k] == [TopicList.OVERVIEW, "euler", "runge_kutta", "stability", TopicList.FEA]
    texts = [window.topic_list.item(row).text() for row in range(window.topic_list.count())]
    assert {"01   Euler's method", "02   Runge-Kutta methods", "03   Accuracy and stability"} <= set(texts)
    assert not any("Compare" in t or "Heun" in t for t in texts)                       # Heun lives inside Runge-Kutta
    assert isinstance(window.page_view, OverviewView) and set(window.page_view.labs) == {"ode.overview"}
    cards = window.page_view.cards
    assert [card.page for card in cards] == ["euler", "runge_kutta", "stability"]
    cards[1].clicked.emit(cards[1].page)
    assert isinstance(window.page_view, DocumentView) and set(window.page_view.labs) == {"ode.slopes", "ode.order"}
    window.page_view.code_requested.emit("runge_kutta", window.page_view.title)
    assert "def runge_kutta4_step" in window.details.source.toPlainText() and "def heun_step" in window.details.source.toPlainText()
    window.topic_list.select("euler")
    assert set(window.page_view.labs) == {"ode.refinement"}
    window.topic_list.select("stability")
    assert set(window.page_view.labs) == {"ode.stability"}
    window.page_view.code_requested.emit("stability", window.page_view.title)
    assert "def implicit_euler_step" in window.details.source.toPlainText()
    window.topic_list.select("overview")
    window.page_view.fea_link.click()
    assert window.page_view.page.name == "fea" and set(window.page_view.labs) == {"ode.oscillator"}

def test_the_evolution_lab_is_moved_by_sliders_and_keeps_its_state(window):
    from matplotlib.backend_bases import MouseEvent
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

    def click_legend(view, row: int) -> None:
        """A press and a release on the name of the legend in `row` (0 the reference, 1 Euler, 2 RK4)."""
        area = view.plot.figure.axes[0].get_legend().get_window_extent(view.plot.canvas.get_renderer())
        x, y = (area.x0 + area.x1) / 2, area.y1 - area.height * (row + 0.5) / 3
        event = MouseEvent("button_press_event", view.plot.canvas, x, y, button=1)
        view.on_press(event)
        view.on_release(event)

    window.select_chapter(7)
    view = window.page_view.labs["ode.overview"]
    assert (view.state.focus, view.state.selected.rate, view.state.selected.N) == ("", 1.0, 8)
    assert [r.method for r in view.state.active] == ["euler", "rk4"]
    assert not view.groups["N"].isHidden() and not view.groups["rate"].isHidden()
    assert "method" not in view.groups and "compare" not in view.action_buttons            # a click on a curve chooses the method
    assert view.groups["watch"].isHidden() and view.groups["stage"].isHidden()             # the inspector starts closed
    assert not view.action_buttons["inspect"].isChecked()
    assert view.action_buttons["fit"].objectName() == "Quiet" and view.action_buttons["accuracy"].objectName() == "Quiet"
    assert view.action_buttons["inspect"].objectName() == "PlotAction"                      # the one command that changes the view
    assert view.shown["N"].text() == "h = 0.5  ·  N = 8" and view.shown["rate"].text() == "λ = 1"
    assert all(slider.focusPolicy() != Qt.NoFocus for slider in view.sliders.values())     # the keyboard reaches the sliders
    view.sliders["N"].setValue(view.sliders["N"].value() + 1)                             # a larger step, at once
    assert view.state.selected.N == 6 and view.shown["N"].text() == "h = 2/3 ≈ 0.667  ·  N = 6"
    view.sliders["rate"].setValue(view.sliders["rate"].maximum())                         # lambda = 4: the stability preset by hand
    assert view.state.selected.behaviour == "growth" and not view.alert.isHidden() and "outside the window" in view.alert.text()
    view.action_buttons["fit"].click()
    assert view.state.fit and view.alert.property("kind") == "info" and view.alert.text() == "Scale fitted to the trajectory"
    assert "Euler grows although the reference decays" in view.note.text()               # both methods read together
    click_legend(view, 2)                                                                 # RK4: lambda, h and the scale are kept
    assert (view.state.method, view.state.focus, view.state.selected.rate, view.state.selected.N, view.state.fit) == ("rk4", "rk4", 4.0, 6, True)
    assert view.state.selected.evaluations == 24 and "Stability does not guarantee accuracy" in view.note.text()
    click_legend(view, 2)                                                                 # the same name again: both
    assert view.state.both and len(view.state.active) == 2
    click_legend(view, 2)
    view.action_buttons["inspect"].click()                                                # the step of the method examined
    assert view.state.inspect and view.state.focus == "rk4"
    assert not view.groups["watch"].isHidden() and not view.groups["stage"].isHidden() and view.sliders["watch"].maximum() == 5
    view.sliders["watch"].setValue(4)
    view.choices["stage"].button(2).click()                                               # k3
    assert (view.state.watch, view.state.stage) == (4, 3) and "same instant as k₂" in view.note.text()
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
    assert view.state.watch == 3                                                          # the arrows move the observed step
    view.sliders["N"].setValue(view.sliders["N"].value() - 1)                             # N = 8: the same instant, another step
    assert view.state.selected.N == 8 and view.state.watch == 4 and view.sliders["watch"].maximum() == 7
    click_legend(view, 1)                                                                 # Euler has no stages to choose
    assert view.state.focus == "euler" and view.groups["stage"].isHidden()
    assert view.note.text() == "Euler keeps the initial slope during this advance."
    window.topic_list.select("stability")                                                 # a subpage and back: nothing restored
    page = window.page_view.labs["ode.stability"]
    page.checks["implicit"].setChecked(True)
    assert len(page.state.runs) == 3
    window.topic_list.select("overview")
    view = window.page_view.labs["ode.overview"]
    assert (view.state.focus, view.state.selected.rate, view.state.selected.N) == ("euler", 4.0, 8)
    assert (view.state.inspect, view.state.watch, view.state.fit, view.settings["stage"]) == (True, 4, True, 3)
    window.change_language("pt_BR")
    view = window.page_view.labs["ode.overview"]
    assert (view.state.inspect, view.state.watch) == (True, 4) and view.action_buttons["inspect"].text() == "Examinar um passo"
    assert view.note.text() == "Euler mantém a inclinação inicial durante este avanço."
    window.topic_list.select("stability")
    assert len(window.page_view.labs["ode.stability"].state.runs) == 3                     # its own lab, its own state
    window.topic_list.select("overview")
    view = window.page_view.labs["ode.overview"]
    view.action_buttons["accuracy"].click()                                               # a preset only sets the same controls
    assert (view.state.selected.rate, view.state.selected.N, view.state.inspect) == (1.0, 8, True)
    view.reset()
    assert (view.state.focus, view.state.selected.N, view.state.inspect, view.state.fit) == ("", 8, False, False)
