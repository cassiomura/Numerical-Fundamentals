# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: page_views.py
# ==============================================================================
"""
The pages of a chapter (gui/chapter_pages.py) on screen, the same views for every chapter:

- OverviewView: header, a session-only FEA toggle, and a dominant laboratory. Its contextual
  command requests a small unit of real Python in the side panel; there are no theory cards
  or journey footer.
- DocumentView: the preserved FEA application page, with prose, formulas and experiments; in chapter 5 it is where a
  bridge from a real case of the Benchmark lands (ArrivalCard, CaseTableView; BridgeContext).
Both keep their labs in `labs` (key -> LabView), so the window can take a snapshot of each before leaving the page and
give it back when the reader returns (state preservation). Texts come through localize.page_text by key.
"""
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.base import sci
from numerical_fundamentals.gui import chapter_pages as cp
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.lab_views import FlowLayout, LabView
from numerical_fundamentals.gui.localize import page_text
from numerical_fundamentals.gui.widgets import formula_label, prose_label
from numerical_fundamentals.i18n import current_language, get_text
from numerical_fundamentals.integration import legendre_rule

VALUE_DIGITS = 12                  # digits shown of the generated Gauss points and weights

@dataclass(frozen=True)
class BridgeContext:
    """What the product window gave this wing for the bridges (cae_fundamentals/shell/bridges.py): the catalog of the
    cases (GaussCase), the case the reader came from, whether the links lead anywhere (False: the wing alone), and the
    wing the reader came from when it is not the Benchmark ("lab": a bench of that element, not the fixed case)."""
    catalog: tuple = ()
    arrival: str | None = None
    linked: bool = False
    origin: str | None = None

    def case(self, name: str | None):
        return next((case for case in self.catalog if case.case == name), None)

def case_title(case) -> str:
    return case.titles.get(current_language(), case.titles["en"])

def rule_text(rule) -> str:
    """One rule of an element: "2 × 2 × 2 = 8 points", "axial: 2 points"."""
    if rule.dimension == 1:
        text = get_text("bridge.points", count=rule.order)
    else:
        text = get_text("bridge.grid", grid=" × ".join([str(rule.order)] * rule.dimension), count=rule.order ** rule.dimension)
    return get_text("bridge.rule.part", part=get_text(f"bridge.part.{rule.part}"), rule=text) if rule.part else text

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
    """Header, optional FEA access and the dominant experiment; code opens alongside it."""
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
        title_row = QHBoxLayout()
        title_row.addWidget(QLabel(title, objectName="PageTitle"), 1)
        self.fea_toggle = QPushButton(get_text("app.show_fea"), objectName="FeaToggle", checkable=True)
        self.fea_toggle.setToolTip(get_text("app.show_fea_tip"))
        self.fea_toggle.setCursor(Qt.PointingHandCursor)
        title_row.addWidget(self.fea_toggle, 0)
        layout.addLayout(title_row)
        lead = prose_label(page_text(f"{base}.lead", overview.lead), "PageLead")
        lead.setMaximumWidth(980)
        layout.addWidget(lead)
        layout.addSpacing(4)
        title = page_text(f"{base}.lab_title", overview.lab_title) if overview.lab_title else ""
        self.lab_card = self.add_lab(overview.lab, snapshots.get(overview.lab), title, dominant=True)
        layout.addWidget(self.lab_card, 1)
        layout.addSpacing(4)
        self.cards = []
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
    case_requested = Signal(str)             # a fixed case, asked from the table of the cases
    back_requested = Signal()                # back to the Benchmark as it was left

    def __init__(self, design: cp.ChapterDesign, page: cp.Page, snapshots: dict[str, dict], ink: str,
                 bridge_context: BridgeContext | None = None, parent: QWidget | None = None):
        super().__init__(DOCUMENT_COLUMN, parent)
        self.design, self.page, self.ink = design, page, ink
        self.bridge_context = bridge_context or BridgeContext()
        self.arrival: ArrivalCard | None = None
        self.case_table: CaseTableView | None = None
        self.rule_study: RuleStudyView | None = None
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
        if isinstance(block, cp.Arrival):
            self.arrival = ArrivalCard(self.bridge_context)
            self.arrival.back_requested.connect(self.back_requested.emit)
            return self.arrival
        if isinstance(block, cp.RuleStudy):
            self.rule_study = RuleStudyView(self.bridge_context)
            return self.rule_study
        if isinstance(block, cp.CaseTable):
            self.case_table = CaseTableView(self.bridge_context)
            self.case_table.case_requested.connect(self.case_requested.emit)
            return self.case_table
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

