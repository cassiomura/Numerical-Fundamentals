# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2, Roots of equations: its laboratories, without Qt (explorers/lab.py).

- RootsLab, the Overview: f(x) = x^3 - 2x - 5, one method at a time on one large picture (Newton's tangents to f, or
  the fixed-point iteration of phi_1(x) = cbrt(2x + 5) between y = phi(x) and y = x); the start dragged on it; one
  step played in three short stages (Newton: to the curve, the tangent, its crossing; fixed point: vertically to
  phi, horizontally to the diagonal, the next input), or every step to the end; both methods side by side, from the
  same start and with the same residual test |f(x_k)| < 10^-8, on demand.
- FixedPointLab, fundamentals 1: four rewritings x = phi(x) of the same equation (phi_1, phi_2, the slope frozen at x0,
  Newton's phi), the cobweb and the error |x_k - r|; the interval [2, 3] of the guarantee for phi_1 on demand.
- NewtonLab, fundamentals 2: Newton on three functions (the Overview's cubic, cos x, x^3 - 2x + 2): convergence, a
  large step, another root, a horizontal tangent, a cycle; the table of e_k and e_(k+1)/e_k^2.

Every iterate comes from the readable cores of roots.py (fixed_point_iteration, newton_phi, newton_iteration). What
ends a run is read here, never forced: the residual test met, the limit of iterations, a zero derivative (the core's
division raises), an overflow of the double range, or an exact repetition x_(k+2) = x_k (from there the sequence
repeats forever). The roots used as references come from closed forms: Cardano's formula for the cubics, pi/2 + j pi
for cos x. Numbers keep the decimal point in every language.
"""
import math
from dataclasses import dataclass
from typing import Callable

from numerical_fundamentals import roots
from numerical_fundamentals.explorers.base import Control, nearest, number, sci
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn, short, sub
from numerical_fundamentals.explorers.lab import LINK, Action, Lab, Metric, Table, box, fitted, lab_axes, legend, page_link
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, RED, SLATE, TEAL, WHITE, YELLOW

TOLERANCE = 1e-8                    # the residual test of every laboratory: |f(x_k)| < 10^-8
LIMIT = 50                          # iterations: the cores' default limit
CURVE_SAMPLES = 601
STACK_WIDTH = 760                   # pixels: narrower, the two panels are stacked
OVERVIEW_STACK_WIDTH = 540          # the Overview's comparison: narrower, its two pictures are stacked
EPS = 2.0 ** -52

def cardano(p: float, q: float) -> float:
    """The real root of x^3 + p x + q = 0 when it has only one (q^2/4 + p^3/27 > 0), in closed form."""
    d = math.sqrt(q * q / 4 + p ** 3 / 27)
    return math.cbrt(-q / 2 + d) + math.cbrt(-q / 2 - d)

# ------------------------------------------------------------------------------
# The equations
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Equation:
    key: str
    f: Callable[[float], float]
    df: Callable[[float], float]
    d2f: Callable[[float], float]
    root_near: Callable[[float], float]     # the exact root closest to a point (a closed form)
    formula: str                            # f(x) as mathtext
    text: str                               # f(x) as plain text
    reach: float                            # iterates farther than this from the window's centre are marked, not drawn
    span: tuple[float, float]               # the x0 values offered
    least: float                            # the narrowest window, so that the curve keeps its shape

def cubic(x: float) -> float:
    return x ** 3 - 2 * x - 5

def cubic_slope(x: float) -> float:
    return 3 * x ** 2 - 2

def cubic_curvature(x: float) -> float:
    return 6 * x

def cycling(x: float) -> float:
    return x ** 3 - 2 * x + 2

def cosine(x: float) -> float:
    return math.cos(x)

def cosine_slope(x: float) -> float:
    return -math.sin(x)

def cosine_curvature(x: float) -> float:
    return -math.cos(x)

ROOT = cardano(-2.0, -5.0)                  # 2.0945514815423265

EQUATIONS = {item.key: item for item in (
    Equation("cubic", cubic, cubic_slope, cubic_curvature, lambda x: ROOT, r"x^3 - 2x - 5", "x³ − 2x − 5", 10.0, (-3.0, 4.0), 1.1),
    Equation("cos", cosine, cosine_slope, cosine_curvature, lambda x: (math.floor(x / math.pi) + 0.5) * math.pi,
             r"\cos x", "cos x", 26.0, (0.0, 6.2), 3.2),
    Equation("cycle", cycling, cubic_slope, cubic_curvature, lambda x: cardano(-2.0, 2.0), r"x^3 - 2x + 2", "x³ − 2x + 2", 10.0,
             (-3.0, 3.0), 2.6),
)}

def starts(equation: Equation) -> tuple[float, ...]:
    low, high = equation.span
    return tuple(round(low + i / 10, 1) for i in range(round((high - low) * 10) + 1))

# ------------------------------------------------------------------------------
# One run of a core, and how it ended
# ------------------------------------------------------------------------------
class Recorded:
    """phi with a record of its values: the iterates computed before a core stops with an exception."""

    def __init__(self, phi: Callable[[float], float]):
        self.phi = phi
        self.values: list[float] = []

    def __call__(self, x: float) -> float:
        y = self.phi(x)
        self.values.append(y)
        return y

@dataclass(frozen=True)
class Run:
    iterates: tuple[float, ...]             # x_0, x_1, ...: what the core computed
    residuals: tuple[float, ...]            # |f(x_k)| (inf when f(x_k) overflows)
    stop: str                               # "met", "limit", "flat" (f'(x_k) = 0), "overflow" or "cycle"

    @property
    def last(self) -> int:
        return len(self.iterates) - 1

    @property
    def met(self) -> bool:
        return self.stop == "met"

def residual(f: Callable[[float], float], x: float) -> float:
    try:
        return abs(f(x))
    except OverflowError:
        return math.inf

def first_repetition(iterates: list[float]) -> int | None:
    """The first k >= 2 with x_k = x_(k-2) exactly (and x_k != x_(k-1)): a cycle of two, repeated forever."""
    for k in range(2, len(iterates)):
        if iterates[k] == iterates[k - 2] and iterates[k] != iterates[k - 1]:
            return k
    return None

def iterate(phi: Callable[[float], float], f: Callable[[float], float], x0: float) -> Run:
    """roots.fixed_point_iteration with the residual test of the chapter, its ending read from what happened."""
    recorded = Recorded(phi)
    failure = None
    try:
        iterates = roots.fixed_point_iteration(recorded, f, x0, TOLERANCE, LIMIT)
    except ZeroDivisionError:
        iterates, failure = [x0] + recorded.values, "flat"
    except OverflowError:
        iterates, failure = [x0] + recorded.values, "overflow"
    for k, x in enumerate(iterates):
        if not math.isfinite(x):
            iterates, failure = iterates[:k], "overflow"
            break
    repeated = first_repetition(iterates)
    if failure is None and repeated is not None:
        iterates, failure = iterates[:repeated + 1], "cycle"
    residuals = tuple(residual(f, x) for x in iterates)
    if failure is not None:
        stop = failure
    elif residuals[-1] < TOLERANCE:
        stop = "met"
    else:
        stop = "limit"
    return Run(tuple(iterates), residuals, stop)

def newton_run(equation: Equation, x0: float) -> Run:
    """Newton = the fixed-point iteration of phi_N (roots.newton_iteration, with phi_N recorded)."""
    return iterate(roots.newton_phi(equation.f, equation.df), equation.f, x0)

def phi_cbrt(x: float) -> float:
    return math.cbrt(2 * x + 5)

def phi_cube(x: float) -> float:
    return (x ** 3 - 5) / 2

def frozen_phi(equation: Equation, x0: float) -> Callable[[float], float]:
    """x - f(x)/f'(x0): Newton with the slope of the first tangent kept (the modified Newton of Humes' exercises)."""
    slope = equation.df(x0)

    def phi(x: float) -> float:
        return x - equation.f(x) / slope
    return phi

# ------------------------------------------------------------------------------
# Drawing helpers
# ------------------------------------------------------------------------------
def x_window(points: list[float], centre: float, reach: float, least: float) -> tuple[float, float]:
    """A window that holds every point within `reach` of the centre (the root), with a margin, and is at least `least`
    wide (widened about its middle)."""
    low, high = fitted([x for x in points if abs(x - centre) <= reach], 0.1)
    if high - low < least:
        middle = (low + high) / 2
        low, high = middle - least / 2, middle + least / 2
    return low, high

def outside_marks(ax, xs: list[tuple[int, float]], window: tuple[float, float], y: float, color: str) -> None:
    """A small triangle on the edge of the window, at height y, for each iterate beyond it."""
    for _k, x in xs:
        if x < window[0]:
            ax.scatter([window[0]], [y], marker="<", s=70, color=color, zorder=9, clip_on=False, linewidths=0)
        elif x > window[1]:
            ax.scatter([window[1]], [y], marker=">", s=70, color=color, zorder=9, clip_on=False, linewidths=0)

def beyond(iterates: tuple[float, ...], window: tuple[float, float], upto: int) -> list[tuple[int, float]]:
    return [(k, x) for k, x in enumerate(iterates[:upto + 1]) if not window[0] <= x <= window[1]]

def alert_text(points: list[tuple[int, float]]) -> str:
    if not points:
        return ""
    k, x = points[0]
    text = get_text("lab.roots.alert", k=sub(k), x=drawn(x, 4))
    return text + (get_text("lab.roots.alert_more", count=len(points) - 1) if len(points) > 1 else "")

def cobweb(ax, phi_values: list[tuple[float, float]], color: str, chosen: int | None = None) -> None:
    """The path x_k -> (x_k, phi(x_k)) -> (x_(k+1), x_(k+1)): vertical to y = phi(x), horizontal to y = x."""
    for k, (x, y) in enumerate(phi_values):
        mine = k == chosen
        ax.plot([x, x], [x, y], color=YELLOW if mine else color, linewidth=1.8 if mine else 1.3, zorder=4)
        ax.plot([x, y], [y, y], color=YELLOW if mine else color, linewidth=1.8 if mine else 1.3, zorder=4)

def tangent_path(ax, f: Callable[[float], float], iterates: tuple[float, ...], upto: int, color: str,
                 chosen: int | None = None) -> None:
    """Each tangent from (x_k, f(x_k)) to (x_(k+1), 0), and the dotted return to the curve at x_(k+1)."""
    for k in range(upto):
        x, x_next = iterates[k], iterates[k + 1]
        mine = k == chosen
        ax.plot([x, x_next], [f(x), 0.0], color=YELLOW if mine else color, linewidth=1.9 if mine else 1.4, zorder=4)
        ax.plot([x_next, x_next], [0.0, residual_signed(f, x_next)], color=YELLOW if mine else color, linewidth=1.0,
                linestyle=(0, (2, 2)), zorder=3)

def residual_signed(f: Callable[[float], float], x: float) -> float:
    try:
        return f(x)
    except OverflowError:
        return math.copysign(math.inf, x)

def flat_tangent(ax, f: Callable[[float], float], x: float, window: tuple[float, float]) -> None:
    """f'(x_k) = 0: the horizontal tangent never meets the axis; drawn dashed in red, no next iterate."""
    ax.plot(list(window), [f(x), f(x)], color=RED, linewidth=1.6, linestyle=(0, (5, 3)), zorder=5)
    ax.scatter([x], [f(x)], s=90, facecolors="none", edgecolors=RED, linewidths=1.6, zorder=8)
    ax.annotate(get_text("lab.newton.flat_mark"), (x, f(x)), xytext=(0, -16), textcoords="offset points", ha="center", va="top",
                color=RED, fontsize=9.5, zorder=10)

def panel_boxes(figure, top: float = 46, bottom: float = 30, gap: float = 46,
                stack: float = STACK_WIDTH) -> list[tuple[float, float, float, float]]:
    """Two panels side by side, or stacked in a narrow figure (the first on top)."""
    width = figure.get_figwidth() * figure.dpi
    if width >= stack:
        left, low, total, height = box(figure, top=top, bottom=bottom, left=52, right=14)
        share = gap / width
        half = (total - share) / 2
        return [(left, low, half, height), (left + half + share, low, half, height)]
    upper = box(figure, top=top, bottom=bottom, left=52, right=14, gap=gap + 10, share=0.5)
    lower = box(figure, top=top, bottom=bottom, left=52, right=14, gap=gap + 10, share=0.5, lower=True)
    return [upper, lower]

def x_text(k: int, x: float) -> str:
    return f"x{sub(k)} = {drawn(x, 6) if abs(x) < 1e4 else drawn(x, 3)}"

# ------------------------------------------------------------------------------
# The Overview: one method at a time, one step at a time
# ------------------------------------------------------------------------------
METHODS = ("fixed", "newton")
METHOD_COLORS = {"fixed": GOLD, "newton": BLUE}
X_WINDOW = (-2.6, 3.6)              # the abscissae of both pictures at scale 1: fixed, so that a dragged start stays under the mouse
DRAG = (-2.5, 3.5)                  # the starts a drag reaches, to the hundredth
START = 3.0                         # the first start: far enough from r = 2.0946 for the first steps to be seen
STAGES = 3                          # the stages of one step (phase 1, 2, 3; phase 0: at rest)
MAX_STOPS = 4 * LIMIT + 1            # the slider's longest walk: four stops for each of the most iterations
ZOOM, ZOOMS = 10, 3                 # the window narrows by factors of 10 (at most 1000 times) when the steps get short
FIT = 0.06                          # the share of the window kept free at its edges when choosing the scale
TINY = 1 / 400                      # a step shorter than this share of the window is shown whole (its stages are invisible)
GRAB_RADIUS = 22                    # pixels around the start's handle

def clip(p: tuple[float, float], q: tuple[float, float], xlim: tuple[float, float],
         ylim: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """The part of the segment pq inside the window (Liang-Barsky), or None when none of it is."""
    (x0, y0), (x1, y1) = p, q
    if not all(math.isfinite(v) for v in (x0, y0, x1, y1)):
        return None
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0 - xlim[0]), (dx, xlim[1] - x0), (-dy, y0 - ylim[0]), (dy, ylim[1] - y0)):
        if pk == 0:
            if qk < 0:
                return None
            continue
        t = qk / pk
        if pk < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
    if t0 > t1:
        return None
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)

