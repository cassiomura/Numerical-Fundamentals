# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: main_window.py
# ==============================================================================
"""
The main window: six dominant laboratories, with optional small units of actual Python
beside the experiment (below it in a narrow window). Theory pages have no navigation
entry. A session-only toggle reveals the preserved FEA pages; all entry points respect it.
The code panel follows the active mode without changing the laboratory's state.

The state of every laboratory (and the scroll of each page) is kept while the reader moves between pages and
languages.

The window opens on the cover (gui/cover.py), the map of the chapters: a card opens its chapter, and the "Home"
button at the left of the chapter bar comes back to it. The chapter bar is the same on the cover and in a chapter; there
is no status bar: the log opens with Ctrl+Shift+L, and by itself when an error was not handled (report_error).
"""
import sys
import traceback

from PySide6.QtCore import QPoint, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (QApplication, QMainWindow, QPlainTextEdit, QSplitter, QStackedWidget,
                               QToolBar, QVBoxLayout, QWidget)

from cae_fundamentals.shell.base_style import apply_base_style
from cae_fundamentals.shell.bridges import GAUSS_LEGENDRE, OPEN_CASE, Bridge
from numerical_fundamentals import __version__
from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, FEA
from numerical_fundamentals.gui.cover import CoverView
from numerical_fundamentals.gui.lab_code import reading_for
from numerical_fundamentals.gui.localize import chapter_heading, chapter_title, code_of, page_text
from numerical_fundamentals.gui.page_views import BridgeContext, DocumentView, OverviewView
from numerical_fundamentals.gui.widgets import CodePanel, TopicList, clear_layout
from numerical_fundamentals.i18n import LANGUAGES, get_text

TOPIC_LIST_WIDTH = 300         # the chapter's column in a window of at least COVER_WORD_WIDTH pixels
TOPIC_LIST_NARROW = 250        # and in a narrower one: the pages' laboratories need the room (tests/test_gui.py)
COVER_WORD_WIDTH = 1200        # pixels: in a narrower window the button back to the cover keeps only its icon
LANGUAGE_SETTING = "language"   # written by the product window (cae_fundamentals/shell), read here at the start
WING_TITLE = "Numerical Fundamentals"

BRIDGE_CHAPTER = 6                 # Numerical integration (chapter 5 of the story): where the Gauss bridge lands

