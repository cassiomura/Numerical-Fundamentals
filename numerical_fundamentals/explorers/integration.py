# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: integration.py
# ==============================================================================
"""
Chapter 6 explored (chapter 5 of the window). The repeated trapezoidal and Simpson rules are one picture
with a different polynomial on each panel (a line through 2 nodes, a parabola
through 3): the slider sets the number of subintervals, the mouse reads one
panel's area against the area under f there, and the error of that panel is
magnified. Gauss-Legendre: the slider sets the number of points; each point
carries its weight as the width of a rectangle, and the rectangles tile [a, b].
Legendre: the slider sets the degree; the mouse chooses a root and shows the Newton steps that found it.

The totals come from the readable cores (integration.py); the area under f on a
panel, the reference for that panel's error, from Gauss-Legendre with
REFERENCE_POINTS points (exact to rounding for a smooth f on a short panel).
"""
import ast
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import Polygon, Rectangle

from numerical_fundamentals import integration, roots
from numerical_fundamentals.cases import Case
from numerical_fundamentals.expressions import OPERATORS, integer_exponent
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, number,
                                                   padded, ratio_text, sci, signed, style_axes)
from numerical_fundamentals.palette import BACKGROUND, BLUE, GOLD, GREY, RED, TEAL, WHITE, YELLOW

REFERENCE_POINTS = 10        # Gauss-Legendre points per panel for the exact area under f
CURVE_SAMPLES = 400
MAX_SUBINTERVALS = 64
MAX_GAUSS_POINTS = 12

# ------------------------------------------------------------------------------
# The repeated rules: trapezoids (degree 1) and Simpson (degree 2)
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class PanelState:
    n: int                                   # subintervals
    degree: int                              # 1: a line per panel (trapezoids), 2: a parabola per two subintervals
    h: float
    nodes: tuple[float, ...]                 # x_0 = a, ..., x_n = b
    values: tuple[float, ...]                # f(x_i)
    areas: tuple[float, ...]                 # the rule on each panel
    exact_areas: tuple[float, ...]           # the area under f on each panel
    total: float                             # the rule (the readable core's value)
    exact: float                             # the integral, the sum of the exact areas

    @property
    def error(self) -> float:
        return self.total - self.exact

    @property
    def panels(self) -> int:
        return self.n // self.degree

    def span(self, j: int) -> tuple[int, int]:
        """The first and last node of panel j."""
        return j * self.degree, (j + 1) * self.degree

    def top(self, j: int, x):
        """The polynomial of panel j (the chord, or the parabola through its three nodes) at x."""
        first, last = self.span(j)
        xs, ys = self.nodes[first:last + 1], self.values[first:last + 1]
        total = 0.0
        for i in range(len(xs)):
            L = 1.0
            for k in range(len(xs)):
                if k != i:
                    L = L * (x - xs[k]) / (xs[i] - xs[k])
            total = total + ys[i] * L
        return total

RULES = {1: integration.trapezoidal, 2: integration.simpson}
PANEL_AREA = {1: lambda h, f: h / 2 * (f[0] + f[1]), 2: lambda h, f: h / 3 * (f[0] + 4 * f[1] + f[2])}