def arrow(ax, p, q, color: str, width: float = 2.0, alpha: float = 1.0, head: bool = True, dotted: bool = False) -> None:
    """A move of the construction from p to q, cut at the window's edge (where the head then points out of it)."""
    part = clip(p, q, ax.get_xlim(), ax.get_ylim())
    if part is None or part[0] == part[1]:
        return
    ax.annotate("", xy=part[1], xytext=part[0], zorder=6,
                arrowprops={"arrowstyle": "-|>" if head else "-", "color": color, "lw": width, "alpha": alpha, "shrinkA": 0,
                            "shrinkB": 3 if head else 0, "mutation_scale": 15, "linestyle": (0, (2, 2)) if dotted else "-"})

def edge_marks(ax, points: list[tuple[float, float]], color: str) -> None:
    """A triangle on the window's edge for each point beyond it, pointing towards it."""
    (xlo, xhi), (ylo, yhi) = ax.get_xlim(), ax.get_ylim()
    for x, y in points:
        if xlo <= x <= xhi and ylo <= y <= yhi:
            continue
        cy = min(max(y, ylo), yhi) if math.isfinite(y) else (yhi if y > 0 else ylo)
        marker = "<" if x < xlo else ">" if x > xhi else "^" if y > yhi else "v"
        ax.scatter([min(max(x, xlo), xhi)], [cy], marker=marker, s=80, color=color, zorder=9, clip_on=False, linewidths=0)

