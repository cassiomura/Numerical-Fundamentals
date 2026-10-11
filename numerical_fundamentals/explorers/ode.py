# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: ode.py
# ==============================================================================
"""
Chapter 7 (the app's chapter 6), Ordinary differential equations: the Overview's laboratory, without Qt
(explorers/lab.py). The laboratories of its pages are in ode_pages.py and ode_fea.py.

EvolutionLab: y' = -lambda y, y(0) = 1 on 0 <= t <= 4, against its solution e^(-lambda t). Euler and the classical RK4
are both on the plot, built by the general integrators of ode.py on the rule F(t, y) = -lambda y; a click on a curve or
on a name of the legend examines that method (the other one stays, faded) and a click again returns to both:

- the step h = 4/N (N on a ladder from 160 to 4) and the rate lambda are sliders: they change the equation, the mesh
  and every number, never the speed of an animation;
- the strip reads, for each method, the largest error at the computed instants, the evaluations of F the integrator
  made, and the behaviour of the method on this problem, classified from its amplification factor R(-lambda h);
- "Examine a step" opens a second panel on one interval of the method examined, chosen by a slider or a click on its
  trajectory: the numerical state y_n, the slope (Euler) or the four evaluation states and their slopes one at a time
  (RK4), and the result. The stages are those the integrator evaluated, never recomputed;
- the window is stable (the region of the reference); what leaves it is marked on the edge, and "Fit to the
  trajectory" follows the values instead. Values that stop being finite end the drawn trajectory and are reported.

Shared with the pages of the chapter: decay, exact, Run / run (one trajectory with its stages, errors and factor),
classify, draw_step (the anatomy of one step of any of the methods). Numbers keep the decimal point in every language.
"""
import math
from dataclasses import dataclass
from fractions import Fraction
from functools import cache

import numpy as np

from numerical_fundamentals import ode
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn
from numerical_fundamentals.explorers.lab import LINK, Action, Lab, Metric, box, fitted, lab_axes, legend, mark_clipping, page_link, segment
from numerical_fundamentals.explorers.least_squares import panels
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, PURPLE, SLATE, TEAL, WHITE, YELLOW

T_END = 4.0
STEPS = (160, 80, 40, 32, 20, 16, 10, 8, 6, 5, 4)           # N, from the smallest step to the largest: h = 4/N
RATES = tuple(round(0.5 + 0.1 * i, 1) for i in range(36))   # lambda from 0.5 to 4
METHODS = ("euler", "rk4")
STEPPERS = {"euler": ode.euler_step, "heun": ode.heun_step, "rk4": ode.runge_kutta4_step}
FACTORS = {"euler": ode.euler_amplification, "heun": ode.heun_amplification, "rk4": ode.runge_kutta4_amplification,
           "implicit": ode.implicit_euler_amplification}
COLORS = {"euler": GOLD, "heun": GREEN, "rk4": BLUE, "implicit": PURPLE, "central": TEAL, "trapezoidal": PURPLE}
MARKERS = {"euler": "o", "heun": "^", "rk4": "s", "implicit": "D", "central": "v", "trapezoidal": "D"}   # told apart by shape too
T_WINDOW = (-0.12, 4.12)
Y_WINDOW = (-0.5, 1.1)                      # the stable scale: the region of the reference, and room for a sign change
SAMPLES = 241
RESULT = 5                                  # the last choice of the stage selector: the combination and y_(n+1)
AT_UNITY = 1e-12                            # a factor this close to 0 or to 1 in size is 0 or 1, to rounding
FAR = 0.15                                  # an error at the instants this large reads "far from the reference"

def decay(rate: float):
    """F(t, y) = -lambda y: the rule of evolution of the chapter's laboratories."""
    def F(t, y):
        return -rate * y
    return F

def exact(rate: float, t: float, y0: float = 1.0, t0: float = 0.0) -> float:
    """The solution of y' = -lambda y through (t0, y0)."""
    return y0 * math.exp(-rate * (t - t0))

def classify(factor: float) -> str:
    """What a method does on y' = -lambda y, from its amplification factor R(-lambda h): y_(n+1) = R y_n."""
    size = abs(factor)
    if size <= AT_UNITY:
        return "zero"
    if abs(size - 1) <= AT_UNITY:
        return "boundary"
    if size > 1:
        return "growth"
    return "decay" if factor > 0 else "alternating"