def panel_state(f, a: float, b: float, n: int, degree: int) -> PanelState:
    h = (b - a) / n
    nodes = tuple(a + i * h for i in range(n + 1))
    values = tuple(f(x) for x in nodes)
    areas, exact_areas = [], []
    for j in range(n // degree):
        first, last = j * degree, (j + 1) * degree
        areas.append(PANEL_AREA[degree](h, values[first:last + 1]))
        exact_areas.append(integration.gauss_legendre(f, nodes[first], nodes[last], REFERENCE_POINTS))
    return PanelState(n, degree, h, nodes, values, tuple(areas), tuple(exact_areas), RULES[degree](f, a, b, n),
                      sum(exact_areas))

def panel_at(state: PanelState, x: float | None, y: float | None) -> int | None:
    """The panel under the point (x, y): between its sides, and between the axis and its polynomial."""
    if x is None or y is None or not state.nodes[0] <= x <= state.nodes[-1]:
        return None
    width = state.h * state.degree
    j = min(int((x - state.nodes[0]) / width), state.panels - 1)
    top = state.top(j, x)
    return j if min(0.0, top) <= y <= max(0.0, top) else None

def draw_panels(figure, f, state: PanelState, chosen: int | None) -> None:
    """f in blue over its panels in teal; the one under the mouse in yellow, with its area written inside."""
    ax = new_axes(figure, (0.06, 0.1, 0.92, 0.86))
    a, b = state.nodes[0], state.nodes[-1]
    x = np.linspace(a, b, CURVE_SAMPLES)
    y = [f(t) for t in x]
    for j in range(state.panels):
        first, last = state.span(j)
        xs = np.linspace(state.nodes[first], state.nodes[last], 2 if state.degree == 1 else 40)
        tops = [state.top(j, t) for t in xs]
        corners = [(xs[0], 0)] + list(zip(xs, tops)) + [(xs[-1], 0)]
        mine = j == chosen
        ax.add_patch(Polygon(corners, closed=True, facecolor=YELLOW if mine else TEAL, alpha=0.2 if mine else 0.16,
                             edgecolor=YELLOW if mine else TEAL, linewidth=2.0 if mine else 0.9, zorder=2))
    ax.plot(x, y, color=BLUE, linewidth=2.6, zorder=4)
    if state.n <= 40:
        ax.scatter(state.nodes, state.values, s=18, color=WHITE, zorder=5, linewidths=0)
    if chosen is not None:
        first, last = state.span(chosen)
        middle = (state.nodes[first] + state.nodes[last]) / 2
        ax.text(middle, state.top(chosen, middle) / 2, f"{state.areas[chosen]:.6g}", color=YELLOW, ha="center",
                va="center", fontsize=11, rotation=90 if state.panels > 8 else 0, zorder=6)
    low, high = min(0.0, min(y)), max(0.0, max(y))
    ax.set_xlim(*padded(a, b, 0.02))
    ax.set_ylim(low - 0.04 * (high - low), high + 0.08 * (high - low))
    ax.axhline(0, color=GREY, linewidth=0.8, zorder=1)

def draw_gap(figure, f, state: PanelState, j: int | None) -> None:
    """The error of one panel, magnified: its polynomial straightened into the yellow line, f measured from it in
    blue, and in red the sliver between them, the area the panel misses (or adds)."""
    ax = new_axes(figure, (0.04, 0.08, 0.92, 0.84), labels=False)
    if j is None:
        return
    first, last = state.span(j)
    x0, x1 = state.nodes[first], state.nodes[last]
    x = np.linspace(x0, x1, 160)
    gap = np.array([f(t) - state.top(j, t) for t in x])
    ax.fill_between(x, gap, 0, color=RED, alpha=0.45, linewidth=0, zorder=2)
    ax.axhline(0, color=YELLOW, linewidth=2.0, zorder=3)
    ax.plot(x, gap, color=BLUE, linewidth=2.4, zorder=4)
    ax.scatter(state.nodes[first:last + 1], [0] * (last - first + 1), s=22, color=WHITE, zorder=5, linewidths=0)
    reach = max(float(np.max(np.abs(gap))), 1e-300)
    ax.set_xlim(*padded(x0, x1, 0.03))
    ax.set_ylim(-1.4 * reach, 1.4 * reach)

class PanelExploration(Exploration):
    """The trapezoids or Simpson's parabolas: the number of subintervals on a slider, a panel under the mouse."""

    NAMES = {1: "trapezoid", 2: "parabola"}

    def __init__(self, case: Case, degree: int):
        f = case.problem.f
        self.f = f.value_at
        self.a, self.b = case.problem.interval
        self.degree = degree
        self.order = 2 if degree == 1 else 4                   # the error goes like h^order
        book = int(case.parameters.get("subintervals", 8))
        counts = tuple(range(degree, MAX_SUBINTERVALS + 1, degree))
        self.name = self.NAMES[degree]
        super().__init__(
            formula=f"$I = \\int_{{{self.a:g}}}^{{{self.b:g}}} {f.latex()}\\,dx$",
            controls=(Control("n", get_text("explorer.int.panel.label_subintervals" if degree == 2
                                            else "explorer.int.panel.label_trapezoids"), counts, counts.index(book),
                              lambda n: f"n = {n}    h = {(self.b - self.a) / n:.4g}"),),
            hint=get_text(f"explorer.int.panel.hint_{self.name}"),
            hint_detail=get_text("explorer.int.panel.hint_detail"),
            detail="hover",
            detail_caption=get_text(f"explorer.int.panel.caption_{self.name}"))

    def state(self, settings: dict) -> PanelState:
        return panel_state(self.f, self.a, self.b, settings["n"], self.degree)

    def draw(self, figure, state: PanelState, chosen: int | None) -> None:
        draw_panels(figure, self.f, state, chosen)

    def hit(self, figure, state: PanelState, event) -> int | None:
        if event.inaxes is not figure.axes[0]:
            return None
        return panel_at(state, event.xdata, event.ydata)

    def readouts(self, s: PanelState) -> list[Readout]:
        count = s.panels
        return [Readout(get_text("explorer.int.panel.area"), number(s.exact), "exact"),
                Readout(get_text(f"explorer.int.panel.sum_{self.name}_{'many' if count > 1 else 'one'}", count=count),
                        number(s.total), "rule"),
                Readout(get_text("explorer.int.error_of_rule"), f"{'T' if self.degree == 1 else 'S'}<sub>{s.n}</sub> − I = {signed(s.error)}",
                        "error")]

    def note(self, s: PanelState) -> str:
        half = s.n // 2
        if half % self.degree or half == 0:
            return get_text("explorer.int.panel.note_choose", divisor=2 * self.degree)
        coarse = panel_state(self.f, self.a, self.b, half, self.degree)
        return get_text("explorer.int.panel.note", half=half, ratio=ratio_text(coarse.error / s.error), order=self.order,
                        factor=2 ** self.order)

    def chosen(self, s: PanelState, j: int) -> Chosen:
        first, last = s.span(j)
        f = s.values[first:last + 1]
        if self.degree == 1:
            how = (f"h/2 (f<sub>{first}</sub> + f<sub>{last}</sub>) = {s.h / 2:.6g} × ({f[0]:.6g} + {f[1]:.6g})")
        else:
            how = (f"h/3 (f<sub>{first}</sub> + 4 f<sub>{first + 1}</sub> + f<sub>{last}</sub>) = {s.h / 3:.6g} × "
                   f"({f[0]:.6g} + 4 × {f[1]:.6g} + {f[2]:.6g})")
        return Chosen(get_text(f"explorer.int.panel.title_{self.name}", j=j + 1, panels=s.panels, a=f"{s.nodes[first]:.6g}",
                               b=f"{s.nodes[last]:.6g}"),
                      f"{s.areas[j]:.8f}",
                      get_text("explorer.int.panel.detail", how=how, exact=f"{s.exact_areas[j]:.8f}", color=RED,
                               difference=signed(s.areas[j] - s.exact_areas[j])))

    def draw_detail(self, figure, state: PanelState, chosen: int | None) -> None:
        draw_gap(figure, self.f, state, chosen)

# ------------------------------------------------------------------------------
# Gauss-Legendre
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class GaussState:
    n: int
    points: tuple[float, ...]                # z_i on [-1, 1], the roots of P_n
    weights: tuple[float, ...]               # w_i
    xs: tuple[float, ...]                    # the points moved to [a, b]
    values: tuple[float, ...]                # f(x_i)
    cells: tuple[tuple[float, float], ...]   # [left, right]: the width (b - a)/2 w_i of each weight, side by side
    total: float
    exact: float

    @property
    def error(self) -> float:
        return self.total - self.exact

    def contribution(self, i: int) -> float:
        return (self.cells[i][1] - self.cells[i][0]) * self.values[i]

def gauss_state(f, a: float, b: float, n: int, exact: float) -> GaussState:
    points, weights = integration.legendre_rule(n)
    xs = tuple(((b - a) * z + a + b) / 2 for z in points)
    edges = [a]
    for w in weights:
        edges.append(edges[-1] + (b - a) / 2 * w)
    edges[-1] = b
    cells = tuple((edges[i], edges[i + 1]) for i in range(n))
    return GaussState(n, tuple(points), tuple(weights), xs, tuple(f(x) for x in xs), cells,
                      integration.gauss_legendre(f, a, b, n), exact)

def polynomial_degree(expression) -> int | None:
    """The degree of f when its formula is a polynomial in x (sums, products, integer powers), None otherwise."""
    def degree(node) -> int | None:
        if isinstance(node, ast.Constant):
            return 0
        if isinstance(node, ast.Name):
            return 1 if node.id in expression.variables else 0
        if isinstance(node, ast.UnaryOp):
            return degree(node.operand)
        if not isinstance(node, ast.BinOp):
            return None                                   # a function call: sin, exp, ...
        left, right = degree(node.left), degree(node.right)
        symbol = OPERATORS[type(node.op)]
        if left is None or (right is None and symbol != "^"):
            return None
        if symbol == "^":
            power = integer_exponent(node.right)
            return left * power if power is not None and power >= 0 else None
        if symbol == "*":
            return left + right
        if symbol == "/":
            return left if right == 0 else None
        return max(left, right)
    return degree(expression.tree)

class GaussExploration(Exploration):
    """Gauss-Legendre: the number of points on a slider; each weight is the width of a rectangle under its point."""

    def __init__(self, case: Case):
        f = case.problem.f
        self.f = f.value_at
        self.a, self.b = case.problem.interval
        self.exact = case.problem.exact if case.problem.exact is not None else integration.gauss_legendre(
            self.f, self.a, self.b, 40)
        book = int(case.parameters.get("points", 3))
        counts = tuple(range(1, MAX_GAUSS_POINTS + 1))
        degree = polynomial_degree(f)
        self.degree = degree
        self.exact_from = None if degree is None else degree // 2 + 1         # the least n with 2n - 1 >= degree
        super().__init__(
            formula=f"$I = \\int_{{{self.a:g}}}^{{{self.b:g}}} {f.latex()}\\,dx \\approx \\frac{{b-a}}{{2}}\\sum w_i f(x_i)$",
            controls=(Control("n", get_text("explorer.int.gauss.points"), counts, counts.index(book),
                              lambda n: get_text("explorer.int.gauss.show", n=n, degree=2 * n - 1)),),
            hint=get_text("explorer.int.gauss.hint"),
            hint_detail=get_text("explorer.int.gauss.hint_detail"),
            detail="always",
            detail_caption=get_text("explorer.int.gauss.caption"))

    def state(self, settings: dict) -> GaussState:
        return gauss_state(self.f, self.a, self.b, settings["n"], self.exact)

    def draw(self, figure, s: GaussState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.06, 0.1, 0.92, 0.86))
        x = np.linspace(self.a, self.b, CURVE_SAMPLES)
        y = [self.f(t) for t in x]
        for i, (left, right) in enumerate(s.cells):
            mine = i == chosen
            ax.add_patch(Rectangle((left, 0), right - left, s.values[i], facecolor=YELLOW if mine else TEAL,
                                   alpha=0.22 if mine else 0.16, edgecolor=YELLOW if mine else TEAL,
                                   linewidth=2.0 if mine else 0.9, zorder=2))
            ax.plot([s.xs[i]] * 2, [0, s.values[i]], color=GOLD, linewidth=1.0, linestyle=(0, (3, 3)), zorder=3)
        ax.plot(x, y, color=BLUE, linewidth=2.6, zorder=4)
        ax.scatter(s.xs, s.values, s=34 if s.n <= 8 else 20, color=YELLOW, zorder=5, linewidths=0)
        ax.scatter(s.xs, [0] * s.n, s=14, color=GOLD, zorder=5, linewidths=0)
        if chosen is not None:
            left, right = s.cells[chosen]
            ax.text((left + right) / 2, s.values[chosen] / 2, f"{s.contribution(chosen):.6g}", color=YELLOW,
                    ha="center", va="center", fontsize=11, rotation=90 if s.n > 6 else 0, zorder=6)
        low, high = min(0.0, min(y), min(s.values)), max(0.0, max(y), max(s.values))
        ax.set_xlim(*padded(self.a, self.b, 0.02))
        ax.set_ylim(low - 0.04 * (high - low), high + 0.08 * (high - low))
        ax.axhline(0, color=GREY, linewidth=0.8, zorder=1)

    def hit(self, figure, s: GaussState, event) -> int | None:
        if event.inaxes is not figure.axes[0] or event.xdata is None:
            return None
        for i, (left, right) in enumerate(s.cells):
            if left <= event.xdata <= right and min(0.0, s.values[i]) <= event.ydata <= max(0.0, s.values[i]):
                return i
        return None

    def readouts(self, s: GaussState) -> list[Readout]:
        return [Readout(get_text("explorer.int.gauss.integral"), number(s.exact), "exact"),
                Readout(get_text("explorer.int.gauss.rule_many" if s.n > 1 else "explorer.int.gauss.rule_one", n=s.n),
                        number(s.total), "rule"),
                Readout(get_text("explorer.int.error_of_rule"), f"G<sub>{s.n}</sub> − I = {signed(s.error)}", "error")]

    def note(self, s: GaussState) -> str:
        law = get_text("explorer.int.gauss.law", conditions=2 * s.n, degree=2 * s.n - 1)
        if self.exact_from is not None:
            return law + get_text("explorer.int.gauss.note_exact", degree=self.degree, from_n=self.exact_from) + (
                get_text("explorer.int.gauss.note_rounding") if s.n >= self.exact_from
                else get_text("explorer.int.gauss.note_short", n=s.n, reach=2 * s.n - 1))
        return law + get_text("explorer.int.gauss.note_not_polynomial")

    def chosen(self, s: GaussState, i: int) -> Chosen:
        left, right = s.cells[i]
        return Chosen(get_text("explorer.int.gauss.point_title", i=i + 1, n=s.n, x=f"{s.xs[i]:.8g}"), f"{s.contribution(i):.8f}",
                      get_text("explorer.int.gauss.point_detail", i=i + 1, n=s.n, z=f"{s.points[i]:.10f}", w=f"{s.weights[i]:.10f}",
                               width=f"{right - left:.6g}", value=f"{s.values[i]:.8g}"))

    def draw_detail(self, figure, s: GaussState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.08, 0.14, 0.88, 0.8))
        style_axes(ax)
        z = np.linspace(-0.999, 0.999, 300)
        ax.plot(z, [integration.legendre(s.n, t)[0] for t in z], color=GOLD, linewidth=2.0)
        ax.axhline(0, color=GREY, linewidth=0.8)
        ax.scatter(s.points, [0] * s.n, s=26, color=YELLOW, zorder=5, linewidths=0)
        if chosen is not None:
            ax.scatter([s.points[chosen]], [0], s=90, facecolors="none", edgecolors=YELLOW, linewidths=1.6, zorder=6)
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.1, 1.1)
        ax.set_xticks([-1, 0, 1])
        ax.set_yticks([])
        ax.text(-1.0, 0.92, f"P{str(s.n).translate(str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉'))}(z)", color=GOLD,
                fontsize=10)

