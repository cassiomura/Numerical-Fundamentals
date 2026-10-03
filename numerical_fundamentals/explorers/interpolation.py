# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5 explored. The polynomial: the point x-bar on a slider, the mouse on a
node draws its basis polynomial L_i (1 at its node, 0 at the others), and
p(x-bar) = sum y_i L_i(x-bar) is read below. The error: the number of nodes on a
slider, one polynomial or linear pieces (the finite element interpolant); f - p
in red under the curves. Hermite: the slopes are handles the mouse drags.

The values come from the readable cores (interpolation.lagrange, vandermonde,
horner); the linear pieces from analysis.piecewise_interpolant (Compare's).
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import interpolation, linear_systems
from numerical_fundamentals.analysis import piecewise_interpolant
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, padded, sci,
                                                   signed, style_axes, term, vector)
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, RED, TEAL, WHITE, YELLOW

SAMPLES = 400
POINT_SAMPLES = 61

def two_axes(figure, share: float = 0.62):
    """The main picture above, a second one below (the basis, or the error)."""
    figure.clear()
    figure.set_facecolor(BACKGROUND)
    top = figure.add_axes((0.07, 0.38, 0.91, 0.58))
    bottom = figure.add_axes((0.07, 0.07, 0.91, 0.25), sharex=top)
    style_axes(top)
    style_axes(bottom)
    top.tick_params(labelbottom=False)
    return top, bottom

def safe(f, x: float) -> float:
    try:
        return f(x)
    except (ValueError, ZeroDivisionError, OverflowError):
        return math.nan

# ------------------------------------------------------------------------------
# The interpolating polynomial: Lagrange's form (and the Vandermonde system)
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class PolynomialState:
    point: float
    basis_values: tuple[float, ...]          # L_i(x-bar)
    value: float                             # p(x-bar)
    coefficients: tuple[float, ...] | None   # a, by the Vandermonde system (that case only)

