# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: page_views.py
# ==============================================================================
"""
The pages of a chapter (gui/chapter_pages.py) on screen, the same views for every chapter:

- OverviewView: header (overline, title, one sentence) -> the laboratory card, wide (its title, the LabView) ->
  "Explore the fundamentals": one card per fundamentals page, with the page's number, icon and name (side by side, or
  one per row when the window is too narrow for them), and a link to the FEA application page -> one quiet line that
  places the chapter in the journey of the six.
- DocumentView: a fundamentals page or the FEA application page: header (overline, title, question), its sections in
  the order observe -> experiment -> explain (a fundamentals page), each made of prose, formulas, labs, expandable
  details, asides, a process chain and the readable code (opened in the code panel); links to the previous and next
  pages at the end.

Both keep their labs in `labs` (key -> LabView), so the window can take a snapshot of each before leaving the page and
give it back when the reader returns (state preservation). Texts come through localize.page_text by key.
"""
from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.gui import chapter_pages as cp
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.lab_views import FlowLayout, LabView
from numerical_fundamentals.gui.localize import page_text
from numerical_fundamentals.gui.widgets import formula_label, prose_label
from numerical_fundamentals.i18n import get_text

OVERVIEW_COLUMN = 1320             # pixels: the Overview is the laboratory's page, wide
DOCUMENT_COLUMN = 1040             # a fundamentals page: a reading column, its labs as wide as the column

def overline_label(text: str, name: str = "PageOverline") -> QLabel:
    label = QLabel(text.upper(), objectName=name)
    font = label.font()
    font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
    label.setFont(font)
    return label

def page_number(design: cp.ChapterDesign, name: str) -> int:
    return [page.name for page in design.fundamentals].index(name) + 1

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
        if hasattr(self, "page_requested"):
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
class FundamentalCard(QFrame):
    """One fundamentals page on the Overview: number, icon and the page's name; a click (or Enter) opens it."""
    clicked = Signal(str)

    def __init__(self, page: str, number: int, icon: str, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("FundamentalCard")
        self.page = page
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(title)
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 12, 16, 12)
        row.setSpacing(14)
        row.addWidget(QLabel(f"{number:02d}", objectName="CardNumber"), 0, Qt.AlignVCenter)
        picture = QLabel(objectName="CardIcon")
        picture.setPixmap(style.icon(icon, style.THEME.accent).pixmap(QSize(30, 30), self.devicePixelRatioF()))
        row.addWidget(picture, 0, Qt.AlignVCenter)
        row.addWidget(QLabel(title, objectName="CardTitle", wordWrap=True), 1)
        row.addWidget(QLabel("→", objectName="CardArrow"), 0, Qt.AlignVCenter)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.page)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit(self.page)
        else:
            super().keyPressEvent(event)