# ------------------------------------------------------------------------------
# Legendre polynomials: the roots of P_n by Newton's method
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class LegendreState:
    n: int
    points: tuple[float, ...]                  # the roots of P_n, ascending (integration.legendre_rule)
    weights: tuple[float, ...]
    paths: tuple[tuple[float, ...], ...]       # the Newton iterates of each root, starting guess first

def legendre_state(n: int) -> LegendreState:
    points, weights = integration.legendre_rule(n)

    def P(z: float) -> float:
        return integration.legendre(n, z)[0]

    def dP(z: float) -> float:
        return integration.legendre(n, z)[1]

    paths = tuple(tuple(roots.newton(P, dP, integration.legendre_guess(n, n - 1 - i), 1e-15, 100)) for i in range(n))
    return LegendreState(n, tuple(points), tuple(weights), paths)

class LegendreExploration(Exploration):
    """The roots of P_n: the degree on a slider; the mouse chooses a root and shows the Newton steps that found it."""

    def __init__(self, case: Case):
        degrees = tuple(range(2, MAX_GAUSS_POINTS + 1))
        super().__init__(
            formula=r"$P_n(z_i) = 0,\qquad z \leftarrow z - \frac{P_n(z)}{P_n'(z)}$",
            controls=(Control("n", get_text("explorer.int.legendre.degree"), degrees, degrees.index(case.problem.degree),
                              lambda n: get_text("explorer.int.legendre.show", n=n)),),
            hint=get_text("explorer.int.legendre.hint"),
            hint_detail=get_text("explorer.int.legendre.hint_detail"),
            detail="always",
            detail_caption=get_text("explorer.int.legendre.caption"))

    def state(self, settings: dict) -> LegendreState:
        return legendre_state(settings["n"])

    def draw(self, figure, s: LegendreState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.06, 0.1, 0.92, 0.86))
        z = np.linspace(-0.999, 0.999, CURVE_SAMPLES)
        ax.plot(z, [integration.legendre(s.n, float(t))[0] for t in z], color=BLUE, linewidth=2.6, zorder=3)
        ax.axhline(0, color=GREY, linewidth=0.8, zorder=1)
        ax.scatter(s.points, [0] * s.n, s=34, color=TEAL, zorder=5, linewidths=0)
        if chosen is not None:
            path = s.paths[chosen]
            for z0, z1 in zip(path, path[1:]):
                value = integration.legendre(s.n, z0)[0]
                ax.plot([z0, z0], [0, value], color=GOLD, linewidth=1.0, linestyle=(0, (3, 3)), zorder=4)
                ax.plot([z0, z1], [value, 0], color=YELLOW, linewidth=1.4, zorder=4)
            ax.scatter([path[0]], [0], s=30, color=GOLD, zorder=6, linewidths=0)
            ax.scatter([s.points[chosen]], [0], s=90, facecolors="none", edgecolors=YELLOW, linewidths=1.6, zorder=6)
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.1, 1.1)

    def hit(self, figure, s: LegendreState, event) -> int | None:
        return nearest(figure.axes[0], [(z, 0.0) for z in s.points], event)

    def readouts(self, s: LegendreState) -> list[Readout]:
        residual = max(abs(integration.legendre(s.n, z)[0]) for z in s.points)
        return [Readout(get_text("explorer.int.legendre.roots", n=s.n), str(s.n), "exact"),
                Readout(get_text("explorer.int.legendre.steps"), str(sum(len(p) - 1 for p in s.paths)), "rule"),
                Readout("Largest |Pₙ(zᵢ)|", sci(residual), "error")]

    def note(self, s: LegendreState) -> str:
        average = sum(len(p) - 1 for p in s.paths) / s.n
        return get_text("explorer.int.legendre.note", average=f"{average:.1f}", n=s.n, total=f"{sum(s.weights):.15f}")

    def chosen(self, s: LegendreState, i: int) -> Chosen:
        path = s.paths[i]
        steps = "<br>".join(f"z<sup>({k})</sup> = {z:.15f}" for k, z in enumerate(path))
        return Chosen(get_text("explorer.int.legendre.root_title", i=i + 1, n=s.n), f"{s.points[i]:.12f}",
                      f"{steps}<br>w<sub>{i + 1}</sub> = {s.weights[i]:.12f}")

    def draw_detail(self, figure, s: LegendreState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.14, 0.18, 0.82, 0.76))
        style_axes(ax)
        path = s.paths[0 if chosen is None else chosen]
        moves = [abs(b - a) for a, b in zip(path, path[1:]) if b != a]
        if moves:
            ax.semilogy(range(1, len(moves) + 1), moves, "o-", color=GOLD, linewidth=1.4, markersize=4)
        ax.set_xlabel(get_text("explorer.int.legendre.axis_step"), color=GREY, fontsize=9)
