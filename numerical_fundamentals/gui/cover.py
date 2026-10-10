# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: cover.py
# ==============================================================================
"""
The cover: the page the window opens on, and the map of the project. A title, one sentence, and one tile per chapter in
the order of the journey (linear systems -> roots -> least squares -> interpolation -> integration -> ODEs). A tile
shows the chapter's method at work in one picture (numerical_fundamentals/cover.py: computed by the cores), its
number, its title and the fundamentals inside it (the titles of its pages, so the map never differs from the
chapters); a click, Enter on a focused tile, or the keys 1 to 6 open the chapter.

The tiles answer the hand: lit under the pointer, pressed on the press (not on the release), released without opening
when the pointer leaves before the button does. Every change is a critically damped spring from the value on screen,
so a new intention redirects a motion at any instant; with animations turned off in Windows the tiles change at
once. Only the look of a tile is animated, never a computed curve.
"""
import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from numerical_fundamentals import cover, palette
from numerical_fundamentals.cases import CHAPTERS
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.localize import chapter_heading, chapter_title, page_text
from numerical_fundamentals.i18n import get_text

COLUMN = 1240                   # pixels: the widest the map gets
GAP = 6                         # between tiles (each keeps EDGE of its own around its card)
EDGE = 5                        # around a tile's card: room for the lift under the pointer and for the focus ring
PAD = 22                        # inside a card, at its sides
RADIUS = 20
TILE_WIDTH = 340                # the least width of a tile: narrower, the map takes fewer columns
PICTURE_SHARE, PICTURE_MOST = 0.26, 210     # a picture's least height, of its tile's width, and its largest: the tiles share the first screen
LIFT, SINK = 0.012, 0.028       # the scale of a card under the pointer, and while it is pressed
RISE = 14                       # pixels a tile rises while it appears
STAGGER_MS = 45                 # between the arrivals of two tiles, when the window opens
FRAME_MS = 8
FONTS = ("Segoe UI Variable Display", style.HEADING_FONT)       # the display cut where Windows has it
SEPARATOR = "  ·  "             # between two fundamentals on a line
STROKE = 150.0                  # pixels: a picture taller than this is drawn with wider strokes, in proportion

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

def face(points: float, weight: QFont.Weight = QFont.Normal, tracking: float = 100.0) -> QFont:
    font = QFont()
    font.setFamilies(list(FONTS))
    font.setPointSizeF(points)
    font.setWeight(weight)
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