@dataclass(frozen=True)
class Run:
    """One trajectory as the integrator built it."""
    method: str
    rate: float
    N: int
    h: float
    times: tuple[float, ...]                # t_n = n T/N
    values: tuple[float, ...]               # y_n
    stages: tuple[tuple[tuple[float, float, float], ...], ...]      # for each step, the (instant, state, slope) evaluated
    errors: tuple[float, ...]               # |y_n - e^(-lambda t_n)|
    factor: float                           # R(-lambda h) of the method

    @property
    def finite(self) -> int:
        """How many values, from the first one, are finite: the trajectory is drawn and measured up to there."""
        return next((n for n, y in enumerate(self.values) if not math.isfinite(y)), len(self.values))

    @property
    def complete(self) -> bool:
        return self.finite == len(self.values)

    @property
    def error(self) -> float:
        """The largest error at the computed instants (not a maximum over the whole interval)."""
        return max(self.errors) if self.complete else math.inf

    @property
    def evaluations(self) -> int:
        """The evaluations of F the integrator made: its stages, counted."""
        return sum(len(step) for step in self.stages)

    @property
    def q(self) -> float:
        return self.rate * self.h

    @property
    def behaviour(self) -> str:
        return classify(self.factor) if self.complete else "overflow"

@cache
def run(method: str, rate: float, N: int, t_end: float = T_END) -> Run:
    """N steps of a method on y' = -lambda y, y(0) = 1, by the general integrator."""
    F = decay(rate)
    with np.errstate(over="ignore", invalid="ignore"):         # values that stop being finite are reported, not hidden
        if method == "implicit":
            solution, stages = ode.implicit_euler(F, lambda t, y: -rate, 0.0, t_end, [1.0], N)
        else:
            solution, stages = ode.march(STEPPERS[method], F, 0.0, t_end, [1.0], N)
    times = tuple(float(t) for t, _ in solution)
    values = tuple(float(y[0]) for _, y in solution)
    errors = tuple(abs(y - exact(rate, t)) for t, y in zip(times, values))
    try:
        factor = float(FACTORS[method](-rate * (t_end / N)))
    except OverflowError:                                           # a power of an enormous z: the factor is beyond double
        factor = math.inf
    return Run(method, rate, N, t_end / N, times, values,
               tuple(tuple((float(t), float(Y[0]), float(k[0])) for t, Y, k in step) for step in stages), errors, factor)

# ------------------------------------------------------------------------------
# Numbers and names as the labs of this chapter write them
# ------------------------------------------------------------------------------
def step_size(N: int, t_end: float = T_END) -> str:
    """h = T/N as text: its decimals when they are few, otherwise the fraction and three decimals (2/3 ≈ 0.667)."""
    h = t_end / N
    if float(f"{h:.6g}") == h:
        return f"{h:g}"
    fraction = Fraction(round(t_end), N)
    return f"{fraction.numerator}/{fraction.denominator} ≈ {h:.3f}"

def value(number: float, digits: int = 4) -> str:
    """A state or a slope, on a figure or in the strip (plain text)."""
    if not math.isfinite(number):
        return "∞" if number > 0 else "−∞" if number < 0 else "nan"
    return drawn(number, digits)

def method_name(method: str) -> str:
    return get_text(f"lab.ode.method.{method}")

def behaviour_kind(behaviour: str) -> str:
    return {"decay": "plain", "growth": "error", "overflow": "error"}.get(behaviour, "warning")

def marker_size(N: int) -> float:
    return 6.5 if N <= 20 else 4.5 if N <= 40 else 3.2

def beyond(times, values, low: float, high: float) -> tuple[tuple[float, float], ...]:
    """Every computed value outside [low, high], with its instant: each one is marked on the edge of the window."""
    return tuple((t, y) for t, y in zip(times, values) if y > high or y < low)

def draw_reference(ax, rate: float, low: float, high: float, label: str | None = None) -> None:
    ts = [low + (high - low) * i / (SAMPLES - 1) for i in range(SAMPLES)]
    ax.plot(ts, [exact(rate, t) for t in ts], color=SLATE, linewidth=3.4, zorder=2, label=label)

def draw_run(ax, r: Run, label: str | None = None, width: float = 2.0, alpha: float = 1.0) -> None:
    """The values the method computed, as markers, joined by straight segments (no curve is invented between them)."""
    count = r.finite
    ax.plot(r.times[:count], r.values[:count], color=COLORS[r.method], linewidth=width, marker=MARKERS[r.method],
            markersize=marker_size(r.N), markeredgecolor=CARD, markeredgewidth=0.8, zorder=5 if alpha == 1.0 else 3, alpha=alpha,
            label=label)

