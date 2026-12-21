# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: lab.py
# ==============================================================================
"""
The laboratory of a chapter, without Qt: the dominant interactive experiment of a chapter's Overview, or a laboratory
that opens in a window of its own (gui/lab_code.APART). The window shows every Lab with one widget
(gui/lab_views.LabView):

    controls (few)   lead sentence         [Fit to the curve]  [Restore]
    figure (mouse, drag, keyboard)                                  [alert]
    results strip: metric | metric | metric        note
    table (optional): the numbers behind the figure, the row under the mouse highlighted (or beside the figure)

A lab may instead put its commands under the figure, beside the strip (commands_below), keep a few secondary commands
beside the controls (Action.top), and play frames: a command with motion "step" plays the frames of one step, one with
motion "run" plays them to the end and reads Pause while it plays (advance gives the next frame, at_rest says when a
step is complete; frame_time, how long a frame stays). Frames show stages of a computed construction, never values
nobody computed. A command may name what it will do next (naming).

A Lab declares its controls (explorers.base.Control: shortcut values with a small slider, buttons, a check box; shown
only for the settings where they apply), computes a state for the settings, draws it, finds what is under the
mouse, and says what to read: compact metrics, a short note tied to the mode, a caption that defines the measures, an
alert when part of the result is outside the window, and a notice when the scale follows the curve. Settings are a plain dict, so the window can keep them while
the reader visits other pages (state preservation) and give them back.

Two things about room on the figure. The view writes its own alert on the figure's top-right corner: a lab whose figure
has a panel at the right says its alert and its notice on the plot instead. A legend at the top needs a top margin of
32 px (44 px with a titled panel at the right). And a new hook must not take the name of a helper some lab already has
(RootsLab.label existed: the hook is naming).

A phone's figure (web/bridge.py: as wide as the screen, 320 to 430 CSS pixels, its height the lab's height_for) has a
plan of its own, behind phone(figure) (narrower than PHONE layout pixels): legends above the plot, labels moved off the
curves, a taller figure. The desktop window keeps its own plans: at its least width (measured on the window)
it draws roots 509 pixels wide, least squares 547, the ODEs 473, the two laboratories apart 643 and 855, and chapter 1
413 (its phone's plan starts at 400, linear_systems.PHONE_WIDTH); interpolation and integration only it can squeeze
below PHONE (down to 356 and 326 pixels, in a window narrower than about 560 pixels), and there it draws the phone's
plan.
"""
from dataclasses import dataclass
from typing import Any

import matplotlib
import numpy as np
from matplotlib.font_manager import FontProperties

from numerical_fundamentals.explorers.base import Control, style_axes
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BACKGROUND

LINK = "why"                               # the key of the command that opens the code panel (page_link)

@dataclass(frozen=True)
class Metric:
    """One item of the results strip: a small title over a value (rich text). kind: plain, accent, error, ok, warning.
    color: a dot before the title, the colour of the curve or panel the value belongs to; detail: a second, smaller
    line under the value (rich text; detail_kind as kind)."""
    title: str
    value: str
    kind: str = "plain"
    tip: str = ""
    color: str = ""
    detail: str = ""
    detail_kind: str = "plain"

@dataclass(frozen=True)
class Table:
    """A small table under the results strip: column headings, rows of formatted numbers, an optional total row, and
    the row to highlight (the item under the mouse). Texts may hold rich text (subscripts)."""
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    total: tuple[str, ...] = ()
    chosen: int | None = None

@dataclass(frozen=True)
class Action:
    """A command above the figure: it changes the settings, never the data. toggle: an on/off command whose state is
    settings[key] (Fit to the curve: on, the window follows the curve; off, the lab's stable scale)."""
    key: str
    label: str
    tip: str = ""
    toggle: bool = False
    motion: str = ""                       # "step": plays one step's frames; "run": plays every frame to the end
    playing_label: str = ""                # a "run" command's label while the frames play (Pause)
    top: bool = False                      # a secondary command beside the controls when the commands are below
    primary: bool = False                  # the lab's main command: large, filled with the accent, first under the figure
    quiet: bool = False                    # a discreet command (grey text, like Restore): what is pressed once to land somewhere
    opens: bool = False                    # a command that opens something (Lab.link), drawn as a link and named by Lab.naming