class ChapterTile(QWidget):
    """One chapter on the cover: its picture, its number, its title and its fundamentals; it opens the chapter."""
    clicked = Signal(int)

    def __init__(self, chapter: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.chapter = chapter
        self.picture = cover.picture(chapter)
        self.label, self.title = "", ""
        self.topics: tuple[str, ...] = ()               # its fundamentals, in the order of its pages
        self.title_height, self.topics_height = 0.0, 0.0
        self.hover, self.press, self.appear = Spring(response=0.35), Spring(response=0.16), Spring(1.0, response=0.45)
        self.held = False                               # the button went down on this tile and is still down
        self.ring = False                               # the focus came by the keyboard: shown
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=FRAME_MS)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumWidth(240)

    # ------------------------------------------------------------------ texts
    def set_texts(self, label: str, title: str, topics: tuple[str, ...], name: str) -> None:
        self.label, self.title, self.topics = label, title, topics
        self.setAccessibleName(name)
        self.setAccessibleDescription(", ".join(topics))
        self.update()

    @staticmethod
    def fonts() -> tuple[QFont, QFont, QFont]:
        """The number, the title and the fundamentals of a tile."""
        return face(9.5, QFont.DemiBold, 106.0), face(15.0, QFont.DemiBold, 99.0), face(9.5)

    def topic_lines(self, width: float) -> list[str]:
        """The fundamentals on as few lines as `width` allows: a line breaks between two of them, never inside one."""
        metrics = QFontMetricsF(self.fonts()[2])
        lines: list[str] = []
        for topic in self.topics:
            if lines and metrics.horizontalAdvance(lines[-1] + SEPARATOR + topic) <= width:
                lines[-1] += SEPARATOR + topic
            else:
                lines.append(topic)
        return lines

    def text_needs(self, width: float) -> tuple[float, float]:
        """The heights its title and its fundamentals take in a column `width` wide (they wrap)."""
        _number, title, topics = self.fonts()
        wrapped = QFontMetricsF(title).boundingRect(QRectF(0, 0, width, 10000), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.title)
        return wrapped.height(), len(self.topic_lines(width)) * QFontMetricsF(topics).lineSpacing()

    def set_text_heights(self, title: float, topics: float) -> None:
        """The same for every tile of the map, so that the pictures and the titles stay aligned along a row."""
        self.title_height, self.topics_height = title, topics
        self.update()

    def text_block(self) -> float:
        """The height under the picture: the number, the title and the fundamentals, with their spacing."""
        return 12 + QFontMetricsF(self.fonts()[0]).height() + 3 + self.title_height + 5 + self.topics_height + 18

    def sizeHint(self) -> QSize:
        return QSize(380, round(2 * EDGE + 16 + PICTURE_MOST + self.text_block()))

    # ----------------------------------------------------------------- motion
    def aim(self, spring: Spring, target: float) -> None:
        """Send a spring to another target from where it is; at once when the reader turned animations off."""
        if not style.motion_allowed() or not self.isVisible():
            spring.snap(target)
            self.update()
            return
        spring.target = target
        if not self.timer.isActive():
            self.clock.restart()
            self.timer.start()

    def tick(self) -> None:
        dt = min(self.clock.restart() / 1000.0, 0.05)
        springs = (self.hover, self.press, self.appear)
        for spring in springs:
            spring.advance(dt)
        if all(spring.settled() for spring in springs):
            for spring in springs:
                spring.snap()
            self.timer.stop()
        self.update()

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
        centre = QRectF(self.rect()).center()
        scale = 1.0 + LIFT * hover - SINK * press
        painter.translate(centre.x(), centre.y() + RISE * (1.0 - appear))
        painter.scale(scale, scale)
        painter.translate(-centre.x(), -centre.y())

        card = QRectF(self.rect()).adjusted(EDGE, EDGE, -EDGE, -EDGE)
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

        number_font, title_font, topics_font = self.fonts()
        left, width = card.left() + PAD, card.width() - 2 * PAD
        number_height = QFontMetricsF(number_font).height()
        top = card.bottom() - self.text_block() + 12
        box = QRectF(left, card.top() + 16, width, top - 12 - card.top() - 16)
        painter.setOpacity(appear * (0.86 + 0.14 * lit))
        paint_picture(painter, self.picture, box, ground, lit)

        painter.setOpacity(appear)
        painter.setFont(number_font)
        painter.setPen(QColor(t.accent))
        row = QRectF(left, top, width, number_height)
        painter.drawText(row, Qt.AlignLeft | Qt.AlignVCenter, self.label)
        painter.setOpacity(appear * lit)                            # the way in shows itself as the hand arrives
        painter.setFont(face(12.0))
        painter.drawText(row.translated(-6.0 * (1.0 - lit), 0), Qt.AlignRight | Qt.AlignVCenter, "→")
        painter.setOpacity(appear)
        top += number_height + 3
        painter.setFont(title_font)
        painter.setPen(QColor(t.heading))
        painter.drawText(QRectF(left, top, width, self.title_height), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.title)
        top += self.title_height + 5
        painter.setFont(topics_font)
        painter.setPen(mix(t.muted, t.prose, 0.5 * lit))
        metrics = QFontMetricsF(topics_font)
        for index, text in enumerate(self.topic_lines(width)):
            row = QRectF(left, top + index * metrics.lineSpacing(), width, metrics.lineSpacing())
            painter.drawText(row, Qt.AlignLeft | Qt.AlignVCenter, metrics.elidedText(text, Qt.ElideRight, width))

def sheet(t: style.Theme) -> str:
    families = ", ".join(f'"{family}"' for family in FONTS)
    return f"""
QScrollArea#Cover, QWidget#CoverBody {{ background: {t.surface}; border: none; }}
QLabel#CoverTitle {{ color: {t.heading}; font-family: {families}; font-size: 34pt; font-weight: 700; }}
QLabel#CoverLead {{ color: {t.muted}; font-family: {families}; font-size: 13pt; }}
"""

