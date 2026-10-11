# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4 (the app's chapter 3), Least squares and orthogonal bases: the Overview's laboratory, without Qt
(explorers/lab.py). The laboratories of its pages are in least_squares_pages.py and least_squares_fea.py.

ApproximationLab: f(x) = x^2 on [0, 1] approximated by a line g(x) = a + b x, in three modes of free access that share
the line being explored:

- points: the five data (x_i, x_i^2), x_i = 0.1, 0.3, 0.5, 0.7, 0.9; the vertical residuals r_i = y_i - g(x_i) and
  S(a, b) = sum of r_i^2. "Show best fit" puts the line where the normal system puts it.
- function: the whole parabola; the criterion becomes E(a, b) = integral of (x^2 - a - b x)^2 over [0, 1].
- basis: the same line written in the basis {1, phi_1}, phi_1(x) = (1 + t) x - t, from the canonical {1, x} (t = 0) to
  the orthogonal {1, 2x - 1} (t = 1): g = c0 + c1 phi_1 with c1 = b/(1 + t), c0 = a + t c1. The slider moves the basis and
  the coefficients, never the line. On demand: the coefficients moved one by one in the canonical or the orthogonal
  basis; and phi_2(x) = 6x^2 - 6x + 1 added to the best line of the interval, its coefficient going from 0 to its
  best value (an experiment with its own state: the line explored is kept).

The line is moved by its sliders, by two handles on the figure (the ring is where phi_1 = 0: its height is c0; the dot
at x = 1 sets the rise c1) or by the arrow keys. Every number comes from the cores of least_squares.py: the inner
products (a sum over the points, an integral by Gauss-Legendre, exact for these polynomials), the normal system solved
by Cholesky, the coefficients of an orthogonal basis one by one. g is always evaluated from the representation on
screen, sum of c_k phi_k. Numbers keep the decimal point in every language.
"""
from dataclasses import dataclass
from functools import cache

from numerical_fundamentals import least_squares
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn
from numerical_fundamentals.explorers.lab import LINK, Action, Lab, Metric, box, lab_axes, legend, mark_clipping, outside, page_link
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, PURPLE, SLATE, TEAL, WHITE

INTERVAL = (0.0, 1.0)
POINTS = (0.1, 0.3, 0.5, 0.7, 0.9)
SAMPLES = 201
X_WINDOW = (-0.045, 1.045)
Y_WINDOW = (-0.55, 1.45)
SIDE_BY_SIDE = 700                          # pixels: a figure at least this wide puts its second panel at the right
ROUNDING = 1e-24                            # a squared error below this is rounding: its exact value is 0
AT_MINIMUM = 1e-12                          # a criterion this close to its minimum is the minimum, to rounding
MODES = ("points", "function", "basis")
SIDES = ("canonical", "orthogonal")
BASIS_COLORS = (TEAL, PURPLE, GREEN)        # phi_0, phi_1, phi_2 and their contributions
SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"

def target(x: float) -> float:
    return x * x

def one(x: float) -> float:
    return 1.0

def identity(x: float) -> float:
    return x

def phi1(t: float):
    """The second basis function at the position t of the change of basis: x at t = 0, 2x - 1 at t = 1."""
    def function(x: float) -> float:
        return (1 + t) * x - t
    return function

def phi2(x: float) -> float:
    return 6 * x * x - 6 * x + 1

def to_basis(a: float, b: float, t: float) -> tuple[float, float]:
    """(c0, c1) of the line a + b x in the basis {1, (1 + t) x - t}."""
    c1 = b / (1 + t)
    return a + t * c1, c1

def to_line(c0: float, c1: float, t: float) -> tuple[float, float]:
    """(a, b) of the line c0 + c1 ((1 + t) x - t)."""
    return c0 - t * c1, (1 + t) * c1

def combine(coefficients, basis):
    """g = sum of c_k phi_k, evaluated from the representation."""
    def g(x: float) -> float:
        return sum(c * phi(x) for c, phi in zip(coefficients, basis))
    return g

def gap(g):
    def r(x: float) -> float:
        return target(x) - g(x)
    return r

@cache
def interval_product():
    """(u | v) = integral of u v over [0, 1]: the core's Gauss-Legendre inner product, computed once."""
    return least_squares.continuous_inner_product(*INTERVAL)

