# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: ode_pages.py
# ==============================================================================
"""
The laboratories of the fundamentals pages of the Ordinary differential equations chapter (the Overview's is in
ode.py), without Qt. All of them use the chapter's problem y' = -lambda y, y(0) = 1, and the general integrators.

- RefinementLab (Euler's page with Euler alone; the Runge-Kutta page with Heun and RK4): the errors really computed
  with the steps h, h/2 and h/4, their ratios and the order they show. Two measures: the global error, the largest
  at the instants of [0, 4]; and the error of one step started at the exact value y(0) = 1, not divided by h.
- StepLab (Runge-Kutta): one step of size h from y(0) = 1 by Euler, Heun or RK4, with every evaluation state and
  slope the method used: one, two or four slopes for the same advance.
- StabilityLab (Accuracy and stability): the amplification factor R(-q), q = lambda h, of Euler and RK4 (and, on
  demand, of the implicit Euler method) against e^(-q), the factor of the exact solution; beside it, eight steps of
  the integrators with h = 1 and lambda = q. Stability reads |R| <= 1; accuracy, how close R is to e^(-q).
"""
import math
from dataclasses import dataclass
from functools import cache

from numerical_fundamentals import ode, roots
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.lab import Lab, Metric, box, lab_axes, legend, mark_clipping
from numerical_fundamentals.explorers.least_squares import panels
from numerical_fundamentals.explorers.ode import (COLORS, FACTORS, MARKERS, RESULT, T_END, Run, beyond, classify, draw_reference,
                                                  draw_run, draw_step, exact, method_name, run, step_size, value)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import CARD, DARK_GREY, GREY, SLATE, WHITE

RATE = 1.0
BASES = (4, 8, 16, 32)                      # N of the first step: h = 1, 0.5, 0.25, 0.125
ORDERS = {"euler": 1, "heun": 2, "rk4": 4}
MEASURES = ("global", "local")
FADES = (0.45, 0.72, 1.0)                   # h, h/2, h/4: the finer the step, the stronger its line

# ------------------------------------------------------------------------------
# Refinement: h, h/2, h/4
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Refinement:
    method: str
    measure: str
    runs: tuple[Run, ...]                   # global: [0, 4] with h, h/2, h/4; local: one step of each size from y(0) = 1
    errors: tuple[float, ...]

    @property
    def steps(self) -> tuple[float, ...]:
        return tuple(r.h for r in self.runs)

    @property
    def ratios(self) -> tuple[float, ...]:
        return tuple(a / b if b > 0 else math.inf for a, b in zip(self.errors, self.errors[1:]))

    @property
    def order(self) -> float:
        """The order the two finest steps show: log2 of the ratio of their errors."""
        return math.log2(self.ratios[-1]) if 0 < self.ratios[-1] < math.inf else math.nan

    @property
    def expected(self) -> int:
        return ORDERS[self.method] + (1 if self.measure == "local" else 0)

def refine(method: str, measure: str, N: int) -> Refinement:
    if measure == "global":
        runs = tuple(run(method, RATE, N * factor) for factor in (1, 2, 4))
        return Refinement(method, measure, runs, tuple(r.error for r in runs))
    runs = tuple(run(method, RATE, 1, T_END / (N * factor)) for factor in (1, 2, 4))
    return Refinement(method, measure, runs, tuple(r.errors[1] for r in runs))

