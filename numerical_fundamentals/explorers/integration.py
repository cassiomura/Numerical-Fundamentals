# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: integration.py
# ==============================================================================
"""
Chapter 6 (the app's chapter 5), Numerical integration: its laboratory, without Qt (explorers/lab.py).

QuadratureLab, the Overview: one integrand, one plot of the rule chosen (the composite trapezoidal rule with N = m - 1
subintervals, Simpson's with N = m - 1 even, or Gauss-Legendre with n = m points) against the exact integral, and
the signed contributions of Gauss as rectangles of width W_i and height f(x_i), and the errors |Q - I| of the
three rules at the same m in a panel inside the figure (below the plot when narrow); the error against m on demand.

Every result comes from the readable cores of integration.py. The evaluations of f are counted while a core runs
(Counted); the samples that draw the curves do not go through the counter. Numbers keep the decimal point in every
language. A difference at the size of rounding is said as such: (m + 1) eps sum |W_i f(x_i)| is its scale, not a bound.
"""
import math
import sys
from dataclasses import dataclass
from typing import Callable

from matplotlib.patches import Rectangle

from numerical_fundamentals import integration, interpolation
from numerical_fundamentals.explorers.base import Control, nearest, number, short
from numerical_fundamentals.explorers.lab import (LEGEND_INK, LEGEND_SIZE, LINK, PHONE, Action, Lab, Metric, box, fitted,
                                                  lab_axes, page_link, phone, size, wrap)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, SLATE, WHITE, YELLOW

EPS = sys.float_info.epsilon
METHODS = ("trapezoidal", "simpson", "gauss_legendre")
COLORS = {"trapezoidal": GOLD, "simpson": GREEN, "gauss_legendre": BLUE}
EVALUATIONS = tuple(range(3, 16, 2))         # m: the same number of evaluations of f for every rule (the error view)
CHOICES = (3, 5, 9, 15)                      # the m offered on the Overview (N = m - 1 is even for Simpson)
CURVE_SAMPLES = 401
FLOOR = 1e-17                                # where a difference computed as zero is drawn on a logarithmic axis
SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
HOVER_BOX = {"facecolor": CARD, "edgecolor": "none", "alpha": 0.88, "boxstyle": "round,pad=0.35"}
PHONE_HEIGHT = 650                           # pixels: a phone's figure (lab.phone): the plot, then the readout under it
PHONE_READOUT = 252                          # pixels: a phone's readout, each rule's name over its value
PHONE_REMARK = 36                            # pixels: the error view's remark on the zeros, under the plot of a phone

def sub(i: int) -> str:
    return str(i).translate(SUBSCRIPTS)

SUPERSCRIPTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")

def drawn(value: float, digits: int = 3) -> str:
    """A number written on a figure (plain text, no rich text): 1.23 × 10⁻⁵ for the very small or large."""
    if value == 0:
        return "0"
    if 1e-3 <= abs(value) < 1e4:
        return short(value, digits)
    mantissa, exponent = f"{value:.{digits - 1}e}".split("e")
    return f"{mantissa.replace('-', '−')} × 10{str(int(exponent)).translate(SUPERSCRIPTS)}"

# ------------------------------------------------------------------------------
# The integrands, with their integrals from an antiderivative
# ------------------------------------------------------------------------------
def runge(x: float) -> float:
    return 1.0 / (1.0 + 25.0 * x * x)

def sine_five(x: float) -> float:
    return math.sin(5.0 * x)

@dataclass(frozen=True)
class Integrand:
    key: str
    f: Callable[[float], float]
    a: float
    b: float
    exact: float                # the integral, from an antiderivative (the reference of the errors)
    formula: str                # f(x) as mathtext
    exact_text: str             # how the reference is written: e − 1

INTEGRANDS = {item.key: item for item in (
    Integrand("exp", math.exp, 0.0, 1.0, math.e - 1.0, r"e^{x}", "e − 1"),
    Integrand("runge", runge, -1.0, 1.0, 0.4 * math.atan(5.0), r"1\,/\,(1 + 25x^2)", "(2/5) arctan 5"),
    Integrand("sqrt", math.sqrt, 0.0, 1.0, 2.0 / 3.0, r"\sqrt{x}", "2/3"),
    Integrand("sin", sine_five, 0.0, 2.0, (1.0 - math.cos(10.0)) / 5.0, r"\sin 5x", "(1 − cos 10)/5"),
)}
OVERVIEW_INTEGRANDS = ("exp", "runge", "sqrt", "sin")