@cache
def best_lines() -> tuple[tuple[float, float], tuple[float, float]]:
    """The best line for the five points and for the interval: the normal system of each inner product, by Cholesky."""
    discrete = least_squares.normal_equations([one, identity], target, least_squares.discrete_inner_product(POINTS))
    continuous = least_squares.normal_equations([one, identity], target, interval_product())
    return (float(discrete[0]), float(discrete[1])), (float(continuous[0]), float(continuous[1]))

@cache
def orthogonal_expansion() -> tuple[float, float, float]:
    """The coefficients of x^2 in the orthogonal basis 1, 2x - 1, 6x^2 - 6x + 1, each one on its own."""
    return tuple(least_squares.orthogonal_coefficients([one, phi1(1.0), phi2], target, interval_product()))

# ------------------------------------------------------------------------------
# Numbers and expressions as the labs of this chapter write them
# ------------------------------------------------------------------------------
def decimal(value: float, digits: int = 2, fine: int = 4) -> str:
    """A coefficient: two decimals on the sliders' grid, four when it lies between two of its values (an optimum)."""
    text = f"{value:.{digits}f}" if abs(value - round(value, digits)) < 5e-9 else f"{value:.{fine}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace("-", "−")

def combination(coefficients, names, joint: str = " ") -> str:
    """0.33 φ₀ + 0.50 φ₁, or −0.17 + 1.00x: an empty name is the constant term."""
    parts = []
    for k, (c, name) in enumerate(zip(coefficients, names, strict=True)):
        negative = decimal(c).startswith("−")
        text = decimal(abs(c)) if k else decimal(c)
        term = f"{text}{joint}{name}" if name else text
        parts.append(term if not k else (" − " if negative else " + ") + term)
    return "".join(parts)

def line_text(a: float, b: float) -> str:
    return combination((a, b), ("", "x"), "")

def phi1_text(t: float) -> str:
    if t == 0:
        return "x"
    if t == 1:
        return "2x − 1"
    return f"{decimal(1 + t)}x − {decimal(t)}"

def squared(value: float) -> str:
    """A sum or an integral of squares (rich text): four significant digits."""
    return sci(value, 3)

def basis_names(count: int) -> tuple[str, ...]:
    return tuple(f"φ{SUBSCRIPTS[k]}" for k in range(count))

def panels(figure, share: float = 0.66, top: float = 18, bottom: float = 34, left: float = 52, right: float = 14):
    """The boxes of a main plot and a smaller second panel: side by side in a wide figure, stacked in a narrow one."""
    width = figure.get_figwidth() * figure.dpi
    if width < SIDE_BY_SIDE:
        return (box(figure, top, bottom, left, right, gap=52, share=0.6),
                box(figure, top, bottom, left, right, gap=52, share=0.6, lower=True))
    x, y, w, h = box(figure, top, bottom, left, right)
    between = 62 / width
    wide = (w - between) * share
    return (x, y, wide, h), (x + wide + between, y, w - between - wide, h)

def draw_parts(ax, xs, curves, labels, window: tuple[float, float], title: str) -> None:
    """The second panel: basis functions, or the contributions c_k phi_k whose sum is g, each with its colour and dash."""
    dashes = ("-", (0, (6, 2)), (0, (2, 2)))
    ax.axhline(0, color=DARK_GREY, linewidth=0.8)
    for k, (curve, label) in enumerate(zip(curves, labels, strict=True)):
        ax.plot(xs, curve, color=BASIS_COLORS[k], linewidth=2.0, linestyle=dashes[k], label=label)
    values = [v for curve in curves for v in curve]
    ax.set_xlim(*X_WINDOW)
    ax.set_ylim(min(window[0], min(values) - 0.1), max(window[1], max(values) + 0.1))
    ax.set_title(title, color=GREY, fontsize=9.5, loc="left", pad=6)
    legend(ax, "lower right")