class RefinementLab(Lab):
    """The errors with h, h/2 and h/4, computed; their ratios against the order of the method."""
    methods: tuple[str, ...] = ("euler",)

    def __init__(self):
        controls = []
        if len(self.methods) > 1:
            controls.append(Control("method", "", self.methods, len(self.methods) - 1, names=tuple(method_name(m) for m in self.methods)))
        controls += [
            Control("measure", get_text("lab.ode.order.measure"), MEASURES, 0,
                    names=tuple(get_text(f"lab.ode.order.measure.{m}") for m in MEASURES), tip=get_text("lab.ode.order.measure_tip")),
            Control("N", get_text("lab.ode.order.first"), BASES, 1, names=tuple(f"h = {step_size(N)}" for N in BASES),
                    tip=get_text("lab.ode.order.first_tip"))]
        self.controls = tuple(controls)
        self.height = 330

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 520

    def state(self, settings: dict) -> Refinement:
        return refine(settings.get("method", self.methods[0]), settings["measure"], settings["N"])

    @staticmethod
    def names(s: Refinement) -> tuple[str, ...]:
        return tuple(f"{name} = {h:g}" for name, h in zip(("h", "h/2", "h/4"), s.steps))

    def draw(self, figure, s: Refinement, hovered) -> None:
        main, side = lab_axes(figure, panels(figure, share=0.62, top=22, bottom=38, left=56, right=14), CARD)
        color = COLORS[s.method]
        if s.measure == "global":
            draw_reference(main, RATE, 0.0, T_END, get_text("lab.ode.legend.reference"))
            for r, name, fade in zip(s.runs, self.names(s), FADES):
                main.plot(r.times, r.values, color=color, alpha=fade, linewidth=1.8, marker=MARKERS[s.method],
                          markersize=5.5 if r.N <= 32 else 3.6, markeredgecolor=CARD, markeredgewidth=0.7, zorder=5, label=name)
            main.set_xlim(-0.12, T_END + 0.12)
            main.set_ylim(-0.08, 1.08)
        else:                                                       # one step of each size from the exact value
            top = s.steps[0]
            draw_reference(main, RATE, 0.0, 1.12 * top, get_text("lab.ode.legend.reference"))
            for r, name, fade in zip(s.runs, self.names(s), FADES):
                end, y1 = r.times[1], r.values[1]
                main.plot([0.0, end], [1.0, y1], color=color, alpha=fade, linewidth=2.0, marker=MARKERS[s.method], markersize=6,
                          markeredgecolor=CARD, markeredgewidth=0.7, zorder=5, label=name)
                main.plot([end, end], [y1, exact(RATE, end)], color=WHITE, linewidth=1.6, zorder=6, solid_capstyle="butt")
            low = min([r.values[1] for r in s.runs] + [exact(RATE, top)])
            main.set_xlim(-0.04 * top, 1.14 * top)
            main.set_ylim(low - 0.12 * (1 - low), 1 + 0.08 * (1 - low))
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        main.set_xlabel("t", color=GREY, fontsize=10, labelpad=1)
        legend(main, "upper right")
        positive = [(h, e) for h, e in zip(s.steps, s.errors) if e > 0]
        if positive:                                                # the three errors against h, both on logarithmic scales
            hs, es = zip(*positive)
            guide = [es[0] * (h / hs[0]) ** s.expected for h in hs]
            side.plot(hs, guide, color=GREY, linewidth=1.4, linestyle=(0, (6, 3)), zorder=3,
                      label=get_text("lab.ode.order.guide", p=s.expected))
            side.plot(hs, es, color=color, linewidth=1.6, marker=MARKERS[s.method], markersize=7, markeredgecolor=CARD, zorder=5,
                      label=get_text(f"lab.ode.order.series.{s.measure}"))
            if hovered is not None and hovered < len(hs):
                side.scatter([hs[hovered]], [es[hovered]], s=220, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=8)
            side.set_xscale("log")
            side.set_yscale("log")
            side.set_xticks(list(hs))
            side.set_xticklabels([f"{h:g}" for h in hs])
            side.minorticks_off()
            side.margins(0.18, 0.2)
            legend(side, "upper left")
        side.set_xlabel("h", color=GREY, fontsize=10, labelpad=1)
        side.set_title(get_text("lab.ode.order.title"), color=GREY, fontsize=9.5, loc="left", pad=6)

    def hit(self, figure, s: Refinement, event):
        if len(figure.axes) < 2:
            return None
        return nearest(figure.axes[1], list(zip(s.steps, s.errors)), event, radius=16)

    def metrics(self, s: Refinement) -> list[Metric]:
        result = []
        for k, (name, error) in enumerate(zip(self.names(s), s.errors)):
            detail = get_text("lab.ode.order.ratio", ratio=f"{s.ratios[k - 1]:.3g}") if k else ""
            result.append(Metric(name, sci(error, 3), "accent" if k == 2 else "plain", get_text(f"lab.ode.order.error_tip.{s.measure}"),
                                 detail=detail))
        result.append(Metric(get_text("lab.ode.order.observed"), f"{s.order:.2f}", tip=get_text("lab.ode.order.observed_tip"),
                             detail=get_text("lab.ode.order.expected", p=s.expected)))
        return result

    def note(self, s: Refinement) -> str:
        return get_text(f"lab.ode.order.note.{s.measure}", method=method_name(s.method), ratio=f"{s.ratios[-1]:.3g}",
                        factor=2 ** s.expected, p=s.expected)

    def caption(self, s: Refinement) -> str:
        return get_text(f"lab.ode.order.caption.{s.measure}")

class OrderLab(RefinementLab):
    """The same experiment on the Runge-Kutta page: two slopes (Heun) and four (RK4)."""
    methods = ("heun", "rk4")

