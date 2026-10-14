# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: lab_views.py
# ==============================================================================
"""
The window's side of a laboratory (explorers/lab.py): one widget for every Lab of every chapter.

    Nodes (5 11 21) ─● n = 5   (Global  Lines  Hermite)   (Uniform  Chebyshev)        (Fit to the curve)  ↺ Restore
    figure: hover, click, drag; arrow keys when it has the focus       [▲ part of the curve is outside the window]
    ─────────────────────────────────────────────────────────────────────────────────────────────────────
    Nodes        Strategy          Data          Largest sampled error            (lamp)  (i) Measures
    n = 5        Global …          5 values      0.438

The strip keeps the numbers in sight and the words on demand: the lamp carries the note of the present state as its
tooltip (a click or Enter shows it too, for the keyboard), and "Measures" opens the caption, what each measure is.

Choices sit on one dark track; the chosen one is a lighter pill that slides to it (Segmented). Every control shows its
pressed state on the press. The corner of the figure says when part of a curve is outside the window (a warning) or
when the scale follows the curve (a notice).

A lab with commands_below (the root lab) reads instead:

    (Fixed point | Newton)                                             Compare methods   Why does it work? →
    The tangent points to the next guess.
    figure: the start dragged on it; one step played in short stages
    x1 → x2   2.36 → 2.13                         [Next step]  [Animate]  [Restart]  (lamp)  (i) Measures

Frames: a command with motion "step" plays one step's frames and stops; one with motion "run" plays them to the end and
reads Pause meanwhile; any other change (a control, a drag, a key, another command) stops them first. With Windows'
animations off, a step is shown whole at once.

The Lab computes and draws; this view only adds the controls, the mouse, the keyboard and the strip. Its state is a
snapshot (the settings), which the window keeps while the reader visits other pages.
"""
from PySide6.QtCore import QEasingCurve, QPoint, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPalette
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QLabel, QLayout, QPushButton, QSlider,
                               QToolButton, QToolTip, QVBoxLayout, QWidget)

from numerical_fundamentals import palette
from numerical_fundamentals.explorers.base import Control, minus
from numerical_fundamentals.explorers.lab import Lab, Table
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.widgets import PlotCanvas, clear_layout, repolish, rich_tooltip
from numerical_fundamentals.i18n import get_text

BESIDE_WIDTH = 330                     # pixels: a table at the figure's right
MANY_COMMANDS = 4                      # a lab with more plot commands than this lets them wrap to a second line
KEYS = {Qt.Key_Left: "left", Qt.Key_Right: "right", Qt.Key_Up: "up", Qt.Key_Down: "down"}

class FlowLayout(QLayout):
    """Items in a row that wraps to the next line when the width runs out (a narrow window), each line centred
    vertically: the controls of a lab and the items of its results strip. Hidden items take no room. A widget with the
    property "alone" keeps a line to itself (a selector of modes above the controls of each mode)."""

    def __init__(self, spacing: int = 16, line_spacing: int = 8, parent: QWidget | None = None):
        super().__init__(parent)
        self.items = []
        self.gap, self.line_gap = spacing, line_spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:
        self.items.append(item)

    def count(self) -> int:
        return len(self.items)

    def itemAt(self, index: int):
        return self.items[index] if 0 <= index < len(self.items) else None

    def takeAt(self, index: int):
        return self.items.pop(index) if 0 <= index < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self.arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect) -> None:
        super().setGeometry(rect)
        self.arrange(rect, apply=True)

    def shown(self) -> list:
        return [item for item in self.items if not item.isEmpty()]

    def sizeHint(self) -> QSize:
        """One line: the width the items ask for side by side."""
        hints = [item.sizeHint() for item in self.shown()]
        if not hints:
            return QSize(0, 0)
        return QSize(sum(h.width() for h in hints) + self.gap * (len(hints) - 1), max(h.height() for h in hints))

    def minimumSize(self) -> QSize:
        size = QSize(0, 0)
        for item in self.shown():
            size = size.expandedTo(item.minimumSize())
        return size

    def arrange(self, rect, apply: bool) -> int:
        lines, line, used = [], [], 0
        alone = False
        for item in self.shown():
            width = item.sizeHint().width()
            if line and (alone or used + self.gap + width > rect.width()):
                lines.append(line)
                line, used = [], 0
            used += (self.gap if line else 0) + width
            line.append(item)
            alone = item.widget() is not None and bool(item.widget().property("alone"))
        if line:
            lines.append(line)
        y = rect.y()
        for line in lines:
            height = max(item.sizeHint().height() for item in line)
            x = rect.x()
            for item in line:
                hint = item.sizeHint()
                if apply:
                    item.setGeometry(QRect(QPoint(x, y + (height - hint.height()) // 2), QSize(min(hint.width(), rect.width()),
                                                                                            hint.height())))
                x += hint.width() + self.gap
            y += height + self.line_gap
        return max(y - rect.y() - self.line_gap, 0)

