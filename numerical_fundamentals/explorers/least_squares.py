# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4 explored. Discrete: the points can be dragged, and g follows so that
the residual stays orthogonal to every g_k. Continuous: a slider sets the degree
of the polynomial; the residual f - g changes sign m + 1 times, and the normal
matrix of the monomials (Hilbert's) loses digits. Orthogonal basis: a slider adds
Legendre terms one by one, and the coefficients already there do not change.

The coefficients come from the readable core (least_squares.normal_equations).
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import least_squares, linear_systems
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, padded,
                                                   sci, style_axes, term)
from numerical_fundamentals.palette import BACKGROUND, BLUE, GREY, RED, TEAL, WHITE, YELLOW

SAMPLES = 300

def g_text(coefficients, names) -> str:
    """g(x) = a_0 g_0 + a_1 g_1 + ..., the numbers rounded."""
    parts = []
    largest = max((abs(a) for a in coefficients), default=0.0)
    for a, name in zip(coefficients, names):
        if abs(a) < 1e-12 * largest:                     # zero up to rounding, as a_1 of sin x on [0, pi]
            a = 0.0
        number = f"{abs(a):.6g}"
        factor = number if name == "1" else (f"{number} {name}" if number != "1" else name)
        parts.append(("− " if a < 0 else "+ ") + factor)
    text = " ".join(parts)
    return text[2:] if text.startswith("+ ") else "−" + text[1:]

# ------------------------------------------------------------------------------
# Discrete: a table of points
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class FitState:
    x: tuple[float, ...]
    y: tuple[float, ...]
    coefficients: tuple[float, ...]
    residuals: tuple[float, ...]
    orthogonality: tuple[float, ...]         # (r | g_k), zero at the minimum

    @property
    def squares(self) -> float:
        return sum(r * r for r in self.residuals)

class DiscreteExploration(Exploration):
    """The best g for a table; the points are dragged with the mouse."""

    def __init__(self, case: Case):
        p = case.problem
        self.basis = [g.value_at for g in p.basis]
        self.names = [g.text.replace("*", "").replace(" ", "") for g in p.basis]
        self.x = tuple(p.x)
        super().__init__(
            formula="$\\sum_k (g_l\\,|\\,g_k)\\,a_k = (g_l\\,|\\,f),\\quad (u\\,|\\,v) = \\sum_i u(x_i)\\,v(x_i)$",
            hint="Drag a point up or down",
            hint_detail="g follows at once: the residual r = f − g stays orthogonal to every function of the basis, "
                        "which is what the normal equations say.",
            data={"y": tuple(p.y)})

    def g(self, coefficients, x: float) -> float:
        return sum(a * gk(x) for a, gk in zip(coefficients, self.basis))

    def state(self, settings: dict) -> FitState:
        y = settings["y"]
        table = dict(zip(self.x, y))
        a = least_squares.normal_equations(self.basis, lambda t: table[t], least_squares.discrete_inner_product(self.x))
        residuals = tuple(yi - self.g(a, xi) for xi, yi in zip(self.x, y))
        orthogonality = tuple(sum(r * gk(xi) for r, xi in zip(residuals, self.x)) for gk in self.basis)
        return FitState(self.x, tuple(y), tuple(a), residuals, orthogonality)

    def draw(self, figure, s: FitState, chosen: int | None) -> None:
        ax = new_axes(figure)
        low, high = padded(min(s.x), max(s.x), 0.08)
        xs = np.linspace(low, high, SAMPLES)
        ax.plot(xs, [self.g(s.coefficients, t) for t in xs], color=TEAL, linewidth=2.6, zorder=3)
        for i, (xi, yi, r) in enumerate(zip(s.x, s.y, s.residuals)):
            ax.plot([xi, xi], [yi - r, yi], color=YELLOW if i == chosen else RED, linewidth=2.0 if i == chosen else 1.4,
                    linestyle=(0, (4, 3)), zorder=2)
        ax.scatter(s.x, s.y, s=70, color=WHITE, zorder=5, linewidths=0)
        if chosen is not None:
            ax.scatter([s.x[chosen]], [s.y[chosen]], s=150, facecolors="none", edgecolors=YELLOW, linewidths=2,
                       zorder=6)
        ys = list(s.y) + [self.g(s.coefficients, t) for t in xs]
        span = max(ys) - min(ys)
        ax.set_xlim(low, high)
        ax.set_ylim(min(ys) - 0.25 * span - 0.5, max(ys) + 0.25 * span + 0.5)

    def hit(self, figure, s: FitState, event):
        return nearest(figure.axes[0], list(zip(s.x, s.y)), event, radius=14)

    def grab(self, figure, s: FitState, event):
        return self.hit(figure, s, event)

    def drag(self, figure, s: FitState, handle, event, settings: dict) -> dict | None:
        if event.ydata is None:
            return None
        y = list(settings["y"])
        y[handle] = round(float(event.ydata), 2)
        settings["y"] = tuple(y)
        return settings

    def readouts(self, s: FitState) -> list[Readout]:
        return [Readout("The best g", f"g(x) = {g_text(s.coefficients, self.names)}", "rule"),
                Readout("Sum of the squared residuals, Σ r<sub>i</sub><sup>2</sup>", f"{s.squares:.6g}", "error"),
                Readout("(r | g<sub>k</sub>) for every k", ", ".join(sci(v, 1) for v in s.orthogonality), "plain")]

    def note(self, s: FitState) -> str:
        return ("No other choice of the coefficients gives a smaller sum of squares: at the minimum the residual is "
                "orthogonal to every g<sub>k</sub>, (r | g<sub>k</sub>) = 0 up to rounding, and these equations are "
                "the normal system. g is the orthogonal projection of the data onto the span of the basis.")

    def chosen(self, s: FitState, i: int) -> Chosen:
        r = s.residuals[i]
        return Chosen(f"Point {i + 1}: ({s.x[i]:g}, {s.y[i]:g})", f"r = {r:.6g}",
                      f"g(x<sub>{i + 1}</sub>) = {self.g(s.coefficients, s.x[i]):.6g}<br>"
                      f"r<sub>{i + 1}</sub> = y<sub>{i + 1}</sub> − g(x<sub>{i + 1}</sub>), r<sup>2</sup> = {r * r:.6g}"
                      "<br>Drag it: the whole g moves.")

