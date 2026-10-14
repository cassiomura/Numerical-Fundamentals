# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: widgets.py
# ==============================================================================
"""
Building blocks of the main window:

- TopicList:      the left column: the chapter's Overview and, after a rule, its enabled optional FEA page;
- CodePanel:      a small real-Python reading unit, optional related functions and interactive line notes;
- formula_label / prose_label: a formula typeset in Computer Modern, a paragraph with its notation typeset;
- PlotCanvas:     a matplotlib figure inside the window.
"""
import html
import io
import re
from functools import cache

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QPainter, QPen, QPixmap, QSyntaxHighlighter, QTextCharFormat, QTextCursor,
                           QTextFormat)
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QScrollArea, QSizePolicy,
                               QStyle, QStyledItemDelegate, QTextEdit, QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals import palette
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

ROLE_KIND, ROLE_NUMBER, ROLE_TITLE, ROLE_NOTE = Qt.UserRole + 1, Qt.UserRole + 2, Qt.UserRole + 3, Qt.UserRole + 4

class ListDelegate(QStyledItemDelegate):
    """The column's rows, drawn here so that they can be large and quiet: the chapter's heading (its number, its name
    and its sentence), the group label, a rule, and the entries (a numbered circle or an icon, then the title). The
    item's own text stays the plain "01   Title" that tests and assistive tools read."""
    SIDE = 10               # between the column's edge and a row
    NODE = 13               # the radius of a page's number
    LEFT = 14               # from a row's left edge to its number or icon
    GAP = 12                # between the number and the title

    def view_width(self) -> int:
        return max(self.parent().viewport().width(), 120)

    @staticmethod
    def font(points: float, weight: QFont.Weight = QFont.Normal, tracking: float = 100.0) -> QFont:
        font = QFont(style.HEADING_FONT)
        font.setPointSizeF(points)
        font.setWeight(weight)
        font.setLetterSpacing(QFont.PercentageSpacing, tracking)
        return font

    @staticmethod
    def height_of(font: QFont, width: float, text: str) -> float:
        if not text:
            return 0.0
        flags = Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap
        return QFontMetricsF(font).boundingRect(QRectF(0, 0, max(width, 1.0), 10000), flags, text).height()

    def text_width(self) -> float:
        return self.view_width() - 2 * self.SIDE - self.LEFT - 2 * self.NODE - self.GAP - 12

    def sizeHint(self, option, index) -> QSize:
        kind, width = index.data(ROLE_KIND), self.view_width()
        if kind == "Separator":
            return QSize(width, 30)
        if kind == "ListSection":
            return QSize(width, 46)
        if kind == "ChapterHeading":
            inner = width - 2 * (self.SIDE + 8)
            kicker = QFontMetricsF(self.font(9.5, QFont.DemiBold)).height()
            title = self.height_of(self.font(18.0, QFont.DemiBold, 99.0), inner, index.data(ROLE_TITLE) or "")
            note = self.height_of(self.font(10.5), inner, index.data(ROLE_NOTE) or "")
            return QSize(width, round(22 + kicker + (6 + title if title else 0) + (10 + note if note else 0) + 20))
        text = index.data(ROLE_TITLE) or index.data(Qt.DisplayRole) or ""
        return QSize(width, round(max(48.0, self.height_of(self.font(12.0), self.text_width(), text) + 24)))

    def paint(self, painter, option, index) -> None:
        t = style.THEME
        kind, rect = index.data(ROLE_KIND), QRectF(option.rect)
        painter.save()
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        if kind == "Separator":
            painter.setPen(QColor(t.border))
            y = rect.center().y()
            painter.drawLine(QPointF(rect.left() + 18, y), QPointF(rect.right() - 18, y))
        elif kind == "ListSection":
            font = self.font(9.5, QFont.DemiBold, 112.0)
            painter.setFont(font)
            painter.setPen(QColor(t.muted))
            painter.drawText(rect.adjusted(self.SIDE + 8, 14, 0, 0), Qt.AlignLeft | Qt.AlignVCenter, index.data(Qt.DisplayRole))
        elif kind == "ChapterHeading":
            inner = rect.adjusted(self.SIDE + 8, 22, -(self.SIDE + 8), 0)
            kicker_font = self.font(9.5, QFont.DemiBold, 112.0)
            painter.setFont(kicker_font)
            painter.setPen(QColor(t.accent))
            kicker = QFontMetricsF(kicker_font).height()
            painter.drawText(QRectF(inner.left(), inner.top(), inner.width(), kicker), Qt.AlignLeft | Qt.AlignVCenter,
                             index.data(Qt.DisplayRole).upper())
            top = inner.top() + kicker + 6
            title, note = index.data(ROLE_TITLE) or "", index.data(ROLE_NOTE) or ""
            title_font = self.font(18.0, QFont.DemiBold, 99.0)
            if title:
                height = self.height_of(title_font, inner.width(), title)
                painter.setFont(title_font)
                painter.setPen(QColor(t.heading))
                painter.drawText(QRectF(inner.left(), top, inner.width(), height), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, title)
                top += height + 10
            if note:
                font = self.font(10.5)
                painter.setFont(font)
                painter.setPen(QColor(t.muted))
                painter.drawText(QRectF(inner.left(), top, inner.width(), self.height_of(font, inner.width(), note)),
                                 Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, note)
        else:
            self.paint_entry(painter, option, index, rect)
        painter.restore()

    def paint_entry(self, painter, option, index, rect: QRectF) -> None:
        t = style.THEME
        selected = bool(option.state & QStyle.State_Selected)
        hovered = bool(option.state & QStyle.State_MouseOver)
        row = rect.adjusted(self.SIDE, 3, -self.SIDE, -3)
        if selected or hovered:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(t.highlight if selected else t.raised))
            painter.drawRoundedRect(row, 9, 9)
        if selected:
            painter.setBrush(QColor(t.accent))
            painter.drawRoundedRect(QRectF(row.left(), row.top() + 9, 3.5, row.height() - 18), 1.75, 1.75)
        centre = QPointF(row.left() + self.LEFT + self.NODE, row.center().y())
        number = index.data(ROLE_NUMBER)
        accent = QColor(t.accent)
        if number:
            painter.setPen(QPen(accent if selected else QColor(palette.PILL), 1.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(centre, self.NODE, self.NODE)
            painter.setFont(self.font(9.0, QFont.DemiBold, 104.0))
            painter.setPen(accent if selected else QColor(t.muted))
            painter.drawText(QRectF(centre.x() - self.NODE, centre.y() - self.NODE, 2 * self.NODE, 2 * self.NODE), Qt.AlignCenter, number)
        else:
            icon = index.data(Qt.DecorationRole)
            if isinstance(icon, QIcon):
                box = QRectF(centre.x() - 10, centre.y() - 10, 20, 20).toRect()
                icon.paint(painter, box, Qt.AlignCenter, QIcon.Normal, QIcon.On if selected else QIcon.Off)
        painter.setFont(self.font(12.0, QFont.DemiBold if selected else QFont.Normal))
        painter.setPen(accent if selected else QColor(t.text))
        left = row.left() + self.LEFT + 2 * self.NODE + self.GAP
        text = index.data(ROLE_TITLE) or index.data(Qt.DisplayRole) or ""
        painter.drawText(QRectF(left, row.top(), row.right() - left - 8, row.height()), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, text)

class TopicList(QListWidget):
    """
    The optional chapter column: Overview and enabled FEA access. fill_design also
    accepts internal page data, but MainWindow supplies no theory entries.
    """
    OVERVIEW, FEA = "overview", "fea"

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TopicList")
        self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setItemDelegate(ListDelegate(self))
        self.setIconSize(QSize(20, 20))
        self.setMouseTracking(True)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.scheduleDelayedItemsLayout()               # the rows wrap their text to the width the column has now

    def fill_design(self, heading: str, pages: list[tuple[str, str, str]], fea_title: str, title: str = "",
                    note: str = "", show_fea: bool = True) -> None:
        """pages are (key, title, tooltip) of the fundamentals, in order; `title` and `note` (the chapter's name and
        its sentence) go under the heading's number."""
        self.blockSignals(True)
        self.clear()
        self.add_label(heading, "ChapterHeading", title, note)
        overview = self.add_entry(get_text("list.overview"), self.OVERVIEW, get_text("list.overview_tip_lab"))
        overview.setIcon(style.icon("overview", style.THEME.muted, style.THEME.accent))
        if pages:
            self.add_label(get_text("list.fundamentals").upper(), "ListSection")
        for number, (key, title, tip) in enumerate(pages, start=1):
            self.add_entry(f"{number:02d}   {title}", key, tip, number=f"{number:02d}", title=title)
        if show_fea:
            separator = QListWidgetItem("")
            separator.setFlags(Qt.NoItemFlags)
            separator.setData(ROLE_KIND, "Separator")
            self.addItem(separator)
            fea = self.add_entry(fea_title, self.FEA, get_text("list.fea_tip"))
            fea.setIcon(style.icon("fea", style.THEME.muted))
        self.blockSignals(False)

    def add_label(self, text: str, kind: str, title: str = "", note: str = "") -> None:
        item = QListWidgetItem(text)
        item.setFlags(Qt.NoItemFlags)
        item.setData(ROLE_KIND, kind)
        item.setData(ROLE_TITLE, title)
        item.setData(ROLE_NOTE, note)
        self.addItem(item)

    def add_entry(self, text: str, key: str, tooltip: str, number: str = "", title: str = "") -> QListWidgetItem:
        item = QListWidgetItem(text)
        item.setData(Qt.UserRole, key)
        item.setData(ROLE_NUMBER, number)
        item.setData(ROLE_TITLE, title)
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
