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
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.results import Column, IterationTable

from conftest import TRANSLATED_CHAPTERS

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
    topics = load_topics(3)                                                    # an older chapter: linear systems
    view.show_card(CORE_CARDS[3], "Chapter 1", {t.name: t.title for t in topics}, style.THEME.text, tuple(t.name for t in topics))
    assert view.column.layout().count() > 10

def test_every_illustration_renders_as_a_picture(qt_app):
    from numerical_fundamentals.gui.widgets import TILE_SIZE, illustration_pixmap
    from numerical_fundamentals.illustrations import ILLUSTRATIONS
    for topic in ILLUSTRATIONS:
        assert not illustration_pixmap(topic, TILE_SIZE.width(), TILE_SIZE.height()).isNull(), topic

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
    yield w
    w.close()

def test_opens_on_the_overview_of_the_first_chapter(window):
    from numerical_fundamentals.gui.main_window import PAGE_OVERVIEW
    assert window.chapter == 3 and window.stack.currentIndex() == PAGE_OVERVIEW      # Linear systems, chapter 1 of the story
    assert list(window.chapter_actions) == [3, 2, 4, 5, 6, 7]
    assert window.chapter_actions[3].text().startswith("1  Linear systems")

def test_the_column_lists_overview_topics_and_compare(window):
    from numerical_fundamentals.gui.widgets import TopicList
    keys = [window.topic_list.key(window.topic_list.item(row)) for row in range(window.topic_list.count())]
    assert keys[1] == TopicList.OVERVIEW and keys[-1] == TopicList.COMPARE
    assert [k for k in keys if k not in (None, TopicList.OVERVIEW, TopicList.COMPARE)] == [t.name for t in load_topics(3)]

def test_every_example_of_every_topic_opens_its_interactive_view(window):
    from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
    from numerical_fundamentals.gui.main_window import OUTPUT_EXPLORER, PAGE_TOPIC
    for chapter in CHAPTERS:
        if chapter in CHAPTER_DESIGNS:                    # its pages: test_a_redesigned_chapter_* below
            continue
        window.select_chapter(chapter)
        for topic in window.topics:
            window.topic_list.select(topic.name)
            assert window.stack.currentIndex() == PAGE_TOPIC and window.topic is topic
            if topic.planned:
                assert window.case is None and not window.planned_label.isHidden()
                continue
            for case in window.examples:
                window.open_example(case)
                assert window.explorer is not None, case.name                   # every topic is interactive
                assert window.output.currentIndex() == OUTPUT_EXPLORER and window.run_button.isHidden()
                assert not window.note_badge.isHidden()

def test_the_code_button_shows_the_core_that_runs(window):
    window.select_chapter(3)                                                    # an older page: linear systems
    window.topic_list.select("lu_factorization")
    window.code_button.click()
    assert not window.details.isHidden() and window.details.kind == "code"
    assert "L[i, k] = U[i, k] / U[k, k]" in window.details.source.toPlainText()
    assert '"""' not in window.details.source.toPlainText()                    # the code explains itself: no docstring
    window.details.mark_part(window.details.parts[0])
    assert window.details.source.extraSelections()
    window.select_chapter(3)
    window.topic_list.select("conditioning")
    window.code_button.click()
    assert "def condition_number" in window.details.source.toPlainText()     # the topic's own code, not elimination's

def test_the_topic_page_shows_where_the_topic_leads(window):
    from PySide6.QtWidgets import QLabel
    from numerical_fundamentals.gui.widgets import PrincipleBlock
    window.select_chapter(3)
    window.topic_list.select("cholesky")
    blocks = [window.hero.itemAt(i).widget() for i in range(window.hero.count())]
    block = next(b for b in blocks if isinstance(b, PrincipleBlock))
    texts = [label.text() for label in block.findChildren(QLabel) if label.objectName() == "CoreGoal"]
    assert any("Next" in text and "least squares" in text for text in texts)

def test_overview_links_and_pictures_open_topics(window):
    window.select_chapter(3)                                                    # an older page: linear systems
    from numerical_fundamentals.gui.widgets import Illustration
    window.core_view.topic_requested.emit("conditioning")
    assert window.topic is not None and window.topic.name == "conditioning"
    assert not window.topic_picture.isHidden() and window.topic_picture.topic == "conditioning"
    window.topic_list.select(window.topic_list.OVERVIEW)
    tiles = [tile for tile in window.core_view.findChildren(Illustration) if tile.isVisibleTo(window.core_view)]
    assert [tile.topic for tile in tiles] == [t.name for t in window.topics]
    tiles[0].clicked.emit(tiles[0].topic)
    assert window.topic.name == tiles[0].topic