def pair_text(a: float, b: float) -> tuple[str, str]:
    """a and b with as many decimals as the step between them needs (2 to 10): few digits first, more as the steps shrink."""
    if max(abs(a), abs(b)) >= 1e4:
        return drawn(a, 4), drawn(b, 4)
    digits = 2 if a == b else min(max(2, math.ceil(-math.log10(abs(b - a)))), 10)
    while digits < 10 and f"{a:.{digits}f}" == f"{b:.{digits}f}":
        digits += 1
    return f"{a:.{digits}f}", f"{b:.{digits}f}"

def framing(run: Run, k: int) -> tuple[int, tuple[float, float]]:
    """The scale and the window of the step from x_k (of x_k alone at the end): X_WINDOW at scale 1; ZOOM^level times
    narrower, centred on x_k, x_(k+1) and r, at the largest level that still holds the three away from its edges."""
    points = [x for x in run.iterates[k:k + 2] if math.isfinite(x)] + [ROOT]
    low, high = min(points), max(points)
    span = X_WINDOW[1] - X_WINDOW[0]
    level = 0
    while level < ZOOMS and high - low <= (1 - 2 * FIT) * span / ZOOM ** (level + 1):
        level += 1
    if level == 0:
        return 0, X_WINDOW
    centre, half = (low + high) / 2, span / ZOOM ** level / 2
    return level, (centre - half, centre + half)

@dataclass(frozen=True)
class StepState:
    method: str                         # "fixed" or "newton": the picture shown
    x0: float
    k: int                              # the current method's accepted iterations: x_k is the current guess
    phase: int                          # 0 at rest; 1, 2, 3: the stages of the step from x_k to x_(k+1)
    index: int                          # the slider's position: where (k, phase) stands among the stops of the run
    count: int                          # how many stops the run has
    compare: bool                       # both methods side by side, their whole runs
    fixed: Run
    newton: Run
    level: int                          # the scale: the window is ZOOM^level times narrower than X_WINDOW
    window: tuple[float, float]
    f_window: tuple[float, float]       # Newton's ordinates (f), at this scale
    xs: tuple[float, ...]               # drawing samples (not iterates)

    @property
    def run(self) -> Run:
        return self.newton if self.method == "newton" else self.fixed

    @property
    def ended(self) -> bool:
        return self.phase == 0 and self.k >= self.run.last

    @property
    def tiny(self) -> bool:
        """The step from x_k shorter than TINY of the window: too short to be seen in stages."""
        it = self.run.iterates
        return self.k + 1 < len(it) and abs(it[self.k + 1] - it[self.k]) < TINY * (self.window[1] - self.window[0])

