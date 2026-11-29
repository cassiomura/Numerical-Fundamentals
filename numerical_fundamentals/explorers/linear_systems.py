# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: linear_systems.py
# ==============================================================================
"""
Chapter 1, Linear systems: the Overview's laboratory, without Qt (explorers/lab.py), and what its other laboratories
(linear_systems_pages.py) share with it.

SystemsLab: one 2 x 2 system on one picture, each equation a line and the solution their crossing, in three stages.

- Understand: A = A(0.5) fixed, the reader drags a line (or moves b1, b2): the right-hand side really changes, the lines
  shift without turning and the solution, computed by Gaussian elimination, follows.
- Methods, one at a time on the same A and b: elimination (E2 <- E2 - alpha E1 played frame by frame, each frame a real
  equivalent system whose solution is computed again; then y, then x), PA = LU (factor, Ly = Pb, Ux = y, then new
  right-hand sides with the same factors) and Cholesky (the symmetric pair, L entry by entry, L^T its mirror, the two
  triangular solves, the factor reused; its command "Fill-in" opens the fill-in laboratory in a window of its own,
  linear_systems_fill.py and gui/lab_window.py) and the conjugate gradient (an iterative method: from a dragged x0, two
  steps along A-orthogonal directions on the level curves of the energy, then the gradient's zigzag from the same x0; a
  new b starts the iterations again, there is no factor to reuse; its command "Convergence and preconditioning" opens
  linear_systems_cg.py apart, with n large and the Jacobi preconditioner).
- Conditioning: the controlled experiment of the family A(eps) = [[1, 1 - eps], [1 - eps, 1]] with the known reference
  x* = (1, 1), b = A x*: the right-hand side is perturbed by delta ||b|| along (1, -1)/sqrt(2), the perturbed system is
  solved numerically, and the changes of the data and of the solution are measured with the condition number
  kappa_2(A), computed from the singular values. The closed forms (kappa_2 = (2 - eps)/eps, x~ = x* + delta kappa_2
  (1, -1)) only check the solver (tests); they never replace it.

Factors keeps a factorization while its matrix stays the same and counts what was really computed: a new right-hand
side reuses the factors, another matrix discards them. Sheet lays a panel out in pixels: equations, small matrices,
vectors. Every number drawn comes from the readable cores of linear_systems.py. Numbers keep the decimal point in every
language.
"""
import math
import sys
import textwrap
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from matplotlib.patches import FancyBboxPatch

from numerical_fundamentals import linear_systems
from numerical_fundamentals.explorers.base import Control, nearest
from numerical_fundamentals.explorers.integration import HOVER_BOX, SUPERSCRIPTS, drawn
from numerical_fundamentals.explorers.lab import (LAYOUT_DPI, LEGEND_INK, LEGEND_SIZE, LINK, Action, Lab, Metric, box, lab_axes,
                                                  page_link, phone, size, width_of, wrap)
from numerical_fundamentals.explorers.roots import clip
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, RED, SLATE, TEAL, WHITE, YELLOW

PX = 100 / 72                               # pixels per point at 100 dpi: the unit of a Sheet
MACHINE_EPSILON = sys.float_info.epsilon        # 2^-52: the gap between 1 and the next double

# ------------------------------------------------------------------------------
# Numbers and equations as text
# ------------------------------------------------------------------------------
def num(value: float, digits: int = 4) -> str:
    """A number of a matrix or an equation: 0.866, −0.5, 1, 10⁻¹⁷, 2.5 × 10⁸."""
    value = float(value)
    if value != 0 and not 1e-4 <= abs(value) < 1e6:
        mantissa, exponent = f"{value:.{digits - 1}e}".split("e")
        mantissa = mantissa.rstrip("0").rstrip(".")
        power = "10" + str(int(exponent)).translate(SUPERSCRIPTS)
        if mantissa.lstrip("-") == "1":
            return ("−" if value < 0 else "") + power
        return f"{mantissa.replace('-', '−')} × {power}"
    text = f"{value:.{digits}g}"
    return "0" if text in ("0", "-0") else text.replace("-", "−")

def percent(value: float) -> str:
    """A relative change as a percentage: 0.1%, 19.9%, 1990%."""
    p = 100 * value
    if p == 0:
        return "0%"
    if p >= 1000:
        return f"{p:.0f}%"
    return (f"{p:.3g}" if p >= 1e-3 else drawn(p, 2)) + "%"

def pair(x) -> str:
    return "(" + ", ".join(num(v) for v in x) + ")"

def equation_text(a1: float, a2: float, c: float) -> str:
    """a1 x + a2 y = c as it is written by hand: x + 0.5y = 1.5, 0.75y = 0.75."""
    terms = []
    for coefficient, name in ((a1, "x"), (a2, "y")):
        if coefficient != 0:
            size = "" if abs(coefficient) == 1 else num(abs(coefficient))
            terms.append(("−" if coefficient < 0 else "+", size + name))
    if not terms:
        return f"0 = {num(c)}"
    left = ("−" if terms[0][0] == "−" else "") + terms[0][1] + "".join(f" {sign} {term}" for sign, term in terms[1:])
    return f"{left} = {num(c)}"

# ------------------------------------------------------------------------------
# A factorization kept while its matrix stays the same
# ------------------------------------------------------------------------------
class Factors:
    """
    The factors of one matrix and what was computed with them. Asked for a matrix equal to the one it holds, it gives
    the same factors back (nothing is computed); for another matrix the old factors are discarded and the new ones
    computed. Each new right-hand side costs one call of `solve_with` (the two triangular systems); the last one is
    remembered, so drawing the same state twice computes nothing.
    """

    def __init__(self, factor: Callable, solve_with: Callable):
        self.factor, self.solve_with = factor, solve_with
        self.forget()

    def forget(self) -> None:
        self.matrix, self.factors, self.last = None, None, None
        self.factorizations, self.solved = 0, 0

    def of(self, A):
        A = np.array(A, dtype=float)
        if self.matrix is None or A.shape != self.matrix.shape or not np.array_equal(A, self.matrix):
            self.factors, self.matrix, self.last = self.factor(A), A, None
            self.factorizations += 1
            self.solved = 0                                     # right-hand sides solved with these factors
        return self.factors

    def solve(self, A, b):
        factors = self.of(A)
        key = tuple(float(v) for v in b)
        if self.last is None or self.last[0] != key:
            self.last = (key, self.solve_with(factors, np.array(b, dtype=float)))
            self.solved += 1
        return self.last[1]

def lu_steps(factors, b):
    """Ly = Pb, then Ux = y (linear_systems.lu_solve with y kept): (y, x)."""
    P, L, U = factors
    y = linear_systems.forward_substitution(L, P @ b)
    return y, linear_systems.back_substitution(U, y)

def cholesky_steps(L, b):
    """Ly = b, then L^T x = y (linear_systems.cholesky_solve with y kept): (y, x)."""
    y = linear_systems.forward_substitution(L, b)
    return y, linear_systems.back_substitution(L.T, y)

def lu_factors() -> Factors:
    return Factors(linear_systems.lu_decomposition, lu_steps)

def cholesky_factors() -> Factors:
    return Factors(linear_systems.cholesky, cholesky_steps)

# ------------------------------------------------------------------------------
# The quality of a computed solution
# ------------------------------------------------------------------------------
def measured(numerator: float, denominator: float) -> tuple[float | None, str]:
    """A ratio with its zero cases named: ("zero": 0/0, nothing left of the equations and nothing to compare with),
    ("undefined": a nonzero numerator over zero), or ("value")."""
    if denominator == 0:
        return (0.0, "zero") if numerator == 0 else (None, "undefined")
    return numerator / denominator, "value"

def quality(A, x, b) -> tuple[float | None, str]:
    """The scaled residual eta = ||b - A x|| / (||A|| ||x|| + ||b||) of linear_systems.scaled_residual, zero cases named."""
    r = linear_systems.norm(linear_systems.residual(A, x, b))
    scale = linear_systems.singular_values(A)[0] * linear_systems.norm(x) + linear_systems.norm(b)
    return measured(r, scale)

def quality_text(value: float | None, kind: str) -> str:
    if kind == "zero":
        return get_text("lab.lin.quality.zero")
    if kind == "undefined":
        return get_text("lab.lin.quality.undefined")
    return "0" if value == 0 else drawn(value, 2)

# ------------------------------------------------------------------------------
# A panel laid out in pixels: words, matrices, vectors
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Words:
    text: str
    color: str = WHITE
    weight: str = "normal"

