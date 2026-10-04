# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: explorer_views.py
# ==============================================================================
"""
The interactive view that replaces Run's table: the reader moves a slider, the
mouse or a point, and the method answers at once. One widget for every topic:
the Exploration (explorers/) computes and draws; this view only adds the
controls, the mouse and the side panel of numbers.

    controls:  label  ───●──────  n = 8      [Book's example]
    figure (mouse)                           │ formula
                                             │ READOUTS (exact, method, error)
                                             │ the law of the method
                                             │ ─────
                                             │ the piece under the mouse
                                             │ its small figure
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSlider,
                               QVBoxLayout, QWidget)

from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers import exploration_for
from numerical_fundamentals.explorers.base import Exploration, minus
from numerical_fundamentals.gui.widgets import PlotCanvas, formula_label, repolish
from numerical_fundamentals.i18n import get_text

SIDE_WIDTH = 390
DETAIL_HEIGHT = 160

class ExplorerView(QWidget):
    """One Exploration at work: its controls, its figure under the mouse, and its numbers beside."""

    def __init__(self, exploration: Exploration, ink: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Explorer")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.exploration = exploration
        self.settings = exploration.settings()
        self.hovered: int | None = None
        self.handle = None
        self.state = None
        self.sliders: dict[str, QSlider] = {}
        self.groups: dict[str, QButtonGroup] = {}
        self.shown: dict[str, QLabel] = {}

        controls = QHBoxLayout()
        controls.setContentsMargins(16, 10, 16, 4)
        controls.setSpacing(12)
        for control in exploration.controls:
            controls.addWidget(QLabel(control.label, objectName="ReadoutTitle"))
            if control.buttons:
                group = QButtonGroup(self)
                for i, name in enumerate(control.names):
                    button = QPushButton(name, objectName="ExplorerChoice", checkable=True)
                    button.setCursor(Qt.PointingHandCursor)
                    group.addButton(button, i)
                    controls.addWidget(button)
                group.button(control.book).setChecked(True)
                group.idClicked.connect(lambda i, key=control.key: self.choose(key, i))
                self.groups[control.key] = group
                controls.addSpacing(10)
                continue
            slider = QSlider(Qt.Horizontal, objectName="ExplorerSlider")
            slider.setRange(0, len(control.values) - 1)
            slider.setPageStep(max(1, len(control.values) // 16))
            slider.setValue(control.book)
            slider.setCursor(Qt.PointingHandCursor)
            slider.valueChanged.connect(lambda i, key=control.key: self.choose(key, i))
            self.sliders[control.key] = slider
            shown = QLabel("", objectName="ExplorerCount")
            self.shown[control.key] = shown
            controls.addWidget(slider, 1)
            controls.addWidget(shown)
        if not self.sliders:
            controls.addStretch(1)
        book = QPushButton(get_text("explorer.book"), objectName="LogToggle")
        book.setCursor(Qt.PointingHandCursor)
        book.setToolTip(get_text("explorer.book_tip"))
        book.clicked.connect(self.reset)
        controls.addWidget(book)

        self.plot = PlotCanvas()
        canvas = self.plot.canvas
        canvas.mpl_connect("motion_notify_event", self.on_move)
        canvas.mpl_connect("figure_leave_event", lambda _event: self.set_hovered(None))
        canvas.mpl_connect("button_press_event", self.on_press)
        canvas.mpl_connect("button_release_event", self.on_release)

        side = QWidget(objectName="ExplorerSide")
        side.setAttribute(Qt.WA_StyledBackground, True)
        column = QVBoxLayout(side)
        column.setContentsMargins(18, 12, 18, 12)
        column.setSpacing(2)
        if exploration.formula:
            column.addWidget(formula_label(exploration.formula, ink, self.devicePixelRatioF()))
        self.readout_layout = QVBoxLayout()
        self.readout_layout.setSpacing(2)
        column.addLayout(self.readout_layout)
        self.readout_labels: list[tuple[QLabel, QLabel]] = []
        self.note = self.text_label()
        column.addSpacing(4)
        column.addWidget(self.note)
        column.addSpacing(10)
        column.addWidget(QFrame(objectName="CoreRule", frameShape=QFrame.HLine))
        column.addSpacing(8)
        self.chosen_title = QLabel("", objectName="ReadoutTitle", wordWrap=True)
        self.chosen = QLabel("", objectName="ReadoutValue")
        self.chosen.setProperty("kind", "chosen")
        self.chosen.setTextFormat(Qt.RichText)
        self.chosen_detail = self.text_label()
        self.detail = PlotCanvas()
        self.detail.setFixedHeight(DETAIL_HEIGHT)
        self.detail_caption = self.text_label()
        self.detail_caption.setText(exploration.detail_caption)
        for widget in (self.chosen_title, self.chosen, self.chosen_detail, self.detail, self.detail_caption):
            column.addWidget(widget)
        column.addStretch(1)
        scroll = QScrollArea(objectName="ExplorerScroll")
        scroll.setWidget(side)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(SIDE_WIDTH)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self.plot, 1)
        body.addWidget(scroll)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(controls)
        layout.addLayout(body, 1)
        self.refresh()

    @staticmethod
    def text_label() -> QLabel:
        label = QLabel("", objectName="ReadoutNote", wordWrap=True)
        label.setTextFormat(Qt.RichText)
        return label

    # ------------------------------------------------------------------ choices
    def control(self, key: str):
        return next(c for c in self.exploration.controls if c.key == key)

    def choose(self, key: str, index: int) -> None:
        self.settings[key] = self.control(key).values[index]
        self.refresh()

    def step(self, delta: int) -> None:
        """Left and Right arrows move the first slider."""
        if self.sliders:
            slider = next(iter(self.sliders.values()))
            slider.setValue(slider.value() + delta)

    def reset(self) -> None:
        """The book's choices and data again."""
        self.settings = self.exploration.settings()
        for control in self.exploration.controls:
            if control.key in self.sliders:
                self.sliders[control.key].blockSignals(True)
                self.sliders[control.key].setValue(control.book)
                self.sliders[control.key].blockSignals(False)
            else:
                self.groups[control.key].button(control.book).setChecked(True)
        self.refresh()

    def refresh(self) -> None:
        """A new state for the settings: the numbers, the law and the figure."""
        try:
            self.state = self.exploration.state(self.settings)
        except (ArithmeticError, ValueError, OverflowError) as error:
            self.note.setText(get_text("explorer.cannot", error=error))
            return
        self.hovered = None
        for key, label in self.shown.items():
            label.setText(self.control(key).show(self.settings[key]))
        readouts = self.exploration.readouts(self.state)
        while len(self.readout_labels) < len(readouts):
            title = QLabel("", objectName="ReadoutTitle", wordWrap=True)
            value = QLabel("", objectName="ReadoutValue", wordWrap=True)
            value.setTextFormat(Qt.RichText)
            self.readout_layout.addWidget(title)
            self.readout_layout.addWidget(value)
            self.readout_labels.append((title, value))
        for k, (title, value) in enumerate(self.readout_labels):
            visible = k < len(readouts)
            title.setVisible(visible)
            value.setVisible(visible)
            if visible:
                title.setText(minus(readouts[k].title))
                value.setText(minus(readouts[k].value))
                if value.property("kind") != readouts[k].kind:
                    value.setProperty("kind", readouts[k].kind)
                    repolish(value)
        self.note.setText(minus(self.exploration.note(self.state)))
        self.redraw()

    # ------------------------------------------------------------------ mouse
    def on_move(self, event) -> None:
        if self.state is None:
            return
        if self.handle is not None:
            if event.inaxes is None:
                return
            settings = self.exploration.drag(self.plot.figure, self.state, self.handle, event, dict(self.settings))
            if settings is not None:
                self.settings = settings
                self.refresh()
            return
        self.set_hovered(self.exploration.hit(self.plot.figure, self.state, event))

    def on_press(self, event) -> None:
        if self.state is None or event.inaxes is None:
            return
        self.handle = self.exploration.grab(self.plot.figure, self.state, event)
        if self.handle is not None:
            self.on_move(event)

    def on_release(self, _event) -> None:
        self.handle = None

    def set_hovered(self, index: int | None) -> None:
        if index != self.hovered:
            self.hovered = index
            self.redraw()

    # ------------------------------------------------------------------ drawing
    def redraw(self) -> None:
        exploration, i = self.exploration, self.hovered
        exploration.draw(self.plot.figure, self.state, i)
        self.plot.redraw()
        has_detail = exploration.detail == "always" or (exploration.detail == "hover" and i is not None)
        if has_detail:
            exploration.draw_detail(self.detail.figure, self.state, i)
            self.detail.redraw()
        self.detail.setVisible(has_detail)
        self.detail_caption.setVisible(has_detail and bool(exploration.detail_caption))
        if i is None:
            self.chosen_title.setText(exploration.hint or get_text("explorer.hint_default"))
            self.chosen.setText("")
            self.chosen.setVisible(False)
            self.chosen_detail.setText(exploration.hint_detail)
            return
        chosen = exploration.chosen(self.state, i)
        self.chosen_title.setText(minus(chosen.title))
        self.chosen.setText(minus(chosen.value))
        self.chosen.setVisible(bool(chosen.value))
        self.chosen_detail.setText(minus(chosen.detail))

def explorer_for(topic: str, case: Case, ink: str) -> ExplorerView | None:
    """The interactive view of a topic's example, or None when the topic has none."""
    exploration = exploration_for(topic, case)
    return ExplorerView(exploration, ink) if exploration is not None else None
