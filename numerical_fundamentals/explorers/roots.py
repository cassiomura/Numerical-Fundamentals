# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2, Roots of equations: its laboratories, without Qt (explorers/lab.py).

- RootsLab, the Overview: f(x) = x^3 - 2x - 5 from the same x0, with the same residual test |f(x_k)| < 10^-8, by the
  fixed-point iteration of phi_1(x) = cbrt(2x + 5) (the cobweb between y = phi(x) and y = x) and by Newton (the
  tangents to f), one iteration at a time, on the same x axis; the history of both in a small table.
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
from numerical_fundamentals.explorers.lab import Action, Lab, Metric, Table, box, fitted, lab_axes, legend
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, RED, SLATE, TEAL, WHITE, YELLOW

TOLERANCE = 1e-8                    # the residual test of every laboratory: |f(x_k)| < 10^-8
LIMIT = 50                          # iterations: the cores' default limit
CURVE_SAMPLES = 601
STACK_WIDTH = 760                   # pixels: narrower, the two panels are stacked
OVERVIEW_STACK_WIDTH = 540          # the Overview's figure shares its row with the history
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
# The Overview: one equation, two rules, step by step
# ------------------------------------------------------------------------------
OVERVIEW_STARTS = starts(EQUATIONS["cubic"])
HISTORY_ROWS = 11                   # the history beside the figure: x0 = 2 fits whole

@dataclass(frozen=True)
class RootsState:
    x0: float
    k: int                              # the iterations shown (each method shows at most its own)
    fixed: Run
    newton: Run
    window: tuple[float, float]
    phi_window: tuple[float, float]
    f_window: tuple[float, float]
    xs: tuple[float, ...]               # drawing samples (not iterates)

    @property
    def last(self) -> int:
        return max(self.fixed.last, self.newton.last)

    def shown(self, run: Run) -> int:
        return min(self.k, run.last)

