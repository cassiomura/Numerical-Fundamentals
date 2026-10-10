# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: main_window.py
# ==============================================================================
"""
The main window. The chapter bar on top; on the left the chapter's column
(Overview, its topics, Compare); in the centre the chosen page: the Overview
card (per topic its principle, then its picture), a topic page (its principle and
picture, the method with its numbered equations and a "Python code" button, the
example and Run, then the figure, the book's table and the result), or the
Compare views; on the right, opened by a "?", the details
panel (theory, code or note). The window only presents: everything is computed
by analysis.py, the same functions the tests and scripts use.

A redesigned chapter (gui/chapter_pages.CHAPTER_DESIGNS) shows instead its new
pages (gui/page_views.py): the Overview with the dominant laboratory and the
fundamentals cards, each fundamentals page, and its "FEA application" page; the
column groups them. The state of every laboratory (and the scroll of each page)
is kept while the reader moves between pages and languages.

The window opens on the cover (gui/cover.py), the map of the chapters: a tile opens its chapter, and the "Cover"
button at the left of the chapter bar comes back to it.
"""
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QTabWidget,
                               QToolBar, QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals import __version__
from numerical_fundamentals import i18n
from numerical_fundamentals.analysis import compare_chapter, run_case
from numerical_fundamentals.cases import CASES_DIR, CHAPTERS, Case, Topic, load_cases, load_topics, read_chapter
from numerical_fundamentals.figures import draw_case_view, draw_compare_view, step_count, views
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, FEA
from numerical_fundamentals.gui.code_notes import TOPIC_CODE
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.gui.cover import CoverView
from numerical_fundamentals.gui.explorer_views import explorer_for
from numerical_fundamentals.gui.equations import equation_numbers, method_equations, problem_equations, result_equations
from numerical_fundamentals.gui.summaries import bound_lines, hypothesis_lines, result_digits, result_lines
from numerical_fundamentals.gui.localize import (case_source, case_title, chapter_heading, chapter_title, code_of, core_card_of,
                                                 core_item_of, equation_of, method_title, note_of, page_text, theory_of, topic_of)
from numerical_fundamentals.gui.page_views import DocumentView, OverviewView
from numerical_fundamentals.gui.widgets import (TOPIC_PICTURE_SIZE, BookTable, CaseBox, CoreView, DetailsPanel, EquationRow,
                                                Illustration, NoteBadge, PlotCanvas, PrincipleBlock, SectionHeading, Stepper,
                                                TopicList, ViewTitleBar, clear_layout, formula_label, prose_label, repolish)
from numerical_fundamentals.i18n import LANGUAGES, get_text
from numerical_fundamentals.illustrations import ILLUSTRATIONS

PAGE_OVERVIEW, PAGE_TOPIC, PAGE_COMPARE, PAGE_DESIGN = 0, 1, 2, 3
OUTPUT_PLACEHOLDER, OUTPUT_RESULT, OUTPUT_EXPLORER = 0, 1, 2
TOPIC_LIST_WIDTH = 250
COVER_WORD_WIDTH = 1200        # pixels: in a narrower window the button back to the cover keeps only its icon
TOPIC_WIDTH = 1180             # pixels: the topic page's centred column (the Overview's is OVERVIEW_WIDTH)
TOPIC_SHARE = 0.45             # of the topic page's height, at most, for the idea above the output after Run
LANGUAGE_SETTING = "language"

def note_text(case: Case) -> str:
    return get_text(f"note.{case.note.kind}")