class OverviewView(PageScroll):
    """Header -> the dominant laboratory -> the fundamentals cards and the FEA link -> the journey line."""
    page_requested = Signal(str)

    def __init__(self, design: cp.ChapterDesign, snapshots: dict[str, dict], parent: QWidget | None = None):
        super().__init__(OVERVIEW_COLUMN, parent)
        n = design.chapter
        chapter = CHAPTERS[n]
        overview = design.overview
        base = f"page.{n}.overview"
        layout = self.layout_
        layout.addWidget(overline_label(get_text("page.chapter_overline", label=chapter.label)))
        title = page_text(f"{base}.title", overview.title) if overview.title else get_text(f"chapter.{n}.title", chapter.title)
        layout.addWidget(QLabel(title, objectName="PageTitle"))
        lead = prose_label(page_text(f"{base}.lead", overview.lead), "PageLead")
        lead.setMaximumWidth(980)
        layout.addWidget(lead)
        layout.addSpacing(4)
        title = page_text(f"{base}.lab_title", overview.lab_title) if overview.lab_title else ""
        self.lab_card = self.add_lab(overview.lab, snapshots.get(overview.lab), title, dominant=True)
        layout.addWidget(self.lab_card, 1)
        layout.addSpacing(4)
        heading = QHBoxLayout()
        heading.addWidget(QLabel(get_text("page.explore_fundamentals"), objectName="SectionLabel"))
        heading.addStretch(1)
        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.cards_layout = cards
        self.cards: list[FundamentalCard] = []
        for number, page in enumerate(design.fundamentals, start=1):
            widget = FundamentalCard(page.name, number, page.icon, page_text(f"page.{n}.{page.name}.title", page.title))
            widget.clicked.connect(self.page_requested.emit)
            cards.addWidget(widget, 1)
            self.cards.append(widget)
        link = QPushButton(get_text("page.fea_link"), objectName="FeaLink")
        link.setIcon(style.icon("fea", style.THEME.accent))
        link.setCursor(Qt.PointingHandCursor)
        link.setToolTip(page_text(f"{base}.fea", overview.fea))
        link.clicked.connect(lambda: self.page_requested.emit(cp.FEA))
        self.fea_link = link
        heading.addWidget(link)
        layout.addLayout(heading)
        self.fit_timer = QTimer(self, singleShot=True, interval=0)
        self.fit_timer.timeout.connect(self.fit_first_screen)
        layout.addLayout(cards)
        journey = QHBoxLayout()                                     # the chapter in the journey of the six, one quiet line
        journey.setSpacing(10)
        journey.addWidget(overline_label(get_text("page.journey"), "JourneyLabel"), 0, Qt.AlignTop)
        journey.addWidget(prose_label(page_text(f"{base}.journey", overview.journey), "JourneyLine"), 1)
        layout.addLayout(journey)
        self.labs[overview.lab].installEventFilter(self)            # a lab whose content grows (a mode) fits again

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_timer.start()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.LayoutRequest:
            self.fit_timer.start()
        return super().eventFilter(watched, event)

    def fit_first_screen(self) -> None:
        """The laboratory takes the height the first screen leaves after the header and the cards, never less than it
        needs: on a usual desktop window the whole Overview is in sight without scrolling."""
        margins = self.body.layout().contentsMargins()
        room = self.viewport().width() - margins.left() - margins.right()
        needed = sum(card.minimumSizeHint().width() for card in self.cards) + self.cards_layout.spacing() * (len(self.cards) - 1)
        direction = QBoxLayout.LeftToRight if needed <= room else QBoxLayout.TopToBottom     # a narrow window: one card per row
        if self.cards_layout.direction() != direction:
            self.cards_layout.setDirection(direction)
        others = self.column.height() - self.lab_card.height()
        target = self.viewport().height() - margins.top() - margins.bottom() - others
        plot = next(iter(self.labs.values())).plot
        slack = max(plot.sizeHint().height() - plot.minimumHeight(), 0)   # matplotlib's hint is the figure's current size
        least = max(self.lab_card.minimumSizeHint().height(), self.lab_card.heightForWidth(self.lab_card.width()) - slack)
        self.lab_card.setMaximumHeight(max(target, least))      # wrapped controls (a narrow window) count

