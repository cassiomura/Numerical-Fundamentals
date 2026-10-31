# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: main_window.py
# ==============================================================================
"""
The main window: six dominant laboratories, with optional small units of actual Python
beside the experiment (below it in a narrow window). Theory pages have no navigation
entry, and the wing has no FEA application pages (user's decision, 2026-10-29: numerical methods only).
The code panel follows the active mode without changing the laboratory's state.

The state of every laboratory (and the scroll of each page) is kept while the reader moves between pages and
languages.

The window opens on the cover (gui/cover.py), the map of the chapters: a card opens its chapter, and the "Home"
button at the left of the chapter bar comes back to it. The chapter bar is the same on the cover and in a chapter; there
is no status bar: the log opens with Ctrl+Shift+L, and by itself when an error was not handled (report_error).
"""
import sys
import traceback

from PySide6.QtCore import QPoint, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QMainWindow, QPlainTextEdit, QSizePolicy, QSplitter,
                               QStackedWidget, QToolBar, QVBoxLayout, QWidget)

from fundamentals_ui.base_style import apply_base_style
from fundamentals_ui.platform import set_windows_app_id, system_language
from numerical_fundamentals import __version__
from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.cover import CoverView
from numerical_fundamentals.gui.lab_code import reading_for
from numerical_fundamentals.gui.lab_window import APART, LabWindow
from numerical_fundamentals.gui.localize import chapter_heading, chapter_title
from numerical_fundamentals.gui.page_views import OverviewView
from numerical_fundamentals.gui.widgets import CodePanel, clear_layout
from numerical_fundamentals.i18n import LANGUAGES, get_text

OVERVIEW = "overview"          # the one page of a chapter: its dominant laboratory
COVER_WORD_WIDTH = 1200        # pixels: in a narrower window the button back to the cover keeps only its icon
LANGUAGE_SETTING = "language"   # the language chosen in the bar, read at the start (run_application: the system's first)
SETTINGS = ("Cassio Murakami", "Numerical Fundamentals")
WING_TITLE = "Numerical Fundamentals"

class LanguageBox(QComboBox):
    """The language of the window, at the right end of the chapter bar: changed by a choice, never by the wheel."""

    def wheelEvent(self, event) -> None:
        event.ignore()