# ------------------------------------------------------------------------------
# One step from the inside
# ------------------------------------------------------------------------------
def step_window(r: Run, n: int) -> tuple[float, float]:
    pad = 0.24 * r.h
    return r.times[n] - pad, r.times[n + 1] + pad

def draw_step(ax, r: Run, n: int, shown: int, title: str = "", hovered: int | None = None) -> None:
    """
    The step n of a trajectory: the numerical state y_n, the solution that passes through it (dashed), the evaluation
    states of the stages up to `shown` with their slopes as short strokes (the stage `shown` highlighted, the
    construction that reaches its state dotted), and, with shown = RESULT, the advance to y_(n+1). Every object is one
    the integrator computed.
    """
    stages = r.stages[n]
    t0, y0, t1, y1 = r.times[n], r.values[n], r.times[n + 1], r.values[n + 1]
    color = COLORS[r.method]
    whole = shown >= RESULT or len(stages) == 1
    last = len(stages) if whole else min(shown, len(stages))
    low, high = step_window(r, n)
    ts = [low + (high - low) * i / 80 for i in range(81)]
    inside = [t for t in ts if t >= t0]
    reference = [exact(r.rate, t) for t in ts]
    through = [exact(r.rate, t, y0, t0) for t in inside]
    seen = [y0] + [Y for _, Y, _ in stages[:last]] + ([y1] if whole else [])
    if not all(math.isfinite(v) for v in seen):
        ax.text(0.5, 0.5, get_text("lab.ode.step.not_finite"), transform=ax.transAxes, color=GREY, fontsize=10, ha="center", va="center")
        ax.set_xticks([])
        ax.set_yticks([])
        return
    window = fitted(seen + [exact(r.rate, t0), exact(r.rate, t1), through[-1]], 0.22)
    ax.set_xlim(low, high)
    ax.set_ylim(*window)
    if window[0] < 0 < window[1]:
        ax.axhline(0, color=DARK_GREY, linewidth=0.8)
    for t in sorted({t0, t1} | {t for t, _, _ in stages}):
        ax.axvline(t, color=DARK_GREY, linewidth=0.7, linestyle=(0, (2, 3)), zorder=1)
    ax.plot(ts, reference, color=SLATE, linewidth=2.6, zorder=2)
    ax.plot(inside, through, color=GREY, linewidth=1.4, linestyle=(0, (6, 3)), zorder=3)
    if whole:                                                       # the advance: from y_n along the slope the method combined
        ax.plot([t0, t1], [y0, y1], color=color, linewidth=2.4, zorder=5)
        ax.scatter([t1], [y1], s=70, color=color, edgecolors=CARD, linewidths=1.0, marker=MARKERS[r.method], zorder=8)
        ax.annotate("$y_{n+1}$", (t1, y1), xytext=(-7, -8), textcoords="offset points", color=WHITE, fontsize=13.5, ha="right", va="top",
                    zorder=10)
    ax.scatter([t0], [y0], s=70, color=color, edgecolors=CARD, linewidths=1.0, marker=MARKERS[r.method], zorder=8)
    ax.annotate("$y_n$", (t0, y0), xytext=(-9, -4), textcoords="offset points", color=WHITE, fontsize=13.5, ha="right", va="top",
                zorder=10)
    for j, (t, Y, k) in enumerate(stages[:last], start=1):
        marked = (not whole and j == shown) or hovered == j
        ink = YELLOW if marked else color
        if j > 1 and marked:                                        # how the method reached this state: its own construction
            ax.plot([t0, t], [y0, Y], color=WHITE if marked else GREY, linewidth=1.1, linestyle=(0, (1, 2.5)), zorder=4)
        (xa, ya), (xb, yb) = segment(ax, t, Y, k, 58 if marked else 44)
        ax.plot([xa, xb], [ya, yb], color=ink, linewidth=3.0 if marked else 2.2, solid_capstyle="round", zorder=7)
        if j > 1:
            ax.scatter([t], [Y], s=46, facecolors=CARD, edgecolors=ink, linewidths=1.6, zorder=8)
        text = f"$k_{j}$ = {value(k)}" if marked or len(stages) == 1 else f"$k_{j}$"
        ax.annotate(text, (xb, yb), xytext=(6, 6), textcoords="offset points", color=ink, fontsize=12.5 if marked else 12,
                    zorder=10, bbox=HOVER_BOX if marked else None)
    ticks = [(t0, "$t_n$"), (t1, "$t_{n+1}$")] + ([(t0 + r.h / 2, "$t_n + h/2$")] if any(t0 < t < t1 for t, _, _ in stages) else [])
    ax.set_xticks([t for t, _ in ticks])
    ax.set_xticklabels([name for _, name in ticks], fontsize=12)
    if title:
        ax.set_title(title, color=GREY, fontsize=9.5, loc="left", pad=6)