class CoverView(QScrollArea):
    """The title, one sentence and the six tiles; `chapter_requested` carries the chapter chosen."""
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
        outer.setContentsMargins(36, 26, 36, 26)
        self.column = QWidget(objectName="CoverBody")
        self.column.setMaximumWidth(COLUMN)
        outer.addStretch(0)                                         # the column takes the whole width up to COLUMN, then stays centred
        outer.addWidget(self.column, 1)
        outer.addStretch(0)
        layout = QVBoxLayout(self.column)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.title = QLabel(objectName="CoverTitle")
        self.title.setFont(face(34.0, QFont.Bold, 98.0))
        self.lead = QLabel(objectName="CoverLead", wordWrap=True)
        header = QVBoxLayout()
        header.setContentsMargins(EDGE, 0, EDGE, 0)                 # aligned with the cards, not with the tiles' edges
        header.setSpacing(4)
        header.addWidget(self.title)
        header.addWidget(self.lead)
        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(GAP)
        layout.addStretch(2)                                        # in a tall window the map sits a little above the middle
        layout.addLayout(header)
        layout.addSpacing(18)
        layout.addLayout(self.grid)
        layout.addStretch(3)
        self.tiles = [ChapterTile(chapter) for chapter in CHAPTERS]
        for tile in self.tiles:
            tile.clicked.connect(self.chapter_requested.emit)
        self.columns = 0
        self.last = 0                                               # the tile the arrow keys start from
        self.entered = False
        self.setWidget(self.body)
        self.retranslate()

    def retranslate(self) -> None:
        """The words of the cover in the language chosen: the map is read from the chapters' own pages."""
        self.title.setText(get_text("cover.title"))
        self.lead.setText(get_text("cover.lead"))
        for tile in self.tiles:
            n = tile.chapter
            design = CHAPTER_DESIGNS.get(n)                         # a chapter with no registered pages: its title alone
            pages = design.fundamentals if design is not None else ()
            topics = tuple(page_text(f"page.{n}.{page.name}.title", page.title) for page in pages)
            tile.set_texts(f"{int(CHAPTERS[n].label):02d}", chapter_title(CHAPTERS[n]), topics, chapter_heading(n))
        self.arrange()

    # ----------------------------------------------------------------- layout
    def arrange(self) -> None:
        """Three tiles per row, two or one in a narrower window; the rows share the height the first screen leaves."""
        margins = self.body.layout().contentsMargins()
        width = min(self.viewport().width() - margins.left() - margins.right(), COLUMN)
        columns = next((c for c in (3, 2) if (width - (c - 1) * GAP) / c >= TILE_WIDTH), 1)
        if columns != self.columns:
            self.columns = columns
            for tile in self.tiles:
                self.grid.removeWidget(tile)
            for index, tile in enumerate(self.tiles):
                self.grid.addWidget(tile, index // columns, index % columns)
        tile_width = (width - (columns - 1) * GAP) / columns
        text_width = tile_width - 2 * (EDGE + PAD)
        needs = [tile.text_needs(text_width) for tile in self.tiles]
        for tile in self.tiles:
            tile.set_text_heights(max(title for title, _topics in needs), max(topics for _title, topics in needs))
        rows = math.ceil(len(self.tiles) / columns)
        header = self.title.sizeHint().height() + 4 + self.lead.heightForWidth(max(width - 2 * EDGE, 1)) + 18
        room = self.viewport().height() - margins.top() - margins.bottom() - header - (rows - 1) * GAP
        fixed = 2 * EDGE + 16 + self.tiles[0].text_block()          # a tile without its picture
        height = min(max(room / rows, fixed + PICTURE_SHARE * tile_width), fixed + PICTURE_MOST)
        for tile in self.tiles:
            tile.setFixedHeight(round(height))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.arrange()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.arrange()                                              # the fonts of the header are known by now
        if not self.entered:
            self.entered = True
            self.enter()

    # ----------------------------------------------------------------- motion
    def enter(self) -> None:
        """The first time the cover is seen its tiles arrive one after the other, in the order of the journey."""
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

    # ------------------------------------------------------------------ input
    def keyPressEvent(self, event) -> None:
        key = event.key()
        moves = {Qt.Key_Left: -1, Qt.Key_Right: 1, Qt.Key_Up: -self.columns, Qt.Key_Down: self.columns}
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
