# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2, Roots of equations: its laboratory, without Qt (explorers/lab.py).

RootsLab, the Overview: f(x) = x^3 - 2x - 5, fixed point and Newton side by side from a shared draggable start.
Both pictures show their complete computed paths. Their final absolute root errors, iteration counts and actual
stop reasons are shown with the same residual test |f(x_k)| < 10^-8. The method selector chooses the contextual
code, without hiding either experiment. There are no stepping or animation controls in the Overview.

Every iterate comes from the readable cores of roots.py: fixed_point_iteration, and for Newton the same iteration of
newton_phi. What ends a run is read here, never forced: the residual test met, the limit of iterations, a zero
derivative (the core's division raises), an overflow of the double range, or an exact repetition x_(k+2) = x_k (from
there the sequence repeats forever). The root used as the reference comes from a closed form, Cardano's formula.
Numbers keep the decimal point in every language.
"""
import math
from dataclasses import dataclass
from typing import Callable

from numerical_fundamentals import roots
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.integration import drawn, sub
from numerical_fundamentals.explorers.lab import LINK, Lab, Metric, box, fitted, lab_axes, page_link, phone, size
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, GOLD, GREEN, GREY, SLATE, WHITE

TOLERANCE = 1e-8                    # the residual test of every laboratory: |f(x_k)| < 10^-8
LIMIT = 50                          # iterations: the cores' default limit
CURVE_SAMPLES = 601
OVERVIEW_STACK_WIDTH = 540          # pixels: the Overview's comparison: narrower, its two pictures are stacked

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
    formula: str                            # f(x) as mathtext

def cubic(x: float) -> float:
    return x ** 3 - 2 * x - 5

def cubic_slope(x: float) -> float:
    return 3 * x ** 2 - 2

ROOT = cardano(-2.0, -5.0)                  # 2.0945514815423265

EQUATIONS = {item.key: item for item in (
    Equation("cubic", cubic, cubic_slope, r"x^3 - 2x - 5"),
)}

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
    """Newton = the fixed-point iteration of phi_N (roots.newton_phi, recorded)."""
    return iterate(roots.newton_phi(equation.f, equation.df), equation.f, x0)

def phi_cbrt(x: float) -> float:
    return math.cbrt(2 * x + 5)

# ------------------------------------------------------------------------------
# Drawing helpers
# ------------------------------------------------------------------------------
def beyond(iterates: tuple[float, ...], window: tuple[float, float], upto: int) -> list[tuple[int, float]]:
    return [(k, x) for k, x in enumerate(iterates[:upto + 1]) if not window[0] <= x <= window[1]]

def alert_text(points: list[tuple[int, float]]) -> str:
    if not points:
        return ""
    k, x = points[0]
    text = get_text("lab.roots.alert", k=sub(k), x=drawn(x, 4))
    return text + (get_text("lab.roots.alert_more", count=len(points) - 1) if len(points) > 1 else "")

def residual_signed(f: Callable[[float], float], x: float) -> float:
    try:
        return f(x)
    except OverflowError:
        return math.copysign(math.inf, x)

def panel_boxes(figure, top: float = 46, bottom: float = 30, gap: float = 46,
                stack: float = OVERVIEW_STACK_WIDTH) -> list[tuple[float, float, float, float]]:
    """Two panels side by side, or stacked in a narrow figure (the first on top)."""
    width = size(figure)[0]
    if width >= stack:
        left, low, total, height = box(figure, top=top, bottom=bottom, left=52, right=14)
        share = gap / width
        half = (total - share) / 2
        return [(left, low, half, height), (left + half + share, low, half, height)]
    upper = box(figure, top=top, bottom=bottom, left=52, right=14, gap=gap + 10, share=0.5)
    lower = box(figure, top=top, bottom=bottom, left=52, right=14, gap=gap + 10, share=0.5, lower=True)
    return [upper, lower]

# ------------------------------------------------------------------------------
# The Overview: both methods, their complete runs from one start
# ------------------------------------------------------------------------------
METHODS = ("fixed", "newton")
METHOD_COLORS = {"fixed": GOLD, "newton": BLUE}
X_WINDOW = (-2.6, 3.6)              # the abscissae of both pictures at scale 1: fixed, so that a dragged start stays under the mouse
DRAG = (-2.5, 3.5)                  # the starts a drag reaches, to the hundredth
START = 3.0                         # the first start: far enough from r = 2.0946 for the first steps to be seen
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

@dataclass(frozen=True)
class StepState:
    method: str                         # "fixed" or "newton": the method whose code is offered
    x0: float
    fixed: Run
    newton: Run
    window: tuple[float, float]
    f_window: tuple[float, float]       # Newton's ordinates (f) in the window
    xs: tuple[float, ...]               # drawing samples (not iterates)

class RootsLab(Lab):
    """Compare complete fixed-point and Newton runs from the same draggable start; choose their contextual code."""

    def __init__(self):
        names = tuple(get_text(f"lab.roots.method.{m}") for m in METHODS)
        self.controls = (
            Control("method", get_text("lab.roots.inspect"), METHODS, METHODS.index("newton"), names=names,
                    tip=get_text("lab.roots.inspect_tip")),)
        self.actions = (page_link(),)
        self.data = {"x0": START}
        self.height = 300
        self.commands_below = True
        self.runs: dict[float, tuple[Run, Run]] = {}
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

    def state(self, settings: dict) -> StepState:
        fixed, newton = self.pair(settings["x0"])
        xs, f_window = self.sampled(X_WINDOW)
        return StepState(settings["method"], settings["x0"], fixed, newton, X_WINDOW, f_window, xs)

    def start(self, settings: dict, x0: float) -> dict:
        """Both complete runs use the same new start; its handle remains in the stable window."""
        return settings | {"x0": round(min(max(x0, DRAG[0]), DRAG[1]), 2)}

    def naming(self, key: str, s: StepState) -> str:
        return get_text(f"lab.roots.why.{s.method}") if key == LINK else ""

    def link(self, key: str, s: StepState) -> str:
        if key == LINK:
            return "newton" if s.method == "newton" else "fixed_point"
        return ""

    def press(self, key: str, s: StepState, settings: dict) -> dict | None:
        """The arrows move the shared start by 0.1, as an alternative to dragging either handle."""
        if key not in ("left", "right", "up", "down"):
            return None
        return self.start(settings, s.x0 + (0.1 if key in ("right", "up") else -0.1))

    # ------------------------------------------------------------------ the mouse: the start is dragged
    def handles(self, figure, s: StepState) -> list[tuple[object, tuple[float, float]]]:
        """(axes, the start's handle in data coordinates) of each picture shown."""
        return list(zip(figure.axes[:2], [(s.x0, s.x0), (s.x0, 0.0)]))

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
        left, right = lab_axes(figure, panel_boxes(figure, top=34, stack=OVERVIEW_STACK_WIDTH), CARD)
        self.fixed_picture(left, s, hovered)
        self.newton_picture(right, s, hovered)
        for ax, run, name in ((left, s.fixed, "fixed"), (right, s.newton, "newton")):
            ax.set_title(get_text(f"lab.roots.panel.{name}", n=run.last), color=METHOD_COLORS[name], fontsize=11.5, loc="left",
                         pad=8, fontweight="bold")
        right.text(0.98, 0.97, get_text("lab.roots.drag_hint"), transform=right.transAxes, ha="right", va="top", color=GREY,
                   fontsize=9.5)

    @staticmethod
    def handle(ax, point: tuple[float, float], hovered) -> None:
        """The start: a ring that invites the mouse, larger under it."""
        grown = hovered == "handle"
        ax.scatter([point[0]], [point[1]], s=380 if grown else 250, facecolors="none", edgecolors=WHITE,
                   linewidths=1.7 if grown else 1.2, alpha=0.95 if grown else 0.6, zorder=8)

    def newton_picture(self, ax, s: StepState, hovered) -> None:
        """The complete run: each step up to the curve and along its tangent to the axis, the last guess marked."""
        it, color, k = s.newton.iterates, BLUE, s.newton.last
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
        for j in range(k):
            arrow(ax, (it[j], residual_signed(cubic, it[j])), (it[j + 1], 0.0), color, 1.3, 0.85, head=False)
            arrow(ax, (it[j + 1], 0.0), (it[j + 1], residual_signed(cubic, it[j + 1])), color, 1.0, 0.85, head=False, dotted=True)
        ax.scatter(it[:k], [0.0] * k, s=22, color=color, alpha=0.85, linewidths=0, zorder=5)
        ax.scatter([it[k]], [0.0], s=80, color=color, edgecolors=CARD, linewidths=1.2, zorder=8)
        edge_marks(ax, [(v, 0.0) for v in it[:k + 1]], color)
        self.handle(ax, (s.x0, 0.0), hovered)

    def fixed_picture(self, ax, s: StepState, hovered) -> None:
        """The complete run: the staircase between y = phi(x) and the diagonal, the last guess marked."""
        it, color, window, k = s.fixed.iterates, GOLD, s.window, s.fixed.last
        ax.set_xlim(*window)
        ax.set_ylim(*window)
        ax.plot(window, window, color=GREY, linewidth=1.1, linestyle=(0, (4, 3)), zorder=2)
        ax.plot(s.xs, [phi_cbrt(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round")
        span = window[1] - window[0]
        at = window[0] + (0.6 if phone(ax.figure) else 0.1) * span     # a phone's short plot: mid-way, under the diagonal
        ax.annotate("y = x", (at, at), xytext=(10, -4), textcoords="offset points", ha="left", va="top", color=GREY, fontsize=11,
                    zorder=4)
        at = window[0] + 0.3 * span
        ax.annotate(r"$y = \varphi(x) = \sqrt[3]{2x + 5}$", (at, phi_cbrt(at)), xytext=(0, 10),
                    textcoords="offset points", ha="center", va="bottom", color=SLATE, fontsize=11.5, zorder=4)
        ax.scatter([ROOT], [ROOT], s=46, color=GREEN, edgecolors=CARD, linewidths=1.0, zorder=7)
        ax.annotate("r", (ROOT, ROOT), xytext=(-10, 4), textcoords="offset points", ha="right", va="bottom", color=GREEN, fontsize=11,
                    zorder=4)
        for j in range(k):
            arrow(ax, (it[j], it[j]), (it[j], it[j + 1]), color, 1.3, 0.85, head=False)
            arrow(ax, (it[j], it[j + 1]), (it[j + 1], it[j + 1]), color, 1.3, 0.85, head=False)
        ax.scatter(it[:k], it[:k], s=22, color=color, alpha=0.85, linewidths=0, zorder=5)
        ax.scatter([it[k]], [it[k]], s=80, color=color, edgecolors=CARD, linewidths=1.2, zorder=8)
        edge_marks(ax, [(v, v) for v in it[:k + 1]], color)
        self.handle(ax, (s.x0, s.x0), hovered)

    # ------------------------------------------------------------------ reading
    def lead(self, s: StepState) -> str:
        return get_text("lab.roots.lead.compare")

    def metrics(self, s: StepState) -> list[Metric]:
        return [Metric(get_text("lab.roots.metric.final_error", method=get_text(f"lab.roots.metric.{name}")),
                       sci(abs(run.iterates[-1] - ROOT), 3), "accent",
                       get_text("lab.roots.metric.error_tip"), METHOD_COLORS[name],
                       get_text("lab.roots.metric.ending", n=run.last, stop=stop_text(run)),
                       "ok" if run.met else "warning")
                for name, run in (("fixed", s.fixed), ("newton", s.newton))]

    def note(self, s: StepState) -> str:
        fixed, newton = s.fixed, s.newton
        if fixed.met and newton.met:
            key = "lab.roots.note.done" if newton.last <= fixed.last else "lab.roots.note.done_wander"
            return get_text(key, n=newton.last, m=fixed.last)
        return get_text("lab.roots.note.unequal", n=newton.last, m=fixed.last)

    def caption(self, s: StepState) -> str:
        return get_text("lab.roots.caption", r=f"{ROOT:.10f}", limit=LIMIT)

    def alert(self, s: StepState) -> str:
        return alert_text(beyond(s.newton.iterates, X_WINDOW, s.newton.last) + beyond(s.fixed.iterates, X_WINDOW, s.fixed.last))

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
