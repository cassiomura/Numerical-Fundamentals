# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: widgets.py
# ==============================================================================
"""
Building blocks of the main window in the academic "lecture" look:

- StepBlock:    one step of the method as a lecture-slide block (title bar over a white body);
- EquationRow:  one numbered equation, typeset in Computer Modern by matplotlib's
                mathtext, with a "?" button that opens its theory;
- ViewTitleBar: the title above the plot (what is shown, the equation and the step);
- TheoryPanel:  the theory behind one equation (opened by its "?"), or the note of a case;
- NoteBadge:    the note of the open case (verified, known difference, expected failure);
- CaseBox:      the combo box of the cases, which ignores the mouse wheel unless it has the focus;
- Stepper:      first / previous / next / last / play over the steps of a method;
- BookTable:    the method's table in the book's layout, the current row highlighted;
- CoreView:     the Core card of a chapter, with links to the cases;
- PlotCanvas:   a matplotlib figure inside the window.
"""
import html
import io
from functools import cache

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit,
                               QScrollArea, QSizePolicy, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget)

from numerical_fundamentals.cases import CaseNote
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.core import CoreCard
from numerical_fundamentals.gui.equations import Equation
from numerical_fundamentals.gui.summaries import format_number
from numerical_fundamentals.gui.theory import Theory, TheoryStep, code_location, code_source
from numerical_fundamentals.results import IterationTable

EQUATION_FONT_SIZE = 12      # points
EQUATION_MARGIN = 0.03       # inches of blank border (mathtext's tight crop alone cuts the end of square roots)
STEP_STATES = ("current", "done", "locked")
THEORY_PANEL_WIDTH = 380
NOTE_TITLES = {"verified": "Verified", "known_difference": "Known difference", "expected_failure": "Expected failure"}
ICON_SIZE = QSize(16, 16)

@cache
def render_equation(latex: str, color: str, pixel_ratio: float = 1.0) -> QPixmap:
    """Typeset a mathtext formula in Computer Modern, sharp for this screen's scaling (pixel_ratio)."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg   # imported on first use (about 0.2 s)
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties

    figure = Figure()
    FigureCanvasAgg(figure)
    figure.text(0, 0, latex, color=color, fontproperties=FontProperties(size=EQUATION_FONT_SIZE, math_fontfamily="cm"))
    buffer = io.BytesIO()
    figure.savefig(buffer, dpi=96 * pixel_ratio, format="png", transparent=True, bbox_inches="tight", pad_inches=EQUATION_MARGIN)
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    pixmap.setDevicePixelRatio(pixel_ratio)
    return pixmap

def formula_label(latex: str, ink: str, pixel_ratio: float) -> QLabel:
    """A formula typeset in Computer Modern; its LaTeX source if it cannot be rendered (never breaks the window)."""
    label = QLabel()
    try:
        label.setPixmap(render_equation(latex, ink, pixel_ratio))
    except Exception:
        label.setText(latex)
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

    def __init__(self, equation: Equation, number: int, ink: str = style.LIGHT.text, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("EquationRow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.equation = equation

        self.formula = formula_label(equation.latex, ink, self.devicePixelRatioF())
        self.formula.setToolTip(rich_tooltip(equation.explanation))
        self.help_button = QToolButton(objectName="HelpMark", text="?")
        self.help_button.setCursor(Qt.PointingHandCursor)
        self.help_button.setToolTip(rich_tooltip(f"{equation.explanation} Click for the theory."))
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

    def set_locked(self, locked: bool) -> None:
        """Grey the formula of a step not reached yet; its "?" stays active, so the theory can be read in advance."""
        self.formula.setEnabled(not locked)
        self.number.setEnabled(not locked)

class StepBlock(QFrame):
    """
    One analysis step drawn as a lecture-slide block: a title bar over a white
    body with the step's equations and then its controls (self.body). The title
    bar color tells the state: current, done, or locked (not available yet).
    """

    def __init__(self, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("StepBlock")

        self.bar = QWidget(objectName="StepTitleBar")
        self.bar.setAttribute(Qt.WA_StyledBackground, True)
        bar_layout = QHBoxLayout(self.bar)
        bar_layout.setContentsMargins(10, 5, 10, 5)
        self.icon = QLabel(objectName="StepIcon")
        bar_layout.addWidget(self.icon)
        bar_layout.addWidget(QLabel(title, objectName="StepTitle"))
        bar_layout.addStretch(1)
        self.info = QLabel("", objectName="StepInfo")
        bar_layout.addWidget(self.info)

        self.equation_layout = QVBoxLayout()
        self.equation_layout.setSpacing(0)
        self.body = QVBoxLayout()        # the step's controls
        body_widget = QWidget(objectName="StepBody")
        body_layout = QVBoxLayout(body_widget)
        body_layout.setContentsMargins(10, 6, 10, 10)
        body_layout.setSpacing(6)
        body_layout.addLayout(self.equation_layout)
        body_layout.addLayout(self.body)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.bar)
        outer.addWidget(body_widget)

        self.rows: list[EquationRow] = []
        self.state = ""
        self.set_state("locked")

    def set_state(self, state: str) -> None:
        if state not in STEP_STATES:
            raise ValueError(f"Unknown step state '{state}'. Use one of {STEP_STATES}.")
        self.state = state
        self.bar.setProperty("state", state)
        repolish(self.bar)
        for label in self.bar.findChildren(QLabel):   # their color depends on the bar's state
            repolish(label)
        for row in self.rows:
            row.set_locked(state == "locked")

    def set_info(self, text: str, tooltip_text: str = "") -> None:
        """The fact shown at the right of the title bar (file name, solution time)."""
        self.info.setText(text)
        self.info.setToolTip(tooltip_text)

    def set_icon(self, icon: QIcon) -> None:
        """The step's line icon at the left of its title (re-set when the theme changes: it is a pixmap)."""
        self.icon.setPixmap(icon.pixmap(ICON_SIZE, self.devicePixelRatioF()))

    def set_equations(self, rows: list[EquationRow]) -> None:
        for row in self.rows:
            self.equation_layout.removeWidget(row)
            row.hide()          # deleteLater only acts on the next event loop pass; until then the row would still be drawn
            row.deleteLater()
        self.rows = rows
        for row in rows:
            self.equation_layout.addWidget(row)
            row.show()          # at once (Qt would show it on the next event loop pass), so it counts in the size hints
            row.set_locked(self.state == "locked")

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

