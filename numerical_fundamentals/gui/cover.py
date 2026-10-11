# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: cover.py
# ==============================================================================
"""
The cover: the page the window opens on, and the map of the project. The six chapters are one journey, so they are
laid out as one: a thread runs down the page through six numbered nodes, in the order of the journey (linear systems
-> roots -> least squares -> interpolation -> integration -> ODEs), and each node opens a card with the chapter's
method at work in one picture (numerical_fundamentals/cover.py: computed by the cores), its title, one sentence about
what it adds to the story, and the fundamentals inside it (the titles of its pages, so the map never differs from the
chapters). In a wide window the title and the sentence of the project stand at the left and the journey at the right;
in a narrow one the title comes first and the journey follows, scrolling. A click, Enter on a focused card, or the
keys 1 to 6 open the chapter.

A discreet button at the top right opens a sheet that comes from the right edge with the author of the project and
its main literature; Esc, the close button, or a click outside it send the sheet back where it came from.

Everything answers the hand: lit under the pointer, pressed on the press (not on the release), released without
opening when the pointer leaves before the button does. Every change is a critically damped spring from the value on
screen, so a new intention redirects a motion at any instant; with animations turned off in Windows things change at
once. Only the look of a widget is animated, never a computed curve.
"""
import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetricsF, QLinearGradient, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QBoxLayout, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QToolButton, QVBoxLayout,
                               QWidget)

from numerical_fundamentals import __version__, cover, palette
from numerical_fundamentals.cases import CHAPTERS
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.localize import chapter_heading, chapter_title, page_text
from numerical_fundamentals.i18n import get_text

COLUMN = 1240                   # pixels: the widest the cover gets
PATH_WIDTH = 860                # the widest the journey gets
WIDE = 980                      # the least width of a window where the title stands beside the journey
LEDE_SHARE, LEDE_LEAST, LEDE_MOST = 0.30, 320, 400     # the title's column, in a wide window
STAGE_GAP = 56                  # between the title's column and the journey
RAIL = 64                       # a card's strip at the left, where the thread and its node run
NODE = 15                       # the radius of a node
EDGE = 4                        # around a card: room for the lift under the pointer and for the focus ring
PAD_X, PAD_Y = 22, 11           # inside a card
RADIUS = 18
ARROW = 24                      # the way in at the card's right edge, shown as the hand arrives
PICTURE_SHARE, PICTURE_MOST, PICTURE_LEAST_CARD = 0.30, 205, 430   # a picture's width, of its card's; no picture in a narrower card
ROW_MOST, ROW_NARROW = 150, 118  # a card's tallest height in a wide window, and its height when the page scrolls
LIFT, SINK = 0.010, 0.026       # the scale of a card under the pointer, and while it is pressed
RISE = 14                       # pixels a card rises while it appears
STAGGER_MS = 70                 # between the arrivals of two cards, when the window opens: the thread is drawn as they come
FRAME_MS = 8
FONTS = ("Segoe UI Variable Display", style.HEADING_FONT)       # the display cut where Windows has it
SEPARATOR = "  ·  "             # between two fundamentals on a line
STROKE = 150.0                  # pixels: a picture taller than this is drawn with wider strokes, in proportion
PANEL_WIDTH = 400               # the sheet of the author and the literature
BUTTON = 32                     # the diameter of the discreet button of the sheet

ROLE_COLORS = {cover.REFERENCE: palette.SLATE, cover.ANSWER: palette.BLUE, cover.SECOND: palette.GOLD,
               cover.GUIDE: palette.GREY, cover.AXIS: palette.DARK_GREY}
ROLE_WIDTHS = {cover.REFERENCE: 2.8, cover.ANSWER: 2.4, cover.SECOND: 2.2, cover.GUIDE: 1.2, cover.AXIS: 1.2}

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

def mix(first: str, second: str, share: float) -> QColor:
    a, b, t = QColor(first), QColor(second), min(max(share, 0.0), 1.0)
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))