# ------------------------------------------------------------------------------
# A fundamentals page, or the FEA application page
# ------------------------------------------------------------------------------
class ExpandableBlock(QFrame):
    """Specialist details, closed until the reader opens them."""

    def __init__(self, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Expandable")
        self.button = QToolButton(objectName="Expander", checkable=True)
        self.button.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.button.setCursor(Qt.PointingHandCursor)
        self.title = title
        self.body = QWidget(objectName="ExpandBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(16, 4, 4, 8)
        self.body_layout.setSpacing(10)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.button, 0, Qt.AlignLeft)
        layout.addWidget(self.body)
        self.button.toggled.connect(self.set_open)
        self.set_open(False)

    def set_open(self, opened: bool) -> None:
        self.body.setVisible(opened)
        self.button.setText(("▾  " if opened else "▸  ") + self.title)

class DocumentView(PageScroll):
    """A fundamentals page or the FEA application page: its header, its sections, its neighbours."""
    page_requested = Signal(str)
    code_requested = Signal(str, str)        # topic, title

    def __init__(self, design: cp.ChapterDesign, page: cp.Page, snapshots: dict[str, dict], ink: str,
                 parent: QWidget | None = None):
        super().__init__(DOCUMENT_COLUMN, parent)
        self.design, self.page, self.ink = design, page, ink
        self.snapshots_in = snapshots
        self.prefix = f"page.{design.chapter}.{page.name}"
        self.expandables: list[ExpandableBlock] = []
        layout = self.layout_
        layout.setSpacing(14)
        if page.name == cp.FEA:
            overline = get_text("page.fea_overline")
        else:
            overline = get_text("page.fundamentals_overline", number=f"{page_number(design, page.name):02d}")
        layout.addWidget(overline_label(overline))
        self.title = page_text(f"{self.prefix}.title", page.title)
        layout.addWidget(QLabel(self.title, objectName="PageTitle", wordWrap=True))
        layout.addWidget(prose_label(page_text(f"{self.prefix}.question", page.question), "PageLead"))
        for section in page.sections:
            layout.addSpacing(14)
            key = f"{self.prefix}.{section.id}"
            if section.step:
                layout.addWidget(overline_label(get_text(f"page.step.{section.step}"), "SectionStep"))
            layout.addWidget(QLabel(page_text(f"{key}.title", section.title), objectName="SectionHeadline", wordWrap=True))
            for block in section.blocks:
                widget = self.block_widget(block, key)
                if widget is not None:
                    layout.addWidget(widget)
        layout.addSpacing(20)
        layout.addWidget(self.neighbours())
        layout.addStretch(1)

    def block_widget(self, block, key: str) -> QWidget | None:
        if isinstance(block, cp.Prose):
            return prose_label(page_text(f"{key}.{block.id}", block.text), "PageProse")
        if isinstance(block, cp.Bullets):
            return self.bullets([page_text(f"{key}.{block.id}.{i}", item) for i, item in enumerate(block.items)])
        if isinstance(block, cp.Formula):
            latex = page_text(f"{key}.{block.id}", block.latex) if block.id else block.latex
            holder = QWidget(objectName="FormulaRow")
            row = QHBoxLayout(holder)
            row.setContentsMargins(18, 4, 0, 4)
            row.addWidget(formula_label(latex, self.ink, self.devicePixelRatioF()))
            row.addStretch(1)
            return holder
        if isinstance(block, cp.Lab):
            title = page_text(f"{key}.{block.id}", block.title) if block.title else ""
            return self.add_lab(block.key, self.snapshots_in.get(block.key), title)
        if isinstance(block, cp.Code):
            button = QPushButton(get_text("topic.code_button"), objectName="CodeLink")
            button.setToolTip(get_text("topic.code_tip"))
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda: self.code_requested.emit(block.topic, self.title))
            holder = QWidget()
            row = QHBoxLayout(holder)
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(button)
            row.addStretch(1)
            return holder
        if isinstance(block, cp.Chain):
            return ChainView([page_text(f"{key}.{block.id}.{i}", step) for i, step in enumerate(block.steps)])
        if isinstance(block, cp.Expandable):
            expandable = ExpandableBlock(page_text(f"{key}.{block.id}.title", block.title))
            for inner in block.blocks:
                widget = self.block_widget(inner, f"{key}.{block.id}")
                if widget is not None:
                    expandable.body_layout.addWidget(widget)
            self.expandables.append(expandable)
            return expandable
        if isinstance(block, cp.Aside):
            aside = QFrame(objectName="Aside")
            aside.setProperty("kind", block.kind)
            column = QVBoxLayout(aside)
            column.setContentsMargins(20, 14, 18, 16)
            column.setSpacing(10)
            head = QHBoxLayout()
            if block.kind == "fea":
                icon = QLabel()
                icon.setPixmap(style.icon("fea", style.THEME.accent).pixmap(QSize(18, 18), self.devicePixelRatioF()))
                head.addWidget(icon)
            head.addWidget(QLabel(page_text(f"{key}.{block.id}.title", block.title), objectName="AsideTitle"))
            head.addStretch(1)
            column.addLayout(head)
            for inner in block.blocks:
                widget = self.block_widget(inner, f"{key}.{block.id}")
                if widget is not None:
                    column.addWidget(widget)
            return aside
        return None

    @staticmethod
    def bullets(items: list[str]) -> QWidget:
        holder = QWidget()
        grid = QGridLayout(holder)
        grid.setContentsMargins(6, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        for row, text in enumerate(items):
            grid.addWidget(QLabel("•", objectName="Bullet"), row, 0, Qt.AlignTop)
            grid.addWidget(prose_label(text, "PageProse"), row, 1)
        grid.setColumnStretch(1, 1)
        return holder

    def neighbours(self) -> QWidget:
        """Links to the previous and the next page of the chapter (the Overview before the first)."""
        names = [page.name for page in self.design.pages]
        index = names.index(self.page.name)
        holder = QFrame(objectName="PageFooter")
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 14, 0, 0)
        previous = names[index - 1] if index > 0 else "overview"
        targets = [(previous, "page.previous")]
        if index + 1 < len(names):
            targets.append((names[index + 1], "page.next"))
        for k, (target, text) in enumerate(targets):
            if target == "overview":
                title = get_text("list.overview")
            else:
                page = self.design.page(target)
                title = page_text(f"page.{self.design.chapter}.{target}.title", page.title)
            button = QPushButton(get_text(text, title=title), objectName="PageNavigation")
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, t=target: self.page_requested.emit(t))
            if k:
                row.addStretch(1)
            row.addWidget(button)
        return holder

class ChainView(QWidget):
    """A process as steps joined by arrows: field -> element -> system -> nodal values -> result."""

    def __init__(self, steps: list[str], parent: QWidget | None = None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 6, 0, 6)
        row.setSpacing(6)
        for k, step in enumerate(steps):
            if k:
                row.addWidget(QLabel("→", objectName="ChainArrow"), 0, Qt.AlignVCenter)
            chip = prose_label(step, "ChainStep")
            chip.setAlignment(Qt.AlignCenter)
            chip.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            row.addWidget(chip, 1)
