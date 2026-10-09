# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: widgets.py
# ==============================================================================
"""
Building blocks of the main window:

- TopicList:      the left column: the chapter's Overview, its topics and Compare; for a redesigned chapter, the
                  Overview, the "Fundamentals" group (numbered) and, after a rule, "FEA application";
- SectionHeading: a numbered-free heading over a rule, inside the topic page;
- EquationRow:    one numbered equation, typeset in Computer Modern by matplotlib's
                  mathtext, with a "?" button that opens its theory;
- ViewTitleBar:   the title above the page (the topic, what is shown, the step);
- DetailsPanel:   the right column: the theory behind one equation, the Python code
                  of a method (coloured as VS Code does) with its parts, or the note of a case;
- Illustration:   the still picture of a topic's idea (illustrations.py), clickable;
- NoteBadge:      the note of the open case (verified, known difference, expected failure);
- CaseBox:        a combo box that ignores the mouse wheel unless it has the focus;
- Stepper:        first / previous / next / last / play over the steps of a method;
- BookTable:      the method's table in the book's layout, the current row highlighted;
- CoreView:       the Overview card of a chapter: per topic its principle, then its picture;
- PlotCanvas:     a matplotlib figure inside the window.
"""
import html
import io
import re
from functools import cache

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap, QSyntaxHighlighter, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QListWidget,
                               QListWidgetItem, QPlainTextEdit, QScrollArea, QSizePolicy, QStyledItemDelegate, QTableWidget,
                               QTableWidgetItem, QTextEdit, QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals.cases import CaseNote, Topic
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.code_notes import MethodCode, anchor_lines, locations, python_tokens, readable_source
from numerical_fundamentals.gui.core import CoreCard, CoreItem
from numerical_fundamentals.gui.equations import Equation
from numerical_fundamentals.gui.prose import prose_html
from numerical_fundamentals.gui.summaries import format_number
from numerical_fundamentals.gui.theory import Theory, TheoryStep
from numerical_fundamentals.i18n import current_language, get_text
from numerical_fundamentals.results import IterationTable

EQUATION_FONT_SIZE = 14      # points
EQUATION_MARGIN = 0.05       # inches of blank border (mathtext's tight crop alone cuts the end of square roots)
THEORY_PANEL_WIDTH = 380
CODE_PANEL_WIDTH = 520
ICON_SIZE = QSize(16, 16)
TILE_SIZE = QSize(360, 270)          # an illustration on the Overview (4:3, as they are drawn)
OVERVIEW_WIDTH = 1040                # the Overview's reading column: about 80 characters of text beside a picture
TOPIC_PICTURE_SIZE = QSize(440, 330)
THEORY_PICTURE_SIZE = QSize(352, 264)