# ------------------------------------------------------------------------------
# The Overview: both methods on one plot, one of them examined by a click
# ------------------------------------------------------------------------------
EQUATION = r"$y' = {-}\lambda\,y,\qquad y(0) = 1,\qquad 0 \leq t \leq 4$"
EQUATION_SHORT = r"$y' = {-}\lambda\,y,\qquad y(0) = 1$"       # a narrow figure: the interval is in the caption and the axis
WIDE = 950                                  # pixels: the figure that holds the whole equation beside the view's alert
FADED = 0.16                                # the method that is not examined stays on the plot, without competing
PREVIEW = 0.55                              # ... and answers the mouse that is over it
CLICKABLE = ("legend", "point", "curve")    # what a press on the plot takes as "examine this method"

def draw_equation(figure, left: float) -> None:
    """The equation being solved, large, above the plot: it is what every number of the laboratory refers to."""
    width, height = figure.get_figwidth() * figure.dpi, figure.get_figheight() * figure.dpi
    wide = width >= WIDE
    figure.text(left / width, 1 - 8 / height, EQUATION if wide else EQUATION_SHORT, color=WHITE, fontsize=17 if wide else 15,
                ha="left", va="top")

def near_curve(ax, r: Run, event, radius: float = 10.0) -> bool:
    """Whether the mouse is within `radius` pixels of a segment joining two computed values of the run."""
    count = r.finite
    if count < 2:
        return False
    xy = ax.transData.transform(np.column_stack([r.times[:count], r.values[:count]]))
    start, end = xy[:-1], xy[1:]
    along = end - start
    length = (along ** 2).sum(axis=1)
    mouse = np.array([event.x, event.y], dtype=float)
    with np.errstate(all="ignore"):
        position = np.clip(np.where(length > 0, ((mouse - start) * along).sum(axis=1) / np.where(length > 0, length, 1.0), 0.0), 0.0, 1.0)
        distance = np.hypot(*(start + position[:, None] * along - mouse).T)
    distance[~np.isfinite(distance)] = np.inf
    return bool(distance.min() <= radius)

@dataclass(frozen=True)
class EvolutionState:
    runs: tuple[Run, ...]                   # Euler and RK4: both are always on the plot
    focus: str                              # the method examined, or "" while both are read together
    selected: Run                           # the run of the method examined (Euler's while both are read)
    inspect: bool
    watch: int                              # the step examined
    stage: int                              # 1 to 4, or RESULT
    window: tuple[float, float]
    fit: bool
    marks: tuple[tuple[str, tuple[tuple[float, float], ...]], ...]   # per active method, where it leaves the window

    @property
    def method(self) -> str:
        return self.selected.method

    @property
    def both(self) -> bool:
        return not self.focus

    @property
    def active(self) -> tuple[Run, ...]:
        """The runs the window, the marks, the alert and the strip speak about: the one examined, or both."""
        return tuple(r for r in self.runs if self.focus in ("", r.method))

    @property
    def clipped(self) -> bool:
        return any(points for _, points in self.marks)

