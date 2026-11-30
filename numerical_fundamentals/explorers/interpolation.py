# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5 (the app's chapter 4), Interpolation: its laboratory, without Qt (explorers/lab.py).

InterpolationLab, the Overview: Runge's function f(x) = 1/(1 + 25x^2) on [-1, 1] and its interpolant through n
nodes by one global polynomial (Lagrange, equally spaced or Chebyshev nodes), straight lines between nodes, or cubic
Hermite pieces (values and the analytic slopes f'); the largest error sampled on a fixed checking grid; a stable
scale, or one fitted to the curve on demand. Interior nodes move horizontally along the function, endpoints stay
fixed, and moves at or beyond a neighbour are rejected. Up/Down selects an interior node; Left/Right moves it.
Custom positions are kept across strategies; a count or distribution change clears them. Custom curves are cached
only for the current node positions, never for the history of a drag.

Every curve is computed by the readable cores of interpolation.py on the samples where it is drawn; the checking grid
is not data given to the interpolant. Numbers keep the decimal point in every language.
"""
from dataclasses import dataclass
from math import isfinite

from numerical_fundamentals import interpolation
from numerical_fundamentals.explorers.base import Control, nearest, sci, short
from numerical_fundamentals.explorers.lab import (LEGEND_INK, LEGEND_SIZE, LINK, PHONE, Action, Lab, Metric, box, fitted,
                                                  lab_axes, mark_clipping, outside, page_link, phone, segment, size)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, SLATE, WHITE, YELLOW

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
        """The topic of what is on screen, which names the code command (lab.interp.why.<topic>): one polynomial on
        equally spaced nodes is the construction itself; other nodes, or pieces, are the two decisions against its
        error."""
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