class TheoryPanel(QFrame):
    """
    The theory behind one equation, beside the plot: a summary, the derivation
    steps typeset like the equations, the source in the literature and the
    function of this code that computes it (its source, docstring and comments
    as written). It also shows the note of a case (show_note).
    """
    closed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TheoryPanel")
        self.setMinimumWidth(THEORY_PANEL_WIDTH)

        header = QHBoxLayout()
        self.icon = QLabel(objectName="TheoryIcon")
        header.addWidget(self.icon)
        self.chip = QLabel("Theory", objectName="TheoryChip")
        header.addWidget(self.chip)
        self.title = QLabel("", objectName="TheoryTitle", wordWrap=True)
        header.addWidget(self.title, 1)
        close_button = QToolButton(objectName="CloseTheory", text="✕")
        close_button.setToolTip("Close the theory")
        close_button.clicked.connect(self.close_panel)
        header.addWidget(close_button)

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

    def show_theory(self, theory: Theory, number: int, ink: str) -> None:
        self.chip.setText("Theory")
        self.title.setText(f"{theory.title} ({number})")
        clear_layout(self.body_layout)
        self.body_layout.addWidget(QLabel(theory.summary, objectName="TheorySummary", wordWrap=True))
        for index, theory_step in enumerate(theory.steps, start=1):
            self.body_layout.addWidget(self.step_widget(index, theory_step, ink))
        self.body_layout.addWidget(QLabel(theory.source, objectName="Muted", wordWrap=True))

        if theory.code is not None:
            qualified_name, path = code_location(theory.code)
            self.body_layout.addWidget(QLabel("In the code", objectName="StepHeading"))
            self.body_layout.addWidget(QLabel(qualified_name, objectName="CodeName", wordWrap=True))
            self.body_layout.addWidget(QLabel(path, objectName="Muted", wordWrap=True))
            source = QPlainTextEdit(code_source(theory.code), objectName="CodeSource", readOnly=True)
            source.setLineWrapMode(QPlainTextEdit.NoWrap)
            source.setMinimumHeight(200)
            self.body_layout.addWidget(source)
        self.body_layout.addStretch(1)
        self.show()
        self.fit_width()

    def set_icon(self, icon: QIcon) -> None:
        self.icon.setPixmap(icon.pixmap(ICON_SIZE, self.devicePixelRatioF()))

    def show_note(self, note: CaseNote, case_title: str, source: str | None) -> None:
        """The note of a case: why the result agrees with the book, why it differs, or why the method fails here."""
        self.chip.setText(case_title)
        self.title.setText(NOTE_TITLES[note.kind])
        clear_layout(self.body_layout)
        for text, name in ((note.summary, "TheorySummary"), *((paragraph, "Value") for paragraph in note.details)):
            label = QLabel(text, objectName=name, wordWrap=True)
            label.setTextFormat(Qt.PlainText)
            self.body_layout.addWidget(label)
        if source:
            self.body_layout.addWidget(QLabel(source, objectName="Muted", wordWrap=True))
        self.body_layout.addStretch(1)
        self.show()
        self.fit_width()

    def fit_width(self) -> None:
        """Widen the panel so that its widest formula is never cut (the text wraps, formulas cannot)."""
        margins = self.layout().contentsMargins()
        needed = (self.scroll.widget().minimumSizeHint().width() + self.scroll.verticalScrollBar().sizeHint().width()
                  + margins.left() + margins.right() + 2 * self.scroll.frameWidth())
        self.setMinimumWidth(max(THEORY_PANEL_WIDTH, needed))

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
        self.setToolTip(rich_tooltip(f"{note.summary} Click for the details."))

