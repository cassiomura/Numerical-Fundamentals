# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5 (the app's chapter 4), Interpolation: its laboratories, without Qt (explorers/lab.py).

- InterpolationLab, the Overview: Runge's function f(x) = 1/(1 + 25x^2) on [-1, 1] and its interpolant through n
  nodes by one global polynomial (Lagrange, equally spaced or Chebyshev nodes), straight lines between nodes, or cubic
  Hermite pieces (values and the analytic slopes f'); the largest error sampled on a fixed checking grid; a stable
  scale, or one fitted to the curve on demand. Interior nodes move horizontally along the function, endpoints stay
  fixed, and moves at or beyond a neighbour are rejected. Up/Down selects an interior node; Left/Right moves it.
  Custom positions are kept across strategies; a count or distribution change clears them. Custom curves are cached
  only for the current node positions, never for the history of a drag.
- BasisLab, fundamentals 1: four nodes, the Lagrange basis L_i (1 at its node, 0 at the others), the values dragged.
- ShapeLab, fundamentals 1: two linear elements, their hat functions, against one global polynomial.
- ReliabilityLab, fundamentals 2: the same n for three constructions; the sampled error against n; the node
  polynomial w(x) = (x - x_0)...(x - x_{n-1}) for both node distributions.
- HermiteLab, fundamentals 3: one cubic from two values and two slopes; two pieces sharing (or not) the middle slope.

Every curve is computed by the readable cores of interpolation.py on the samples where it is drawn; the checking grid
is not data given to the interpolant. Numbers keep the decimal point in every language.
"""
from dataclasses import dataclass
from math import isfinite

from numerical_fundamentals import interpolation
from numerical_fundamentals.explorers.base import Control, nearest, sci, short
from numerical_fundamentals.explorers.lab import (LEGEND_INK, LEGEND_SIZE, LINK, PHONE, Action, Lab, Metric, box, fitted,
                                                  lab_axes, legend, mark_clipping, outside, page_link, phone, segment, size)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, RED, SLATE, TEAL, WHITE, YELLOW

CHECK_POINTS = 2001                    # the checking grid: equally spaced on [-1, 1], ends included
REFERENCE_WINDOW = (-0.5, 2.0)         # the stable scale of the Overview: the function and the typical oscillations
STRATEGIES = ("lagrange", "linear", "hermite")
DISTRIBUTIONS = ("uniform", "chebyshev")
COLORS = {"lagrange": BLUE, "linear": GOLD, "hermite": GREEN}
NODE_SIZE = 46
TANGENT_PIXELS = 34
PHONE_HEIGHT = 420                     # pixels: a phone's figure (lab.phone), its legend above and its hints under the plot

def runge(x: float) -> float:
    """f(x) = 1/(1 + 25 x^2), Runge's function."""
    return 1.0 / (1.0 + 25.0 * x * x)

def runge_slope(x: float) -> float:
    """f'(x) = -50 x / (1 + 25 x^2)^2, the slope given to Hermite."""
    return -50.0 * x / (1.0 + 25.0 * x * x) ** 2

def check_grid(count: int = CHECK_POINTS, a: float = -1.0, b: float = 1.0) -> tuple[float, ...]:
    return tuple(interpolation.equally_spaced_nodes(count, a, b))

def node_style(ax, xs, ys, label: str | None = None, size: float = NODE_SIZE) -> None:
    """The data: white points with a dark rim, above the curves."""
    ax.scatter(xs, ys, s=size, color=WHITE, edgecolors=CARD, linewidths=1.2, zorder=7, label=label)

# ------------------------------------------------------------------------------
# One interpolant of Runge's function
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Interpolant:
    strategy: str
    distribution: str                   # uniform, chebyshev or custom (the Overview permits dragged nodes)
    nodes: tuple[float, ...]
    values: tuple[float, ...]
    slopes: tuple[float, ...] | None    # Hermite only: f'(x_i), one more datum per node
    curve: tuple[float, ...]            # p on the checking grid
    error: float                        # the largest |f - p| on the checking grid (a sampled maximum)
    where: float                        # where that largest error was sampled

    @property
    def data_count(self) -> int:
        return len(self.nodes) * (2 if self.slopes is not None else 1)

def interpolant(strategy: str, distribution: str, n: int, grid: tuple[float, ...], reference: tuple[float, ...],
                nodes: tuple[float, ...] | None = None) -> Interpolant:
    """Runge's function through n nodes by one of the three strategies, evaluated on the grid."""
    if nodes is None:
        if strategy != "lagrange":
            distribution = "uniform"
        nodes = (interpolation.chebyshev_lobatto_nodes(n) if distribution == "chebyshev"
                 else interpolation.equally_spaced_nodes(n))
    else:
        distribution = "custom"
    values = [runge(x) for x in nodes]
    slopes = None
    if strategy == "lagrange":
        weights = interpolation.barycentric_weights(nodes)
        curve = [interpolation.barycentric(nodes, weights, values, x) for x in grid]
    elif strategy == "linear":
        curve = [interpolation.piecewise_linear(nodes, values, x) for x in grid]
    else:
        slopes = [runge_slope(x) for x in nodes]
        curve = [interpolation.piecewise_hermite(nodes, values, slopes, x) for x in grid]
    errors = [abs(f - p) for f, p in zip(reference, curve)]
    k = max(range(len(errors)), key=errors.__getitem__)
    return Interpolant(strategy, distribution, tuple(nodes), tuple(values), None if slopes is None else tuple(slopes),
                       tuple(curve), errors[k], grid[k])

class InterpolantCache:
    """The interpolants already computed, by (strategy, distribution, n): moving the slider back costs nothing."""

    def __init__(self, grid: tuple[float, ...]):
        self.grid = grid
        self.reference = tuple(runge(x) for x in grid)
        self.known: dict[tuple, Interpolant] = {}
        self.current_nodes: tuple[float, ...] | None = None
        self.custom: dict[str, Interpolant] = {}

    def get(self, strategy: str, distribution: str, n: int) -> Interpolant:
        key = (strategy, distribution if strategy == "lagrange" else "uniform", n)
        if key not in self.known:
            self.known[key] = interpolant(*key, self.grid, self.reference)
        return self.known[key]

    def moved(self, strategy: str, nodes: tuple[float, ...]) -> Interpolant:
        """At most three custom curves: changing the nodes discards all previous drag positions."""
        if nodes != self.current_nodes:
            self.current_nodes = nodes
            self.custom.clear()
        if strategy not in self.custom:
            self.custom[strategy] = interpolant(strategy, "custom", len(nodes), self.grid, self.reference, nodes)
        return self.custom[strategy]

def strategy_name(strategy: str) -> str:
    return get_text(f"lab.interp.strategy.{strategy}")

def distribution_name(distribution: str) -> str:
    return get_text(f"lab.interp.distribution.{distribution}")

def nodes_name(distribution: str) -> str:
    """The distribution inside a sentence: "equally spaced nodes", "Chebyshev nodes"."""
    return get_text(f"lab.interp.nodes_kind.{distribution}")

def configuration_name(strategy: str, distribution: str) -> str:
    if strategy == "lagrange":
        return get_text("lab.interp.configuration", strategy=strategy_name(strategy), distribution=nodes_name(distribution))
    return strategy_name(strategy)

# ------------------------------------------------------------------------------
# The Overview: one laboratory for the three strategies
# ------------------------------------------------------------------------------
def fit_action() -> Action:
    return Action("fit", get_text("lab.scale.fit"), get_text("lab.scale.fit_tip"), toggle=True)

@dataclass(frozen=True)
class OverviewState:
    n: int
    strategy: str
    distribution: str                   # custom after a node move; otherwise the preset in use
    active: Interpolant
    window: tuple[float, float]
    custom: bool                        # the scale follows the curve (Fit to the curve), else the stable REFERENCE_WINDOW
    grid: tuple[float, ...]
    reference: tuple[float, ...]
    marks: tuple[tuple[float, float], ...]
    chosen: int                         # an interior node selected for the keyboard

class InterpolationLab(Lab):
    """Does passing through the points suffice to represent what happens between them?"""

    def __init__(self):
        counts = tuple(range(3, 22))
        self.cache = InterpolantCache(check_grid())
        self.controls = (
            Control("n", get_text("lab.interp.nodes"), counts, counts.index(5), lambda n: f"n = {n}", shortcuts=(5, 11, 21),
                    tip=get_text("lab.interp.nodes_tip")),
            Control("strategy", get_text("lab.interp.strategy"), STRATEGIES, 0,
                    names=tuple(get_text(f"lab.interp.strategy_button.{s}") for s in STRATEGIES)),
            Control("distribution", get_text("lab.interp.distribution"), DISTRIBUTIONS, 0,
                    names=tuple(distribution_name(d) for d in DISTRIBUTIONS), visible=lambda s: s["strategy"] == "lagrange",
                    tip=get_text("lab.interp.distribution_tip")))
        self.actions = (page_link(), fit_action())
        self.data = {"fit": False, "positions": None, "chosen": 2}
        self.grip = 0.0
        self.tip = get_text("lab.interp.drag_tip")
        self.height = 290

    @staticmethod
    def topic(s: OverviewState) -> str:
        """The fundamentals page of what is on screen: one polynomial on equally spaced nodes is the construction
        itself; other nodes, or pieces, are the two decisions of the reliability page."""
        if s.strategy == "hermite":
            return "hermite"
        return "polynomial" if s.strategy == "lagrange" and s.distribution == "uniform" else "interpolation_error"

    def naming(self, key: str, s: OverviewState) -> str:
        return get_text(f"lab.interp.why.{self.topic(s)}") if key == LINK else ""

    def link(self, key: str, s: OverviewState) -> str:
        return self.topic(s) if key == LINK else ""

    def adjust(self, settings: dict, key: str, old) -> dict:
        if key in ("n", "distribution"):
            return settings | {"positions": None, "chosen": settings["n"] // 2}
        return settings

    def state(self, settings: dict) -> OverviewState:
        n, strategy = settings["n"], settings["strategy"]
        distribution = settings["distribution"] if strategy == "lagrange" else "uniform"
        positions = settings.get("positions")
        active = self.cache.moved(strategy, tuple(positions)) if positions is not None else self.cache.get(strategy, distribution, n)
        distribution = active.distribution
        window = fitted(list(active.curve) + list(self.cache.reference)) if settings["fit"] else REFERENCE_WINDOW
        grid = self.cache.grid
        return OverviewState(n, strategy, distribution, active, window, settings["fit"], grid, self.cache.reference,
                             tuple(outside(grid, active.curve, *window)), min(max(settings.get("chosen", n // 2), 1), n - 2))

    def height_for(self, width: int) -> int:
        return PHONE_HEIGHT if width < PHONE else self.height

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s: OverviewState, hovered) -> None:
        width, height = size(figure)
        narrow = width < 850
        small = phone(figure)                                     # the legend above, the hints under the plot
        margins = {"top": 130, "bottom": 62, "right": 18} if small else {"top": 110 if narrow else 40}
        (top,) = lab_axes(figure, (box(figure, **margins),), CARD)
        color = COLORS[s.strategy]
        top.axhline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
        top.plot(s.grid, s.reference, color=SLATE, linewidth=2.8, zorder=2, solid_capstyle="round",
                 label=get_text("lab.interp.legend.reference") + ("\n" if small else "   ") + r"$f(x) = 1\,/\,(1 + 25x^2)$")
        label = configuration_name(s.strategy, s.distribution)
        if narrow and s.strategy == "lagrange":
            label = label.replace(", ", "\n", 1)
        top.plot(s.grid, s.active.curve, color=color, linewidth=2.2, zorder=4, label=label)
        top.set_xlim(-1.06, 1.06)
        top.set_ylim(*s.window)
        if s.strategy == "hermite":
            for x, y, m in zip(s.active.nodes, s.active.values, s.active.slopes):
                (x0, y0), (x1, y1) = segment(top, x, y, m, TANGENT_PIXELS)
                top.plot([x0, x1], [y0, y1], color=GOLD, linewidth=2.0, zorder=6, solid_capstyle="round")
        node_style(top, s.active.nodes, s.active.values,
                   get_text("lab.interp.legend.nodes", n=s.n))
        selected = hovered[1] if isinstance(hovered, tuple) else s.chosen
        top.scatter([s.active.nodes[selected]], [s.active.values[selected]], s=155, facecolors="none", edgecolors=YELLOW,
                    linewidths=1.2, zorder=8)
        hint = get_text("lab.interp.drag_hint_narrow" if narrow else "lab.interp.drag_hint")
        if small:                                                   # under the tick labels, off the curves
            figure.text(8 / width, 6 / height, hint, color=GREY, fontsize=9, va="bottom", linespacing=1.3)
        else:
            top.text(0.02, 0.035, hint, transform=top.transAxes, color=GREY, fontsize=9, va="bottom")
        if s.distribution == "custom":
            if small:
                figure.text(1 - 8 / width, 6 / height, distribution_name("custom"), color=YELLOW, fontsize=9, ha="right",
                            va="bottom")
            else:
                top.text(0.98, 0.035, distribution_name("custom"), transform=top.transAxes, color=YELLOW, fontsize=9,
                         ha="right", va="bottom")
        mark_clipping(top, s.marks, *s.window, color)
        self.draw_hover(top, s, s.active.nodes[hovered[1]] if isinstance(hovered, tuple) else hovered)
        if small:                                                   # from the figure's left edge: the whole width
            top.legend(loc="upper left", bbox_to_anchor=(4 / width, 1 - 4 / height), bbox_transform=figure.transFigure,
                       frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK, handlelength=1.6, borderaxespad=0.2)
            return
        top.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=1 if narrow else 3,
                   frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK,
                   handlelength=2.6, borderaxespad=0.2, columnspacing=1.8)

    def draw_hover(self, ax, s: OverviewState, x) -> None:
        if x is None:
            return
        f = runge(x)
        nodes, values = s.active.nodes, s.active.values
        if s.strategy == "lagrange":
            p = interpolation.barycentric(nodes, interpolation.barycentric_weights(nodes), values, x)
            ax.axvline(x, color=YELLOW, linewidth=0.9, alpha=0.7, zorder=1)
            ax.scatter([x, x], [f, p], s=24, color=YELLOW, zorder=8, linewidths=0, clip_on=True)
            text = get_text("lab.interp.hover.point", x=short(x, 3), f=short(f), p=short(p),
                            e=short(abs(f - p), 3))
        else:
            k = interpolation.interval_of(nodes, x)
            a, b = nodes[k], nodes[k + 1]
            ax.axvspan(a, b, color=YELLOW, alpha=0.07, zorder=0, linewidth=0)
            piece = [t for t in s.grid if a <= t <= b]
            if s.strategy == "linear":
                p = interpolation.piecewise_linear(nodes, values, x)
                ax.plot(piece, [interpolation.piecewise_linear(nodes, values, t) for t in piece], color=YELLOW, linewidth=2.6,
                        zorder=5)
                slope = (values[k + 1] - values[k]) / (b - a)
                text = get_text("lab.interp.hover.linear", a=short(a, 3), b=short(b, 3), slope=short(slope, 3))
            else:
                slopes = s.active.slopes
                p = interpolation.piecewise_hermite(nodes, values, slopes, x)
                ax.plot(piece, [interpolation.piecewise_hermite(nodes, values, slopes, t) for t in piece], color=YELLOW,
                        linewidth=2.6, zorder=5)
                for i in (k, k + 1):
                    (x0, y0), (x1, y1) = segment(ax, nodes[i], values[i], slopes[i], TANGENT_PIXELS * 1.5)
                    ax.plot([x0, x1], [y0, y1], color=YELLOW, linewidth=2.2, zorder=7)
                text = get_text("lab.interp.hover.hermite", a=short(a, 3), b=short(b, 3),
                                m0=short(slopes[k], 3), m1=short(slopes[k + 1], 3))
            text += "   " + get_text("lab.interp.hover.values", f=short(f), p=short(p))
        ax.text(0.995, 0.975, text, transform=ax.transAxes, ha="right", va="top", color=YELLOW, fontsize=10, zorder=10)

    def hit(self, figure, s: OverviewState, event):
        if not figure.axes or event is None or event.inaxes is not figure.axes[0] or event.xdata is None:
            return None
        index = nearest(figure.axes[0], list(zip(s.active.nodes, s.active.values)), event, radius=14)
        if index is not None and 0 < index < s.n - 1:
            return ("node", index)
        return round(event.xdata, 3) if -1.0 <= event.xdata <= 1.0 else None

    def grabbable(self, hovered) -> bool:
        return isinstance(hovered, tuple) and hovered[0] == "node"

    def grab(self, figure, s: OverviewState, event):
        handle = self.hit(figure, s, event)
        if not self.grabbable(handle):
            return None
        self.grip = s.active.nodes[handle[1]] - event.xdata
        return handle

    def move_node(self, s: OverviewState, settings: dict, index: int, x: float) -> dict | None:
        """Move within the open neighbour interval: invalid moves keep the previous distinct, ordered nodes."""
        if not 0 < index < s.n - 1 or not isfinite(x) or not s.active.nodes[index - 1] < x < s.active.nodes[index + 1]:
            return None
        nodes = list(s.active.nodes)
        nodes[index] = x
        return settings | {"positions": tuple(nodes), "chosen": index}

    def drag(self, figure, s: OverviewState, handle, event, settings: dict) -> dict | None:
        if (not self.grabbable(handle) or not figure.axes or event.inaxes is not figure.axes[0]
                or event.xdata is None):
            return None
        return self.move_node(s, settings, handle[1], event.xdata + self.grip)

    def press(self, key: str, s: OverviewState, settings: dict) -> dict | None:
        if key in ("up", "down"):
            index = 1 + (s.chosen - 1 + (1 if key == "up" else -1)) % (s.n - 2)
            return settings | {"chosen": index}
        if key in ("left", "right"):
            x = round(s.active.nodes[s.chosen] + (0.01 if key == "right" else -0.01), 12)
            return self.move_node(s, settings, s.chosen, x)
        return None

    # ------------------------------------------------------------------ reading
    def metrics(self, s: OverviewState) -> list[Metric]:
        n = s.n
        if s.strategy == "lagrange":
            shape = get_text("lab.interp.metric.shape.lagrange", degree=n - 1)
        else:
            shape = get_text(f"lab.interp.metric.shape.{s.strategy}", pieces=n - 1)
        data = (get_text("lab.interp.metric.data_values", n=n) if s.active.slopes is None
                else get_text("lab.interp.metric.data_slopes", n=n))
        return [Metric(get_text("lab.interp.metric.nodes"), f"n = {n}", "plain", nodes_name(s.distribution)),
                Metric(get_text("lab.interp.metric.strategy"), strategy_name(s.strategy), "accent", shape),
                Metric(get_text("lab.interp.metric.data"), data, "plain", get_text("lab.interp.metric.data_tip")),
                Metric(get_text("lab.interp.metric.error"), sci(s.active.error, 3), "error",
                       get_text("lab.interp.metric.error_tip", x=short(s.active.where, 3)))]

    def note(self, s: OverviewState) -> str:
        if s.distribution == "custom":
            return get_text("lab.interp.note.custom")
        if s.strategy == "lagrange":
            return get_text(f"lab.interp.note.{s.distribution}")
        return get_text(f"lab.interp.note.{s.strategy}")

    def caption(self, s: OverviewState) -> str:
        return get_text("lab.interp.caption", points=CHECK_POINTS)

    def alert(self, s: OverviewState) -> str:
        if not s.marks:
            return ""
        far = max(s.marks, key=lambda mark: abs(mark[1]))[1]
        return get_text("lab.scale.outside", value=short(far, 3))

    def notice(self, s: OverviewState) -> str:
        return get_text("lab.scale.fitted") if s.custom else ""        # a scale change is never silent

# ------------------------------------------------------------------------------
# Fundamentals 1: the Lagrange basis
# ------------------------------------------------------------------------------
BASIS_NODES = tuple(interpolation.equally_spaced_nodes(5, -1.0, 1.0))    # the Overview's opening: five equally spaced nodes
BASIS_VALUES = tuple(runge(x) for x in BASIS_NODES)                      # with Runge's values, free to be dragged from there
BASIS_WINDOW = REFERENCE_WINDOW
BASIS_SPAN = (-1.08, 1.08)
BASIS_SAMPLES = 301

@dataclass(frozen=True)
class BasisState:
    values: tuple[float, ...]
    chosen: int
    xs: tuple[float, ...]
    p: tuple[float, ...]
    basis: tuple[tuple[float, ...], ...]          # L_j on xs
    degree: int                                   # the degree p actually has (at most n - 1)
    partition: float                              # the sampled max of |sum of L_j - 1|
    marks: tuple[tuple[float, float], ...]

def actual_degree(nodes, values) -> int:
    """The degree of the interpolating polynomial: its last nonzero divided difference (rounding put aside)."""
    coefficients = interpolation.divided_differences(nodes, values)
    scale = max(1.0, max(abs(v) for v in values))
    degree = 0
    for k, c in enumerate(coefficients):
        if abs(c) > 1e-9 * scale:
            degree = k
    return degree

class BasisLab(Lab):
    """The Overview's five nodes and values of Runge's function, the values dragged from there: p = sum of y_i L_i,
    and the basis polynomial L_i chosen."""

    def __init__(self):
        n = len(BASIS_NODES)
        self.nodes = BASIS_NODES
        self.controls = (Control("chosen", get_text("lab.basis.chosen"), tuple(range(n)), n // 2,
                                 names=tuple(f"L{chr(0x2080 + i)}" for i in range(n)), tip=get_text("lab.basis.chosen_tip")),)
        self.actions = (Action("align", get_text("lab.basis.align"), get_text("lab.basis.align_tip")),)
        self.data = {"values": BASIS_VALUES}
        self.grip = 0.0
        self.height = 360
        low, high = BASIS_SPAN
        self.xs = tuple(low + (high - low) * k / (BASIS_SAMPLES - 1) for k in range(BASIS_SAMPLES))
        self.reference = tuple(runge(x) for x in self.xs)

    def state(self, settings: dict) -> BasisState:
        values = tuple(settings["values"])
        p = tuple(interpolation.lagrange(self.nodes, values, x) for x in self.xs)
        basis = tuple(tuple(interpolation.lagrange_basis(self.nodes, j, x) for x in self.xs) for j in range(len(self.nodes)))
        partition = max(abs(sum(column) - 1.0) for column in zip(*basis))
        return BasisState(values, settings["chosen"], self.xs, p, basis, actual_degree(self.nodes, values), partition,
                          tuple(outside(self.xs, p, *BASIS_WINDOW)))

    def draw(self, figure, s: BasisState, hovered) -> None:
        top, bottom = lab_axes(figure, ((0.07, 0.42, 0.91, 0.5), (0.07, 0.09, 0.91, 0.25)), CARD)
        i = s.chosen
        top.axhline(0, color=DARK_GREY, linewidth=0.8)
        top.plot(s.xs, self.reference, color=SLATE, linewidth=2.8, zorder=2, solid_capstyle="round",
                 label=get_text("lab.interp.legend.reference"))
        top.plot(s.xs, s.p, color=BLUE, linewidth=2.3, zorder=4, label=get_text("lab.basis.legend.p"))
        top.plot(s.xs, [s.values[i] * L for L in s.basis[i]], color=YELLOW, linewidth=1.4, linestyle=(0, (5, 3)), zorder=3,
                 label=get_text("lab.basis.legend.share", i=i))
        node_style(top, self.nodes, s.values, get_text("lab.basis.legend.nodes"), size=60)
        top.scatter([self.nodes[i]], [s.values[i]], s=180, facecolors="none", edgecolors=YELLOW, linewidths=1.8, zorder=8)
        if hovered is not None:
            top.scatter([self.nodes[hovered]], [s.values[hovered]], s=180, facecolors="none", edgecolors=WHITE, linewidths=1.2,
                        zorder=8)
        top.set_xlim(*BASIS_SPAN)
        top.set_ylim(*BASIS_WINDOW)
        mark_clipping(top, s.marks, *BASIS_WINDOW, BLUE)
        legend(top, "upper left", 2)
        for j, L in enumerate(s.basis):
            if j != i:
                bottom.plot(s.xs, L, color=GREY, linewidth=0.9, alpha=0.55)
        bottom.plot(s.xs, s.basis[i], color=YELLOW, linewidth=2.0)
        bottom.axhline(0, color=DARK_GREY, linewidth=0.8)
        bottom.axhline(1, color=DARK_GREY, linewidth=0.8, linestyle=(0, (2, 3)))
        for j, x in enumerate(self.nodes):
            mine = j == i
            bottom.scatter([x], [1.0 if mine else 0.0], s=40, zorder=5, facecolors=YELLOW if mine else CARD,
                           edgecolors=YELLOW, linewidths=1.4)
        bottom.set_xlim(*BASIS_SPAN)
        bottom.set_ylim(-0.9, 1.6)
        bottom.set_ylabel(f"L{chr(0x2080 + i)}(x)", color=GREY, fontsize=9)

    def hit(self, figure, s: BasisState, event):
        return nearest(figure.axes[0], list(zip(self.nodes, s.values)), event, radius=14) if figure.axes else None

    def grab(self, figure, s: BasisState, event):
        handle = self.hit(figure, s, event)
        if handle is not None:
            self.grip = s.values[handle] - event.ydata                 # the point keeps its distance from the pointer
        return handle

    def drag(self, figure, s: BasisState, handle, event, settings: dict) -> dict | None:
        if event.inaxes is not figure.axes[0] or event.ydata is None:
            return None
        values = list(settings["values"])
        values[handle] = round(min(max(event.ydata + self.grip, BASIS_WINDOW[0]), BASIS_WINDOW[1]), 2)
        return settings | {"values": tuple(values), "chosen": handle}

    def press(self, key: str, s: BasisState, settings: dict) -> dict | None:
        i = settings["chosen"]
        if key in ("left", "right"):
            return settings | {"chosen": (i + (1 if key == "right" else -1)) % len(self.nodes)}
        values = list(settings["values"])
        values[i] = round(values[i] + (0.1 if key == "up" else -0.1), 2)
        return settings | {"values": tuple(values)}

    def act(self, key: str, s: BasisState, settings: dict) -> dict:
        y0, y1 = settings["values"][0], settings["values"][-1]
        a, b = self.nodes[0], self.nodes[-1]
        return settings | {"values": tuple(y0 + (y1 - y0) * (x - a) / (b - a) for x in self.nodes)}

    def metrics(self, s: BasisState) -> list[Metric]:
        n = len(self.nodes)
        at_nodes = ", ".join(f"{interpolation.lagrange_basis(self.nodes, s.chosen, x) + 0.0:.3g}" for x in self.nodes)
        return [Metric(get_text("lab.basis.metric.nodes"), get_text("lab.basis.metric.nodes_value", n=n)),
                Metric(get_text("lab.basis.metric.degree"), get_text("lab.basis.metric.degree_value", degree=s.degree, most=n - 1),
                       "accent", get_text("lab.basis.metric.degree_tip")),
                Metric(get_text("lab.basis.metric.at_nodes", i=chr(0x2080 + s.chosen)), f"({at_nodes})"),
                Metric(get_text("lab.basis.metric.partition"), sci(s.partition, 2), "ok", get_text("lab.basis.metric.partition_tip"))]

    def note(self, s: BasisState) -> str:
        most = len(self.nodes) - 1
        return get_text("lab.basis.note_low", most=most) if s.degree < most else get_text("lab.basis.note")

    def caption(self, s: BasisState) -> str:
        return get_text("lab.basis.caption")

    def alert(self, s: BasisState) -> str:
        return get_text("lab.scale.outside_plain") if s.marks else ""

# ------------------------------------------------------------------------------
# Fundamentals 1 (finite elements): two linear elements against one global polynomial
# ------------------------------------------------------------------------------
SHAPE_NODES = (0.0, 1.0, 2.0)
SHAPE_VALUES = (0.2, 1.0, 0.6)

@dataclass(frozen=True)
class ShapeState:
    xs: tuple[float, ...]
    field: tuple[float, ...]
    hats: tuple[tuple[float, ...], ...]
    global_curve: tuple[float, ...] | None

class ShapeLab(Lab):
    """u_h = sum of N_i u_i on two linear elements: each hat is 1 at its node, 0 at the others, local to its elements."""

    def __init__(self):
        self.controls = (Control("global", get_text("lab.shape.global"), (False, True), 0, check=True,
                                 tip=get_text("lab.shape.global_tip")),)
        self.height = 300
        self.xs = tuple(2.0 * k / 400 for k in range(401))

    def hat(self, i: int, x: float) -> float:
        values = [1.0 if j == i else 0.0 for j in range(len(SHAPE_NODES))]
        return interpolation.piecewise_linear(SHAPE_NODES, values, x)

    def state(self, settings: dict) -> ShapeState:
        field = tuple(interpolation.piecewise_linear(SHAPE_NODES, SHAPE_VALUES, x) for x in self.xs)
        hats = tuple(tuple(self.hat(i, x) for x in self.xs) for i in range(len(SHAPE_NODES)))
        curve = tuple(interpolation.lagrange(SHAPE_NODES, SHAPE_VALUES, x) for x in self.xs) if settings["global"] else None
        return ShapeState(self.xs, field, hats, curve)

    def draw(self, figure, s: ShapeState, hovered) -> None:
        top, bottom = lab_axes(figure, ((0.07, 0.5, 0.9, 0.42), (0.07, 0.1, 0.9, 0.3)), CARD)
        for x in SHAPE_NODES:
            for ax in (top, bottom):
                ax.axvline(x, color=DARK_GREY, linewidth=0.8, linestyle=(0, (2, 3)))
        top.plot(s.xs, s.field, color=GOLD, linewidth=2.3, label=get_text("lab.shape.legend.field"))
        if s.global_curve is not None:
            top.plot(s.xs, s.global_curve, color=BLUE, linewidth=1.5, linestyle=(0, (5, 3)), label=get_text("lab.shape.legend.global"))
        node_style(top, SHAPE_NODES, SHAPE_VALUES, get_text("lab.shape.legend.nodes"))
        top.set_ylim(-0.1, 1.35)
        legend(top, "upper left", 3)
        for i, hat in enumerate(s.hats):
            mine = i == hovered
            bottom.plot(s.xs, hat, color=YELLOW if mine else TEAL, linewidth=2.2 if mine else 1.3, alpha=1 if mine else 0.8)
            bottom.text(SHAPE_NODES[i], 1.08, f"N{chr(0x2080 + i)}", ha="center", va="bottom", color=YELLOW if mine else TEAL,
                        fontsize=10)
        bottom.set_ylim(-0.1, 1.35)
        for ax in (top, bottom):
            ax.set_xlim(-0.08, 2.08)
        top.tick_params(labelbottom=False)
        for k, (a, b) in enumerate(zip(SHAPE_NODES, SHAPE_NODES[1:]), start=1):
            bottom.text((a + b) / 2, -0.08, get_text("lab.shape.element", k=k), ha="center", va="top", color=GREY, fontsize=8)

    def hit(self, figure, s: ShapeState, event):
        if not figure.axes:
            return None
        return nearest(figure.axes[0], list(zip(SHAPE_NODES, SHAPE_VALUES)), event, radius=16)

    def metrics(self, s: ShapeState) -> list[Metric]:
        sums = max(abs(sum(column) - 1.0) for column in zip(*s.hats))
        items = [Metric(get_text("lab.shape.metric.elements"), get_text("lab.shape.metric.elements_value")),
                 Metric(get_text("lab.shape.metric.partition"), sci(sums, 2), "ok")]
        if s.global_curve is not None:
            gap = max(abs(a - b) for a, b in zip(s.field, s.global_curve))
            items.append(Metric(get_text("lab.shape.metric.gap"), short(gap, 3), "plain", get_text("lab.shape.metric.gap_tip")))
        return items

    def note(self, s: ShapeState) -> str:
        return get_text("lab.shape.note_global" if s.global_curve is not None else "lab.shape.note")

# ------------------------------------------------------------------------------
# Fundamentals 2: the same n, three constructions
# ------------------------------------------------------------------------------
RELIABILITY = (("lagrange", "uniform"), ("lagrange", "chebyshev"), ("linear", "uniform"))
VIEWS = ("curves", "convergence", "nodal")
COUNTS = tuple(range(3, 22))

@dataclass(frozen=True)
class ReliabilityState:
    n: int
    view: str
    shown: tuple[Interpolant, ...]
    window: tuple[float, float]
    custom: bool
    marks: tuple[tuple[tuple[float, float], ...], ...]
    convergence: dict | None             # (strategy, distribution) -> sampled errors for every n of COUNTS
    nodal: tuple[tuple[float, ...], tuple[float, ...]] | None     # |w(x)| for equally spaced and Chebyshev nodes

def node_polynomial(nodes, x: float) -> float:
    """w(x) = (x - x_0)(x - x_1)...(x - x_{n-1}): the factor of the nodes in the interpolation error."""
    product = 1.0
    for node in nodes:
        product = product * (x - node)
    return product

class ReliabilityLab(Lab):
    """If every construction passes through the data, why can their curves differ so much?"""

    def __init__(self):
        self.cache = InterpolantCache(check_grid())
        self.controls = (
            Control("n", get_text("lab.interp.nodes"), COUNTS, COUNTS.index(11), lambda n: f"n = {n}", shortcuts=(5, 11, 21)),
            Control("view", get_text("lab.reliability.view"), VIEWS, 0,
                    names=tuple(get_text(f"lab.reliability.view.{v}") for v in VIEWS)))
        self.actions = (fit_action(),)
        self.data = {"fit": False}
        self.height = 380
        self.tools_row = True
        self.errors: dict | None = None

    def convergence(self) -> dict:
        if self.errors is None:
            self.errors = {key: tuple(self.cache.get(*key, n).error for n in COUNTS) for key in RELIABILITY}
        return self.errors

    def state(self, settings: dict) -> ReliabilityState:
        n, view = settings["n"], settings["view"]
        shown = tuple(self.cache.get(strategy, distribution, n) for strategy, distribution in RELIABILITY)
        window = REFERENCE_WINDOW
        if settings["fit"]:
            window = fitted([v for item in shown for v in item.curve] + list(self.cache.reference))
        marks = tuple(tuple(outside(self.cache.grid, item.curve, *window)) for item in shown)
        nodal = None
        if view == "nodal":
            grid = self.cache.grid
            nodal = (tuple(abs(node_polynomial(shown[0].nodes, x)) for x in grid),
                     tuple(abs(node_polynomial(shown[1].nodes, x)) for x in grid))
        return ReliabilityState(n, view, shown, window, settings["fit"], marks,
                                self.convergence() if view == "convergence" else None, nodal)

    def draw(self, figure, s: ReliabilityState, hovered) -> None:
        if s.view == "curves":
            self.draw_curves(figure, s)
        elif s.view == "convergence":
            self.draw_convergence(figure, s)
        else:
            self.draw_nodal(figure, s)

    def draw_curves(self, figure, s: ReliabilityState) -> None:
        left, bottom, width, height = box(figure, top=44)
        third = width / 3
        boxes = tuple((left + k * third, bottom, third - 0.025, height) for k in range(3))
        axes = lab_axes(figure, boxes, CARD)
        grid, reference = self.cache.grid, self.cache.reference
        for k, (ax, item, marks) in enumerate(zip(axes, s.shown, s.marks)):
            color = COLORS[item.strategy]
            ax.axhline(0, color=DARK_GREY, linewidth=0.8)
            ax.plot(grid, reference, color=SLATE, linewidth=2.2)
            ax.plot(grid, item.curve, color=color, linewidth=2.0)
            node_style(ax, item.nodes, item.values, size=28 if s.n > 11 else 38)
            ax.set_xlim(-1.08, 1.08)
            ax.set_ylim(*s.window)
            mark_clipping(ax, marks, *s.window, color)
            ax.set_title(get_text(f"lab.interp.strategy_button.{item.strategy}"), color=color, fontsize=10, loc="left", pad=16)
            ax.text(0.0, 1.015, get_text("lab.reliability.panel_error", nodes=nodes_name(item.distribution),
                                         error=short(item.error, 3)),
                    transform=ax.transAxes, color=GREY, fontsize=8.5, va="bottom")
            if k:
                ax.tick_params(labelleft=False)

    def draw_convergence(self, figure, s: ReliabilityState) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=34, bottom=44, left=64),), CARD)
        for strategy, distribution in RELIABILITY:
            errors = s.convergence[(strategy, distribution)]
            dashed = distribution == "chebyshev"
            ax.semilogy(COUNTS, errors, color=COLORS[strategy], linewidth=1.8, marker="o", markersize=4,
                        linestyle=(0, (5, 3)) if dashed else "-", label=configuration_name(strategy, distribution))
        ax.axvline(s.n, color=YELLOW, linewidth=0.9, alpha=0.8)
        ax.set_xlim(COUNTS[0] - 0.5, COUNTS[-1] + 0.5)
        ax.set_xticks(COUNTS[::2])
        ax.set_xlabel(get_text("lab.reliability.axis_n"), color=GREY, fontsize=9)
        ax.set_ylabel(get_text("lab.reliability.axis_error"), color=GREY, fontsize=9)
        ax.grid(True, which="major", color=DARK_GREY, linewidth=0.5, alpha=0.6)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK)

    def draw_nodal(self, figure, s: ReliabilityState) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=34, bottom=44, left=64),), CARD)
        grid = self.cache.grid
        for values, (strategy, distribution), dashed in zip(s.nodal, RELIABILITY[:2], (False, True)):
            positive = [v if v > 0 else float("nan") for v in values]
            ax.semilogy(grid, positive, color=BLUE if not dashed else TEAL, linewidth=1.6,
                        linestyle=(0, (5, 3)) if dashed else "-",
                        label=get_text("lab.reliability.nodal_label", distribution=nodes_name(distribution)))
            ax.axhline(max(values), color=BLUE if not dashed else TEAL, linewidth=0.8, alpha=0.6,
                       linestyle=(0, (5, 3)) if dashed else "-")
        ax.set_xlim(-1.04, 1.04)
        ax.set_xlabel("x", color=GREY, fontsize=9)
        ax.set_ylabel("|ω(x)|", color=GREY, fontsize=9)
        low = min(min(v for v in values if v > 0) for values in s.nodal)
        ax.set_ylim(max(low, 1e-3 * max(max(s.nodal[0]), max(s.nodal[1])) * 1e-3), 4 * max(max(s.nodal[0]), max(s.nodal[1])))
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK)
        ax.text(0.995, 0.97, get_text("lab.reliability.nodal_scale"), transform=ax.transAxes, ha="right", va="top", color=GREY,
                fontsize=8)

    def enabled(self, key: str, s: ReliabilityState) -> bool:
        return s.view == "curves"

    def metrics(self, s: ReliabilityState) -> list[Metric]:
        if s.view == "nodal":
            uniform, chebyshev = (max(values) for values in s.nodal)
            return [Metric(get_text("lab.reliability.metric.nodal", distribution=nodes_name("uniform")), sci(uniform, 3)),
                    Metric(get_text("lab.reliability.metric.nodal", distribution=nodes_name("chebyshev")), sci(chebyshev, 3)),
                    Metric(get_text("lab.reliability.metric.ratio"), short(uniform / chebyshev, 3), "accent")]
        return [Metric(get_text("lab.reliability.metric.error", name=configuration_name(item.strategy, item.distribution)),
                       sci(item.error, 3), "error", get_text("lab.interp.metric.error_tip", x=short(item.where, 3)))
                for item in s.shown]

    def note(self, s: ReliabilityState) -> str:
        return get_text(f"lab.reliability.note.{s.view}")

    def caption(self, s: ReliabilityState) -> str:
        return get_text("lab.reliability.caption", points=CHECK_POINTS)

    def alert(self, s: ReliabilityState) -> str:
        if s.view != "curves" or not any(s.marks):
            return ""
        far = max((mark for marks in s.marks for mark in marks), key=lambda mark: abs(mark[1]))[1]
        return get_text("lab.scale.outside", value=short(far, 3))

    def notice(self, s: ReliabilityState) -> str:
        return get_text("lab.scale.fitted") if s.custom and s.view == "curves" else ""