# ------------------------------------------------------------------------------
# One step, one, two or four slopes
# ------------------------------------------------------------------------------
STEP_METHODS = ("euler", "heun", "rk4")
STEP_SIZES = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)

class StepLab(Lab):
    """One step from y(0) = 1 on y' = -y: the states where each method evaluates the slope, and where it lands."""

    def __init__(self):
        self.controls = (
            Control("method", "", STEP_METHODS, 1, names=tuple(method_name(m) for m in STEP_METHODS)),
            Control("h", get_text("lab.ode.slopes.step"), STEP_SIZES, STEP_SIZES.index(1.0), show=lambda h: f"h = {h:g}", width=200,
                    tip=get_text("lab.ode.slopes.step_tip")))
        self.height = 340

    def state(self, settings: dict) -> Run:
        return run(settings["method"], RATE, 1, settings["h"])

    def draw(self, figure, r: Run, hovered) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=18, bottom=34, left=56, right=18),), CARD)
        draw_step(ax, r, 0, RESULT, hovered=hovered)

    def hit(self, figure, r: Run, event):
        if not figure.axes or len(r.stages[0]) == 1:
            return None
        j = nearest(figure.axes[0], [(t, Y) for t, Y, _ in r.stages[0]], event, radius=15)
        return None if j is None else j + 1

    def metrics(self, r: Run) -> list[Metric]:
        return [Metric(get_text("lab.ode.slopes.metric.count"), str(r.evaluations), tip=get_text("lab.ode.slopes.metric.count_tip")),
                Metric(get_text("lab.ode.slopes.metric.result"), f"y<sub>1</sub> = {value(r.values[1], 6)}", "accent",
                       detail=get_text("lab.ode.slopes.metric.exact", exact=value(exact(RATE, r.h), 6))),
                Metric(get_text("lab.ode.slopes.metric.error"), sci(r.errors[1], 3), tip=get_text("lab.ode.slopes.metric.error_tip"))]

    def note(self, r: Run) -> str:
        return get_text(f"lab.ode.slopes.note.{r.method}")

    def caption(self, r: Run) -> str:
        return get_text("lab.ode.slopes.caption")

# ------------------------------------------------------------------------------
# Accuracy and stability: the amplification factor
# ------------------------------------------------------------------------------
PRODUCTS = tuple(round(0.05 * i, 2) for i in range(1, 65))  # q = lambda h from 0.05 to 3.2
Q_WINDOW = (0.0, 3.3)
R_WINDOW = (-2.4, 2.1)
MARCH_STEPS = 8                             # the trajectories beside the factors: h = 1, lambda = q, eight steps
MARCH_WINDOW = (-1.6, 1.6)

@cache
def rk4_limit() -> float:
    """Where RK4 stops being stable on the negative real axis: the root of R(-q) = 1 beyond q = 0, by Newton."""
    def g(q):
        return ode.runge_kutta4_amplification(-q) - 1

    def dg(q):
        return -(1 - q + q ** 2 / 2 - q ** 3 / 6)
    return roots.newton(g, dg, 3.0, 1e-14)[-1]

@dataclass(frozen=True)
class Stability:
    q: float
    implicit: bool
    runs: tuple[Run, ...]                   # Euler, RK4 and, on demand, implicit Euler: h = 1, lambda = q

    @property
    def exact(self) -> float:
        return math.exp(-self.q)

    def factor(self, method: str) -> float:
        return next(r.factor for r in self.runs if r.method == method)

    def behaviour(self, method: str) -> str:
        return classify(self.factor(method))

