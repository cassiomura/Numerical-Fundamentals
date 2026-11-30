# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: page_views.py
# ==============================================================================
"""
The page of a chapter (gui/chapter_pages.py) on screen, the same view for every chapter: OverviewView, the header and
the dominant laboratory. A command of the laboratory that opens something (its code, a laboratory apart) is passed on
as page_requested. The page keeps its labs in `labs` (key -> LabView), so the window can take a snapshot of each before
leaving the page and give it back when the reader returns (state preservation). Texts come through localize.page_text
by key. overline_label serves the windows apart too (gui/lab_window.py).
"""
from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QBoxLayout, QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.gui import chapter_pages as cp
from numerical_fundamentals.gui.lab_views import FlowLayout, LabView
from numerical_fundamentals.gui.localize import page_text
from numerical_fundamentals.gui.widgets import prose_label
from numerical_fundamentals.i18n import get_text

OVERVIEW_COLUMN = 1320             # pixels: the Overview is the laboratory's page, wide

def overline_label(text: str, name: str = "PageOverline") -> QLabel:
    label = QLabel(text.upper(), objectName=name)
    font = label.font()
    font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
    label.setFont(font)
    return label

class TitleRow(QWidget):
    """A lab's title with its commands at the right; in a window too narrow for both side by side the
    commands go under the title (the row never asks the page for more width than the title needs). The commands shown
    may change with the lab's mode: the row arranges itself again when they do."""

    def __init__(self, head: QWidget, extras: QWidget, beside: Qt.AlignmentFlag = Qt.AlignVCenter, parent: QWidget | None = None):
        super().__init__(parent)
        self.head, self.extras, self.beside = head, extras, beside
        self.row = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(12)
        self.row.addWidget(head, 1)
        self.row.addWidget(extras, 0, beside)

    def wraps(self) -> bool:
        """Commands that wrap to a second line when the row is narrower than all of them side by side."""
        return isinstance(self.extras.layout(), FlowLayout)

    def minimumSizeHint(self) -> QSize:
        extras = self.extras.minimumSizeHint().width() if self.wraps() else self.extras.sizeHint().width()
        return QSize(max(self.head.minimumSizeHint().width(), extras), super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.arrange()

    def event(self, event) -> bool:
        if event.type() == QEvent.LayoutRequest:                    # a command appeared or left
            self.arrange()
        return super().event(event)

    def arrange(self) -> None:
        needed = self.head.sizeHint().width() + self.extras.sizeHint().width() + self.row.spacing()
        side = needed <= self.width()
        direction = QBoxLayout.LeftToRight if side else QBoxLayout.TopToBottom
        if self.row.direction() != direction:
            self.row.setDirection(direction)
            under = Qt.Alignment() if self.wraps() else Qt.AlignLeft      # commands that wrap take the whole width
            self.row.setAlignment(self.extras, self.beside if side else under)

class PageScroll(QScrollArea):
    """A page that scrolls inside the window, its column centred and at most `width` wide."""
    page_requested = Signal(str)                    # a command of one of its labs that opens something (Lab.link)

    def __init__(self, width: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("PageScroll")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.body = QWidget(objectName="PageBody")
        outer = QHBoxLayout(self.body)
        outer.setContentsMargins(36, 18, 36, 28)
        self.column = QWidget(objectName="PageBody")
        self.column.setMaximumWidth(width)
        outer.addStretch(1)
        outer.addWidget(self.column, 30)
        outer.addStretch(1)
        self.layout_ = QVBoxLayout(self.column)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.layout_.setSpacing(12)
        self.setWidget(self.body)
        self.labs: dict[str, LabView] = {}

    def add_lab(self, key: str, snapshot: dict | None, title: str = "", dominant: bool = False) -> QFrame:
        """A laboratory in its card; dominant: the Overview's, which takes the height left on the first screen."""
        card = QFrame(objectName="LabCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 14, 20, 12)
        layout.setSpacing(8)
        lab = lab_for(key)
        view = LabView(lab, snapshot, tools_inside=not title or lab.commands_below, extras_inside=not title)
        if title:
            head = QWidget()
            heading = QVBoxLayout(head)
            heading.setContentsMargins(0, 0, 0, 0)
            heading.setSpacing(2)
            heading.addWidget(QLabel(title, objectName="LabTitle"))
            if lab.commands_below:                                  # the commands stay under the figure, the secondary ones here
                layout.addWidget(TitleRow(head, view.extras))
            else:                                                   # the plot commands and Restore beside the title
                layout.addWidget(TitleRow(head, view.tools, Qt.AlignTop))
        layout.addWidget(view, 1)
        self.labs[key] = view
        view.page_requested.connect(self.page_requested.emit)
        if dominant:
            card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        return card

    def snapshots(self) -> dict[str, dict]:
        return {key: view.snapshot() for key, view in self.labs.items()}

    def scroll_to(self, value: int) -> None:
        """Back where the page was left, once its layout is known (the next turn of the event loop). The timer is the
        page's own: a page replaced before that turn takes it along."""
        self.scroll_timer = QTimer(self, singleShot=True, interval=0)
        self.scroll_timer.timeout.connect(lambda: self.verticalScrollBar().setValue(value))
        self.scroll_timer.start()

# ------------------------------------------------------------------------------
# The Overview
# ------------------------------------------------------------------------------
class OverviewView(PageScroll):
    """Header and the dominant experiment; code opens alongside it."""

    def __init__(self, design: cp.ChapterDesign, snapshots: dict[str, dict], parent: QWidget | None = None):
        super().__init__(OVERVIEW_COLUMN, parent)
        n = design.chapter
        chapter = CHAPTERS[n]
        overview = design.overview
        base = f"page.{n}.overview"
        layout = self.layout_
        layout.addWidget(overline_label(get_text("page.chapter_overline", label=chapter.label)))
        title = page_text(f"{base}.title", overview.title) if overview.title else get_text(f"chapter.{n}.title", chapter.title)
        title_row = QHBoxLayout()
        title_row.addWidget(QLabel(title, objectName="PageTitle"), 1)
        layout.addLayout(title_row)
        lead = prose_label(page_text(f"{base}.lead", overview.lead), "PageLead")
        lead.setMaximumWidth(980)
        layout.addWidget(lead)
        layout.addSpacing(4)
        title = page_text(f"{base}.lab_title", overview.lab_title) if overview.lab_title else ""
        self.lab_card = self.add_lab(overview.lab, snapshots.get(overview.lab), title, dominant=True)
        layout.addWidget(self.lab_card, 1)
        layout.addSpacing(4)
        self.fit_timer = QTimer(self, singleShot=True, interval=0)
        self.fit_timer.timeout.connect(self.fit_first_screen)
        self.labs[overview.lab].installEventFilter(self)            # a lab whose content grows (a mode) fits again

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_timer.start()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.LayoutRequest:
            self.fit_timer.start()
        return super().eventFilter(watched, event)

    def fit_first_screen(self) -> None:
        """The laboratory takes the height the first screen leaves after the header, never less than it
        needs: on a usual desktop window the whole Overview is in sight without scrolling."""
        margins = self.body.layout().contentsMargins()
        others = self.column.height() - self.lab_card.height()
        target = self.viewport().height() - margins.top() - margins.bottom() - others
        plot = next(iter(self.labs.values())).plot
        slack = max(plot.sizeHint().height() - plot.minimumHeight(), 0)   # matplotlib's hint is the figure's current size
        least = max(self.lab_card.minimumSizeHint().height(), self.lab_card.heightForWidth(self.lab_card.width()) - slack)
        self.lab_card.setMaximumHeight(max(target, least))      # wrapped controls (a narrow window) count