def interval_text(item: Integrand) -> str:
    ends = {math.pi / 2: "π/2"}
    return "[" + ", ".join(ends.get(v, f"{v:g}".replace("-", "−")) for v in (item.a, item.b)) + "]"

def integrand_name(key: str) -> str:
    return get_text(f"lab.int.integrand.{key}")

def method_name(method: str) -> str:
    return get_text(f"lab.int.method.{method}")

# ------------------------------------------------------------------------------
# One rule run on an integrand, its evaluations counted
# ------------------------------------------------------------------------------
class Counted:
    """f with a record of its evaluations: what a rule costs in calls of f (the drawing samples do not pass here)."""

    def __init__(self, f: Callable[[float], float]):
        self.f = f
        self.calls: list[tuple[float, float]] = []

    def __call__(self, x: float) -> float:
        y = self.f(x)
        self.calls.append((x, y))
        return y

@dataclass(frozen=True)
class RuleRun:
    method: str
    m: int                              # the evaluations asked for
    subintervals: int                   # N of the composite rules (0 for Gauss)
    nodes: tuple[float, ...]            # where the rule evaluated f, ascending
    values: tuple[float, ...]
    weights: tuple[float, ...]          # W_i, so that Q = sum of W_i f(x_i)
    value: float                        # Q, the readable core's own value
    exact: float
    evaluations: int                    # calls of f counted while the core ran

    @property
    def error(self) -> float:
        return abs(self.value - self.exact)

    @property
    def rounding(self) -> float:
        """The size of rounding in Q: (m + 1) eps sum |W_i f(x_i)| (a scale, not a bound)."""
        return (len(self.nodes) + 1) * EPS * sum(abs(w * y) for w, y in zip(self.weights, self.values))

    @property
    def at_rounding(self) -> bool:
        return self.error <= self.rounding

def composite_weights(method: str, a: float, b: float, n: int) -> tuple[float, ...]:
    """W_i of the composite rules on n subintervals: h/2 (1, 2, ..., 2, 1) or h/3 (1, 4, 2, ..., 4, 1)."""
    h = (b - a) / n
    if method == "trapezoidal":
        return tuple(h / 2 * (1 if i in (0, n) else 2) for i in range(n + 1))
    return tuple(h / 3 * (1 if i in (0, n) else (4 if i % 2 else 2)) for i in range(n + 1))

def run_rule(method: str, item: Integrand, m: int) -> RuleRun:
    """The rule with m evaluations of f: N = m − 1 subintervals for the composite rules, n = m points for Gauss."""
    counted = Counted(item.f)
    a, b = item.a, item.b
    if method == "trapezoidal":
        value, n = integration.trapezoidal(counted, a, b, m - 1), m - 1
        weights = composite_weights(method, a, b, n)
    elif method == "simpson":
        value, n = integration.simpson(counted, a, b, m - 1), m - 1
        weights = composite_weights(method, a, b, n)
    else:
        value, n = integration.gauss_legendre(counted, a, b, m), 0
        weights = tuple(integration.gauss_points(a, b, m)[1])
    calls = sorted(counted.calls)
    return RuleRun(method, m, n, tuple(x for x, _ in calls), tuple(y for _, y in calls), weights, value, item.exact,
                   len(counted.calls))

class RunCache:
    """The runs already computed, by (method, integrand, m)."""

    def __init__(self):
        self.known: dict[tuple, RuleRun] = {}

    def get(self, method: str, key: str, m: int) -> RuleRun:
        if (method, key, m) not in self.known:
            self.known[(method, key, m)] = run_rule(method, INTEGRANDS[key], m)
        return self.known[(method, key, m)]

# ------------------------------------------------------------------------------
# The pieces of the composite rules (what each one integrates)
# ------------------------------------------------------------------------------
def pieces_of(run: RuleRun) -> list[tuple[int, int]]:
    """(first, last) node of each piece: a line on two nodes, a parabola on three."""
    step = 1 if run.method == "trapezoidal" else 2
    return [(k, k + step) for k in range(0, len(run.nodes) - 1, step)]