class StabilityLab(Lab):
    """R(-q) of Euler and RK4 against e^(-q), and what the integrators do with that q."""

    def __init__(self):
        self.controls = (
            Control("q", get_text("lab.ode.stab.product"), PRODUCTS, PRODUCTS.index(0.5), show=lambda q: f"q = {q:g}", width=300,
                    tip=get_text("lab.ode.stab.product_tip")),
            Control("implicit", get_text("lab.ode.stab.implicit"), (False, True), 0, check=True, tip=get_text("lab.ode.stab.implicit_tip")))
        self.height = 340
        self.qs = tuple(Q_WINDOW[1] * i / 220 for i in range(221))

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 540

    def state(self, settings: dict) -> Stability:
        methods = ("euler", "rk4") + (("implicit",) if settings["implicit"] else ())
        return Stability(settings["q"], settings["implicit"],
                         tuple(run(method, settings["q"], MARCH_STEPS, float(MARCH_STEPS)) for method in methods))

    def draw(self, figure, s: Stability, hovered) -> None:
        left, right = lab_axes(figure, panels(figure, share=0.5, top=44, bottom=38, left=52, right=14), CARD)
        left.axhspan(-1, 1, color=WHITE, alpha=0.05, linewidth=0, zorder=0)
        for level in (-1.0, 1.0):
            left.axhline(level, color=GREY, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
        left.axhline(0, color=DARK_GREY, linewidth=0.8)
        left.axvline(s.q, color=WHITE, linewidth=1.0, alpha=0.55, zorder=2)
        left.plot(self.qs, [math.exp(-q) for q in self.qs], color=SLATE, linewidth=3.2, zorder=2, label=get_text("lab.ode.stab.legend.exact"))
        dashes = {"euler": "-", "rk4": "-", "implicit": (0, (6, 2))}
        for r in s.runs:
            left.plot(self.qs, [FACTORS[r.method](-q) for q in self.qs], color=COLORS[r.method], linewidth=2.1, linestyle=dashes[r.method],
                      zorder=4, label=method_name(r.method))
            left.scatter([s.q], [r.factor], s=64, color=COLORS[r.method], edgecolors=CARD, linewidths=1.0, marker=MARKERS[r.method],
                         zorder=7)
        left.scatter([s.q], [s.exact], s=40, color=SLATE, edgecolors=CARD, linewidths=1.0, zorder=6)
        left.text(Q_WINDOW[1] - 0.04, 0.9, get_text("lab.ode.stab.band"), color=GREY, fontsize=9, ha="right", va="top", zorder=3)
        left.set_xlim(*Q_WINDOW)
        left.set_ylim(*R_WINDOW)
        left.set_xlabel("q = λh", color=GREY, fontsize=10, labelpad=1)
        left.set_title(get_text("lab.ode.stab.title.factor"), color=GREY, fontsize=9.5, loc="left", pad=6)
        legend(left, "lower left")
        right.axhline(0, color=DARK_GREY, linewidth=0.8)
        draw_reference(right, s.q, 0.0, float(MARCH_STEPS))
        for r in s.runs:
            draw_run(right, r)
            mark_clipping(right, beyond(r.times, r.values, *MARCH_WINDOW), *MARCH_WINDOW, COLORS[r.method])
        right.set_xlim(-0.3, MARCH_STEPS + 0.3)
        right.set_ylim(*MARCH_WINDOW)
        right.set_xlabel("t", color=GREY, fontsize=10, labelpad=1)
        right.set_title(get_text("lab.ode.stab.title.march", q=f"{s.q:g}"), color=GREY, fontsize=9.5, loc="left", pad=6)

    def press(self, key: str, s: Stability, settings: dict) -> dict | None:
        if key in ("up", "down"):
            return None
        i = min(max(PRODUCTS.index(settings["q"]) + (1 if key == "right" else -1), 0), len(PRODUCTS) - 1)
        return settings | {"q": PRODUCTS[i]}

    def metrics(self, s: Stability) -> list[Metric]:
        result = [Metric(get_text("lab.ode.stab.metric.exact"), value(s.exact), tip=get_text("lab.ode.stab.metric.exact_tip"), color=SLATE)]
        for r in s.runs:
            behaviour = classify(r.factor)
            result.append(Metric(get_text("lab.ode.stab.metric.factor", method=method_name(r.method)), value(r.factor),
                                 "error" if behaviour == "growth" else "plain", get_text("lab.ode.stab.metric.factor_tip"),
                                 COLORS[r.method], get_text(f"lab.ode.behaviour.{behaviour}"),
                                 "error" if behaviour == "growth" else "warning" if behaviour != "decay" else "plain"))
        return result

    def note(self, s: Stability) -> str:
        if s.implicit:
            return get_text("lab.ode.stab.note.implicit", factor=value(s.factor("implicit")), exact=value(s.exact))
        euler, rk4 = s.behaviour("euler"), s.behaviour("rk4")
        if rk4 == "growth":
            return get_text("lab.ode.stab.note.both_grow", limit=f"{rk4_limit():.4f}")
        if euler == "decay":
            return get_text("lab.ode.stab.note.both_decay")
        return get_text(f"lab.ode.stab.note.euler_{euler}", rk4=value(s.factor("rk4")), exact=value(s.exact))

    def caption(self, s: Stability) -> str:
        return get_text("lab.ode.stab.caption")

    def alert(self, s: Stability) -> str:
        clipped = any(beyond(r.times, r.values, *MARCH_WINDOW) for r in s.runs)
        return get_text("lab.ode.stab.outside") if clipped else ""