class CaseBox(QComboBox):
    """
    The combo box of the cases. Choosing a case runs it and replaces what is on
    screen, so the mouse wheel must not choose one while the side panel is
    scrolled: without the focus, the wheel goes to the panel.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)          # the wheel alone never gives it the focus

    def wheelEvent(self, event) -> None:
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()                           # passed on to the scroll area of the side panel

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
        for name, text, tip in (("first", "|◀", "First step"), ("previous", "◀", "Previous step (Left arrow)"),
                                ("next", "▶", "Next step (Right arrow)"), ("last", "▶|", "Last step"), ("play", "Play", "Play")):
            button = QToolButton(objectName="StepperButton", text=text)
            button.setToolTip(tip)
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

    def set_range(self, count: int) -> None:
        self.count = max(1, count)
        self.set_step(self.count - 1, emit=False)

    def set_step(self, step: int, emit: bool = True) -> None:
        self.step = max(0, min(step, self.count - 1))
        self.position.setText(f"step {self.step + 1} of {self.count}")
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

class BookTable(QTableWidget):
    """The method's table in the book's layout: its columns and symbols, one row per step, the current row highlighted."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("BookTable")
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(False)   # a stretched last column pushes its numbers far right

    def set_table(self, table: IterationTable, headers: list[str] | None = None) -> None:
        """headers: plain-text column titles (the LaTeX headers are shown in the tooltip); default: the column keys."""
        self.clear()
        self.setColumnCount(len(table.columns))
        self.setRowCount(len(table.rows))
        self.setHorizontalHeaderLabels(headers or [c.key for c in table.columns])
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

class CoreView(QScrollArea):
    """The Core card of a chapter: its principles typeset as formulas, each with links to the cases that show it."""
    case_requested = Signal(str)        # case folder name

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CoreView")
        self.setWidgetResizable(True)
        self.body = QWidget(objectName="CoreBody")
        self.layout_ = QVBoxLayout(self.body)
        self.layout_.setContentsMargins(28, 20, 28, 20)
        self.layout_.setSpacing(10)
        self.setWidget(self.body)

    def show_card(self, card: CoreCard, titles: dict[str, str], ink: str) -> None:
        clear_layout(self.layout_)
        self.layout_.addWidget(QLabel(f"Chapter {card.chapter}: {card.title}", objectName="CoreTitle"))
        for number, item in enumerate(card.items, start=1):
            self.layout_.addWidget(QLabel(f"{number}. {item.title}", objectName="CoreItemTitle"))
            for latex in item.formulas:
                self.layout_.addWidget(formula_label(latex, ink, self.devicePixelRatioF()))
            self.layout_.addWidget(QLabel(item.text, objectName="Value", wordWrap=True))
            links = " · ".join(f'<a href="{name}">{html.escape(titles.get(name, name))}</a>' for name in item.cases)
            label = QLabel(links, objectName="CaseLink", wordWrap=True)
            label.setTextFormat(Qt.RichText)
            label.setTextInteractionFlags(Qt.TextBrowserInteraction)
            label.linkActivated.connect(self.case_requested.emit)
            self.layout_.addWidget(label)
        self.layout_.addWidget(QLabel("In a finite element solver", objectName="CoreItemTitle"))
        for text in card.cae:
            self.layout_.addWidget(QLabel(text, objectName="CoreBridge", wordWrap=True))
        self.layout_.addWidget(QLabel("Next in Quarteroni", objectName="CoreItemTitle"))
        for text in card.bridge:
            self.layout_.addWidget(QLabel(text, objectName="CoreBridge", wordWrap=True))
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
