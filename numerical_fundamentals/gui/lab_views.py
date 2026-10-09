# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: lab_views.py
# ==============================================================================
"""
The window's side of a laboratory (explorers/lab.py): one widget for every Lab of every redesigned chapter.

    Nodes (5 11 21) ─● n = 5   (Global  Lines  Hermite)   (Uniform  Chebyshev)        (Fit to the curve)  ↺ Restore
    figure: hover, click, drag; arrow keys when it has the focus       [▲ part of the curve is outside the window]
    ─────────────────────────────────────────────────────────────────────────────────────────────────────
    Nodes        Strategy          Data          Largest sampled error      (i) the note of the mode
    n = 5        Global …          5 values      0.438
    caption: what the measures are

Choices sit on one dark track; the chosen one is a lighter pill that slides to it (Segmented). Every control shows its
pressed state on the press. The corner of the figure says when part of a curve is outside the window (a warning) or
when the scale follows the curve (a notice).

The Lab computes and draws; this view only adds the controls, the mouse, the keyboard and the strip. Its state is a
snapshot (the settings), which the window keeps while the reader visits other pages.
"""
from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QSlider,
                               QVBoxLayout, QWidget)

from numerical_fundamentals import palette

from numerical_fundamentals.explorers.base import Control, minus
from numerical_fundamentals.explorers.lab import Lab
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.widgets import PlotCanvas, clear_layout, repolish, rich_tooltip
from numerical_fundamentals.i18n import get_text

KEYS = {Qt.Key_Left: "left", Qt.Key_Right: "right", Qt.Key_Up: "up", Qt.Key_Down: "down"}
SLIDE_MS = 240                         # the pill reaches its segment without overshoot (a critically damped feel)

class Segmented(QWidget):
    """Buttons on one track; the chosen one is a lighter pill under its text. The pill slides to a new choice from where
    it is on screen, so a second click during the slide simply redirects it; with animations turned off it jumps.
    exclusive=False: shortcut values, where no button is chosen while the value is another one."""

    def __init__(self, names: list[str], exclusive: bool = True, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Segmented")
        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(0)
        self.group = QButtonGroup(self)
        self.group.setExclusive(exclusive)
        self.buttons: list[QPushButton] = []
        for i, name in enumerate(names):
            button = QPushButton(name, objectName="Segment", checkable=True)
            button.setCursor(Qt.PointingHandCursor)
            self.group.addButton(button, i)
            row.addWidget(button)
            self.buttons.append(button)
        self.pill = QRectF()
        self.slide = QVariantAnimation(self, duration=SLIDE_MS, easingCurve=QEasingCurve.OutCubic)
        self.slide.valueChanged.connect(self.set_pill)
        self.group.buttonToggled.connect(self.follow)

    def target(self) -> QRectF:
        chosen = self.group.checkedButton() or next((b for b in self.buttons if b.isChecked()), None)
        return QRectF(chosen.geometry()) if chosen is not None else QRectF()

    def follow(self, _button=None, _checked=None) -> None:
        target = self.target()
        self.slide.stop()
        if self.pill.isNull() or target.isNull() or not self.isVisible() or not style.motion_allowed():
            self.set_pill(target)
            return
        self.slide.setStartValue(QRectF(self.pill))
        self.slide.setEndValue(target)
        self.slide.start()

    def set_pill(self, rect) -> None:
        self.pill = QRectF(rect)
        self.update()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.slide.stop()
        self.set_pill(self.target())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.set_pill(self.target())

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(palette.TRACK))
        painter.drawRoundedRect(QRectF(self.rect()), 10, 10)
        if not self.pill.isNull():
            painter.setBrush(QColor(palette.PILL))
            painter.drawRoundedRect(self.pill, 7, 7)

