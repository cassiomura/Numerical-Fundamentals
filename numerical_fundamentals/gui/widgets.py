# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: widgets.py
# ==============================================================================
"""
Building blocks of the main window:

- TopicList:      the left column: the chapter's Overview, the numbered "Fundamentals" group and, after a rule, the
                  "FEA application" page;
- DetailsPanel:   the right column: the Python code of a page (coloured as VS Code does) with its parts;
- formula_label / prose_label: a formula typeset in Computer Modern, a paragraph with its notation typeset;
- PlotCanvas:     a matplotlib figure inside the window.
"""
import html
import io
import re
from functools import cache

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap, QSyntaxHighlighter, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QScrollArea, QSizePolicy,
                               QStyledItemDelegate, QTextEdit, QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.code_notes import MethodCode, anchor_lines, locations, python_tokens, readable_source
from numerical_fundamentals.gui.prose import prose_html
from numerical_fundamentals.i18n import get_text

EQUATION_FONT_SIZE = 14      # points
EQUATION_MARGIN = 0.05       # inches of blank border (mathtext's tight crop alone cuts the end of square roots)
CODE_PANEL_WIDTH = 520
ICON_SIZE = QSize(16, 16)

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
    The left column of a chapter (gui/chapter_pages.py): the Overview, a "Fundamentals" group with its numbered pages,
    a rule and its "FEA application" page.
    """
    OVERVIEW, FEA = "overview", "fea"

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TopicList")
        self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setItemDelegate(ListDelegate(self))
        self.setIconSize(QSize(16, 16))

    def fill_design(self, heading: str, pages: list[tuple[str, str, str]], fea_title: str) -> None:
        """pages are (key, title, tooltip) of the fundamentals, in order."""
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

class DetailsPanel(QFrame):
    """
    The right column, opened by a page's "Python code" button: the readable cores of the page as they run, with a
    description of their parts (hovering a part marks its lines in the code).
    """
    closed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TheoryPanel")
        self.setMinimumWidth(CODE_PANEL_WIDTH)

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
        self.hide()

    def show_code(self, code: MethodCode, title: str, highlight: str) -> None:
        """The cores of a method as they run, and their parts: hovering or choosing a part marks its lines."""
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

    def fit_width(self, least: int) -> None:
        """Widen the panel so that its widest formula is never cut (the text wraps, formulas cannot)."""
        margins = self.layout().contentsMargins()
        needed = (self.scroll.widget().minimumSizeHint().width() + self.scroll.verticalScrollBar().sizeHint().width()
                  + margins.left() + margins.right() + 2 * self.scroll.frameWidth())
        self.setMinimumWidth(max(least, needed))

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

class PlotCanvas(QWidget):
    """A matplotlib figure inside the window (QtAgg backend); a laboratory draws on self.figure."""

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