class MainWindow(QMainWindow):

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.settings = settings or QSettings(*SETTINGS)
        self.theme = style.THEME
        self.chapter = next(iter(CHAPTERS))
        self.code_context = None
        self.design = None                              # the chapter's pages (gui/chapter_pages.ChapterDesign)
        self.page_view = None                           # the page on screen (OverviewView)
        self.page_key: str | None = None                # "<chapter>.<page>" of that page
        self.lab_states: dict[str, dict] = {}           # "<chapter>.<page>" -> {lab key: snapshot}: kept between visits
        self.scroll_states: dict[str, int] = {}
        self.apart: dict[str, LabWindow] = {}            # the laboratories open in windows of their own (gui/lab_window.py)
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
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bar.addWidget(spacer)
        self.language_box = LanguageBox(objectName="ProductLanguage")   # the base style's box; names never translated
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.activated.connect(lambda index: self.choose_language(self.language_box.itemData(index)))
        bar.addWidget(self.language_box)
        quit_action = QAction(self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))                 # QKeySequence.Quit has no binding on Windows
        quit_action.triggered.connect(self.close)
        self.addAction(quit_action)

    def build_layout(self) -> None:
        self.design_holder = QWidget()                 # the page on screen, rebuilt at each visit
        self.design_layout = QVBoxLayout(self.design_holder)
        self.design_layout.setContentsMargins(0, 0, 0, 0)

        self.code_panel = CodePanel()
        self.panel_timer = QTimer(self, singleShot=True, interval=0)
        self.panel_timer.timeout.connect(self.focus_experiment)
        self.splitter = QSplitter(Qt.Horizontal)
        for widget in (self.design_holder, self.code_panel):
            self.splitter.addWidget(widget)
        self.splitter.setStretchFactor(0, 1)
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
        self.language_box.setCurrentIndex(self.language_box.findData(i18n.current_language()))
        self.language_box.setToolTip(get_text("app.language"))
        self.language_box.setAccessibleName(get_text("app.language"))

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
            needed += 40 + self.language_box.sizeHint().width()          # the margins of the bar and the language
            if needed <= self.width():
                break
        self.fitting_toolbar = False

    def choose_language(self, language: str) -> None:
        """The language chosen in the bar, remembered for the next start."""
        self.settings.setValue(LANGUAGE_SETTING, language)
        self.set_language(language)

    def set_language(self, language: str) -> None:
        """Another language, at once: the words of the window, and the page open shown again with its state."""
        if language == i18n.current_language():
            return
        i18n.set_language(language)
        self.retranslate_static()
        for request, window in list(self.apart.items()):     # a window apart comes back in the new language, as it was
            snapshot = window.snapshot()
            window.destroyed.disconnect()
            window.close()
            del self.apart[request]
            self.show_apart(request, snapshot)
        if self.on_cover():                            # the chapter left behind comes back in the new language when it is opened
            return
        code_open = not self.code_panel.isHidden()
        self.save_page_state()
        self.page_view = None                          # its state is kept: the page comes back in the new language
        self.select_chapter(self.chapter)
        if code_open:
            self.show_lab_code()

    def title(self) -> str:
        """The name of the application: the same in both languages."""
        return WING_TITLE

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

    def select_chapter(self, chapter: int) -> None:
        self.screens.setCurrentWidget(self.splitter)
        self.chapter = chapter
        self.chapter_actions[chapter].setChecked(True)
        self.code_panel.hide()
        self.design = CHAPTER_DESIGNS[chapter]
        self.save_page_state()                          # the page left (another chapter's) keeps its state
        self.show_page()

    def save_page_state(self) -> None:
        """Keep the laboratories of the page on screen (their settings) and its scroll."""
        if self.page_view is None or self.page_key is None:
            return
        self.lab_states.setdefault(self.page_key, {}).update(self.page_view.snapshots())
        self.scroll_states[self.page_key] = self.page_view.verticalScrollBar().value()

    def show_page(self, key: str = OVERVIEW) -> None:
        """The Overview of the chapter (its one page), with the state it was left in."""
        if key != OVERVIEW:
            return
        self.page_key = f"{self.chapter}.{key}"
        snapshots = self.lab_states.get(self.page_key, {})
        clear_layout(self.design_layout)
        view = OverviewView(self.design, snapshots)
        view.page_requested.connect(self.requested)
        for lab_view in view.labs.values():
            lab_view.changed.connect(self.refresh_lab_code)
        self.page_view = view
        self.design_layout.addWidget(view)
        view.scroll_to(self.scroll_states.get(self.page_key, 0))

    def requested(self, topic: str) -> None:
        """A command of the laboratory that opens something: a laboratory apart, or the code reading."""
        if topic in APART:
            self.show_apart(topic)
        else:
            self.show_lab_code()

    def show_apart(self, request: str, snapshot: dict | None = None) -> None:
        """A laboratory in its own window (gui/lab_window.APART), raised if it is already open (its state kept)."""
        window = self.apart.get(request)
        if window is None:
            window = self.apart[request] = LabWindow(request, self, snapshot)
            window.setAttribute(Qt.WA_DeleteOnClose, True)
            window.destroyed.connect(lambda _object=None, request=request, window=window: self.forget(request, window))
        window.show()
        window.raise_()
        window.activateWindow()

    def forget(self, request: str, window: LabWindow) -> None:
        """A window apart closed by the reader: forgotten, unless another one has taken its place."""
        if self.apart.get(request) is window:
            del self.apart[request]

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
        if not self.code_panel.isHidden():
            if vertical:
                available = self.splitter.height()
                code = min(240, max(180, available // 3))
                self.splitter.setSizes([max(available - code, 300), code])
                self.panel_timer.start()
            else:
                self.splitter.setSizes([max(self.width() - 520, 400), 520])

    def focus_experiment(self) -> None:
        """In a short split viewport show the lab, rather than only its chapter header."""
        if (self.code_panel.isHidden() or self.width() >= 1200 or self.page_view is None
                or not self.page_key.endswith(".overview")):
            return
        page = self.page_view
        top = page.lab_card.mapTo(page.body, QPoint(0, 0)).y()
        page.verticalScrollBar().setValue(top)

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
        self.fit_chapter_bar()

    def closeEvent(self, event) -> None:
        self.shutdown()
        for window in list(self.apart.values()):
            window.close()
        super().closeEvent(event)

def first_run_language(settings: QSettings) -> None:
    """The system's language on the first run (Portuguese on a Portuguese system, English on any other); after it,
    the one chosen in the bar."""
    if settings.value(LANGUAGE_SETTING) not in LANGUAGES:
        settings.setValue(LANGUAGE_SETTING, system_language())

def run_application() -> int:
    """Create the Qt application and run this window: the first run follows the system's language, an error nothing
    handled goes to the window's log."""
    set_windows_app_id("NumericalFundamentals.App")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Numerical Fundamentals")
    settings = QSettings(*SETTINGS)
    first_run_language(settings)
    window = MainWindow(settings=settings)
    previous, sys.excepthook = sys.excepthook, window.report_error
    window.show()
    try:
        return app.exec()
    finally:
        sys.excepthook = previous