# ------------------------------------------------------------------------------
# Fundamentals 3: Hermite, values and slopes
# ------------------------------------------------------------------------------
ONE_NODES = (0.0, 0.5)                  # a piece of the Overview's cubic Hermite with 5 nodes; h = 0.5, not 1
ONE_VALUES = tuple(runge(x) for x in ONE_NODES)
ONE_SLOPES = tuple(runge_slope(x) for x in ONE_NODES)
TWO_NODES = (0.0, 0.5, 1.0)             # that piece and its neighbour: not mirror images, so that p'' jumps where they meet
TWO_VALUES = tuple(runge(x) for x in TWO_NODES)
TWO_SLOPES = tuple(runge_slope(x) for x in TWO_NODES)
HERMITE_WINDOW = REFERENCE_WINDOW
HANDLE_PIXELS = 46

@dataclass(frozen=True)
class Piece:
    x0: float
    x1: float
    y0: float
    y1: float
    m0: float
    m1: float

    def value(self, x: float) -> float:
        return interpolation.cubic_hermite(self.x0, self.x1, self.y0, self.y1, self.m0, self.m1, x)

    def slope(self, x: float) -> float:
        return interpolation.cubic_hermite_slope(self.x0, self.x1, self.y0, self.y1, self.m0, self.m1, x)

    def curvature(self, x: float) -> float:
        return interpolation.cubic_hermite_curvature(self.x0, self.x1, self.y0, self.y1, self.m0, self.m1, x)

    def samples(self, count: int = 161) -> tuple[float, ...]:
        return tuple(interpolation.equally_spaced_nodes(count, self.x0, self.x1))

