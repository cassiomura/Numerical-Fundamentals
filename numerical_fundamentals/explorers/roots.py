# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2 explored. The reader chooses the start and how many steps to show;
the mouse reads one step (how x_(k+1) was made from x_k). The small figure
counts the correct digits at each step: they grow by a constant amount with
the fixed point (linear convergence), they double with Newton (quadratic), they
grow by about 1.6 times with the secant.

Newton for systems: each curve F_i = 0 is replaced by its tangent line at x^(k)
(dashed), and the next iterate is where the two lines cross. A click on the
plane starts from there.
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import roots
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, number,
                                                   padded, sci, signed, style_axes, term, vector)
from numerical_fundamentals.palette import BACKGROUND, BLUE, GOLD, GREY, PURPLE, TEAL, WHITE, YELLOW
from numerical_fundamentals.records import Guarded, attempt, usable_prefix
from numerical_fundamentals.records.roots import contraction_constant, system_functions

START_SAMPLES = 81
MAX_STEPS = {"fixed_point": 30, "newton": 10, "secant": 12, "newton_system": 8}
DIGITS_CAP = 16                    # correct digits beyond double precision are not shown

def starts(low: float, high: float, book: float) -> tuple[tuple[float, ...], int]:
    """The values of a start slider over [low, high], with the book's start among them."""
    values = sorted({round(float(v), 4) for v in np.linspace(low, high, START_SAMPLES)} | {float(book)})
    return tuple(values), values.index(float(book))

def correct_digits(error: float) -> float:
    if error == 0:
        return DIGITS_CAP
    if not math.isfinite(error):
        return 0.0
    return float(min(max(-math.log10(abs(error)), 0.0), DIGITS_CAP))