def piece_value(run: RuleRun, piece: tuple[int, int], x: float) -> float:
    """The interpolant of f on one piece (chapter 4: the line or the parabola through its nodes)."""
    first, last = piece
    return interpolation.lagrange(run.nodes[first:last + 1], run.values[first:last + 1], x)

def piece_area(run: RuleRun, piece: tuple[int, int]) -> float:
    """The rule on one piece: its weights times its values (inner nodes shared by two pieces count once in each)."""
    first, last = piece
    h = run.nodes[1] - run.nodes[0]
    ys = run.values[first:last + 1]
    return h / 2 * (ys[0] + ys[1]) if last - first == 1 else h / 3 * (ys[0] + 4 * ys[1] + ys[2])

def piece_samples(run: RuleRun, piece: tuple[int, int], count: int = 41) -> tuple[list[float], list[float]]:
    xs = interpolation.equally_spaced_nodes(count, run.nodes[piece[0]], run.nodes[piece[1]])
    return xs, [piece_value(run, piece, x) for x in xs]

def fill_signed(ax, xs, ys, color: str, alpha: float = 0.2, zorder: int = 2) -> None:
    """The region the rule integrates: above the axis it counts positively, below it negatively (hatched)."""
    ax.fill_between(xs, ys, 0, where=[y >= 0 for y in ys], interpolate=True, color=color, alpha=alpha, linewidth=0, zorder=zorder)
    ax.fill_between(xs, ys, 0, where=[y < 0 for y in ys], interpolate=True, facecolor="none", edgecolor=color, hatch="///",
                    alpha=0.55, linewidth=0, zorder=zorder)

# ------------------------------------------------------------------------------
# The Overview: three rules, the same number of evaluations
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class QuadratureState:
    item: Integrand
    m: int
    method: str                         # the rule drawn
    runs: tuple[RuleRun, ...]           # the three rules at this m, in METHODS order
    xs: tuple[float, ...]               # drawing samples (not evaluations of the rules)
    fx: tuple[float, ...]
    window: tuple[float, float]
    view: str                           # "rules" or "errors"
    errors: dict | None                 # method -> runs for every m of EVALUATIONS (the error view)

    @property
    def run(self) -> RuleRun:
        return self.runs[METHODS.index(self.method)]

def error_value(run: RuleRun) -> tuple[str, str]:
    """The error for the strip: two digits in scientific notation (the size matters, not the long number); a computed
    zero and a difference at the size of rounding are said."""
    if run.error == 0:
        return "0", "plain"
    mantissa, exponent = f"{run.error:.1e}".split("e")
    return f"{mantissa} × 10<sup>{str(int(exponent)).replace('-', '−')}</sup>", "plain" if run.at_rounding else "error"