def position(control: Control, value) -> int:
    """The index of a value among a control's values; a number between two of them (a computed optimum, a value that
    another control implies) takes the nearest: the slider stands beside it and the text shows the value itself."""
    if value in control.values:
        return control.values.index(value)
    return min(range(len(control.values)), key=lambda i: abs(control.values[i] - value))

def table_html(table: Table) -> str:
    """A lab's table as rich text: right-aligned numbers, quiet headings, the chosen row on a lighter band, the total
    row under a rule."""
    def row(cells, color: str, band: str = "", bold: bool = False, rule: bool = False) -> str:
        style = f' style="border-top: 1px solid {palette.DARK_GREY};"' if rule else ""
        weight = "font-weight:600;" if bold else ""
        background = f' bgcolor="{band}"' if band else ""
        return (f"<tr{background}>" + "".join(f'<td align="right"{style}><span style="color:{color};{weight}">{cell}</span></td>'
                                              for cell in cells) + "</tr>")
    lines = [row(table.columns, palette.GREY)]
    for i, cells in enumerate(table.rows):
        lines.append(row(cells, palette.WHITE, palette.PILL if i == table.chosen else ""))
    if table.total:
        lines.append(row(table.total, palette.WHITE, bold=True, rule=True))
    return '<table cellspacing="0" cellpadding="4" width="100%">' + "".join(lines) + "</table>"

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
    changed = Signal()
    page_requested = Signal(str)                                    # a command that opens a fundamentals page

    def __init__(self, lab: Lab, snapshot: dict | None = None, tools_inside: bool = True, extras_inside: bool = True,
                 parent: QWidget | None = None):
        """tools_inside: the plot commands and Restore on a row of their own, above the controls, at the right;
        False when the page puts `tools` elsewhere (beside the lab's title). extras_inside: the same for `extras`, the
        secondary commands of a lab with its commands below."""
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
        self.motion: str | None = None                              # "step" or "run" while frames play
        self.pace = 1.0                                             # a frame lasts lab.frame_time x pace (a test hurries them)
        self.frame_timer = QTimer(self, interval=lab.frame_ms)
        self.frame_timer.timeout.connect(self.next_frame)

        controls = self.build_controls()
        self.build_commands()
        self.build_figure()
        self.build_strip()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        if lab.commands_below:
            self.arrange_commands_below(layout, controls, extras_inside)
        else:
            self.arrange(layout, controls, tools_inside)
        self.refresh()

    # ------------------------------------------------------------------ the parts of the view
    def build_controls(self) -> FlowLayout:
        """The lab's controls in a row that wraps; those it wants under the figure wait in `scrub`."""
        lab = self.lab
        controls = FlowLayout(16, 8)                                # wraps in a narrow window
        scrub = []                                                  # the controls that sit under the figure
        for control in lab.controls:
            widget = self.control_widget(control)
            if control.below:
                scrub.append(widget)
            else:
                controls.addWidget(widget)
        self.scrub = scrub
        self.lead = QLabel("", objectName="LabLead", wordWrap=True)      # wraps, never widens the page
        self.lead.setTextFormat(Qt.RichText)
        self.lead.hide()
        if not lab.commands_below:
            controls.addWidget(self.lead)
        return controls

    def build_commands(self) -> None:
        """`tools`: the lab's commands and Restore; `extras`: the secondary commands of a lab with its commands below."""
        lab = self.lab
        self.tools = QWidget(objectName="LabTools")
        commands = [action for action in lab.actions if not (lab.commands_below and action.top)]
        wraps = len(commands) > MANY_COMMANDS or any(action.quiet for action in commands)
        if wraps and not lab.commands_below:                        # many or quiet commands: they wrap in a narrow window
            tools = FlowLayout(8, 6, self.tools)
        else:
            tools = QHBoxLayout(self.tools)
            tools.setContentsMargins(0, 0, 0, 0)
            tools.setSpacing(8)
            tools.addStretch(1)                                     # a command that leaves does not stretch the others
        self.extras = QWidget(objectName="LabTools")                # secondary commands beside the controls
        extras = QHBoxLayout(self.extras)
        extras.setContentsMargins(0, 0, 0, 0)
        extras.setSpacing(4)
        for action in lab.actions:
            above = lab.commands_below and action.top
            name = ("LabLink" if action.opens else "PrimaryAction" if action.primary else "Quiet" if action.quiet
                    else "ToolChip" if lab.commands_below else "PlotAction")
            button = QPushButton(action.label, objectName=name, checkable=action.toggle)
            if lab.commands_below:
                button.setMinimumHeight(52 if action.primary else 36)
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(rich_tooltip(action.tip))
            button.clicked.connect(lambda _checked=False, key=action.key: self.act(key))
            (extras if above else tools).addWidget(button)
            self.action_buttons[action.key] = button
        self.reset_button = QPushButton(get_text("lab.reset"), objectName="Quiet")
        self.reset_button.setIcon(style.icon("reset", style.THEME.muted))
        self.reset_button.setIconSize(QSize(14, 14))
        self.reset_button.setCursor(Qt.PointingHandCursor)
        self.reset_button.setToolTip(get_text("lab.reset_tip"))
        self.reset_button.clicked.connect(self.reset)
        if lab.restore:
            tools.addWidget(self.reset_button)
        else:
            self.reset_button.hide()

    def build_figure(self) -> None:
        """The figure, the alert on its corner, and what its canvas answers to (mouse, keys, resizing)."""
        lab = self.lab
        self.plot = PlotCanvas()
        self.plot.setMinimumHeight(lab.height)
        if not lab.stretch:
            self.plot.setMaximumHeight(lab.height)
        self.plot.installEventFilter(self)
        self.alert = QLabel("", self.plot, objectName="LabAlert")    # over the figure's top-right corner: no layout shift
        self.alert.setTextFormat(Qt.PlainText)
        self.alert.hide()
        canvas = self.plot.canvas
        canvas.setAttribute(Qt.WA_OpaquePaintEvent, False)          # on a scaled screen the figure may be a pixel short of
        canvas.setAutoFillBackground(True)                          # its widget: that pixel is the card's, not white
        backdrop = canvas.palette()
        backdrop.setColor(QPalette.Window, QColor(palette.CARD))
        canvas.setPalette(backdrop)
        canvas.setFocusPolicy(Qt.StrongFocus)
        canvas.setToolTip(lab.tip or get_text("lab.figure_tip"))
        canvas.mpl_connect("motion_notify_event", self.on_move)
        canvas.mpl_connect("figure_leave_event", lambda _event: self.set_hovered(None))
        canvas.mpl_connect("button_press_event", self.on_press)
        canvas.mpl_connect("button_release_event", self.on_release)
        canvas.installEventFilter(self)
        self.resize_timer = QTimer(self, singleShot=True, interval=90)
        self.resize_timer.timeout.connect(self.redraw)

    def build_strip(self) -> None:
        """The strip of results with the lamp and "Measures", then the caption and the table."""
        self.strip = QFrame(objectName="LabStrip")
        strip = QHBoxLayout(self.strip)
        strip.setContentsMargins(0, 10, 0, 0)
        strip.setSpacing(0)
        self.metrics_layout = FlowLayout(0, 10)
        strip.addLayout(self.metrics_layout, 1)
        self.note = QLabel("", self)                                # the note's text; the page shows it as a tooltip only
        self.note.hide()
        self.note_button = QToolButton(objectName="LabNoteButton")  # the lamp: the note of the present state, on demand
        self.note_button.setIcon(style.icon("idea", style.THEME.accent))
        self.note_button.setIconSize(QSize(18, 18))
        self.note_button.setCursor(Qt.PointingHandCursor)
        self.note_button.setAccessibleName(get_text("lab.note"))
        self.note_button.clicked.connect(self.show_note)
        self.info_button = QPushButton(get_text("lab.measures"), objectName="Quiet", checkable=True)
        self.info_button.setCursor(Qt.PointingHandCursor)
        self.info_button.setToolTip(get_text("lab.measures_tip"))
        self.info_button.toggled.connect(lambda _on: self.show_caption())
        strip.addSpacing(12)
        strip.addWidget(self.note_button, 0, Qt.AlignVCenter)
        strip.addWidget(self.info_button, 0, Qt.AlignVCenter)
        self.caption = QLabel("", objectName="LabCaption", wordWrap=True)
        self.caption.setTextFormat(Qt.RichText)
        self.caption.hide()
        self.table = QLabel("", objectName="LabTable")
        self.table.setTextFormat(Qt.RichText)
        self.table.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.table.hide()

    def arrange_commands_below(self, layout: QVBoxLayout, controls: FlowLayout, extras_inside: bool) -> None:
        """Controls and extras above the figure, the commands under it (a lab with commands_below)."""
        if extras_inside:
            top = QHBoxLayout()
            top.setSpacing(12)
            top.addLayout(controls)
            top.addStretch(1)
            top.addWidget(self.extras, 0, Qt.AlignTop)
            layout.addLayout(top)
        else:                                                       # the page shows the extras beside the lab's title
            layout.addLayout(controls)
        layout.addWidget(self.lead)                                 # its own line: wraps in a narrow window
        layout.addWidget(self.plot, 1)
        if self.scrub:                                              # the main command and the slider under the figure
            moving = QHBoxLayout()
            moving.setSpacing(18)
            moving.addWidget(self.tools, 0, Qt.AlignVCenter)
            for group in self.scrub:
                moving.addWidget(group, 1)
            layout.addLayout(moving)
        else:
            self.strip.layout().insertWidget(1, self.tools, 0, Qt.AlignVCenter)     # metrics at the left, commands at the right
        layout.addWidget(self.strip)
        layout.addWidget(self.caption)

    def arrange(self, layout: QVBoxLayout, controls: FlowLayout, tools_inside: bool) -> None:
        """Controls and commands above the figure; the strip, the table (or the table beside the figure) and the caption under it."""
        lab = self.lab
        if tools_inside and lab.tools_row:
            top = QHBoxLayout()
            top.addStretch(1)
            top.addWidget(self.tools)
            layout.addLayout(top)
        elif tools_inside:
            controls.addWidget(self.tools)
        layout.addLayout(controls)
        if lab.table_beside:                                        # a short history at the figure's right
            self.table.setObjectName("LabTableBeside")
            self.table.setFixedWidth(BESIDE_WIDTH)                  # a steady figure while the rows come in
            row = QHBoxLayout()
            row.setSpacing(18)
            row.addWidget(self.plot, 1)
            row.addWidget(self.table, 0, Qt.AlignTop)
            layout.addLayout(row, 1)
            layout.addWidget(self.strip)
        else:
            layout.addWidget(self.plot, 1)
            layout.addWidget(self.strip)
            layout.addWidget(self.table)
        layout.addWidget(self.caption)

    # ------------------------------------------------------------------ controls
    def control_widget(self, control: Control) -> QWidget:
        group = QWidget(objectName="LabControl")
        group.setProperty("alone", control.alone)
        row = QHBoxLayout(group)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        if control.tip:
            group.setToolTip(rich_tooltip(control.tip))
        value = self.settings.get(control.key, control.values[control.initial])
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
            row.addWidget(QLabel(control.label, objectName="LabScrubLabel" if control.below else "LabControlLabel"))
            buttons = []
            if control.shortcuts:                                   # the values offered first
                segments = Segmented([f"{v:g}" for v in control.shortcuts], exclusive=False)
                for button, shortcut in zip(segments.buttons, control.shortcuts, strict=True):
                    button.setToolTip(get_text("lab.shortcut_tip", value=shortcut))
                    button.clicked.connect(lambda _checked=False, key=control.key, v=shortcut: self.set_value(key, v))
                    buttons.append(button)
                row.addWidget(segments)
            self.shortcuts[control.key] = buttons
            slider = QSlider(Qt.Horizontal, objectName="LabScrub" if control.below else "LabSliderQuiet" if buttons else "LabSlider")
            slider.setRange(0, len(control.values) - 1)
            slider.setValue(position(control, value))
            slider.setPageStep(1)
            slider.setCursor(Qt.PointingHandCursor)
            slider.valueChanged.connect(lambda i, key=control.key: self.choose(key, self.control(key).values[i]))
            if buttons:                                             # every other value: small and quiet
                slider.setFixedWidth(64)
                slider.setToolTip(rich_tooltip(get_text("lab.fine_tip")))
                row.addSpacing(6)
                row.addWidget(slider)
            else:
                slider.setMinimumWidth(control.width or 110)
                if control.ends:                                    # what the two extremes of the slider are
                    row.addWidget(QLabel(control.ends[0], objectName="LabControlEnd"))
                row.addWidget(slider, 1)
                if control.ends:
                    row.addWidget(QLabel(control.ends[1], objectName="LabControlEnd"))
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
        self.halt()
        old = self.settings.get(key)
        self.settings = self.lab.adjust(dict(self.settings) | {key: value}, key, old)
        self.refresh()

    def set_value(self, key: str, value) -> None:
        """A shortcut: the slider moves, and with it the settings."""
        index = position(self.control(key), value)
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
            slider.setValue(position(self.control(key), self.settings[key]))
            slider.blockSignals(False)
        for key, choice in self.choices.items():
            choice.button(self.control(key).values.index(self.settings[key])).setChecked(True)
        for key, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(bool(self.settings[key]))
            box.blockSignals(False)

    def reset(self) -> None:
        """The lab's initial state."""
        self.halt()
        self.settings = self.lab.settings()
        self.sync_widgets()
        self.refresh()

    def act(self, key: str) -> None:
        if self.state is None:
            return
        page = self.lab.link(key, self.state)
        if page:
            self.halt()
            self.page_requested.emit(page)
            return
        motion = next((a.motion for a in self.lab.actions if a.key == key), "")
        if motion == "run" and self.motion == "run":                # Pause
            self.halt()
            self.refresh()
        elif motion == "step" and self.motion is not None and not self.lab.at_rest(self.settings):
            self.halt()                                             # impatient: the step under way, whole
            self.finish_step()
        elif motion:
            self.halt()
            settings = self.lab.rewind(key, self.state, dict(self.settings))      # a run at its end begins again
            if settings != self.settings:
                self.settings = settings
                self.state = self.lab.state(settings)
            self.play(motion)
        else:
            self.halt()
            self.settings = self.lab.act(key, self.state, dict(self.settings))
            self.refresh()

    # ------------------------------------------------------------------ frames
    def play(self, motion: str) -> None:
        """One step's frames ("step") or every frame to the end ("run"); with animations off, whole steps at once."""
        if motion == "step" and not style.motion_allowed():
            self.finish_step()
            return
        self.motion = motion
        self.next_frame()
        if self.motion is not None:
            self.frame_timer.start(round(self.lab.frame_time(self.settings) * self.pace))

    def next_frame(self) -> None:
        if not style.motion_allowed():
            self.finish_step()
            if self.lab.advance(self.state, self.settings) is None:
                self.halt()
                self.refresh()
            return
        settings = self.lab.advance(self.state, self.settings)
        if settings is None:
            self.halt()
            self.refresh()
            return
        self.settings = settings
        if self.motion == "step" and self.lab.at_rest(settings):
            self.halt()
        else:
            self.frame_timer.setInterval(round(self.lab.frame_time(settings) * self.pace))
        self.refresh()

    def finish_step(self) -> None:
        """Every frame left of the step under way (or of the next one), shown at once."""
        for _frame in range(64):
            settings = self.lab.advance(self.state, self.settings)
            if settings is None:
                break
            self.settings = settings
            self.state = self.lab.state(settings)
            if self.lab.at_rest(settings):
                break
        self.refresh()

    def halt(self) -> None:
        self.frame_timer.stop()
        self.motion = None

    def snapshot(self) -> dict:
        return {"settings": dict(self.settings)}

    # ------------------------------------------------------------------ state
    def refresh(self) -> None:
        """A new state for the settings: the controls that apply, the strip, the note and the figure."""
        try:
            self.state = self.lab.state(self.settings)
        except (ArithmeticError, ValueError) as error:              # said on the figure: the note is only a tooltip
            self.show_alert(get_text("explorer.cannot", error=error), warning=True)
            return
        self.hovered = None
        for key, slider in self.sliders.items():                    # a slider whose range depends on the state
            top = self.lab.limit(key, self.settings)
            if top is not None and slider.maximum() != top:
                slider.blockSignals(True)
                slider.setMaximum(top)
                slider.blockSignals(False)
        self.sync_widgets()                                         # frames and keys move the controls too
        lead = self.lab.lead(self.state)
        self.lead.setText(minus(lead))
        self.lead.setVisible(bool(lead))
        for control in self.lab.controls:
            self.groups[control.key].setVisible(self.lab.shown(control, self.settings))
        for key, label in self.shown.items():
            label.setText(self.control(key).show(self.settings[key]))
            for button in self.shortcuts[key]:
                button.setChecked(f"{self.settings[key]:g}" == button.text())
        clear_layout(self.metrics_layout)
        metrics = [] if self.lab.metrics_in_figure(self.state) else self.lab.metrics(self.state)
        for k, metric in enumerate(metrics):
            if k:
                self.metrics_layout.addWidget(QFrame(objectName="StripRule", frameShape=QFrame.VLine))
            self.metrics_layout.addWidget(self.metric_widget(metric))
        self.set_note(self.lab.note(self.state))
        self.caption.setText(minus(self.lab.caption(self.state)))
        self.show_caption()
        alert = self.lab.alert(self.state)
        self.show_alert(alert or self.lab.notice(self.state), warning=bool(alert))
        for action in self.lab.actions:
            button = self.action_buttons[action.key]
            button.setVisible(self.lab.offered(action.key, self.settings))
            button.setEnabled(self.lab.enabled(action.key, self.state) or (action.motion == "run" and self.motion == "run"))
            if action.playing_label:
                button.setText(action.playing_label if self.motion == "run" else self.lab.naming(action.key, self.state) or action.label)
            else:
                button.setText(get_text("panel.view_code") if action.opens else self.lab.naming(action.key, self.state) or action.label)
            if button.isCheckable():
                button.setChecked(bool(self.settings.get(action.key)))
        self.show_table()
        self.redraw()
        self.changed.emit()

    def set_note(self, note: str) -> None:
        """The note of the present state: the lamp's tooltip (rich text, so that Qt wraps it)."""
        self.note.setText(minus(note))
        self.note_button.setToolTip(f"<p>{minus(note)}</p>" if note else "")
        self.note_button.setVisible(bool(note))

    def show_note(self) -> None:
        """The note at once, under the lamp: what a click or Enter on it does (a tooltip alone needs the mouse)."""
        place = self.note_button.mapToGlobal(QPoint(0, self.note_button.height() + 4))
        QToolTip.showText(place, self.note_button.toolTip(), self.note_button)

    def show_caption(self) -> None:
        """The caption, what the measures are, is open only while "Measures" is on."""
        written = bool(self.caption.text())
        self.info_button.setVisible(written)
        self.caption.setVisible(written and self.info_button.isChecked())

    def show_table(self) -> None:
        """The lab's table, if it has one, with the row of the item under the mouse highlighted."""
        table = self.lab.table(self.state, self.hovered) if self.state is not None else None
        self.table.setVisible(table is not None)
        if table is not None:
            self.table.setText(minus(table_html(table)))

    def show_alert(self, text: str, warning: bool) -> None:
        """A remark on the figure's corner: a warning (part of a curve outside the window, settings that cannot be
        computed) or a neutral notice (the scale follows the curve); none when there is no text."""
        self.alert.setText(("▲  " if warning else "") + minus(text))
        self.alert.setProperty("kind", "warning" if warning else "info")
        repolish(self.alert)
        self.alert.setVisible(bool(text))
        self.place_alert()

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
        if metric.color:                                                    # the colour of the panel it belongs to
            title.setTextFormat(Qt.RichText)
            title.setText(f'<span style="color:{metric.color}">●</span>&nbsp;&nbsp;{minus(metric.title)}')
        value = QLabel(minus(metric.value), objectName="MetricValue")
        value.setTextFormat(Qt.RichText)
        value.setProperty("kind", metric.kind)
        repolish(value)
        column.addWidget(title)
        column.addWidget(value)
        if metric.detail:
            detail = QLabel(minus(metric.detail), objectName="MetricDetail")
            detail.setTextFormat(Qt.RichText)
            detail.setProperty("kind", metric.detail_kind)
            repolish(detail)
            column.addWidget(detail)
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
                self.halt()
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
        if self.handle is not None and self.lab.grabbable(self.hovered):
            self.plot.canvas.setCursor(Qt.ClosedHandCursor)
        if self.handle is not None:
            self.on_move(event)

    def on_release(self, _event) -> None:
        if self.handle is not None and self.lab.grabbable(self.hovered):
            self.plot.canvas.setCursor(Qt.OpenHandCursor)
        self.handle = None

    def set_hovered(self, hovered) -> None:
        if hovered != self.hovered:
            self.hovered = hovered
            if self.lab.grabbable(hovered):
                self.plot.canvas.setCursor(Qt.OpenHandCursor)
            elif self.lab.clickable(hovered):
                self.plot.canvas.setCursor(Qt.PointingHandCursor)
            else:
                self.plot.canvas.unsetCursor()
            self.show_table()
            self.redraw()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.plot.canvas and event.type() == event.Type.KeyPress and event.key() in KEYS:
            settings = self.lab.press(KEYS[event.key()], self.state, dict(self.settings)) if self.state is not None else None
            if settings is not None:
                self.halt()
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
            least = self.lab.height_for(self.plot.width())
            if least != self.plot.minimumHeight():
                if not self.lab.stretch:                            # a figure that keeps its height: exactly `least`
                    self.plot.setMaximumHeight(max(least, self.plot.maximumHeight()))
                self.plot.setMinimumHeight(least)
                if not self.lab.stretch:
                    self.plot.setMaximumHeight(least)
        return super().eventFilter(watched, event)

    def redraw(self) -> None:
        if self.state is None:
            return
        self.lab.draw(self.plot.figure, self.state, self.hovered)
        self.plot.redraw()