def draw_digits(figure, errors: list[float], chosen: int | None) -> None:
    """Correct digits of x_k against k: bars in teal, the step under the mouse in yellow."""
    figure.clear()
    figure.set_facecolor(BACKGROUND)
    ax = figure.add_axes((0.09, 0.2, 0.88, 0.74))
    style_axes(ax)
    digits = [correct_digits(e) for e in errors]
    colours = [YELLOW if chosen is not None and k == chosen + 1 else TEAL for k in range(len(digits))]
    ax.bar(range(len(digits)), digits, color=colours, alpha=0.8, width=0.7)
    ax.set_xlim(-0.6, max(len(digits), 4) - 0.4)
    ax.set_ylim(0, DIGITS_CAP + 1)
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_xlabel("k", color=GREY, fontsize=9, labelpad=1)
    ax.set_xticks(range(0, len(digits), max(1, len(digits) // 10)))

def digit_list(errors: list[float]) -> str:
    return ", ".join(f"{correct_digits(e):.1f}" for e in errors[1:])

def plot_range(points: list[float], base: tuple[float, float], stretch: float = 6.0) -> tuple[float, float]:
    """The x range: the base interval and the points, but never more than `stretch` times wider than the base."""
    low, high = base
    span = high - low
    inside = [p for p in points if math.isfinite(p) and low - stretch * span <= p <= high + stretch * span]
    return padded(min([low] + inside), max([high] + inside), 0.06)

# ------------------------------------------------------------------------------
# Fixed point
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class IterationState:
    iterates: tuple                    # x_0, ..., x_k (vectors for a system)
    errors: tuple[float, ...]          # |x_k - x-bar|, infinity norm for a system
    failure: str = ""                  # why the iterates end before the steps chosen

    @property
    def last(self):
        return self.iterates[-1]

class FixedPointExploration(Exploration):
    """The cobweb of x_(k+1) = phi(x_k): the start and the number of steps on sliders."""

    def __init__(self, case: Case):
        p = case.problem
        self.phi, self.dphi, self.exact = p.phi, p.dphi, p.exact
        self.k = contraction_constant(p)
        low, high = p.interval if p.interval else (p.x0 - 2, p.x0 + 2)
        values, book = starts(low, high, p.x0)
        self.base = (low, high)
        full = self.iterate(p.x0, MAX_STEPS["fixed_point"], case.parameters.get("precision", 1e-6))
        book_steps = max(1, min(len(full.iterates) - 1, MAX_STEPS["fixed_point"]))  # where the core stops
        steps = tuple(range(0, MAX_STEPS["fixed_point"] + 1))
        super().__init__(
            formula=f"$x_{{k+1}} = \\varphi(x_k),\\quad \\varphi(x) = {p.phi.latex()}$",
            controls=(Control("x0", "Start", values, book, lambda x: f"x₀ = {x:g}"),
                      Control("steps", "Steps", steps, book_steps, lambda k: f"k = {k}")),
            hint="Move the mouse over a corner of the staircase",
            hint_detail="Each step goes up to φ (blue) and across to the line y = x: the next iterate. "
                        "Drag the Start slider to begin elsewhere.",
            detail="always",
            detail_caption="Correct digits of x<sub>k</sub> at each step: a constant gain per step is linear "
                           "convergence.")

    def iterate(self, x0: float, steps: int, precision: float = -math.inf) -> IterationState:
        phi = Guarded(self.phi.value_at)
        iterates, _ = usable_prefix(roots.fixed_point(phi, x0, self.k if self.k and self.k < 1 else 0.5, precision,
                                                      steps))
        failure = "" if len(iterates) == steps + 1 or precision != -math.inf else "the iterates leave the domain of φ"
        errors = tuple(abs(x - self.exact) for x in iterates) if self.exact is not None else ()
        return IterationState(tuple(iterates), errors, failure)

    def state(self, settings: dict) -> IterationState:
        return self.iterate(settings["x0"], settings["steps"])

    def draw(self, figure, s: IterationState, chosen: int | None) -> None:
        ax = new_axes(figure)
        low, high = plot_range(list(s.iterates), self.base)
        x = np.linspace(low, high, 400)
        y = []
        for t in x:
            try:
                y.append(self.phi.value_at(t))
            except (ValueError, ZeroDivisionError, OverflowError):
                y.append(math.nan)
        ax.plot(x, x, color=GREY, linewidth=1.2, zorder=2)
        ax.plot(x, y, color=BLUE, linewidth=2.6, zorder=3)
        xs = s.iterates
        for k in range(len(xs) - 1):
            colour, width = (YELLOW, 2.4) if k == chosen else (GOLD, 1.3)
            ax.plot([xs[k], xs[k], xs[k + 1]], [xs[k], xs[k + 1], xs[k + 1]], color=colour, linewidth=width, zorder=4,
                    alpha=1.0 if k == chosen else 0.85)
        corners = [(xs[k], xs[k + 1]) for k in range(len(xs) - 1)]
        if corners:
            ax.scatter(*zip(*corners), s=16, color=WHITE, zorder=5, linewidths=0)
        ax.scatter([xs[0]], [xs[0]], s=40, color=WHITE, zorder=5, linewidths=0)
        ax.annotate("x₀", (xs[0], xs[0]), textcoords="offset points", xytext=(6, -12), color=WHITE, fontsize=10)
        if self.exact is not None:
            ax.scatter([self.exact], [self.exact], s=60, color=TEAL, zorder=6, linewidths=0)
        finite_y = [v for v in y if math.isfinite(v)]
        ys = finite_y + [low, high]
        ax.set_xlim(low, high)
        ax.set_ylim(*padded(max(min(ys), low - (high - low)), min(max(ys), high + (high - low)), 0.04))

    def hit(self, figure, s: IterationState, event):
        xs = s.iterates
        return nearest(figure.axes[0], [(xs[k], xs[k + 1]) for k in range(len(xs) - 1)], event)

    def readouts(self, s: IterationState) -> list[Readout]:
        k = len(s.iterates) - 1
        items = []
        if self.exact is not None:
            items.append(Readout("The root x̄", number(self.exact), "exact"))
        items.append(Readout(f"x<sub>{k}</sub> after {k} step{'s' if k != 1 else ''}", number(s.last), "rule"))
        if s.errors:
            items.append(Readout("Error", f"x<sub>{k}</sub> − x̄ = {signed(s.last - self.exact)}", "error"))
        return items

    def note(self, s: IterationState) -> str:
        if s.failure:
            return f"From this start {s.failure}."
        if self.dphi is None or self.exact is None:
            return ""
        slope = self.dphi.value_at(self.exact)
        text = (f"Near x̄ each step multiplies the error by about φ′(x̄) = {slope:.4g}: linear convergence, "
                f"one more correct digit every {1 / -math.log10(abs(slope)):.1f} steps." if 0 < abs(slope) < 1 else
                f"φ′(x̄) = {slope:.4g}: |φ′| ≥ 1 pushes the iterates away from x̄.")
        if self.k is not None:
            text += f" On the interval k = max |φ′| = {self.k:.4g}" + (" < 1: a contraction." if self.k < 1 else ".")
        return text

    def chosen(self, s: IterationState, k: int) -> Chosen:
        x, x_new = s.iterates[k], s.iterates[k + 1]
        detail = f"φ(x<sub>{k}</sub>) = φ({x:.10g})"
        if s.errors and s.errors[k] != 0:
            detail += (f"<br>error {sci(x_new - self.exact)}, "
                       f"e<sub>{k + 1}</sub>/e<sub>{k}</sub> = {(x_new - self.exact) / (x - self.exact):.4f}")
        if self.k is not None and self.k < 1:
            detail += (f"<br>bound k/(1 − k) |x<sub>{k + 1}</sub> − x<sub>{k}</sub>| = "
                       f"{sci(self.k / (1 - self.k) * abs(x_new - x))}")
        return Chosen(f"Step {k + 1}: x<sub>{k + 1}</sub> = φ(x<sub>{k}</sub>)", f"{x_new:.12g}", detail)

    def draw_detail(self, figure, s: IterationState, chosen: int | None) -> None:
        draw_digits(figure, list(s.errors), chosen)

# ------------------------------------------------------------------------------
# Newton's method and the secant
# ------------------------------------------------------------------------------
class NewtonExploration(Exploration):
    """The tangents (or secants) of f from a start the reader chooses; the steps on a slider."""

    def __init__(self, case: Case):
        p = case.problem
        self.method = case.method
        self.f, self.df, self.exact, self.x1 = p.f, p.df, p.exact, p.x1
        centre = p.exact if p.exact is not None else p.x0
        low, high = p.interval if p.interval else (min(p.x0, centre) - 1.5, max(p.x0, centre) + 1.5)
        self.base = (low, high)
        values, book = starts(low, high, p.x0)
        limit = MAX_STEPS[self.method]
        full = self.iterate(p.x0, limit, case.parameters.get("precision", 1e-10))
        steps = tuple(range(0 if self.method == "newton" else 1, limit + 1))
        book_steps = steps.index(max(steps[0], min(len(full.iterates) - 1, limit)))
        secant = self.method == "secant"
        super().__init__(
            formula=("$x_{k+1} = x_k - f(x_k)\\,\\frac{x_k - x_{k-1}}{f(x_k) - f(x_{k-1})}$" if secant else
                     "$x_{k+1} = x_k - \\frac{f(x_k)}{f'(x_k)}$") + f",  $f(x) = {p.f.latex()}$",
            controls=(Control("x0", "Start", values, book, lambda x: f"x₀ = {x:g}"),
                      Control("steps", "Steps", steps, book_steps, lambda k: f"k = {k}")),
            hint="Move the mouse over a point of f",
            hint_detail=("The secant through the last two points meets the axis at the next iterate." if secant else
                         "The tangent at (x<sub>k</sub>, f(x<sub>k</sub>)) meets the axis at the next iterate. "
                         "Try other starts: Newton's method is only local."),
            detail="always",
            detail_caption=("Correct digits of x<sub>k</sub>: they grow about 1.6 times per step (order 1.618)." if secant
                            else "Correct digits of x<sub>k</sub>: near the root they double at every step "
                                 "(quadratic convergence)."))

    def iterate(self, x0: float, steps: int, precision: float = -math.inf) -> IterationState:
        f = Guarded(self.f.value_at)
        if self.method == "secant":
            result, error = attempt(roots.secant, f, x0, self.x1, precision, steps - 1)
        else:
            result, error = attempt(roots.newton, f, Guarded(self.df.value_at), x0, precision, steps)
        if error is not None:                          # a zero slope: the iterates are the points f was evaluated at
            seen = []
            for (x,) in f.arguments:
                if not seen or x != seen[-1]:
                    seen.append(x)
            result = seen
        iterates, cut = usable_prefix(result)
        failure = ""
        if error is not None:
            failure = "a horizontal " + ("secant" if self.method == "secant" else "tangent") + " never meets the axis"
        elif cut:
            failure = "the iterates run away"
        errors = tuple(abs(x - self.exact) for x in iterates) if self.exact is not None else ()
        return IterationState(tuple(iterates), errors, failure)

    def state(self, settings: dict) -> IterationState:
        return self.iterate(settings["x0"], settings["steps"])

    def value(self, x: float) -> float:
        try:
            return self.f.value_at(x)
        except (ValueError, ZeroDivisionError, OverflowError):
            return math.nan

    def draw(self, figure, s: IterationState, chosen: int | None) -> None:
        ax = new_axes(figure)
        xs = list(s.iterates)
        low, high = plot_range(xs, self.base)
        x = np.linspace(low, high, 600)
        y = np.array([self.value(t) for t in x])
        ax.axhline(0, color=GREY, linewidth=0.9, zorder=1)
        ax.plot(x, y, color=BLUE, linewidth=2.6, zorder=3)
        first = 1 if self.method == "secant" else 0
        for k in range(first, len(xs) - 1):
            mine = k == chosen
            colour, width = (YELLOW, 2.4) if mine else (GOLD, 1.2)
            start = xs[k - 1] if self.method == "secant" else xs[k]
            ax.plot([start, xs[k], xs[k + 1]], [self.value(start), self.value(xs[k]), 0], color=colour,
                    linewidth=width, zorder=4)
            ax.plot([xs[k + 1]] * 2, [0, self.value(xs[k + 1])], color=GREY, linewidth=0.9, linestyle=(0, (3, 3)),
                    zorder=2)
        ax.scatter(xs, [self.value(t) for t in xs], s=22, color=WHITE, zorder=5, linewidths=0)
        ax.scatter(xs, [0] * len(xs), s=10, color=GOLD, zorder=5, linewidths=0)
        ax.annotate("x₀", (xs[0], self.value(xs[0])), textcoords="offset points", xytext=(6, 6), color=WHITE,
                    fontsize=10)
        if self.exact is not None:
            ax.scatter([self.exact], [0], s=60, color=TEAL, zorder=6, linewidths=0)
        finite = y[np.isfinite(y)]
        if finite.size:
            ax.set_ylim(*padded(min(float(finite.min()), 0.0), max(float(finite.max()), 0.0), 0.05))
        ax.set_xlim(low, high)

    def hit(self, figure, s: IterationState, event):
        xs = s.iterates
        first = 1 if self.method == "secant" else 0
        index = nearest(figure.axes[0], [(xs[k], self.value(xs[k])) for k in range(first, len(xs) - 1)], event)
        return None if index is None else index + first

    def readouts(self, s: IterationState) -> list[Readout]:
        k = len(s.iterates) - 1
        items = []
        if self.exact is not None:
            items.append(Readout("The root x̄", number(self.exact), "exact"))
        items.append(Readout(f"x<sub>{k}</sub> after {k} step{'s' if k != 1 else ''}", number(s.last), "rule"))
        if s.errors:
            items.append(Readout("Error", f"x<sub>{k}</sub> − x̄ = {signed(s.last - self.exact)}", "error"))
        return items

    def note(self, s: IterationState) -> str:
        if s.failure:
            return f"From this start {s.failure}."
        if self.exact is not None and len(s.iterates) > 2 and abs(s.last - self.exact) > 1e-6 and \
                abs(self.value(s.last)) < 1e-9:
            return (f"From this start the iterates converge to x = {s.last:.10g}, another root of f, not to "
                    f"x̄ = {self.exact:.10g}: the method is only local.")
        law = ("The secant replaces f′ by the slope through the last two points: one evaluation of f per step, "
               "order (1 + √5)/2 ≈ 1.618." if self.method == "secant" else
               "Near a simple root e<sub>k+1</sub> ≈ (f″/2f′) e<sub>k</sub><sup>2</sup>: each step squares the error, "
               "the correct digits double.")
        return f"{law} Correct digits here: {digit_list(list(s.errors))}." if s.errors else law

    def chosen(self, s: IterationState, k: int) -> Chosen:
        x, x_new = s.iterates[k], s.iterates[k + 1]
        if self.method == "secant":
            old = s.iterates[k - 1]
            slope = (self.value(x) - self.value(old)) / (x - old)
            detail = (f"slope through x<sub>{k - 1}</sub> and x<sub>{k}</sub>: {slope:.8g}<br>"
                      f"x<sub>{k + 1}</sub> = {x:.10g} − {term(self.value(x))} / {term(slope)}")
        else:
            derivative = self.df.value_at(x)
            detail = (f"f(x<sub>{k}</sub>) = {self.value(x):.8g},  f′(x<sub>{k}</sub>) = {derivative:.8g}<br>"
                      f"x<sub>{k + 1}</sub> = {x:.10g} − {term(self.value(x))} / {term(derivative)}")
        if s.errors:
            e, e_new = x - self.exact, x_new - self.exact
            detail += f"<br>error {sci(e_new)}  ({correct_digits(e_new):.1f} correct digits)"
            if self.method == "newton" and e != 0 and e_new != 0 and abs(e) < 0.5:
                detail += f"<br>e<sub>{k + 1}</sub>/e<sub>{k}</sub><sup>2</sup> = {e_new / e ** 2:.4g}"
        return Chosen(f"Step {k + 1}: from x<sub>{k}</sub> to x<sub>{k + 1}</sub>", f"{x_new:.14g}", detail)

    def draw_detail(self, figure, s: IterationState, chosen: int | None) -> None:
        draw_digits(figure, list(s.errors), chosen)

# ------------------------------------------------------------------------------
# Newton's method for systems (two unknowns)
# ------------------------------------------------------------------------------
GRID = 90

class NewtonSystemExploration(Exploration):
    """Two curves F_1 = 0 and F_2 = 0; each step crosses their tangent lines. A click on the plane starts there."""

    def __init__(self, case: Case):
        p = case.problem
        self.names = p.variables
        self.F, self.J = system_functions(p)
        self.exact = p.exact
        points = [p.x0] + ([p.exact] if p.exact is not None else [])
        xs, ys = [q[0] for q in points], [q[1] for q in points]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
        self.xlim = (min(xs) - 0.8 * span, max(xs) + 0.8 * span)
        self.ylim = (min(ys) - 0.8 * span, max(ys) + 0.8 * span)
        gx, gy = np.linspace(*self.xlim, GRID), np.linspace(*self.ylim, GRID)
        self.grid = (gx, gy, self.on_grid(p.F[0], gx, gy), self.on_grid(p.F[1], gx, gy))
        limit = MAX_STEPS["newton_system"]
        full = self.iterate(p.x0, limit, case.parameters.get("precision", 1e-10))
        steps = tuple(range(0, limit + 1))
        super().__init__(
            formula="$J(x^{(k)})\\,\\Delta = -F(x^{(k)}),\\quad x^{(k+1)} = x^{(k)} + \\Delta$",
            controls=(Control("steps", "Steps", steps, min(len(full.iterates) - 1, limit), lambda k: f"k = {k}"),),
            hint="Move the mouse over an iterate",
            hint_detail="Click anywhere on the plane to start from there. The dashed lines are the tangent lines of "
                        "the two curves at the iterate; the next iterate is where they cross.",
            detail="always",
            detail_caption="Correct digits of x<sup>(k)</sup>: they double at every step near the root.",
            data={"x0": tuple(p.x0)})
        self.labels = [f"{f.latex()} = 0" for f in p.F]

    def on_grid(self, expression, gx, gy):
        values = np.full((len(gy), len(gx)), np.nan)
        for j, y in enumerate(gy):
            for i, x in enumerate(gx):
                try:
                    values[j, i] = expression.value(**{self.names[0]: x, self.names[1]: y})
                except (ValueError, ZeroDivisionError, OverflowError):
                    pass
        return values

    def iterate(self, x0, steps: int, precision: float = -math.inf) -> IterationState:
        F, J = Guarded(self.F, size=2), Guarded(self.J, size=(2, 2))
        result, error = attempt(roots.newton_system, F, J, x0, precision, steps)
        if error is not None:
            result = [np.array(arguments[0]) for arguments in F.arguments]
        iterates, cut = usable_prefix(result)
        failure = "the Jacobian matrix is singular: the tangent lines are parallel" if error is not None else (
            "the iterates run away" if cut else "")
        errors = tuple(float(max(abs(x - np.array(self.exact)))) for x in iterates) if self.exact is not None else ()
        return IterationState(tuple(tuple(float(v) for v in x) for x in iterates), errors, failure)

    def state(self, settings: dict) -> IterationState:
        return self.iterate(settings["x0"], settings["steps"])

    def draw(self, figure, s: IterationState, chosen: int | None) -> None:
        ax = new_axes(figure)
        gx, gy, z1, z2 = self.grid
        ax.contour(gx, gy, z1, levels=[0], colors=[BLUE], linewidths=2.4, zorder=2)
        ax.contour(gx, gy, z2, levels=[0], colors=[PURPLE], linewidths=2.4, zorder=2)
        xs = s.iterates
        step = chosen if chosen is not None else (len(xs) - 2 if len(xs) > 1 else None)
        if step is not None:
            x = np.array(xs[step])
            values, jacobian = self.F(x), self.J(x)
            line = np.linspace(-1, 1, 2) * 4 * (self.xlim[1] - self.xlim[0])
            for row, colour in ((0, BLUE), (1, PURPLE)):
                gradient = jacobian[row]
                normal = np.hypot(*gradient)
                if normal == 0:
                    continue
                foot = x - values[row] * gradient / normal ** 2          # the point of the tangent line nearest x
                direction = np.array([-gradient[1], gradient[0]]) / normal
                ax.plot(foot[0] + line * direction[0], foot[1] + line * direction[1], color=colour, linewidth=1.3,
                        linestyle=(0, (5, 4)), zorder=3)
        ax.plot([q[0] for q in xs], [q[1] for q in xs], color=GOLD, linewidth=1.3, zorder=4)
        ax.scatter([q[0] for q in xs], [q[1] for q in xs], s=24, color=WHITE, zorder=5, linewidths=0)
        if step is not None:
            ax.scatter([xs[step + 1][0]], [xs[step + 1][1]], s=60, color=YELLOW, zorder=6, linewidths=0)
        ax.annotate("x⁽⁰⁾", xs[0], textcoords="offset points", xytext=(6, 6), color=WHITE, fontsize=10)
        if self.exact is not None:
            ax.scatter([self.exact[0]], [self.exact[1]], s=70, facecolors="none", edgecolors=TEAL, linewidths=2, zorder=6)
        ax.text(0.02, 0.97, f"${self.labels[0]}$", color=BLUE, transform=ax.transAxes, va="top", fontsize=11)
        ax.text(0.02, 0.90, f"${self.labels[1]}$", color=PURPLE, transform=ax.transAxes, va="top", fontsize=11)
        ax.set_xlim(*self.xlim)
        ax.set_ylim(*self.ylim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(self.names[0], color=GREY, fontsize=10)
        ax.set_ylabel(self.names[1], color=GREY, fontsize=10)

    def hit(self, figure, s: IterationState, event):
        return nearest(figure.axes[0], list(s.iterates[:-1]), event)

    def grab(self, figure, state, event):
        return "start" if event.inaxes is figure.axes[0] else None

    def drag(self, figure, state, handle, event, settings: dict) -> dict | None:
        if event.xdata is None:
            return None
        settings["x0"] = (round(float(event.xdata), 3), round(float(event.ydata), 3))
        return settings

    def readouts(self, s: IterationState) -> list[Readout]:
        k = len(s.iterates) - 1
        items = []
        if self.exact is not None:
            items.append(Readout("The solution x̄", vector(self.exact, 10), "exact"))
        items.append(Readout(f"x<sup>({k})</sup> after {k} step{'s' if k != 1 else ''}", vector(s.last, 10), "rule"))
        if s.errors:
            items.append(Readout("Error", f"max |x<sub>i</sub> − x̄<sub>i</sub>| = {sci(s.errors[-1])}", "error"))
        return items

    def note(self, s: IterationState) -> str:
        if s.failure:
            return f"From this start {s.failure}."
        text = ("The Jacobian matrix takes the place of f′: each curve is replaced by its tangent line, and the "
                "linear system J Δ = −F (Gaussian elimination) finds where the lines cross.")
        return text + (f" Correct digits: {digit_list(list(s.errors))}." if s.errors else "")

    def chosen(self, s: IterationState, k: int) -> Chosen:
        x, x_new = np.array(s.iterates[k]), np.array(s.iterates[k + 1])
        values, jacobian = self.F(x), self.J(x)
        rows = "; ".join(" ".join(f"{v:.5g}" for v in row) for row in jacobian)
        return Chosen(f"Step {k + 1}: from x<sup>({k})</sup> to x<sup>({k + 1})</sup>", vector(x_new, 10),
                      f"F(x<sup>({k})</sup>) = {vector(values, 6)}<br>J = [{rows}]<br>Δ = {vector(x_new - x, 6)}")

    def draw_detail(self, figure, s: IterationState, chosen: int | None) -> None:
        draw_digits(figure, list(s.errors), chosen)