class MainWindow(QMainWindow):
    bridge_requested = Signal(object)  # a Bridge to another wing (cae_fundamentals/shell/bridges.py)

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.settings = settings or QSettings("Cassio Murakami", "Numerical Fundamentals")
        self.theme = style.THEME
        self.chapter = next(iter(CHAPTERS))
        self.fea_enabled = False
        self.code_context = None
        self.design = None                              # the chapter's pages (gui/chapter_pages.ChapterDesign)
        self.page_view = None                           # the page on screen (OverviewView or DocumentView)
        self.page_key: str | None = None                # "<chapter>.<page>" of that page
        self.lab_states: dict[str, dict] = {}           # "<chapter>.<page>" -> {lab key: snapshot}: kept between visits
        self.scroll_states: dict[str, int] = {}
        self.bridge_catalog: tuple = ()                 # the cases of the bridges; empty: no bridges (the wing alone)
        self.arrival: str | None = None                 # the case the reader came from, by a bridge
        self.arrival_origin: str | None = None          # the wing of that bridge when the way back leads there ("lab")
        saved = self.settings.value(LANGUAGE_SETTING, i18n.DEFAULT_LANGUAGE)
        i18n.set_language(saved if saved in LANGUAGES else i18n.DEFAULT_LANGUAGE)       # English until the reader chooses
        self.setWindowTitle(f"Numerical Fundamentals {__version__}")
        self.setWindowIcon(style.window_icon())
        self.build_toolbar()
        self.build_layout()
        self.apply_theme()
        self.retranslate_static()
        self.show_cover()                               # the window opens on the map of the chapters
        self.resize(1500, 900)
        self.fit_chapter_bar()

    # ------------------------------------------------------------------ layout
    def build_toolbar(self) -> None:
        bar = QToolBar("Chapters", objectName="ModeBar", movable=False)
        self.chapter_bar = bar
        self.addToolBar(bar)
        group = QActionGroup(self)                                      # the cover and the chapters: one is where the window is
        self.cover_action = QAction(style.window_icon(), "", self, checkable=True)      # back to the cover (gui/cover.py)
        self.cover_action.setShortcut("Alt+Home")
        self.cover_action.triggered.connect(lambda _checked=False: self.show_cover())
        group.addAction(self.cover_action)
        bar.addAction(self.cover_action)
        self.cover_button = bar.widgetForAction(self.cover_action)
        self.chapter_actions: dict[int, QAction] = {}
        for number in CHAPTERS:
            action = QAction("", self, checkable=True)
            action.triggered.connect(lambda _checked=False, n=number: self.select_chapter(n))
            group.addAction(action)
            bar.addAction(action)
            self.chapter_actions[number] = action

    def build_layout(self) -> None:
        self.topic_list = TopicList()
        self.topic_list.setMinimumWidth(TOPIC_LIST_WIDTH)
        self.topic_list.currentItemChanged.connect(lambda item, _previous: self.on_entry(self.topic_list.key(item)))

        self.design_holder = QWidget()                 # the page on screen, rebuilt at each visit
        self.design_layout = QVBoxLayout(self.design_holder)
        self.design_layout.setContentsMargins(0, 0, 0, 0)

        self.code_panel = CodePanel()
        self.panel_timer = QTimer(self, singleShot=True, interval=0)
        self.panel_timer.timeout.connect(self.focus_experiment)
        self.splitter = QSplitter(Qt.Horizontal)
        for widget in (self.topic_list, self.design_holder, self.code_panel):
            self.splitter.addWidget(widget)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        # (no splitter.setSizes: it would give the hidden details panel a width of 0, kept when it opens)
        self.cover = CoverView()
        self.cover.chapter_requested.connect(self.select_chapter)
        self.screens = QStackedWidget()                # the cover, or the chapter open
        self.screens.addWidget(self.cover)
        self.screens.addWidget(self.splitter)
        self.log_view = QPlainTextEdit(readOnly=True)   # under the cover and the chapters alike
        self.log_view.setMaximumHeight(90)
        self.log_view.setVisible(False)
        whole = QWidget()
        whole_layout = QVBoxLayout(whole)
        whole_layout.setContentsMargins(0, 0, 0, 0)
        whole_layout.setSpacing(0)
        whole_layout.addWidget(self.screens, 1)
        whole_layout.addWidget(self.log_view)
        self.setCentralWidget(whole)

        self.fea_action = QAction(self, checkable=True)
        self.fea_action.setShortcut("Ctrl+Shift+F")
        self.fea_action.toggled.connect(self.set_fea_enabled)
        self.addAction(self.fea_action)

        self.log_action = QAction(self)                 # no status bar: the log is for whoever looks for it
        self.log_action.setShortcut("Ctrl+Shift+L")
        self.log_action.triggered.connect(lambda _checked=False: self.log_view.setVisible(not self.log_view.isVisible()))
        self.addAction(self.log_action)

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
        self.fit_chapter_bar()
        self.code_panel.retranslate()
        self.fea_action.setText(get_text("app.show_fea"))
        self.fea_action.setToolTip(get_text("app.show_fea_tip"))

    def fit_chapter_bar(self) -> None:
        """Full names when they fit, short names or numbers otherwise; tooltips keep the full titles."""
        if getattr(self, "fitting_toolbar", False):
            return
        self.fitting_toolbar = True
        for form in ("full", "short", "number"):
            for number, action in self.chapter_actions.items():
                chapter = CHAPTERS[number]
                title = chapter_title(chapter) if form == "full" else get_text(f"app.chapter_short.{number}")
                action.setText(chapter.label if form == "number" else f"{chapter.label}  {title}")
            buttons = [self.cover_button, *(self.chapter_bar.widgetForAction(action) for action in self.chapter_actions.values())]
            needed = sum(button.sizeHint().width() for button in buttons)
            needed += 40                                    # the margins of the bar
            if needed <= self.width():
                break
        self.fitting_toolbar = False

    def set_language(self, language: str) -> None:
        """Another language, at once (the product window remembers it): the words of the window, and the page open
        shown again with its state."""
        if language == i18n.current_language():
            return
        i18n.set_language(language)
        self.retranslate_static()
        if self.on_cover():                            # the chapter left behind comes back in the new language when it is opened
            return
        code_open = not self.code_panel.isHidden()
        entry = self.topic_list.key(self.topic_list.currentItem()) or TopicList.OVERVIEW
        self.save_page_state()
        self.page_view = None                          # its state is kept: the page comes back in the new language
        self.select_chapter(self.chapter, entry)
        if code_open and entry == TopicList.OVERVIEW:
            self.show_lab_code()

    # ------------------------------------------------------- the wing contract
    def title(self) -> str:
        """The name of the wing in the product bar (cae_fundamentals/shell/wing.py): the same in both languages."""
        return WING_TITLE

    def language_change_allowed(self) -> bool:
        return True                                    # nothing runs in the background here

    def enable_bridges(self, catalog: tuple) -> None:
        """Called by the product window: the cases of the Gauss bridge (GaussCase), each a link to its comparison with
        Ansys on its bench in CAE Fundamentals."""
        self.bridge_catalog = tuple(catalog)

    def update_context(self, bridge: Bridge) -> None:
        """A case another wing has open, given when this wing comes on screen: the page of the bridge shows it (a case
        without generated Gauss points shows none); the reader stays where they are."""
        if bridge.topic != GAUSS_LEGENDRE:
            return
        case = bridge.case if any(entry.case == bridge.case for entry in self.bridge_catalog) else None
        if case == self.arrival and self.arrival_origin is None:
            return
        self.arrival, self.arrival_origin = case, None    # a case, not a bench: the way back leads to CAE Fundamentals
        page = f"{BRIDGE_CHAPTER}.{FEA}"
        if self.page_key == page and not self.on_cover():
            self.save_page_state()
            self.page_view = None
            self.scroll_states.pop(page, None)
            self.show_page(FEA)                         # another case: its page, from the top
        else:
            self.scroll_states.pop(page, None)          # opened later, it starts at the top too

    def receive(self, bridge: Bridge) -> bool:
        """A bridge from a real case: chapter 5 opens on the page of that case (its rule, its points and weights), at
        its top; the FEA pages of the session are opened too, since the reader came from a finite element case."""
        if bridge.topic != GAUSS_LEGENDRE:
            return False
        self.arrival, self.arrival_origin = bridge.case, bridge.origin
        self.save_page_state()
        self.page_view = None                          # saved: opening the chapter must not save its scroll again
        self.scroll_states.pop(f"{BRIDGE_CHAPTER}.{FEA}", None)
        self.fea_enabled = True
        self.fea_action.blockSignals(True)
        self.fea_action.setChecked(True)
        self.fea_action.blockSignals(False)
        self.select_chapter(BRIDGE_CHAPTER, FEA)        # the page is drawn anew, for this case, at its top
        return True

    def shutdown(self) -> bool:
        """Keep the page on screen (laboratories, scroll); nothing runs in the background, so the wing closes now."""
        self.save_page_state()
        return True

    # -------------------------------------------------------------- navigation
    def log(self, message: str, level: str = "info") -> None:
        self.log_view.appendPlainText(f"[{level}] {message}")

    def report_error(self, kind, error, trace) -> None:
        """An error that nothing handled (the product window makes this the excepthook): its traceback goes to the log,
        which opens, and the window goes on. Without it a window started with no console fails in silence."""
        sys.__excepthook__(kind, error, trace)
        if self.log_view.isHidden():
            self.log("An error was not handled. The window goes on; Ctrl+Shift+L closes this log.")
            self.log_view.setVisible(True)
        self.log("".join(traceback.format_exception(kind, error, trace)).rstrip(), "error")

    def on_cover(self) -> bool:
        return self.screens.currentWidget() is self.cover

    def show_cover(self) -> None:
        """The cover: the map of the chapters, with the chapter bar still above it; the page left keeps its state."""
        self.save_page_state()
        self.code_panel.hide()
        self.cover_action.setChecked(True)             # the chapter buttons let go: the window is on the cover
        self.screens.setCurrentWidget(self.cover)
        self.cover.arrive(self.chapter)

    def select_chapter(self, chapter: int, entry: str = TopicList.OVERVIEW) -> None:
        self.screens.setCurrentWidget(self.splitter)
        self.chapter = chapter
        self.chapter_actions[chapter].setChecked(True)
        self.code_panel.hide()
        self.design = CHAPTER_DESIGNS[chapter]
        fea = self.design.page(FEA)
        self.topic_list.fill_design(get_text("chapter.short_heading", label=CHAPTERS[chapter].label), [],
                                    page_text(f"page.{chapter}.{FEA}.title", fea.title), title=chapter_title(CHAPTERS[chapter]),
                                    note=get_text(f"cover.role.{chapter}", ""), show_fea=self.fea_enabled)
        self.topic_list.setVisible(self.fea_enabled)
        self.topic_list.select(entry if entry == FEA and self.fea_enabled else TopicList.OVERVIEW)

    def set_fea_enabled(self, enabled: bool) -> None:
        """Temporary access for all chapters; never written to settings."""
        self.fea_enabled = enabled
        if not self.on_cover():
            entry = FEA if enabled and self.page_key == f"{self.chapter}.{FEA}" else TopicList.OVERVIEW
            self.save_page_state()
            self.select_chapter(self.chapter, entry)

    def on_entry(self, key: str | None) -> None:
        if key is None:
            return
        self.save_page_state()
        self.code_panel.hide()
        self.show_page(key)

    def save_page_state(self) -> None:
        """Keep the laboratories of the page on screen (their settings) and its scroll."""
        if self.page_view is None or self.page_key is None:
            return
        self.lab_states.setdefault(self.page_key, {}).update(self.page_view.snapshots())
        self.scroll_states[self.page_key] = self.page_view.verticalScrollBar().value()

    def show_page(self, key: str) -> None:
        """The Overview, a fundamentals page or the FEA page of the chapter, with the state it was left in."""
        if key not in (TopicList.OVERVIEW, FEA) or (key == FEA and not self.fea_enabled):
            return
        self.page_key = f"{self.chapter}.{key}"
        snapshots = self.lab_states.get(self.page_key, {})
        clear_layout(self.design_layout)
        if key == TopicList.OVERVIEW:
            view = OverviewView(self.design, snapshots)
            view.fea_toggle.setChecked(self.fea_enabled)
            view.fea_toggle.toggled.connect(self.fea_action.setChecked)
            view.page_requested.connect(lambda _topic: self.show_lab_code())
            for lab_view in view.labs.values():
                lab_view.changed.connect(self.refresh_lab_code)
        else:
            context = BridgeContext(self.bridge_catalog, self.arrival, bool(self.bridge_catalog), self.arrival_origin)
            view = DocumentView(self.design, self.design.page(key), snapshots, self.theme.text, context)
            view.code_requested.connect(self.show_page_code)
            view.case_requested.connect(lambda case: self.bridge_requested.emit(Bridge("lab", OPEN_CASE, case)))
            view.back_requested.connect(lambda: self.bridge_requested.emit(Bridge(self.arrival_origin or "lab",
                                                                                  GAUSS_LEGENDRE)))
        if key == FEA:
            view.page_requested.connect(self.topic_list.select)
        self.page_view = view
        self.design_layout.addWidget(view)
        view.scroll_to(self.scroll_states.get(self.page_key, 0))

    def show_lab_code(self) -> None:
        """An optional reading unit next to the unchanged experiment."""
        if not self.page_key or not self.page_key.endswith(".overview"):
            return
        view = self.page_view.labs[self.design.overview.lab]
        reading = reading_for(self.chapter, view.state, view.settings)
        self.code_context = reading.key
        self.code_panel.show_reading(reading, style.CODE_COLORS["line"])
        self.arrange_panel()

    def refresh_lab_code(self) -> None:
        if self.code_panel.isHidden() or not self.page_key.endswith(".overview"):
            return
        view = self.page_view.labs[self.design.overview.lab]
        reading = reading_for(self.chapter, view.state, view.settings)
        if reading.key != self.code_context:
            self.show_lab_code()

    def arrange_panel(self) -> None:
        """Keep readable code below the lab when the window cannot fit both columns."""
        vertical = self.width() < 1200
        self.splitter.setOrientation(Qt.Vertical if vertical else Qt.Horizontal)
        self.topic_list.setMaximumHeight(140 if vertical else 16777215)
        if not self.code_panel.isHidden():
            if vertical:
                available = self.splitter.height()
                column = 100 if not self.topic_list.isHidden() else 0
                code = min(240, max(180, available // 3))
                self.splitter.setSizes([column, max(available - column - code, 300), code])
                self.panel_timer.start()
            else:
                column = self.topic_list.width() if not self.topic_list.isHidden() else 0
                self.splitter.setSizes([column, max(self.width() - column - 520, 400), 520])

    def focus_experiment(self) -> None:
        """In a short split viewport show the lab, rather than only its chapter header."""
        if (self.code_panel.isHidden() or self.width() >= 1200 or self.page_view is None
                or not self.page_key.endswith(".overview")):
            return
        page = self.page_view
        top = page.lab_card.mapTo(page.body, QPoint(0, 0)).y()
        page.verticalScrollBar().setValue(top)

    def show_page_code(self, topic: str, title: str) -> None:
        """The readable cores of a page (code_notes.TOPIC_CODE) in the code panel."""
        self.code_context = None
        self.code_panel.show_code(code_of(topic), title, style.CODE_COLORS["line"])
        self.arrange_panel()

    # ------------------------------------------------------------------ look
    def apply_theme(self) -> None:
        """The application's look (the product's base) and this wing's rules, on itself only."""
        apply_base_style(QApplication.instance())
        self.setStyleSheet(style.style_sheet(self.theme))
        self.code_panel.set_icon(style.icon("book", self.theme.muted))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.arrange_panel()
        wide = self.width() >= COVER_WORD_WIDTH        # the chapter bar is short of room before anything else
        self.cover_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if wide else Qt.ToolButtonIconOnly)
        self.topic_list.setMinimumWidth(TOPIC_LIST_WIDTH if wide else TOPIC_LIST_NARROW)
        self.fit_chapter_bar()
        self.topic_list.setMaximumWidth(520 if wide else TOPIC_LIST_NARROW)         # the column gives way to the page

    def closeEvent(self, event) -> None:
        self.shutdown()
        super().closeEvent(event)

def run_application() -> int:
    """The product window, on this wing (cae_fundamentals/shell/window.py)."""
    from cae_fundamentals.shell.window import run_application as run_product
    return run_product("numerical")