def page_link() -> Action:
    """The command that opens the code panel: the window shows the active real-Python reading beside the same
    experiment, which keeps its state."""
    return Action(LINK, get_text("lab.link"), get_text("lab.link_tip"), top=True, opens=True)

class Lab:
    """The base of every laboratory; subclasses set the fields and override the methods they need."""
    controls: tuple[Control, ...] = ()
    actions: tuple[Action, ...] = ()
    height: int = 380                      # pixels: the least height of the figure
    tools_row: bool = False                # the plot commands and Restore on a row of their own (wide controls)
    metrics_inside: bool = False          # computed readouts are drawn inside the figure instead of duplicated below
    table_beside: bool = False             # the table to the right of the figure (a short history), not under the strip
    commands_below: bool = False           # the commands under the figure, beside the strip (Action.top ones stay above)
    restore: bool = True                   # the Restore command (a lab may offer its own, e.g. Restart)
    stretch: bool = True                   # the figure takes the height the page gives it; False: it keeps height_for(width)
    frame_ms: int = 600                    # milliseconds between two frames of a motion
    data: dict = {}                        # settings that are not controls (dragged values, the scale, ...)
    tip: str = ""                          # what the figure answers to (a click on a curve): its tooltip; "": the usual one

    def height_for(self, width: int) -> int:
        """The least height of the figure, in pixels, for a figure `width` pixels wide (panels stacked when narrow)."""
        return self.height

    def settings(self) -> dict:
        """The initial state: every control at its initial value, and the initial data."""
        return {c.key: c.values[c.initial] for c in self.controls} | {k: v for k, v in self.data.items()}

    def adjust(self, settings: dict, key: str, old: Any) -> dict:
        """The settings after the control `key` changed from `old` (a lab may keep track of what was shown before)."""
        return settings

    def shown(self, control: Control, settings: dict) -> bool:
        return control.visible is None or control.visible(settings)

    def state(self, settings: dict) -> Any:
        raise NotImplementedError

    def draw(self, figure, state, hovered: Any) -> None:
        raise NotImplementedError

    def hit(self, figure, state, event) -> Any:
        """What the mouse is over (an index, a piece), or None."""
        return None

    def grab(self, figure, state, event) -> Any:
        """What a mouse press takes hold of (a point or a handle to drag), or None."""
        return None

    def grabbable(self, hovered) -> bool:
        """Whether what is under the mouse can be dragged (the pointer then becomes a hand)."""
        return False

    def clickable(self, hovered) -> bool:
        """Whether what is under the mouse answers a click (the pointer then becomes a pointing hand)."""
        return False

    def drag(self, figure, state, handle, event, settings: dict) -> dict | None:
        """The settings after moving what was grabbed to the mouse, or None to keep them."""
        return None

    def press(self, key: str, state, settings: dict) -> dict | None:
        """The settings after a key ("left", "right", "up", "down") pressed on the figure, or None."""
        return None

    def act(self, key: str, state, settings: dict) -> dict:
        """The settings after the command `key`; a toggle flips settings[key]."""
        if any(action.key == key and action.toggle for action in self.actions):
            return settings | {key: not settings[key]}
        return settings

    def enabled(self, key: str, state) -> bool:
        return True

    def offered(self, key: str, settings: dict) -> bool:
        """Whether the command `key` is shown for these settings."""
        return True

    def limit(self, key: str, settings: dict) -> int | None:
        """The largest index the slider `key` may take for these settings (its values past it are not offered), or None."""
        return None

    def rewind(self, key: str, state, settings: dict) -> dict:
        """The settings a "run" command starts from (the run already at its end begins again)."""
        return settings

    def naming(self, key: str, state) -> str:
        """The text of the command `key` for this state, or "" for its own label (a command that names the next step)."""
        return ""

    def frame_time(self, settings: dict) -> int:
        """Milliseconds the frame of these settings stays on screen (a short move, or a stage to be read)."""
        return self.frame_ms

    def link(self, key: str, state) -> str:
        """What the command `key` opens: a request of gui/lab_code.APART (a laboratory in a window of its own) or any
        other word for the code panel; "" for a command that changes the settings (a command with `opens` set and no
        word of its own opens the code panel)."""
        return ""

    def advance(self, state, settings: dict) -> dict | None:
        """The settings one frame later, or None when there is nothing more to show."""
        return None

    def at_rest(self, settings: dict) -> bool:
        """True between steps: every frame of the last step shown."""
        return True

    def lead(self, state) -> str:
        """One short sentence beside the controls: what the chosen method does."""
        return ""

    def metrics_in_figure(self, state) -> bool:
        """Whether the figure already displays its computed readouts; omit the duplicate strip."""
        return self.metrics_inside

    def metrics(self, state) -> list[Metric]:
        return []

    def note(self, state) -> str:
        return ""

    def caption(self, state) -> str:
        return ""

    def alert(self, state) -> str:
        return ""

    def notice(self, state) -> str:
        """A neutral remark on the figure's corner when there is no alert (the scale follows the curve, for example)."""
        return ""

    def table(self, state, hovered) -> Table | None:
        """The numbers behind the figure, row by row (the item under the mouse highlighted), or None."""
        return None