@dataclass(frozen=True)
class HermiteState:
    mode: str                           # "one" or "two"
    shared: bool
    nodes: tuple[float, ...]
    values: tuple[float, ...]
    slopes: tuple[float, ...]           # the slope of each node (the left side of the middle node, when not shared)
    right: float | None                 # the slope on the right side of the middle node, when not shared
    pieces: tuple[Piece, ...]
    parts: bool
    marks: tuple[tuple[float, float], ...]

class HermiteLab(Lab):
    """A cubic from two values and two slopes, starting as a piece of the Overview's Hermite interpolant of Runge's
    function; two pieces that share the middle value, and its slope or not."""

    def __init__(self):
        self.controls = (
            Control("mode", get_text("lab.hermite.mode"), ("one", "two"), 0,
                    names=(get_text("lab.hermite.mode.one"), get_text("lab.hermite.mode.two"))),
            Control("shared", get_text("lab.hermite.shared"), (False, True), 1, check=True, visible=lambda s: s["mode"] == "two",
                    tip=get_text("lab.hermite.shared_tip")),
            Control("parts", get_text("lab.hermite.parts"), (False, True), 0, check=True,
                    visible=lambda s: s["mode"] == "one", tip=get_text("lab.hermite.parts_tip")))
        self.data = {"one_values": ONE_VALUES, "one_slopes": ONE_SLOPES, "two_values": TWO_VALUES, "two_slopes": TWO_SLOPES,
                     "two_right": TWO_SLOPES[1]}
        self.grip = (0.0, 0.0)
        self.height = 390

    def state(self, settings: dict) -> HermiteState:
        mode = settings["mode"]
        if mode == "one":
            nodes, values, slopes = ONE_NODES, tuple(settings["one_values"]), tuple(settings["one_slopes"])
            pieces = (Piece(nodes[0], nodes[1], values[0], values[1], slopes[0], slopes[1]),)
            right = None
        else:
            nodes, values, slopes = TWO_NODES, tuple(settings["two_values"]), tuple(settings["two_slopes"])
            right = None if settings["shared"] else settings["two_right"]
            middle = slopes[1] if right is None else right
            pieces = (Piece(nodes[0], nodes[1], values[0], values[1], slopes[0], slopes[1]),
                      Piece(nodes[1], nodes[2], values[1], values[2], middle, slopes[2]))
        marks = []
        for piece in pieces:
            xs = piece.samples()
            marks += outside(xs, [piece.value(x) for x in xs], *HERMITE_WINDOW)
        return HermiteState(mode, settings["shared"], nodes, values, slopes, right, pieces, settings["parts"] and mode == "one",
                            tuple(marks))

    # ------------------------------------------------------------------ handles
    def handles(self, ax, s: HermiteState) -> list[tuple[tuple, tuple[float, float]]]:
        """(what, where) of every handle: ("value", i) on a node, ("slope", i, side) at the ends of its tangent."""
        result = []
        for i, (x, y) in enumerate(zip(s.nodes, s.values)):
            result.append((("value", i, 0), (x, y)))
            if s.right is not None and i == 1:
                result.append((("slope", 1, -1), segment(ax, x, y, s.slopes[1], -HANDLE_PIXELS, both=False)[1]))
                result.append((("slope", 1, 1), segment(ax, x, y, s.right, HANDLE_PIXELS, both=False)[1]))
                continue
            a, b = segment(ax, x, y, s.slopes[i], 2 * HANDLE_PIXELS)
            result.append((("slope", i, -1), a))
            result.append((("slope", i, 1), b))
        return result

    def draw(self, figure, s: HermiteState, hovered) -> None:
        lower = s.mode == "two" or s.parts
        boxes = ((0.07, 0.42, 0.91, 0.5), (0.07, 0.09, 0.91, 0.24)) if lower else ((0.07, 0.1, 0.91, 0.82),)
        axes = lab_axes(figure, boxes, CARD)
        top = axes[0]
        low, high = s.nodes[0], s.nodes[-1]
        margin = 0.2 * (high - low)
        top.set_xlim(low - margin, high + margin)
        top.set_ylim(*HERMITE_WINDOW)
        top.axhline(0, color=DARK_GREY, linewidth=0.8)
        span = tuple(interpolation.equally_spaced_nodes(201, low - margin, high + margin))
        top.plot(span, [runge(x) for x in span], color=SLATE, linewidth=2.8, zorder=2, solid_capstyle="round",
                 label=get_text("lab.interp.legend.reference"))
        for k, piece in enumerate(s.pieces):
            xs = piece.samples()
            top.plot(xs, [piece.value(x) for x in xs], color=GREEN, linewidth=2.4, zorder=4,
                     label=get_text("lab.hermite.legend.cubic") if k == 0 else None)
        handles = self.handles(top, s)
        for (kind, i, side), (hx, hy) in handles:
            if kind != "slope":
                continue
            mine = hovered == (kind, i, side)
            top.plot([s.nodes[i], hx], [s.values[i], hy], color=YELLOW if mine else GOLD, linewidth=2.4, zorder=5,
                     solid_capstyle="round")
            top.scatter([hx], [hy], s=60 if mine else 44, color=YELLOW if mine else GOLD, zorder=6, linewidths=0)
        node_style(top, s.nodes, s.values, get_text("lab.hermite.legend.nodes"), size=64)
        if hovered is not None and hovered[0] == "value":
            top.scatter([s.nodes[hovered[1]]], [s.values[hovered[1]]], s=190, facecolors="none", edgecolors=YELLOW,
                        linewidths=1.6, zorder=8)
        mark_clipping(top, s.marks, *HERMITE_WINDOW, GREEN)
        top.plot([], [], color=GOLD, linewidth=2.4, label=get_text("lab.hermite.legend.slopes"))
        legend(top, "upper left", 2)
        if s.mode == "two":
            self.draw_curvature(axes[1], s)
            top.tick_params(labelbottom=False)
        elif s.parts:
            self.draw_parts(axes[1], s)
            top.tick_params(labelbottom=False)

    def draw_curvature(self, ax, s: HermiteState) -> None:
        reach = 0.0
        for piece in s.pieces:
            xs = piece.samples()
            values = [piece.curvature(x) for x in xs]
            reach = max(reach, max(abs(v) for v in values))
            ax.plot(xs, values, color=TEAL, linewidth=1.8)
            ax.scatter([xs[0], xs[-1]], [values[0], values[-1]], s=22, color=TEAL, zorder=5, linewidths=0)
        ax.axhline(0, color=DARK_GREY, linewidth=0.8)
        ax.axvline(s.nodes[1], color=DARK_GREY, linewidth=0.8, linestyle=(0, (2, 3)))
        ax.set_xlim(*ax.figure.axes[0].get_xlim())
        ax.set_ylim(-1.25 * (reach or 1.0), 1.25 * (reach or 1.0))
        ax.set_ylabel("p″(x)", color=GREY, fontsize=9)

    def draw_parts(self, ax, s: HermiteState) -> None:
        piece = s.pieces[0]
        h = piece.x1 - piece.x0
        xs = piece.samples()
        terms = ((0, piece.y0, "H₀₀ y₀"), (1, h * piece.m0, "h H₁₀ m₀"), (2, piece.y1, "H₀₁ y₁"), (3, h * piece.m1, "h H₁₁ m₁"))
        colors = (BLUE, GOLD, TEAL, RED)
        for (k, weight, label), color in zip(terms, colors):
            ax.plot(xs, [interpolation.hermite_basis((x - piece.x0) / h)[k] * weight for x in xs], color=color, linewidth=1.4,
                    label=label)
        ax.axhline(0, color=DARK_GREY, linewidth=0.8)
        ax.set_xlim(*ax.figure.axes[0].get_xlim())
        legend(ax, "upper right", 4)

    def hit(self, figure, s: HermiteState, event):
        if not figure.axes or event is None or event.inaxes is not figure.axes[0]:
            return None
        handles = self.handles(figure.axes[0], s)
        k = nearest(figure.axes[0], [where for _what, where in handles], event, radius=14)
        return None if k is None else handles[k][0]

    def grab(self, figure, s: HermiteState, event):
        handle = self.hit(figure, s, event)
        if handle is not None:                                          # the handle keeps its distance from the pointer
            hx, hy = dict(self.handles(figure.axes[0], s))[handle]
            self.grip = (hx - event.xdata, hy - event.ydata)
        return handle

    def drag(self, figure, s: HermiteState, handle, event, settings: dict) -> dict | None:
        if event.inaxes is not figure.axes[0] or event.xdata is None:
            return None
        kind, i, side = handle
        prefix = s.mode
        x, y = event.xdata + self.grip[0], event.ydata + self.grip[1]
        if kind == "value":
            values = list(settings[f"{prefix}_values"])
            values[i] = round(min(max(y, HERMITE_WINDOW[0]), HERMITE_WINDOW[1]), 2)
            return settings | {f"{prefix}_values": tuple(values)}
        dx = x - s.nodes[i]
        if abs(dx) < 1e-3 or dx * side < 0:
            return None
        slope = round((y - s.values[i]) / dx, 2)
        if s.right is not None and i == 1 and side > 0:
            return settings | {"two_right": slope}
        slopes = list(settings[f"{prefix}_slopes"])
        slopes[i] = slope
        return settings | {f"{prefix}_slopes": tuple(slopes)}

    def metrics(self, s: HermiteState) -> list[Metric]:
        if s.mode == "one":
            piece = s.pieces[0]
            checks = (("p(x₀) − y₀", piece.value(piece.x0) - piece.y0), ("p(x₁) − y₁", piece.value(piece.x1) - piece.y1),
                      ("p′(x₀) − m₀", piece.slope(piece.x0) - piece.m0), ("p′(x₁) − m₁", piece.slope(piece.x1) - piece.m1))
            return ([Metric("h = x₁ − x₀", short(piece.x1 - piece.x0, 3))]
                    + [Metric(title, sci(value, 2), "ok", get_text("lab.hermite.metric.check_tip")) for title, value in checks])
        left, right = s.pieces
        x = s.nodes[1]
        jumps = ((get_text("lab.hermite.metric.jump_value"), right.value(x) - left.value(x)),
                 (get_text("lab.hermite.metric.jump_slope"), right.slope(x) - left.slope(x)),
                 (get_text("lab.hermite.metric.jump_curvature"), right.curvature(x) - left.curvature(x)))
        return [Metric(title, sci(value, 3), "ok" if abs(value) < 1e-12 else "error", get_text("lab.hermite.metric.jump_tip"))
                for title, value in jumps]

    def note(self, s: HermiteState) -> str:
        if s.mode == "one":
            return get_text("lab.hermite.note.one")
        return get_text("lab.hermite.note.shared" if s.right is None else "lab.hermite.note.separate")

    def caption(self, s: HermiteState) -> str:
        return get_text(f"lab.hermite.caption.{s.mode}")

    def alert(self, s: HermiteState) -> str:
        return get_text("lab.scale.outside_plain") if s.marks else ""