@dataclass(frozen=True)
class Grid:
    """A matrix or a column vector in brackets. color: one colour or a function of (i, j); marked entries stand on a
    yellow band, hidden ones are a dot (not computed yet), special ones are written as given: (text, colour)."""
    name: str
    rows: tuple
    label: str = ""
    color: object = None
    marked: frozenset = frozenset()
    hidden: frozenset = frozenset()
    special: dict = field(default_factory=dict)
    digits: int = 4
    bar: int | None = None                                      # a rule before this column: [A | b]

    def texts(self) -> list[list[str]]:
        return [["·" if (i, j) in self.hidden else self.special[(i, j)][0] if (i, j) in self.special else num(v, self.digits)
                 for j, v in enumerate(row)] for i, row in enumerate(self.rows)]

def column(values) -> tuple:
    return tuple((float(v),) for v in values)

def table(M) -> tuple:
    return tuple(tuple(float(v) for v in row) for row in M)

NARROW, SMALL, WIDE = set(" .,:;·'|()[]ilIjt"), set("₀₁₂₃₄₅₆₇₈₉ₖᵀ′"), set("=←→−+mwMW∝")

def text_width(text: str, size: float) -> float:
    """The width of a text in a sheet's pixels, estimated from the kinds of its letters (the default sans font)."""
    em = sum(0.34 if c in NARROW else 0.42 if c in SMALL else 0.84 if c in WIDE else 0.61 for c in text)
    return em * size * PX

class Sheet:
    """An axes used as a sheet measured in pixels from its top-left corner (at 100 dpi; a denser screen scales them).
    Every entry drawn is remembered by (name, i, j), so the mouse can find it. fit (a phone's sheet, lab.phone): texts
    measured in the figure's font, a line too long for the sheet drawn smaller, paragraphs broken where they really end,
    and more room between the items of a row."""

    def __init__(self, ax, fit: bool = False):
        self.ax = ax
        scale = ax.figure.dpi / LAYOUT_DPI
        extent = ax.get_window_extent()
        self.width, self.height = extent.width / scale, extent.height / scale
        ax.set_xlim(0, self.width)
        ax.set_ylim(self.height, 0)
        ax.axis("off")
        self.cells: dict[tuple, tuple[float, float]] = {}
        self.fit = fit
        self.spacing = 26.0 if fit else 14.0                    # pixels between the items of a row
        self.bottom = 0.0                                       # the lowest pixel written (a phone's figure fits it)

    def text(self, x: float, y: float, text: str, color: str = WHITE, size: float = 11.0, weight: str = "normal",
             ha: str = "left") -> None:
        if self.fit and ha == "left":                           # a phone: a line too long is drawn smaller, not cut
            room = self.width - x - 4
            wide = width_of(self.ax.figure, text, size, weight)
            if wide > room:
                size = max(7.5, size * room / wide)
        self.ax.text(x, y, text, color=color, fontsize=size, fontweight=weight, ha=ha, va="center", zorder=5)
        self.bottom = max(self.bottom, y + 0.75 * size * PX)

    def paragraph(self, x: float, y: float, text: str, color: str = GREY, size: float = 9.5) -> float:
        """Text wrapped to the sheet's width from (x, y); returns the y under it."""
        if self.fit:
            lines = wrap(self.ax.figure, text, size, self.width - x - 4).split("\n")
        else:
            lines = textwrap.wrap(text, max(int((self.width - x - 4) / (0.52 * size * PX)), 12))
        for line in lines:
            self.text(x, y, line, color, size)
            y += 1.5 * size * PX
        return y

    @staticmethod
    def cell_width(grid: Grid, size: float) -> float:
        return max(max(len(t) for row in grid.texts() for t in row) * 0.62 * size * PX + 14, 2.4 * size * PX)

    @staticmethod
    def pitch(size: float) -> float:
        return 1.85 * size * PX

    def item_width(self, item, size: float) -> float:
        if isinstance(item, Words):
            return text_width(item.text, size)
        label = text_width(item.label, size) + 6 if item.label else 0
        return label + 14 + self.cell_width(item, size) * len(item.rows[0]) + (8 if item.bar is not None else 0)

    def item_height(self, item, size: float) -> float:
        return 1.5 * size * PX if isinstance(item, Words) else self.pitch(size) * len(item.rows)

    def row(self, x: float, y: float, items, size: float = 12.0, gap: float | None = None) -> float:
        """Items side by side from (x, y), `gap` pixels apart (the sheet's spacing); the font shrinks (not below 7.5
        points) until the row fits the sheet. Returns the y under the row."""
        gap = self.spacing if gap is None else gap
        room = self.width - x - 12
        natural = sum(self.item_width(item, size) for item in items) + gap * (len(items) - 1)
        if natural > room:
            size = max(7.5, size * room / natural)
            gap = gap * 0.6
        height = max(self.item_height(item, size) for item in items)
        for item in items:
            middle = y + height / 2
            if isinstance(item, Words):
                self.text(x, middle, item.text, item.color, size, item.weight)
            else:
                self.grid(x, middle - self.item_height(item, size) / 2, item, size)
            x += self.item_width(item, size) + gap
        return y + height

    def grid(self, x: float, y: float, grid: Grid, size: float) -> None:
        if grid.label:
            self.text(x, y + self.item_height(grid, size) / 2, grid.label, GREY, size)
            x += text_width(grid.label, size) + 6
        cell, pitch = self.cell_width(grid, size), self.pitch(size)
        columns = len(grid.rows[0])
        for i, row in enumerate(grid.texts()):
            for j, text in enumerate(row):
                shift = 8 if grid.bar is not None and j >= grid.bar else 0
                cx, cy = x + 7 + shift + cell * (j + 0.5), y + pitch * (i + 0.5)
                if (i, j) in grid.marked:
                    self.ax.add_patch(FancyBboxPatch((cx - cell / 2 + 3, cy - pitch / 2 + 3), cell - 6, pitch - 6,
                                                     boxstyle="round,pad=0,rounding_size=5", facecolor=YELLOW, alpha=0.2,
                                                     edgecolor="none", zorder=2))
                if (i, j) in grid.special:
                    color = grid.special[(i, j)][1]
                elif callable(grid.color):
                    color = grid.color(i, j)
                else:
                    color = grid.color or WHITE
                self.ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color=color, zorder=5)
                self.cells[(grid.name, i, j)] = (cx, cy)
        right = x + 14 + cell * columns + (8 if grid.bar is not None else 0)
        bottom = y + pitch * len(grid.rows)
        self.bottom = max(self.bottom, bottom)
        for side, inward in ((x + 1, 5), (right - 1, -5)):
            self.ax.plot([side + inward, side, side, side + inward], [y + 2, y + 2, bottom - 2, bottom - 2], color=GREY,
                         linewidth=1.1, zorder=3)
        if grid.bar is not None:
            rule = x + 7 + cell * grid.bar + 4
            self.ax.plot([rule, rule], [y + 5, bottom - 5], color=DARK_GREY, linewidth=1.1, zorder=3)

    def under(self, event, radius: float = 20.0):
        """The entry (name, i, j) under the mouse, or None."""
        if event is None or event.inaxes is not self.ax or not self.cells:
            return None
        keys = list(self.cells)
        points = self.ax.transData.transform(np.array([self.cells[k] for k in keys]))
        distance = np.hypot(points[:, 0] - event.x, points[:, 1] - event.y)
        nearest = int(np.argmin(distance))
        return keys[nearest] if distance[nearest] <= radius * self.ax.figure.dpi / LAYOUT_DPI else None

def split_boxes(figure, share: float, stack_width: float, panel_height: float, left: float = 46, bottom: float = 30,
                top: float = 12, right: float = 10) -> list[tuple[float, float, float, float]]:
    """The plot (the `share` of the width at the left) and the panel at its right; in a figure narrower than
    stack_width pixels (layout pixels, lab.size) the panel goes under the plot, panel_height pixels tall."""
    width, height = size(figure)
    x, low, total, tall = box(figure, top=top, bottom=bottom, left=left, right=right)
    if width >= stack_width:
        gap = 26 / width
        plot = (total - gap) * share
        edge = 4 / height                                       # the panel has no ticks: it takes the whole height
        return [(x, low, plot, tall), (x + plot + gap, edge, total - gap - plot, 1 - 2 * edge)]
    panel = panel_height / height
    plot_low = panel + (bottom + 16) / height
    return [(x, plot_low, total, max(1 - plot_low - top / height, 0.1)), (10 / width, 4 / height, 1 - 20 / width, panel)]

# ------------------------------------------------------------------------------
# Lines on the plane
# ------------------------------------------------------------------------------
Window = tuple[tuple[float, float], tuple[float, float]]

def line_ends(a1: float, a2: float, c: float, window: Window):
    """The part of the line a1 x + a2 y = c inside the window, as two points, or None when it does not cross it."""
    (xlo, xhi), (ylo, yhi) = window
    if a1 == 0 and a2 == 0:
        return None
    if abs(a2) >= abs(a1):
        p, q = (xlo, (c - a1 * xlo) / a2), (xhi, (c - a1 * xhi) / a2)
    else:
        p, q = ((c - a2 * ylo) / a1, ylo), ((c - a2 * yhi) / a1, yhi)
    return clip(p, q, (xlo, xhi), (ylo, yhi))