class ArrivalCard(QFrame):
    """Where a bridge from a real case lands: the case, its element, the Gauss-Legendre rule of each part and the points
    and weights that legendre_rule generates for each n; without a case, an invitation to choose one below. From the
    LAB, the element of its bench (the fixed case only lends its catalog entry) and the way back to the LAB."""
    case_requested = Signal(str)
    back_requested = Signal()                # back to the wing it came from as it was left (the Benchmark or the LAB)

    def __init__(self, context: BridgeContext, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ArrivalCard")
        self.case = context.case(context.arrival)
        self.values: dict[int, list[tuple[str, str]]] = {}
        self.rule_labels: list[QLabel] = []
        self.back_button: QPushButton | None = None
        column = QVBoxLayout(self)
        column.setContentsMargins(22, 16, 22, 18)
        column.setSpacing(8)
        self.case_label = QLabel("", objectName="ArrivalCase", wordWrap=True)
        self.element_label = QLabel("", objectName="PageProse", wordWrap=True)
        if self.case is None:
            column.addWidget(prose_label(get_text("bridge.no_case"), "PageProse"))
            return
        from_lab = context.origin == "lab"
        self.heading = QLabel(get_text("bridge.from_lab" if from_lab else "bridge.from_case"), objectName="SectionStep")
        column.addWidget(self.heading)
        self.case_label.setText(case_title(self.case))
        self.element_label.setText(get_text("bridge.element", element=self.case.element))
        column.addWidget(self.case_label)
        self.case_label.setVisible(not from_lab)
        column.addWidget(self.element_label)
        for rule in self.case.rules:
            label = QLabel(rule_text(rule), objectName="RuleText")
            self.rule_labels.append(label)
            column.addWidget(label)
        for order in sorted({rule.order for rule in self.case.rules}):
            points, weights = legendre_rule(order)
            self.values[order] = [(f"{z:+.{VALUE_DIGITS}f}", f"{w:.{VALUE_DIGITS}f}")
                                  for z, w in zip(points, weights, strict=True)]
            column.addWidget(QLabel(get_text("bridge.values", n=order), objectName="LabControlLabel"))
            grid = QGridLayout()
            grid.setContentsMargins(12, 0, 0, 0)
            grid.setHorizontalSpacing(28)
            grid.setVerticalSpacing(2)
            for row, (z, w) in enumerate(self.values[order]):
                grid.addWidget(QLabel(z, objectName="RuleValue"), row, 0)
                grid.addWidget(QLabel(w, objectName="RuleValue"), row, 1)
            grid.setColumnStretch(2, 1)
            column.addLayout(grid)
        if context.linked:
            self.back_button = QPushButton(get_text("bridge.back_lab" if from_lab else "bridge.back"), objectName="LabLink")
            self.back_button.setCursor(Qt.PointingHandCursor)
            self.back_button.clicked.connect(lambda _checked=False: self.back_requested.emit())
            row = QHBoxLayout()
            row.addWidget(self.back_button)
            row.addStretch(1)
            column.addLayout(row)

    def rule_texts(self) -> list[str]:
        return [label.text() for label in self.rule_labels]

class RuleStudyTable(QWidget):
    """The study of one part: n per direction, the points, how much [k] still changes on the regular element and on the
    distorted copy; the row of the code's rule marked, and one sentence read from the numbers."""

    def __init__(self, part, element: str, parent: QWidget | None = None):
        super().__init__(parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 6, 0, 6)
        column.setSpacing(6)
        self.title = QLabel(get_text(f"bridge.part.{part.part}") if part.part else element, objectName="AsideTitle")
        column.addWidget(self.title)
        last = part.rows[-1].order
        if part.exact_from is None:
            reading = get_text("bridge.study.never", last=last)
        elif part.used_order is not None and part.used_order < part.exact_from:
            reading = get_text("bridge.study.reduced", used=part.used_order, exact=part.exact_from)
        elif part.used_order is not None and part.used_order > part.exact_from:
            reading = get_text("bridge.study.above", used=part.used_order, exact=part.exact_from)
        else:
            reading = get_text("bridge.study.exact", used=part.used_order, exact=part.exact_from)
        self.reading = prose_label(reading, "PageProse")
        column.addWidget(self.reading)
        grid = QGridLayout()
        grid.setHorizontalSpacing(26)
        grid.setVerticalSpacing(2)
        for k, key in enumerate(("bridge.study.n", "bridge.study.points", "bridge.study.regular", "bridge.study.distorted")):
            grid.addWidget(QLabel(get_text(key), objectName="MetricTitle"), 0, k)
        self.cells: dict[int, list[QLabel]] = {}
        for row, study_row in enumerate(part.rows, start=1):
            texts = [str(study_row.order), str(study_row.points), sci(study_row.regular),
                     "—" if study_row.distorted is None else sci(study_row.distorted)]
            cells = [QLabel(text, objectName="StudyValue") for text in texts]
            for k, cell in enumerate(cells):
                cell.setProperty("used", study_row.order == part.used_order)
                grid.addWidget(cell, row, k)
            self.cells[study_row.order] = cells
        grid.setColumnStretch(4, 1)
        column.addLayout(grid)

    def used_row(self) -> int | None:
        return next((order for order, cells in self.cells.items() if cells[0].property("used")), None)

    def row_texts(self, order: int) -> list[str]:
        return [cell.text() for cell in self.cells[order]]

class RuleStudyView(QWidget):
    """The integration-order study of the element of the case (cae_fundamentals/integration_study.py, through the
    bridges' contract): one table per part; without a case, a line that asks for one."""

    def __init__(self, context: BridgeContext, parent: QWidget | None = None):
        super().__init__(parent)
        from cae_fundamentals.shell.bridges import rule_study
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        case = context.case(context.arrival)
        self.tables: list[RuleStudyTable] = []
        if case is None:
            column.addWidget(QLabel(get_text("bridge.study.no_case"), objectName="LabCaption", wordWrap=True))
            return
        for part in rule_study(case.element):
            table = RuleStudyTable(part, case.element)
            self.tables.append(table)
            column.addWidget(table)

class CaseTableView(QWidget):
    """The fixed cases with Gauss-Legendre points: case, element, rule. With the bridges on, each case is a link back to
    it in the Benchmark, and the case the reader came from is marked."""
    case_requested = Signal(str)

    def __init__(self, context: BridgeContext, parent: QWidget | None = None):
        super().__init__(parent)
        self.arrival = context.arrival if context.linked and context.origin is None else None   # a bench is no case
        self.rows: dict[str, QPushButton] = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 4, 0, 4)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(4)
        for column, key in enumerate(("bridge.table.case", "bridge.table.element", "bridge.table.rule")):
            grid.addWidget(QLabel(get_text(key), objectName="MetricTitle"), 0, column)
        for row, case in enumerate(context.catalog, start=1):
            if context.linked:
                link = QPushButton(case_title(case), objectName="CaseRow")
                link.setCursor(Qt.PointingHandCursor)
                link.setProperty("arrival", case.case == self.arrival)
                link.clicked.connect(lambda _checked=False, name=case.case: self.case_requested.emit(name))
                self.rows[case.case] = link
                grid.addWidget(link, row, 0, Qt.AlignLeft)
            else:
                grid.addWidget(QLabel(case_title(case), objectName="PageProse"), row, 0)
            grid.addWidget(QLabel(case.element, objectName="RuleValue"), row, 1)
            grid.addWidget(QLabel("; ".join(rule_text(rule) for rule in case.rules), objectName="RuleText"), row, 2)
        grid.setColumnStretch(2, 1)

    def highlighted(self) -> str | None:
        return self.arrival if self.arrival in self.rows else None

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