class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None, cases_root: Path = CASES_DIR):
        super().__init__()
        self.settings = settings or QSettings("Cassio Murakami", "Numerical Fundamentals")
        self.cases_root = Path(cases_root)
        self.theme = style.THEME
        self.chapter, self.cases, self.topics = next(iter(CHAPTERS)), [], []
        self.topic: Topic | None = None
        self.case: Case | None = None
        self.result, self.step = None, 0
        self.compare_cache: dict[int, tuple] = {}
        self.design = None                              # the chapter's new pages, when it has been redesigned
        self.page_view = None                           # the redesigned page on screen (OverviewView or DocumentView)
        self.page_key: str | None = None                # "<chapter>.<page>" of that page
        self.lab_states: dict[str, dict] = {}           # "<chapter>.<page>" -> {lab key: snapshot}: kept between visits
        self.scroll_states: dict[str, int] = {}
        saved = self.settings.value(LANGUAGE_SETTING, i18n.DEFAULT_LANGUAGE)
        i18n.set_language(saved if saved in LANGUAGES else i18n.DEFAULT_LANGUAGE)       # English until the reader chooses
        self.setWindowTitle(f"Numerical Fundamentals {__version__}")
        self.setWindowIcon(style.window_icon())
        self.build_toolbar()
        self.build_layout()
        self.build_status_bar()
        self.apply_theme()
        self.retranslate_static()
        self.show_cover()                               # the window opens on the map of the chapters
        self.resize(1500, 900)

    # ------------------------------------------------------------------ layout
    def build_toolbar(self) -> None:
        bar = QToolBar("Chapters", objectName="ModeBar", movable=False)
        self.addToolBar(bar)
        self.cover_action = QAction(style.window_icon(), "", self)      # back to the cover (gui/cover.py)
        self.cover_action.setShortcut("Alt+Home")
        self.cover_action.triggered.connect(lambda _checked=False: self.show_cover())
        bar.addAction(self.cover_action)
        self.cover_button = bar.widgetForAction(self.cover_action)
        group = QActionGroup(self)
        self.chapter_actions: dict[int, QAction] = {}
        for number in CHAPTERS:
            action = QAction("", self, checkable=True)
            action.triggered.connect(lambda _checked=False, n=number: self.select_chapter(n))
            group.addAction(action)
            bar.addAction(action)
            bar.widgetForAction(action).setObjectName("ChapterButton")
            self.chapter_actions[number] = action
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bar.addWidget(spacer)
        self.language_label = QLabel("", objectName="Muted")
        bar.addWidget(self.language_label)
        self.language_box = QComboBox(objectName="LanguageBox")
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.setCurrentIndex(self.language_box.findData(i18n.current_language()))
        self.language_box.activated.connect(lambda index: self.change_language(self.language_box.itemData(index)))
        bar.addWidget(self.language_box)

    def build_layout(self) -> None:
        self.topic_list = TopicList()
        self.topic_list.setMinimumWidth(TOPIC_LIST_WIDTH)
        self.topic_list.currentItemChanged.connect(lambda item, _previous: self.on_entry(self.topic_list.key(item)))

        self.view_title = ViewTitleBar()
        self.stack = QStackedWidget()
        self.core_view = CoreView()
        self.core_view.topic_requested.connect(self.topic_list.select)
        self.compare_tabs = QTabWidget()
        self.design_holder = QWidget()                 # the redesigned page on screen, rebuilt at each visit
        self.design_layout = QVBoxLayout(self.design_holder)
        self.design_layout.setContentsMargins(0, 0, 0, 0)
        for page in (self.core_view, self.build_topic_page(), self.compare_tabs, self.design_holder):
            self.stack.addWidget(page)
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setMaximumHeight(90)
        self.log_view.setVisible(False)
        centre = QWidget()
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(0, 0, 0, 0)
        centre_layout.setSpacing(0)
        centre_layout.addWidget(self.view_title)
        centre_layout.addWidget(self.stack, 1)
        centre_layout.addWidget(self.log_view)

        self.details = DetailsPanel()
        self.details.closed.connect(self.mark_open_help)
        self.splitter = QSplitter(Qt.Horizontal)
        for widget in (self.topic_list, centre, self.details):
            self.splitter.addWidget(widget)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        # (no splitter.setSizes: it would give the hidden details panel a width of 0, kept when it opens)
        self.cover = CoverView()
        self.cover.chapter_requested.connect(self.select_chapter)
        self.screens = QStackedWidget()                # the cover, or the chapter open
        self.screens.addWidget(self.cover)
        self.screens.addWidget(self.splitter)
        self.setCentralWidget(self.screens)

    def build_topic_page(self) -> QWidget:
        """The topic page: above, the principle, the method and the example; below, what Run shows."""
        body = QWidget(objectName="TopicBody")
        outer = QHBoxLayout(body)
        outer.setContentsMargins(28, 16, 28, 16)
        column = QWidget(objectName="TopicBody")
        column.setMaximumWidth(TOPIC_WIDTH)
        outer.addStretch(1)
        outer.addWidget(column, 10)                  # centred, as the Overview
        outer.addStretch(1)
        layout = QVBoxLayout(column)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.hero = QVBoxLayout()                    # the topic's PrincipleBlock, as on the Overview
        layout.addLayout(self.hero)
        self.topic_picture: Illustration | None = None
        layout.addSpacing(10)
        self.planned_label = QLabel("", objectName="Planned", wordWrap=True)
        layout.addWidget(self.planned_label)

        self.method_heading = SectionHeading("")
        self.code_button = QToolButton(objectName="CodeButton")
        self.code_button.setCursor(Qt.PointingHandCursor)
        self.code_button.clicked.connect(self.show_code)
        self.method_heading.extra.addWidget(self.code_button)
        layout.addWidget(self.method_heading)
        self.method_equations = QVBoxLayout()
        self.method_equations.setSpacing(0)
        layout.addLayout(self.method_equations)

        self.example_heading = SectionHeading("")
        self.example_box = CaseBox()
        self.example_box.activated.connect(lambda index: self.open_example(self.examples[index]))
        self.run_button = QPushButton("", objectName="Accent")
        self.run_button.setMinimumWidth(110)
        self.run_button.clicked.connect(self.run)
        self.example_heading.extra.addWidget(self.example_box)
        self.example_heading.extra.addWidget(self.run_button)
        layout.addWidget(self.example_heading)
        self.problem_equations = QVBoxLayout()
        self.problem_equations.setSpacing(0)
        layout.addLayout(self.problem_equations)
        self.example_source = QLabel("", objectName="Muted", wordWrap=True)
        layout.addWidget(self.example_source)
        layout.addStretch(1)
        self.topic_scroll = QScrollArea(objectName="TopicScroll", widgetResizable=True)
        self.topic_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.topic_scroll.setWidget(body)

        self.output = QStackedWidget()
        self.placeholder = QLabel("", objectName="Placeholder", alignment=Qt.AlignCenter)
        self.output.addWidget(self.placeholder)
        self.output.addWidget(self.build_output())
        self.explorer_slot = QWidget()                 # the interactive view of a method that has one (explorer_views)
        self.explorer_layout = QVBoxLayout(self.explorer_slot)
        self.explorer_layout.setContentsMargins(0, 0, 0, 0)
        self.output.addWidget(self.explorer_slot)
        self.explorer = None

        self.topic_splitter = QSplitter(Qt.Vertical)
        self.topic_splitter.addWidget(self.topic_scroll)
        self.topic_splitter.addWidget(self.output)
        self.topic_splitter.setStretchFactor(1, 1)
        self.topic_splitter.setSizes([420, 480])
        return self.topic_splitter

    def build_output(self) -> QWidget:
        """After Run: the figure, the stepper and the book's table on the left; the result and its checks on the right."""
        figure_side = QWidget()
        figure_layout = QVBoxLayout(figure_side)
        figure_layout.setContentsMargins(0, 0, 0, 0)
        figure_layout.setSpacing(0)
        view_row = QHBoxLayout()
        view_row.setContentsMargins(10, 4, 10, 4)
        self.show_label = QLabel("", objectName="Muted")
        view_row.addWidget(self.show_label)
        self.view_box = CaseBox()
        self.view_box.currentIndexChanged.connect(lambda _index: self.redraw())
        view_row.addWidget(self.view_box)
        view_row.addStretch(1)
        figure_layout.addLayout(view_row)
        self.plot = PlotCanvas()
        self.stepper = Stepper()
        self.stepper.step_changed.connect(self.on_step)
        self.table = BookTable()
        figure_layout.addWidget(self.plot, 3)
        figure_layout.addWidget(self.stepper)
        figure_layout.addWidget(self.table, 2)

        result_body = QWidget(objectName="ResultBody")
        result_layout = QVBoxLayout(result_body)
        result_layout.setContentsMargins(12, 6, 12, 12)
        self.result_heading = SectionHeading("")
        result_layout.addWidget(self.result_heading)
        note_row = QHBoxLayout()
        self.note_badge = NoteBadge()
        self.note_badge.clicked.connect(self.show_note)
        self.note_text = QPushButton("", objectName="LogToggle")
        self.note_text.setCursor(Qt.PointingHandCursor)
        self.note_text.clicked.connect(self.show_note)
        note_row.addWidget(self.note_badge)
        note_row.addWidget(self.note_text)
        note_row.addStretch(1)
        result_layout.addLayout(note_row)
        self.results_grid = QGridLayout()
        self.results_grid.setVerticalSpacing(4)
        result_layout.addLayout(self.results_grid)
        result_layout.addStretch(1)
        result_scroll = QScrollArea(objectName="ResultScroll", widgetResizable=True)
        result_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        result_scroll.setWidget(result_body)
        result_scroll.setMinimumWidth(300)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(figure_side)
        splitter.addWidget(result_scroll)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([800, 320])
        return splitter

    def build_status_bar(self) -> None:
        bar = self.statusBar()
        self.status_hint = QLabel("", objectName="Muted")
        bar.addWidget(self.status_hint)
        self.log_toggle = QPushButton("", objectName="LogToggle", checkable=True, checked=False)
        self.log_toggle.toggled.connect(self.log_view.setVisible)
        bar.addPermanentWidget(self.log_toggle)

    # ---------------------------------------------------------------- language
    def retranslate_static(self) -> None:
        """The words of the widgets that live as long as the window, in the language chosen."""
        for number, action in self.chapter_actions.items():
            chapter = CHAPTERS[number]
            action.setText(f"{chapter.label}  {chapter_title(chapter)}")
            action.setToolTip(chapter_heading(number))
        self.cover_action.setText(get_text("cover.button"))
        self.cover_action.setToolTip(get_text("cover.button_tip"))
        self.cover.retranslate()
        self.language_label.setText(get_text("app.language"))
        self.language_box.setToolTip(get_text("app.language_tip"))
        self.planned_label.setText(get_text("topic.planned_note"))
        self.method_heading.label.setText(get_text("topic.method"))
        self.code_button.setText(get_text("topic.code_button"))
        self.code_button.setToolTip(get_text("topic.code_tip"))
        self.example_heading.label.setText(get_text("topic.example"))
        self.run_button.setText(get_text("topic.run"))
        self.placeholder.setText(get_text("topic.placeholder"))
        self.show_label.setText(get_text("output.show"))
        self.result_heading.label.setText(get_text("output.result"))
        self.status_hint.setText(get_text("status.hint"))
        self.log_toggle.setText(get_text("status.log"))
        self.stepper.retranslate()
        self.details.retranslate()

    def change_language(self, language: str) -> None:
        """Another language, at once: the words of the window, and the page open (same topic, same example) shown again."""
        if language == i18n.current_language():
            return
        i18n.set_language(language)
        self.settings.setValue(LANGUAGE_SETTING, language)
        self.language_box.setCurrentIndex(self.language_box.findData(language))
        self.compare_cache.clear()
        self.retranslate_static()
        if self.on_cover():                            # the chapter left behind comes back in the new language when it is opened
            self.status_hint.setText(get_text("cover.hint"))
            return
        entry = self.topic_list.key(self.topic_list.currentItem()) or TopicList.OVERVIEW
        self.save_page_state()
        self.page_view = None                          # its state is kept: the page comes back in the new language
        case = self.case
        self.select_chapter(self.chapter, entry)
        if case is not None and self.topic is not None:
            same = next((c for c in self.examples if c.name == case.name), None)
            if same is not None:
                self.open_example(same)

    # -------------------------------------------------------------- navigation
    def log(self, message: str, level: str = "info") -> None:
        self.log_view.appendPlainText(f"[{level}] {message}")

    def on_cover(self) -> bool:
        return self.screens.currentWidget() is self.cover

    def show_cover(self) -> None:
        """The cover: the map of the chapters. The chapter bar gives its place to the map; the page left keeps its state."""
        self.save_page_state()
        self.details.hide()
        for action in (self.cover_action, *self.chapter_actions.values()):
            action.setVisible(False)
        self.status_hint.setText(get_text("cover.hint"))
        self.screens.setCurrentWidget(self.cover)
        self.cover.arrive(self.chapter)

    def select_chapter(self, chapter: int, entry: str = TopicList.OVERVIEW) -> None:
        for action in (self.cover_action, *self.chapter_actions.values()):
            action.setVisible(True)
        self.screens.setCurrentWidget(self.splitter)
        self.chapter = chapter
        self.chapter_actions[chapter].setChecked(True)
        errors: list = []
        self.cases = load_cases(chapter, self.cases_root, errors)
        for _path, message in errors:
            self.log(message, "error")
        try:
            self.topics = [topic_of(chapter, topic) for topic in load_topics(chapter, self.cases_root, self.cases)]
        except Exception as error:                    # a mistake in chapter.toml must never close the window
            self.log(str(error), "error")
            self.topics = []
        has_compare = bool(read_chapter(chapter, self.cases_root).get("compare"))
        self.topic, self.case, self.result = None, None, None
        self.details.hide()
        self.design = CHAPTER_DESIGNS.get(chapter)
        self.view_title.setVisible(self.design is None)     # a redesigned page carries its own header
        if self.design is None:
            self.topic_list.fill(chapter_heading(chapter), self.topics, has_compare)
            self.status_hint.setText(get_text("status.hint"))
        else:
            pages = [(page.name, page_text(f"page.{chapter}.{page.name}.title", page.title),
                      page_text(f"page.{chapter}.{page.name}.question", page.question)) for page in self.design.fundamentals]
            fea = self.design.page(FEA)
            self.topic_list.fill_design(get_text("chapter.short_heading", label=CHAPTERS[chapter].label), pages,
                                        page_text(f"page.{chapter}.{FEA}.title", fea.title))
            self.status_hint.setText(get_text("status.hint_lab"))
        self.topic_list.select(entry)

    def on_entry(self, key: str | None) -> None:
        if key is None:
            return
        self.save_page_state()
        self.details.hide()
        self.mark_open_help()
        clear_layout(self.explorer_layout)            # an explorer belongs to the example open, rebuilt on the next one
        self.explorer = None
        if self.design is not None:
            self.show_design_page(key)
        elif key == TopicList.OVERVIEW:
            self.show_overview()
        elif key == TopicList.COMPARE:
            self.show_compare()
        else:
            self.open_topic(next(t for t in self.topics if t.name == key))

    # ------------------------------------------------------------ redesigned chapters
    def save_page_state(self) -> None:
        """Keep the laboratories of the page on screen (their settings, Details open or not) and its scroll."""
        if self.page_view is None or self.page_key is None:
            return
        self.lab_states.setdefault(self.page_key, {}).update(self.page_view.snapshots())
        self.scroll_states[self.page_key] = self.page_view.verticalScrollBar().value()

    def show_design_page(self, key: str) -> None:
        """The Overview, a fundamentals page or the FEA page of a redesigned chapter, with the state it was left in."""
        self.topic, self.case, self.result = None, None, None
        self.page_key = f"{self.chapter}.{key}"
        snapshots = self.lab_states.get(self.page_key, {})
        clear_layout(self.design_layout)
        if key == TopicList.OVERVIEW:
            view = OverviewView(self.design, snapshots)
        else:
            view = DocumentView(self.design, self.design.page(key), snapshots, self.theme.text)
            view.code_requested.connect(self.show_page_code)
        view.page_requested.connect(self.topic_list.select)
        self.page_view = view
        self.design_layout.addWidget(view)
        self.stack.setCurrentIndex(PAGE_DESIGN)
        scroll = self.scroll_states.get(self.page_key, 0)
        QTimer.singleShot(0, lambda: view.verticalScrollBar().setValue(scroll))

    def show_page_code(self, topic: str, title: str) -> None:
        """The readable cores of a page (code_notes.TOPIC_CODE) in the Details panel."""
        self.details.show_code(code_of("", topic), title, style.CODE_COLORS["line"])

    def show_overview(self) -> None:
        self.topic, self.case, self.result = None, None, None
        card = CORE_CARDS.get(self.chapter)
        if card is not None:
            self.core_view.show_card(core_card_of(card), chapter_heading(self.chapter), {t.name: t.title for t in self.topics}, self.theme.text,
                                     tuple(t.name for t in self.topics if t.name in ILLUSTRATIONS),
                                     tuple(t.name for t in self.topics if t.planned))
        self.stack.setCurrentIndex(PAGE_OVERVIEW)
        self.view_title.set_text(chapter_heading(self.chapter), get_text("page.overview_subtitle"))

    def open_topic(self, topic: Topic) -> None:
        self.topic = topic
        self.fill_hero(topic)
        self.planned_label.setVisible(topic.planned)
        for widget in (self.method_heading, self.example_heading, self.example_source):
            widget.setVisible(not topic.planned)
        cases = {case.name: case for case in self.cases}
        self.examples = [cases[name] for name in ((topic.example,) if topic.example else ()) + topic.variants]
        self.example_box.clear()
        self.example_box.addItems([get_text("topic.main_example" if i == 0 else "topic.variant", title=case_title(case))
                                   for i, case in enumerate(self.examples)])
        self.stack.setCurrentIndex(PAGE_TOPIC)
        if topic.planned or not self.examples:
            self.case, self.result = None, None
            for layout in (self.method_equations, self.problem_equations):
                clear_layout(layout)
            self.output.setCurrentIndex(OUTPUT_PLACEHOLDER)
            self.output.setVisible(False)
            self.view_title.set_text(topic.title, get_text("page.planned"))
            return
        self.open_example(self.examples[0])

    def show_explorer(self, case: Case) -> None:
        """A method with an interactive view shows it at once, in place of Run and its table."""
        clear_layout(self.explorer_layout)
        self.explorer = None
        try:
            self.explorer = explorer_for(self.topic.name, case, self.theme.text)
        except Exception as error:                    # a view that cannot be built must never close the window
            self.log(f"{case.name}: {error}", "error")
            self.explorer = None
        self.run_button.setVisible(self.explorer is None)
        if self.explorer is None:
            return
        self.note_badge.set_note(note_of(case))         # what the book says (or not) about this example, at once
        self.note_text.setText(note_text(case))
        self.explorer_layout.addWidget(self.explorer)
        self.output.setCurrentIndex(OUTPUT_EXPLORER)
        self.output.setVisible(True)
        QTimer.singleShot(0, self.fit_topic_split)

    def fill_hero(self, topic: Topic) -> None:
        """The top of the topic page: the topic's block of the Overview (its why, its idea, its picture), larger."""
        clear_layout(self.hero)
        card = CORE_CARDS.get(self.chapter)
        item = next((core_item_of(self.chapter, item) for item in card.items if item.topic == topic.name), None) if card else None
        if item is None:                             # a topic without an Overview block: its principle alone
            self.topic_picture = None
            self.hero.addWidget(prose_label(topic.principle, "CoreText"))
            return
        number = [t.name for t in self.topics].index(topic.name) + 1
        overline = (get_text("topic.overline", label=CHAPTERS[self.chapter].label, number=number, total=len(self.topics))
                    + (get_text("topic.overline_planned") if topic.planned else ""))
        block = PrincipleBlock(overline, item, self.theme.text, TOPIC_PICTURE_SIZE if topic.name in ILLUSTRATIONS else None,
                               formulas=False, link=False)
        self.topic_picture = block.picture
        self.hero.addWidget(block)

    def open_example(self, case: Case) -> None:
        self.case, self.result = case, None
        self.details.hide()
        self.mark_open_help()
        self.example_box.setCurrentIndex(self.examples.index(case))
        self.method_heading.label.setText(get_text("topic.method_named", title=method_title(case.method)))
        self.fill_equations()
        self.example_source.setText(case_source(case) or "")
        self.view_box.blockSignals(True)
        self.view_box.clear()
        self.view_box.addItems(list(views(case)))
        self.view_box.blockSignals(False)
        self.output.setCurrentIndex(OUTPUT_PLACEHOLDER)
        self.output.setVisible(False)              # the page belongs to the idea until Run asks for the output
        self.show_explorer(case)
        self.view_title.set_text(self.topic.title, case_title(case))

    def fill_equations(self) -> None:
        numbers = equation_numbers(self.case)
        for layout, equations in ((self.method_equations, method_equations(self.case.method) + result_equations(self.case.method)),
                                  (self.problem_equations, problem_equations(self.case))):
            clear_layout(layout)
            for equation in equations:
                row = EquationRow(equation_of(equation), numbers[equation.key], self.theme.text)
                row.help_requested.connect(self.show_theory)
                layout.addWidget(row)

    def show_compare(self) -> None:
        self.topic, self.case, self.result = None, None, None
        if self.chapter not in self.compare_cache:
            try:
                self.compare_cache[self.chapter] = compare_chapter(self.chapter, self.cases_root)
            except Exception as error:
                self.log(f"Compare, chapter {self.chapter}: {error}", "error")
                self.compare_cache[self.chapter] = ()
        self.fill_compare_tabs()
        self.stack.setCurrentIndex(PAGE_COMPARE)
        self.view_title.set_text(get_text("page.compare_title", title=chapter_title(CHAPTERS[self.chapter])),
                                 get_text("page.compare_subtitle"))

    def fill_compare_tabs(self) -> None:
        self.compare_tabs.clear()
        for view in self.compare_cache.get(self.chapter, ()):
            page = QWidget()
            layout = QVBoxLayout(page)
            if view.kind != "table":                  # a table view has nothing to plot
                canvas = PlotCanvas()
                draw_compare_view(canvas.figure, view, style.mpl_colors(self.theme))
                canvas.redraw()
                layout.addWidget(canvas, 3)
            if view.table is not None:
                table = BookTable()
                table.set_table(view.table, headers=[c.key for c in view.table.columns])
                layout.addWidget(table, 2)
            layout.addWidget(QLabel(view.note, objectName="Muted", wordWrap=True))
            self.compare_tabs.addTab(page, get_text(f"compare.axis.{view.axis}", view.axis.capitalize()))

    # --------------------------------------------------------------------- run
    def run(self) -> None:
        if self.case is None:
            return
        try:
            result = run_case(self.case)
        except Exception as error:          # a mistake in a case file must never close the window
            self.log(f"{self.case.name}: {error}", "error")
            QMessageBox.warning(self, get_text("page.run_failed"), str(error))
            return
        self.result = result
        self.stepper.set_range(step_count(result))
        self.step = self.stepper.step
        self.table.set_table(result.table)
        self.note_badge.set_note(note_of(self.case))
        self.note_text.setText(note_text(self.case))
        self.show_results()
        self.output.setCurrentIndex(OUTPUT_RESULT)
        if not self.output.isVisible():
            self.output.setVisible(True)
            QTimer.singleShot(0, self.fit_topic_split)          # once the layout knows the output is there
        self.redraw()
        self.log(f"{self.case.title}: {result.stop_reason.text}")

    def fit_topic_split(self) -> None:
        """After the first Run: the idea above keeps the room it needs (at most TOPIC_SHARE of the height), the example
        and its Run button in sight; the output takes the rest."""
        total = sum(self.topic_splitter.sizes()) or self.topic_splitter.height()
        top = min(self.topic_scroll.widget().sizeHint().height() + 4, int(total * TOPIC_SHARE))
        self.topic_splitter.setSizes([top, total - top])
        rows = [self.problem_equations.itemAt(i).widget() for i in range(self.problem_equations.count())]
        last = rows[-1] if rows else self.example_heading        # the example's own equations, Run above them
        QTimer.singleShot(0, lambda: self.topic_scroll.ensureWidgetVisible(last, 0, 12))   # after the resize

    def on_step(self, step: int) -> None:
        self.step = step
        self.redraw()

    def redraw(self) -> None:
        if self.case is None or self.result is None or self.stack.currentIndex() != PAGE_TOPIC:
            return
        view = self.view_box.currentText() or views(self.case)[0]
        draw_case_view(self.plot.figure, self.case, self.result, view, self.step, style.mpl_colors(self.theme))
        self.plot.redraw()
        self.table.highlight_row(self.step)
        self.view_title.set_text(self.topic.title, f"{case_title(self.case)} · {view.lower()}, step {self.step + 1} of "
                                                   f"{step_count(self.result)}")

    def show_results(self) -> None:
        clear_layout(self.results_grid)
        row = 0
        digits = result_digits(self.case, self.result, self.theme.text, self.theme.error)
        for label, text in result_lines(self.case, self.result):
            self.results_grid.addWidget(QLabel(label, objectName="Muted"), row, 0, Qt.AlignTop)
            if label == "Result" and digits is not None:     # the digits that agree with the truth, then the others
                value = QLabel(digits[0], objectName="Digits", wordWrap=True)
                value.setTextFormat(Qt.RichText)
                value.setToolTip(digits[1])
                self.results_grid.addWidget(value, row, 1)
                row += 1
                self.results_grid.addWidget(QLabel(get_text("output.digits"), objectName="Muted"), row, 0, Qt.AlignTop)
                self.results_grid.addWidget(QLabel(digits[1], objectName="Value", wordWrap=True), row, 1)
            else:
                self.results_grid.addWidget(QLabel(text, objectName="Value", wordWrap=True), row, 1)
            row += 1
        for mark, latex, description in hypothesis_lines(self.result) + [(m, l, d) for l, d, m in bound_lines(self.result)]:
            check = QLabel(mark, objectName="Check")
            check.setProperty("ok", mark == "✓")
            repolish(check)
            formula = formula_label(latex, self.theme.text, self.devicePixelRatioF())
            formula.setToolTip(description)
            formula.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self.results_grid.addWidget(check, row, 0, Qt.AlignTop)
            self.results_grid.addWidget(formula, row, 1)
            row += 1
        self.results_grid.setColumnStretch(1, 1)

    # ------------------------------------------------------- details: theory, code, note
    def show_theory(self, key: str) -> None:
        if self.case is None:
            return
        # no picture in the panel: the topic's own stands beside the equations, and the same one twice is noise
        self.details.show_theory(theory_of(key), equation_numbers(self.case)[key], self.theme.text)
        self.mark_open_help(key)

    def show_code(self) -> None:
        if self.case is None:
            return
        topic = self.topic.name if self.topic is not None else None
        title = self.topic.title if topic in TOPIC_CODE else method_title(self.case.method)
        self.details.show_code(code_of(self.case.method, topic), title, style.CODE_COLORS["line"])
        self.mark_open_help("code")

    def show_note(self) -> None:
        if self.case is not None:
            self.details.show_note(note_of(self.case), case_title(self.case), case_source(self.case))
            self.mark_open_help()

    def mark_open_help(self, key: str | None = None) -> None:
        """Mark the "?" (or the code button) whose content is open in the details panel."""
        is_open = not self.details.isHidden()
        for layout in (self.method_equations, self.problem_equations):
            for index in range(layout.count()):
                row = layout.itemAt(index).widget()
                if isinstance(row, EquationRow):
                    row.set_help_open(is_open and row.equation.key == key)
        self.code_button.setProperty("open", is_open and key == "code")
        repolish(self.code_button)

    # ------------------------------------------------------------------ look
    def apply_theme(self) -> None:
        style.apply_style(QApplication.instance(), self.theme)
        self.details.set_icon(style.icon("theory", self.theme.muted))

    def keyPressEvent(self, event) -> None:
        if self.explorer is not None and event.key() in (Qt.Key_Left, Qt.Key_Right):
            self.explorer.step(1 if event.key() == Qt.Key_Right else -1)
        elif event.key() == Qt.Key_Right:
            self.stepper.set_step(self.stepper.step + 1)
        elif event.key() == Qt.Key_Left:
            self.stepper.set_step(self.stepper.step - 1)
        else:
            super().keyPressEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        wide = self.width() >= COVER_WORD_WIDTH        # the chapter bar is short of room before anything else
        self.cover_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if wide else Qt.ToolButtonIconOnly)

    def closeEvent(self, event) -> None:
        self.stepper.timer.stop()
        self.save_page_state()
        super().closeEvent(event)

def run_application() -> int:
    if sys.platform == "win32":       # own taskbar icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CassioMurakami.NumericalFundamentals")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Numerical Fundamentals")
    window = MainWindow()
    window.show()
    return app.exec()