# ------------------------------------------------------------------------------
# Continuous: a function on [a, b], polynomials of degree m
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class ApproximationState:
    m: int
    coefficients: tuple[float, ...]
    gram: np.ndarray
    norm: float                              # ||f - g|| = sqrt((r | r))

def monomial(k: int):
    return lambda x: x ** k

def legendre_on(k: int, a: float, b: float):
    """P_k moved to [a, b]: P_k((2x - a - b) / (b - a)), by the three-term recurrence."""
    def P(x: float) -> float:
        z = (2 * x - a - b) / (b - a)
        previous, current = 1.0, z
        if k == 0:
            return 1.0
        for j in range(2, k + 1):
            previous, current = current, ((2 * j - 1) * z * current - (j - 1) * previous) / j
        return current
    return P

class ContinuousExploration(Exploration):
    """The best polynomial of degree m for f on [a, b]; the degree on a slider (or Legendre terms, orthogonal=True)."""

    MAX_DEGREE = 7

    def __init__(self, case: Case, orthogonal: bool = False):
        p = case.problem
        self.f = p.f.value_at
        self.a, self.b = p.interval
        self.orthogonal = orthogonal
        self.inner = least_squares.continuous_inner_product(self.a, self.b)
        degrees = tuple(range(0, self.MAX_DEGREE + 1))
        book = len(p.basis) - 1
        what = "Legendre terms P₀ … Pₘ" if orthogonal else "monomials 1, x, …, xᵐ"
        super().__init__(
            formula=f"$\\min \\int_{{{self.a:.4g}}}^{{{self.b:.4g}}} (f - g)^2\\,dx,\\quad f(x) = {p.f.latex()}$",
            controls=(Control("m", "Degree", degrees, book, lambda m: f"m = {m}   ({what})"),),
            hint=("Move the mouse over a bar" if orthogonal else "Move the mouse along the curves"),
            hint_detail=("Each bar is one coefficient a<sub>k</sub>; the mouse draws its term a<sub>k</sub> P<sub>k</sub>."
                         if orthogonal else "f (blue), g (teal) and the residual f − g at the mouse appear here."),
            detail="always",
            detail_caption="The residual f − g, magnified: it changes sign m + 1 times, orthogonal to every "
                           "polynomial of degree m.")

    def basis(self, m: int):
        return [legendre_on(k, self.a, self.b) if self.orthogonal else monomial(k) for k in range(m + 1)]

    def g(self, s: ApproximationState, x: float) -> float:
        return sum(a * gk(x) for a, gk in zip(s.coefficients, self.basis(s.m)))

    def state(self, settings: dict) -> ApproximationState:
        m = settings["m"]
        basis = self.basis(m)
        a = least_squares.normal_equations(basis, self.f, self.inner)
        gram = np.array([[self.inner(gl, gk) for gk in basis] for gl in basis])

        def r(x):
            return self.f(x) - sum(c * gk(x) for c, gk in zip(a, basis))
        return ApproximationState(m, tuple(a), gram, math.sqrt(max(self.inner(r, r), 0.0)))

    def draw(self, figure, s: ApproximationState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        if self.orthogonal:
            ax = figure.add_axes((0.06, 0.1, 0.6, 0.86))
            bars = figure.add_axes((0.72, 0.1, 0.26, 0.86))
            style_axes(bars)
        else:
            ax = figure.add_axes((0.06, 0.1, 0.92, 0.86))
        style_axes(ax)
        xs = np.linspace(self.a, self.b, SAMPLES)
        f = np.array([self.f(t) for t in xs])
        g = np.array([self.g(s, t) for t in xs])
        ax.fill_between(xs, f, g, color=RED, alpha=0.3, linewidth=0, zorder=1)
        ax.plot(xs, f, color=BLUE, linewidth=2.6, zorder=3)
        ax.plot(xs, g, color=TEAL, linewidth=2.2, zorder=4)
        if self.orthogonal:
            colours = [YELLOW if k == chosen else TEAL for k in range(s.m + 1)]
            bars.bar(range(s.m + 1), s.coefficients, color=colours, alpha=0.85, width=0.7)
            bars.axhline(0, color=GREY, linewidth=0.8)
            bars.set_xticks(range(s.m + 1))
            bars.set_xlabel("k", color=GREY, fontsize=9)
            bars.set_xlim(-0.6, self.MAX_DEGREE + 0.6)
            if chosen is not None:
                term_k = legendre_on(chosen, self.a, self.b)
                ax.plot(xs, [s.coefficients[chosen] * term_k(t) for t in xs], color=YELLOW, linewidth=1.8,
                        linestyle=(0, (5, 3)), zorder=5)
        elif chosen is not None:
            x = xs[chosen]
            ax.axvline(x, color=YELLOW, linewidth=1.0, zorder=2)
            ax.scatter([x, x], [f[chosen], g[chosen]], s=30, color=YELLOW, zorder=6, linewidths=0)
        ax.set_xlim(*padded(self.a, self.b, 0.02))
        everything = np.concatenate([f, g])
        ax.set_ylim(*padded(float(everything.min()), float(everything.max()), 0.08))

    def hit(self, figure, s: ApproximationState, event):
        if event.xdata is None:
            return None
        if self.orthogonal:
            if len(figure.axes) < 2 or event.inaxes is not figure.axes[1]:
                return None
            k = int(round(event.xdata))
            return k if 0 <= k <= s.m else None
        if event.inaxes is not figure.axes[0] or not self.a <= event.xdata <= self.b:
            return None
        return int(round((event.xdata - self.a) / (self.b - self.a) * (SAMPLES - 1)))

    def readouts(self, s: ApproximationState) -> list[Readout]:
        names = ["1"] + [f"P{'₁₂₃₄₅₆₇'[k - 1]}" if self.orthogonal else ("x" if k == 1 else f"x<sup>{k}</sup>")
                         for k in range(1, s.m + 1)]
        if self.orthogonal:
            names[0] = "P₀"
        items = [Readout("The best g", f"g = {g_text(s.coefficients, names)}", "rule"),
                 Readout("‖f − g‖ = √(r | r)", sci(s.norm), "error")]
        try:
            kappa = linear_systems.condition_number(s.gram)
        except (linear_systems.SingularMatrixError, ZeroDivisionError):
            kappa = math.inf
        items.append(Readout("κ∞ of the normal matrix", f"{kappa:.4g}", "plain"))
        return items

    def note(self, s: ApproximationState) -> str:
        if self.orthogonal:
            return ("The Legendre polynomials are orthogonal: the normal matrix is diagonal, (P<sub>k</sub> | "
                    "P<sub>k</sub>) = (b − a)/(2k + 1), and each a<sub>k</sub> = (f | P<sub>k</sub>) / "
                    "(P<sub>k</sub> | P<sub>k</sub>) alone. Add a term: the coefficients already there do not change.")
        return ("Each degree more makes the residual smaller. With the monomials the normal matrix is Hilbert's: "
                "1, x, x², … look more and more alike, and κ grows about 30 times per degree; an orthogonal basis "
                "(next topic) keeps it small.")

    def chosen(self, s: ApproximationState, index: int) -> Chosen:
        if self.orthogonal:
            P = legendre_on(index, self.a, self.b)
            numerator, denominator = self.inner(self.f, P), self.inner(P, P)
            return Chosen(f"Term {index}: a<sub>{index}</sub> P<sub>{index}</sub>", f"a<sub>{index}</sub> = "
                          f"{s.coefficients[index]:.10g}",
                          f"(f | P<sub>{index}</sub>) / (P<sub>{index}</sub> | P<sub>{index}</sub>) = "
                          f"{term(numerator, 8)} / {term(denominator, 8)}")
        x = self.a + (self.b - self.a) * index / (SAMPLES - 1)
        f, g = self.f(x), self.g(s, x)
        return Chosen(f"At x = {x:.4g}", f"r = {f - g:.4g}", f"f(x) = {f:.8g}<br>g(x) = {g:.8g}")

    def draw_detail(self, figure, s: ApproximationState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.04, 0.1, 0.92, 0.84))
        style_axes(ax, labels=False)
        xs = np.linspace(self.a, self.b, SAMPLES)
        r = np.array([self.f(t) - self.g(s, t) for t in xs])
        ax.fill_between(xs, r, 0, color=RED, alpha=0.45, linewidth=0)
        ax.plot(xs, r, color=RED, linewidth=1.6)
        ax.axhline(0, color=GREY, linewidth=0.8)
        if chosen is not None and not self.orthogonal:
            ax.axvline(xs[chosen], color=YELLOW, linewidth=1.0)
        reach = max(float(np.max(np.abs(r))), 1e-300)
        ax.set_ylim(-1.3 * reach, 1.3 * reach)

