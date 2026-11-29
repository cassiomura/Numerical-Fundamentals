# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4 (the app's chapter 3), Least squares and orthogonal bases: the Overview's laboratory, without Qt
(explorers/lab.py). The laboratories of its pages are in least_squares_pages.py.

ApproximationLab keeps a movable line g(x) = a + b x against f(x) = x^2 on [0, 1] in the
points and function modes. In points mode, five symbolic residual squares use the vertical residual's display
scale for both sides, so their display areas are proportional to r_i^2. Their horizontal widths encode residuals,
not intervals in x. The curve and the residual endpoints remain in the original coordinates. Function mode shows
the difference between curves without residual squares; the squared-error integral is computed separately.

The basis mode computes the best approximation with one, two or three functions, in a monomial or an orthogonal
basis. The same space has the same best curve and error to rounding. Orthogonal enlargement preserves earlier
coefficients. The movable line is kept independently while this automatic experiment is explored.

Every coefficient and measure is computed by the cores: discrete and continuous inner products, normal equations
solved by Cholesky, or independent orthogonal coefficients. Shared space helpers serve the internal EnlargeLab
without importing that module here. No solution curve is animated.
"""
from dataclasses import dataclass
from functools import cache

from numerical_fundamentals import least_squares
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn
from numerical_fundamentals.explorers.lab import (LEGEND_INK, LEGEND_SIZE, LINK, PHONE, Action, Lab, Metric, box, lab_axes, legend,
                                                  mark_clipping, outside, page_link, phone, size)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, PURPLE, SLATE, TEAL, WHITE, YELLOW

INTERVAL = (0.0, 1.0)
POINTS = (0.1, 0.3, 0.5, 0.7, 0.9)
SAMPLES = 201
X_WINDOW = (-0.045, 1.045)
Y_WINDOW = (-0.55, 1.45)
SIDE_BY_SIDE = 700                          # pixels: a figure at least this wide puts its second panel at the right
PHONE_HEIGHT = 560                          # pixels: a phone's figure (lab.phone): the legends above their plots
PHONE_TOP = {"points": 104, "function": 82, "basis": 60}   # pixels: a phone's room for the legend's rows above the plot
ROUNDING = 1e-24                            # a squared error below this is rounding: its exact value is 0
AT_MINIMUM = 1e-12                          # a criterion this close to its minimum is the minimum, to rounding
MODES = ("points", "function", "basis")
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

KINDS = ("monomial", "orthogonal")
KIND_BASIS = {"monomial": (one, identity, target), "orthogonal": (one, phi1(1.0), phi2)}
KIND_NAMES = {"monomial": ("1", "x", "x²"), "orthogonal": ("1", "2x − 1", "6x² − 6x + 1")}

@cache
def best_space(kind: str, count: int) -> tuple[float, ...]:
    """Best coefficients in the selected space, using the same inner product and existing core solvers."""
    basis = list(KIND_BASIS[kind][:count])
    if kind == "orthogonal":
        return tuple(least_squares.orthogonal_coefficients(basis, target, interval_product()))
    return tuple(float(v) for v in least_squares.normal_equations(basis, target, interval_product()))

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

def panels(figure, share: float = 0.66, top: float = 18, bottom: float = 34, left: float = 52, right: float = 14,
           gap: float = 52):
    """The boxes of a main plot and a smaller second panel: side by side in a wide figure, stacked in a narrow one
    (`gap` pixels between them)."""
    width = size(figure)[0]
    if width < SIDE_BY_SIDE:
        return (box(figure, top, bottom, left, right, gap=gap, share=0.6),
                box(figure, top, bottom, left, right, gap=gap, share=0.6, lower=True))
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
    if phone(ax.figure):                                        # a phone: the names in a row above the plot, off the curves
        ax.set_title(title, color=GREY, fontsize=9.5, loc="left", pad=26)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=len(curves), frameon=False, fontsize=LEGEND_SIZE,
                  labelcolor=LEGEND_INK, handlelength=1.6, handletextpad=0.5, borderaxespad=0.1, borderpad=0.1,
                  columnspacing=1.0)
        return
    ax.set_title(title, color=GREY, fontsize=9.5, loc="left", pad=6)
    legend(ax, "lower right")


# ------------------------------------------------------------------------------
# The Overview: a movable line and automatically computed approximation spaces
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class ApproximationState:
    mode: str
    a: float                              # the saved movable line, even while the automatic basis mode is explored
    b: float
    kind: str                             # monomial or orthogonal, for the automatic basis experiment
    count: int                            # 1, 2 or 3 functions in that experiment
    c: tuple[float, ...]
    curve: tuple[float, ...]
    residuals: tuple[float, ...]
    S: float
    E: float
    least: float
    marks: tuple[tuple[float, float], ...]

    @property
    def criterion(self) -> float:
        return self.S if self.mode == "points" else self.E

    @property
    def optimal(self) -> bool:
        return self.mode == "basis" or abs(self.criterion - self.least) <= AT_MINIMUM

    @property
    def movable(self) -> bool:
        return self.mode != "basis"

def grid(low: float, high: float, step: float = 0.01) -> tuple[float, ...]:
    return tuple(round(low + step * i, 2) for i in range(round((high - low) / step) + 1))

PAGES = {"points": "discrete", "function": "continuous", "basis": "orthogonal_basis"}

class ApproximationLab(Lab):
    """A movable line fitted to points or a function, and automatic projection in three approximation spaces."""

    def __init__(self):
        heights, slopes = grid(-0.6, 0.6), grid(0.0, 2.0)
        self.controls = (
            Control("mode", "", MODES, 0, names=tuple(get_text(f"lab.ls.mode.{mode}") for mode in MODES), alone=True),
            Control("a", get_text("lab.ls.height"), heights, heights.index(0.0), show=lambda a: f"a = {decimal(a)}", width=200,
                    visible=lambda s: s["mode"] != "basis", tip=get_text("lab.ls.height_tip")),
            Control("b", get_text("lab.ls.slope"), slopes, slopes.index(1.0), show=lambda b: f"b = {decimal(b)}", width=200,
                    visible=lambda s: s["mode"] != "basis", tip=get_text("lab.ls.slope_tip")),
            Control("kind", get_text("lab.ls.basis"), KINDS, 0,
                    names=tuple(get_text(f"lab.ls.kind.{kind}") for kind in KINDS),
                    visible=lambda s: s["mode"] == "basis", tip=get_text("lab.enlarge.kind_tip")),
            Control("count", get_text("lab.enlarge.count"), (1, 2, 3), 1, names=("1", "2", "3"),
                    visible=lambda s: s["mode"] == "basis", tip=get_text("lab.enlarge.count_tip")))
        self.actions = (page_link(),
                        Action("best_fit", get_text("lab.ls.best_fit"), get_text("lab.ls.best_fit_tip")),
                        Action("best_approximation", get_text("lab.ls.best_approximation"), get_text("lab.ls.best_approximation_tip")))
        self.height = 290
        self.grip = 0.0
        self.xs = tuple(i / (SAMPLES - 1) for i in range(SAMPLES))
        self.target = tuple(target(x) for x in self.xs)
        self.point_product = least_squares.discrete_inner_product(POINTS)
        self.product = interval_product()
        self.best_points, self.best_interval = best_lines()
        self.least_points = self.sum_of_squares(*self.best_points)
        self.least_interval = self.integrated_error(*self.best_interval)

    def height_for(self, width: int) -> int:
        if width < PHONE:
            return PHONE_HEIGHT
        return self.height if width >= SIDE_BY_SIDE else 470

    def sum_of_squares(self, a: float, b: float) -> float:
        r = gap(combine((a, b), (one, identity)))
        return self.point_product(r, r)

    def integrated_error(self, a: float, b: float) -> float:
        r = gap(combine((a, b), (one, identity)))
        return self.product(r, r)

    def naming(self, key: str, s: ApproximationState) -> str:
        return get_text(f"lab.ls.why.{s.mode}") if key == LINK else ""

    def link(self, key: str, s: ApproximationState) -> str:
        return PAGES[s.mode] if key == LINK else ""

    def offered(self, key: str, settings: dict) -> bool:
        return key == LINK or (key == "best_fit" and settings["mode"] == "points") or (
            key == "best_approximation" and settings["mode"] == "function")

    def act(self, key: str, s: ApproximationState, settings: dict) -> dict:
        if key in ("best_fit", "best_approximation"):
            a, b = self.best_points if key == "best_fit" else self.best_interval
            return settings | {"a": a, "b": b}
        return settings

    def state(self, settings: dict) -> ApproximationState:
        mode, a, b = settings["mode"], settings["a"], settings["b"]
        kind, count = settings["kind"], settings["count"]
        if mode == "basis":
            c, basis = best_space(kind, count), KIND_BASIS[kind][:count]
        else:
            c, basis = (a, b), (one, identity)
        g = combine(c, basis)
        r = gap(g)
        curve = tuple(g(x) for x in self.xs)
        E = self.product(r, r)
        least = self.least_points if mode == "points" else E if mode == "basis" else self.least_interval
        return ApproximationState(mode, a, b, kind, count, tuple(c), curve, tuple(r(x) for x in POINTS),
                                  self.point_product(r, r), E, least, tuple(outside(self.xs, curve, *Y_WINDOW)))

    def handles(self, s: ApproximationState) -> list[tuple[float, float]]:
        return [(0.0, s.a), (1.0, s.a + s.b)]

    def draw(self, figure, s: ApproximationState, hovered) -> None:
        from matplotlib.patches import Rectangle
        small = phone(figure)                                       # the legend above the plot, from the figure's left edge
        top = PHONE_TOP[s.mode] if small else 34
        if s.mode == "basis":
            main, parts = lab_axes(figure, panels(figure, top=top, gap=84 if small else 52), CARD)
        else:
            (main,) = lab_axes(figure, (box(figure, top=top),), CARD)
            parts = None
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        ys = [target(x) for x in POINTS]
        if s.mode == "points":
            main.scatter(POINTS, ys, s=58, color=WHITE, edgecolors=CARD, linewidths=1.0, zorder=7,
                         label=get_text("lab.ls.legend.data"))
        else:
            main.plot(self.xs, self.target, color=SLATE, linewidth=3.4, zorder=2, label=get_text("lab.ls.legend.target"))
            main.scatter(POINTS, ys, s=24, facecolors=CARD, edgecolors=GREY, linewidths=1.0, zorder=4)
        main.set_xlim(*X_WINDOW)
        main.set_ylim(*Y_WINDOW)
        if s.mode == "points":
            main.plot(self.xs, self.target, color=SLATE, linewidth=1.4, alpha=0.5, zorder=1,
                      label=get_text("lab.ls.legend.source"))
            origin = main.transData.transform((0.0, 0.0))
            unit = main.transData.transform((1.0, 1.0))
            ratio = (unit[1] - origin[1]) / (unit[0] - origin[0])
            for x, y, residual in zip(POINTS, ys, s.residuals, strict=True):
                side = abs(residual)
                width = side * ratio
                left = x if x <= 0.5 else x - width
                main.add_patch(Rectangle((left, min(y, y - residual)), width, side, facecolor=YELLOW,
                                         edgecolor=YELLOW, linewidth=0.7, alpha=0.16, zorder=1))
                main.plot([x, x], [y - residual, y], color=GOLD, linewidth=2.0, zorder=3, solid_capstyle="butt")
                if left < X_WINDOW[0] or left + width > X_WINDOW[1]:
                    edge = X_WINDOW[0] if left < X_WINDOW[0] else X_WINDOW[1]
                    level = min(max(y - residual / 2, Y_WINDOW[0]), Y_WINDOW[1])
                    main.scatter([edge], [level], marker="<" if edge == X_WINDOW[0] else ">", s=48, color=YELLOW,
                                 zorder=9, clip_on=False)
            main.plot([], [], color=GOLD, linewidth=2.0, label=get_text("lab.ls.legend.residual"))
        if s.mode == "function":
            main.fill_between(self.xs, self.target, s.curve, color=GOLD, alpha=0.16, linewidth=0, zorder=1,
                              label=get_text("lab.ls.legend.difference"))
        label = get_text("lab.enlarge.legend.best", n=s.count) if s.mode == "basis" else get_text("lab.ls.legend.line")
        main.plot(self.xs, s.curve, color=BLUE, linewidth=2.5, zorder=5, label=label)
        if s.movable:
            (px, py), (tx, ty) = self.handles(s)
            main.scatter([px], [py], s=110, facecolors=CARD, edgecolors=BLUE, linewidths=2.2, zorder=8, clip_on=False)
            main.scatter([tx], [ty], s=84, color=BLUE, edgecolors=CARD, linewidths=1.2, zorder=8, clip_on=False)
            for handle, (x, y) in (("height", (px, py)), ("tilt", (tx, ty))):
                if hovered == handle:
                    main.scatter([x], [y], s=260, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9, clip_on=False)
        if s.mode == "points" and isinstance(hovered, tuple) and hovered[0] == "point":
            i = hovered[1]
            x, y, residual = POINTS[i], ys[i], s.residuals[i]
            main.scatter([x], [y], s=200, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9)
            main.text(x + 0.02, y - residual / 2,
                      get_text("lab.ls.hover.residual", i=SUBSCRIPTS[i + 1], r=drawn(residual), square=drawn(residual * residual)),
                      color=WHITE, fontsize=9.5, ha="left", va="center", zorder=10, bbox=HOVER_BOX)
        elif s.mode == "function" and isinstance(hovered, tuple) and hovered[0] == "gap":
            x = hovered[1]
            y, gx = target(x), s.a + s.b * x
            main.plot([x, x], [gx, y], color=GOLD, linewidth=2.0, zorder=6)
            main.text(x + 0.02, (y + gx) / 2, get_text("lab.ls.hover.gap", x=f"{x:.2f}", gap=drawn(y - gx)), color=WHITE,
                      fontsize=9.5, ha="left", va="center", zorder=10, bbox=HOVER_BOX)
        mark_clipping(main, s.marks, *Y_WINDOW, BLUE)
        if small:
            width, height = size(figure)
            main.legend(loc="upper left", bbox_to_anchor=(4 / width, 1 - 2 / height), bbox_transform=figure.transFigure,
                        frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK, handlelength=1.6, borderaxespad=0.2,
                        labelspacing=0.35)
        else:
            legend(main, "upper left")
        if parts is not None:
            basis = KIND_BASIS[s.kind][:s.count]
            curves = [tuple(c * phi(x) for x in self.xs) for c, phi in zip(s.c, basis, strict=True)]
            labels = [f"c{SUBSCRIPTS[k]} {name}" for k, name in enumerate(basis_names(s.count))]
            draw_parts(parts, self.xs, curves, labels, (-0.6, 1.1), get_text("lab.ls.parts.contributions"))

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
        self.grip = (s.a if handle == "height" else s.a + s.b) - event.ydata
        return handle

    def moved(self, settings: dict, a: float, b: float) -> dict:
        return settings | {"a": min(max(round(a, 2), -0.6), 0.6), "b": min(max(round(b, 2), 0.0), 2.0)}

    def drag(self, figure, s: ApproximationState, handle, event, settings: dict) -> dict | None:
        if not s.movable or not figure.axes or event.inaxes is not figure.axes[0] or event.ydata is None:
            return None
        level = event.ydata + self.grip
        return self.moved(settings, level, s.b) if handle == "height" else self.moved(settings, s.a, level - s.a)

    def press(self, key: str, s: ApproximationState, settings: dict) -> dict | None:
        if key not in ("left", "right", "up", "down"):
            return None
        step = 1 if key in ("up", "right") else -1
        if s.movable:
            return (self.moved(settings, s.a + 0.01 * step, s.b) if key in ("up", "down")
                    else self.moved(settings, s.a, s.b + 0.01 * step))
        if key in ("left", "right"):
            return settings | {"count": min(max(s.count + step, 1), 3)}
        return settings | {"kind": "orthogonal" if key == "up" else "monomial"}

    def metrics(self, s: ApproximationState) -> list[Metric]:
        least = get_text("lab.ls.metric.least_space" if s.mode == "basis" else "lab.ls.metric.least") if s.optimal else ""
        if s.mode == "points":
            return [Metric(get_text("lab.ls.metric.line"), line_text(s.a, s.b), tip=get_text("lab.ls.metric.line_tip")),
                    Metric(get_text("lab.ls.metric.S"), squared(s.S), "accent", get_text("lab.ls.metric.S_tip"), detail=least,
                           detail_kind="ok")]
        if s.mode == "function":
            return [Metric(get_text("lab.ls.metric.approximation"), line_text(s.a, s.b), tip=get_text("lab.ls.metric.line_tip")),
                    Metric(get_text("lab.ls.metric.E"), squared(s.E), "accent", get_text("lab.ls.metric.E_tip"), detail=least,
                           detail_kind="ok")]
        detail = get_text("lab.ls.metric.rounding") if s.E < ROUNDING else least
        return [Metric(get_text("lab.ls.metric.basis"), "{" + ", ".join(KIND_NAMES[s.kind][:s.count]) + "}"),
                Metric(get_text("lab.ls.metric.written"), combination(s.c, basis_names(s.count))),
                Metric(get_text("lab.ls.metric.E"), squared(s.E), "accent", get_text("lab.ls.metric.E_tip"), detail=detail,
                       detail_kind="ok")]

    def note(self, s: ApproximationState) -> str:
        if s.mode == "basis":
            return get_text(f"lab.enlarge.note.{s.kind}")
        return get_text(f"lab.ls.note.{s.mode}_best" if s.optimal else f"lab.ls.note.{s.mode}")

    def caption(self, s: ApproximationState) -> str:
        return get_text("lab.ls.caption.best_basis" if s.mode == "basis" else f"lab.ls.caption.{s.mode}")

    def alert(self, s: ApproximationState) -> str:
        return get_text("lab.scale.outside_plain") if s.marks else ""