class RootsLab(Lab):
    """One method at a time on x^3 - 2x - 5 = 0: drag the start, play a step in stages, compare when wanted."""

    def __init__(self):
        names = tuple(get_text(f"lab.roots.method.{m}") for m in METHODS)
        self.controls = (
            Control("method", "", METHODS, METHODS.index("newton"), names=names, tip=get_text("lab.roots.method_tip")),
            Control("pos", get_text("lab.roots.scrub"), tuple(range(MAX_STOPS)), 0, lambda value: "",
                    visible=lambda settings: not settings["compare"], tip=get_text("lab.roots.scrub_tip"), below=True))
        self.actions = (Action("play", get_text("lab.roots.play"), get_text("lab.roots.play_tip"), motion="run",
                               playing_label=get_text("lab.roots.pause"), primary=True),
                        Action("compare", get_text("lab.roots.compare"), get_text("lab.roots.compare_tip"), toggle=True, top=True),
                        page_link())
        self.data = {"x0": START, "pos_fixed": 0, "pos_newton": 0, "compare": False}
        self.height = 300
        self.commands_below = True
        self.restore = False
        self.frame_ms = 450
        self.runs: dict[float, tuple[Run, Run]] = {}
        self.stop_cache: dict[tuple[float, str], tuple[tuple[int, int], ...]] = {}
        self.samples: dict[tuple[float, float], tuple[tuple[float, ...], tuple[float, float]]] = {}

    def height_for(self, width: int) -> int:
        return self.height if width >= OVERVIEW_STACK_WIDTH else 2 * 230

    @property
    def equation(self) -> Equation:
        return EQUATIONS["cubic"]

    def pair(self, x0: float) -> tuple[Run, Run]:
        if x0 not in self.runs:
            self.runs[x0] = (iterate(phi_cbrt, cubic, x0), newton_run(self.equation, x0))
        return self.runs[x0]

    def sampled(self, window: tuple[float, float]) -> tuple[tuple[float, ...], tuple[float, float]]:
        """The drawing samples of the window, and the ordinates of f there."""
        if window not in self.samples:
            low, high = window
            xs = tuple(low + i * (high - low) / (CURVE_SAMPLES - 1) for i in range(CURVE_SAMPLES))
            self.samples[window] = (xs, fitted([cubic(x) for x in xs] + [0.0], 0.06))
        return self.samples[window]

    def stops(self, x0: float, method: str) -> tuple[tuple[int, int], ...]:
        """What the slider walks through, as (k, phase): x_0, then for each iteration its three stages (to the curve, the
        tangent or the move to the diagonal, the next guess) and the rest at x_(k+1). A step too short to be seen in
        stages (under TINY of its window) is one stop."""
        key = (x0, method)
        if key not in self.stop_cache:
            run = self.pair(x0)[1 if method == "newton" else 0]
            found = [(0, 0)]
            for k in range(run.last):
                window = X_WINDOW if k == 0 else framing(run, k)[1]
                if abs(run.iterates[k + 1] - run.iterates[k]) < TINY * (window[1] - window[0]):
                    found.append((k + 1, 0))
                else:
                    found += [(k, 1), (k, 2), (k, 3), (k + 1, 0)]
            self.stop_cache[key] = tuple(found)
        return self.stop_cache[key]

    def state(self, settings: dict) -> StepState:
        fixed, newton = self.pair(settings["x0"])
        method, compare = settings["method"], settings["compare"]
        run = newton if method == "newton" else fixed
        stops = self.stops(settings["x0"], method)
        index = max(0, min(settings["pos"], len(stops) - 1))
        k, phase = stops[index]
        level, window = (0, X_WINDOW) if compare or k == 0 else framing(run, k)    # the start's window stays still
        xs, f_window = self.sampled(window)
        return StepState(method, settings["x0"], k, 0 if compare else phase, index, len(stops), compare, fixed, newton, level, window,
                         f_window, xs)

    # ------------------------------------------------------------------ commands and frames
    def start(self, settings: dict, x0: float) -> dict:
        """A new start: both paths begin again, and the picture shows the whole first step at once (its third stage)."""
        x0 = round(min(max(x0, DRAG[0]), DRAG[1]), 2)
        settings = settings | {"x0": x0}
        for method in METHODS:
            first = (0, STAGES)
            stops = self.stops(x0, method)
            where = stops.index(first) if first in stops else 0
            settings = settings | {f"pos_{method}": where}
        return settings | {"pos": settings[f"pos_{settings['method']}"]}

    def adjust(self, settings: dict, key: str, old) -> dict:
        """Each method keeps its own position on its run when the reader goes to the other one and back."""
        if key != "method":
            return settings
        return settings | {f"pos_{old}": settings["pos"], "pos": settings[f"pos_{settings['method']}"]}

    def limit(self, key: str, settings: dict) -> int | None:
        return len(self.stops(settings["x0"], settings["method"])) - 1 if key == "pos" else None

    def advance(self, s: StepState, settings: dict) -> dict | None:
        if s.compare or s.index >= s.count - 1:
            return None
        return settings | {"pos": s.index + 1}

    def rewind(self, key: str, s: StepState, settings: dict) -> dict:
        return settings | {"pos": 0} if key == "play" and s.index >= s.count - 1 else settings

    def naming(self, key: str, s: StepState) -> str:
        if key == LINK:
            return get_text(f"lab.roots.why.{s.method}")
        return get_text("lab.roots.replay") if key == "play" and s.index >= s.count - 1 else ""

    def enabled(self, key: str, s: StepState) -> bool:
        return True

    def offered(self, key: str, settings: dict) -> bool:
        return not (settings["compare"] and key == "play")

    def link(self, key: str, s: StepState) -> str:
        if key == LINK:
            return "newton" if s.method == "newton" else "fixed_point"
        return ""

    def press(self, key: str, s: StepState, settings: dict) -> dict | None:
        """← → one stop of the slider back or forward, ↑ ↓ the start by 0.1."""
        if key in ("up", "down"):
            return self.start(settings, s.x0 + (0.1 if key == "up" else -0.1))
        if s.compare:
            return settings
        return settings | {"pos": max(0, min(s.index + (1 if key == "right" else -1), s.count - 1))}

    # ------------------------------------------------------------------ the mouse: the start is dragged
    def handles(self, figure, s: StepState) -> list[tuple[object, tuple[float, float]]]:
        """(axes, the start's handle in data coordinates) of each picture shown."""
        if s.compare:
            return list(zip(figure.axes[:2], [(s.x0, s.x0), (s.x0, 0.0)]))
        return [(figure.axes[0], (s.x0, s.x0) if s.method == "fixed" else (s.x0, 0.0))] if figure.axes else []

    def hit(self, figure, s: StepState, event):
        for ax, point in self.handles(figure, s):
            if event is not None and event.inaxes is ax and nearest(ax, [point], event, radius=GRAB_RADIUS) is not None:
                return "handle"
        return None

    def grabbable(self, hovered) -> bool:
        return hovered == "handle"

    def grab(self, figure, s: StepState, event):
        return "handle" if self.hit(figure, s, event) else None

    def drag(self, figure, s: StepState, handle, event, settings: dict) -> dict | None:
        if event.xdata is None:
            return None
        moved = self.start(settings, event.xdata)
        return moved if moved != settings else None

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s: StepState, hovered) -> None:
        width = figure.get_figwidth() * figure.dpi
        if s.compare:
            left, right = lab_axes(figure, panel_boxes(figure, top=34, stack=OVERVIEW_STACK_WIDTH), CARD)
            self.fixed_picture(left, s, s.fixed.last, 0, hovered, compact=True)
            self.newton_picture(right, s, s.newton.last, 0, hovered, compact=True)
            for ax, run, name in ((left, s.fixed, "fixed"), (right, s.newton, "newton")):
                ax.set_title(get_text(f"lab.roots.panel.{name}", n=run.last), color=METHOD_COLORS[name], fontsize=11.5, loc="left",
                             pad=8, fontweight="bold")
            return
        (ax,) = lab_axes(figure, [box(figure, top=14, bottom=30, left=58 if width >= 600 else 46, right=16)], CARD)
        if s.method == "newton":
            self.newton_picture(ax, s, s.k, s.phase, hovered)
        else:
            self.fixed_picture(ax, s, s.k, s.phase, hovered)
        ax.text(0.015, 0.975, self.stage(s), transform=ax.transAxes, ha="left", va="top", color=WHITE, fontsize=12.5, zorder=10,
                wrap=True)
        corner = self.outside(s) or (get_text("lab.roots.zoom", factor=ZOOM ** s.level) if s.level else "")
        if corner:                                              # a point beyond the window, or the scale: said on the picture
            ax.text(0.985, 0.03, ("▲  " if self.outside(s) else "") + corner, transform=ax.transAxes, ha="right", va="bottom",
                    color=GOLD if self.outside(s) else GREY, fontsize=10.5, zorder=10, bbox=HOVER_BOX)

    @staticmethod
    def handle(ax, point: tuple[float, float], hovered, hint: bool, below: bool = True) -> None:
        """The start: a ring that invites the mouse (larger under it), and a quiet hint beside it."""
        grown = hovered == "handle"
        ax.scatter([point[0]], [point[1]], s=380 if grown else 250, facecolors="none", edgecolors=WHITE,
                   linewidths=1.7 if grown else 1.2, alpha=0.95 if grown else 0.6, zorder=8)
        if hint:                                                # centred, or towards the inside near an edge
            low, high = ax.get_xlim()
            share = (point[0] - low) / (high - low)
            side = "right" if share > 0.8 else "left" if share < 0.2 else "center"
            ax.annotate(get_text("lab.roots.drag_hint"), point, xytext=({"right": 16, "left": -16, "center": 0}[side], -34 if below else 34),
                        textcoords="offset points", ha=side, va="top" if below else "bottom", color=GREY, fontsize=9.5, zorder=10)

    @staticmethod
    def label(ax, point: tuple[float, float], text: str, color: str, above: bool, shift: float = 0.0) -> None:
        """x_k beside its point: above or below it, shifted sideways (points) when another label is close."""
        ax.annotate(text, point, xytext=(shift, 13 if above else -15), textcoords="offset points",
                    ha="center" if not shift else ("left" if shift > 0 else "right"), va="bottom" if above else "top",
                    color=color, fontsize=11, fontweight="bold", zorder=10)

    @staticmethod
    def apart(ax, a: float, b: float) -> float:
        """The distance in pixels between two abscissae on the axes."""
        return abs(ax.transData.transform((a, 0.0))[0] - ax.transData.transform((b, 0.0))[0])

    def newton_picture(self, ax, s: StepState, k: int, phase: int, hovered, compact: bool = False) -> None:
        it, color = s.newton.iterates, BLUE
        window, (low, high) = s.window, s.f_window
        ax.set_xlim(*window)
        ax.set_ylim(low, high)
        ax.axhline(0, color=GREY, linewidth=0.9, zorder=1)
        ax.plot(s.xs, [cubic(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round")
        at = window[0] + 0.92 * (window[1] - window[0])
        ax.annotate(rf"$f(x) = {self.equation.formula}$", (at, cubic(at)), xytext=(-14, 0), textcoords="offset points",
                    ha="right", va="center", color=SLATE, fontsize=11.5, zorder=4)
        ax.axvline(ROOT, color=GREEN, linewidth=0.9, linestyle=(0, (1, 3)), zorder=1)
        ax.scatter([ROOT], [0.0], s=46, color=GREEN, edgecolors=CARD, linewidths=1.0, zorder=7)
        ax.text(ROOT, low, "  r", color=GREEN, fontsize=11, ha="left", va="bottom", zorder=4)
        faint = 0.85 if compact else 0.35
        for j in range(k):                                      # the steps already taken, quiet
            arrow(ax, (it[j], residual_signed(cubic, it[j])), (it[j + 1], 0.0), color, 1.3, faint, head=False)
            arrow(ax, (it[j + 1], 0.0), (it[j + 1], residual_signed(cubic, it[j + 1])), color, 1.0, faint, head=False, dotted=True)
        ax.scatter(it[:k], [0.0] * k, s=22, color=color, alpha=faint, linewidths=0, zorder=5)
        x = it[k]
        y = residual_signed(cubic, x)
        nxt = it[k + 1] if k + 1 < len(it) else None
        if phase >= 1:                                          # up (or down) to the curve
            arrow(ax, (x, 0.0), (x, y), color, 1.8, dotted=True)
            ax.scatter([x], [y], s=70, color=color, edgecolors=CARD, linewidths=1.0, zorder=8)
        if phase >= 2 and nxt is not None:                      # the tangent, and along it to the axis
            ax.axline((x, y), slope=cubic_slope(x), color=color, linewidth=1.0, alpha=0.45, linestyle=(0, (5, 4)), zorder=2)
            arrow(ax, (x, y), (nxt, 0.0), color, 2.2)
        ax.scatter([x], [0.0], s=80, color=color, edgecolors=CARD, linewidths=1.2, zorder=8)
        if compact:
            edge_marks(ax, [(v, 0.0) for v in it[:k + 1]], color)
            self.handle(ax, (s.x0, 0.0), hovered, hint=False)
            return
        below = y > 0                                           # the labels away from the move to the curve
        shift = 0.0
        if phase >= 3 and nxt is not None:                      # the crossing: the next guess
            ax.scatter([nxt], [0.0], s=170, facecolors="none", edgecolors=YELLOW, linewidths=2.0, zorder=9)
            shift = 6.0 if self.apart(ax, x, nxt) < 44 else 0.0
            self.label(ax, (nxt, 0.0), f"x{sub(k + 1)}", YELLOW, above=not below, shift=-shift if nxt < x else shift)
        self.label(ax, (x, 0.0), f"x{sub(k)}", color, above=not below, shift=(shift if nxt is not None and nxt < x else -shift))
        if s.ended and s.newton.stop == "flat":
            flat_tangent(ax, cubic, x, window)
        if s.level == 0:
            edge_marks(ax, [(v, 0.0) for v in it[:k + 1]] + ([(nxt, 0.0)] if phase >= 2 and nxt is not None else []), color)
        self.handle(ax, (s.x0, 0.0), hovered, hint=k == 0 and phase == 0, below=cubic(s.x0) > 0)

    def fixed_picture(self, ax, s: StepState, k: int, phase: int, hovered, compact: bool = False) -> None:
        it, color, window = s.fixed.iterates, GOLD, s.window
        ax.set_xlim(*window)
        ax.set_ylim(*window)
        ax.plot(window, window, color=GREY, linewidth=1.1, linestyle=(0, (4, 3)), zorder=2)
        ax.plot(s.xs, [phi_cbrt(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round")
        span = window[1] - window[0]
        at = window[0] + 0.1 * span
        ax.annotate("y = x", (at, at), xytext=(10, -4), textcoords="offset points", ha="left", va="top", color=GREY, fontsize=11,
                    zorder=4)
        at = window[0] + (0.3 if s.level == 0 else 0.72) * span       # zoomed: under the curve, away from the moves
        ax.annotate(r"$y = \varphi(x) = \sqrt[3]{2x + 5}$", (at, phi_cbrt(at)), xytext=(0, 10 if s.level == 0 else -12),
                    textcoords="offset points", ha="center", va="bottom" if s.level == 0 else "top", color=SLATE, fontsize=11.5, zorder=4)
        ax.scatter([ROOT], [ROOT], s=46, color=GREEN, edgecolors=CARD, linewidths=1.0, zorder=7)
        ax.annotate("r", (ROOT, ROOT), xytext=(-10, 4), textcoords="offset points", ha="right", va="bottom", color=GREEN, fontsize=11,
                    zorder=4)
        faint = 0.85 if compact else 0.35
        for j in range(k):
            arrow(ax, (it[j], it[j]), (it[j], it[j + 1]), color, 1.3, faint, head=False)
            arrow(ax, (it[j], it[j + 1]), (it[j + 1], it[j + 1]), color, 1.3, faint, head=False)
        ax.scatter(it[:k], it[:k], s=22, color=color, alpha=faint, linewidths=0, zorder=5)
        x = it[k]
        nxt = it[k + 1] if k + 1 < len(it) else None
        if phase >= 1 and nxt is not None:                     # vertically to the curve: phi(x_k)
            arrow(ax, (x, x), (x, nxt), color, 2.2)
            ax.scatter([x], [nxt], s=70, color=color, edgecolors=CARD, linewidths=1.0, zorder=8)
        if phase >= 2 and nxt is not None:                      # horizontally back to the diagonal
            arrow(ax, (x, nxt), (nxt, nxt), color, 2.2)
        ax.scatter([x], [x], s=80, color=color, edgecolors=CARD, linewidths=1.2, zorder=8)
        if compact:
            edge_marks(ax, [(v, v) for v in it[:k + 1]], color)
            self.handle(ax, (s.x0, s.x0), hovered, hint=False)
            return
        above = x > ROOT                                        # phi(x) < x on the right of r: the move goes down
        if phase >= 3 and nxt is not None:                      # the result is the next input
            ax.scatter([nxt], [nxt], s=170, facecolors="none", edgecolors=YELLOW, linewidths=2.0, zorder=9)
            self.label(ax, (nxt, nxt), f"x{sub(k + 1)}", YELLOW, above=not above)
        self.label(ax, (x, x), f"x{sub(k)}", color, above=above)
        if s.level == 0:
            edge_marks(ax, [(v, v) for v in it[:k + 1]] + ([(nxt, nxt)] if phase >= 2 and nxt is not None else []), color)
        self.handle(ax, (s.x0, s.x0), hovered, hint=k == 0 and phase == 0, below=s.x0 > ROOT)

    # ------------------------------------------------------------------ reading
    def stage(self, s: StepState) -> str:
        """The one sentence of what is happening now."""
        k = s.k
        if s.ended:
            return get_text(f"lab.roots.stage.end.{s.run.stop}", k=sub(k))
        if s.phase:
            return get_text(f"lab.roots.stage.{s.method}.{s.phase}", k=sub(k), k1=sub(k + 1))
        if k == 0:                                                  # the hint beside the start says what to do
            return ""
        text = get_text(f"lab.roots.stage.{s.method}.rest", k=sub(k))
        level, window = framing(s.run, k - 1)                   # the window changed with this step: said, not silent
        if level != s.level:
            return get_text("lab.roots.stage.zoom" if s.level else "lab.roots.stage.unzoom", factor=ZOOM ** s.level) + " " + text
        if window != s.window:
            return get_text("lab.roots.stage.pan") + " " + text
        return text

    def lead(self, s: StepState) -> str:
        return get_text("lab.roots.lead.compare" if s.compare else f"lab.roots.lead.{s.method}")

    def metrics(self, s: StepState) -> list[Metric]:
        if s.compare:
            return [Metric(get_text(f"lab.roots.metric.{name}"), get_text("lab.roots.metric.steps", n=run.last), "accent",
                           get_text(f"lab.roots.metric.{name}_tip"), METHOD_COLORS[name],
                           get_text("lab.roots.metric.stop", k=sub(run.last), x=pair_text(run.iterates[-1], run.iterates[-1])[0]),
                           "ok" if run.met else "warning")
                    for name, run in (("fixed", s.fixed), ("newton", s.newton))]
        it, color = s.run.iterates, METHOD_COLORS[s.method]
        if s.k == 0 and s.phase == 0:
            return [Metric("x₀", f"{s.x0:.2f}", "accent", get_text("lab.roots.metric.start_tip"), color)]
        if s.phase:
            a, b = pair_text(it[s.k], it[s.k + 1])
            value = f"{a}  →  " + (f'<span style="color:{YELLOW}">{b}</span>' if s.phase == STAGES else "…")
            return [Metric(f"x{sub(s.k)} → x{sub(s.k + 1)}", value, "accent", get_text("lab.roots.metric.step_tip"), color)]
        a, b = pair_text(it[s.k - 1], it[s.k])
        return [Metric(f"x{sub(s.k - 1)} → x{sub(s.k)}", f'{a}  →  <span style="color:{color}">{b}</span>', "accent",
                       get_text("lab.roots.metric.step_tip"), color)]

    def note(self, s: StepState) -> str:
        if s.compare:
            fixed, newton = s.fixed, s.newton
            if fixed.met and newton.met:
                key = "lab.roots.note.done" if newton.last <= fixed.last else "lab.roots.note.done_wander"
                return get_text(key, n=newton.last, m=fixed.last)
            return get_text("lab.roots.note.unequal", n=newton.last, m=fixed.last)
        run, k = s.run, s.k
        if s.ended:
            x = run.iterates[k]
            return get_text(f"lab.roots.note.{run.stop}", k=sub(k), x=pair_text(x, x)[0] if abs(x) < 1e4 else drawn(x, 4),
                            r=drawn(run.residuals[k], 2), e=drawn(abs(x - ROOT), 2), limit=LIMIT)
        j = k + (1 if s.phase >= 2 else 0)                      # the last point shown
        if j >= 1 and not X_WINDOW[0] <= run.iterates[j] <= X_WINDOW[1]:
            if X_WINDOW[0] <= run.iterates[j - 1] <= X_WINDOW[1] and s.method == "newton":     # the step that left the window
                return get_text("lab.roots.note.jump", k=sub(j - 1), k1=sub(j), slope=short(cubic_slope(run.iterates[j - 1]), 3),
                                x=drawn(run.iterates[j], 4))
            return get_text("lab.roots.note.far", k=sub(j), x=drawn(run.iterates[j], 4))
        if s.tiny and k >= 1:
            return get_text("lab.roots.note.tiny")
        return ""

    def caption(self, s: StepState) -> str:
        return get_text("lab.roots.caption", r=f"{ROOT:.10f}", limit=LIMIT) if s.compare else ""

    def outside(self, s: StepState) -> str:
        """The points of the step under way beyond the window (the picture of one method says it in its corner)."""
        upto = min(s.k + (1 if s.phase >= 2 else 0), s.run.last)
        return alert_text([(j, x) for j, x in beyond(s.run.iterates, s.window, upto) if j >= s.k])

    def alert(self, s: StepState) -> str:
        if s.compare:
            return alert_text(beyond(s.newton.iterates, X_WINDOW, s.newton.last) + beyond(s.fixed.iterates, X_WINDOW, s.fixed.last))
        return ""

# ------------------------------------------------------------------------------
# Fundamentals 1: the fixed-point iteration, four rewritings of the same equation
# ------------------------------------------------------------------------------
PHIS = ("cbrt", "cube", "frozen", "newton")
CUBIC_STARTS = starts(EQUATIONS["cubic"])
INTERVAL = (2.0, 3.0)

def phi_of(key: str, x0: float) -> Callable[[float], float]:
    equation = EQUATIONS["cubic"]
    return {"cbrt": phi_cbrt, "cube": phi_cube, "frozen": frozen_phi(equation, x0),
            "newton": roots.newton_phi(equation.f, equation.df)}[key]

def phi_slope(key: str, x: float, x0: float) -> float:
    """phi'(x) of each rewriting, from its formula."""
    if key == "cbrt":
        return 2 / 3 * (2 * x + 5) ** (-2 / 3)
    if key == "cube":
        return 3 * x * x / 2
    if key == "frozen":
        return 1 - cubic_slope(x) / cubic_slope(x0)
    return cubic(x) * cubic_curvature(x) / cubic_slope(x) ** 2

@dataclass(frozen=True)
class FixedPointState:
    phi: str
    x0: float
    run: Run
    slope: float                        # phi'(r)
    ratios: tuple[float, ...]           # e_(k+1)/e_k while both are above rounding
    window: tuple[float, float]
    y_window: tuple[float, float]
    xs: tuple[float, ...]
    ys: tuple[float, ...]               # phi on the samples (nan where undefined)
    interval: bool

    @property
    def errors(self) -> tuple[float, ...]:
        return tuple(abs(x - ROOT) for x in self.run.iterates)

def rounding_floor(r: float) -> float:
    """Errors below this are rounding, not the method's: a few units in the last place of r."""
    return 64 * EPS * max(1.0, abs(r))

class FixedPointLab(Lab):
    """Four ways of writing x = phi(x) for the same equation: which ones approach the root, and how fast?"""

    def __init__(self):
        self.controls = (
            Control("phi", get_text("lab.fp.phi"), PHIS, 0, names=tuple(get_text(f"lab.fp.phi.{k}") for k in PHIS),
                    tip=get_text("lab.fp.phi_tip")),
            Control("x0", get_text("lab.roots.start"), CUBIC_STARTS, CUBIC_STARTS.index(START),      # the Overview's start
                    lambda x: f"x₀ = {x:g}".replace("-", "−"), shortcuts=(0.0, 2.0, 3.0)),
            Control("interval", get_text("lab.fp.interval"), (False, True), 0, check=True, tip=get_text("lab.fp.interval_tip"),
                    visible=lambda settings: settings["phi"] == "cbrt"))
        self.height = 340
        self.tools_row = True

    def height_for(self, width: int) -> int:
        return self.height if width >= STACK_WIDTH else 2 * 250

    def state(self, settings: dict) -> FixedPointState:
        key, x0 = settings["phi"], settings["x0"]
        phi = phi_of(key, x0)
        run = iterate(phi, cubic, x0)
        points = [x0, ROOT] + list(run.iterates)
        interval = bool(settings["interval"]) and key == "cbrt"
        if interval:
            points += list(INTERVAL)
        window = x_window(points, ROOT, EQUATIONS["cubic"].reach, EQUATIONS["cubic"].least)
        step = (window[1] - window[0]) / (CURVE_SAMPLES - 1)
        xs = tuple(window[0] + i * step for i in range(CURVE_SAMPLES))
        ys = []
        for x in xs:
            try:
                ys.append(phi(x))
            except (ZeroDivisionError, OverflowError):
                ys.append(math.nan)
        y_window = fitted([y for y in ys if abs(y - ROOT) <= 3 * (window[1] - window[0])] + list(window), 0.04)
        errors = [abs(x - ROOT) for x in run.iterates]
        floor = rounding_floor(ROOT)
        ratios = tuple(errors[k + 1] / errors[k] for k in range(len(errors) - 1) if errors[k] > floor and errors[k + 1] > floor)
        return FixedPointState(key, x0, run, phi_slope(key, ROOT, x0), ratios, window, y_window, xs, tuple(ys), interval)

    def draw(self, figure, s: FixedPointState, hovered) -> None:
        width = figure.get_figwidth() * figure.dpi
        if width >= STACK_WIDTH:
            left, low, total, height = box(figure, top=20, bottom=40, left=52, right=14)
            gap = 70 / width
            wide = (total - gap) * 0.6
            boxes = [(left, low, wide, height), (left + wide + gap, low, total - gap - wide, height)]
        else:
            boxes = panel_boxes(figure, top=20, bottom=40, gap=50)
        web, errors = lab_axes(figure, boxes, CARD)
        run = s.run
        if s.interval:
            a, b = INTERVAL
            web.fill_between([a, b], a, b, color=TEAL, alpha=0.10, linewidth=0, zorder=1)
            web.plot([a, b, b, a, a], [a, a, b, b, a], color=TEAL, linewidth=1.0, zorder=2, label=get_text("lab.fp.legend.square"))
        web.plot(s.xs, s.xs, color=GREY, linewidth=1.0, linestyle=(0, (4, 3)), zorder=2, label="y = x")
        web.plot(s.xs, s.ys, color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round",
                 label=get_text(f"lab.fp.legend.{s.phi}"))
        chosen = hovered if hovered is not None else None
        cobweb(web, [(run.iterates[j], run.iterates[j + 1]) for j in range(run.last)], GOLD, chosen)
        for j, x in enumerate(run.iterates):
            ending = run.met and j == run.last
            web.scatter([x], [x], s=56 if j in (0, run.last) or j == chosen else 26, edgecolors=CARD, linewidths=1.0, zorder=7,
                        color=YELLOW if j == chosen else (TEAL if ending else (WHITE if j == 0 else GOLD)))
        web.axvline(ROOT, color=TEAL, linewidth=0.9, linestyle=(0, (1, 3)), zorder=1)
        web.set_xlim(*s.window)
        web.set_ylim(*s.y_window)
        legend(web, "best")
        outside_marks(web, beyond(run.iterates, s.window, run.last), s.window, s.y_window[0], GOLD)
        floor = rounding_floor(ROOT)
        ks = list(range(run.last + 1))
        shown = [max(e, floor / 4) for e in s.errors]
        errors.semilogy(ks, shown, color=GOLD, linewidth=1.6, marker="o", markersize=4, zorder=4)
        errors.axhspan(floor / 8, floor, color=GREY, alpha=0.13, linewidth=0)
        errors.text(0.98, 0.02, get_text("lab.fp.rounding"), transform=errors.transAxes, ha="right", va="bottom", color=GREY, fontsize=8.5)
        if chosen is not None and chosen <= run.last:
            errors.scatter([chosen], [shown[chosen]], s=70, color=YELLOW, zorder=6, linewidths=0)
        errors.set_xlim(-0.5, max(run.last, 4) + 0.5)
        top = max(max(shown), 10.0)
        errors.set_ylim(floor / 8, top * 30 if math.isfinite(top) else 1e30)
        errors.set_xlabel("k", color=GREY, fontsize=9)
        errors.set_ylabel("|xₖ − r|", color=GREY, fontsize=9)
        errors.grid(True, which="major", axis="y", color=DARK_GREY, linewidth=0.5, alpha=0.5)
        if hovered is not None and hovered <= run.last:
            web.text(0.98, 0.04, get_text("lab.fp.hover", x=x_text(hovered, run.iterates[hovered]), e=drawn(s.errors[hovered], 3)),
                     transform=web.transAxes, ha="right", va="bottom", color=YELLOW, fontsize=9.5, zorder=10, bbox=HOVER_BOX)

    def hit(self, figure, s: FixedPointState, event):
        if event is None or len(figure.axes) < 2:
            return None
        if event.inaxes is figure.axes[0]:
            return nearest(event.inaxes, [(x, x) for x in s.run.iterates], event, radius=12)
        if event.inaxes is figure.axes[1] and event.xdata is not None:
            k = round(event.xdata)
            return k if 0 <= k <= s.run.last and abs(event.xdata - k) < 0.4 else None
        return None

    def metrics(self, s: FixedPointState) -> list[Metric]:
        slope = s.slope
        if abs(slope) < 1e-12:
            slope_text, kind, detail = "≈ 0", "ok", get_text("lab.fp.slope.zero")
        elif abs(slope) < 1:
            slope_text, kind, detail = short(slope, 3), "ok", get_text("lab.fp.slope.attract")
        else:
            slope_text, kind, detail = short(slope, 3), "error", get_text("lab.fp.slope.repel")
        ratio = ratio_text(s.ratios[-1]) if s.ratios and s.run.met else "—"
        return [Metric("φ′(r)", slope_text, kind, get_text("lab.fp.slope_tip"), detail=detail),
                Metric(get_text("lab.fp.metric.iterations"), str(s.run.last), "accent", get_text("lab.fp.metric.iterations_tip"),
                       GOLD, stop_text(s.run), "ok" if s.run.met else "warning"),
                Metric(get_text("lab.fp.metric.ratio"), ratio, "plain", get_text("lab.fp.metric.ratio_tip"),
                       detail=get_text("lab.fp.metric.ratio_detail"))]

    def note(self, s: FixedPointState) -> str:
        if s.phi == "cbrt" and s.interval:
            return get_text("lab.fp.note.interval", fa=f"{phi_cbrt(2.0):.4f}", fb=f"{phi_cbrt(3.0):.4f}",
                            q=f"{phi_slope('cbrt', 2.0, 0.0):.4f}")
        if s.phi == "frozen":
            return get_text("lab.fp.note.frozen", slope=short(cubic_slope(s.x0), 4), factor=short(s.slope, 3))
        return get_text(f"lab.fp.note.{s.phi}")

    def caption(self, s: FixedPointState) -> str:
        return get_text("lab.fp.caption", r=f"{ROOT:.10f}", limit=LIMIT)

    def alert(self, s: FixedPointState) -> str:
        return alert_text(beyond(s.run.iterates, s.window, s.run.last))

def ratio_text(value: float) -> str:
    return short(value, 3) if 1e-3 <= abs(value) < 1e4 else sci(value, 2)

def stop_text(run: Run) -> str:
    """Why a run ended, said with its numbers."""
    k = run.last
    if run.stop == "met":
        return get_text("lab.stop.met", k=k, r=sci(run.residuals[k], 2))
    if run.stop == "overflow":
        return get_text("lab.stop.overflow", k=k, x=sci(abs(run.iterates[k]), 2))
    if run.stop == "flat":
        return get_text("lab.stop.flat", k=k)
    if run.stop == "cycle":
        return get_text("lab.stop.cycle", k=k, j=k - 2)
    return get_text("lab.stop.limit", limit=LIMIT)

# ------------------------------------------------------------------------------
# Fundamentals 2: Newton on three functions
# ------------------------------------------------------------------------------
NEWTON_EQUATIONS = ("cubic", "cos", "cycle")
NEWTON_SHORTCUTS = {"cubic": (0.0, 0.8, 2.0, 3.0), "cos": (0.0, 0.1, 1.0, 3.1), "cycle": (-2.0, 0.0, 0.5)}
NEWTON_FIRST = {"cubic": 3.0, "cos": 1.0, "cycle": 0.0}
TABLE_ROWS = 10

@dataclass(frozen=True)
class NewtonState:
    equation: Equation
    x0: float
    run: Run
    root: float | None                  # the root reached (None when the test is not met)
    errors: tuple[float, ...]           # e_k = x_k − r, signed (empty without a root)
    ratios: tuple[float | None, ...]    # e_(k+1)/e_k^2 for k = 0 ... last − 1, None at rounding
    constant: float | None              # f''(r)/(2 f'(r))
    window: tuple[float, float]
    y_window: tuple[float, float]
    xs: tuple[float, ...]

def root_text(equation: Equation, root: float) -> str:
    """How the reference root is known: k pi/2 for cos x, Cardano's formula for the cubics."""
    if equation.key == "cos":
        halves = round(2 * root / math.pi)
        return f"r = {halves}π/2".replace("-", "−")
    return get_text("lab.newton.root.cardano")

def start_key(equation: str) -> str:
    return f"x0_{equation}"

class NewtonLab(Lab):
    """Newton from different starts on three functions: fast convergence, a large step, another root, a horizontal
    tangent, a cycle."""

    def __init__(self):
        controls = [Control("equation", get_text("lab.newton.function"), NEWTON_EQUATIONS, 0,
                            names=tuple(EQUATIONS[k].text for k in NEWTON_EQUATIONS))]
        for key in NEWTON_EQUATIONS:
            values = starts(EQUATIONS[key])
            controls.append(Control(start_key(key), get_text("lab.roots.start"), values, values.index(NEWTON_FIRST[key]),
                                    lambda x: f"x₀ = {x:g}".replace("-", "−"), shortcuts=NEWTON_SHORTCUTS[key],
                                    visible=lambda settings, key=key: settings["equation"] == key))
        self.controls = tuple(controls)
        self.height = 330

    def state(self, settings: dict) -> NewtonState:
        equation = EQUATIONS[settings["equation"]]
        x0 = settings[start_key(equation.key)]
        run = newton_run(equation, x0)
        root = equation.root_near(run.iterates[-1]) if run.met else None
        errors, ratios, constant = (), (), None
        if root is not None:
            errors = tuple(x - root for x in run.iterates)
            floor = rounding_floor(root)
            ratios = tuple(errors[k + 1] / errors[k] ** 2 if abs(errors[k + 1]) > floor and errors[k] != 0 else None
                           for k in range(len(errors) - 1))
            constant = equation.d2f(root) / (2 * equation.df(root))
        centre = root if root is not None else x0
        window = x_window([x0] + list(run.iterates) + ([root] if root is not None else []), centre, equation.reach, equation.least)
        step = (window[1] - window[0]) / (CURVE_SAMPLES - 1)
        xs = tuple(window[0] + i * step for i in range(CURVE_SAMPLES))
        y_window = fitted([equation.f(x) for x in xs] + [0.0], 0.08)
        return NewtonState(equation, x0, run, root, errors, ratios, constant, window, y_window, xs)

    def draw(self, figure, s: NewtonState, hovered) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=20, bottom=30, left=56, right=16),), CARD)
        f, run = s.equation.f, s.run
        ax.axhline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
        ax.plot(s.xs, [f(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round",
                label=rf"$f(x) = {s.equation.formula}$")
        tangent_path(ax, f, run.iterates, run.last, BLUE, hovered)
        if run.stop == "flat":
            flat_tangent(ax, f, run.iterates[-1], s.window)
        for j, x in enumerate(run.iterates):
            ending = run.met and j == run.last
            ax.scatter([x], [residual_signed(f, x)], s=56 if j in (0, run.last) or j == hovered else 26, edgecolors=CARD,
                       linewidths=1.0, zorder=7, color=YELLOW if j == hovered else (TEAL if ending else (WHITE if j == 0 else BLUE)))
        if s.root is not None:
            ax.axvline(s.root, color=TEAL, linewidth=0.9, linestyle=(0, (1, 3)), zorder=1)
        ax.set_xlim(*s.window)
        ax.set_ylim(*s.y_window)
        legend(ax, "best")
        outside_marks(ax, beyond(run.iterates, s.window, run.last), s.window, 0.0, BLUE)
        if hovered is not None and hovered <= run.last:
            x = run.iterates[hovered]
            text = get_text("lab.newton.hover", x=x_text(hovered, x), fx=drawn(residual_signed(f, x), 3), dfx=drawn(s.equation.df(x), 3))
            ax.text(0.98, 0.04, text, transform=ax.transAxes, ha="right", va="bottom", color=YELLOW, fontsize=9.5, zorder=10,
                    linespacing=1.4, bbox=HOVER_BOX)

    def hit(self, figure, s: NewtonState, event):
        if event is None or not figure.axes or event.inaxes is not figure.axes[0]:
            return None
        return nearest(event.inaxes, [(x, residual_signed(s.equation.f, x)) for x in s.run.iterates], event, radius=12)

    def table(self, s: NewtonState, hovered) -> Table:
        run = s.run
        ks = list(range(run.last + 1))
        if len(ks) > TABLE_ROWS:
            ks = ks[:3] + [None] + ks[-(TABLE_ROWS - 4):]
        rows, chosen = [], None
        for k in ks:
            if k is None:
                rows.append(("⋮", "", "", "", "", ""))
                continue
            x = run.iterates[k]
            error = sci(s.errors[k], 3) if s.errors else "—"
            ratio = "—"
            if s.ratios and k < len(s.ratios) and s.ratios[k] is not None:
                ratio = short(s.ratios[k], 4)
            rows.append((str(k), number(x, 12), sci(residual_signed(s.equation.f, x), 3), sci(s.equation.df(x), 3), error, ratio))
            if k == hovered:
                chosen = len(rows) - 1
        columns = ("k", "x<sub>k</sub>", "f(x<sub>k</sub>)", "f′(x<sub>k</sub>)", "e<sub>k</sub> = x<sub>k</sub> − r",
                   "e<sub>k+1</sub> / e<sub>k</sub><sup>2</sup>")
        return Table(columns, tuple(rows), (), chosen)

    def metrics(self, s: NewtonState) -> list[Metric]:
        run = s.run
        items = [Metric(get_text("lab.newton.metric.iterations"), str(run.last), "accent", get_text("lab.newton.metric.iterations_tip"),
                        BLUE, stop_text(run), "ok" if run.met else "warning")]
        if s.root is not None:
            items.append(Metric(get_text("lab.newton.metric.root"), number(s.root, 10), "plain", get_text("lab.newton.metric.root_tip"),
                                detail=root_text(s.equation, s.root)))
            if abs(s.constant) < 1e-12:
                items.append(Metric("f″(r) / (2f′(r))", "0", "plain", get_text("lab.newton.metric.constant_tip"),
                                    detail=get_text("lab.newton.metric.constant_zero")))
            else:
                items.append(Metric("f″(r) / (2f′(r))", short(s.constant, 4), "plain", get_text("lab.newton.metric.constant_tip"),
                                    detail=get_text("lab.newton.metric.constant_detail")))
        return items

    def note(self, s: NewtonState) -> str:
        run, key = s.run, s.equation.key
        if run.stop == "flat":
            return get_text("lab.newton.note.flat", k=sub(run.last), x=drawn(run.iterates[-1], 4))
        if run.stop == "cycle":
            return get_text("lab.newton.note.cycle")
        if run.stop != "met":
            return get_text("lab.newton.note.limit", limit=LIMIT)
        first_step = abs(run.iterates[1] - run.iterates[0]) if run.last >= 1 else 0.0
        if key == "cos" and abs(s.root - math.pi / 2) > 1e-9 and run.last >= 1:
            return get_text("lab.newton.note.other_root", x1=drawn(run.iterates[1], 4), root=root_text(s.equation, s.root)[4:])
        if first_step > 10:
            return get_text("lab.newton.note.jump", slope=drawn(s.equation.df(s.x0), 3), x1=drawn(run.iterates[1], 4))
        if key == "cos":
            return get_text("lab.newton.note.cubic")
        return get_text("lab.newton.note.quadratic")

    def caption(self, s: NewtonState) -> str:
        return get_text(f"lab.newton.caption.{s.equation.key}", limit=LIMIT)

    def alert(self, s: NewtonState) -> str:
        return alert_text(beyond(s.run.iterates, s.window, s.run.last))