# ------------------------------------------------------------------------------
# The Overview: one line, three criteria of reading it
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class ApproximationState:
    mode: str                               # points, function or basis
    experiment: str                         # in the basis mode: change, coefficients or extend
    a: float                                # the line explored, a + b x
    b: float
    t: float                                # the position of the basis shown
    c: tuple[float, ...]                    # the coefficients of the curve shown in that basis
    share: float                            # the part of phi_2's best coefficient added (extend)
    curve: tuple[float, ...]                # g on the drawing samples, from sum of c_k phi_k
    residuals: tuple[float, ...]            # y_i - g(x_i) at the five points
    S: float                                # sum of the squared residuals
    E: float                                # integral of (f - g)^2 over [0, 1]
    cross: float                            # (phi_0 | phi_1) of the basis shown
    least: float                            # the minimum of the mode's criterion over the lines
    marks: tuple[tuple[float, float], ...]  # where the curve leaves the window

    @property
    def criterion(self) -> float:
        return self.S if self.mode == "points" else self.E

    @property
    def optimal(self) -> bool:
        return self.experiment != "extend" and abs(self.criterion - self.least) <= AT_MINIMUM

    @property
    def pivot(self) -> float:
        """Where phi_1 = 0: the height of the line there is c0."""
        return self.t / (1 + self.t)

    @property
    def movable(self) -> bool:
        return self.mode != "basis" or self.experiment == "coefficients"

def grid(low: float, high: float, step: float = 0.01) -> tuple[float, ...]:
    return tuple(round(low + step * i, 2) for i in range(round((high - low) / step) + 1))

PAGES = {"points": "discrete", "function": "continuous", "basis": "orthogonal_basis"}     # the page of each mode