class RootsLab(Lab):
    """Same equation, same start, same test: how do the two sequences approach the root?"""

    def __init__(self):
        self.equation = EQUATIONS["cubic"]
        self.controls = (Control("x0", get_text("lab.roots.start"), OVERVIEW_STARTS, OVERVIEW_STARTS.index(2.0),
                                 lambda x: f"x₀ = {x:g}".replace("-", "−"), shortcuts=(0.0, 0.8, 2.0, 3.0),
                                 tip=get_text("lab.roots.start_tip")),)
        self.actions = (Action("next", get_text("lab.roots.next"), get_text("lab.roots.next_tip")),
                        Action("end", get_text("lab.roots.end"), get_text("lab.roots.end_tip")))
        self.data = {"k": 1}
        self.height = 250
        self.table_beside = True
        self.runs: dict[float, tuple[Run, Run]] = {}

    def height_for(self, width: int) -> int:
        return self.height if width >= OVERVIEW_STACK_WIDTH else 2 * 230

    def pair(self, x0: float) -> tuple[Run, Run]:
        if x0 not in self.runs:
            self.runs[x0] = (iterate(phi_cbrt, cubic, x0), newton_run(self.equation, x0))
        return self.runs[x0]

    def state(self, settings: dict) -> RootsState:
        x0, k = settings["x0"], max(0, settings["k"])
        fixed, newton = self.pair(x0)
        window = x_window([x0, ROOT] + list(fixed.iterates) + list(newton.iterates), ROOT, self.equation.reach, self.equation.least)
        step = (window[1] - window[0]) / (CURVE_SAMPLES - 1)
        xs = tuple(window[0] + i * step for i in range(CURVE_SAMPLES))
        phi_window = fitted([phi_cbrt(x) for x in xs] + list(window), 0.04)
        f_window = fitted([cubic(x) for x in xs] + [0.0], 0.08)
        return RootsState(x0, min(k, max(fixed.last, newton.last)), fixed, newton, window, phi_window, f_window, xs)

    # ------------------------------------------------------------------ commands
    def act(self, key: str, s: RootsState, settings: dict) -> dict:
        if key == "next":
            return settings | {"k": min(s.k + 1, s.last)}
        if key == "end":
            return settings | {"k": s.last}
        return settings

    def enabled(self, key: str, s: RootsState) -> bool:
        return s.k < s.last

    def press(self, key: str, s: RootsState, settings: dict) -> dict | None:
        if key in ("left", "right"):
            return settings | {"k": max(0, min(s.last, s.k + (1 if key == "right" else -1)))}
        return None

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s: RootsState, hovered) -> None:
        left, right = lab_axes(figure, panel_boxes(figure, stack=OVERVIEW_STACK_WIDTH), CARD)
        chosen = hovered[1] if hovered is not None else None
        fixed, newton = s.fixed, s.newton
        a = s.shown(fixed)
        left.plot(s.xs, s.xs, color=GREY, linewidth=1.0, linestyle=(0, (4, 3)), zorder=2, label="y = x")
        left.plot(s.xs, [phi_cbrt(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round",
                  label=r"$y = \varphi(x) = \sqrt[3]{2x + 5}$")
        cobweb(left, [(fixed.iterates[j], fixed.iterates[j + 1]) for j in range(a)], GOLD,
               chosen if hovered is not None and hovered[0] == "fixed" else (a - 1 if a == s.k and a else None))
        self.mark_iterates(left, fixed, a, [(x, x) for x in fixed.iterates], GOLD, hovered, "fixed")
        left.axvline(ROOT, color=TEAL, linewidth=0.9, linestyle=(0, (1, 3)), zorder=1)
        left.set_xlim(*s.window)
        left.set_ylim(*s.phi_window)
        legend(left, "upper left")
        left.set_title(get_text("lab.roots.panel.fixed"), color=GOLD, fontsize=11.5, loc="left", pad=8, fontweight="bold")

        b = s.shown(newton)
        right.axhline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
        right.plot(s.xs, [cubic(x) for x in s.xs], color=SLATE, linewidth=2.8, zorder=3, solid_capstyle="round",
                   label=rf"$f(x) = {self.equation.formula}$")
        current = b - 1 if b == s.k and b else None
        if current is not None:                                 # the tangent of this iteration, as a whole line
            x = newton.iterates[current]
            right.axline((x, cubic(x)), slope=cubic_slope(x), color=YELLOW, linewidth=1.0, alpha=0.55,
                         linestyle=(0, (5, 4)), zorder=2)
        tangent_path(right, cubic, newton.iterates, b, BLUE,
                     chosen if hovered is not None and hovered[0] == "newton" else current)
        self.mark_iterates(right, newton, b, [(x, residual_signed(cubic, x)) for x in newton.iterates], BLUE, hovered, "newton")
        right.axvline(ROOT, color=TEAL, linewidth=0.9, linestyle=(0, (1, 3)), zorder=1)
        right.set_xlim(*s.window)
        right.set_ylim(*s.f_window)
        legend(right, "upper left")
        right.set_title(get_text("lab.roots.panel.newton"), color=BLUE, fontsize=11.5, loc="left", pad=8, fontweight="bold")
        outside_marks(left, beyond(fixed.iterates, s.window, a), s.window, s.phi_window[0], GOLD)
        outside_marks(right, beyond(newton.iterates, s.window, b), s.window, 0.0, BLUE)
        if hovered is not None:
            run, ax = (fixed, left) if hovered[0] == "fixed" else (newton, right)
            j = hovered[1]
            ax.text(0.98, 0.04, get_text("lab.roots.hover", x=x_text(j, run.iterates[j]), r=drawn(run.residuals[j], 3)),
                    transform=ax.transAxes, ha="right", va="bottom", color=YELLOW, fontsize=9.5, zorder=10, bbox=HOVER_BOX)

    @staticmethod
    def mark_iterates(ax, run: Run, upto: int, points: list[tuple[float, float]], color: str, hovered, name: str) -> None:
        for j in range(upto + 1):
            x, y = points[j]
            current = j == upto
            mine = hovered == (name, j)
            ending = current and run.met and upto == run.last
            face = YELLOW if mine or (current and not ending) else (TEAL if ending else color)
            ax.scatter([x], [y], s=64 if current or mine else 30, color=face, edgecolors=CARD, linewidths=1.0, zorder=7)

    def hit(self, figure, s: RootsState, event):
        if event is None or len(figure.axes) < 2 or event.inaxes not in figure.axes[:2]:
            return None
        if event.inaxes is figure.axes[0]:
            j = nearest(event.inaxes, [(x, x) for x in s.fixed.iterates[:s.shown(s.fixed) + 1]], event, radius=12)
            return ("fixed", j) if j is not None else None
        points = [(x, residual_signed(cubic, x)) for x in s.newton.iterates[:s.shown(s.newton) + 1]]
        j = nearest(event.inaxes, points, event, radius=12)
        return ("newton", j) if j is not None else None

    # ------------------------------------------------------------------ reading
    def method_metric(self, name: str, run: Run, s: RootsState, color: str) -> Metric:
        j = s.shown(run)
        value = f"x<sub>{j}</sub> = {number(run.iterates[j], 10)}"
        if run.met and j == run.last:
            return Metric(get_text(f"lab.roots.metric.{name}"), value, "accent", get_text(f"lab.roots.metric.{name}_tip"), color,
                          get_text("lab.roots.met", k=j, r=sci(run.residuals[j], 2)), "ok")
        detail = get_text("lab.roots.residual", k=j, r=sci(run.residuals[j], 2))
        if j == run.last and run.stop == "limit":
            return Metric(get_text(f"lab.roots.metric.{name}"), value, "accent", get_text(f"lab.roots.metric.{name}_tip"), color,
                          get_text("lab.roots.limit", limit=LIMIT), "warning")
        return Metric(get_text(f"lab.roots.metric.{name}"), value, "accent", get_text(f"lab.roots.metric.{name}_tip"), color, detail)

    def metrics(self, s: RootsState) -> list[Metric]:
        return [self.method_metric("fixed", s.fixed, s, GOLD),
                self.method_metric("newton", s.newton, s, BLUE),
                Metric(get_text("lab.roots.metric.test"), "|f(x<sub>k</sub>)| &lt; 10<sup>−8</sup>", "plain",
                       get_text("lab.roots.metric.test_tip"), detail=get_text("lab.roots.metric.test_detail"))]

    def note(self, s: RootsState) -> str:
        fixed, newton = s.fixed, s.newton
        if s.k >= s.last and fixed.met and newton.met:
            key = "lab.roots.note.done" if newton.last <= fixed.last else "lab.roots.note.done_wander"
            return get_text(key, n=newton.last, m=fixed.last)
        if newton.last >= 1 and s.k >= 1 and abs(newton.iterates[1] - s.x0) > 10:
            return get_text("lab.roots.note.jump", x0=f"{s.x0:g}", slope=short(cubic_slope(s.x0), 3), x1=drawn(newton.iterates[1], 4))
        if s.k <= 1:
            return get_text("lab.roots.note.start")
        return get_text("lab.roots.note.running")

    def caption(self, s: RootsState) -> str:
        return get_text("lab.roots.caption", r=f"{ROOT:.10f}", limit=LIMIT)

    def alert(self, s: RootsState) -> str:
        return alert_text(beyond(s.newton.iterates, s.window, s.shown(s.newton)) + beyond(s.fixed.iterates, s.window, s.shown(s.fixed)))

    def table(self, s: RootsState, hovered) -> Table:
        first = max(0, s.k - HISTORY_ROWS + 1)
        rows = []
        for j in range(first, s.k + 1):
            cells = [str(j)]
            for run in (s.fixed, s.newton):
                if j <= run.last:
                    tick = " ✓" if run.met and j == run.last else ""
                    cells += [number(run.iterates[j], 8), sci(run.residuals[j], 2) + tick]
                else:
                    cells += ["", ""]
            rows.append(tuple(cells))
        columns = ("k", f'<span style="color:{GOLD}">x<sub>k</sub></span>', "|f|", f'<span style="color:{BLUE}">x<sub>k</sub></span>',
                   "|f|")
        chosen = hovered[1] - first if hovered is not None and first <= hovered[1] <= s.k else None
        return Table(columns, tuple(rows), (), chosen)

# ------------------------------------------------------------------------------
# Fundamentals 1: the fixed-point iteration, four rewritings of the same equation
# ------------------------------------------------------------------------------
PHIS = ("cbrt", "cube", "frozen", "newton")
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
            Control("x0", get_text("lab.roots.start"), OVERVIEW_STARTS, OVERVIEW_STARTS.index(2.0),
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