class PolynomialExploration(Exploration):
    """p through a table, x-bar on a slider; a node under the mouse shows its basis polynomial."""

    def __init__(self, case: Case):
        p = case.problem
        self.nodes, self.values = tuple(p.nodes), tuple(p.values)
        self.f = p.f.value_at if p.f is not None else None
        self.vandermonde = case.method == "vandermonde"
        h = (max(self.nodes) - min(self.nodes)) / max(len(self.nodes) - 1, 1)
        self.low, self.high = min(self.nodes) - h / 2, max(self.nodes) + h / 2
        points = sorted({round(float(v), 6) for v in np.linspace(self.low, self.high, POINT_SAMPLES)} | {p.point})
        self.kappa = None
        if self.vandermonde:
            X = np.array([[x ** j for j in range(len(self.nodes))] for x in self.nodes])
            self.kappa = linear_systems.condition_number(X)
        super().__init__(
            formula=("$Xa = y,\\quad p(x) = a_0 + a_1 x + \\dots + a_n x^n$" if self.vandermonde else
                     "$p(\\bar{x}) = \\sum_i y_i\\,L_i(\\bar{x}),\\quad L_i(x) = \\prod_{j \\neq i} "
                     "\\frac{x - x_j}{x_i - x_j}$"),
            controls=(Control("point", "Point x̄", tuple(points), points.index(p.point), lambda x: f"x̄ = {x:.4g}"),),
            hint="Move the mouse over a node",
            hint_detail="Its basis polynomial L<sub>i</sub> lights up below: 1 at its own node, 0 at every other. "
                        "Above, its share y<sub>i</sub> L<sub>i</sub> of p.")

    def state(self, settings: dict) -> PolynomialState:
        x = settings["point"]
        basis = tuple(interpolation.lagrange_basis(self.nodes, i, x) for i in range(len(self.nodes)))
        if self.vandermonde:
            a = tuple(interpolation.vandermonde(self.nodes, self.values))
            return PolynomialState(x, basis, interpolation.horner(a, x), a)
        return PolynomialState(x, basis, interpolation.lagrange(self.nodes, self.values, x), None)

    def draw(self, figure, s: PolynomialState, chosen: int | None) -> None:
        top, bottom = two_axes(figure)
        xs = np.linspace(self.low, self.high, SAMPLES)
        if self.f is not None:
            top.plot(xs, [self.f(t) for t in xs], color=BLUE, linewidth=1.4, alpha=0.7, zorder=2)
        top.plot(xs, [interpolation.lagrange(self.nodes, self.values, t) for t in xs], color=TEAL, linewidth=2.4,
                 zorder=3)
        top.scatter(self.nodes, self.values, s=60, color=WHITE, zorder=5, linewidths=0)
        top.axvline(s.point, color=YELLOW, linewidth=1.0, alpha=0.8, zorder=1)
        top.scatter([s.point], [s.value], s=50, color=YELLOW, zorder=6, linewidths=0)
        for i in range(len(self.nodes)):
            L = [interpolation.lagrange_basis(self.nodes, i, t) for t in xs]
            mine = i == chosen
            bottom.plot(xs, L, color=YELLOW if mine else GREY, linewidth=2.0 if mine else 1.0, zorder=3 if mine else 2)
            if mine:
                top.plot(xs, [self.values[i] * v for v in L], color=YELLOW, linewidth=1.4, linestyle=(0, (5, 3)),
                         zorder=4)
                top.scatter([self.nodes[i]], [self.values[i]], s=140, facecolors="none", edgecolors=YELLOW,
                            linewidths=2, zorder=6)
        bottom.axhline(0, color=DARK_GREY, linewidth=0.8)
        bottom.axhline(1, color=DARK_GREY, linewidth=0.8, linestyle=(0, (2, 3)))
        bottom.axvline(s.point, color=YELLOW, linewidth=1.0, alpha=0.8)
        bottom.scatter([s.point] * len(s.basis_values), s.basis_values, s=22, color=YELLOW, zorder=5, linewidths=0)
        bottom.set_ylabel("Lᵢ", color=GREY, fontsize=10)
        top.set_xlim(self.low, self.high)
        values = list(self.values) + [s.value]
        top.set_ylim(*padded(min(values), max(values), 0.15))

    def hit(self, figure, s: PolynomialState, event):
        return nearest(figure.axes[0], list(zip(self.nodes, self.values)), event, radius=14)

    def readouts(self, s: PolynomialState) -> list[Readout]:
        items = [Readout(f"p(x̄) at x̄ = {s.point:.4g}", f"{s.value:.10g}", "rule")]
        if self.f is not None:
            exact = self.f(s.point)
            items += [Readout("f(x̄)", f"{exact:.10g}", "exact"),
                      Readout("Error p(x̄) − f(x̄)", signed(s.value - exact), "error")]
        items.append(Readout("L<sub>i</sub>(x̄), and their sum", ", ".join(f"{v:.6g}" for v in s.basis_values)
                             + f"   (Σ = {sum(s.basis_values):.12g})", "plain"))
        if s.coefficients is not None:
            items.append(Readout("a from Xa = y", vector(s.coefficients, 6) + f"   κ∞(X) = {self.kappa:.3g}", "plain"))
        return items

    def note(self, s: PolynomialState) -> str:
        if self.vandermonde:
            return ("The same polynomial as Lagrange's form (it is unique), found by solving Xa = y. κ∞(X) is large: "
                    "on nodes close together the columns 1, x, x², … are nearly parallel. Finite elements use the "
                    "Lagrange basis instead.")
        return ("No system to solve: the table's values weight the basis. The L<sub>i</sub>(x̄) always add up to 1 "
                "(they interpolate the constant 1): in a finite element they are the shape functions, and this is "
                "the partition of unity.")

    def chosen(self, s: PolynomialState, i: int) -> Chosen:
        factors = " · ".join(f"({s.point:.4g} − {term(self.nodes[j], 4)})/({term(self.nodes[i], 4)} − "
                             f"{term(self.nodes[j], 4)})" for j in range(len(self.nodes)) if j != i)
        return Chosen(f"Node {i}: x<sub>{i}</sub> = {self.nodes[i]:g}, y<sub>{i}</sub> = {self.values[i]:g}",
                      f"L<sub>{i}</sub>(x̄) = {s.basis_values[i]:.8g}",
                      f"{factors}<br>its share y<sub>{i}</sub> L<sub>{i}</sub>(x̄) = "
                      f"{self.values[i] * s.basis_values[i]:.8g}")


