# ==============================================================================
#                        CASSIO MURAKAMI - FEM SOLVER
#                          Project: Fundamentals UI
#                             Title: controls.py
# ==============================================================================
"""
The controls the wings share, so that the product answers the hand in one way: born on the cover of the Numerical
Fundamentals (2026-10-14) and moved here when CAE Fundamentals took the same language for its bench selector
(2026-10-17).

- Spring: a value drawn to its target as by a critically damped spring (no overshoot, no fixed duration);
- Motion: a widget whose look follows springs; Pressable: one that answers as a button does (lit under the pointer,
  pressed on the press, released without opening when the pointer leaves first, Enter/Space, a keyboard focus ring);
- Segmented: buttons on one dark track, the chosen one a lighter pill that slides to a new choice;
- FlowLayout: items in a row that wraps (chips, the controls of a laboratory).

Every motion asks `motion_allowed()` first ("Show animations in Windows"): with animations off things change at once.
A wing that wants its own switch for tests overrides the method `motion_allowed` of its subclass.
"""
import math
import sys

from PySide6.QtCore import QEasingCurve, QElapsedTimer, QPoint, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLayout, QPushButton, QWidget

from fundamentals_ui import theme

FRAME_MS = 8
SLIDE_MS = 240                         # the pill of a Segmented reaches its segment without overshoot

def motion_allowed() -> bool:
    """False when the reader turned animations off ("Show animations in Windows"): the controls then change at once."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        enabled = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)   # SPI_GETCLIENTAREAANIMATION
        return bool(enabled.value)
    except (AttributeError, OSError):
        return True

def mix(first: str, second: str, share: float) -> QColor:
    """The colour `share` of the way from `first` to `second` (0 to 1)."""
    a, b, t = QColor(first), QColor(second), min(max(share, 0.0), 1.0)
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))

class Spring:
    """A value drawn to its target as by a critically damped spring: no overshoot, and no fixed duration. `response`
    is the time, in seconds, it takes to arrive, near enough. A new target keeps the value and the velocity of the
    instant, so a motion is redirected without a jump."""

    def __init__(self, value: float = 0.0, response: float = 0.3):
        self.value, self.target, self.velocity, self.response = value, value, 0.0, response

    def advance(self, dt: float) -> None:
        """The exact motion after dt seconds: x(t) = target + (d + c t) e^(-w t), d the present offset."""
        w = 2.0 * math.pi / self.response
        d = self.value - self.target
        c = self.velocity + w * d
        decay = math.exp(-w * dt)
        self.value = self.target + (d + c * dt) * decay
        self.velocity = (self.velocity - w * c * dt) * decay

    def settled(self) -> bool:
        return abs(self.value - self.target) < 1e-3 and abs(self.velocity) < 1e-2

    def snap(self, value: float | None = None) -> None:
        self.target = self.target if value is None else value
        self.value, self.velocity = self.target, 0.0

class Motion(QWidget):
    """A widget whose look follows springs: `spring` makes one, `aim` sends it to a target from where it is, and `moved`
    is called at every frame (and when a change is made at once)."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.springs: list[Spring] = []
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=FRAME_MS)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)

    def motion_allowed(self) -> bool:
        return motion_allowed()

    def spring(self, value: float, response: float) -> Spring:
        made = Spring(value, response)
        self.springs.append(made)
        return made

    def aim(self, spring: Spring, target: float) -> None:
        """Send a spring to another target from where it is; at once when the reader turned animations off."""
        if not self.motion_allowed() or not self.isVisible():
            spring.snap(target)
            self.moved()
            return
        spring.target = target
        if not self.timer.isActive():
            self.clock.restart()
            self.timer.start()

    def tick(self) -> None:
        dt = min(self.clock.restart() / 1000.0, 0.05)
        for spring in self.springs:
            spring.advance(dt)
        if all(spring.settled() for spring in self.springs):
            for spring in self.springs:
                spring.snap()
            self.timer.stop()
        self.moved()

    def moved(self) -> None:
        self.update()