def pixels_from(ax, ends, event) -> float:
    """The distance in pixels from the mouse to a segment given in data coordinates (inf without a segment)."""
    if ends is None or event is None or event.inaxes is not ax:
        return math.inf
    (px, py), (qx, qy) = ax.transData.transform(ends)
    dx, dy = qx - px, qy - py
    length = dx * dx + dy * dy
    if length == 0:
        return math.hypot(event.x - px, event.y - py)
    t = min(max(((event.x - px) * dx + (event.y - py) * dy) / length, 0.0), 1.0)
    return math.hypot(event.x - px - t * dx, event.y - py - t * dy)

def inside(point, window: Window) -> bool:
    (xlo, xhi), (ylo, yhi) = window
    return xlo <= point[0] <= xhi and ylo <= point[1] <= yhi

def plane(ax, window: Window) -> None:
    ax.set_xlim(*window[0])
    ax.set_ylim(*window[1])
    ax.axhline(0, color=DARK_GREY, linewidth=0.9, zorder=1)
    ax.axvline(0, color=DARK_GREY, linewidth=0.9, zorder=1)
    (xlo, xhi), (ylo, yhi) = window                             # the axes' names at the ends of the zero lines, when in sight
    at_x = (xhi, 0.0) if ylo < 0 < yhi else (xhi, ylo)
    at_y = (0.0, yhi) if xlo < 0 < xhi else (xlo, yhi)
    ax.annotate("x", at_x, xytext=(-5, 5), textcoords="offset points", ha="right", va="bottom", color=GREY, fontsize=10.5, zorder=4)
    ax.annotate("y", at_y, xytext=(6, -4), textcoords="offset points", ha="left", va="top", color=GREY, fontsize=10.5, zorder=4)

def draw_line(ax, row, window: Window, color: str, width: float = 2.4, dashed: bool = False, alpha: float = 1.0,
              label: str = "", zorder: float = 3) -> None:
    """The line row[0] x + row[1] y = row[2], with its name where it enters the window."""
    ends = line_ends(row[0], row[1], row[2], window)
    if ends is None:
        return
    (px, py), (qx, qy) = ends
    ax.plot([px, qx], [py, qy], color=color, linewidth=width, linestyle=(0, (5, 3)) if dashed else "-", alpha=alpha,
            zorder=zorder, solid_capstyle="round")
    if label:
        t = 0.07
        at, offset, align, rise = (px + t * (qx - px), py + t * (qy - py)), (9, 7), "left", "baseline"
        if phone(ax.figure, PHONE_WIDTH):                           # a phone: turned inwards where an edge would cut it
            scale = ax.figure.dpi / LAYOUT_DPI
            x, y = ax.transData.transform(at) / scale
            wide = 9 * PX + width_of(ax.figure, label, 11.5, "bold")
            if y + 7 * PX + 16 > ax.figure.bbox.y1 / scale - 2:        # entering at the top: under it, at its left
                offset, rise = (offset[0], -7), "top"
                if x - wide > ax.get_window_extent().x0 / scale:
                    offset, align = (-offset[0], offset[1]), "right"
            elif x + wide > ax.figure.bbox.x1 / scale - 4:
                offset, align = (-offset[0], offset[1]), "right"
        ax.annotate(label, at, xytext=offset, textcoords="offset points", color=color, fontsize=11.5, fontweight="bold",
                    zorder=6, ha=align, va=rise)

def mark(ax, point, color: str, text: str = "", ring: bool = False, offset=(12, 10)) -> None:
    """A solution on the plane: a dot (or a ring, while it is not named yet) and its coordinates (on a phone at the
    dot's left when the plot's right edge would cut them)."""
    if ring:
        ax.scatter([point[0]], [point[1]], s=120, facecolors="none", edgecolors=color, linewidths=1.6, zorder=8)
    else:
        ax.scatter([point[0]], [point[1]], s=90, color=color, edgecolors=CARD, linewidths=1.3, zorder=8)
    if text:
        align = "left"
        if phone(ax.figure, PHONE_WIDTH):                           # at the right, else at the left, else centred
            scale = ax.figure.dpi / LAYOUT_DPI
            x = ax.transData.transform(point)[0] / scale
            extent = ax.get_window_extent()
            wide = width_of(ax.figure, text, 11, "bold") + 8            # with the box's padding
            if x + offset[0] * PX + wide > extent.x1 / scale - 2:
                if x - offset[0] * PX - wide >= extent.x0 / scale + 2:
                    offset, align = (-offset[0], offset[1]), "right"
                else:
                    offset, align = (0, offset[1]), "center"
        ax.annotate(text, point, xytext=offset, textcoords="offset points", color=color, fontsize=11, fontweight="bold",
                    zorder=10, bbox=HOVER_BOX, ha=align)

# ------------------------------------------------------------------------------
# The Overview: understand the system, explore the methods, assess the solution
# ------------------------------------------------------------------------------
STAGES = ("understand", "methods", "assess")
METHODS = ("elimination", "lu", "cholesky", "cg")
STEP_KEY = {"elimination": "elim", "lu": "lu", "cholesky": "chol", "cg": "cg"}
LAST_STEP = 3                               # each method: three actions
EPS = 0.5                                   # the matrix of the first two stages: A(0.5)
B_VALUES = tuple(round(0.05 * k, 2) for k in range(61))                     # 0 .. 3 by 0.05
B_START = 1.5
EPSILONS = tuple(m * 10.0 ** e for e in range(-4, 0) for m in (1, 1.5, 2, 3, 5, 7)) + (1.0,)
DELTAS = (0.0, 1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2)
PRESETS = {"less": 0.5, "more": 0.01}
REFERENCE = (1.0, 1.0)                      # x*: the known solution of the controlled experiment
HALF = 1.5                                  # the window: REFERENCE ± HALF
ZOOMS = tuple(m * 10.0 ** e for e in range(3, -4, -1) for m in (5, 2, 1))   # "Fit to the solution": 5000 ... 0.001 times closer
KEEP = 0.8                                  # the share of the half-window a fitted solution may reach
FRAMES = 12                                 # the frames of E2 <- E2 - alpha E1
ENTRIES = ((0, 0), (1, 0), (1, 1))          # the order in which Cholesky computes L (2 x 2): one frame each
MOVE_MS, READ_MS = 60, 850
STACK_WIDTH = 720                           # pixels: narrower, the panel goes under the plot
PANEL_HEIGHT = 360
PHONE_WIDTH = 400                           # pixels: narrower, a phone's plan (lab.phone): the window draws this laboratory
                                            # at least 413 pixels wide, so it never takes this plan
PHONE_PANELS = {"understand": 212, "elimination": 252, "lu": 380,  # pixels: a phone's panel, as tall as the most that stage
                "cholesky": 336, "cg": 446, "assess": 344}         # (or method) writes at 320 to 399 pixels wide, in either language
GRAB = 10                                   # pixels around a line
FILL_IN = "fill_in"                         # the command (and the request) that opens the fill-in laboratory
CONJUGATE = "cg_convergence"                # the command (and the request) that opens the conjugate gradient with n large
CG_START = (0.25, 2.25)                     # x0 of the conjugate gradient: two steps (from 0 it takes one, b being an
                                            # eigenvector of A(0.5))
CG_TOL = 1e-8                               # the conjugate gradient and the gradient stop at this relative residual
DESCENT_LIMIT = 1000
NUDGE = 0.05                                # an arrow key moves x0 this much, before the first step
LINE_COLORS = (SLATE, GOLD)

def family(eps: float) -> np.ndarray:
    return np.array([[1.0, 1.0 - eps], [1.0 - eps, 1.0]])

def level_curve(eps: float, c: float, center, samples: int = 241) -> tuple[np.ndarray, np.ndarray]:
    """The points y where the energy phi(y) = y^T A y / 2 - y^T b of A(eps) is c above its lowest value, at `center`:
    u^2 (2 - eps) / 2 + v^2 eps / 2 = c, u and v the coordinates of y - center along the eigenvectors (1, 1) / sqrt 2 and
    (1, -1) / sqrt 2 of A(eps). An ellipse, exact (no contour of samples)."""
    t = np.linspace(0.0, 2 * math.pi, samples)
    u, v = math.sqrt(2 * c / (2 - eps)) * np.cos(t), math.sqrt(2 * c / eps) * np.sin(t)
    return center[0] + (u + v) / math.sqrt(2), center[1] + (u - v) / math.sqrt(2)

def standard_window(zoom: float = 1.0) -> Window:
    half = HALF / zoom
    return ((REFERENCE[0] - half, REFERENCE[0] + half), (REFERENCE[1] - half, REFERENCE[1] + half))