class ApproximationLab(Lab):
    """A line against x^2 on [0, 1]: fitted to five points, to the whole interval, and written in two bases."""

    def __init__(self):
        def shown(letter: str):
            return lambda value: f"{letter} = {decimal(value)}"
        heights, slopes, positions = grid(-0.6, 0.6), grid(0.0, 2.0), grid(0.0, 1.0, 0.05)

        def moving(settings: dict) -> bool:
            return settings["mode"] == "basis" and not settings["coefficients"] and not settings["extend"]

        def tuning(settings: dict) -> bool:
            return settings["mode"] == "basis" and settings["coefficients"]
        self.controls = (
            Control("mode", "", MODES, 0, names=tuple(get_text(f"lab.ls.mode.{mode}") for mode in MODES), alone=True),
            Control("a", get_text("lab.ls.height"), heights, heights.index(0.0), show=shown("a"), width=200,
                    visible=lambda s: s["mode"] != "basis", tip=get_text("lab.ls.height_tip")),
            Control("b", get_text("lab.ls.slope"), slopes, slopes.index(1.0), show=shown("b"), width=200,
                    visible=lambda s: s["mode"] != "basis", tip=get_text("lab.ls.slope_tip")),
            Control("t", get_text("lab.ls.change"), positions, 0, show=lambda t: f"φ₁ = {phi1_text(t)}", width=240, visible=moving,
                    ends=(get_text("lab.ls.side.canonical"), get_text("lab.ls.side.orthogonal")), tip=get_text("lab.ls.change_tip")),
            Control("side", get_text("lab.ls.basis"), SIDES, 0, names=tuple(get_text(f"lab.ls.side.{side}") for side in SIDES),
                    visible=tuning, tip=get_text("lab.ls.side_tip")),
            Control("c0", "", grid(-0.6, 1.6), grid(-0.6, 1.6).index(0.0), show=shown("c₀"), width=190, visible=tuning,
                    tip=get_text("lab.ls.c0_tip")),
            Control("c1", "", slopes, slopes.index(1.0), show=shown("c₁"), width=190, visible=tuning, tip=get_text("lab.ls.c1_tip")),
            Control("q", get_text("lab.ls.quadratic"), positions, 0, show=self.share_text, width=240,
                    visible=lambda s: s["mode"] == "basis" and s["extend"], tip=get_text("lab.ls.quadratic_tip")))
        self.actions = (
            page_link(),
            Action("best_fit", get_text("lab.ls.best_fit"), get_text("lab.ls.best_fit_tip")),
            Action("best_approximation", get_text("lab.ls.best_approximation"), get_text("lab.ls.best_approximation_tip")),
            Action("coefficients", get_text("lab.ls.coefficients"), get_text("lab.ls.coefficients_tip"), toggle=True),
            Action("extend", get_text("lab.ls.extend"), get_text("lab.ls.extend_tip"), toggle=True))
        self.data = {"coefficients": False, "extend": False}
        self.height = 290
        self.grip = 0.0
        self.xs = tuple(i / (SAMPLES - 1) for i in range(SAMPLES))
        self.target = tuple(target(x) for x in self.xs)
        self.point_product = least_squares.discrete_inner_product(POINTS)
        self.product = interval_product()
        self.best_points, self.best_interval = best_lines()
        self.expansion = orthogonal_expansion()
        self.least_points = self.sum_of_squares(*self.best_points)
        self.least_interval = self.integrated_error(*self.best_interval)

    def height_for(self, width: int) -> int:
        return self.height if width >= SIDE_BY_SIDE else 470

    def share_text(self, q: float) -> str:
        return f"c₂ = {decimal(q * self.expansion[2], 4)}"

    def sum_of_squares(self, a: float, b: float) -> float:
        r = gap(combine((a, b), (one, identity)))
        return self.point_product(r, r)

    def integrated_error(self, a: float, b: float) -> float:
        r = gap(combine((a, b), (one, identity)))
        return self.product(r, r)

    # ------------------------------------------------------------------ settings
    @staticmethod
    def settled(settings: dict, moved: str = "line") -> dict:
        """The settings with the line and its coefficients in the basis agreeing: the one that moved decides."""
        t = settings["t"]
        if moved == "coefficients":
            a, b = to_line(settings["c0"], settings["c1"], t)
            return settings | {"a": a, "b": b}
        c0, c1 = to_basis(settings["a"], settings["b"], t)
        return settings | {"c0": c0, "c1": c1}

    def adjust(self, settings: dict, key: str, old) -> dict:
        if key == "side":                                           # another basis, the same line
            settings = settings | {"t": 1.0 if settings["side"] == "orthogonal" else 0.0}
        return self.settled(settings, "coefficients" if key in ("c0", "c1") else "line")

    def naming(self, key: str, s: "ApproximationState") -> str:
        return get_text(f"lab.ls.why.{s.mode}") if key == LINK else ""

    def link(self, key: str, s: "ApproximationState") -> str:
        return PAGES[s.mode] if key == LINK else ""

    def offered(self, key: str, settings: dict) -> bool:
        mode = settings["mode"]
        if key == LINK:
            return True
        if key == "best_fit":
            return mode == "points"
        if key == "best_approximation":
            return mode == "function" or (mode == "basis" and not settings["extend"])
        return mode == "basis"

    def act(self, key: str, s: "ApproximationState", settings: dict) -> dict:
        if key in ("best_fit", "best_approximation"):               # the solution of the normal system, in one move
            a, b = self.best_points if key == "best_fit" else self.best_interval
            return self.settled(settings | {"a": a, "b": b})
        on = not settings[key]
        settings = settings | {"coefficients": False, "extend": False, key: on}
        if key == "coefficients" and on:                            # the basis is fixed at the nearest extreme
            side = "orthogonal" if settings["t"] >= 0.5 else "canonical"
            settings = settings | {"side": side, "t": 1.0 if side == "orthogonal" else 0.0}
        return self.settled(settings)

    # ------------------------------------------------------------------ state
    def state(self, settings: dict) -> ApproximationState:
        mode = settings["mode"]
        experiment = ""
        if mode == "basis":
            experiment = "extend" if settings["extend"] else "coefficients" if settings["coefficients"] else "change"
        a, b, share = settings["a"], settings["b"], settings["q"]
        if experiment == "extend":                                  # its own start: the best line of the interval
            t = 1.0
            c = (self.expansion[0], self.expansion[1], share * self.expansion[2])
            basis = (one, phi1(t), phi2)
        else:
            t = settings["t"] if mode == "basis" else 0.0
            c = to_basis(a, b, t)
            basis = (one, phi1(t))
        g = combine(c, basis)
        r = gap(g)
        curve = tuple(g(x) for x in self.xs)
        least = self.least_points if mode == "points" else self.least_interval
        return ApproximationState(mode, experiment, a, b, t, tuple(c), share, curve, tuple(r(x) for x in POINTS),
                                  self.point_product(r, r), self.product(r, r), self.product(basis[0], basis[1]), least,
                                  tuple(outside(self.xs, curve, *Y_WINDOW)))

    # ------------------------------------------------------------------ figure
    def handles(self, s: ApproximationState) -> list[tuple[float, float]]:
        """The ring where phi_1 = 0 (its height is c0) and the dot at x = 1 (its height above the ring is c1)."""
        return [(s.pivot, s.c[0]), (1.0, s.c[0] + s.c[1])]

    def draw(self, figure, s: ApproximationState, hovered) -> None:
        if s.mode == "basis":
            main, parts = lab_axes(figure, panels(figure), CARD)
        else:
            (main,) = lab_axes(figure, (box(figure, top=18, bottom=34, left=52, right=14),), CARD)
            parts = None
        ys = [target(x) for x in POINTS]
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        if s.mode == "points":
            for x, y, r in zip(POINTS, ys, s.residuals, strict=True):
                main.plot([x, x], [y - r, y], color=GOLD, linewidth=2.0, zorder=3, solid_capstyle="butt")
            main.plot([], [], color=GOLD, linewidth=2.0, label=get_text("lab.ls.legend.residual"))
            main.plot(self.xs, self.target, color=SLATE, linewidth=1.4, alpha=0.5, zorder=1,        # where the points come from:
                      label=get_text("lab.ls.legend.source"))                                        # quiet, the data lead
            main.scatter(POINTS, ys, s=58, color=WHITE, edgecolors=CARD, linewidths=1.0, zorder=7,
                         label=get_text("lab.ls.legend.data"))
        else:
            main.plot(self.xs, self.target, color=SLATE, linewidth=3.4, zorder=2, label=get_text("lab.ls.legend.target"))
            main.scatter(POINTS, ys, s=24, facecolors=CARD, edgecolors=GREY, linewidths=1.0, zorder=4)
        if s.mode == "function":
            main.fill_between(self.xs, self.target, s.curve, color=GOLD, alpha=0.16, linewidth=0, zorder=1,
                              label=get_text("lab.ls.legend.difference"))
        name = "lab.ls.legend.curve" if s.experiment == "extend" else "lab.ls.legend.line"
        main.plot(self.xs, s.curve, color=BLUE, linewidth=2.5, zorder=5, label=get_text(name))
        if s.experiment != "extend":
            (px, py), (tx, ty) = self.handles(s)
            if s.mode == "basis":                                   # the coefficients on the line: a level and a rise
                main.plot([px, 1.0], [py, py], color=BASIS_COLORS[0], linewidth=1.3, linestyle=(0, (5, 3)), zorder=4)
                main.plot([1.0, 1.0], [py, ty], color=BASIS_COLORS[1], linewidth=2.2, zorder=4, solid_capstyle="butt")
                main.text(px, py - 0.07, f"c₀ = {decimal(s.c[0])}", color=BASIS_COLORS[0], fontsize=10, ha="center", va="top",
                          zorder=9, bbox=HOVER_BOX)
                main.text(1.012, (py + ty) / 2, "c₁", color=BASIS_COLORS[1], fontsize=11.5, ha="left", va="center", zorder=9,
                          clip_on=False)
            ring = BASIS_COLORS[0] if s.mode == "basis" else BLUE
            main.scatter([px], [py], s=110, facecolors=CARD, edgecolors=ring, linewidths=2.2, zorder=8, clip_on=False)
            if s.movable:
                main.scatter([tx], [ty], s=84, color=BLUE, edgecolors=CARD, linewidths=1.2, zorder=8, clip_on=False)
                for handle, (x, y) in (("height", (px, py)), ("tilt", (tx, ty))):
                    if hovered == handle:
                        main.scatter([x], [y], s=260, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9, clip_on=False)
        if isinstance(hovered, tuple) and hovered[0] == "point":
            i = hovered[1]
            x, y, r = POINTS[i], ys[i], s.residuals[i]
            main.scatter([x], [y], s=200, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9)
            main.text(x + 0.02, y - r / 2, get_text("lab.ls.hover.residual", i=SUBSCRIPTS[i + 1], r=drawn(r), square=drawn(r * r)),
                      color=WHITE, fontsize=9.5, ha="left", va="center", zorder=10, bbox=HOVER_BOX)
        elif isinstance(hovered, tuple) and hovered[0] == "gap":
            x = hovered[1]
            y, gx = target(x), s.curve[round(x * (SAMPLES - 1))]
            main.plot([x, x], [gx, y], color=GOLD, linewidth=2.0, zorder=6)
            main.text(x + 0.02, (y + gx) / 2, get_text("lab.ls.hover.gap", x=f"{x:.2f}", gap=drawn(y - gx)), color=WHITE, fontsize=9.5,
                      ha="left", va="center", zorder=10, bbox=HOVER_BOX)
        if s.experiment == "extend":                                # another start than the line explored: said on the plot
            main.text(0.985, 0.045, get_text("lab.ls.start.extend"), transform=main.transAxes, color=GREY, fontsize=9.5, ha="right",
                      va="bottom", linespacing=1.4, zorder=9)
        main.set_xlim(*X_WINDOW)
        main.set_ylim(*Y_WINDOW)
        mark_clipping(main, s.marks, *Y_WINDOW, BLUE)
        legend(main, "upper left")
        if parts is not None:
            self.draw_basis(parts, s)

    def draw_basis(self, ax, s: ApproximationState) -> None:
        basis = (one, phi1(s.t), phi2)[:len(s.c)]
        names = basis_names(len(s.c))
        if s.experiment == "change":                                # the functions themselves
            curves = [tuple(phi(x) for x in self.xs) for phi in basis]
            labels = [f"{names[0]} = 1", f"{names[1]} = {phi1_text(s.t)}"]
            draw_parts(ax, self.xs, curves, labels, (-1.15, 1.25), get_text("lab.ls.parts.basis"))
            ax.scatter([s.pivot], [0.0], s=70, facecolors=CARD, edgecolors=BASIS_COLORS[0], linewidths=1.8, zorder=6)
            return
        curves = [tuple(c * phi(x) for x in self.xs) for c, phi in zip(s.c, basis, strict=True)]
        labels = [f"c{SUBSCRIPTS[k]} {name}" for k, name in enumerate(names)]
        draw_parts(ax, self.xs, curves, labels, (-0.75, 0.75), get_text("lab.ls.parts.contributions"))

    # ------------------------------------------------------------------ mouse and keys
    def hit(self, figure, s: ApproximationState, event):
        if not figure.axes or event is None or event.inaxes is not figure.axes[0]:
            return None
        ax = figure.axes[0]
        if s.movable:
            handle = nearest(ax, self.handles(s), event, radius=15)
            if handle is not None:
                return ("height", "tilt")[handle]
        if s.mode == "points":
            i = nearest(ax, [(x, target(x)) for x in POINTS], event, radius=16)
            return None if i is None else ("point", i)
        if s.mode == "function" and event.xdata is not None and 0.0 <= event.xdata <= 1.0:
            return ("gap", round(event.xdata, 2))
        return None

    def grabbable(self, hovered) -> bool:
        return hovered in ("height", "tilt")

    def grab(self, figure, s: ApproximationState, event):
        handle = self.hit(figure, s, event)
        if handle not in ("height", "tilt"):
            return None
        (_px, py), (_tx, ty) = self.handles(s)
        self.grip = (py if handle == "height" else ty) - event.ydata   # the handle keeps its distance from the pointer
        return handle

    def moved(self, s: ApproximationState, settings: dict, c0: float, c1: float) -> dict:
        """The settings with the line c0 + c1 phi_1 of the basis shown, each coefficient kept in its slider's range."""
        low, high = (-0.6, 0.6) if s.mode != "basis" else (-0.6, 1.6)
        c0, c1 = min(max(round(c0, 2), low), high), min(max(round(c1, 2), 0.0), 2.0)
        if s.mode == "basis":
            return self.settled(settings | {"c0": c0, "c1": c1}, "coefficients")
        return self.settled(settings | {"a": c0, "b": c1})

    def drag(self, figure, s: ApproximationState, handle, event, settings: dict) -> dict | None:
        if not figure.axes or event.inaxes is not figure.axes[0] or event.ydata is None:
            return None
        level = event.ydata + self.grip
        if handle == "height":
            return self.moved(s, settings, level, s.c[1])
        return self.moved(s, settings, s.c[0], level - s.c[0])

    def press(self, key: str, s: ApproximationState, settings: dict) -> dict | None:
        step = 1 if key in ("up", "right") else -1
        if s.movable:                                               # up and down: the height; left and right: the slope
            if key in ("up", "down"):
                return self.moved(s, settings, s.c[0] + 0.01 * step, s.c[1])
            return self.moved(s, settings, s.c[0], s.c[1] + 0.01 * step)
        if key in ("up", "down"):
            return None
        name = "q" if s.experiment == "extend" else "t"
        return self.settled(settings | {name: min(max(round(settings[name] + 0.05 * step, 2), 0.0), 1.0)})

    # ------------------------------------------------------------------ what to read
    def metrics(self, s: ApproximationState) -> list[Metric]:
        least = get_text("lab.ls.metric.least") if s.optimal else ""
        if s.mode == "points":
            return [Metric(get_text("lab.ls.metric.line"), line_text(s.a, s.b), tip=get_text("lab.ls.metric.line_tip")),
                    Metric(get_text("lab.ls.metric.S"), squared(s.S), "accent", get_text("lab.ls.metric.S_tip"), detail=least,
                           detail_kind="ok")]
        if s.mode == "function":
            return [Metric(get_text("lab.ls.metric.approximation"), line_text(s.a, s.b), tip=get_text("lab.ls.metric.line_tip")),
                    Metric(get_text("lab.ls.metric.E"), squared(s.E), "accent", get_text("lab.ls.metric.E_tip"), detail=least,
                           detail_kind="ok")]
        names = basis_names(len(s.c))
        result = [Metric(get_text("lab.ls.metric.written"), combination(s.c, names), tip=get_text("lab.ls.metric.written_tip"))]
        if s.experiment != "extend":                                # the three functions of extend are in its caption
            result.insert(0, Metric(get_text("lab.ls.metric.basis"), "{1, " + phi1_text(s.t) + "}",
                                    tip=get_text("lab.ls.metric.basis_tip")))
        if s.experiment == "change":
            exact_zero = abs(s.cross) < AT_MINIMUM
            result.append(Metric("⟨φ₀, φ₁⟩", squared(s.cross), "ok" if exact_zero else "plain", get_text("lab.ls.metric.cross_tip"),
                                 detail=get_text("lab.ls.metric.orthogonal") if exact_zero else "", detail_kind="ok"))
        rounding = s.E < ROUNDING
        detail = get_text("lab.ls.metric.rounding") if rounding else least
        result.append(Metric(get_text("lab.ls.metric.E"), squared(s.E), "accent", get_text("lab.ls.metric.E_tip"), detail=detail,
                             detail_kind="ok"))
        return result

    def note(self, s: ApproximationState) -> str:
        if s.mode == "basis":
            if s.experiment == "coefficients":
                return get_text(f"lab.ls.note.coefficients.{'orthogonal' if s.t == 1 else 'canonical'}")
            if s.experiment == "extend":
                return get_text("lab.ls.note.extend")
            return get_text("lab.ls.note.change_orthogonal" if s.t == 1 else "lab.ls.note.change")
        return get_text(f"lab.ls.note.{s.mode}_best" if s.optimal else f"lab.ls.note.{s.mode}")

    def caption(self, s: ApproximationState) -> str:
        return get_text(f"lab.ls.caption.{s.experiment or s.mode}")

    def alert(self, s: ApproximationState) -> str:
        return get_text("lab.scale.outside_plain") if s.marks else ""