# ------------------------------------------------------------------------------
# The error: more nodes, or linear pieces
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class NodesState:
    count: int
    mode: str                                # "polynomial" or "pieces"
    nodes: tuple[float, ...]
    values: tuple[float, ...]
    xs: tuple[float, ...]
    p: tuple[float, ...]
    error: tuple[float, ...]                 # f - p on xs

    @property
    def largest(self) -> float:
        return max(abs(e) for e in self.error)

class InterpolationErrorExploration(Exploration):
    """f against its interpolant through n equally spaced nodes: one polynomial, or linear pieces."""

    MAX_NODES = 21

    def __init__(self, case: Case):
        p = case.problem
        self.f = p.f.value_at
        self.low, self.high = min(p.nodes), max(p.nodes)
        self.point = p.point
        self.M = p.max_derivative
        counts = tuple(range(2, self.MAX_NODES + 1))
        super().__init__(
            formula="$f(x) - p(x) = \\frac{f^{(n+1)}(\\xi)}{(n+1)!}\\,(x - x_0)\\cdots(x - x_n)$",
            controls=(Control("count", "Nodes", counts, counts.index(len(p.nodes)), lambda n: f"{n} nodes"),
                      Control("mode", "Interpolant", ("polynomial", "pieces"), 0,
                              names=("One polynomial", "Linear pieces"))),
            hint="Move the mouse along the curves",
            hint_detail="f (blue), the interpolant (teal) and the error f − p (red, below) at the mouse.")
        self.formula_f = p.f.latex()

    def state(self, settings: dict) -> NodesState:
        n, mode = settings["count"], settings["mode"]
        nodes = tuple(self.low + (self.high - self.low) * k / (n - 1) for k in range(n))
        values = tuple(self.f(x) for x in nodes)
        if mode == "pieces":
            interpolant = piecewise_interpolant(nodes, values, 1)
        else:
            def interpolant(x):
                return interpolation.lagrange(nodes, values, x)
        xs = tuple(np.linspace(self.low, self.high, SAMPLES))
        p = tuple(interpolant(x) for x in xs)
        return NodesState(n, mode, nodes, values, xs, p, tuple(self.f(x) - v for x, v in zip(xs, p)))

    def bound(self, s: NodesState, x: float) -> float | None:
        """The bound (4.2), M |(x - x_0)...(x - x_n)| / (n + 1)!, when the case gives M (one polynomial only)."""
        if self.M is None or s.mode != "polynomial":
            return None
        product = 1.0
        for node in s.nodes:
            product = product * (x - node)
        return self.M * abs(product) / math.factorial(len(s.nodes))

    def draw(self, figure, s: NodesState, chosen: int | None) -> None:
        top, bottom = two_axes(figure, 0.6)
        f = [self.f(x) for x in s.xs]
        top.plot(s.xs, f, color=BLUE, linewidth=2.4, zorder=2)
        top.plot(s.xs, s.p, color=TEAL, linewidth=2.0, zorder=3)
        top.scatter(s.nodes, s.values, s=30 if s.count < 15 else 18, color=WHITE, zorder=5, linewidths=0)
        bottom.fill_between(s.xs, s.error, 0, color=RED, alpha=0.4, linewidth=0)
        bottom.plot(s.xs, s.error, color=RED, linewidth=1.4)
        bottom.axhline(0, color=GREY, linewidth=0.8)
        if self.bound(s, s.xs[0]) is not None:
            b = [self.bound(s, x) for x in s.xs]
            bottom.plot(s.xs, b, color=GOLD, linewidth=1.0, linestyle=(0, (4, 3)))
            bottom.plot(s.xs, [-v for v in b], color=GOLD, linewidth=1.0, linestyle=(0, (4, 3)))
        if chosen is not None:
            x = s.xs[chosen]
            for ax in (top, bottom):
                ax.axvline(x, color=YELLOW, linewidth=1.0)
            top.scatter([x, x], [f[chosen], s.p[chosen]], s=26, color=YELLOW, zorder=6, linewidths=0)
        span = max(f) - min(f)
        top.set_ylim(min(f) - 0.3 * span - 1e-12, max(f) + 0.3 * span + 1e-12)
        top.set_xlim(*padded(self.low, self.high, 0.02))
        reach = max(s.largest, 1e-300)
        bottom.set_ylim(-1.25 * reach, 1.25 * reach)
        bottom.set_ylabel("f − p", color=GREY, fontsize=10)

    def hit(self, figure, s: NodesState, event):
        if event.xdata is None or event.inaxes not in figure.axes or not self.low <= event.xdata <= self.high:
            return None
        return int(round((event.xdata - self.low) / (self.high - self.low) * (SAMPLES - 1)))

    def readouts(self, s: NodesState) -> list[Readout]:
        label = "one polynomial of degree " + str(s.count - 1) if s.mode == "polynomial" else f"{s.count - 1} linear pieces"
        items = [Readout(f"Largest |f − p| on the interval ({label})", sci(s.largest), "error")]
        index = int(np.argmin([abs(x - self.point) for x in s.xs]))
        x = s.xs[index]
        items.append(Readout(f"At x̄ = {x:.4g}: p(x̄) and f(x̄)", f"{s.p[index]:.8g}  vs  {self.f(x):.8g}", "rule"))
        bound = self.bound(s, x)
        if bound is not None:
            items.append(Readout("The bound (4.2) at x̄, |f − p| ≤", f"{sci(bound)}   (actual {sci(abs(s.error[index]))})",
                                 "plain"))
        return items

    def note(self, s: NodesState) -> str:
        if s.count > 2:
            fewer = self.state({"count": s.count - 1, "mode": s.mode})
            change = (f"With one node fewer the largest error was {sci(fewer.largest)}"
                      + (": more nodes made it worse. " if fewer.largest < s.largest else ". "))
        else:
            change = ""
        if s.mode == "pieces":
            return change + ("Linear pieces between neighbouring nodes: the error is at most h² max |f″| / 8, so "
                             "refining always converges. This is the finite element interpolant: small h, low degree.")
        return change + ("One polynomial through every node: its error carries f<sup>(n+1)</sup>/(n+1)!. When the "
                         "derivatives of f grow faster than (n + 1)! (Runge's function), the polynomial swings near "
                         "the ends as n grows.")

    def chosen(self, s: NodesState, index: int) -> Chosen:
        x = s.xs[index]
        detail = f"f(x) = {self.f(x):.8g}<br>p(x) = {s.p[index]:.8g}"
        bound = self.bound(s, x)
        if bound is not None:
            detail += f"<br>bound: {sci(bound)}"
        return Chosen(f"At x = {x:.4g}", f"f − p = {sci(s.error[index])}", detail)

