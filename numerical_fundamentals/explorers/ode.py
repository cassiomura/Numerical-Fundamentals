# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: ode.py
# ==============================================================================
"""
Chapter 7 explored. The number of steps on a slider and the method on buttons
(Euler, Heun, Runge-Kutta 4) on the same problem; the mouse on a step draws
the slopes the method sampled inside it (gold) and the step it took (yellow).
One equation: y against t beside the exact solution. A system of two: the
phase plane, where an undamped oscillation should stay on its circle.

The steps come from the readable cores (ode.euler, heun, runge_kutta4).
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import ode
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, padded,
                                                   ratio_text, sci, style_axes, vector)
from numerical_fundamentals.palette import BACKGROUND, BLUE, GOLD, GREY, RED, TEAL, WHITE, YELLOW
from numerical_fundamentals.records.ode import AMPLIFICATION, right_hand_side

METHODS = ("euler", "heun", "runge_kutta4")
NAMES = ("Euler", "Heun", "Runge-Kutta 4")
ORDER = {"euler": 1, "heun": 2, "runge_kutta4": 4}
CORES = {"euler": ode.euler, "heun": ode.heun, "runge_kutta4": ode.runge_kutta4}
MAX_STEPS = 80

@dataclass(frozen=True)
class MarchState:
    method: str
    h: float
    times: tuple[float, ...]
    values: tuple[tuple[float, ...], ...]    # y_l (a vector)
    exact: tuple[tuple[float, ...], ...] | None

    @property
    def errors(self) -> tuple[float, ...]:
        if self.exact is None:
            return ()
        return tuple(max(abs(a - b) for a, b in zip(y, e)) for y, e in zip(self.values, self.exact))

class MarchExploration(Exploration):
    """One-step methods for y' = F(t, y): the steps on a slider, the method on buttons."""

    def __init__(self, case: Case):
        p = case.problem
        self.problem = p
        self.F = right_hand_side(p)
        self.t0, self.tf = p.interval
        self.names = p.names
        self.phase = len(p.names) == 2
        book_steps = int(case.parameters.get("steps", 10))
        counts = tuple(range(1, MAX_STEPS + 1))
        equation = ", ".join(f"{n}' = {f.latex()}" for n, f in zip(p.names, p.F))
        super().__init__(
            formula=f"${equation}$",
            controls=(Control("steps", "Steps", counts, counts.index(book_steps),
                              lambda n: f"N = {n}    h = {(self.tf - self.t0) / n:.4g}"),
                      Control("method", "Method", METHODS, METHODS.index(case.method), names=NAMES)),
            hint="Move the mouse over a point of the solution",
            hint_detail="The slopes the method sampled inside that step appear in gold, the step it took in yellow.",
            detail="always",
            detail_caption="The error max |y(t<sub>l</sub>) − y<sub>l</sub>| along the way, on a log scale.")

    def state(self, settings: dict) -> MarchState:
        n, method = settings["steps"], settings["method"]
        h = (self.tf - self.t0) / n
        solution = CORES[method](self.F, self.t0, self.problem.y0, h, n)
        times = tuple(t for t, _ in solution)
        values = tuple(tuple(float(v) for v in y) for _, y in solution)
        exact = None
        if self.problem.exact is not None:
            exact = tuple(tuple(e.value_at(t) for e in self.problem.exact) for t in times)
        return MarchState(method, h, times, values, exact)

    def stages(self, s: MarchState, l: int) -> list[tuple[float, np.ndarray, np.ndarray]]:
        """(t, y, K) at each slope the method samples in step l, as the core computes them."""
        t, y, h = s.times[l], np.array(s.values[l]), s.h
        K1 = self.F(t, y)
        if s.method == "euler":
            return [(t, y, K1)]
        if s.method == "heun":
            return [(t, y, K1), (t + h, y + h * K1, self.F(t + h, y + h * K1))]
        K2 = self.F(t + h / 2, y + h / 2 * K1)
        K3 = self.F(t + h / 2, y + h / 2 * K2)
        K4 = self.F(t + h, y + h * K3)
        return [(t, y, K1), (t + h / 2, y + h / 2 * K1, K2), (t + h / 2, y + h / 2 * K2, K3), (t + h, y + h * K3, K4)]

    def points(self, s: MarchState) -> list[tuple[float, float]]:
        if self.phase:
            return [(y[0], y[1]) for y in s.values]
        return [(t, y[0]) for t, y in zip(s.times, s.values)]

    def draw(self, figure, s: MarchState, chosen: int | None) -> None:
        ax = new_axes(figure)
        fine = np.linspace(self.t0, self.tf, 400)
        if self.problem.exact is not None:
            exact = [[e.value_at(t) for e in self.problem.exact] for t in fine]
            if self.phase:
                ax.plot([e[0] for e in exact], [e[1] for e in exact], color=BLUE, linewidth=2.4, zorder=2)
            else:
                ax.plot(fine, [e[0] for e in exact], color=BLUE, linewidth=2.6, zorder=2)
        points = self.points(s)
        ax.plot(*zip(*points), color=TEAL, linewidth=1.8, zorder=3)
        ax.scatter(*zip(*points), s=22 if len(points) < 40 else 10, color=WHITE, zorder=5, linewidths=0)
        if chosen is not None:
            reach = 0.35 * s.h
            for t, y, K in self.stages(s, chosen):
                if self.phase:
                    ax.annotate("", xy=(y[0] + reach * K[0], y[1] + reach * K[1]), xytext=(y[0], y[1]),
                                arrowprops=dict(arrowstyle="-|>", color=GOLD, linewidth=1.6), zorder=6)
                    ax.scatter([y[0]], [y[1]], s=24, facecolors="none", edgecolors=GOLD, linewidths=1.4, zorder=6)
                else:
                    ax.plot([t - reach, t + reach], [y[0] - reach * K[0], y[0] + reach * K[0]], color=GOLD,
                            linewidth=2.2, zorder=6)
                    ax.scatter([t], [y[0]], s=24, facecolors="none", edgecolors=GOLD, linewidths=1.4, zorder=6)
            a, b = points[chosen], points[chosen + 1]
            ax.plot([a[0], b[0]], [a[1], b[1]], color=YELLOW, linewidth=3.0, zorder=7)
            ax.scatter([b[0]], [b[1]], s=60, color=YELLOW, zorder=8, linewidths=0)
        if self.phase:
            values = [v for p in points for v in p] + [1.2, -1.2]
            reach = min(max(abs(v) for v in values), 4.0)
            ax.set_xlim(-reach * 1.1, reach * 1.1)
            ax.set_ylim(-reach * 1.1, reach * 1.1)
            ax.set_aspect("equal", adjustable="box")
            ax.set_xlabel(self.names[0], color=GREY, fontsize=10)
            ax.set_ylabel(self.names[1], color=GREY, fontsize=10)
        else:
            ax.set_xlim(*padded(self.t0, self.tf, 0.03))
            ys = [p[1] for p in points]
            if self.problem.exact is not None:
                ys += [self.problem.exact[0].value_at(t) for t in fine]
            ax.set_ylim(*padded(min(ys), max(ys), 0.1))
            ax.set_xlabel("t", color=GREY, fontsize=10)

    def hit(self, figure, s: MarchState, event):
        return nearest(figure.axes[0], self.points(s)[:-1], event)

    def readouts(self, s: MarchState) -> list[Readout]:
        n = len(s.values) - 1
        show = (lambda y: vector(y, 10)) if self.phase else (lambda y: f"{y[0]:.10f}")
        items = []
        if s.exact is not None:
            items.append(Readout(f"The solution at t = {s.times[-1]:.4g}", show(s.exact[-1]), "exact"))
        items.append(Readout(f"{NAMES[METHODS.index(s.method)]}, {n} step{'s' if n > 1 else ''}", show(s.values[-1]),
                             "rule"))
        if s.errors:
            items.append(Readout("Error at the end", sci(s.errors[-1]), "error"))
        if self.phase:
            radius = math.hypot(*s.values[-1])
            items.append(Readout("Amplitude √(u² + v²) at the end (exact 1)", f"{radius:.6g}", "plain"))
        return items

    def note(self, s: MarchState) -> str:
        order = ORDER[s.method]
        n = len(s.values) - 1
        if self.problem.eigenvalues:
            worst = max(abs(AMPLIFICATION[s.method](s.h * complex(lam))) for lam in self.problem.eigenvalues)
            text = (f"Each step multiplies the oscillation by |R(hλ)| = {worst:.6f} "
                    + ("> 1: the orbit spirals out, whatever h (Euler is never stable here). " if worst > 1 + 1e-12
                       else "≤ 1: the orbit stays closed. "))
        else:
            text = ""
        if s.errors and n % 2 == 0 and s.errors[-1] > 1e-15:
            coarse = self.state({"steps": n // 2, "method": s.method})
            text += (f"With half as many steps the error is {ratio_text(coarse.errors[-1] / s.errors[-1])} times larger: "
                     f"order {order}, halving h divides it by 2<sup>{order}</sup> = {2 ** order}. ")
        elif s.errors:
            text += f"Choose an even N to compare with half as many steps (order {order}). "
        return text + f"{len(self.stages(s, 0))} evaluation{'s' if order > 1 else ''} of F per step."

    def chosen(self, s: MarchState, l: int) -> Chosen:
        stages = self.stages(s, l)
        slopes = ", ".join(f"K<sub>{i + 1}</sub> = {vector(K, 5) if self.phase else f'{K[0]:.6g}'}"
                           for i, (_, _, K) in enumerate(stages))
        rule = {"euler": "y + h K₁", "heun": "y + h/2 (K₁ + K₂)", "runge_kutta4": "y + h/6 (K₁ + 2K₂ + 2K₃ + K₄)"}
        value = vector(s.values[l + 1], 8) if self.phase else f"{s.values[l + 1][0]:.10f}"
        detail = f"{slopes}<br>y<sub>{l + 1}</sub> = {rule[s.method]}"
        if s.errors:
            detail += f"<br>error {sci(s.errors[l + 1])} at t = {s.times[l + 1]:.4g}"
        return Chosen(f"Step {l + 1}: t = {s.times[l]:.4g} → {s.times[l + 1]:.4g}", value, detail)

    def draw_detail(self, figure, s: MarchState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.12, 0.2, 0.85, 0.74))
        style_axes(ax)
        if not s.errors:
            return
        errors = [max(e, 1e-17) for e in s.errors]
        ax.semilogy(s.times, errors, color=RED, linewidth=1.6, marker="o", markersize=2.5)
        if chosen is not None:
            ax.scatter([s.times[chosen + 1]], [errors[chosen + 1]], s=40, color=YELLOW, zorder=5, linewidths=0)
        ax.set_xlabel("t", color=GREY, fontsize=9, labelpad=1)
        ax.tick_params(labelsize=8)
