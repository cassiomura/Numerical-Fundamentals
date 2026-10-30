# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: widgets.py
# ==============================================================================
"""
Building blocks of the main window:

- CodePanel:      a small real-Python reading unit, optional related functions and interactive line notes;
- formula_label / prose_label: a formula typeset in Computer Modern, a paragraph with its notation typeset;
- PlotCanvas:     a matplotlib figure inside the window.
"""
import html
import io
import re
from functools import cache

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import (QColor, QIcon, QPixmap, QSyntaxHighlighter, QTextCharFormat, QTextCursor,
                           QTextFormat)
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QScrollArea, QSizePolicy,
                               QTextEdit, QToolButton, QVBoxLayout, QWidget)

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

def prose_label(text: str, name: str) -> QLabel:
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

class CodePanel(QFrame):
    """
    An optional code curiosity alongside the experiment (below it when narrow):
    one actual function first, related functions on demand, notes that highlight
    their source lines with pointer or keyboard, and a verified Humes reference.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodePanel")
        self.setMinimumWidth(CODE_PANEL_WIDTH)

        header = QHBoxLayout()
        self.icon = QLabel(objectName="CodeIcon")
        header.addWidget(self.icon)
        self.chip = QLabel("", objectName="CodeChip")
        header.addWidget(self.chip)
        self.title = QLabel("", objectName="CodeTitle", wordWrap=True)
        header.addWidget(self.title, 1)
        self.close_button = QToolButton(objectName="CloseCode", text="✕")
        self.close_button.setToolTip(get_text("panel.close"))
        self.close_button.clicked.connect(self.hide)
        header.addWidget(self.close_button)

        body = QWidget(objectName="CodeBody")
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(0, 0, 8, 0)
        self.body_layout.setSpacing(8)
        self.scroll = QScrollArea(objectName="CodeScroll", widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidget(body)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 8, 12)
        layout.setSpacing(10)
        layout.addLayout(header)
        layout.addWidget(self.scroll, 1)
        self.hide()

    def show_reading(self, reading, highlight: str) -> None:
        """One real function at first; the remaining ones open only when requested."""
        self.reading = reading
        self.function_index = 0
        self.show_function(highlight)

    def choose_function(self, index: int) -> None:
        self.function_index = index
        self.show_function(self.highlight_color.name())

    def show_function(self, highlight: str) -> None:
        reading = self.reading
        self.show_code(reading.code(reading.functions[self.function_index]), reading.title, highlight,
                       reading.note if self.function_index == 0 else get_text("panel.related_function",
                           function=reading.functions[self.function_index].__name__),
                       reading.reference, reading.functions, self.function_index)

    def show_code(self, code: MethodCode, title: str, highlight: str, note: str = "", reference: str = "",
                  functions: tuple = (), selected: int = 0) -> None:
        """Show one source unit, with optional related real functions and a verified book topic."""
        self.chip.setText(get_text("panel.python"))
        self.title.setText(title)
        clear_layout(self.body_layout)
        self.functions = QComboBox(objectName="CodeFunctions")
        self.functions.setAccessibleName(get_text("panel.functions"))
        for function in functions:
            self.functions.addItem(function.__name__)
        self.functions.setCurrentIndex(selected)
        self.functions.setToolTip(get_text("panel.functions_tip"))
        self.functions.setVisible(len(functions) > 1)
        self.functions.currentIndexChanged.connect(self.choose_function)
        self.body_layout.addWidget(self.functions)
        if note:
            self.body_layout.addWidget(prose_label(note, "CodeIntro"))
        self.source_text = readable_source(code)
        self.highlight_color = QColor(highlight)
        self.source = QPlainTextEdit(self.source_text, objectName="CodeSource", readOnly=True)
        self.source.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.highlighter = PythonHighlighter(self.source.document(), self.source_text)
        lines = self.source_text.count("\n") + 1
        self.source.setFixedHeight(self.source.fontMetrics().lineSpacing() * (lines + 1) + 14)
        self.body_layout.addWidget(self.source)
        if code.parts:
            self.body_layout.addWidget(QLabel(get_text("panel.parts"), objectName="PartsHeading"))
        self.parts = []
        for code_part in code.parts:
            row = PartRow(code_part.name, code_part.text, code_part.anchors)
            row.hovered.connect(self.mark_part)
            self.parts.append(row)
            self.body_layout.addWidget(row)
        for text in locations(code):
            self.body_layout.addWidget(QLabel(text, objectName="Muted", wordWrap=True))
        self.reference = prose_label(reference, "CodeReference")
        self.reference.setVisible(bool(reference))
        self.body_layout.addWidget(self.reference)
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

class PartRow(QLabel):
    """One part of a method's code: its name and one sentence; hovering or clicking it marks its lines."""
    hovered = Signal(object)

    def __init__(self, name: str, text: str, anchors: tuple[str, ...], parent: QWidget | None = None):
        super().__init__(prose_html(f"{name}: {text}").replace(f"{html.escape(name)}:", f"<b>{html.escape(name)}</b>:", 1), parent)
        self.setObjectName("CodePart")
        self.setTextFormat(Qt.RichText)
        self.setWordWrap(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.anchors = anchors

    def focusInEvent(self, event) -> None:
        self.hovered.emit(self)
        super().focusInEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.hovered.emit(self)
        else:
            super().keyPressEvent(event)

    def enterEvent(self, event) -> None:
        self.hovered.emit(self)
        super().enterEvent(event)

    def mousePressEvent(self, event) -> None:
        self.hovered.emit(self)
        super().mousePressEvent(event)

def forget_pending_draw(canvas) -> None:
    """matplotlib asks for a redraw (draw_idle, also on every resize) with a timer of its own, which fires even when
    the canvas was destroyed meanwhile (a page replaced in the same turn of the event loop) and then fails on a widget
    that is gone. Its redraw gives up when nothing is pending: say so when the canvas goes."""
    canvas._draw_pending = False

class PlotCanvas(QWidget):
    """A matplotlib figure inside the window (QtAgg backend); a laboratory draws on self.figure."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
        from matplotlib.figure import Figure
        self.figure = Figure(figsize=(6, 4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.destroyed.connect(lambda _gone=None, canvas=self.canvas: forget_pending_draw(canvas))
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def redraw(self) -> None:
        self.canvas.draw_idle()