class EvolutionLab(Lab):
    """y' = -lambda y by Euler and RK4 on one plot: the step and the rate on sliders, one method examined by a click."""

    def __init__(self):
        def inspecting(settings: dict) -> bool:
            return settings["inspect"]
        self.controls = (
            Control("N", get_text("lab.ode.step"), STEPS, STEPS.index(8), show=self.step_text, width=170,
                    ends=(get_text("lab.ode.step.smaller"), get_text("lab.ode.step.larger")), tip=get_text("lab.ode.step_tip")),
            Control("rate", get_text("lab.ode.rate"), RATES, RATES.index(1.0), show=lambda rate: f"λ = {rate:g}", width=150,
                    tip=get_text("lab.ode.rate_tip"), alone=True),          # the controls of the examined step start a new line
            Control("watch", get_text("lab.ode.watch"), tuple(range(max(STEPS))), 0, show=lambda n: f"n = {n}", width=220,
                    visible=inspecting, tip=get_text("lab.ode.watch_tip")),
            Control("stage", get_text("lab.ode.stage"), (1, 2, 3, 4, RESULT), 4,
                    names=("k₁", "k₂", "k₃", "k₄", get_text("lab.ode.stage.result")),
                    visible=lambda s: s["inspect"] and (s["focus"] or "euler") == "rk4", tip=get_text("lab.ode.stage_tip")))
        self.actions = (
            page_link(),
            Action("inspect", get_text("lab.ode.inspect"), get_text("lab.ode.inspect_tip"), toggle=True),
            Action("accuracy", get_text("lab.ode.preset.accuracy"), get_text("lab.ode.preset.accuracy_tip"), quiet=True),
            Action("stability", get_text("lab.ode.preset.stability"), get_text("lab.ode.preset.stability_tip"), quiet=True),
            Action("fit", get_text("lab.ode.fit"), get_text("lab.ode.fit_tip"), toggle=True, quiet=True))
        self.data = {"focus": "", "inspect": False, "fit": False, "moment": 0.25}
        self.tip = get_text("lab.ode.figure_tip")
        self.height = 300

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 470

    @staticmethod
    def step_text(N: int) -> str:
        return f"h = {step_size(N)}  ·  N = {N}"

    # ------------------------------------------------------------------ settings
    @staticmethod
    def watching(settings: dict, moment: float) -> dict:
        """The settings examining the step that holds the instant `moment`: the mesh may change, the instant stays."""
        N = settings["N"]
        n = min(max(int(moment * N / T_END), 0), N - 1)
        return settings | {"watch": n, "moment": moment}

    def adjust(self, settings: dict, key: str, old) -> dict:
        if key == "watch":                                          # the middle of the step chosen is the instant kept
            return settings | {"moment": (settings["watch"] + 0.5) * T_END / settings["N"]}
        if key == "N":
            return self.watching(settings, settings["moment"])
        return settings

    def limit(self, key: str, settings: dict) -> int | None:
        return settings["N"] - 1 if key == "watch" else None

    @staticmethod
    def topic(s: "EvolutionState") -> str:
        """The fundamentals page of what is on screen: the method examined, or, with both read together, what tells
        them apart."""
        return "stability" if s.both else {"euler": "euler", "rk4": "runge_kutta"}[s.method]

    def naming(self, key: str, s: "EvolutionState") -> str:
        return get_text(f"lab.ode.why.{self.topic(s)}") if key == LINK else ""

    def link(self, key: str, s: "EvolutionState") -> str:
        return self.topic(s) if key == LINK else ""

    def act(self, key: str, s: EvolutionState, settings: dict) -> dict:
        if key == "accuracy":
            return self.watching(settings | {"rate": 1.0, "N": 8}, settings["moment"])
        if key == "stability":
            return self.watching(settings | {"rate": 4.0, "N": 6}, settings["moment"])
        if key == "fit":
            return settings | {"fit": not settings["fit"]}
        if key == "inspect":                                        # a step belongs to one method: Euler, when none was chosen
            on = not settings["inspect"]
            return settings | {"inspect": on, "focus": (settings["focus"] or "euler") if on else settings["focus"]}
        return settings

    # ------------------------------------------------------------------ state
    def state(self, settings: dict) -> EvolutionState:
        rate, N = settings["rate"], settings["N"]
        runs = tuple(run(method, rate, N) for method in METHODS)
        focus = settings["focus"] or ("euler" if settings["inspect"] else "")
        selected = next(r for r in runs if r.method == (focus or METHODS[0]))
        active = tuple(r for r in runs if focus in ("", r.method))
        if settings["fit"]:
            window = fitted([y for r in active for y in r.values[:r.finite]] + [0.0, 1.0])
        else:
            window = Y_WINDOW
        marks = tuple((r.method, beyond(r.times[:r.finite], r.values[:r.finite], *window)) for r in active)
        return EvolutionState(runs, focus, selected, settings["inspect"], min(settings["watch"], N - 1), settings["stage"], window,
                              settings["fit"], marks)

    # ------------------------------------------------------------------ figure
    def draw(self, figure, s: EvolutionState, hovered) -> None:
        top = 56 if s.inspect else 44                               # room for the equation, and the view's alert at the right
        if s.inspect:
            main, detail = lab_axes(figure, panels(figure, share=0.6, top=top, bottom=34, left=52, right=14), CARD)
        else:
            (main,) = lab_axes(figure, (box(figure, top=top, bottom=34, left=52, right=14),), CARD)
            detail = None
        draw_equation(figure, 52)
        r = s.selected
        pointed = hovered[1] if isinstance(hovered, tuple) and hovered[0] in ("legend", "curve") else None
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        draw_reference(main, r.rate, 0.0, T_END, get_text("lab.ode.legend.reference"))
        for shown in s.runs:
            label = get_text("lab.ode.legend.method", method=method_name(shown.method))
            if shown in s.active:
                draw_run(main, shown, label, 3.0 if pointed == shown.method else 2.0)
            else:                                                   # present, and clickable: it answers the mouse
                draw_run(main, shown, label, 2.0, PREVIEW if pointed == shown.method else FADED)
        if s.inspect:                                               # the step examined, marked on the trajectory
            t0, t1 = r.times[s.watch], r.times[s.watch + 1]
            main.axvspan(t0, t1, color=WHITE, alpha=0.07, linewidth=0, zorder=1)
            if s.watch + 1 < r.finite:
                main.plot([t0, t1], [r.values[s.watch], r.values[s.watch + 1]], color=WHITE, linewidth=3.6, alpha=0.5, zorder=4,
                          solid_capstyle="round")
        if isinstance(hovered, tuple) and hovered[0] == "point":
            near = next(shown for shown in s.runs if shown.method == hovered[1])
            n = hovered[2]
            main.scatter([near.times[n]], [near.values[n]], s=200, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=9)
            text = get_text("lab.ode.hover.point", n=n, t=f"{near.times[n]:.4g}", y=value(near.values[n]),
                            exact=value(exact(near.rate, near.times[n])), error=value(near.errors[n], 3))
            right = near.times[n] > 0.6 * T_END
            main.annotate(text, (near.times[n], near.values[n]), xytext=(-12 if right else 12, 14), textcoords="offset points",
                          color=WHITE, fontsize=9.5, ha="right" if right else "left", linespacing=1.4, zorder=10, bbox=HOVER_BOX)
        main.set_xlim(*T_WINDOW)
        main.set_ylim(*s.window)
        main.set_xlabel("t", color=GREY, fontsize=10, labelpad=1)
        for method, marks in s.marks:
            mark_clipping(main, marks, *s.window, COLORS[method])
        legend(main, "upper right")                                 # a decaying curve leaves the upper right of the plot empty
        key = main.get_legend()
        if key is not None and s.focus:                             # the name of the method left aside fades with its curve
            for shown, text, line in zip(s.runs, key.get_texts()[1:], key.get_lines()[1:]):
                if shown not in s.active:
                    faded = PREVIEW if pointed == shown.method else FADED + 0.2
                    text.set_alpha(faded)
                    line.set_alpha(faded)
        if detail is not None:
            t0, t1 = r.times[s.watch], r.times[s.watch + 1]
            title = get_text("lab.ode.step.title", n=s.watch, start=f"{t0:.4g}", end=f"{t1:.4g}")
            draw_step(detail, r, s.watch, s.stage, title, hovered[1] if isinstance(hovered, tuple) and hovered[0] == "stage" else None)

    # ------------------------------------------------------------------ mouse and keys
    @staticmethod
    def legend_entry(figure, event) -> str | None:
        """
        The method whose legend entry is under the mouse. The legend is a column of equal rows (reference, Euler, RK4), so
        its extent, which matplotlib knows before the figure is drawn, tells the row; the positions of its texts do not.
        """
        key = figure.axes[0].get_legend()
        if key is None or getattr(event, "x", None) is None:
            return None
        area = key.get_window_extent(figure.canvas.get_renderer())
        rows = len(key.get_texts())
        if not area.contains(event.x, event.y) or rows <= len(METHODS):
            return None
        row = int((area.y1 - event.y) / (area.height / rows))           # counted from the top
        return METHODS[row - 1] if 1 <= row <= len(METHODS) else None

    def hit(self, figure, s: EvolutionState, event):
        if not figure.axes or event is None:
            return None
        main = figure.axes[0]
        if event.inaxes is main:
            entry = self.legend_entry(figure, event)
            if entry is not None:
                return ("legend", entry)
            for r in s.active:
                n = nearest(main, list(zip(r.times[:r.finite], r.values[:r.finite])), event, radius=13)
                if n is not None:
                    return ("point", r.method, n)
            for r in sorted(s.runs, key=lambda run_: run_ not in s.active):
                if near_curve(main, r, event):
                    return ("curve", r.method)
            return None
        if s.inspect and len(figure.axes) > 1 and event.inaxes is figure.axes[1] and len(s.selected.stages[s.watch]) > 1:
            j = nearest(figure.axes[1], [(t, Y) for t, Y, _ in s.selected.stages[s.watch]], event, radius=15)
            return None if j is None else ("stage", j + 1)
        return None

    def clickable(self, hovered) -> bool:
        return isinstance(hovered, tuple) and hovered[0] in CLICKABLE

    def grab(self, figure, s: EvolutionState, event):
        """
        A press on a curve or on a name of the legend examines that method (again on the one examined: back to both, unless
        a step is being examined); on the trajectory examined, with the inspector open, it chooses the step under it; on an
        evaluation state, its stage; on the empty plot, back to both.
        """
        if not figure.axes or event is None:
            return None
        chosen = self.hit(figure, s, event)
        if isinstance(chosen, tuple) and chosen[0] in CLICKABLE:
            method = chosen[1]
            if not s.inspect:
                return ("focus", "" if method == s.focus else method)
            if method != s.focus:
                return ("focus", method)
            if chosen[0] == "legend":
                return None
        if isinstance(chosen, tuple) and chosen[0] == "stage":
            return chosen
        if event.inaxes is figure.axes[0] and event.xdata is not None:
            if s.inspect and 0.0 <= event.xdata <= T_END:
                return "interval"
            if not s.inspect and s.focus:
                return ("focus", "")
        return None

    def drag(self, figure, s: EvolutionState, handle, event, settings: dict) -> dict | None:
        if handle == "interval":
            if event.inaxes is not figure.axes[0] or event.xdata is None:
                return None
            n = min(max(int(event.xdata / s.selected.h), 0), s.selected.N - 1)
            moved = settings | {"watch": n, "moment": (n + 0.5) * s.selected.h}
        elif handle[0] == "focus":
            moved = settings | {"focus": handle[1]}
        else:
            moved = settings | {"stage": handle[1]}
        return moved if moved != settings else None

    def press(self, key: str, s: EvolutionState, settings: dict) -> dict | None:
        """Left and right: the step examined, or the step size when no step is examined; up and down: the rate."""
        forward = 1 if key in ("up", "right") else -1
        if key in ("up", "down"):
            i = min(max(RATES.index(settings["rate"]) + forward, 0), len(RATES) - 1)
            return settings | {"rate": RATES[i]}
        if s.inspect:
            n = min(max(s.watch + forward, 0), s.selected.N - 1)
            return settings | {"watch": n, "moment": (n + 0.5) * s.selected.h}
        i = min(max(STEPS.index(settings["N"]) + forward, 0), len(STEPS) - 1)
        return self.watching(settings | {"N": STEPS[i]}, settings["moment"])

    # ------------------------------------------------------------------ what to read
    @staticmethod
    def error_metric(r: Run, title: str, color: str = "", detail: str = "") -> Metric:
        return Metric(title, sci(r.error, 3), "accent", get_text("lab.ode.metric.error_tip"), color, detail)

    @staticmethod
    def count_text(r: Run) -> str:
        return get_text("lab.ode.metric.count", each=len(r.stages[0]), steps=r.N)

    def metrics(self, s: EvolutionState) -> list[Metric]:
        r = s.selected
        if s.both:                                                  # the same step: each method's error, then its behaviour
            errors = [self.error_metric(shown, get_text("lab.ode.metric.error_of", method=method_name(shown.method)), COLORS[shown.method],
                                        get_text("lab.ode.metric.evaluations_of", count=shown.evaluations)) for shown in s.runs]
            behaviours = [Metric(get_text("lab.ode.metric.behaviour_of", method=method_name(shown.method)),
                                 get_text(f"lab.ode.behaviour.{shown.behaviour}"), behaviour_kind(shown.behaviour),
                                 get_text("lab.ode.metric.behaviour_tip"), COLORS[shown.method], f"R = {value(shown.factor)}")
                          for shown in s.runs]
            return errors + behaviours
        if s.inspect:
            return self.step_metrics(s)
        return [self.error_metric(r, get_text("lab.ode.metric.error")),
                Metric(get_text("lab.ode.metric.evaluations"), str(r.evaluations), tip=get_text("lab.ode.metric.evaluations_tip"),
                       detail=self.count_text(r)),
                Metric(get_text("lab.ode.metric.behaviour"), get_text(f"lab.ode.behaviour.{r.behaviour}"), behaviour_kind(r.behaviour),
                       get_text("lab.ode.metric.behaviour_tip"), detail=f"λh = {r.q:.4g},  R = {value(r.factor)}")]

    def step_metrics(self, s: EvolutionState) -> list[Metric]:
        r, n = s.selected, s.watch
        stages = r.stages[n]
        start = Metric(get_text("lab.ode.metric.state"), f"y<sub>n</sub> = {value(r.values[n])}", tip=get_text("lab.ode.metric.state_tip"),
                       detail=f"t<sub>n</sub> = {r.times[n]:.4g}")
        result = Metric(get_text("lab.ode.metric.result"), f"y<sub>n+1</sub> = {value(r.values[n + 1])}", "accent",
                        get_text("lab.ode.metric.result_tip"), detail=f"t<sub>n+1</sub> = {r.times[n + 1]:.4g}")
        if len(stages) == 1:
            slope = Metric(get_text("lab.ode.metric.slope"), f"k<sub>1</sub> = {value(stages[0][2])}",
                           tip=get_text("lab.ode.metric.slope_tip"), detail="F(t<sub>n</sub>, y<sub>n</sub>)")
            return [start, slope, result]
        if s.stage >= RESULT:
            combined = (r.values[n + 1] - r.values[n]) / r.h
            return [start, Metric(get_text("lab.ode.metric.combined"), value(combined), tip=get_text("lab.ode.metric.combined_tip"),
                                  detail="(k<sub>1</sub> + 2k<sub>2</sub> + 2k<sub>3</sub> + k<sub>4</sub>)/6"),
                    result, Metric(get_text("lab.ode.metric.last_state"), value(stages[3][1]), tip=get_text("lab.ode.metric.last_state_tip"),
                                   detail=get_text("lab.ode.metric.not_result"))]
        t, Y, k = stages[s.stage - 1]
        return [start, Metric(get_text("lab.ode.metric.evaluated_at"), f"Y = {value(Y)}", tip=get_text("lab.ode.metric.evaluated_at_tip"),
                              detail=f"t = {t:.4g}"),
                Metric(get_text("lab.ode.metric.slope"), f"k<sub>{s.stage}</sub> = {value(k)}", "accent",
                       get_text("lab.ode.metric.slope_tip"), detail="F(t, Y)")]

    @staticmethod
    def each_note(r: Run) -> str:
        """What one method does on this plot, when it is worth a sentence (both methods are read together)."""
        if r.behaviour != "decay":
            return get_text(f"lab.ode.note.each.{r.behaviour}", method=method_name(r.method))
        if r.error >= FAR:
            return get_text("lab.ode.note.each.far", method=method_name(r.method))
        return ""

    def note(self, s: EvolutionState) -> str:
        r = s.selected
        if s.inspect:
            if len(r.stages[s.watch]) == 1:
                return get_text("lab.ode.note.step.euler")
            return get_text(f"lab.ode.note.step.{'result' if s.stage >= RESULT else s.stage}")
        if s.both:
            sentences = [sentence for sentence in (self.each_note(shown) for shown in s.runs) if sentence]
            if not sentences:
                return get_text("lab.ode.note.compare")
            far = any(shown.behaviour == "decay" and shown.error >= FAR for shown in s.runs)
            return " ".join(sentences + ([get_text("lab.ode.note.each.far_end")] if far else []))
        if r.behaviour != "decay":
            return get_text(f"lab.ode.note.{r.behaviour}")
        if r.error >= FAR:
            return get_text("lab.ode.note.far")
        return get_text(f"lab.ode.note.{r.method}")

    def caption(self, s: EvolutionState) -> str:
        return get_text("lab.ode.caption.inspect" if s.inspect else "lab.ode.caption")

    def alert(self, s: EvolutionState) -> str:
        broken = next((r for r in s.active if not r.complete), None)
        if broken is not None:
            return get_text("lab.ode.alert.overflow", method=method_name(broken.method), n=broken.finite)
        return get_text("lab.ode.alert.outside") if s.clipped else ""

    def notice(self, s: EvolutionState) -> str:
        return get_text("lab.ode.notice.fitted") if s.fit else ""