# ------------------------------------------------------------------------------
# Hermite: values and slopes
# ------------------------------------------------------------------------------
HANDLE = 0.18                     # the length of a slope handle, as a share of the interval

@dataclass(frozen=True)
class HermiteState:
    slopes: tuple[float, ...]
    point: float
    coefficients: tuple[float, ...]
    value: float

class HermiteExploration(Exploration):
    """The cubic through two values with two slopes; the slopes are handles to drag."""

    def __init__(self, case: Case):
        p = case.problem
        self.nodes, self.values = tuple(p.nodes), tuple(p.values)
        self.f = p.f.value_at if p.f is not None else None
        width = max(self.nodes) - min(self.nodes)
        self.low, self.high = min(self.nodes) - 0.15 * width, max(self.nodes) + 0.15 * width
        self.reach = HANDLE * width
        points = sorted({round(float(v), 6) for v in np.linspace(min(self.nodes), max(self.nodes), POINT_SAMPLES)}
                        | {p.point})
        super().__init__(
            formula="$p(x_i) = y_i,\\quad p'(x_i) = y'_i$",
            controls=(Control("point", "Point x̄", tuple(points), points.index(p.point), lambda x: f"x̄ = {x:.4g}"),),
            hint="Drag the end of a slope handle",
            hint_detail="The cubic keeps its values at the nodes and turns to follow the new slope. The dashed line "
                        "uses the values only.",
            data={"slopes": tuple(p.slopes)})

    def state(self, settings: dict) -> HermiteState:
        slopes = settings["slopes"]
        a = tuple(interpolation.vandermonde(self.nodes, self.values, slopes))
        return HermiteState(tuple(slopes), settings["point"], a, interpolation.horner(a, settings["point"]))

    def handles(self, s: HermiteState) -> list[tuple[float, float]]:
        ends = []
        for x, y, m in zip(self.nodes, self.values, s.slopes):
            step = self.reach / math.hypot(1, m) * (1 if x < max(self.nodes) else -1)
            ends.append((x + step, y + m * step))
        return ends

    def draw(self, figure, s: HermiteState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.07, 0.1, 0.91, 0.86))
        style_axes(ax)
        xs = np.linspace(self.low, self.high, SAMPLES)
        if self.f is not None:
            ax.plot(xs, [self.f(t) for t in xs], color=BLUE, linewidth=2.4, zorder=2)
        ax.plot(xs, [interpolation.lagrange(self.nodes, self.values, t) for t in xs], color=GREY, linewidth=1.2,
                linestyle=(0, (5, 4)), zorder=2)
        p = [interpolation.horner(s.coefficients, t) for t in xs]
        ax.plot(xs, p, color=TEAL, linewidth=2.4, zorder=3)
        for i, ((x, y), end) in enumerate(zip(zip(self.nodes, self.values), self.handles(s))):
            colour = YELLOW if chosen == i else GOLD
            ax.plot([x, end[0]], [y, end[1]], color=colour, linewidth=2.6, zorder=4)
            ax.scatter([end[0]], [end[1]], s=70, color=colour, zorder=6, linewidths=0)
        ax.scatter(self.nodes, self.values, s=60, color=WHITE, zorder=5, linewidths=0)
        ax.axvline(s.point, color=YELLOW, linewidth=0.9, alpha=0.7, zorder=1)
        ax.scatter([s.point], [s.value], s=40, color=YELLOW, zorder=6, linewidths=0)
        ax.set_xlim(self.low, self.high)
        ys = p + [e[1] for e in self.handles(s)]
        ax.set_ylim(*padded(min(ys), max(ys), 0.12))

    def hit(self, figure, s: HermiteState, event):
        return nearest(figure.axes[0], self.handles(s), event, radius=14)

    def grab(self, figure, s: HermiteState, event):
        return self.hit(figure, s, event)

    def drag(self, figure, s: HermiteState, handle, event, settings: dict) -> dict | None:
        x, y = self.nodes[handle], self.values[handle]
        if event.xdata is None or abs(event.xdata - x) < 1e-3 * (self.high - self.low):
            return None
        slopes = list(settings["slopes"])
        slopes[handle] = round(float((event.ydata - y) / (event.xdata - x)), 3)
        settings["slopes"] = tuple(slopes)
        return settings

    def readouts(self, s: HermiteState) -> list[Readout]:
        items = [Readout(f"p(x̄) at x̄ = {s.point:.4g}", f"{s.value:.10g}", "rule")]
        if self.f is not None:
            exact = self.f(s.point)
            items += [Readout("f(x̄)", f"{exact:.10g}", "exact"),
                      Readout("Error p(x̄) − f(x̄)", signed(s.value - exact), "error")]
        items.append(Readout("Slopes y′<sub>i</sub>", ", ".join(f"{m:.4g}" for m in s.slopes), "plain"))
        return items

    def note(self, s: HermiteState) -> str:
        return (f"{len(self.nodes)} values and {len(self.nodes)} slopes are {2 * len(self.nodes)} conditions: a "
                f"polynomial of degree {2 * len(self.nodes) - 1}. Each slope adds the row p′(x<sub>i</sub>) = "
                "a₁ + 2a₂x<sub>i</sub> + 3a₃x<sub>i</sub>² to the Vandermonde system. Matching slopes as well as "
                "values makes neighbouring pieces join smoothly (beam elements use these cubics).")

    def chosen(self, s: HermiteState, i: int) -> Chosen:
        return Chosen(f"The slope at x<sub>{i}</sub> = {self.nodes[i]:.4g}", f"y′ = {s.slopes[i]:.4g}",
                      f"p({self.nodes[i]:.4g}) = {self.values[i]:g} and p′({self.nodes[i]:.4g}) = {s.slopes[i]:.4g}"
                      + (f"<br>f′ there: {(self.f(self.nodes[i] + 1e-6) - self.f(self.nodes[i] - 1e-6)) / 2e-6:.4g}"
                         if self.f is not None else ""))