@cache
def render_equation(latex: str, color: str, pixel_ratio: float = 1.0) -> QPixmap:
    """Typeset a mathtext formula in Computer Modern, sharp for this screen's scaling (pixel_ratio)."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg   # imported on first use (about 0.2 s)
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties

    figure = Figure()
    FigureCanvasAgg(figure)
    latex = re.sub(r"\\d?frac\b", r"\\dfrac", latex)        # display fractions, as in a book
    figure.text(0, 0, latex, color=color, fontproperties=FontProperties(size=EQUATION_FONT_SIZE, math_fontfamily="cm"))
    buffer = io.BytesIO()
    figure.savefig(buffer, dpi=96 * pixel_ratio, format="png", transparent=True, bbox_inches="tight", pad_inches=EQUATION_MARGIN)
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    pixmap.setDevicePixelRatio(pixel_ratio)
    return pixmap

def illustration_pixmap(topic: str, width: int, height: int, pixel_ratio: float = 1.0) -> QPixmap:
    """The still picture of a topic (illustrations.py) without its title, drawn at this size, sharp for this screen's scaling,
    with its words in the language chosen."""
    return _illustration_pixmap(topic, width, height, pixel_ratio, current_language())

@cache
def _illustration_pixmap(topic: str, width: int, height: int, pixel_ratio: float, language: str) -> QPixmap:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from numerical_fundamentals.illustrations import draw_illustration
    dpi = 96
    figure = Figure(figsize=(width / dpi, height / dpi))
    FigureCanvasAgg(figure)
    scale = height / 300                         # the pictures are designed at about 400 x 300 pixels
    draw_illustration(figure, topic, caption_size=13 * scale, titled=False)    # the headline beside it is its title
    buffer = io.BytesIO()
    figure.savefig(buffer, dpi=dpi * pixel_ratio, format="png", facecolor=figure.get_facecolor())
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    pixmap.setDevicePixelRatio(pixel_ratio)
    return pixmap

class Illustration(QLabel):
    """The still picture of a topic's idea; on the Overview a click opens the topic."""
    clicked = Signal(str)                 # topic name

    def __init__(self, size: QSize, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Illustration")
        self.picture_size = size
        self.topic: str | None = None
        self.setFixedSize(size)

    def show_topic(self, topic: str) -> None:
        self.topic = topic
        try:
            self.setPixmap(illustration_pixmap(topic, self.picture_size.width(), self.picture_size.height(),
                                               self.devicePixelRatioF()))
        except Exception as error:        # a picture that cannot be drawn must never close the window
            self.setText(f"(no picture: {error})")

    def mousePressEvent(self, event) -> None:
        if self.topic is not None:
            self.clicked.emit(self.topic)
        super().mousePressEvent(event)

class PythonHighlighter(QSyntaxHighlighter):
    """The colours of VS Code's Dark+ theme on the code of a method (tokens from code_notes.python_tokens)."""

    def __init__(self, document, source: str):
        super().__init__(document)
        self.formats = {}
        for kind, color in style.CODE_COLORS.items():
            text_format = QTextCharFormat()
            text_format.setForeground(QColor(color))
            self.formats[kind] = text_format
        self.tokens: dict[int, list] = {}
        for line, column, length, kind in python_tokens(source):
            self.tokens.setdefault(line, []).append((column, length, kind))
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        for column, length, kind in self.tokens.get(self.currentBlock().blockNumber(), ()):
            self.setFormat(column, length, self.formats[kind])

def formula_label(latex: str, ink: str, pixel_ratio: float) -> QLabel:
    """A formula typeset in Computer Modern; its LaTeX source if it cannot be rendered (never breaks the window)."""
    label = QLabel()
    try:
        label.setPixmap(render_equation(latex, ink, pixel_ratio))
    except Exception:
        label.setText(latex)
    return label

def prose_label(text: str, name: str = "Prose") -> QLabel:
    """A paragraph of explanation: its notation typeset (prose.py), a reading font and a book's leading."""
    label = QLabel(prose_html(text), objectName=name, wordWrap=True)
    label.setTextFormat(Qt.RichText)
    return label

def rich_tooltip(text: str) -> str:
    """Rich text, so that Qt wraps long explanations."""
    return f"<p>{html.escape(text)}</p>"

def repolish(widget: QWidget) -> None:
    """Apply the style sheet again after a dynamic property changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)

def clear_layout(layout) -> None:
    while layout.count():
        widget = layout.takeAt(0).widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()

class EquationRow(QWidget):
    """One numbered equation: the formula, a "?" button that opens its theory, and the number (n) at the right."""
    help_requested = Signal(str)      # key of the equation

    def __init__(self, equation: Equation, number: int, ink: str = style.THEME.text, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("EquationRow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.equation = equation

        self.formula = formula_label(equation.latex, ink, self.devicePixelRatioF())
        self.formula.setToolTip(rich_tooltip(equation.explanation))
        self.help_button = QToolButton(objectName="HelpMark", text="?")
        self.help_button.setCursor(Qt.PointingHandCursor)
        self.help_button.setToolTip(rich_tooltip(get_text("panel.theory_tip", explanation=equation.explanation)))
        self.help_button.clicked.connect(lambda: self.help_requested.emit(self.equation.key))
        self.number = QLabel(f"({number})", objectName="EquationNumber")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 3, 2, 3)
        layout.setSpacing(6)
        layout.addWidget(self.formula)
        layout.addWidget(self.help_button)
        layout.addStretch(1)
        layout.addWidget(self.number)
        self.set_highlighted(False)
        self.set_help_open(False)

    def set_highlighted(self, highlighted: bool) -> None:
        """Mark this equation as the one behind the result on screen."""
        self.setProperty("highlighted", highlighted)
        repolish(self)

    def set_help_open(self, is_open: bool) -> None:
        """Mark the "?" whose theory is open in the theory panel."""
        self.help_button.setProperty("open", is_open)
        repolish(self.help_button)

class ListDelegate(QStyledItemDelegate):
    """The column's items as Qt draws them, but a separator is a thin rule."""

    def paint(self, painter, option, index) -> None:
        if index.data(Qt.UserRole + 1) == "Separator":
            painter.save()
            painter.setPen(QColor(style.THEME.border))
            y = option.rect.center().y()
            painter.drawLine(option.rect.left() + 14, y, option.rect.right() - 14, y)
            painter.restore()
            return
        super().paint(painter, option, index)

class TopicList(QListWidget):
    """
    The left column: the chapter's Overview, a heading, its topics (a planned one,
    announced by the syllabus but not built yet, in grey), and Compare. A redesigned
    chapter (gui/chapter_pages.py) has the Overview, a "Fundamentals" group with its
    numbered pages, a rule and its "FEA application" page.
    """
    OVERVIEW, COMPARE, FEA = "overview", "compare", "fea"

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TopicList")
        self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setItemDelegate(ListDelegate(self))
        self.setIconSize(QSize(16, 16))

    def fill_design(self, heading: str, pages: list[tuple[str, str, str]], fea_title: str) -> None:
        """A redesigned chapter: pages are (key, title, tooltip) of its fundamentals, in order."""
        self.blockSignals(True)
        self.clear()
        self.add_label(heading, "ChapterHeading")
        overview = self.add_entry(get_text("list.overview"), self.OVERVIEW, get_text("list.overview_tip_lab"))
        overview.setIcon(style.icon("overview", style.THEME.muted, style.THEME.accent))
        self.add_label(get_text("list.fundamentals").upper(), "ListSection")
        for number, (key, title, tip) in enumerate(pages, start=1):
            self.add_entry(f"{number:02d}   {title}", key, tip)
        separator = QListWidgetItem("")
        separator.setFlags(Qt.NoItemFlags)
        separator.setData(Qt.UserRole + 1, "Separator")
        separator.setSizeHint(QSize(10, 18))
        self.addItem(separator)
        fea = self.add_entry(fea_title, self.FEA, get_text("list.fea_tip"))
        fea.setIcon(style.icon("fea", style.THEME.muted))
        self.blockSignals(False)

    def fill(self, heading: str, topics: list[Topic], has_compare: bool) -> None:
        self.blockSignals(True)
        self.clear()
        self.add_label(heading, "ChapterHeading")
        self.add_entry(get_text("list.overview"), self.OVERVIEW, get_text("list.overview_tip"))
        self.add_label(get_text("list.topics"), "ListSection")
        for topic in topics:
            entry = self.add_entry(topic.title + (get_text("list.planned") if topic.planned else ""), topic.name, topic.principle)
            if topic.planned:
                entry.setForeground(self.palette().placeholderText())
        if has_compare:
            self.add_label("", "ListSection")
            self.add_entry(get_text("list.compare"), self.COMPARE, get_text("list.compare_tip"))
        self.blockSignals(False)

    def add_label(self, text: str, kind: str) -> None:
        item = QListWidgetItem(text)
        item.setFlags(Qt.NoItemFlags)
        item.setData(Qt.UserRole + 1, kind)
        font = QFont(style.HEADING_FONT, 12 if kind == "ChapterHeading" else 9)
        font.setBold(kind == "ChapterHeading")
        item.setFont(font)
        self.addItem(item)

    def add_entry(self, text: str, key: str, tooltip: str) -> QListWidgetItem:
        item = QListWidgetItem(text)
        item.setData(Qt.UserRole, key)
        item.setToolTip(rich_tooltip(tooltip))
        self.addItem(item)
        return item

    def key(self, item: QListWidgetItem | None) -> str | None:
        return None if item is None else item.data(Qt.UserRole)

    def select(self, key: str) -> None:
        for row in range(self.count()):
            if self.item(row).data(Qt.UserRole) == key:
                self.setCurrentRow(row)
                return

class SectionHeading(QWidget):
    """A heading over a rule inside the topic page (the steps of the look are rules, not filled bars)."""

    def __init__(self, text: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("SectionHeading")
        self.setAttribute(Qt.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 3)
        self.label = QLabel(text, objectName="SectionTitle")
        layout.addWidget(self.label)
        layout.addStretch(1)
        self.extra = QHBoxLayout()
        layout.addLayout(self.extra)

class ViewTitleBar(QWidget):
    """Title above the plot: what is shown and, smaller, the equation and the step."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ViewTitleBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.title = QLabel("", objectName="ViewTitle")
        self.subtitle = QLabel("", objectName="ViewSubtitle")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 7, 14, 7)
        layout.setSpacing(12)
        layout.addWidget(self.title, alignment=Qt.AlignBaseline)
        layout.addWidget(self.subtitle, alignment=Qt.AlignBaseline)
        layout.addStretch(1)

    def set_text(self, title: str, subtitle: str = "") -> None:
        self.title.setText(title)
        self.subtitle.setText(subtitle)

class DetailsPanel(QFrame):
    """
    The right column, opened by a "?": the theory behind one equation (a summary,
    the derivation steps typeset like the equations, the source in the
    literature), the Python code of a method with a description of its parts
    (hovering a part marks its lines in the code), or the note of a case.
    """
    closed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TheoryPanel")
        self.setMinimumWidth(THEORY_PANEL_WIDTH)

        header = QHBoxLayout()
        self.icon = QLabel(objectName="TheoryIcon")
        header.addWidget(self.icon)
        self.chip = QLabel("", objectName="TheoryChip")
        header.addWidget(self.chip)
        self.title = QLabel("", objectName="TheoryTitle", wordWrap=True)
        header.addWidget(self.title, 1)
        self.close_button = QToolButton(objectName="CloseTheory", text="✕")
        self.close_button.setToolTip(get_text("panel.close"))
        self.close_button.clicked.connect(self.close_panel)
        header.addWidget(self.close_button)

        body = QWidget(objectName="TheoryBody")
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(0, 0, 8, 0)
        self.body_layout.setSpacing(8)
        self.scroll = QScrollArea(objectName="TheoryScroll", widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidget(body)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 8, 12)
        layout.setSpacing(10)
        layout.addLayout(header)
        layout.addWidget(self.scroll, 1)
        self.kind = None
        self.hide()

    def show_theory(self, theory: Theory, number: int, ink: str, topic: str | None = None) -> None:
        """topic: the topic whose picture heads the theory (the idea before its derivation)."""
        self.kind = "theory"
        self.chip.setText(get_text("panel.theory"))
        self.title.setText(f"{theory.title} ({number})")
        clear_layout(self.body_layout)
        if topic is not None:
            picture = Illustration(THEORY_PICTURE_SIZE)
            picture.show_topic(topic)
            self.body_layout.addWidget(picture, alignment=Qt.AlignHCenter)
        self.body_layout.addWidget(prose_label(theory.summary, "TheorySummary"))
        for index, theory_step in enumerate(theory.steps, start=1):
            self.body_layout.addWidget(self.step_widget(index, theory_step, ink))
        self.body_layout.addWidget(QLabel(theory.source, objectName="Muted", wordWrap=True))
        self.body_layout.addStretch(1)
        self.show()
        self.fit_width(max(THEORY_PANEL_WIDTH, THEORY_PICTURE_SIZE.width() + 40) if topic is not None else THEORY_PANEL_WIDTH)

    def show_code(self, code: MethodCode, title: str, highlight: str) -> None:
        """The cores of a method as they run, and their parts: hovering or choosing a part marks its lines."""
        self.kind = "code"
        self.chip.setText(get_text("panel.python"))
        self.title.setText(title)
        clear_layout(self.body_layout)
        self.source_text = readable_source(code)
        self.highlight_color = QColor(highlight)
        self.source = QPlainTextEdit(self.source_text, objectName="CodeSource", readOnly=True)
        self.source.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.highlighter = PythonHighlighter(self.source.document(), self.source_text)
        lines = self.source_text.count("\n") + 1
        self.source.setFixedHeight(self.source.fontMetrics().lineSpacing() * (lines + 1) + 14)
        self.body_layout.addWidget(self.source)
        self.body_layout.addWidget(QLabel(get_text("panel.parts"), objectName="StepHeading"))
        self.parts = []
        for code_part in code.parts:
            row = PartRow(code_part.name, code_part.text, code_part.anchors)
            row.hovered.connect(self.mark_part)
            self.parts.append(row)
            self.body_layout.addWidget(row)
        for text in locations(code):
            self.body_layout.addWidget(QLabel(text, objectName="Muted", wordWrap=True))
        self.body_layout.addStretch(1)
        self.show()
        self.fit_width(CODE_PANEL_WIDTH)

    def mark_part(self, chosen: "PartRow") -> None:
        """Mark in the code the lines of the part under the mouse (and the part itself)."""
        for row in self.parts:
            row.setProperty("current", row is chosen)
            repolish(row)
        selections, first = [], None
        for anchor in chosen.anchors:
            for line in anchor_lines(self.source_text, anchor):
                block = self.source.document().findBlockByNumber(line)
                selection = QTextEdit.ExtraSelection()
                selection.format.setBackground(self.highlight_color)
                selection.format.setProperty(QTextFormat.FullWidthSelection, True)
                selection.cursor = QTextCursor(block)
                selections.append(selection)
                first = line if first is None else min(first, line)
        self.source.setExtraSelections(selections)
        if first is not None:
            self.source.setTextCursor(QTextCursor(self.source.document().findBlockByNumber(first)))
            self.source.ensureCursorVisible()

    def retranslate(self) -> None:
        """The words that stay on screen when the language changes (the content is shown again by the window)."""
        self.close_button.setToolTip(get_text("panel.close"))

    def set_icon(self, icon: QIcon) -> None:
        self.icon.setPixmap(icon.pixmap(ICON_SIZE, self.devicePixelRatioF()))

    def show_note(self, note: CaseNote, case_title: str, source: str | None) -> None:
        """The note of a case: why the result agrees with the book, why it differs, or why the method fails here."""
        self.kind = "note"
        self.chip.setText(case_title)
        self.title.setText(get_text(f"note.{note.kind}"))
        clear_layout(self.body_layout)
        for text in (note.summary, *note.details):
            self.body_layout.addWidget(prose_label(text))
        if source:
            self.body_layout.addWidget(QLabel(source, objectName="Muted", wordWrap=True))
        self.body_layout.addStretch(1)
        self.show()
        self.fit_width(THEORY_PANEL_WIDTH)

    def fit_width(self, least: int) -> None:
        """Widen the panel so that its widest formula is never cut (the text wraps, formulas cannot)."""
        margins = self.layout().contentsMargins()
        needed = (self.scroll.widget().minimumSizeHint().width() + self.scroll.verticalScrollBar().sizeHint().width()
                  + margins.left() + margins.right() + 2 * self.scroll.frameWidth())
        self.setMinimumWidth(max(least, needed))

    def step_widget(self, index: int, theory_step: TheoryStep, ink: str) -> QWidget:
        widget = QWidget()
        grid = QGridLayout(widget)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(2)
        grid.addWidget(QLabel(str(index), objectName="StepNumber"), 0, 0, Qt.AlignTop)
        grid.addWidget(QLabel(theory_step.heading, objectName="StepHeading", wordWrap=True), 0, 1)
        for row, latex in enumerate(theory_step.formulas, start=1):
            grid.addWidget(formula_label(latex, ink, self.devicePixelRatioF()), row, 1)
        grid.setColumnStretch(1, 1)
        return widget

    def close_panel(self) -> None:
        self.hide()
        self.closed.emit()

class PartRow(QLabel):
    """One part of a method's code: its name and one sentence; hovering or clicking it marks its lines."""
    hovered = Signal(object)

    def __init__(self, name: str, text: str, anchors: tuple[str, ...], parent: QWidget | None = None):
        super().__init__(prose_html(f"{name}: {text}").replace(f"{html.escape(name)}:", f"<b>{html.escape(name)}</b>:", 1), parent)
        self.setObjectName("CodePart")
        self.setTextFormat(Qt.RichText)
        self.setWordWrap(True)
        self.setCursor(Qt.PointingHandCursor)
        self.anchors = anchors

    def enterEvent(self, event) -> None:
        self.hovered.emit(self)
        super().enterEvent(event)

    def mousePressEvent(self, event) -> None:
        self.hovered.emit(self)
        super().mousePressEvent(event)

class NoteBadge(QToolButton):
    """
    The note of the open case in the status bar: a check (verified), an "!"
    (known difference) or a cross (expected failure). The tooltip is the
    summary; a click asks for the whole note.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("NoteBadge")
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(12, 12))
        self.note: CaseNote | None = None
        self.set_note(None)

    def set_note(self, note: CaseNote | None) -> None:
        self.note = note
        self.setVisible(note is not None)
        if note is None:
            return
        self.setProperty("kind", note.kind)
        repolish(self)
        self.setIcon(style.icon(note.kind, "#ffffff"))
        self.setToolTip(rich_tooltip(get_text("note.click_details", summary=note.summary)))

class CaseBox(QComboBox):
    """
    The combo box of a topic's examples. Choosing one replaces what is on
    screen, so the mouse wheel must not choose it while the page is scrolled:
    without the focus, the wheel goes to the page.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)          # the wheel alone never gives it the focus

    def wheelEvent(self, event) -> None:
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()                           # passed on to the scroll area of the page

class Stepper(QWidget):
    """|< < > >| and play: moves the plot and the highlighted row of the book's table together."""
    step_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Stepper")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.count, self.step = 1, 0
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        self.buttons = {}
        # plain glyphs: Windows draws ⏮ ⏭ ⏯ as colour emoji, foreign to the lecture look
        for name, text in (("first", "|◀"), ("previous", "◀"), ("next", "▶"), ("last", "▶|"), ("play", "")):
            button = QToolButton(objectName="StepperButton", text=text)
            layout.addWidget(button)
            self.buttons[name] = button
        layout.addStretch(1)
        self.position = QLabel("", objectName="StepperPosition")
        layout.addWidget(self.position)
        self.buttons["first"].clicked.connect(lambda: self.set_step(0))
        self.buttons["previous"].clicked.connect(lambda: self.set_step(self.step - 1))
        self.buttons["next"].clicked.connect(lambda: self.set_step(self.step + 1))
        self.buttons["last"].clicked.connect(lambda: self.set_step(self.count - 1))
        self.buttons["play"].setCheckable(True)
        self.buttons["play"].toggled.connect(self.on_play)
        self.timer = QTimer(self, interval=700)
        self.timer.timeout.connect(self.advance)
        self.retranslate()

    def retranslate(self) -> None:
        for name in ("first", "previous", "next", "last", "play"):
            self.buttons[name].setToolTip(get_text(f"stepper.{name}"))
        self.buttons["play"].setText(get_text("stepper.play"))
        self.set_step(self.step, emit=False)

    def set_range(self, count: int) -> None:
        self.count = max(1, count)
        self.set_step(self.count - 1, emit=False)

    def set_step(self, step: int, emit: bool = True) -> None:
        self.step = max(0, min(step, self.count - 1))
        self.position.setText(get_text("stepper.position", step=self.step + 1, count=self.count))
        for name in ("first", "previous"):
            self.buttons[name].setEnabled(self.step > 0)
        for name in ("next", "last"):
            self.buttons[name].setEnabled(self.step < self.count - 1)
        if emit:
            self.step_changed.emit(self.step)

    def on_play(self, playing: bool) -> None:
        if playing:
            if self.step >= self.count - 1:
                self.set_step(0)
            self.timer.start()
        else:
            self.timer.stop()

    def advance(self) -> None:
        if self.step >= self.count - 1:
            self.buttons["play"].setChecked(False)
            return
        self.set_step(self.step + 1)

class FormulaHeader(QHeaderView):
    """The column titles of a book table typeset as the book writes them (f(x_n), |x_n - x_{n-1}|), not as keys."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(Qt.Horizontal, parent)
        self.pixmaps: list[QPixmap | None] = []

    def set_formulas(self, latexes: list[str] | None, ink: str) -> None:
        """latexes: one mathtext body per column (without $); None: the plain labels of the model."""
        self.pixmaps = []
        for latex in latexes or ():
            try:
                self.pixmaps.append(render_equation(f"${latex}$", ink, self.devicePixelRatioF()))
            except Exception:             # a header that cannot be typeset keeps its key
                self.pixmaps.append(None)

    def pixmap(self, index: int) -> QPixmap | None:
        return self.pixmaps[index] if 0 <= index < len(self.pixmaps) else None

    def sectionSizeFromContents(self, index: int) -> QSize:
        size = super().sectionSizeFromContents(index)
        pixmap = self.pixmap(index)
        if pixmap is None:
            return size
        ratio = pixmap.devicePixelRatio()
        return QSize(max(size.width(), int(pixmap.width() / ratio) + 20), max(size.height(), int(pixmap.height() / ratio) + 10))

    def paintSection(self, painter, rect, index: int) -> None:
        painter.save()                    # the style sheet leaves the painter changed after drawing the section
        super().paintSection(painter, rect, index)
        painter.restore()
        pixmap = self.pixmap(index)
        if pixmap is not None:
            ratio = pixmap.devicePixelRatio()
            width, height = pixmap.width() / ratio, pixmap.height() / ratio
            painter.drawPixmap(int(rect.right() - width - 8), int(rect.center().y() - height / 2), pixmap)   # right-aligned, as the numbers

class BookTable(QTableWidget):
    """The method's table in the book's layout: its columns and symbols, one row per step, the current row highlighted."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("BookTable")
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(26)
        self.setHorizontalHeader(FormulaHeader(self))
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(False)   # a stretched last column pushes its numbers far right

    def set_table(self, table: IterationTable, headers: list[str] | None = None) -> None:
        """headers: plain-text column titles (the LaTeX headers are shown in the tooltip); default: the book's symbols, typeset."""
        self.clear()
        self.setColumnCount(len(table.columns))
        self.setRowCount(len(table.rows))
        self.horizontalHeader().set_formulas(None if headers else [c.latex for c in table.columns], style.THEME.prose)
        self.setHorizontalHeaderLabels(headers or ["" for _ in table.columns])
        for column, spec in enumerate(table.columns):
            self.horizontalHeaderItem(column).setToolTip(spec.latex)
        for r, row in enumerate(table.rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(format_number(value))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.setItem(r, c, item)

    def highlight_row(self, row: int) -> None:
        if 0 <= row < self.rowCount():
            self.selectRow(row)
            self.scrollToItem(self.item(row, 0))

def _tagged_label(tag: str, text: str) -> QLabel:
    """One sentence after a small tag in the accent colour (Why, Next)."""
    body = prose_html(text)
    head = body.index(">") + 1
    mark = f'<span style="font-style:normal; font-family:{style.HEADING_FONT}; color:{style.THEME.accent};">{tag}&nbsp;&nbsp;</span>'
    label = QLabel(body[:head] + mark + body[head:], objectName="CoreGoal", wordWrap=True)
    label.setTextFormat(Qt.RichText)
    return label

def goal_label(goal: str) -> QLabel:
    """Why a topic exists, in one sentence."""
    return _tagged_label(get_text("core.tag_why"), goal)

def next_label(leads_to: str) -> QLabel:
    """What a topic leads to: the next step of the story."""
    return _tagged_label(get_text("core.tag_next"), leads_to)

class PrincipleBlock(QWidget):
    """
    One topic as the Overview and the topic page show it: an overline, the idea as a
    headline, why the topic exists, the idea in plain words (with the formulas that
    complete the picture and a link to the topic, on the Overview), the picture beside.
    """
    topic_requested = Signal(str)       # topic name

    def __init__(self, overline: str, item: CoreItem, ink: str, picture_size: QSize | None, formulas: bool, link: bool,
                 parent: QWidget | None = None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 6, 0, 6)
        row.setSpacing(32)
        text = QVBoxLayout()
        text.setSpacing(10)
        if overline:
            text.addWidget(QLabel(overline, objectName="CoreOverline"))
        text.addWidget(QLabel(item.title, objectName="CoreHeadline", wordWrap=True))
        text.addWidget(goal_label(item.goal))
        text.addWidget(prose_label(item.text, "CoreText"))
        for latex in item.formulas if formulas else ():
            text.addWidget(formula_label(latex, ink, self.devicePixelRatioF()))
        if item.leads_to:
            text.addWidget(next_label(item.leads_to))
        if link:
            label = QLabel(f'<a href="{item.topic}">{html.escape(get_text("core.open_topic"))} &rarr;</a>', objectName="CaseLink")
            label.setTextFormat(Qt.RichText)
            label.setTextInteractionFlags(Qt.TextBrowserInteraction)
            label.linkActivated.connect(self.topic_requested.emit)
            text.addWidget(label)
        text.addStretch(1)
        row.addLayout(text, 1)
        self.picture: Illustration | None = None
        if picture_size is not None:
            self.picture = Illustration(picture_size)
            self.picture.show_topic(item.topic)
            if link:
                self.picture.setCursor(Qt.PointingHandCursor)
                self.picture.setToolTip(get_text("core.open_topic"))
                self.picture.clicked.connect(self.topic_requested.emit)
            row.addWidget(self.picture, 0, Qt.AlignTop)

class CoreView(QScrollArea):
    """The Overview card of a chapter: one block per topic, its principle on the left and its picture on the right,
    then where the chapter is at work in a finite element solver and what comes next in Quarteroni."""
    topic_requested = Signal(str)       # topic name

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CoreView")
        self.setWidgetResizable(True)
        self.body = QWidget(objectName="CoreBody")
        outer = QHBoxLayout(self.body)
        outer.setContentsMargins(28, 20, 28, 28)
        self.column = QWidget(objectName="CoreBody")
        self.column.setMaximumWidth(OVERVIEW_WIDTH)
        outer.addStretch(1)
        outer.addWidget(self.column, 10)        # centred, as wide as the room allows up to OVERVIEW_WIDTH
        outer.addStretch(1)
        self.layout_ = QVBoxLayout(self.column)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.layout_.setSpacing(10)
        self.setWidget(self.body)

    def show_card(self, card: CoreCard, heading: str, titles: dict[str, str], ink: str,
                  pictures: tuple[str, ...] = (), planned: tuple[str, ...] = ()) -> None:
        """pictures: the topics that have a still picture (a click on it opens the topic); planned: topics not built yet."""
        clear_layout(self.layout_)
        self.layout_.addWidget(QLabel(heading, objectName="CoreTitle"))
        self.layout_.addWidget(QLabel(get_text("core.intro"), objectName="Muted", wordWrap=True))
        for number, item in enumerate(card.items, start=1):
            self.layout_.addWidget(QFrame(objectName="CoreRule", frameShape=QFrame.HLine))
            title = titles.get(item.topic, item.topic)
            block = PrincipleBlock(f"{number}  ·  {title}" + (get_text("core.planned") if item.topic in planned else ""), item, ink,
                                   TILE_SIZE if item.topic in pictures else None, formulas=True, link=True)
            block.topic_requested.connect(self.topic_requested.emit)
            self.layout_.addWidget(block)
        asides = [(title, texts, "note") for title, texts in card.notes]
        asides += [(get_text("core.cae_title"), card.cae, "cae"), (get_text("core.bridge_title"), card.bridge, "bridge")]
        for title, texts, kind in asides:
            aside = QFrame(objectName="CoreAside")
            aside.setProperty("kind", kind)
            aside_layout = QVBoxLayout(aside)
            aside_layout.setContentsMargins(16, 6, 0, 6)
            aside_layout.setSpacing(8)
            aside_layout.addWidget(QLabel(title, objectName="CoreItemTitle"))
            for text in texts:
                aside_layout.addWidget(prose_label(text, "CoreText"))
            self.layout_.addSpacing(14)
            self.layout_.addWidget(aside)
        self.layout_.addStretch(1)

class PlotCanvas(QWidget):
    """A matplotlib figure inside the window (QtAgg backend); figures.draw_* draw on self.figure."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
        from matplotlib.figure import Figure
        self.figure = Figure(figsize=(6, 4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def redraw(self) -> None:
        self.canvas.draw_idle()