def face(points: float, weight: QFont.Weight = QFont.Normal, tracking: float = 100.0, italic: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(list(FONTS))
    font.setPointSizeF(points)
    font.setWeight(weight)
    font.setItalic(italic)
    font.setLetterSpacing(QFont.PercentageSpacing, tracking)        # large text reads better a little tighter
    return font

def paint_picture(painter: QPainter, picture: cover.Picture, box: QRectF, ground: QColor, lit: float) -> None:
    """The marks of a picture inside `box`, each in the colour of its role; `ground`: the card under them."""
    x0, x1, y0, y1 = picture.window

    def place(point: tuple[float, float]) -> QPointF:
        return QPointF(box.left() + (point[0] - x0) / (x1 - x0) * box.width(),
                       box.bottom() - (point[1] - y0) / (y1 - y0) * box.height())
    bold = min(max(box.height() / STROKE, 1.0), 1.4)
    painter.save()
    painter.setClipRect(box.adjusted(-6, -6, 6, 6))
    for mark in picture.marks:
        color = QColor(ROLE_COLORS[mark.role])
        points = [place(point) for point in mark.points]
        if mark.kind == cover.AREA:
            color.setAlphaF(0.13 + 0.07 * lit)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPolygon(QPolygonF(points))
        elif mark.kind == cover.LINE:
            pen = QPen(color, ROLE_WIDTHS[mark.role] * bold, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            if mark.dashed:
                pen.setCapStyle(Qt.FlatCap)
                pen.setDashPattern([3.0, 3.0])
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawPolyline(QPolygonF(points))
        else:
            painter.setPen(QPen(color if mark.hollow else ground, 1.8 * bold))
            painter.setBrush(ground if mark.hollow else color)
            for point in points:
                painter.drawEllipse(point, 4.4 * bold, 4.4 * bold)
    painter.restore()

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

    def spring(self, value: float, response: float) -> Spring:
        made = Spring(value, response)
        self.springs.append(made)
        return made

    def aim(self, spring: Spring, target: float) -> None:
        """Send a spring to another target from where it is; at once when the reader turned animations off."""
        if not style.motion_allowed() or not self.isVisible():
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

# ------------------------------------------------------------------------------
# A chapter's card on the thread
# ------------------------------------------------------------------------------
class ChapterTile(Motion):
    """One chapter on the cover: its node on the thread, and its card with the picture, the title, the sentence of
    the story and the fundamentals; it opens the chapter."""
    clicked = Signal(int)

    def __init__(self, chapter: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.chapter = chapter
        self.picture = cover.picture(chapter)
        self.label, self.title, self.role = "", "", ""
        self.topics: tuple[str, ...] = ()               # its fundamentals, in the order of its pages
        self.first = self.last = False                  # the thread begins at the first node and ends at the last
        self.heights = (0.0, 0.0, 0.0)                  # title, sentence and fundamentals: the largest of the journey
        self.own = (0.0, 0.0, 0.0)                      # the same, of this card
        self.hover, self.press, self.appear = self.spring(0.0, 0.35), self.spring(0.0, 0.16), self.spring(1.0, 0.45)
        self.held = False                               # the button went down on this tile and is still down
        self.ring = False                               # the focus came by the keyboard: shown
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumWidth(RAIL + 160)

    # ------------------------------------------------------------------ texts
    def set_texts(self, label: str, title: str, role: str, topics: tuple[str, ...], name: str) -> None:
        self.label, self.title, self.role, self.topics = label, title, role, topics
        self.setAccessibleName(name)
        self.setAccessibleDescription(f"{role} " + ", ".join(topics))
        self.update()

    def set_place(self, first: bool, last: bool) -> None:
        self.first, self.last = first, last
        self.update()

    @staticmethod
    def fonts() -> tuple[QFont, QFont, QFont, QFont]:
        """The number in the node, the title, the sentence of the story and the fundamentals."""
        return face(8.5, QFont.DemiBold, 104.0), face(14.0, QFont.DemiBold, 99.0), face(10.0), face(9.0)

    def topic_lines(self, width: float) -> list[str]:
        """The fundamentals on as few lines as `width` allows: a line breaks between two of them, never inside one."""
        metrics = QFontMetricsF(self.fonts()[3])
        lines: list[str] = []
        for topic in self.topics:
            if lines and metrics.horizontalAdvance(lines[-1] + SEPARATOR + topic) <= width:
                lines[-1] += SEPARATOR + topic
            else:
                lines.append(topic)
        return lines

    def text_needs(self, width: float) -> tuple[float, float, float]:
        """The heights its title, its sentence and its fundamentals take in a column `width` wide (they wrap)."""
        _number, title, role, topics = self.fonts()
        flags = Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap
        wrapped_title = QFontMetricsF(title).boundingRect(QRectF(0, 0, width, 10000), flags, self.title)
        wrapped_role = QFontMetricsF(role).boundingRect(QRectF(0, 0, width, 10000), flags, self.role) if self.role else QRectF()
        return wrapped_title.height(), wrapped_role.height(), len(self.topic_lines(width)) * QFontMetricsF(topics).lineSpacing()

    def set_text_heights(self, largest: tuple[float, float, float], own: tuple[float, float, float]) -> None:
        """The largest heights of the journey place every card's title at the same height; what follows the title
        sits under it at the card's own heights (a sentence of one line does not leave a gap)."""
        self.heights, self.own = largest, own
        self.update()

    @staticmethod
    def block(heights: tuple[float, float, float]) -> float:
        """The height of a title, a sentence and fundamentals together, with their spacing."""
        title, role, topics = heights
        return title + (4 + role if role else 0) + (7 + topics if topics else 0)

    def text_block(self) -> float:
        """The height the texts of the tallest card take: the least a card can be."""
        return self.block(self.heights)

    @staticmethod
    def picture_width(card_width: float) -> float:
        """The width of the picture of a card `card_width` wide: none when the card is too narrow to share."""
        return 0.0 if card_width < PICTURE_LEAST_CARD else min(PICTURE_SHARE * card_width, PICTURE_MOST)

    @staticmethod
    def text_width(tile_width: float) -> float:
        """The width the texts of a tile `tile_width` wide get: its card, less the picture, the paddings and the way in."""
        card = tile_width - RAIL - EDGE
        picture = ChapterTile.picture_width(card)
        return card - 2 * PAD_X - ARROW - (picture + PAD_X if picture else 0.0)

    def card_rect(self) -> QRectF:
        return QRectF(RAIL, EDGE, self.width() - RAIL - EDGE, self.height() - 2 * EDGE)

    def sizeHint(self) -> QSize:
        return QSize(RAIL + 560, round(2 * EDGE + 2 * PAD_Y + max(self.text_block(), 70)))

    # ----------------------------------------------------------------- motion
    def rest(self) -> None:
        """At rest and whole, at once: the cover comes back as it was left."""
        self.timer.stop()
        self.held = False
        self.hover.snap(1.0 if self.underMouse() else 0.0)
        self.press.snap(0.0)
        self.appear.snap(1.0)
        self.update()

    # ------------------------------------------------------------------ input
    def open(self) -> None:
        self.clicked.emit(self.chapter)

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
            super().keyPressEvent(event)                            # the arrows and the digits: the cover's

    def focusInEvent(self, event) -> None:
        self.ring = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason, Qt.ShortcutFocusReason)
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.ring = False
        self.update()
        super().focusOutEvent(event)

    # ------------------------------------------------------------------ paint
    def paintEvent(self, _event) -> None:
        t = style.THEME
        hover, press, appear = self.hover.value, self.press.value, min(max(self.appear.value, 0.0), 1.0)
        lit = max(hover, 1.0 if self.ring else 0.0)
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        painter.setOpacity(appear)
        number_font, title_font, role_font, topics_font = self.fonts()

        # the thread and the node: they stay put, the card moves
        x, y = RAIL / 2.0, self.height() / 2.0
        painter.setPen(QPen(QColor(palette.PILL), 2.0, Qt.SolidLine, Qt.FlatCap))
        painter.drawLine(QPointF(x, y if self.first else 0.0), QPointF(x, y if self.last else float(self.height())))
        painter.setPen(QPen(mix(palette.PILL, t.accent, lit), 2.0))
        painter.setBrush(mix(t.surface, t.accent, 0.16 * lit))
        painter.drawEllipse(QPointF(x, y), NODE, NODE)
        painter.setFont(number_font)
        painter.setPen(mix(t.muted, t.accent, lit))
        painter.drawText(QRectF(x - NODE, y - NODE, 2 * NODE, 2 * NODE), Qt.AlignCenter, self.label)

        card = self.card_rect()
        centre = card.center()
        scale = 1.0 + LIFT * hover - SINK * press
        painter.translate(centre.x(), centre.y() + RISE * (1.0 - appear))
        painter.scale(scale, scale)
        painter.translate(-centre.x(), -centre.y())

        ground = mix(mix(palette.CARD, palette.HOVER, 0.75 * lit).name(), palette.PRESSED, 0.5 * press)
        sheen = QLinearGradient(card.topLeft(), card.bottomLeft())     # a material lit from above, barely
        sheen.setColorAt(0.0, mix(ground.name(), palette.WHITE, 0.035))
        sheen.setColorAt(0.5, ground)
        painter.setPen(Qt.NoPen)
        painter.setBrush(sheen)
        painter.drawRoundedRect(card, RADIUS, RADIUS)
        if self.ring:
            painter.setPen(QPen(QColor(t.accent), 2.0))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(card.adjusted(1, 1, -1, -1), RADIUS - 1, RADIUS - 1)

        left = card.left() + PAD_X
        picture_width = self.picture_width(card.width())
        if picture_width:
            box = QRectF(left, card.top() + PAD_Y, picture_width, card.height() - 2 * PAD_Y)
            painter.setOpacity(appear * (0.86 + 0.14 * lit))
            paint_picture(painter, self.picture, box, ground, lit)
            left += picture_width + PAD_X
        width = card.right() - PAD_X - ARROW - left
        painter.setOpacity(appear)

        painter.setFont(face(12.0))                                 # the way in shows itself as the hand arrives
        painter.setPen(QColor(t.accent))
        painter.setOpacity(appear * lit)
        painter.drawText(QRectF(card.right() - PAD_X - ARROW + 10, card.top(), ARROW, card.height()).translated(-6.0 * (1.0 - lit), 0),
                         Qt.AlignLeft | Qt.AlignVCenter, "→")
        painter.setOpacity(appear)

        title_height, role_height, _topics_height = self.own
        top = centre.y() - self.text_block() / 2.0
        painter.setFont(title_font)
        painter.setPen(QColor(t.heading))
        painter.drawText(QRectF(left, top, width, title_height), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.title)
        top += title_height + 4
        if role_height:
            painter.setFont(role_font)
            painter.setPen(mix(t.muted, t.prose, 0.55 + 0.45 * lit))
            painter.drawText(QRectF(left, top, width, role_height), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.role)
            top += role_height + 7
        painter.setFont(topics_font)
        painter.setPen(mix(palette.GREY, t.muted, 0.5 + 0.5 * lit))
        metrics = QFontMetricsF(topics_font)
        for index, text in enumerate(self.topic_lines(width)):
            row = QRectF(left, top + index * metrics.lineSpacing(), width, metrics.lineSpacing())
            painter.drawText(row, Qt.AlignLeft | Qt.AlignVCenter, metrics.elidedText(text, Qt.ElideRight, width))

# ------------------------------------------------------------------------------
# The discreet button and the sheet of the author and the literature
# ------------------------------------------------------------------------------
class AboutButton(Motion):
    """A small ring with an "i" at the cover's top right corner: quiet until the hand arrives."""
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.hover, self.press = self.spring(0.0, 0.3), self.spring(0.0, 0.14)
        self.active = False                             # the sheet is open
        self.held = False
        self.ring = False
        self.setFixedSize(BUTTON + 8, BUTTON + 8)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_active(self, active: bool) -> None:
        self.active = active
        self.update()

    def enterEvent(self, event) -> None:
        self.aim(self.hover, 1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.aim(self.hover, 0.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.held = True
            self.aim(self.press, 1.0)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.held:
            self.held = False
            self.aim(self.press, 0.0)
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        self.ring = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason, Qt.ShortcutFocusReason)
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.ring = False
        self.update()
        super().focusOutEvent(event)

    def paintEvent(self, _event) -> None:
        t = style.THEME
        lit = max(self.hover.value, 1.0 if self.active or self.ring else 0.0)
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        centre = QPointF(self.width() / 2.0, self.height() / 2.0)
        scale = 1.0 - 0.08 * self.press.value
        painter.translate(centre)
        painter.scale(scale, scale)
        painter.translate(-centre)
        painter.setPen(QPen(mix(palette.PILL, t.accent, lit if self.active or self.ring else 0.0), 1.6))
        painter.setBrush(mix(t.surface, palette.HOVER, lit))
        painter.drawEllipse(centre, BUTTON / 2.0, BUTTON / 2.0)
        painter.setFont(face(11.0, QFont.DemiBold))
        painter.setPen(mix(t.muted, t.accent if self.active else t.heading, lit))
        painter.drawText(QRectF(centre.x() - BUTTON / 2, centre.y() - BUTTON / 2, BUTTON, BUTTON), Qt.AlignCenter, "i")

class AboutSheet(Motion):
    """The author and the main literature, on a sheet that comes from the right edge over the cover (and goes back
    there): the cover behind is dimmed, not hidden. It covers the cover's whole area; a click outside the sheet, Esc or
    its close button put it away."""
    closed = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.reveal = self.spring(0.0, 0.42)
        self.setFocusPolicy(Qt.StrongFocus)
        self.panel = QFrame(self, objectName="AboutPanel")
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(30, 22, 30, 24)
        layout.setSpacing(0)
        head = QHBoxLayout()
        self.title = QLabel(objectName="AboutKicker")
        self.title.setFont(face(9.5, QFont.DemiBold, 106.0))
        self.close_button = QToolButton(objectName="AboutClose", autoRaise=True)
        self.close_button.setFont(face(15.0))
        self.close_button.setCursor(Qt.PointingHandCursor)
        self.close_button.clicked.connect(self.dismiss_softly)
        head.addWidget(self.title, 1)
        head.addWidget(self.close_button)
        layout.addLayout(head)
        layout.addSpacing(30)

        self.author_label = self.text("AboutKicker", face(9.0, QFont.DemiBold, 106.0), layout)
        layout.addSpacing(8)
        self.author_name = self.text("AboutName", face(21.0, QFont.DemiBold, 99.0), layout)
        layout.addSpacing(4)
        self.author_role = self.text("AboutText", face(11.0), layout)
        layout.addSpacing(12)
        self.author_note = self.text("AboutMuted", face(10.0), layout)
        layout.addSpacing(14)
        self.link = QPushButton("", objectName="AboutLink")
        self.link.setFont(face(10.5, QFont.DemiBold))
        self.link.setCursor(Qt.PointingHandCursor)
        self.link.setFlat(True)
        self.link.clicked.connect(self.open_profile)
        layout.addWidget(self.link, 0, Qt.AlignLeft)
        layout.addSpacing(26)
        rule = QFrame(objectName="AboutRule")
        rule.setFixedHeight(1)
        layout.addWidget(rule)
        layout.addSpacing(26)

        self.literature_label = self.text("AboutKicker", face(9.0, QFont.DemiBold, 106.0), layout)
        layout.addSpacing(8)
        self.book_title = self.text("AboutBook", face(15.0, QFont.DemiBold, 99.0, italic=True), layout)
        layout.addSpacing(6)
        self.book_authors = self.text("AboutText", face(11.0), layout)
        self.book_edition = self.text("AboutMuted", face(10.0), layout)
        layout.addSpacing(12)
        self.book_note = self.text("AboutMuted", face(10.0), layout)
        layout.addSpacing(10)
        self.book_cited = self.text("AboutMuted", face(10.0), layout)      # the results the pages take from it
        layout.addStretch(1)
        self.version = self.text("AboutFaint", face(9.0), layout)
        self.hide()

    def text(self, name: str, font: QFont, layout: QVBoxLayout) -> QLabel:
        label = QLabel(objectName=name, wordWrap=True)
        label.setFont(font)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(label)
        return label

    # ------------------------------------------------------------------ words
    def retranslate(self) -> None:
        self.title.setText(get_text("cover.about_title"))
        self.close_button.setText(get_text("cover.about_close_mark"))
        self.close_button.setToolTip(get_text("cover.about_close"))
        self.close_button.setAccessibleName(get_text("cover.about_close"))
        self.author_label.setText(get_text("cover.author_label"))
        self.author_name.setText(get_text("cover.author_name"))
        self.author_role.setText(get_text("cover.author_role"))
        self.author_note.setText(get_text("cover.author_note"))
        self.link.setText(get_text("cover.author_link"))
        self.literature_label.setText(get_text("cover.literature_label"))
        self.book_title.setText(get_text("cover.book_title"))
        self.book_authors.setText(get_text("cover.book_authors"))
        self.book_edition.setText(get_text("cover.book_edition"))
        self.book_note.setText(get_text("cover.book_note"))
        self.book_cited.setText(get_text("cover.book_cited"))
        self.version.setText(get_text("cover.version", version=__version__))

    def open_profile(self) -> None:
        QDesktopServices.openUrl(QUrl(get_text("cover.author_url")))

    # ----------------------------------------------------------------- motion
    @property
    def is_open(self) -> bool:
        return self.isVisible() and self.reveal.target > 0.5

    def place(self) -> None:
        """The sheet at the right edge, as far in as `reveal` says."""
        width = min(PANEL_WIDTH, max(self.width() - 24, 220))
        self.panel.setGeometry(round(self.width() - width * self.reveal.value), 0, width, self.height())

    def moved(self) -> None:
        self.place()
        if self.reveal.target == 0.0 and self.reveal.value < 0.002 and self.isVisible():
            self.hide()
            self.closed.emit()
        self.update()

    def present(self) -> None:
        self.setGeometry(self.parentWidget().rect())
        self.place()
        self.show()
        self.raise_()
        self.aim(self.reveal, 1.0)
        self.close_button.setFocus(Qt.OtherFocusReason)

    def dismiss_softly(self) -> None:
        """Back to the edge it came from, from wherever it is (it can be grabbed again before it arrives)."""
        self.aim(self.reveal, 0.0)

    def dismiss(self) -> None:
        """At once: the cover is being left."""
        self.timer.stop()
        self.reveal.snap(0.0)
        if self.isVisible():
            self.hide()
            self.closed.emit()

    # ------------------------------------------------------------------ input
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.place()

    def mousePressEvent(self, event) -> None:
        if not self.panel.geometry().contains(event.position().toPoint()):
            self.dismiss_softly()                                   # on the press, like everything else
        event.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.dismiss_softly()
        elif event.key() not in (Qt.Key_Tab, Qt.Key_Backtab):
            event.accept()                                          # the cover's keys are not for the cover behind

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(8, 10, 12, round(165 * min(max(self.reveal.value, 0.0), 1.0))))

# ------------------------------------------------------------------------------
# The cover
# ------------------------------------------------------------------------------
def sheet(t: style.Theme) -> str:
    return f"""
QScrollArea#Cover, QWidget#CoverBody {{ background: {t.surface}; border: none; }}
QLabel#CoverPurpose {{ color: {t.accent}; }}
QLabel#CoverTitle {{ color: {t.heading}; }}
QLabel#CoverLead {{ color: {t.muted}; }}
QFrame#AboutPanel {{ background: {palette.CARD}; border: none; border-left: 1px solid {palette.PILL}; }}
QFrame#AboutPanel QLabel {{ background: transparent; border: none; }}
QLabel#AboutKicker {{ color: {t.muted}; }}
QLabel#AboutName, QLabel#AboutBook {{ color: {t.heading}; }}
QLabel#AboutText {{ color: {t.prose}; }}
QLabel#AboutMuted {{ color: {t.muted}; }}
QLabel#AboutFaint {{ color: {palette.GREY}; }}
QFrame#AboutRule {{ background: {palette.PILL}; border: none; }}
QPushButton#AboutLink {{ color: {t.accent}; background: transparent; border: none; padding: 4px 0px; text-align: left; }}
QPushButton#AboutLink:hover {{ color: {t.heading}; background: transparent; }}
QToolButton#AboutClose {{ color: {t.muted}; background: transparent; border: none; padding: 0px 6px; }}
QToolButton#AboutClose:hover {{ color: {t.heading}; background: transparent; }}
"""

class CoverView(QScrollArea):
    """The title, one sentence and the journey of six chapters; `chapter_requested` carries the chapter chosen."""
    chapter_requested = Signal(int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Cover")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet(sheet(style.THEME))
        self.body = QWidget(objectName="CoverBody")
        outer = QHBoxLayout(self.body)
        outer.setContentsMargins(36, 44, 36, 20)                    # the top margin holds the discreet button
        self.column = QWidget(objectName="CoverBody")
        self.column.setMaximumWidth(COLUMN)
        outer.addStretch(0)                                         # the column takes the whole width up to its largest, then stays centred
        outer.addWidget(self.column, 1)
        outer.addStretch(0)

        self.purpose = QLabel(objectName="CoverPurpose", wordWrap=True)      # what the project is, above its name
        self.purpose.setFont(face(10.5, QFont.DemiBold, 106.0))
        self.title = QLabel(objectName="CoverTitle", wordWrap=True)
        self.lead = QLabel(objectName="CoverLead", wordWrap=True)
        self.lede = QWidget(objectName="CoverBody")                 # the title and the sentence of the project
        lede_layout = QVBoxLayout(self.lede)
        lede_layout.setContentsMargins(EDGE, 0, EDGE, 0)
        lede_layout.setSpacing(10)
        lede_layout.addStretch(2)                                   # a little above the middle of the journey
        lede_layout.addWidget(self.purpose)
        lede_layout.addWidget(self.title)
        lede_layout.addWidget(self.lead)
        lede_layout.addStretch(3)
        self.path = QWidget(objectName="CoverBody")                 # the journey: one card after another on the thread
        self.path_layout = QVBoxLayout(self.path)
        self.path_layout.setContentsMargins(0, 0, 0, 0)
        self.path_layout.setSpacing(0)
        self.path_layout.addStretch(1)                              # in a tall window the journey stays centred
        self.stage =QBoxLayout(QBoxLayout.LeftToRight, self.column)
        self.stage.setContentsMargins(0, 0, 0, 0)
        self.stage.setSpacing(STAGE_GAP)
        self.stage.addWidget(self.lede, 0)
        self.stage.addWidget(self.path, 1)

        self.tiles = [ChapterTile(chapter) for chapter in CHAPTERS]
        for index, tile in enumerate(self.tiles):
            tile.set_place(index == 0, index == len(self.tiles) - 1)
            tile.clicked.connect(self.chapter_requested.emit)
            self.path_layout.addWidget(tile)
        self.path_layout.addStretch(1)
        self.wide = True
        self.last = 0                                               # the tile the arrow keys start from
        self.entered = False
        self.setWidget(self.body)

        self.about = AboutSheet(self)                               # over the cover's whole area, raised when it opens
        self.about_button = AboutButton(self)
        self.about_button.clicked.connect(self.toggle_about)
        self.about.closed.connect(self.about_closed)
        self.retranslate()

    def retranslate(self) -> None:
        """The words of the cover in the language chosen: the map is read from the chapters' own pages."""
        self.purpose.setText(get_text("cover.purpose"))
        self.title.setText(get_text("cover.title"))
        self.lead.setText(get_text("cover.lead"))
        for tile in self.tiles:
            n = tile.chapter
            design = CHAPTER_DESIGNS.get(n)                         # a chapter with no registered pages: its title alone
            pages = design.fundamentals if design is not None else ()
            topics = tuple(page_text(f"page.{n}.{page.name}.title", page.title) for page in pages)
            tile.set_texts(f"{int(CHAPTERS[n].label):02d}", chapter_title(CHAPTERS[n]), get_text(f"cover.role.{n}", ""), topics,
                           chapter_heading(n))
        self.about_button.setToolTip(get_text("cover.about_tip"))
        self.about_button.setAccessibleName(get_text("cover.about"))
        self.about.retranslate()
        self.arrange()

    # ----------------------------------------------------------------- layout
    def arrange(self) -> None:
        """The title beside the journey in a wide window, above it in a narrow one; the cards share the height the
        first screen leaves, or keep a comfortable one when the page scrolls."""
        margins = self.body.layout().contentsMargins()
        available = self.viewport().width() - margins.left() - margins.right()
        self.wide = available >= WIDE
        self.stage.setDirection(QBoxLayout.LeftToRight if self.wide else QBoxLayout.TopToBottom)
        self.column.setMaximumWidth(COLUMN if self.wide else PATH_WIDTH)
        width = min(available, self.column.maximumWidth())
        if self.wide:
            lede = min(max(LEDE_SHARE * width, LEDE_LEAST), LEDE_MOST)
            self.lede.setFixedWidth(round(lede))
            path = min(width - lede - STAGE_GAP, PATH_WIDTH)
            self.title.setFont(face(40.0, QFont.Bold, 98.0))
            self.lead.setFont(face(12.5))
        else:
            self.lede.setMinimumWidth(0)
            self.lede.setMaximumWidth(16777215)
            path = width
            self.title.setFont(face(30.0, QFont.Bold, 98.0))
            self.lead.setFont(face(12.0))
        self.path.setMaximumWidth(round(min(path, PATH_WIDTH)))
        needs = [tile.text_needs(ChapterTile.text_width(path)) for tile in self.tiles]
        largest = tuple(max(need[i] for need in needs) for i in range(3))
        for tile, own in zip(self.tiles, needs, strict=True):
            tile.set_text_heights(largest, own)
        least = round(2 * EDGE + 2 * PAD_Y + self.tiles[0].text_block())
        if self.wide:
            room = self.viewport().height() - margins.top() - margins.bottom()
            height = min(max(room / len(self.tiles), least), ROW_MOST)
        else:
            height = max(least, ROW_NARROW)
        for tile in self.tiles:
            tile.setFixedHeight(round(height))
        self.place_overlays()

    def place_overlays(self) -> None:
        self.about.setGeometry(self.rect())
        self.about_button.move(self.viewport().width() - self.about_button.width() - 14, 8)
        self.about_button.raise_()
        if self.about.isVisible():
            self.about.raise_()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.arrange()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.arrange()                                              # the fonts of the header are known by now
        if not self.entered:
            self.entered = True
            self.enter()

    def hideEvent(self, event) -> None:
        self.about.dismiss()                                        # the cover is left: the sheet does not wait
        super().hideEvent(event)

    # ----------------------------------------------------------------- motion
    def enter(self) -> None:
        """The first time the cover is seen its cards arrive one after the other, in the order of the journey."""
        if not style.motion_allowed():
            return
        for index, tile in enumerate(self.tiles):
            tile.appear.snap(0.0)
            QTimer.singleShot(STAGGER_MS * index, lambda t=tile: t.aim(t.appear, 1.0))

    def arrive(self, chapter: int | None = None) -> None:
        """Back from a chapter: every tile at rest, and the arrow keys start from the chapter that was open."""
        for tile in self.tiles:
            tile.rest()
        if chapter is not None:
            self.last = [tile.chapter for tile in self.tiles].index(chapter)
        self.setFocus(Qt.OtherFocusReason)

    # ------------------------------------------------------------- the sheet
    def toggle_about(self) -> None:
        if self.about.is_open:
            self.about.dismiss_softly()
        else:
            self.about_button.set_active(True)
            self.about.present()

    def about_closed(self) -> None:
        self.about_button.set_active(False)
        if self.isVisible():
            self.about_button.setFocus(Qt.OtherFocusReason)         # where it came from

    # ------------------------------------------------------------------ input
    def keyPressEvent(self, event) -> None:
        key = event.key()
        moves = {Qt.Key_Left: -1, Qt.Key_Up: -1, Qt.Key_Right: 1, Qt.Key_Down: 1}      # the journey has one direction
        if Qt.Key_1 <= key < Qt.Key_1 + len(self.tiles):
            self.tiles[key - Qt.Key_1].open()
        elif key in moves:
            holder = self.focusWidget()                             # the tile the keys are on, in an inactive window too
            focused = next((index for index, tile in enumerate(self.tiles) if tile is holder), None)
            target = self.last if focused is None else focused + moves[key]
            if 0 <= target < len(self.tiles):
                self.last = target
                self.tiles[target].setFocus(Qt.TabFocusReason)
                self.ensureWidgetVisible(self.tiles[target])
        else:
            super().keyPressEvent(event)