def test_compare_views(window):
    window.select_chapter(3)                                                    # an older page: linear systems
    from numerical_fundamentals.gui.main_window import PAGE_COMPARE
    from numerical_fundamentals.gui.widgets import BookTable, PlotCanvas, TopicList
    window.topic_list.select(TopicList.COMPARE)
    assert window.stack.currentIndex() == PAGE_COMPARE and window.compare_tabs.count() == 2
    robustness = window.compare_tabs.widget(1)
    assert window.compare_tabs.tabText(1) == "Robustness"
    assert robustness.findChildren(BookTable) and not robustness.findChildren(PlotCanvas)

def test_theory_and_note(window):
    window.select_chapter(3)                                                    # an older page: linear systems
    from numerical_fundamentals.gui.widgets import Illustration
    window.topic_list.select("cholesky")
    window.show_theory("cholesky")
    assert not window.details.isHidden() and window.details.kind == "theory"
    assert not window.details.findChildren(Illustration)       # the topic's picture already stands beside the equations
    window.run()
    window.show_note()
    assert window.details.title.text() == "Verified"

def test_the_details_panel_opens_with_a_width(window, qt_app):
    window.select_chapter(3)                                                    # an older page: linear systems
    window.show()
    window.topic_list.select("cholesky")
    window.show_theory("cholesky")
    qt_app.processEvents()
    assert window.splitter.sizes()[2] > 0

def test_another_entry_closes_the_details(window):
    window.select_chapter(3)                                                    # an older page: linear systems
    window.topic_list.select("cholesky")
    window.show_theory("cholesky")
    window.topic_list.select("conditioning")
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
    w.select_chapter(2)                                                      # the window opens on chapter 3, absent here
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

def test_the_overview_of_linear_systems_has_the_direct_and_iterative_note(window):
    from PySide6.QtWidgets import QLabel
    window.select_chapter(3)
    window.topic_list.select(window.topic_list.OVERVIEW)
    texts = [label.text() for label in window.core_view.findChildren(QLabel)]
    assert "Direct and iterative solvers" in texts
    assert any("PCG" in text for text in texts)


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
    assert "Visão geral" in entries and "Comparar os métodos" in entries and any("Cholesky" in e for e in entries)
    assert "Capítulo 1: Sistemas lineares" in entries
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

def test_the_topic_and_the_variant_stay_when_the_language_changes(window):
    window.topic_list.select("cholesky")
    free = next(c for c in window.examples if c.name == "Cholesky_free_ends")
    window.open_example(free)
    window.change_language("pt_BR")
    assert window.topic.name == "cholesky" and window.case.name == "Cholesky_free_ends"
    assert window.example_box.currentText() == "Variante: Linhas que somam zero: uma matriz singular"
    assert window.method_heading.label.text() == "Método: Cholesky, A = LLᵀ"
    assert window.view_title.title.text() == "Cholesky: A = LLᵀ"
    assert "Linhas que somam zero" in window.view_title.subtitle.text()
    assert window.explorer is not None and "solução única" in window.explorer.note.text()      # the note of the explorer, in Portuguese

@pytest.mark.parametrize("chapter", [c for c in TRANSLATED_CHAPTERS if c not in CHAPTER_DESIGNS])
def test_every_page_of_a_translated_chapter_reads_in_portuguese(window, chapter):
    """Every page, example, theory, code and note of the chapter: no key shown instead of a text, none of the English
    sentences of the interface left."""
    import re
    from numerical_fundamentals.gui.widgets import EquationRow, TopicList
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
    assert key == TopicList.COMPARE
    tabs = [window.compare_tabs.tabText(i) for i in range(window.compare_tabs.count())]
    assert tabs and not set(tabs) & {"Cost", "Robustness", "Convergence", "Conditioning", "Accuracy", "Stability", "Error"}, tabs

@pytest.mark.parametrize("chapter, topics", [
    (3, (("lu_factorization", "termos independentes"), ("cholesky", "colunas"), ("conditioning", "dígitos"))),
    (4, (("discrete", "resíduo"), ("continuous", "grau"), ("orthogonal_basis", "legendre"))),
    (7, (("euler", "passos"), ("runge_kutta", "passos")))])
