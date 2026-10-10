# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: base.py
# ==============================================================================
"""
What every interactive view is made of, without Qt. An Exploration declares its
controls (sliders or a few buttons, each with the book's choice), computes a
state for the values chosen, draws it, finds the piece under the mouse and says
what to read: large numbers (the exact value, the method's value, the error),
the law of the method in one sentence, and the piece under the mouse explained.
The window (gui/explorer_views.ExplorerView) is the same for all of them.

Colours keep their meaning (palette.py): blue the function, teal the method's
answer, yellow the piece under the mouse, red an error, gold a step.
"""
import re
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np

from numerical_fundamentals.palette import BACKGROUND, DARK_GREY, GREY

HIT_RADIUS = 11              # pixels: how close the mouse must come to a point to choose it

@dataclass(frozen=True)
class Control:
    """One value the reader chooses: a slider over `values`, buttons when `names` are given, or a check box (values
    (False, True)) when `check`. A lab (explorers/lab.py) may also offer shortcut values before a small slider, or show
    a control only for some settings (`visible`)."""
    key: str
    label: str
    values: tuple
    book: int                                       # index of the book's choice (a lab: of the initial state)
    show: Callable[[Any], str] = str                # the text beside the slider for a value
    names: tuple[str, ...] | None = None            # buttons, one per value
    shortcuts: tuple = ()                           # the values offered first, as buttons; the slider is then small
    visible: Callable[[dict], bool] | None = None   # None: always shown
    check: bool = False
    tip: str = ""
    below: bool = False                             # under the figure, beside the lab's main command (a scrubber)
    ends: tuple[str, ...] = ()                      # a lab's slider: the names of its two extremes, written at its sides
    width: int = 0                                  # a lab's slider: its least width in pixels (0: the usual one)
    alone: bool = False                             # a lab's control on a line of its own (modes, above their controls)

    @property
    def buttons(self) -> bool:
        return self.names is not None

@dataclass(frozen=True)
class Readout:
    """A small title over a large number. kind: exact (white), rule (teal), error (red), chosen (yellow), plain."""
    title: str
    value: str
    kind: str = "plain"

@dataclass(frozen=True)
class Chosen:
    """The piece under the mouse: a title, its number, and how that number is made (rich text)."""
    title: str
    value: str
    detail: str = ""

@dataclass
class Exploration:
    """The base of every view; subclasses fill the fields and override the methods they need."""
    formula: str = ""                               # LaTeX at the top of the side panel
    controls: tuple[Control, ...] = ()
    hint: str = ""                                  # empty: the window's default ("Move the mouse over the figure")
    hint_detail: str = ""
    detail: str | None = None                       # None, "hover" (a small figure of the piece) or "always"
    detail_caption: str = ""
    data: dict = field(default_factory=dict)        # what the reader may drag, in the book's values

    def settings(self) -> dict:
        """The book's choices: every control at its book value, and the book's data."""
        return {c.key: c.values[c.book] for c in self.controls} | dict(self.data)

    def state(self, settings: dict) -> Any:
        raise NotImplementedError

    def draw(self, figure, state, chosen: int | None) -> None:
        raise NotImplementedError

    def hit(self, figure, state, event) -> int | None:
        return None

    def readouts(self, state) -> list[Readout]:
        return []

    def note(self, state) -> str:
        return ""

    def chosen(self, state, i: int) -> Chosen:
        return Chosen("", "")

    def draw_detail(self, figure, state, chosen: int | None) -> None:
        figure.clear()

    def grab(self, figure, state, event) -> Any:
        """What a mouse press takes hold of (a point to drag), or None."""
        return None

    def drag(self, figure, state, handle, event, settings: dict) -> dict | None:
        """The settings after moving what was grabbed to the mouse, or None to keep them."""
        return None

# ------------------------------------------------------------------------------
# Drawing helpers
# ------------------------------------------------------------------------------
def style_axes(ax, labels: bool = True) -> None:
    """manim's look: dark background, no box, grey ticks."""
    ax.set_facecolor(BACKGROUND)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(DARK_GREY)
    ax.tick_params(colors=GREY, labelsize=9, length=3)
    if not labels:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_visible(False)

def new_axes(figure, box=(0.07, 0.1, 0.91, 0.86), labels: bool = True):
    figure.clear()
    figure.set_facecolor(BACKGROUND)
    ax = figure.add_axes(box)
    style_axes(ax, labels)
    return ax

def label_axes(ax, x: str = "", y: str = "") -> None:
    if x:
        ax.set_xlabel(x, color=GREY, fontsize=10)
    if y:
        ax.set_ylabel(y, color=GREY, fontsize=10)

def padded(low: float, high: float, share: float = 0.06) -> tuple[float, float]:
    span = high - low or abs(high) or 1.0
    return low - share * span, high + share * span

def nearest(ax, points, event, radius: float = HIT_RADIUS) -> int | None:
    """The index of the point (in data coordinates) within `radius` pixels of the mouse, the closest one."""
    if event is None or event.inaxes is not ax or len(points) == 0:
        return None
    xy = ax.transData.transform(np.asarray(points, dtype=float))
    distance = np.hypot(xy[:, 0] - event.x, xy[:, 1] - event.y)
    distance[~np.isfinite(distance)] = np.inf
    i = int(np.argmin(distance))
    return i if distance[i] <= radius else None

def finite(values) -> list[float]:
    return [v for v in values if np.isfinite(v)]

# ------------------------------------------------------------------------------
# Numbers as the side panel writes them
# ------------------------------------------------------------------------------
def sci(value: float, digits: int = 3) -> str:
    """An error: 1.234e-05 written 1.234 × 10⁻⁵ (rich text)."""
    if value == 0:
        return "0"
    if not np.isfinite(value):
        return "∞" if value > 0 else ("−∞" if value < 0 else "nan")
    mantissa, exponent = f"{value:.{digits}e}".split("e")
    exponent = int(exponent)
    if -3 <= exponent <= 3:
        return f"{value:.{max(digits - exponent, 1)}f}".replace("-", "−")
    return f"{mantissa.replace('-', '−')} × 10<sup>{str(exponent).replace('-', '−')}</sup>"

def signed(value: float, digits: int = 3) -> str:
    text = sci(value, digits)
    return text if text.startswith("−") or value == 0 else "+" + text

def number(value: float, digits: int = 10) -> str:
    """A value: plain decimals with a minus sign, or scientific when very large or small."""
    if value != 0 and (abs(value) >= 1e7 or abs(value) < 1e-4):
        return sci(value, 6)
    return f"{value:.{digits}f}".replace("-", "−")

def vector(values, digits: int = 6) -> str:
    return "(" + ", ".join(f"{v:.{digits}g}".replace("-", "−") for v in values) + ")"

def ratio_text(ratio: float) -> str:
    return f"{ratio:.2f}" if np.isfinite(ratio) else "—"

def minus(text: str) -> str:
    """A hyphen before a number becomes a minus sign; hyphens inside words stay (Gauss-Seidel, Runge-Kutta)."""
    return re.sub(r"(?<![\w.])-(?=[\d.])", "−", text)

def term(value: float, digits: int = 6) -> str:
    """A number inside a formula: a negative one in parentheses, x − (−0.8)."""
    text = f"{value:.{digits}g}".replace("-", "−")
    return f"({text})" if value < 0 else text
