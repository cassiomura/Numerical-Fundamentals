# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_gui.py
# ==============================================================================
import pytest

pytest.importorskip("PySide6")

from numerical_fundamentals.cases import CHAPTERS, load_topics
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.core import CORE_CARDS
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
    topics = load_topics(2)
    view.show_card(CORE_CARDS[2], "Chapter 1", {t.name: t.title for t in topics}, style.THEME.text, tuple(t.name for t in topics))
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
    from numerical_fundamentals.gui.main_window import OUTPUT_EXPLORER, PAGE_TOPIC
    for chapter in CHAPTERS:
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
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    window.topic_list.select("newton")
    window.code_button.click()
    assert not window.details.isHidden() and window.details.kind == "code"
    assert "x_new = x - f(x) / df(x)" in window.details.source.toPlainText()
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
    window.select_chapter(2)
    window.topic_list.select("newton")
    blocks = [window.hero.itemAt(i).widget() for i in range(window.hero.count())]
    block = next(b for b in blocks if isinstance(b, PrincipleBlock))
    texts = [label.text() for label in block.findChildren(QLabel) if label.objectName() == "CoreGoal"]
    assert any("Next" in text and "Legendre" in text for text in texts)

def test_overview_links_and_pictures_open_topics(window):
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    from numerical_fundamentals.gui.widgets import Illustration
    window.core_view.topic_requested.emit("newton_system")
    assert window.topic is not None and window.topic.name == "newton_system"
    assert not window.topic_picture.isHidden() and window.topic_picture.topic == "newton_system"
    window.topic_list.select(window.topic_list.OVERVIEW)
    tiles = [tile for tile in window.core_view.findChildren(Illustration) if tile.isVisibleTo(window.core_view)]
    assert [tile.topic for tile in tiles] == [t.name for t in window.topics]
    tiles[0].clicked.emit(tiles[0].topic)
    assert window.topic.name == tiles[0].topic

def test_compare_views(window):
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    from numerical_fundamentals.gui.main_window import PAGE_COMPARE
    from numerical_fundamentals.gui.widgets import BookTable, PlotCanvas, TopicList
    window.topic_list.select(TopicList.COMPARE)
    assert window.stack.currentIndex() == PAGE_COMPARE and window.compare_tabs.count() == 3
    robustness = window.compare_tabs.widget(2)
    assert window.compare_tabs.tabText(2) == "Robustness"
    assert robustness.findChildren(BookTable) and not robustness.findChildren(PlotCanvas)

def test_theory_and_note(window):
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    from numerical_fundamentals.gui.widgets import Illustration
    window.topic_list.select("fixed_point")
    window.show_theory("iteration")
    assert not window.details.isHidden() and window.details.kind == "theory"
    assert not window.details.findChildren(Illustration)       # the topic's picture already stands beside the equations
    window.run()
    window.show_note()
    assert window.details.title.text() == "Verified"

def test_the_details_panel_opens_with_a_width(window, qt_app):
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    window.show()
    window.topic_list.select("fixed_point")
    window.show_theory("iteration")
    qt_app.processEvents()
    assert window.splitter.sizes()[2] > 0

def test_another_entry_closes_the_details(window):
    window.select_chapter(2)                                                    # roots of equations, chapter 2 of the story
    window.topic_list.select("fixed_point")
    window.show_theory("iteration")
    window.topic_list.select("newton")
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

def test_the_trapezoid_view_answers_the_slider_and_the_mouse(window):
    from matplotlib.backend_bases import MouseEvent
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    window.select_chapter(6)
    window.topic_list.select("newton_cotes")
    explorer = window.explorer
    slider = explorer.sliders["n"]
    assert explorer.settings["n"] == 8 and explorer.state.n == 8                   # the book's example first
    assert f"{explorer.state.total:.10f}" in explorer.readout_labels[1][1].text()
    slider.setValue(2)                                                             # n = 3 (the slider's index)
    assert explorer.state.n == 3 and "3 trapezoids" in explorer.readout_labels[1][0].text()
    ax = explorer.plot.figure.axes[0]
    x, y = ax.transData.transform((8.0, 0.4))                                      # inside the second of three
    explorer.on_move(MouseEvent("motion_notify_event", explorer.plot.canvas, x, y))
    assert explorer.hovered == 1 and explorer.chosen.text() == f"{explorer.state.areas[1]:.8f}"
    explorer.set_hovered(None)
    assert explorer.detail.isHidden()
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier))   # the arrows move the slider
    assert explorer.state.n == 4
    window.topic_list.select(window.topic_list.OVERVIEW)
    assert window.explorer is None

def test_the_overview_of_linear_systems_has_the_direct_and_iterative_note(window):
    from PySide6.QtWidgets import QLabel
    window.select_chapter(3)
    window.topic_list.select(window.topic_list.OVERVIEW)
    texts = [label.text() for label in window.core_view.findChildren(QLabel)]
    assert "Direct and iterative solvers" in texts
    assert any("PCG" in text for text in texts)

