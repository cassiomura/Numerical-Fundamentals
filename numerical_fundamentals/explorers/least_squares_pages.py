# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: least_squares_pages.py
# ==============================================================================
"""
The laboratories of the fundamentals pages of the Least squares chapter (the app's chapter 3), without Qt. They keep
the Overview's example, f(x) = x^2 on [0, 1], and its notation (explorers/least_squares.py).

- FitLab, fundamentals 1: five points whose values are dragged, fitted by a family that is linear in its coefficients
  (a line, a parabola, 1 and cos pi x). The residuals, their squares, S and the orthogonality of the residual to every
  basis function (B^T r = 0, measured).
- SamplingLab, fundamentals 2: from the weighted sum to the integral. N midpoints with weight 1/N give
  Q_N(g) = (1/N) sum of (f(x_i) - g(x_i))^2, the midpoint rule of E(g) = integral of (f - g)^2. The line is fixed (the
  best one of the five points, or of the interval) or, said as such, recomputed for each N.
- CouplingLab, fundamentals 3: the Gram matrix at work. The plane of the coefficients (c0, c1) with the level curves of
  E; the lines where dE/dc0 = 0 and dE/dc1 = 0 are tilted while the cross term (phi_0 | phi_1) is not zero, and parallel
  to the axes in the orthogonal basis.
- EnlargeLab, fundamentals 3: one, two, three basis functions, monomials or orthogonal: the best coefficients of each
  space, in a table. The orthogonal basis keeps the coefficients already computed.

Every coefficient comes from the cores of least_squares.py (normal_equations by Cholesky, orthogonal_coefficients); the
integrals are the core's Gauss-Legendre inner product, exact for these polynomials.
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import integration, least_squares
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn
from numerical_fundamentals.explorers.lab import (Action, Lab, Metric, Table, box, fitted, lab_axes, legend, mark_clipping,
                                                  outside)
from numerical_fundamentals.explorers.least_squares import (AT_MINIMUM, BASIS_COLORS, POINTS, ROUNDING, SAMPLES, SIDE_BY_SIDE,
                                                            SUBSCRIPTS, X_WINDOW, Y_WINDOW, basis_names, best_lines, combination,
                                                            combine, decimal, draw_parts, gap, grid, identity, interval_product,
                                                            line_text, one, panels, phi1, phi1_text, phi2, squared, target,
                                                            to_basis, to_line)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, SLATE, WHITE

XS = tuple(i / (SAMPLES - 1) for i in range(SAMPLES))
TARGET = tuple(target(x) for x in XS)

def cosine(x: float) -> float:
    return math.cos(math.pi * x)

def number_cell(value: float, digits: int = 4) -> str:
    text = f"{value:.{digits}f}"
    return (text.lstrip("-") if float(text) == 0 else text).replace("-", "−")

def zero_or(value: float) -> tuple[str, str]:
    """A squared error as the strip writes it, and what to say under it when it is rounding."""
    return squared(value), (get_text("lab.ls.metric.rounding") if value < ROUNDING else "")

# ------------------------------------------------------------------------------
# Fundamentals 1: five points and a family linear in its coefficients
# ------------------------------------------------------------------------------
FAMILIES = ("line", "parabola", "cosine")
FAMILY_BASIS = {"line": (one, identity), "parabola": (one, identity, target), "cosine": (one, cosine)}
FAMILY_NAMES = {"line": ("", "x"), "parabola": ("", "x", "x²"), "cosine": ("", "cos πx")}
FIT_VALUES = tuple(target(x) for x in POINTS)
FIT_WINDOW = (-0.45, 1.35)

@dataclass(frozen=True)
class FitState:
    family: str
    ys: tuple[float, ...]
    chosen: int
    c: tuple[float, ...]                    # the best coefficients, from the normal system
    fitted: tuple[float, ...]               # g(x_i)
    residuals: tuple[float, ...]            # y_i - g(x_i)
    S: float
    orthogonality: float                    # the largest |sum of r_i phi_j(x_i)|: zero at the minimum, to rounding
    curve: tuple[float, ...]
    marks: tuple[tuple[float, float], ...]

    @property
    def text(self) -> str:
        return combination(self.c, FAMILY_NAMES[self.family], " " if self.family == "cosine" else "")

class FitLab(Lab):
    """The best fit of five dragged values by 1, x; by 1, x, x^2; or by 1, cos pi x: the same normal system."""

    def __init__(self):
        self.controls = (Control("family", get_text("lab.fit.family"), FAMILIES, 0,
                                 names=tuple(get_text(f"lab.fit.family.{family}") for family in FAMILIES),
                                 tip=get_text("lab.fit.family_tip")),)
        self.data = {"ys": FIT_VALUES, "chosen": 2}
        self.height = 330
        self.grip = 0.0
        self.product = least_squares.discrete_inner_product(POINTS)

    def state(self, settings: dict) -> FitState:
        family, ys = settings["family"], tuple(settings["ys"])
        basis = FAMILY_BASIS[family]
        table = dict(zip(POINTS, ys, strict=True))
        c = least_squares.normal_equations(list(basis), table.get, self.product)
        g = combine(c, basis)

        def r(x: float) -> float:
            return table[x] - g(x)
        curve = tuple(g(x) for x in XS)
        return FitState(family, ys, settings["chosen"], tuple(float(v) for v in c), tuple(g(x) for x in POINTS),
                        tuple(r(x) for x in POINTS), self.product(r, r), max(abs(self.product(r, phi)) for phi in basis), curve,
                        tuple(outside(XS, curve, *FIT_WINDOW)))

    def draw(self, figure, s: FitState, hovered) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=18, bottom=34, left=52, right=14),), CARD)
        ax.axhline(0, color=DARK_GREY, linewidth=0.8)
        for x, y, fit in zip(POINTS, s.ys, s.fitted, strict=True):
            ax.plot([x, x], [fit, y], color=GOLD, linewidth=2.0, zorder=3, solid_capstyle="butt")
        ax.plot([], [], color=GOLD, linewidth=2.0, label=get_text("lab.ls.legend.residual"))
        ax.plot(XS, s.curve, color=BLUE, linewidth=2.5, zorder=5, label=get_text("lab.fit.legend.fit"))
        ax.scatter(POINTS, s.ys, s=64, color=WHITE, edgecolors=CARD, linewidths=1.0, zorder=7, label=get_text("lab.fit.legend.data"))
        ax.scatter([POINTS[s.chosen]], [s.ys[s.chosen]], s=210, facecolors="none", edgecolors=GREY, linewidths=1.2, zorder=8)
        if hovered is not None:
            x, y, r = POINTS[hovered], s.ys[hovered], s.residuals[hovered]
            ax.scatter([x], [y], s=210, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9)
            ax.text(x + 0.02, y - r / 2, get_text("lab.ls.hover.residual", i=SUBSCRIPTS[hovered + 1], r=drawn(r), square=drawn(r * r)),
                    color=WHITE, fontsize=9.5, ha="left", va="center", zorder=10, bbox=HOVER_BOX)
        ax.set_xlim(*X_WINDOW)
        ax.set_ylim(*FIT_WINDOW)
        mark_clipping(ax, s.marks, *FIT_WINDOW, BLUE)
        legend(ax, "upper left")

    def hit(self, figure, s: FitState, event):
        return nearest(figure.axes[0], list(zip(POINTS, s.ys, strict=True)), event, radius=16) if figure.axes else None

    def grabbable(self, hovered) -> bool:
        return hovered is not None

    def grab(self, figure, s: FitState, event):
        handle = self.hit(figure, s, event)
        if handle is not None:
            self.grip = s.ys[handle] - event.ydata                  # the point keeps its distance from the pointer
        return handle

    def drag(self, figure, s: FitState, handle, event, settings: dict) -> dict | None:
        if not figure.axes or event.inaxes is not figure.axes[0] or event.ydata is None:
            return None
        ys = list(settings["ys"])
        ys[handle] = round(min(max(event.ydata + self.grip, FIT_WINDOW[0] + 0.1), FIT_WINDOW[1] - 0.1), 2)
        return settings | {"ys": tuple(ys), "chosen": handle}

    def press(self, key: str, s: FitState, settings: dict) -> dict | None:
        i = settings["chosen"]
        if key in ("left", "right"):
            return settings | {"chosen": (i + (1 if key == "right" else -1)) % len(POINTS)}
        ys = list(settings["ys"])
        ys[i] = round(min(max(ys[i] + (0.05 if key == "up" else -0.05), FIT_WINDOW[0] + 0.1), FIT_WINDOW[1] - 0.1), 2)
        return settings | {"ys": tuple(ys)}

    def metrics(self, s: FitState) -> list[Metric]:
        value, rounding = zero_or(s.S)
        return [Metric(get_text("lab.fit.metric.fit"), s.text, tip=get_text("lab.fit.metric.fit_tip")),
                Metric(get_text("lab.ls.metric.S"), value, "accent", get_text("lab.ls.metric.S_tip"), detail=rounding, detail_kind="ok"),
                Metric(get_text("lab.fit.metric.orthogonality"), sci(s.orthogonality, 2), "ok", get_text("lab.fit.metric.orthogonality_tip"))]

    def note(self, s: FitState) -> str:
        return get_text("lab.fit.note.zero" if s.S < ROUNDING else f"lab.fit.note.{s.family}")

    def caption(self, s: FitState) -> str:
        return get_text("lab.fit.caption")

    def alert(self, s: FitState) -> str:
        return get_text("lab.scale.outside_plain") if s.marks else ""

    def table(self, s: FitState, hovered) -> Table:
        rows = tuple((str(i + 1), f"{x:.1f}", number_cell(y, 2), number_cell(fit), number_cell(r), number_cell(r * r, 5))
                     for i, (x, y, fit, r) in enumerate(zip(POINTS, s.ys, s.fitted, s.residuals, strict=True)))
        total = ("", "", "", "Σ", number_cell(sum(s.residuals)), number_cell(s.S, 5))
        return Table(("i", "xᵢ", "yᵢ", "g(xᵢ)", "rᵢ = yᵢ − g(xᵢ)", "rᵢ²"), rows, total, hovered)

# ------------------------------------------------------------------------------
# Fundamentals 2: from the weighted sum to the integral
# ------------------------------------------------------------------------------
LINES = ("five", "interval", "each")
COUNTS = tuple(range(2, 41))                # one sample determines no line: the x of a fitted line must vary

def midpoints(count: int) -> tuple[float, ...]:
    return tuple((i - 0.5) / count for i in range(1, count + 1))

def area_between(a: float, b: float) -> float:
    """The integral of |x^2 - a - b x| over [0, 1]: the interval is cut at the roots of the gap, and on each piece the
    3-point Gauss-Legendre rule integrates the parabola exactly."""
    r = gap(combine((a, b), (one, identity)))
    cuts = [0.0, 1.0]
    discriminant = b * b + 4 * a
    if discriminant > 0:
        cuts += [x for x in ((b - math.sqrt(discriminant)) / 2, (b + math.sqrt(discriminant)) / 2) if 0.0 < x < 1.0]
    cuts.sort()
    return sum(abs(integration.gauss_legendre(r, left, right, 3)) for left, right in zip(cuts, cuts[1:], strict=False))

@dataclass(frozen=True)
class SamplingState:
    count: int
    line: str
    a: float
    b: float
    xs: tuple[float, ...]                   # the N midpoints
    residuals: tuple[float, ...]
    Q: float                                # (1/N) sum of r_i^2
    E: float                                # integral of (f - g)^2
    area: float                             # integral of |f - g|
    curve: tuple[float, ...]                # g on the drawing samples
    squares: tuple[float, ...]              # (f - g)^2 on the drawing samples

class SamplingLab(Lab):
    """Q_N(g), the midpoint rule of the squared gap, against E(g), its integral."""

    def __init__(self):
        self.controls = (
            Control("count", get_text("lab.sampling.count"), COUNTS, COUNTS.index(5), show=lambda n: f"N = {n}", shortcuts=(5, 10, 20, 40),
                    tip=get_text("lab.sampling.count_tip")),
            Control("line", get_text("lab.sampling.line"), LINES, 0, names=tuple(get_text(f"lab.sampling.line.{line}") for line in LINES),
                    tip=get_text("lab.sampling.line_tip")))
        self.height = 430
        self.product = interval_product()
        self.five, self.whole = best_lines()

    def line(self, name: str, xs: tuple[float, ...]) -> tuple[float, float]:
        if name == "five":
            return self.five
        if name == "interval":
            return self.whole
        weights = [1 / len(xs)] * len(xs)
        a, b = least_squares.normal_equations([one, identity], target, least_squares.weighted_inner_product(xs, weights))
        return float(a), float(b)

    def state(self, settings: dict) -> SamplingState:
        count, name = settings["count"], settings["line"]
        xs = midpoints(count)
        a, b = self.line(name, xs)
        g = combine((a, b), (one, identity))
        r = gap(g)
        sample_product = least_squares.weighted_inner_product(xs, [1 / count] * count)
        return SamplingState(count, name, a, b, xs, tuple(r(x) for x in xs), sample_product(r, r), self.product(r, r),
                             area_between(a, b), tuple(g(x) for x in XS), tuple(r(x) ** 2 for x in XS))

    def draw(self, figure, s: SamplingState, hovered) -> None:
        upper = box(figure, top=18, bottom=34, left=62, right=14, gap=44, share=0.5)
        lower = box(figure, top=18, bottom=34, left=62, right=14, gap=44, share=0.5, lower=True)
        top, bottom = lab_axes(figure, (upper, lower), CARD)
        top.axhline(0, color=DARK_GREY, linewidth=0.8)
        top.plot(XS, TARGET, color=SLATE, linewidth=3.2, zorder=2, label=get_text("lab.ls.legend.target"))
        top.plot(XS, s.curve, color=BLUE, linewidth=2.3, zorder=4, label=f"g(x) = {line_text(s.a, s.b)}")
        for x, r in zip(s.xs, s.residuals, strict=True):
            top.plot([x, x], [target(x) - r, target(x)], color=GOLD, linewidth=1.6, zorder=3, solid_capstyle="butt")
        top.scatter(s.xs, [target(x) for x in s.xs], s=22 if s.count > 20 else 34, color=WHITE, edgecolors=CARD, linewidths=0.8, zorder=6,
                    label=get_text("lab.sampling.legend.samples"))
        top.set_xlim(*X_WINDOW)
        top.set_ylim(-0.3, 1.1)
        top.tick_params(labelbottom=False)
        legend(top, "upper left")
        width = 1 / s.count
        bottom.bar(s.xs, [r * r for r in s.residuals], width=width, color=BLUE, alpha=0.28, edgecolor=BLUE, linewidth=0.9, zorder=3,
                   label=get_text("lab.sampling.legend.bars"))
        bottom.fill_between(XS, 0, s.squares, color=GOLD, alpha=0.14, linewidth=0, zorder=2)
        bottom.plot(XS, s.squares, color=GOLD, linewidth=2.0, zorder=4, label=get_text("lab.sampling.legend.square"))
        bottom.axhline(0, color=DARK_GREY, linewidth=0.8)
        bottom.set_xlim(*X_WINDOW)
        bottom.set_ylim(0, fitted(list(s.squares) + [r * r for r in s.residuals] + [0.0], 0.12)[1])
        bottom.set_ylabel("[f(x) − g(x)]²", color=GREY, fontsize=9)
        legend(bottom, "upper center", 2)

    def metrics(self, s: SamplingState) -> list[Metric]:
        return [Metric("N", str(s.count)),
                Metric(get_text("lab.sampling.metric.Q"), squared(s.Q), "accent", get_text("lab.sampling.metric.Q_tip"), BLUE),
                Metric(get_text("lab.sampling.metric.E"), squared(s.E), "plain", get_text("lab.ls.metric.E_tip"), GOLD),
                Metric("Q<sub>N</sub> − E", sci(s.Q - s.E, 2), "plain", get_text("lab.sampling.metric.difference_tip")),
                Metric(get_text("lab.sampling.metric.area"), squared(s.area ** 2), "plain", get_text("lab.sampling.metric.area_tip"),
                       detail=get_text("lab.sampling.metric.area_detail", area=squared(s.area)))]

    def note(self, s: SamplingState) -> str:
        if s.line == "each":
            return get_text("lab.sampling.note.each", line=line_text(s.a, s.b))
        if s.line == "five" and s.count == 5:
            return get_text("lab.sampling.note.five")
        return get_text("lab.sampling.note.fixed")

    def caption(self, s: SamplingState) -> str:
        return get_text("lab.sampling.caption")

# ------------------------------------------------------------------------------
# Fundamentals 3: the cross term couples the coefficients
# ------------------------------------------------------------------------------
PLANE = ((-0.8, 1.0), (-0.2, 1.6))          # the window of the plane (c0, c1)
LEVELS = (0.01, 0.02, 0.05, 0.1, 0.2)       # the level curves of E drawn
PLANE_SAMPLES = 81

@dataclass(frozen=True)
class CouplingState:
    t: float
    a: float
    b: float
    c: tuple[float, float]                  # the line in the basis shown
    G: tuple[tuple[float, float], tuple[float, float]]
    d: tuple[float, float]                  # (f | phi_i)
    ff: float                               # (f | f)
    best: tuple[float, float]               # the solution of G c = d
    E: float
    curve: tuple[float, ...]

    @property
    def best_c0(self) -> float:
        """The c0 that minimizes E with c1 held: G00 c0 + G01 c1 = d0."""
        return (self.d[0] - self.G[0][1] * self.c[1]) / self.G[0][0]

    @property
    def best_c1(self) -> float:
        return (self.d[1] - self.G[0][1] * self.c[0]) / self.G[1][1]

    @property
    def pivot(self) -> float:
        return self.t / (1 + self.t)

class CouplingLab(Lab):
    """The level curves of E in the plane of the coefficients, while the basis goes from canonical to orthogonal."""

    def __init__(self):
        positions = grid(0.0, 1.0, 0.05)
        self.controls = (Control("t", get_text("lab.ls.change"), positions, 0, show=lambda t: f"φ₁ = {phi1_text(t)}", width=240,
                                 ends=(get_text("lab.ls.side.canonical"), get_text("lab.ls.side.orthogonal")),
                                 tip=get_text("lab.ls.change_tip")),)
        self.actions = (Action("best", get_text("lab.coupling.best"), get_text("lab.coupling.best_tip")),)
        self.data = {"a": 0.0, "b": 1.0}
        self.height = 350
        self.grip = (0.0, 0.0)
        self.product = interval_product()

    def height_for(self, width: int) -> int:
        return self.height if width >= SIDE_BY_SIDE else 600

    def state(self, settings: dict) -> CouplingState:
        t, a, b = settings["t"], settings["a"], settings["b"]
        basis = (one, phi1(t))
        G = tuple(tuple(self.product(u, v) for v in basis) for u in basis)
        d = tuple(self.product(target, u) for u in basis)
        best = least_squares.normal_equations(list(basis), target, self.product)
        c = to_basis(a, b, t)
        g = combine(c, basis)
        r = gap(g)
        return CouplingState(t, a, b, c, G, d, self.product(target, target), (float(best[0]), float(best[1])), self.product(r, r),
                             tuple(g(x) for x in XS))

    def draw(self, figure, s: CouplingState, hovered) -> None:
        main_box, plane_box = panels(figure, share=0.5, bottom=46)
        main, plane = lab_axes(figure, (main_box, plane_box), CARD)
        c0, c1 = s.c
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        main.plot(XS, TARGET, color=SLATE, linewidth=3.2, zorder=2, label=get_text("lab.ls.legend.target"))
        main.plot(XS, s.curve, color=BLUE, linewidth=2.4, zorder=5, label=get_text("lab.ls.legend.line"))
        main.plot([s.pivot, 1.0], [c0, c0], color=BASIS_COLORS[0], linewidth=1.3, linestyle=(0, (5, 3)), zorder=4)
        main.plot([1.0, 1.0], [c0, c0 + c1], color=BASIS_COLORS[1], linewidth=2.2, zorder=4, solid_capstyle="butt")
        main.scatter([s.pivot], [c0], s=100, facecolors=CARD, edgecolors=BASIS_COLORS[0], linewidths=2.0, zorder=8)
        main.text(s.pivot, c0 - 0.07, "c₀", color=BASIS_COLORS[0], fontsize=10, ha="center", va="top", zorder=9)
        main.text(1.012, c0 + c1 / 2, "c₁", color=BASIS_COLORS[1], fontsize=10, ha="left", va="center", zorder=9, clip_on=False)
        main.set_xlim(*X_WINDOW)
        main.set_ylim(*Y_WINDOW)
        legend(main, "upper left")
        (low0, high0), (low1, high1) = PLANE
        u = np.linspace(low0, high0, PLANE_SAMPLES)
        v = np.linspace(low1, high1, PLANE_SAMPLES)
        U, V = np.meshgrid(u, v)
        (g00, g01), (_g10, g11) = s.G
        E = s.ff - 2 * (s.d[0] * U + s.d[1] * V) + g00 * U * U + 2 * g01 * U * V + g11 * V * V
        plane.contour(U, V, E, levels=LEVELS, colors=GREY, linewidths=0.9, alpha=0.75)
        ends = np.array([low1, high1])
        plane.plot((s.d[0] - g01 * ends) / g00, ends, color=BASIS_COLORS[0], linewidth=1.5, linestyle=(0, (5, 3)), zorder=3,
                   label=get_text("lab.coupling.legend.c0"))
        ends = np.array([low0, high0])
        plane.plot(ends, (s.d[1] - g01 * ends) / g11, color=BASIS_COLORS[1], linewidth=1.5, linestyle=(0, (2, 2)), zorder=3,
                   label=get_text("lab.coupling.legend.c1"))
        plane.plot([c0, s.best_c0], [c1, c1], color=BASIS_COLORS[0], linewidth=1.0, zorder=4)
        plane.plot([c0, c0], [c1, s.best_c1], color=BASIS_COLORS[1], linewidth=1.0, zorder=4)
        plane.scatter([s.best[0]], [s.best[1]], s=70, marker="D", color=WHITE, edgecolors=CARD, linewidths=1.0, zorder=6,
                      label=get_text("lab.coupling.legend.best"))
        plane.scatter([c0], [c1], s=90, color=BLUE, edgecolors=CARD, linewidths=1.2, zorder=7)
        plane.text(c0 + 0.04, c1 + 0.05, f"({decimal(c0)}, {decimal(c1)})", color=BLUE, fontsize=9.5, ha="left", va="bottom", zorder=8)
        if hovered == "point":
            plane.scatter([c0], [c1], s=260, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=8)
        plane.set_xlim(low0, high0)
        plane.set_ylim(low1, high1)
        plane.set_xlabel("c₀", color=BASIS_COLORS[0], fontsize=10)
        plane.set_ylabel("c₁", color=BASIS_COLORS[1], fontsize=10)
        legend(plane, "upper right")

    def hit(self, figure, s: CouplingState, event):
        if len(figure.axes) < 2:
            return None
        return None if nearest(figure.axes[1], [s.c], event, radius=16) is None else "point"

    def grabbable(self, hovered) -> bool:
        return hovered == "point"

    def grab(self, figure, s: CouplingState, event):
        if self.hit(figure, s, event) is None:
            return None
        self.grip = (s.c[0] - event.xdata, s.c[1] - event.ydata)
        return "point"

    @staticmethod
    def moved(settings: dict, c0: float, c1: float) -> dict:
        (low0, high0), (low1, high1) = PLANE
        a, b = to_line(min(max(round(c0, 2), low0), high0), min(max(round(c1, 2), low1), high1), settings["t"])
        return settings | {"a": a, "b": b}

    def drag(self, figure, s: CouplingState, handle, event, settings: dict) -> dict | None:
        if len(figure.axes) < 2 or event.inaxes is not figure.axes[1] or event.xdata is None:
            return None
        return self.moved(settings, event.xdata + self.grip[0], event.ydata + self.grip[1])

    def press(self, key: str, s: CouplingState, settings: dict) -> dict | None:
        step = {"left": (-0.01, 0.0), "right": (0.01, 0.0), "up": (0.0, 0.01), "down": (0.0, -0.01)}[key]
        return self.moved(settings, s.c[0] + step[0], s.c[1] + step[1])

    def act(self, key: str, s: CouplingState, settings: dict) -> dict:
        a, b = to_line(*s.best, s.t)
        return settings | {"a": a, "b": b}

    def metrics(self, s: CouplingState) -> list[Metric]:
        cross = s.G[0][1]
        orthogonal = abs(cross) < AT_MINIMUM
        least = get_text("lab.ls.metric.least") if abs(s.E - self.least()) <= AT_MINIMUM else ""
        return [Metric(get_text("lab.coupling.metric.cross"), squared(cross), "ok" if orthogonal else "warning",
                       get_text("lab.ls.metric.cross_tip"), detail=get_text("lab.ls.metric.orthogonal") if orthogonal else "",
                       detail_kind="ok"),
                Metric(get_text("lab.coupling.metric.best_c0"), decimal(s.best_c0, 4), "plain", get_text("lab.coupling.metric.best_c0_tip"),
                       BASIS_COLORS[0]),
                Metric(get_text("lab.coupling.metric.best_c1"), decimal(s.best_c1, 4), "plain", get_text("lab.coupling.metric.best_c1_tip"),
                       BASIS_COLORS[1]),
                Metric("‖f − g‖²", squared(s.E), "accent", get_text("lab.ls.metric.E_tip"), detail=least, detail_kind="ok")]

    def least(self) -> float:
        a, b = best_lines()[1]
        r = gap(combine((a, b), (one, identity)))
        return self.product(r, r)

    def note(self, s: CouplingState) -> str:
        return get_text("lab.coupling.note.orthogonal" if s.t == 1 else "lab.coupling.note.coupled")

    def caption(self, s: CouplingState) -> str:
        return get_text("lab.coupling.caption")

# ------------------------------------------------------------------------------
# Fundamentals 3: one more function, and the coefficients already computed
# ------------------------------------------------------------------------------
KINDS = ("monomial", "orthogonal")
KIND_BASIS = {"monomial": (one, identity, target), "orthogonal": (one, phi1(1.0), phi2)}
KIND_NAMES = {"monomial": ("1", "x", "x²"), "orthogonal": ("1", "2x − 1", "6x² − 6x + 1")}

@dataclass(frozen=True)
class EnlargeState:
    kind: str
    count: int
    rows: tuple[tuple[tuple[float, ...], float], ...]       # for 1, 2 and 3 functions: the best coefficients and E
    cross: float                                            # the largest |(phi_i | phi_j)|, i != j
    curve: tuple[float, ...]

    @property
    def c(self) -> tuple[float, ...]:
        return self.rows[self.count - 1][0]

    @property
    def E(self) -> float:
        return self.rows[self.count - 1][1]

class EnlargeLab(Lab):
    """The best approximation of x^2 with one, two and three basis functions: which coefficients change?"""

    def __init__(self):
        self.controls = (
            Control("kind", get_text("lab.ls.basis"), KINDS, 0, names=tuple(get_text(f"lab.enlarge.kind.{kind}") for kind in KINDS),
                    tip=get_text("lab.enlarge.kind_tip")),
            Control("count", get_text("lab.enlarge.count"), (1, 2, 3), 1, names=("1", "2", "3"), tip=get_text("lab.enlarge.count_tip")))
        self.height = 300
        self.product = interval_product()

    def height_for(self, width: int) -> int:
        return self.height if width >= SIDE_BY_SIDE else 470

    def best(self, kind: str, count: int) -> tuple[float, ...]:
        """Monomials: the normal system of the first `count` functions. Orthogonal: each coefficient on its own."""
        basis = list(KIND_BASIS[kind][:count])
        if kind == "orthogonal":
            return tuple(least_squares.orthogonal_coefficients(basis, target, self.product))
        return tuple(float(v) for v in least_squares.normal_equations(basis, target, self.product))

    def state(self, settings: dict) -> EnlargeState:
        kind, count = settings["kind"], settings["count"]
        basis = KIND_BASIS[kind]
        rows = []
        for n in (1, 2, 3):
            c = self.best(kind, n)
            r = gap(combine(c, basis[:n]))
            rows.append((c, self.product(r, r)))
        cross = max(abs(self.product(basis[i], basis[j])) for i in range(3) for j in range(i))
        g = combine(rows[count - 1][0], basis[:count])
        return EnlargeState(kind, count, tuple(rows), cross, tuple(g(x) for x in XS))

    def draw(self, figure, s: EnlargeState, hovered) -> None:
        main, parts = lab_axes(figure, panels(figure), CARD)
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        main.plot(XS, TARGET, color=SLATE, linewidth=3.4, zorder=2, label=get_text("lab.ls.legend.target"))
        main.plot(XS, s.curve, color=BLUE, linewidth=2.4, zorder=5, label=get_text("lab.enlarge.legend.best", n=s.count))
        main.set_xlim(*X_WINDOW)
        main.set_ylim(-0.3, 1.15)
        legend(main, "upper left")
        basis = KIND_BASIS[s.kind][:s.count]
        curves = [tuple(c * phi(x) for x in XS) for c, phi in zip(s.c, basis, strict=True)]
        labels = [f"c{SUBSCRIPTS[k]} {name}" for k, name in enumerate(basis_names(s.count))]
        draw_parts(parts, XS, curves, labels, (-0.6, 1.1), get_text("lab.ls.parts.contributions"))

    def metrics(self, s: EnlargeState) -> list[Metric]:
        value, rounding = zero_or(s.E)
        orthogonal = s.cross < AT_MINIMUM
        return [Metric(get_text("lab.ls.metric.basis"), "{" + ", ".join(KIND_NAMES[s.kind][:s.count]) + "}"),
                Metric(get_text("lab.ls.metric.written"), combination(s.c, basis_names(s.count))),
                Metric(get_text("lab.ls.metric.E"), value, "accent", get_text("lab.ls.metric.E_tip"), detail=rounding, detail_kind="ok"),
                Metric(get_text("lab.enlarge.metric.cross"), squared(s.cross), "ok" if orthogonal else "warning",
                       get_text("lab.enlarge.metric.cross_tip"))]

    def note(self, s: EnlargeState) -> str:
        return get_text(f"lab.enlarge.note.{s.kind}")

    def caption(self, s: EnlargeState) -> str:
        return get_text("lab.enlarge.caption")

    def table(self, s: EnlargeState, hovered) -> Table:
        rows = []
        for n, (c, E) in enumerate(s.rows, start=1):
            cells = [number_cell(v) for v in c] + ["·"] * (3 - n)
            rows.append((", ".join(KIND_NAMES[s.kind][:n]), *cells,
                         get_text("lab.enlarge.table.zero", value=squared(E)) if E < ROUNDING else squared(E)))
        return Table((get_text("lab.enlarge.table.space"), "c₀", "c₁", "c₂", "‖f − g‖²"), tuple(rows), chosen=s.count - 1)