def fitted_zoom(distance: float) -> float:
    """How many times closer than the standard window (or wider, below 1) shows a solution `distance` away from x*
    in its largest coordinate: the closest of 1, 2, 5, 10, ... that keeps it within KEEP of the half-window."""
    if distance == 0:
        return 1.0
    return next((zoom for zoom in ZOOMS if distance <= KEEP * HALF / zoom), ZOOMS[-1])

@dataclass(frozen=True)
class Understand:
    A: np.ndarray
    b: np.ndarray
    x: np.ndarray                           # by Gaussian elimination
    window: Window
    stage: str = "understand"
    method: str = ""

@dataclass(frozen=True)
class Elimination:
    A: np.ndarray
    b: np.ndarray
    step: int                               # 0 the system, 1 x eliminated, 2 y known, 3 x known
    phase: int                              # 1 .. FRAMES - 1 while the elimination plays
    multiplier: float                       # m = a21 / a11, from the core
    alpha: float                            # the share of m applied so far
    rows: np.ndarray                        # the system shown: [E1; E2 - alpha E1], 2 x 3
    start: np.ndarray                       # E2 as it was given
    crossing: np.ndarray                    # its solution, computed for this very system
    solution: np.ndarray                    # (x, y) by back substitution of the triangular system
    window: Window
    stage: str = "methods"
    method: str = "elimination"

    @property
    def ended(self) -> bool:
        return self.step >= LAST_STEP

@dataclass(frozen=True)
class Factored:
    method: str                             # "lu" or "cholesky"
    A: np.ndarray
    b: np.ndarray
    step: int                               # 0 the matrix, 1 factored, 2 y known, 3 x known
    phase: int                              # Cholesky: 1 .. 3, the entries of L revealed so far while it factors
    P: np.ndarray | None
    L: np.ndarray | None
    U: np.ndarray | None                    # U, or L^T for Cholesky
    y: np.ndarray | None
    x: np.ndarray | None
    factorizations: int
    solved: int
    window: Window
    stage: str = "methods"
    swapped: bool = False                   # LU: the equations written in the other order (rows of A and b exchanged)

    @property
    def ended(self) -> bool:
        return self.step >= LAST_STEP

    @property
    def order(self) -> tuple[int, int]:
        """The equation, E1 or E2, that each row of A is."""
        return (1, 0) if self.swapped else (0, 1)

@dataclass(frozen=True)
class Iterative:
    """The conjugate gradient on the 2 x 2 system, from x0, and the gradient from the same x0."""
    A: np.ndarray
    b: np.ndarray
    x0: tuple[float, float]
    iterates: tuple                         # the conjugate gradient's x(k), from the core
    residuals: tuple                        # its ||r(k)|| / ||b||
    descent: tuple                          # the gradient's x(k)
    descent_residuals: tuple
    center: np.ndarray                      # A^-1 b by elimination: the centre of the level curves
    step: int                               # 0 x0, 1 and 2 the steps revealed, 3 the gradient beside them
    solved: int                             # right-hand sides solved since the start (each one iterated again)
    window: Window
    stage: str = "methods"
    method: str = "cg"
    phase: int = 0

    @property
    def ended(self) -> bool:
        return self.step >= LAST_STEP

    @property
    def last(self) -> int:
        return len(self.iterates) - 1

    @property
    def shown(self) -> int:
        """The steps of the conjugate gradient on the plot."""
        return min(self.step, self.last)

    @property
    def x(self):
        return self.iterates[-1] if self.ended else None

@dataclass(frozen=True)
class Assess:
    eps: float
    delta: float
    A: np.ndarray
    b: np.ndarray
    db: np.ndarray                          # delta ||b|| (1, -1)/sqrt(2)
    x: np.ndarray                           # A x = b, solved
    x_tilde: np.ndarray                     # A x~ = b + db, solved
    kappa: float                            # sigma_max / sigma_min, from the singular values
    data_change: float                      # ||db|| / ||b||
    solution_change: float                  # ||x~ - x*|| / ||x*||
    zoom: float                             # the window is this many times closer than the standard one
    window: Window
    fit: bool
    error: float                            # ||x~ - closed form|| / ||closed form||
    stage: str = "assess"
    method: str = ""