# ------------------------------------------------------------------------------
# Drawing helpers shared by the labs
# ------------------------------------------------------------------------------
def lab_axes(figure, boxes, background: str = BACKGROUND) -> list:
    """Clear the figure and add one styled axes per box (left, bottom, width, height in figure fractions)."""
    figure.clear()
    figure.set_facecolor(background)
    axes = []
    for box in boxes:
        ax = figure.add_axes(box)
        style_axes(ax)
        ax.set_facecolor(background)
        axes.append(ax)
    return axes

LAYOUT_DPI = 100                           # the labs' layout pixels: a screen's at 100 % scaling

def size(figure) -> tuple[float, float]:
    """The figure's width and height in layout pixels, the unit of every margin and width the labs lay out with. On a
    denser screen (125 %, 200 %) the canvas raises the figure's dpi and the fonts grow with it; measured at LAYOUT_DPI,
    the margins grow with them, so tick labels, titles and legends keep their room at any scaling."""
    return figure.get_figwidth() * LAYOUT_DPI, figure.get_figheight() * LAYOUT_DPI

def matplotlib_defaults() -> None:
    """matplotlib's own settings (DejaVu Sans, its sizes, its hinting), whatever matplotlibrc the machine keeps: every
    margin, wrap and phone's plan of the labs is measured in them, and another face or size makes texts meet or leave
    the figure. The window and the web's bridge call it when they are built; this module changes nothing on import,
    since other code imports the package's cores."""
    matplotlib.rcdefaults()

PHONE = 440                                # layout pixels: a narrower figure is a phone's (the docstring above)

def phone(figure, below: float = PHONE) -> bool:
    """Whether the figure is a phone's: narrower than `below` layout pixels (size)."""
    return size(figure)[0] < below

def width_of(figure, text: str, fontsize: float, weight: str = "normal") -> float:
    """The width of one line of plain text in layout pixels, measured in the figure's font at `fontsize` points."""
    font = FontProperties(size=fontsize, weight=weight)
    width = figure.canvas.get_renderer().get_text_width_height_descent(text, font, ismath=False)[0]
    return width * LAYOUT_DPI / figure.dpi