class Pressable(Motion):
    """A widget that answers the hand as a button does: lit under the pointer (`hover`), pressed on the press and
    not on the release (`press`), released without opening when the pointer leaves before the button does, opened by
    Enter or Space too, and with a focus ring (`ring`) only for a focus that came by the keyboard. `open` is what it
    does."""

    def __init__(self, hover: float, press: float, parent: QWidget | None = None):
        """hover, press: the response times, in seconds, of the two springs."""
        super().__init__(parent)
        self.hover, self.press = self.spring(0.0, hover), self.spring(0.0, press)
        self.held = False                               # the button went down on this widget and is still down
        self.ring = False                               # the focus came by the keyboard: shown
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def open(self) -> None:
        raise NotImplementedError

    def enterEvent(self, event) -> None:
        self.aim(self.hover, 1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.aim(self.hover, 0.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.held = True
            self.aim(self.press, 1.0)                               # the answer to the press is on the press
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self.held:                                               # dragged away: released; dragged back: pressed again
            self.aim(self.press, 1.0 if self.rect().contains(event.position().toPoint()) else 0.0)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.held:
            self.held = False
            self.aim(self.press, 0.0)
            if self.rect().contains(event.position().toPoint()):
                self.open()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.open()
        else:
            super().keyPressEvent(event)                            # the arrows and the digits: the page's

    def focusInEvent(self, event) -> None:
        self.ring = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason, Qt.ShortcutFocusReason)
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.ring = False
        self.update()
        super().focusOutEvent(event)

class Segmented(QWidget):
    """Buttons on one track; the chosen one is a lighter pill under its text. The pill slides to a new choice from where
    it is on screen, so a second click during the slide simply redirects it; with animations turned off it jumps.
    exclusive=False: shortcut values, where no button is chosen while the value is another one. The buttons are named
    "Segment" for the style sheet of the wing; `track` and `pill` are the colours of the track and of the pill."""

    def __init__(self, names: list[str], exclusive: bool = True, parent: QWidget | None = None,
                 track: str = theme.TRACK, pill: str = theme.PILL):
        super().__init__(parent)
        self.setObjectName("Segmented")
        self.track_colour, self.pill_colour = track, pill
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

    def motion_allowed(self) -> bool:
        return motion_allowed()

    def target(self) -> QRectF:
        chosen = self.group.checkedButton() or next((b for b in self.buttons if b.isChecked()), None)
        return QRectF(chosen.geometry()) if chosen is not None else QRectF()

    def follow(self, _button=None, _checked=None) -> None:
        target = self.target()
        self.slide.stop()
        if self.pill.isNull() or target.isNull() or not self.isVisible() or not self.motion_allowed():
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
        painter.setBrush(QColor(self.track_colour))
        painter.drawRoundedRect(QRectF(self.rect()), 10, 10)
        if not self.pill.isNull():
            painter.setBrush(QColor(self.pill_colour))
            painter.drawRoundedRect(self.pill, 7, 7)

class FlowLayout(QLayout):
    """Items in a row that wraps to the next line when the width runs out (a narrow window), each line centred
    vertically. Hidden items take no room. A widget with the property "alone" keeps a line to itself."""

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

class Switch(QPushButton):
    """An on/off switch: a rounded track with a knob, checkable like a check box (toggled, isChecked); its text is
    drawn at the left, the track at the right."""
    TRACK_WIDTH, TRACK_HEIGHT = 38, 22

    def __init__(self, text: str = "", checked: bool = False, parent: QWidget | None = None):
        super().__init__(text, parent, checkable=True)
        self.setChecked(checked)
        self.setObjectName("Switch")
        self.setCursor(Qt.PointingHandCursor)
        self.setFlat(True)

    def sizeHint(self) -> QSize:
        text = self.fontMetrics().horizontalAdvance(self.text())
        return QSize(text + 16 + self.TRACK_WIDTH, max(self.TRACK_HEIGHT + 8, self.fontMetrics().height() + 8))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        enabled = self.isEnabled()
        painter.setPen(QColor(theme.TEXT if enabled else theme.DISABLED))
        painter.drawText(QRectF(0, 0, self.width() - self.TRACK_WIDTH - 8, self.height()), Qt.AlignLeft | Qt.AlignVCenter,
                         self.text())
        track = QRectF(self.width() - self.TRACK_WIDTH, (self.height() - self.TRACK_HEIGHT) / 2,
                       self.TRACK_WIDTH, self.TRACK_HEIGHT)
        on = self.isChecked()
        painter.setPen(QColor(theme.ACCENT) if self.hasFocus() else Qt.NoPen)
        painter.setBrush(QColor(theme.ACCENT if on and enabled else theme.FIELD_BORDER if enabled else theme.BORDER))
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        knob = track.height() - 6
        x = track.right() - knob - 3 if on else track.left() + 3
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.ON_ACCENT if on else theme.TEXT))
        painter.drawEllipse(QRectF(x, track.top() + 3, knob, knob))

    def hitButton(self, _position) -> bool:
        return True                                                   # the whole row toggles, as a check box does