class SystemsLab(Lab):
    """Two equations, two lines: understand the system, explore the methods, explore conditioning."""

    def __init__(self):
        def moves_b(settings: dict) -> bool:
            if settings["stage"] == "understand":
                return True
            return (settings["stage"] == "methods" and settings["method"] != "elimination"
                    and settings[STEP_KEY[settings["method"]]] >= LAST_STEP)

        def assess(settings: dict) -> bool:
            return settings["stage"] == "assess"
        self.controls = (
            Control("stage", "", STAGES, 0, names=tuple(get_text(f"lab.lin.stage.{s}") for s in STAGES)),
            Control("method", "", METHODS, 0, names=tuple(get_text(f"lab.lin.method.{m}") for m in METHODS),
                    visible=lambda settings: settings["stage"] == "methods"),
            Control("b1", "b₁", B_VALUES, B_VALUES.index(B_START), lambda v: f"{v:.2f}", visible=moves_b, tip=get_text("lab.lin.b_tip")),
            Control("b2", "b₂", B_VALUES, B_VALUES.index(B_START), lambda v: f"{v:.2f}", visible=moves_b, tip=get_text("lab.lin.b_tip")),
            Control("eps", get_text("lab.lin.eps"), EPSILONS, EPSILONS.index(EPS), lambda v: f"{v:g}", visible=assess, tip=get_text("lab.lin.eps_tip")),
            Control("delta", get_text("lab.lin.delta"), DELTAS, DELTAS.index(1e-3), percent, visible=assess, tip=get_text("lab.lin.delta_tip")))
        self.actions = (
            Action("next", get_text("lab.lin.next"), get_text("lab.lin.next_tip"), motion="step", primary=True),
            Action("less", get_text("lab.lin.less"), get_text("lab.lin.less_tip")),
            Action("more", get_text("lab.lin.more"), get_text("lab.lin.more_tip")),
            Action("restore", get_text("lab.lin.restore"), get_text("lab.lin.restore_tip")),
            Action("fit", get_text("lab.lin.fit"), get_text("lab.lin.fit_tip"), toggle=True, top=True),
            Action("swap", get_text("lab.lin.swap"), get_text("lab.lin.swap_tip"), toggle=True, top=True),
            Action(CONJUGATE, get_text("lab.lin.cg"), get_text("lab.lin.cg_tip"), top=True),
            Action(FILL_IN, get_text("lab.lin.fill"), get_text("lab.lin.fill_tip"), top=True),
            page_link())
        self.data = {"elim": 0, "lu": 0, "chol": 0, "cg": 0, "x0": CG_START, "phase": 0, "fit": False, "swap": False}
        self.height = 380
        self.commands_below = True
        self.restore = False
        self.frame_ms = MOVE_MS
        self.lu, self.cholesky, self.solver = lu_factors(), cholesky_factors(), lu_factors()
        self.sheet: Sheet | None = None
        self.cg_solved, self.cg_last = 0, None              # the right-hand sides the conjugate gradient has solved
        self.showing = STAGES[0]                             # the stage, or the method, of the last state computed

    def height_for(self, width: int) -> int:
        """On a phone, the panel only as tall as what the stage (or the method) on show writes in it: the one the last
        state computed was for, since a view asks for its state before it lays its figure out (gui/lab_views.py,
        web/bridge.py)."""
        if width < PHONE_WIDTH:
            return 280 + PHONE_PANELS[self.showing] + 46
        return self.height if width >= STACK_WIDTH else 280 + PANEL_HEIGHT + 46

    def frame_time(self, settings: dict) -> int:
        return READ_MS if settings["method"] == "cholesky" else MOVE_MS

    # ------------------------------------------------------------------ the state
    def state(self, settings: dict):
        stage = settings["stage"]
        self.showing = settings["method"] if stage == "methods" else stage
        if stage == "assess":
            return self.assess(settings)
        A, b = family(EPS), np.array([settings["b1"], settings["b2"]], dtype=float)
        if stage == "understand":
            x = linear_systems.gaussian_elimination(A, b)
            return Understand(A, b, x, standard_window())
        if settings["method"] == "elimination":
            return self.elimination(A, b, settings["elim"], settings["phase"])
        if settings["method"] == "cg":
            return self.iterative(A, b, tuple(settings["x0"]), settings["cg"])
        swapped = settings["method"] == "lu" and settings["swap"]
        if swapped:                                                 # the same two equations, E2 written first
            A, b = A[::-1].copy(), b[::-1].copy()
        return self.factored(settings["method"], A, b, settings[STEP_KEY[settings["method"]]], settings["phase"], swapped)

    @staticmethod
    def elimination(A, b, step: int, phase: int) -> Elimination:
        M, history = linear_systems.triangularize(A, b, "partial")
        order = [history[1][0], 1 - history[1][0]]              # the pivot row first
        first, second = history[0][1][order[0]], history[0][1][order[1]]
        multiplier = float(M[1, 0])
        if step >= 1:
            phase, alpha, rows = 0, multiplier, np.array([M[0], [0.0, M[1, 1], M[1, 2]]])
        else:
            alpha = multiplier * phase / FRAMES
            rows = np.array([first, second - alpha * first])
        crossing = linear_systems.gaussian_elimination(rows[:, :2], rows[:, 2])
        solution = linear_systems.back_substitution(M[:, :2], M[:, 2])
        return Elimination(A, b, step, phase, multiplier, alpha, rows, second, crossing, solution, standard_window())

    def factored(self, method: str, A, b, step: int, phase: int, swapped: bool = False) -> Factored:
        keeper = self.lu if method == "lu" else self.cholesky
        P = L = U = y = x = None
        if step == 0 and phase == 0:
            keeper.forget()                                     # nothing factored yet
        else:
            factors = keeper.of(A)
            P, L, U = factors if method == "lu" else (np.eye(2), factors, factors.T)
        if step >= 2:
            y, x = keeper.solve(A, b)
        return Factored(method, A, b, step, phase if step == 0 else 0, P, L, U, y, x if step >= LAST_STEP else None,
                        keeper.factorizations, keeper.solved, standard_window(), swapped=swapped)

    def iterative(self, A, b, x0: tuple, step: int) -> Iterative:
        _x, iterates, residuals = linear_systems.conjugate_gradient(A, b, x0=x0, tol=CG_TOL)
        _x, descent, descent_residuals = linear_systems.steepest_descent(A, b, x0=x0, tol=CG_TOL,
                                                                          max_iterations=DESCENT_LIMIT)
        if step >= LAST_STEP and self.cg_last != tuple(b):         # a new right-hand side: iterated again from x0
            self.cg_solved, self.cg_last = self.cg_solved + 1, tuple(b)
        return Iterative(A, b, x0, tuple(iterates), tuple(residuals), tuple(descent), tuple(descent_residuals),
                         linear_systems.gaussian_elimination(A, b), step, self.cg_solved, standard_window())

    def assess(self, settings: dict) -> Assess:
        eps, delta = settings["eps"], settings["delta"]
        A = family(eps)
        reference = np.array(REFERENCE)
        b = A @ reference
        db = delta * linear_systems.norm(b) * np.array([1.0, -1.0]) / math.sqrt(2.0)
        _y, x = self.solver.solve(A, b)
        _y, x_tilde = lu_steps(self.solver.of(A), b + db)       # the same factors: only b changed
        kappa = linear_systems.condition_number(A)
        closed = reference + delta * (2 - eps) / eps * np.array([1.0, -1.0])
        distance = float(max(abs(x_tilde - reference)))
        zoom = fitted_zoom(distance) if settings["fit"] else 1.0
        return Assess(eps, delta, A, b, db, x, x_tilde, kappa, linear_systems.norm(db) / linear_systems.norm(b),
                      linear_systems.norm(x_tilde - reference) / linear_systems.norm(reference), zoom, standard_window(zoom),
                      bool(settings["fit"]),
                      linear_systems.norm(x_tilde - closed) / linear_systems.norm(closed))

    # ------------------------------------------------------------------ commands, frames and keys
    def adjust(self, settings: dict, key: str, old) -> dict:
        return settings | {"phase": 0}

    def advance(self, s, settings: dict) -> dict | None:
        if s.stage != "methods" or s.ended:
            return None
        key = STEP_KEY[s.method]
        frames = {"elimination": FRAMES, "cholesky": len(ENTRIES) + 1}.get(s.method, 1)
        if s.step == 0 and settings["phase"] + 1 < frames:
            return settings | {"phase": settings["phase"] + 1}
        return settings | {key: s.step + 1, "phase": 0}

    def at_rest(self, settings: dict) -> bool:
        return settings["phase"] == 0

    def act(self, key: str, s, settings: dict) -> dict:
        if key in PRESETS:
            return settings | {"eps": PRESETS[key]}
        if key == "restore":
            if s.stage == "assess":
                return settings | {"eps": EPS, "delta": 1e-3, "fit": False}
            start = {"b1": B_START, "b2": B_START, "phase": 0}
            if s.stage == "understand":
                return settings | start
            if s.method == "cg":
                self.cg_solved, self.cg_last = 0, None
                return settings | start | {"cg": 0, "x0": CG_START}
            if s.method != "elimination":
                (self.lu if s.method == "lu" else self.cholesky).forget()
            return settings | start | {STEP_KEY[s.method]: 0} | ({"swap": False} if s.method == "lu" else {})
        return super().act(key, s, settings)

    def enabled(self, key: str, s) -> bool:
        return s.stage == "methods" and not s.ended if key == "next" else True

    def offered(self, key: str, settings: dict) -> bool:
        stage = settings["stage"]
        if key == "next":                                           # gone once the method has given its solution
            return stage == "methods" and settings[STEP_KEY[settings["method"]]] < LAST_STEP
        if key in PRESETS or key == "fit":
            return stage == "assess"
        if key == "swap":
            return stage == "methods" and settings["method"] == "lu"
        if key == FILL_IN:
            return stage == "methods" and settings["method"] == "cholesky"
        if key == CONJUGATE:
            return stage == "methods" and settings["method"] == "cg"
        return True

    @staticmethod
    def topic(s) -> str:
        """The fundamentals page of what is on screen: elimination kept in factors is LU."""
        if s.stage == "assess":
            return "conditioning"
        if s.method == "cg":
            return "cg"
        return "cholesky" if s.method == "cholesky" else "lu_factorization"

    def naming(self, key: str, s) -> str:
        if key == LINK:
            return get_text(f"lab.lin.why.{self.topic(s)}")
        if key != "next" or s.stage != "methods":
            return ""
        return get_text(f"lab.lin.next.{s.method}.{min(s.step, LAST_STEP - 1)}")

    def link(self, key: str, s) -> str:
        """The code reading (LINK), or a laboratory the window opens apart (fill-in, conjugate gradient)."""
        if key in (FILL_IN, CONJUGATE):
            return key
        return self.topic(s) if key == LINK else ""

    def press(self, key: str, s, settings: dict) -> dict | None:
        """Methods: → the next step whole, ← back one. Elsewhere the arrows move what the sliders move."""
        def moved(name: str, values: tuple, by: int) -> dict:
            index = min(max(values.index(settings[name]) + by, 0), len(values) - 1)
            return settings | {name: values[index], "phase": 0}
        forward = 1 if key in ("right", "up") else -1
        if s.stage == "methods" and s.method == "cg" and s.step == 0:      # before the first step the arrows move x0
            dx, dy = {"left": (-NUDGE, 0), "right": (NUDGE, 0), "up": (0, NUDGE), "down": (0, -NUDGE)}[key]
            return self.started(settings, s.x0[0] + dx, s.x0[1] + dy)
        if s.stage == "methods":
            name = STEP_KEY[s.method]
            if key == "right" and not s.ended:
                return settings | {name: s.step + 1, "phase": 0}
            if key == "left":
                return settings | {name: max(s.step - (0 if settings["phase"] else 1), 0), "phase": 0}
            return None
        if s.stage == "understand":
            return moved("b1" if key in ("left", "right") else "b2", B_VALUES, forward)
        return moved("eps" if key in ("left", "right") else "delta", EPSILONS if key in ("left", "right") else DELTAS, forward)

    # ------------------------------------------------------------------ the mouse
    def movable(self, s) -> bool:
        """The lines can be dragged where the right-hand side is the reader's to change."""
        return s.stage == "understand" or (s.stage == "methods" and s.method != "elimination" and s.ended)

    def rows(self, s) -> np.ndarray:
        """The two equations of the plot as rows (a1, a2, c)."""
        if isinstance(s, Elimination):
            return s.rows
        return np.column_stack([s.A, s.b])

    @staticmethod
    def started(settings: dict, x: float, y: float) -> dict | None:
        """x0 at (x, y), on the grid of b's values and inside the window."""
        (xlo, xhi), (ylo, yhi) = standard_window()
        point = tuple(round(round(min(max(v, lo), hi) / 0.05) * 0.05, 10) for v, lo, hi in ((x, xlo, xhi), (y, ylo, yhi)))
        return None if point == tuple(settings["x0"]) else settings | {"x0": point}

    def hit(self, figure, s, event):
        if event is None or len(figure.axes) < 2:
            return None
        ax = figure.axes[0]
        if isinstance(s, Iterative) and s.step == 0 and event.inaxes is ax:
            return ("x0",) if nearest(ax, [s.x0], event) is not None else None
        if event.inaxes is ax:
            if s.stage == "assess" and not s.delta:
                return None
            rows = self.rows(s)
            distances = [pixels_from(ax, line_ends(*rows[i], s.window), event) for i in range(2)]
            if s.stage == "assess":                             # either line of a pair: the original or the perturbed one
                moved = np.column_stack([s.A, s.b + s.db])
                distances = [min(d, pixels_from(ax, line_ends(*moved[i], s.window), event)) for i, d in enumerate(distances)]
            i = int(np.argmin(distances))
            if distances[i] <= GRAB * figure.dpi / LAYOUT_DPI:
                return ("drag" if self.movable(s) else "line", i)
            return None
        if self.sheet is not None and s.stage == "methods" and s.method == "cholesky":
            return self.sheet.under(event)
        return None

    def grabbable(self, hovered) -> bool:
        return isinstance(hovered, tuple) and hovered[0] in ("drag", "x0")

    def grab(self, figure, s, event):
        """A line and the distance kept between it and the pointer, measured in its right-hand side."""
        found = self.hit(figure, s, event)
        if not self.grabbable(found) or event.xdata is None:
            return None
        if found[0] == "x0":
            return found
        i = found[1]
        return ("drag", i, float(s.b[i] - (s.A[i, 0] * event.xdata + s.A[i, 1] * event.ydata)))

    def drag(self, figure, s, handle, event, settings: dict) -> dict | None:
        if event.xdata is None or event.ydata is None:
            return None
        if handle[0] == "x0":
            return self.started(settings, event.xdata, event.ydata)
        _kind, i, offset = handle
        value = s.A[i, 0] * event.xdata + s.A[i, 1] * event.ydata + offset
        value = B_VALUES[min(max(round(value / 0.05), 0), len(B_VALUES) - 1)]
        name = ("b1", "b2")[getattr(s, "order", (0, 1))[i]]         # a line keeps its equation when the rows are swapped
        return None if settings[name] == value else settings | {name: value}

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s, hovered) -> None:
        small = phone(figure, PHONE_WIDTH)                          # a phone: the panel fitted to the stage, wider margins
        if small:
            boxes = split_boxes(figure, 0.62, STACK_WIDTH, PHONE_PANELS[s.method if s.stage == "methods" else s.stage], right=24)
        else:
            boxes = split_boxes(figure, 0.62, STACK_WIDTH, PANEL_HEIGHT)
        ax, panel = lab_axes(figure, boxes, CARD)
        self.sheet = sheet = Sheet(panel, fit=small)
        plane(ax, s.window)
        warning = self.outside(s)                                   # said on the plot: the panel stands where an alert would go
        corner = ("▲  " + warning) if warning else self.framing(s)
        if corner and small:
            corner = wrap(figure, corner, 10, ax.get_position().width * size(figure)[0] - 24)
        if corner:
            ax.text(0.012, 0.03, corner, transform=ax.transAxes, ha="left", va="bottom", color=GOLD if warning else GREY,
                    fontsize=10, zorder=10, bbox=HOVER_BOX)
        chosen = hovered[1] if isinstance(hovered, tuple) and hovered[0] in ("drag", "line") else None
        if s.stage == "assess":
            self.assess_plot(ax, s, chosen)
            self.assess_panel(sheet, s)
        elif s.stage == "understand":
            self.lines(ax, s, chosen)
            mark(ax, s.x, BLUE, pair(s.x))
            self.understand_panel(sheet, s)
        elif s.method == "elimination":
            self.elimination_plot(ax, s)
            self.elimination_panel(sheet, s)
        elif s.method == "cg":
            self.lines(ax, s, chosen)
            self.iterative_plot(ax, s, hovered == ("x0",))
            self.iterative_panel(sheet, s)
        else:
            self.lines(ax, s, chosen)
            if s.x is not None:
                mark(ax, s.x, BLUE, pair(s.x))
            (self.lu_panel if s.method == "lu" else self.cholesky_panel)(sheet, s, hovered)

    def lines(self, ax, s, chosen) -> None:
        rows = self.rows(s)
        order = getattr(s, "order", (0, 1))                         # swapped rows: each line keeps its colour and its name
        for i in range(2):
            draw_line(ax, rows[i], s.window, LINE_COLORS[order[i]], 3.6 if chosen == i else 2.4, label=f"E{'₁₂'[order[i]]}")
        if self.movable(s):
            ax.text(0.985, 0.97, get_text("lab.lin.drag_hint"), transform=ax.transAxes, ha="right", va="top", color=GREY,
                    fontsize=9.5, zorder=10)

    def elimination_plot(self, ax, s: Elimination) -> None:
        window = s.window
        draw_line(ax, s.rows[0], window, LINE_COLORS[0], label="E₁")
        moving = s.phase > 0 or s.step >= 1
        if moving:                                              # where E2 started, quiet
            draw_line(ax, s.start, window, LINE_COLORS[1], 1.4, dashed=True, alpha=0.55, zorder=2)
        name = "E₂" if not moving else f"E₂ − {num(s.alpha, 3)}·E₁"
        draw_line(ax, s.rows[1], window, LINE_COLORS[1], 3.0 if s.step == 2 else 2.4, label=name)
        x, y = s.solution
        (xlo, _xhi), (ylo, _yhi) = window
        if s.step >= 2:                                         # y read on the second equation
            ax.plot([xlo, s.crossing[0]], [y, y], color=YELLOW, linewidth=1.2, linestyle=(0, (2, 3)), zorder=5)
            ax.annotate(f"y = {num(y)}", (xlo, y), xytext=(8, -9), textcoords="offset points", va="top", color=YELLOW,
                        fontsize=11, fontweight="bold", zorder=10)
        if s.step >= 3:                                         # x from the first one
            ax.plot([x, x], [ylo, y], color=YELLOW, linewidth=1.2, linestyle=(0, (2, 3)), zorder=5)
            ax.annotate(f"x = {num(x)}", (x, ylo), xytext=(8, 8), textcoords="offset points", color=YELLOW, fontsize=11,
                        fontweight="bold", zorder=10)
            mark(ax, s.solution, BLUE, pair(s.solution))
        else:
            mark(ax, s.crossing, BLUE, ring=True)

    @staticmethod
    def iterative_plot(ax, s: Iterative, held: bool) -> None:
        """The level curves of the energy through the iterates shown, the gradient (dashed, at the third action) and the
        conjugate gradient's steps."""
        shown = s.iterates[:s.shown + 1]
        def energy(x) -> float:
            e = np.asarray(x) - s.center
            return float(e @ s.A @ e) / 2
        for c in sorted({energy(x) for x in shown}, reverse=True):
            if c > 1e-12:
                xs, ys = level_curve(EPS, c, s.center)
                ax.plot(xs, ys, color=SLATE, alpha=0.25, linewidth=1.0, zorder=1)
        if s.ended:
            path = np.array(s.descent)
            ax.plot(path[:, 0], path[:, 1], color=SLATE, linewidth=1.3, linestyle=(0, (3, 3)), zorder=5)
            ax.scatter(path[1:, 0], path[1:, 1], s=10, color=SLATE, zorder=5)
        path = np.array(shown)
        ax.plot(path[:, 0], path[:, 1], color=BLUE, linewidth=2.6, zorder=6)
        if len(path) > 1:
            ax.scatter(path[1:, 0], path[1:, 1], s=30, color=BLUE, zorder=7)
        ax.scatter([s.x0[0]], [s.x0[1]], s=130 if held else 100, color=BLUE, edgecolors=YELLOW if s.step == 0 else CARD,
                   linewidths=2.0, zorder=8)
        ax.annotate("x⁽⁰⁾", s.x0, xytext=(10, 6), textcoords="offset points", color=BLUE, fontsize=11, fontweight="bold",
                    zorder=10, bbox=HOVER_BOX)
        if s.shown >= 1 and s.last >= 2:
            ax.annotate("x⁽¹⁾", shown[1], xytext=(-10, 8), textcoords="offset points", ha="right",
                        color=BLUE, fontsize=11, zorder=10, bbox=HOVER_BOX)
        if s.step == 0:                                         # a phone: on two lines, clear of x0's first place
            hint, lines = get_text("lab.lin.drag_x0"), {}
            if phone(ax.figure, PHONE_WIDTH):
                hint = wrap(ax.figure, hint, 9.5, 0.45 * ax.get_position().width * size(ax.figure)[0])
                lines = {"multialignment": "right"}
            ax.text(0.985, 0.97, hint, transform=ax.transAxes, ha="right", va="top", color=GREY, fontsize=9.5, zorder=10, **lines)
        elif s.shown == s.last and s.last > 0:
            mark(ax, shown[-1], BLUE, f"x⁽{str(s.last).translate(SUPERSCRIPTS)}⁾ = " + pair(shown[-1]), offset=(12, -22))

    def assess_plot(self, ax, s: Assess, chosen) -> None:
        window = s.window
        original, moved = np.column_stack([s.A, s.b]), np.column_stack([s.A, s.b + s.db])
        for i in range(2):
            wide = chosen == i
            draw_line(ax, original[i], window, LINE_COLORS[i], 3.2 if wide else 2.2, alpha=1.0 if chosen in (None, i) else 0.35)
            if s.delta:
                draw_line(ax, moved[i], window, RED, 2.4 if wide else 1.6, dashed=True,
                          alpha=1.0 if chosen in (None, i) else 0.3, zorder=4)
        reference = np.array(REFERENCE)
        if s.delta and inside(s.x_tilde, window):
            ax.plot([reference[0], s.x_tilde[0]], [reference[1], s.x_tilde[1]], color=GREY, linewidth=1.1, linestyle=(0, (1, 2)),
                    zorder=6)
        mark(ax, reference, BLUE, "x* = " + pair(reference), offset=(12, 12))
        if s.delta and inside(s.x_tilde, window):
            mark(ax, s.x_tilde, RED, "x̃ = " + pair(s.x_tilde), offset=(12, -22))
        handles = [ax.plot([], [], color=LINE_COLORS[i], linewidth=2.2, label=f"E{'₁₂'[i]}")[0] for i in range(2)]
        handles.append(ax.plot([], [], color=RED, linewidth=1.6, linestyle=(0, (5, 3)), label=get_text("lab.lin.legend.perturbed"))[0])
        ax.legend(handles=handles, loc="upper right", frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK, handlelength=2.6,
                  borderaxespad=0.3)

    # ------------------------------------------------------------------ the panel
    @staticmethod
    def equations(sheet: Sheet, rows, names=("E₁", "E₂"), y: float = 22.0, size: float = 13.5) -> float:
        for i, row in enumerate(rows):
            sheet.text(8, y, names[i], LINE_COLORS[i], 11.5, "bold")
            sheet.text(8 + text_width(names[i], 11.5) + 12, y, equation_text(*row), WHITE, size)
            y += 30
        return y

    def understand_panel(self, sheet: Sheet, s: Understand) -> None:
        y = self.equations(sheet, self.rows(s))
        sheet.text(8, y + 12, get_text("lab.lin.panel.solution"), GREY, 10)
        sheet.text(8, y + 38, f"x = {num(s.x[0])},   y = {num(s.x[1])}", BLUE, 14.5, "bold")
        y += 60
        sheet.row(8, y, [Grid("A", table(s.A), "A ="), Grid("b", column(s.b), "b =")], 11.5)

    def elimination_panel(self, sheet: Sheet, s: Elimination) -> None:
        moving = s.phase > 0 or s.step >= 1
        y = sheet.row(8, 18, [Grid("A", table(s.A), "A ="), Grid("b", column(s.b), "b =")], 11.5) + 14
        y = self.equations(sheet, s.rows, ("E₁", "E₂" if not moving else "E₂′"), y=y)
        operation = f"E₂ ← E₂ − {num(s.multiplier)}·E₁"
        if not moving:
            sheet.text(8, y + 12, get_text("lab.lin.panel.multiplier", m=num(s.multiplier)), GREY, 10.5)
            return
        sheet.text(8, y + 12, operation if s.step >= 1 else f"E₂′ = E₂ − α·E₁,   α = {s.alpha:.3f} → {num(s.multiplier)}",
                   GOLD, 11.5, "bold")
        y += 46
        u22, c2 = s.rows[1, 1], s.rows[1, 2]
        if s.step >= 2:
            sheet.text(8, y, f"y = {num(c2)} / {num(u22)} = {num(s.solution[1])}", YELLOW if s.step == 2 else WHITE, 12.5)
            y += 30
        if s.step >= 3:
            a11, a12, c1 = s.rows[0]
            sheet.text(8, y, f"x = ({num(c1)} − {num(a12)}·{num(s.solution[1])}) / {num(a11)} = {num(s.solution[0])}", YELLOW, 12.5)

    def lu_panel(self, sheet: Sheet, s: Factored, hovered) -> None:
        sheet.text(8, 16, "PA = LU", WHITE, 12.5, "bold")
        y = sheet.row(8, 34, [Grid("A", table(s.A), "A ="), Grid("b", column(s.b), "b =")], 11.5) + 10
        if s.L is None:
            sheet.paragraph(8, y + 8, get_text("lab.lin.panel.lu_start"))
            return
        swapped = not np.array_equal(s.P, np.eye(2))
        if swapped:
            y = sheet.row(8, y, [Grid("P", table(s.P), "P =")], 11.5) + 2
            y = sheet.paragraph(8, y + 6, get_text("lab.lin.panel.swap"), GREY, 10) + 2
        else:
            y = sheet.paragraph(8, y + 8, get_text("lab.lin.panel.no_swap"), GREY, 10) + 2
        quiet_l, quiet_u = s.step == 3, s.step == 2             # the factor of the action under way stands out
        lower = Grid("L", table(s.L), "L =", GREY if quiet_l else (lambda i, j: GOLD if i > j else (WHITE if i == j else DARK_GREY)))
        upper = Grid("U", table(s.U), "U =", GREY if quiet_u else (lambda i, j: WHITE if j >= i else DARK_GREY))
        y = sheet.row(8, y, [lower, upper], 11.5) + 10
        items = []
        if s.y is not None:
            items.append(Grid("y", column(s.y), "Ly = Pb:  y =", YELLOW if s.step == 2 else WHITE))
        if s.x is not None:
            items.append(Grid("x", column(s.x), "Ux = y:  x =", BLUE))
        if items:
            y = sheet.row(8, y, items, 11.5) + 12
        if s.step >= 3:
            sheet.text(8, y + 4, get_text("lab.lin.panel.reused" if s.solved > 1 else "lab.lin.panel.available"), TEAL, 10)

    def cholesky_panel(self, sheet: Sheet, s: Factored, hovered) -> None:
        cell = hovered if isinstance(hovered, tuple) and len(hovered) == 3 and hovered[0] in ("A", "L", "Lt") else None
        mirror = {"A": "A", "L": "Lt", "Lt": "L"}

        def marks(name: str) -> frozenset:
            found = set()
            if name == "A" and s.step == 0 and s.phase == 0:
                found |= {(0, 1), (1, 0)}                       # the symmetric pair, before anything else
            if cell is not None and cell[0] == name:
                found.add((cell[1], cell[2]))
            if cell is not None and mirror[cell[0]] == name:
                found.add((cell[2], cell[1]))
            return frozenset(found)
        sheet.text(8, 16, "A = LLᵀ", WHITE, 12.5, "bold")
        y = sheet.row(8, 34, [Grid("A", table(s.A), "A =", marked=marks("A")), Grid("b", column(s.b), "b =")], 11.5) + 6
        y = sheet.paragraph(8, y + 8, get_text("lab.lin.panel.symmetric", a=num(s.A[0, 1])), TEAL, 10) + 4
        if s.L is None:
            sheet.paragraph(8, y + 6, get_text("lab.lin.panel.cholesky_start"))
            return
        shown = len(ENTRIES) if s.step >= 1 else s.phase
        hidden = frozenset(ENTRIES[shown:])
        newest = ENTRIES[shown - 1] if s.step == 0 else None

        def ink(i: int, j: int) -> str:
            if j > i:
                return DARK_GREY
            return YELLOW if (i, j) == newest else WHITE
        items = [Grid("L", table(s.L), "L =", ink, marks("L"), hidden)]
        if s.step >= 1:                                         # the second factor is the first one, mirrored
            items.append(Grid("Lt", table(s.U), "Lᵀ =", lambda i, j: WHITE if i <= j else DARK_GREY, marks("Lt")))
        y = sheet.row(8, y, items, 11.5) + 8
        if s.step == 0:
            i, j = newest
            a, L = s.A, s.L
            text = {(0, 0): f"l₁₁ = √a₁₁ = √{num(a[0, 0])} = {num(L[0, 0])}",
                    (1, 0): f"l₂₁ = a₂₁ / l₁₁ = {num(a[1, 0])} / {num(L[0, 0])} = {num(L[1, 0])}",
                    (1, 1): f"l₂₂ = √(a₂₂ − l₂₁²) = √{num(a[1, 1] - L[1, 0] ** 2)} = {num(L[1, 1])}"}[(i, j)]
            sheet.text(8, y + 8, text, YELLOW, 11.5)
            return
        y = sheet.paragraph(8, y + 6, get_text("lab.lin.panel.definite", d1=num(s.L[0, 0] ** 2), d2=num(s.L[1, 1] ** 2)), TEAL, 10)
        items = []
        if s.y is not None:
            items.append(Grid("y", column(s.y), "Ly = b:  y =", YELLOW if s.step == 2 else WHITE))
        if s.x is not None:
            items.append(Grid("x", column(s.x), "Lᵀx = y:  x =", BLUE))
        if items:
            y = sheet.row(8, y, items, 11.5) + 10
        if s.step >= 3:
            sheet.text(8, y + 4, get_text("lab.lin.panel.reused" if s.solved > 1 else "lab.lin.panel.available"), TEAL, 10)

    @staticmethod
    def iterative_panel(sheet: Sheet, s: Iterative) -> None:
        """The computation, step by step, from the iterates of the core: x(k+1) = x(k) + alpha_k p(k)."""
        sheet.text(8, 16, "x⁽ᵏ⁺¹⁾ = x⁽ᵏ⁾ + αₖ p⁽ᵏ⁾", WHITE, 12.5, "bold")
        y = sheet.row(8, 34, [Grid("A", table(s.A), "A ="), Grid("b", column(s.b), "b =")], 11.5) + 12
        x0 = np.array(s.x0)
        r0 = s.b - s.A @ x0
        sheet.text(8, y, f"r⁽⁰⁾ = b − A x⁽⁰⁾ = {pair(r0)} = p⁽⁰⁾", WHITE, 12)
        y += 28
        if s.last == 0:
            sheet.paragraph(8, y + 4, get_text("lab.lin.panel.cg_none"), TEAL, 10)
            return
        if s.step == 0:
            sheet.paragraph(8, y + 4, get_text("lab.lin.panel.cg_start"))
            return
        x1 = s.iterates[1]
        alpha = float((x1 - x0) @ r0 / (r0 @ r0))
        sheet.text(8, y, f"α₀ = {num(alpha)}:  x⁽¹⁾ = {pair(x1)}", YELLOW if s.step == 1 else WHITE, 12)
        y += 28
        if s.step >= 2 and s.last >= 2:
            x2 = s.iterates[2]
            check = float((s.A @ (x1 - x0)) @ (x2 - x1))
            sheet.text(8, y, f"(A Δx⁽⁰⁾)ᵀ Δx⁽¹⁾ = {num(check)}", TEAL, 12)
            y = sheet.paragraph(8, y + 22, get_text("lab.lin.panel.cg_conjugate"), TEAL, 10) + 6
            sheet.text(8, y + 6, f"x⁽²⁾ = {pair(x2)}", YELLOW if s.step == 2 else BLUE, 12.5, "bold")
            y += 36
        elif s.step >= 2:
            y = sheet.paragraph(8, y + 4, get_text("lab.lin.panel.cg_one"), TEAL, 10) + 6
        if s.ended:
            y = sheet.paragraph(8, y + 6, get_text("lab.lin.panel.cg_descent", k=len(s.descent) - 1), SLATE, 10) + 4
            sheet.paragraph(8, y + 4, get_text("lab.lin.panel.cg_jacobi"), GREY, 9.5)

    def assess_panel(self, sheet: Sheet, s: Assess) -> None:
        y = 18.0
        for metric, color in zip(self.metrics(s), (WHITE, RED, BLUE), strict=True):
            sheet.text(8, y, metric.title, GREY, 9.5)
            sheet.text(sheet.width - 8, y, metric.value, color, 14, "bold", ha="right")
            y += 30
        y = sheet.paragraph(8, y + 8, get_text("lab.lin.panel.reference", x=pair(REFERENCE)), BLUE, 10) + 4
        y = sheet.row(8, y, [Grid("A", table(s.A), "A =", digits=6), Grid("b", column(s.b), "b =", digits=6)], 11.5) + 10
        y = sheet.row(8, y, [Grid("bt", column(s.b + s.db), "b + Δb =", RED, digits=6),
                             Grid("xt", column(s.x_tilde), "x̃ =", RED, digits=5)], 11.5) + 14
        sheet.paragraph(8, y, get_text("lab.lin.panel.direction"), size=9.5)

    # ------------------------------------------------------------------ reading
    def lead(self, s) -> str:
        return get_text(f"lab.lin.lead.{s.method or s.stage}")

    def metrics_in_figure(self, s) -> bool:
        """The conditioning panel already carries the three sensitivity measures."""
        return s.stage == "assess"

    def metrics(self, s) -> list[Metric]:
        if s.stage == "understand":                                 # the solution is on the plot and in the panel
            return []
        if s.stage == "assess":
            return [Metric(get_text("lab.lin.metric.data"), percent(s.data_change), "plain", get_text("lab.lin.metric.data_tip")),
                    Metric(get_text("lab.lin.metric.change"), percent(s.solution_change), "error" if s.delta else "plain",
                           get_text("lab.lin.metric.change_tip")),
                    Metric(get_text("lab.lin.metric.kappa"), num(s.kappa), "accent", get_text("lab.lin.metric.kappa_tip"))]
        if s.method == "elimination":
            if s.step == 0 and s.phase == 0:
                return []
            items = [Metric(f"E₂ ← E₂ − {num(s.alpha, 3)}·E₁", equation_text(*s.rows[1]), "accent", get_text("lab.lin.metric.row_tip"),
                            LINE_COLORS[1])]
            if s.step >= 2:
                items.append(Metric("y", num(s.solution[1]), "plain"))
            if s.step >= 3:
                items.append(Metric("x", num(s.solution[0]), "plain"))
            return items
        if s.method == "cg":
            if s.step == 0:
                return []
            items = [Metric(get_text("lab.lin.metric.cg_step"), get_text("lab.lin.metric.cg_step_value", k=s.shown, last=s.last)),
                     Metric(get_text("lab.lin.metric.cg_residual"), num(s.residuals[s.shown], 3), "accent",
                            get_text("lab.lin.metric.cg_residual_tip"), BLUE)]
            if s.ended:
                items += [Metric(get_text("lab.lin.metric.factorizations"), "0", "plain", get_text("lab.lin.metric.cg_factorizations_tip")),
                          Metric(get_text("lab.lin.metric.solved"), str(s.solved), "plain", get_text("lab.lin.metric.cg_solved_tip")),
                          Metric(get_text("lab.lin.metric.cg_descent"), str(len(s.descent) - 1), "plain",
                                 get_text("lab.lin.metric.cg_descent_tip"), SLATE)]
            return items
        if s.L is None or (s.step == 0 and s.method == "cholesky"):
            return []
        items = [Metric(get_text("lab.lin.metric.factorizations"), str(s.factorizations), "plain",
                        get_text("lab.lin.metric.factorizations_tip")),
                 Metric(get_text("lab.lin.metric.solved"), str(s.solved), "plain", get_text("lab.lin.metric.solved_tip"))]
        return items

    def note(self, s) -> str:
        if s.stage == "understand":
            return get_text("lab.lin.note.understand")
        if s.stage == "assess":
            if s.delta == 0:
                return get_text("lab.lin.note.no_change")
            key = "lab.lin.note.sensitive" if s.solution_change >= 10 * s.data_change else "lab.lin.note.mild"
            return get_text(key, data=percent(s.data_change), change=percent(s.solution_change))
        if s.method == "elimination":
            if s.step == 0 and s.phase == 0:
                return get_text("lab.lin.note.elimination.0", m=num(s.multiplier))
            if s.step <= 1:
                return get_text("lab.lin.note.elimination.1")
            return get_text(f"lab.lin.note.elimination.{s.step}", y=num(s.solution[1]), x=num(s.solution[0]))
        if s.method == "cg":
            if s.last == 0:
                return get_text("lab.lin.note.cg.none")
            if s.ended and s.solved > 1:
                return get_text("lab.lin.note.cg.again")
            if s.step >= 2 and s.last == 1:
                return get_text("lab.lin.note.cg.one")
            return get_text(f"lab.lin.note.cg.{s.step}", k=len(s.descent) - 1)
        if s.method == "cholesky" and s.step == 0 and s.phase:
            return get_text(f"lab.lin.note.cholesky.entry.{s.phase}")
        if s.step >= 3 and s.solved > 1:
            return get_text("lab.lin.note.reuse")
        if s.swapped and s.step in (0, 1):
            return get_text(f"lab.lin.note.swapped.{s.step}")
        return get_text(f"lab.lin.note.{s.method}.{s.step}")

    def caption(self, s) -> str:
        return get_text("lab.lin.caption.assess") if s.stage == "assess" else ""

    def outside(self, s) -> str:
        """A solution beyond the window, said on the plot (never clipped in silence)."""
        if s.stage == "assess":
            if s.delta and not inside(s.x_tilde, s.window):
                return get_text("lab.lin.alert.perturbed", x=pair(s.x_tilde))
            return ""
        point = s.x if s.stage == "understand" else (s.crossing if s.method == "elimination" else s.x)
        if point is not None and not inside(point, s.window):
            return get_text("lab.lin.alert.solution", x=pair(point))
        return ""

    def framing(self, s) -> str:
        """The scale of a window fitted to the solution, said on the plot."""
        if s.stage != "assess" or not s.fit:
            return ""
        if s.zoom > 1:
            return get_text("lab.lin.notice.closer", factor=f"{s.zoom:g}")
        if s.zoom < 1:
            return get_text("lab.lin.notice.wider", factor=f"{1 / s.zoom:g}")
        return get_text("lab.lin.notice.same")