def test_the_explorers_of_a_translated_chapter_speak_portuguese(window, chapter, topics):
    window.change_language("pt_BR")
    window.select_chapter(chapter)
    for topic, word in topics:
        window.topic_list.select(topic)
        view = window.explorer
        view.set_hovered(0)
        spoken = " ".join([view.note.text(), view.chosen_title.text(), view.chosen_detail.text(), view.exploration.hint_detail,
                           *(c.show(c.values[c.book]) for c in view.exploration.controls)]).lower()
        assert word in spoken, (topic, spoken)
        assert "[explorer" not in spoken

def test_the_picture_follows_the_language(qt_app):
    from numerical_fundamentals import i18n
    from numerical_fundamentals.gui.widgets import _illustration_pixmap, illustration_pixmap
    english = illustration_pixmap("conditioning", 360, 270)
    i18n.set_language("pt_BR")
    portuguese = illustration_pixmap("conditioning", 360, 270)
    assert english.toImage() != portuguese.toImage()
    assert _illustration_pixmap.cache_info().currsize >= 2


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
    window.select_chapter(3)                                             # a chapter not redesigned keeps its pages
    assert not window.view_title.isHidden() and TopicList.COMPARE in _design_entries(window)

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

@pytest.mark.parametrize("chapter", [2, 5, 6])
def test_every_redesigned_page_reads_in_portuguese(window, chapter):
    import re
    from PySide6.QtWidgets import QAbstractButton, QLabel
    window.change_language("pt_BR")
    window.select_chapter(chapter)
    left_over = re.compile(r"\[[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+\]")
    english = ("Overview", "Fundamentals", "FEA application", "Restore", "Fit to the curve", "Largest sampled error",
               "Observe", "Explain", "Python code", "Nodes", "Function evaluations", "Error against", "Trapezoids", "Gauss points",
               "Evaluations of f", "Reference", "Points m", "Exact integral", "Next iteration", "To the end", "Stopping test",
               "Iterations", "Tangent", "Load increments")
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

def test_the_root_lab_plays_steps_and_keeps_its_progress(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

    from numerical_fundamentals.gui import style
    window.select_chapter(2)
    view = window.page_view.labs["roots.overview"]
    assert (view.state.method, view.state.x0, view.state.k) == ("newton", 3.0, 0)
    assert view.lead.text() == "The tangent points to the next guess." and not view.reset_button.isVisibleTo(window)
    assert not view.action_buttons["restart"].isEnabled() and view.action_buttons["compare"].isVisibleTo(window)
    view.frame_timer.setInterval(1)

    def played() -> None:
        for _ in range(5000):
            if view.motion is None:
                return
            QApplication.processEvents()
    view.action_buttons["next"].click()
    played()
    assert (view.state.k, view.state.phase) == (1, 0)                                # one iteration, its stages played
    view.action_buttons["play"].click()
    if style.motion_allowed():
        assert view.motion == "run" and view.action_buttons["play"].text() == "Pause"
        view.action_buttons["play"].click()                                          # Pause
        assert view.motion is None and view.action_buttons["play"].text() == "Animate"
        view.action_buttons["play"].click()
    played()
    assert view.state.ended and view.state.k == 5 and not view.action_buttons["next"].isEnabled()
    QApplication.sendEvent(view.plot.canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
    assert view.state.k == 4
    view.choices["method"].button(0).click()                                         # Fixed point: its own progress
    assert (view.state.method, view.state.k, view.state.x0) == ("fixed", 0, 3.0)
    assert view.lead.text() == "Use the result as the new input."
    view.action_buttons["why"].click()
    assert window.page_view.page.name == "fixed_point"
    window.topic_list.select("overview")
    view = window.page_view.labs["roots.overview"]
    assert (view.state.method, view.state.x0, view.settings["k_newton"]) == ("fixed", 3.0, 4)    # progress kept
    view.action_buttons["compare"].click()
    assert view.state.compare and not view.action_buttons["next"].isVisibleTo(window)
    window.change_language("pt_BR")
    view = window.page_view.labs["roots.overview"]
    assert view.state.compare and view.action_buttons["compare"].text() == "Comparar métodos"
    view.action_buttons["compare"].click()
    assert view.action_buttons["next"].text() == "Próximo passo" and view.lead.text() == "Use o resultado como nova entrada."