class LabView(QWidget):
    """One laboratory at work: its few controls, its figure under the mouse, and the strip of results below it."""

    def __init__(self, lab: Lab, snapshot: dict | None = None, tools_inside: bool = True, parent: QWidget | None = None):
        """tools_inside: the plot commands and Restore on a row of their own, above the controls, at the right;
        False when the page puts `tools` elsewhere (beside the lab's title)."""
        super().__init__(parent)
        self.setObjectName("LabView")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.lab = lab
        self.settings = dict(snapshot["settings"]) if snapshot else lab.settings()
        self.hovered = None
        self.handle = None
        self.state = None
        self.groups: dict[str, QWidget] = {}
        self.sliders: dict[str, QSlider] = {}
        self.shown: dict[str, QLabel] = {}
        self.shortcuts: dict[str, list[QPushButton]] = {}
        self.choices: dict[str, QButtonGroup] = {}
        self.checks: dict[str, QCheckBox] = {}
        self.action_buttons: dict[str, QPushButton] = {}

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(16)
        for control in lab.controls:
            controls.addWidget(self.control_widget(control))
        controls.addStretch(1)
        self.tools = QWidget(objectName="LabTools")
        tools = QHBoxLayout(self.tools)
        tools.setContentsMargins(0, 0, 0, 0)
        tools.setSpacing(8)
        for action in lab.actions:
            button = QPushButton(action.label, objectName="PlotAction", checkable=action.toggle)
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(rich_tooltip(action.tip))
            button.clicked.connect(lambda _checked=False, key=action.key: self.act(key))
            tools.addWidget(button)
            self.action_buttons[action.key] = button
        self.reset_button = QPushButton(get_text("lab.reset"), objectName="Quiet")
        self.reset_button.setIcon(style.icon("reset", style.THEME.muted))
        self.reset_button.setIconSize(QSize(14, 14))
        self.reset_button.setCursor(Qt.PointingHandCursor)
        self.reset_button.setToolTip(get_text("lab.reset_tip"))
        self.reset_button.clicked.connect(self.reset)
        tools.addWidget(self.reset_button)

        self.plot = PlotCanvas()
        self.plot.setMinimumHeight(lab.height)
        self.plot.installEventFilter(self)
        self.alert = QLabel("", self.plot, objectName="LabAlert")    # over the figure's top-right corner: no layout shift
        self.alert.setTextFormat(Qt.PlainText)
        self.alert.hide()
        canvas = self.plot.canvas
        canvas.setFocusPolicy(Qt.StrongFocus)
        canvas.setToolTip(get_text("lab.figure_tip"))
        canvas.mpl_connect("motion_notify_event", self.on_move)
        canvas.mpl_connect("figure_leave_event", lambda _event: self.set_hovered(None))
        canvas.mpl_connect("button_press_event", self.on_press)
        canvas.mpl_connect("button_release_event", self.on_release)
        canvas.installEventFilter(self)
        self.resize_timer = QTimer(self, singleShot=True, interval=90)
        self.resize_timer.timeout.connect(self.redraw)

        self.strip = QFrame(objectName="LabStrip")
        strip = QHBoxLayout(self.strip)
        strip.setContentsMargins(0, 10, 0, 0)
        strip.setSpacing(0)
        self.metrics_layout = QHBoxLayout()
        self.metrics_layout.setSpacing(0)
        strip.addLayout(self.metrics_layout)
        self.note_icon = QLabel(objectName="LabNoteIcon")
        self.note_icon.setPixmap(style.icon("idea", style.THEME.accent).pixmap(QSize(18, 18), self.devicePixelRatioF()))
        self.note = QLabel("", objectName="LabNote", wordWrap=True)
        self.note.setTextFormat(Qt.RichText)
        self.note.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        strip.addSpacing(18)
        strip.addWidget(self.note_icon, 0, Qt.AlignVCenter)
        strip.addSpacing(10)
        strip.addWidget(self.note, 1)
        self.caption = QLabel("", objectName="LabCaption", wordWrap=True)
        self.caption.setTextFormat(Qt.RichText)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        if tools_inside and lab.tools_row:
            top = QHBoxLayout()
            top.addStretch(1)
            top.addWidget(self.tools)
            layout.addLayout(top)
        elif tools_inside:
            controls.addWidget(self.tools)
        layout.addLayout(controls)
        layout.addWidget(self.plot, 1)
        layout.addWidget(self.strip)
        layout.addWidget(self.caption)
        self.refresh()

    # ------------------------------------------------------------------ controls
    def control_widget(self, control: Control) -> QWidget:
        group = QWidget(objectName="LabControl")
        row = QHBoxLayout(group)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        if control.tip:
            group.setToolTip(rich_tooltip(control.tip))
        value = self.settings.get(control.key, control.values[control.book])
        if control.check:
            box = QCheckBox(control.label, objectName="LabCheck")
            box.setCursor(Qt.PointingHandCursor)
            box.setChecked(bool(value))
            box.toggled.connect(lambda checked, key=control.key: self.choose(key, bool(checked)))
            row.addWidget(box)
            self.checks[control.key] = box
        elif control.buttons:
            if control.label:
                row.addWidget(QLabel(control.label, objectName="LabControlLabel"))
            segments = Segmented(list(control.names))
            choice = segments.group
            choice.button(control.values.index(value)).setChecked(True)
            choice.idClicked.connect(lambda i, key=control.key: self.choose(key, self.control(key).values[i]))
            row.addWidget(segments)
            self.choices[control.key] = choice
        else:
            row.addWidget(QLabel(control.label, objectName="LabControlLabel"))
            buttons = []
            if control.shortcuts:                                   # the values offered first
                segments = Segmented([str(v) for v in control.shortcuts], exclusive=False)
                for button, shortcut in zip(segments.buttons, control.shortcuts, strict=True):
                    button.setToolTip(get_text("lab.shortcut_tip", value=shortcut))
                    button.clicked.connect(lambda _checked=False, key=control.key, v=shortcut: self.set_value(key, v))
                    buttons.append(button)
                row.addWidget(segments)
            self.shortcuts[control.key] = buttons
            slider = QSlider(Qt.Horizontal, objectName="LabSliderQuiet" if buttons else "LabSlider")
            slider.setRange(0, len(control.values) - 1)
            slider.setValue(control.values.index(value))
            slider.setPageStep(1)
            slider.setCursor(Qt.PointingHandCursor)
            slider.valueChanged.connect(lambda i, key=control.key: self.choose(key, self.control(key).values[i]))
            if buttons:                                             # every other value: small and quiet
                slider.setFixedWidth(64)
                slider.setToolTip(rich_tooltip(get_text("lab.fine_tip")))
                row.addSpacing(6)
                row.addWidget(slider)
            else:
                slider.setMinimumWidth(110)
                row.addWidget(slider, 1)
            shown = QLabel("", objectName="LabValueQuiet" if buttons else "LabValue")
            row.addWidget(shown)
            self.sliders[control.key] = slider
            self.shown[control.key] = shown
        self.groups[control.key] = group
        return group

    def control(self, key: str) -> Control:
        return next(c for c in self.lab.controls if c.key == key)

    def choose(self, key: str, value) -> None:
        if self.settings.get(key) == value:
            return
        old = self.settings.get(key)
        self.settings = self.lab.adjust(dict(self.settings) | {key: value}, key, old)
        self.refresh()

    def set_value(self, key: str, value) -> None:
        """A shortcut: the slider moves, and with it the settings."""
        index = self.control(key).values.index(value)
        if self.sliders[key].value() == index:
            self.refresh()                           # the same value: only the shortcut's own check to restore
        else:
            self.sliders[key].setValue(index)

    def step(self, delta: int) -> bool:
        """The first slider one value further; False when the lab has no slider."""
        if not self.sliders:
            return False
        slider = next(iter(self.sliders.values()))
        slider.setValue(slider.value() + delta)
        return True

    def sync_widgets(self) -> None:
        """The controls show the settings (after a reset, a drag or a snapshot), without asking for a refresh."""
        for key, slider in self.sliders.items():
            slider.blockSignals(True)
            slider.setValue(self.control(key).values.index(self.settings[key]))
            slider.blockSignals(False)
        for key, choice in self.choices.items():
            choice.button(self.control(key).values.index(self.settings[key])).setChecked(True)
        for key, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(bool(self.settings[key]))
            box.blockSignals(False)

    def reset(self) -> None:
        """The lab's initial state."""
        self.settings = self.lab.settings()
        self.sync_widgets()
        self.refresh()

    def act(self, key: str) -> None:
        if self.state is not None:
            self.settings = self.lab.act(key, self.state, dict(self.settings))
            self.refresh()

    def snapshot(self) -> dict:
        return {"settings": dict(self.settings)}

    # ------------------------------------------------------------------ state
    def refresh(self) -> None:
        """A new state for the settings: the controls that apply, the strip, the note and the figure."""
        try:
            self.state = self.lab.state(self.settings)
        except (ArithmeticError, ValueError, OverflowError) as error:
            self.note.setText(get_text("explorer.cannot", error=error))
            return
        self.hovered = None
        for control in self.lab.controls:
            self.groups[control.key].setVisible(self.lab.shown(control, self.settings))
        for key, label in self.shown.items():
            label.setText(self.control(key).show(self.settings[key]))
            for button in self.shortcuts[key]:
                button.setChecked(str(self.settings[key]) == button.text())
        clear_layout(self.metrics_layout)
        for k, metric in enumerate(self.lab.metrics(self.state)):
            if k:
                self.metrics_layout.addWidget(QFrame(objectName="StripRule", frameShape=QFrame.VLine))
            self.metrics_layout.addWidget(self.metric_widget(metric))
        note = self.lab.note(self.state)
        self.note.setText(minus(note))
        self.note.setVisible(bool(note))
        self.note_icon.setVisible(bool(note))
        caption = self.lab.caption(self.state)
        self.caption.setText(minus(caption))
        self.caption.setVisible(bool(caption))
        alert = self.lab.alert(self.state)
        notice = "" if alert else self.lab.notice(self.state)
        self.alert.setText(("▲  " + minus(alert)) if alert else minus(notice))
        self.alert.setProperty("kind", "warning" if alert else "info")
        repolish(self.alert)
        self.alert.setVisible(bool(alert or notice))
        self.place_alert()
        for key, button in self.action_buttons.items():
            button.setEnabled(self.lab.enabled(key, self.state))
            if button.isCheckable():
                button.setChecked(bool(self.settings.get(key)))
        self.redraw()

    def place_alert(self) -> None:
        """The alert sits on the figure's top-right corner, above the axes."""
        self.alert.adjustSize()
        self.alert.move(max(0, self.plot.width() - self.alert.width() - 10), 6)
        self.alert.raise_()

    def metric_widget(self, metric) -> QWidget:
        widget = QWidget(objectName="Metric")
        column = QVBoxLayout(widget)
        column.setContentsMargins(14, 0, 18, 0)
        column.setSpacing(2)
        title = QLabel(minus(metric.title), objectName="MetricTitle")      # no capitals: they would turn σ into Σ
        value = QLabel(minus(metric.value), objectName="MetricValue")
        value.setTextFormat(Qt.RichText)
        value.setProperty("kind", metric.kind)
        repolish(value)
        column.addWidget(title)
        column.addWidget(value)
        if metric.tip:
            widget.setToolTip(rich_tooltip(minus(metric.tip)))
        return widget

    # ------------------------------------------------------------------ mouse and keys
    def on_move(self, event) -> None:
        if self.state is None:
            return
        if self.handle is not None:
            if event.inaxes is None:
                return
            settings = self.lab.drag(self.plot.figure, self.state, self.handle, event, dict(self.settings))
            if settings is not None:
                self.settings = settings
                self.sync_widgets()
                self.refresh()
                self.hovered = self.handle
            return
        self.set_hovered(self.lab.hit(self.plot.figure, self.state, event))

    def on_press(self, event) -> None:
        self.plot.canvas.setFocus()
        if self.state is None or event.inaxes is None:
            return
        self.handle = self.lab.grab(self.plot.figure, self.state, event)
        if self.handle is not None:
            self.on_move(event)

    def on_release(self, _event) -> None:
        self.handle = None

    def set_hovered(self, hovered) -> None:
        if hovered != self.hovered:
            self.hovered = hovered
            self.redraw()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.plot.canvas and event.type() == event.Type.KeyPress and event.key() in KEYS:
            settings = self.lab.press(KEYS[event.key()], self.state, dict(self.settings)) if self.state is not None else None
            if settings is not None:
                self.settings = settings
                self.sync_widgets()
                self.refresh()
                return True
            if event.key() in (Qt.Key_Left, Qt.Key_Right):
                return self.step(1 if event.key() == Qt.Key_Right else -1)
        if watched is self.plot.canvas and event.type() == event.Type.Resize:
            self.resize_timer.start()
        if watched is self.plot and event.type() == event.Type.Resize:
            self.place_alert()
        return super().eventFilter(watched, event)

    def redraw(self) -> None:
        if self.state is None:
            return
        self.lab.draw(self.plot.figure, self.state, self.hovered)
        self.plot.redraw()