def wrap(figure, text: str, fontsize: float, pixels: float, weight: str = "normal") -> str:
    """The text broken at its spaces into lines at most `pixels` layout pixels wide (width_of; a word longer than the
    line keeps a line of its own)."""
    lines: list[str] = []
    for word in text.split(" "):
        if lines and width_of(figure, lines[-1] + " " + word, fontsize, weight) <= pixels:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return "\n".join(lines)

def box(figure, top: float = 16, bottom: float = 30, left: float = 56, right: float = 14, gap: float = 0, share: float = 1.0,
        lower: bool = False) -> tuple[float, float, float, float]:
    """An axes box in figure fractions from margins in layout pixels (size), so that a legend above the axes and the
    tick labels keep their room at any height. With gap and share < 1: the upper (or, lower=True, the lower) of two
    stacked boxes, the upper one taking `share` of the height left."""
    width, height = size(figure)
    usable = max(height - top - bottom - gap, 40.0)
    upper = usable * share
    x, w = left / width, max(width - left - right, 40.0) / width
    if lower:
        return (x, bottom / height, w, (usable - upper) / height)
    return (x, (bottom + gap + usable - upper) / height, w, upper / height)

LEGEND_SIZE = 11                           # points: the legend reads as well as the controls
LEGEND_INK = "#C3CBD3"

def legend(ax, location: str = "upper left", columns: int = 1) -> None:
    """The legend of the curves on the plot, quiet: no frame, grey text, the line styles beside the names."""
    handles, labels = ax.get_legend_handles_labels()
    if not handles:
        return
    ax.legend(handles, labels, loc=location, ncol=columns, frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK,
              handlelength=2.6, borderaxespad=0.3, columnspacing=1.4)

def segment(ax, x: float, y: float, slope: float, pixels: float, both: bool = True) -> tuple[tuple[float, float], ...]:
    """
    The ends, in data coordinates, of a segment through (x, y) along the slope dy/dx = slope, `pixels` long on the
    screen. The segment follows the slope in data coordinates, so its angle on screen is the true one at any aspect
    ratio; only its length is set in pixels. both: centred on the point, or starting at it towards +x.
    """
    span = ax.get_xlim()[1] - ax.get_xlim()[0]
    dx = 1e-3 * span
    (px, py), (qx, qy) = ax.transData.transform([(x, y), (x + dx, y + slope * dx)])
    length = np.hypot(qx - px, qy - py)
    if length == 0 or not np.isfinite(length):
        return ((x, y), (x, y))
    scale = pixels / length * dx
    if both:
        return ((x - scale / 2, y - slope * scale / 2), (x + scale / 2, y + slope * scale / 2))
    return ((x, y), (x + scale, y + slope * scale))

def outside(xs, ys, low: float, high: float) -> list[tuple[float, float]]:
    """The points (x, y) where a sampled curve reaches farthest outside [low, high], one per run of samples outside."""
    marks, run = [], []
    for x, y in zip(xs, ys):
        if y > high or y < low:
            run.append((x, y))
            continue
        if run:
            marks.append(max(run, key=lambda point: abs(point[1] - (high if point[1] > high else low))))
            run = []
    if run:
        marks.append(max(run, key=lambda point: abs(point[1] - (high if point[1] > high else low))))
    return marks

def mark_clipping(ax, marks, low: float, high: float, color: str) -> None:
    """A small triangle on the edge of the window where the curve leaves it: up at the top, down at the bottom."""
    for x, y in marks:
        above = y > high
        edge = high if above else low
        ax.scatter([x], [edge], marker="^" if above else "v", s=70, color=color, zorder=9, clip_on=False, linewidths=0)

def fitted(values, share: float = 0.08) -> tuple[float, float]:
    """A window that holds every finite value, with a margin."""
    finite = [v for v in values if np.isfinite(v)]
    low, high = (min(finite), max(finite)) if finite else (-1.0, 1.0)
    span = high - low or abs(high) or 1.0
    return low - share * span, high + share * span