class QuadratureLab(Lab):
    """One function, one rule at a time, the same number m of points: how far is each rule from the exact integral?"""

    metrics_inside = True

    def __init__(self):
        self.cache = RunCache()
        self.windows: dict[str, tuple[float, float]] = {}
        self.curves: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {}
        self.controls = (
            Control("integrand", get_text("lab.int.integrand"), OVERVIEW_INTEGRANDS, 0,
                    names=tuple(integrand_name(k) for k in OVERVIEW_INTEGRANDS), tip=get_text("lab.quad.integrand_tip")),
            Control("method", get_text("lab.quad.rule"), METHODS, 0, names=tuple(method_name(k) for k in METHODS),
                    tip=get_text("lab.quad.rule_tip")),
            Control("m", get_text("lab.quad.points"), CHOICES, CHOICES.index(5), names=tuple(str(m) for m in CHOICES),
                    tip=get_text("lab.quad.points_tip")))
        self.actions = (page_link(), Action("errors", get_text("lab.quad.errors"), get_text("lab.quad.errors_tip"), toggle=True))
        self.data = {"errors": False}
        self.height = 360

    def height_for(self, width: int) -> int:
        if width < PHONE:
            return PHONE_HEIGHT
        return self.height if width >= 740 else 570

    @staticmethod
    def plot_panels(figure, errors: bool = False) -> list:
        """The rule or error plot with a persistent readout: to its right, or below it when narrow."""
        width, height = size(figure)
        top, bottom = (62, 44) if errors else (44, 30)
        left = 66 if errors else 48
        if phone(figure):                                           # a header of three lines, a taller readout
            top = 108 if errors else 90
            remark = PHONE_REMARK if errors else 0                  # the error view's remark under the plot
            boxes = (box(figure, top=top, bottom=bottom + remark + PHONE_READOUT + 26, left=left, right=16),
                     (left / width, 12 / height, (width - left - 16) / width, PHONE_READOUT / height))
        elif width >= 740:
            boxes = (box(figure, top=top, bottom=bottom, left=left, right=268),
                     ((width - 242) / width, 20 / height, 228 / width, (height - 44) / height))
        else:
            boxes = (box(figure, top=top, bottom=bottom + 246, left=left, right=14),
                     (left / width, 12 / height, (width - left - 14) / width, 220 / height))
        return lab_axes(figure, boxes, CARD)

    @staticmethod
    def phone_readout(panel, s: QuadratureState) -> None:
        """The readout of a phone: each rule's name over its value, laid out in pixels from the panel's top."""
        def at(pixels: float) -> float:
            return 1 - pixels / PHONE_READOUT
        panel.text(0, at(0), "|Q − I|", color=WHITE, fontsize=16, va="top", fontweight="bold")
        panel.text(0, at(28), get_text("lab.quad.panel.budget", m=s.m), color=GREY, fontsize=10, va="top")
        for index, run in enumerate(s.runs):
            y = 54 + 66 * index
            panel.text(0, at(y), method_name(run.method), color=COLORS[run.method], fontsize=11, va="top")
            panel.text(0, at(y + 17), drawn(run.error, 3), color=WHITE, fontsize=17, va="top", fontweight="bold")
            if run.error == 0 or run.at_rounding:
                key = "computed_zero" if run.error == 0 else "rounding"
                panel.text(0, at(y + 45), get_text(f"lab.quad.metric.{key}"), color=GREY, fontsize=9, va="top")

    @classmethod
    def draw_readout(cls, panel, s: QuadratureState) -> None:
        """Actual absolute errors at the same counted evaluation budget; zeros and rounding stay distinct."""
        panel.set_axis_off()
        if phone(panel.figure):
            cls.phone_readout(panel, s)
            return
        panel.text(0, 0.99, "|Q − I|", color=WHITE, fontsize=16, va="top", fontweight="bold")
        panel.text(0, 0.87, get_text("lab.quad.panel.budget", m=s.m), color=GREY, fontsize=10, va="top")
        narrow = size(panel.figure)[0] < 740
        for index, run in enumerate(s.runs):
            y = 0.72 - index * 0.25
            panel.text(0, y, method_name(run.method), color=COLORS[run.method], fontsize=11, va="top")
            value_x, value_y, align = (0.99, y, "right") if narrow else (0, y - 0.095, "left")
            panel.text(value_x, value_y, drawn(run.error, 3), color=WHITE, fontsize=17, va="top", ha=align, fontweight="bold")
            if run.error == 0 or run.at_rounding:
                key = "computed_zero" if run.error == 0 else "rounding"
                panel.text(value_x, y - (0.13 if narrow else 0.19), get_text(f"lab.quad.metric.{key}"), color=GREY,
                           fontsize=9, va="top", ha=align)

    @staticmethod
    def topic(s: "QuadratureState") -> str:
        return "gauss_legendre" if s.method == "gauss_legendre" else "newton_cotes"

    def naming(self, key: str, s: "QuadratureState") -> str:
        return get_text(f"lab.quad.why.{self.topic(s)}") if key == LINK else ""

    def link(self, key: str, s: "QuadratureState") -> str:
        return self.topic(s) if key == LINK else ""

    def curve(self, key: str) -> tuple[tuple[float, ...], tuple[float, ...]]:
        if key not in self.curves:
            item = INTEGRANDS[key]
            xs = tuple(interpolation.equally_spaced_nodes(CURVE_SAMPLES, item.a, item.b))
            self.curves[key] = (xs, tuple(item.f(x) for x in xs))
        return self.curves[key]

    def window(self, key: str) -> tuple[float, float]:
        """One scale per integrand for every m: f, every parabola and line drawn, and the axis, all inside."""
        if key not in self.windows:
            values = list(self.curve(key)[1]) + [0.0]
            for m in EVALUATIONS:
                for method in METHODS[:2]:
                    run = self.cache.get(method, key, m)
                    for piece in pieces_of(run):
                        values += piece_samples(run, piece, 21)[1]
            self.windows[key] = fitted(values, 0.07)
        return self.windows[key]

    def state(self, settings: dict) -> QuadratureState:
        key, m = settings["integrand"], settings["m"]
        runs = tuple(self.cache.get(method, key, m) for method in METHODS)
        xs, fx = self.curve(key)
        view = "errors" if settings["errors"] else "rules"
        errors = None
        if view == "errors":
            errors = {method: tuple(self.cache.get(method, key, k) for k in EVALUATIONS) for method in METHODS}
        return QuadratureState(INTEGRANDS[key], m, settings["method"], runs, xs, fx, self.window(key), view, errors)

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s: QuadratureState, hovered) -> None:
        if s.view == "errors":
            self.draw_errors(figure, s)
            return
        ax, panel = self.plot_panels(figure)
        self.draw_readout(panel, s)
        run = s.run
        color = COLORS[run.method]
        a, b = s.item.a, s.item.b
        ax.axhline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
        fill_signed(ax, s.xs, s.fx, SLATE, alpha=0.13, zorder=1)                      # the exact integral: the region under f
        ax.plot(s.xs, s.fx, color=SLATE, linewidth=3.6, zorder=3, solid_capstyle="round")
        if run.method == "gauss_legendre":
            for x, y, weight in zip(run.nodes, run.values, run.weights):
                rectangle = Rectangle((x - weight / 2, 0), weight, y, facecolor=color if y >= 0 else "none",
                                      edgecolor=color, hatch="///" if y < 0 else None, alpha=0.3 if y >= 0 else 0.6,
                                      linewidth=0.9, zorder=2)
                ax.add_patch(rectangle)
                ax.plot([x, x], [0, y], color=color, linewidth=1.0, linestyle=(0, (3, 3)), zorder=4)
            ax.scatter(run.nodes, [0] * len(run.nodes), s=14, color=color, zorder=5, linewidths=0, clip_on=False)
            ax.scatter(run.nodes, run.values, s=52, color=color, edgecolors=CARD, linewidths=1.0, zorder=7)
        else:
            for piece in pieces_of(run):
                px, py = piece_samples(run, piece)
                fill_signed(ax, px, py, color, alpha=0.24)
                ax.plot(px, py, color=color, linewidth=2.2, zorder=4)
            for x, y in zip(run.nodes, run.values):
                ax.plot([x, x], [0, y], color=color, linewidth=0.8, alpha=0.6, zorder=3)
            ax.scatter(run.nodes, run.values, s=42, color=WHITE, edgecolors=CARD, linewidths=1.0, zorder=7)
        low, high = a, b
        if run.method == "gauss_legendre":
            low = min([a] + [x - weight / 2 for x, weight in zip(run.nodes, run.weights)])
            high = max([b] + [x + weight / 2 for x, weight in zip(run.nodes, run.weights)])
            ax.axvline(a, color=GREY, linewidth=0.7, linestyle=(0, (2, 3)), zorder=1)
            ax.axvline(b, color=GREY, linewidth=0.7, linestyle=(0, (2, 3)), zorder=1)
        ax.set_xlim(low - 0.03 * (b - a), high + 0.03 * (b - a))
        ax.set_ylim(*s.window)
        if phone(figure):
            self.phone_header(ax, s, run)
        else:
            self.header(ax, s, run)
        if run.method == "gauss_legendre":
            note = get_text("lab.quad.rectangles")
            if phone(figure):                # broken to the plot's width, with room to spare: a newer matplotlib sets it wider
                note = wrap(figure, note, 9, ax.get_position().width * size(figure)[0] * 0.86)
            ax.text(0.02, 0.02, note, transform=ax.transAxes, color=GREY, fontsize=9, va="bottom", bbox=HOVER_BOX)
        self.draw_hover(ax, run, hovered)

    def header(self, ax, s: QuadratureState, run: RuleRun) -> None:
        """The rule's name, what it uses, and the exact integral at the right of the plot's top."""
        figure = ax.figure
        ax.set_title(method_name(run.method), color=COLORS[run.method], fontsize=12, loc="left", pad=19, fontweight="bold")
        ax.text(0.0, 1.014, self.subtitle(run), transform=ax.transAxes, color=GREY, fontsize=9, va="bottom")
        narrow = ax.get_position().width * size(figure)[0] < 440            # the formula would run into the subtitle
        reference = f"I = {short(s.item.exact, 8)}" if narrow else get_text("lab.quad.exact_on_plot", exact=short(s.item.exact, 8),
                                                                           text=s.item.exact_text)
        ax.annotate(reference, (1.0, 1.0), xycoords="axes fraction", xytext=(0, 0), textcoords="offset points",
                    ha="right", va="bottom", color=WHITE, fontsize=12, fontweight="bold")

    def phone_header(self, ax, s: QuadratureState, run: RuleRun) -> None:
        """A phone's header, a line for each: the rule's name; what it uses (wrapped to the plot's width); the exact
        integral at the right, just above the plot. Nothing shares a line, so nothing meets for any rule, m or language."""
        figure = ax.figure
        ax.set_title(method_name(run.method), color=COLORS[run.method], fontsize=12, loc="left", pad=50, fontweight="bold")
        room = ax.get_position().width * size(figure)[0]
        ax.annotate(wrap(figure, self.subtitle(run), 9, room), (0.0, 1.0), xycoords="axes fraction", xytext=(0, 47),
                    textcoords="offset points", va="top", color=GREY, fontsize=9, linespacing=1.15)
        ax.annotate(f"I = {short(s.item.exact, 8)}", (1.0, 1.0), xycoords="axes fraction", xytext=(0, 3), textcoords="offset points",
                    ha="right", va="bottom", color=WHITE, fontsize=12, fontweight="bold")

    @staticmethod
    def subtitle(run: RuleRun) -> str:
        if run.method == "gauss_legendre":
            return get_text("lab.quad.subtitle.gauss", n=run.m)
        if run.method == "simpson":
            pairs = run.subintervals // 2
            return get_text("lab.quad.subtitle.simpson" if pairs > 1 else "lab.quad.subtitle.simpson_one", n=run.subintervals,
                            pairs=pairs, m=run.m)
        return get_text("lab.quad.subtitle.trapezoidal", n=run.subintervals, m=run.m)

    def draw_hover(self, ax, run: RuleRun, hovered) -> None:
        if hovered is None:
            return
        kind, i = hovered
        if kind == "node":
            x, y, w = run.nodes[i], run.values[i], run.weights[i]
            ax.scatter([x], [y], s=170, facecolors="none", edgecolors=YELLOW, linewidths=1.6, zorder=8)
            text = get_text("lab.quad.hover.node", i=sub(i + 1), x=short(x, 5), w=short(w, 5), y=short(y, 5), wy=short(w * y, 5))
        else:
            piece = pieces_of(run)[i]
            px, py = piece_samples(run, piece)
            ax.fill_between(px, py, 0, color=YELLOW, alpha=0.18, linewidth=0, zorder=5)
            ax.plot(px, py, color=YELLOW, linewidth=2.4, zorder=6)
            first, last = piece
            text = get_text(f"lab.quad.hover.{run.method}", a=short(run.nodes[first], 4), b=short(run.nodes[last], 4),
                            area=short(piece_area(run, piece), 6))
        ax.text(0.03, 0.97, text, transform=ax.transAxes, ha="left", va="top", color=YELLOW, fontsize=9, zorder=10,
                linespacing=1.4, bbox=HOVER_BOX)

    def draw_errors(self, figure, s: QuadratureState) -> None:
        ax, panel = self.plot_panels(figure, errors=True)
        self.draw_readout(panel, s)
        rounding = [max(s.errors[method][k].rounding for method in METHODS) for k in range(len(EVALUATIONS))]
        ax.fill_between(EVALUATIONS, FLOOR / 2, rounding, color=GREY, alpha=0.13, linewidth=0, label=get_text("lab.int.rounding_band"))
        reach = FLOOR
        for method in METHODS:
            runs = s.errors[method]
            positive = [(r.m, r.error) for r in runs if r.error > 0]
            zeros = [r.m for r in runs if r.error == 0]
            reach = max([reach] + [e for _m, e in positive])
            ax.semilogy([m for m, _e in positive], [e for _m, e in positive], color=COLORS[method], linewidth=1.8, marker="o",
                        markersize=5, label=method_name(method))
            if zeros:
                ax.scatter(zeros, [FLOOR] * len(zeros), s=46, facecolors="none", edgecolors=COLORS[method], linewidths=1.4, zorder=6)
        small = phone(figure)                                       # one entry per line; the remark wrapped to the plot
        if any(r.error == 0 for runs in s.errors.values() for r in runs):
            remark = get_text("lab.int.zero_marks")
            if small:                                               # under the axis' name, off the curves
                width, height = size(figure)
                left = ax.get_position().x0
                figure.text(left, (12 + PHONE_READOUT + 16) / height, wrap(figure, remark, 8.5, width * (1 - left) - 16),
                            color=GREY, fontsize=8.5, va="bottom")
            else:
                ax.text(EVALUATIONS[0] - 0.3, FLOOR * 1.6, remark, color=GREY, fontsize=8.5, va="bottom")
        ax.axvline(s.m, color=YELLOW, linewidth=1.0, alpha=0.8)
        ax.set_xlim(EVALUATIONS[0] - 0.5, EVALUATIONS[-1] + 0.5)
        ax.set_xticks(EVALUATIONS)
        ax.set_ylim(FLOOR / 2, reach * 8)
        ax.set_xlabel(get_text("lab.quad.axis_m"), color=GREY, fontsize=9)
        ax.set_ylabel("|Q − I|", color=GREY, fontsize=9)
        ax.grid(True, which="major", axis="y", color=DARK_GREY, linewidth=0.5, alpha=0.5)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=1 if small else 2, frameon=False, fontsize=LEGEND_SIZE,
                  labelcolor=LEGEND_INK, borderaxespad=0.2)

    def hit(self, figure, s: QuadratureState, event):
        if s.view != "rules" or event is None or event.inaxes is None or event.xdata is None or event.inaxes is not figure.axes[0]:
            return None
        run = s.run
        i = nearest(event.inaxes, list(zip(run.nodes, run.values)), event, radius=12)
        if i is not None:
            return ("node", i)
        if run.method == "gauss_legendre" or not s.item.a <= event.xdata <= s.item.b:
            return None
        for k, (first, last) in enumerate(pieces_of(run)):
            if run.nodes[first] <= event.xdata <= run.nodes[last]:
                return ("piece", k)
        return None

    # ------------------------------------------------------------------ reading
    def metrics(self, s: QuadratureState) -> list[Metric]:
        items = []
        for run in s.runs:
            value, kind = error_value(run)
            detail = get_text("lab.quad.metric.value", q=number(run.value, 6))
            if run.error == 0:
                detail += " · " + get_text("lab.quad.metric.computed_zero")
            elif run.at_rounding:
                detail += " · " + get_text("lab.quad.metric.rounding")
            items.append(Metric(get_text("lab.quad.metric.error", method=method_name(run.method)), value, kind,
                                get_text("lab.quad.metric.rule_tip", evaluations=run.evaluations), COLORS[run.method], detail))
        items.append(Metric(get_text("lab.quad.metric.reference", interval=interval_text(s.item)), number(s.item.exact, 7),
                            "accent", get_text("lab.quad.metric.reference_tip"), SLATE, f"I = {s.item.exact_text}"))
        return items

    def note(self, s: QuadratureState) -> str:
        text = get_text(f"lab.quad.note.{s.item.key}") if s.item.key != "sin" else ""
        if any(run.at_rounding for run in s.runs):
            text = (text + " " + get_text("lab.quad.note_rounding")).strip()
        return text

    def caption(self, s: QuadratureState) -> str:
        return get_text("lab.quad.caption_errors" if s.view == "errors" else "lab.quad.caption")
