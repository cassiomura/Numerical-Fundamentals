# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: ode_fea.py
# ==============================================================================
"""
The "FEA application" page of the Ordinary differential equations chapter: what an integrator does to one vibration
mode, computed by the app. No product is imitated.

After the spatial discretization, M u'' + C u' + K u = f(t) is a system of evolution in time. Without damping or load,
each of its modes obeys u'' + omega^2 u = 0. With v = u' it is the first-order system

    u' = v,    v' = -omega^2 u,    u(0) = 1,  v(0) = 0,        exact: u = cos(omega t), v = -omega sin(omega t)

integrated here by the chapter's general cores on the vector state (u, v), with omega = 1 (time in units of 1/omega),
over the largest whole number of steps that fits in three periods. Two measures, both from the computed states:

- amplitude a_n = sqrt(u_n^2 + (v_n / omega)^2), exactly 1 for the solution; its ratio between two steps is |R(i h omega)|;
- phase: in the plane (u, -v/omega) the exact state turns by h omega at every step. The angle the numerical state turns
  at each step is taken on the branch nearest to h omega; their sum minus omega t_N is the phase error at t_N.
"""
import math
from dataclasses import dataclass
from functools import cache

import numpy as np

from numerical_fundamentals import ode
from numerical_fundamentals.explorers.base import Control
from numerical_fundamentals.explorers.lab import Action, Lab, Metric, fitted, lab_axes, legend, mark_clipping, outside
from numerical_fundamentals.explorers.least_squares import panels
from numerical_fundamentals.explorers.ode import COLORS, FACTORS, MARKERS, STEPPERS, marker_size, method_name, value
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import CARD, DARK_GREY, GREY, SLATE, WHITE

OMEGA = 1.0
PERIODS = 3
METHODS = ("euler", "rk4")
PRODUCTS = (0.05,) + tuple(round(0.1 * i, 1) for i in range(1, 31))     # h omega from 0.05 to 3
U_WINDOW = (-2.8, 2.8)
SAMPLES = 361
AT_UNITY = 1e-12
LOSS = 0.01                                 # an amplitude 1% away from 1, or a phase 0.1 rad away, reads "not faithful"
DRIFT = 0.1

def oscillator(omega: float):
    """F(t, y) for y = (u, v): u' = v, v' = -omega^2 u. With a mass matrix, v' would come from solving M v' = f - C v - K u."""
    def F(t, y):
        return np.array([y[1], -omega ** 2 * y[0]])
    return F

@dataclass(frozen=True)
class Swing:
    method: str
    product: float                          # h omega
    h: float
    times: tuple[float, ...]
    u: tuple[float, ...]
    v: tuple[float, ...]
    turned: float                           # the angle the numerical state turned from t = 0 to t_N
    evaluations: int
    factor: complex                         # R(i h omega) of the method

    @property
    def N(self) -> int:
        return len(self.times) - 1

    @property
    def amplitudes(self) -> tuple[float, ...]:
        return tuple(math.hypot(u, v / OMEGA) for u, v in zip(self.u, self.v))

    @property
    def amplitude(self) -> float:
        """The amplitude at t_N: exactly 1 for the solution."""
        return self.amplitudes[-1]

    @property
    def growth(self) -> float:
        """The factor one step multiplies the amplitude by, measured on the first step."""
        return self.amplitudes[1] / self.amplitudes[0]

    @property
    def phase_error(self) -> float:
        return self.turned - OMEGA * self.times[-1]

    @property
    def stable(self) -> bool:
        return abs(self.factor) <= 1 + AT_UNITY

@cache
def swing(method: str, product: float) -> Swing:
    h = product / OMEGA
    N = max(int(PERIODS * 2 * math.pi / OMEGA / h), 1)
    with np.errstate(over="ignore", invalid="ignore"):
        solution, stages = ode.march(STEPPERS[method], oscillator(OMEGA), 0.0, N * h, [1.0, 0.0], N)
    u = tuple(float(y[0]) for _, y in solution)
    v = tuple(float(y[1]) for _, y in solution)
    turned = 0.0
    for n in range(N):                      # in the plane (u, -v/omega) the exact state turns by h omega per step
        x0, y0, x1, y1 = u[n], -v[n] / OMEGA, u[n + 1], -v[n + 1] / OMEGA
        angle = math.atan2(x0 * y1 - y0 * x1, x0 * x1 + y0 * y1)
        turned += angle + 2 * math.pi * round((product - angle) / (2 * math.pi))
    return Swing(method, product, h, tuple(float(t) for t, _ in solution), u, v, turned, sum(len(step) for step in stages),
                 complex(FACTORS[method](1j * product)))

@dataclass(frozen=True)
class OscillatorState:
    swing: Swing
    window: tuple[float, float]
    fit: bool
    marks: tuple[tuple[float, float], ...]

class OscillatorLab(Lab):
    """One undamped mode by Euler or RK4: growth, amplitude and phase against the product h omega."""

    def __init__(self):
        self.controls = (
            Control("method", "", METHODS, 0, names=tuple(method_name(m) for m in METHODS)),
            Control("product", get_text("lab.osc.product"), PRODUCTS, PRODUCTS.index(0.1), show=lambda p: f"hω = {p:g}", width=300,
                    tip=get_text("lab.osc.product_tip")))
        self.actions = (Action("fit", get_text("lab.ode.fit"), get_text("lab.ode.fit_tip"), toggle=True),)
        self.data = {"fit": False}
        self.height = 340

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 560

    def state(self, settings: dict) -> OscillatorState:
        s = swing(settings["method"], settings["product"])
        window = U_WINDOW
        if settings["fit"]:
            low, high = fitted(list(s.u) + [v / OMEGA for v in s.v] + [-1.0, 1.0])
            reach = max(-low, high)
            window = (-reach, reach)
        return OscillatorState(s, window, settings["fit"], tuple(outside(s.times, s.u, *window)))

    def draw(self, figure, state: OscillatorState, hovered) -> None:
        s = state.swing
        main, plane = lab_axes(figure, panels(figure, share=0.66, top=44, bottom=38, left=52, right=14), CARD)
        color = COLORS[s.method]
        end = s.times[-1]
        ts = [end * i / (SAMPLES - 1) for i in range(SAMPLES)]
        main.axhline(0, color=DARK_GREY, linewidth=0.8)
        main.plot(ts, [math.cos(OMEGA * t) for t in ts], color=SLATE, linewidth=3.2, zorder=2, label=get_text("lab.osc.legend.exact"))
        main.plot(s.times, s.u, color=color, linewidth=1.8, marker=MARKERS[s.method], markersize=marker_size(s.N // 3),
                  markeredgecolor=CARD, markeredgewidth=0.7, zorder=5, label=get_text("lab.ode.legend.method", method=method_name(s.method)))
        main.set_xlim(-0.03 * end, 1.03 * end)
        main.set_ylim(*state.window)
        main.set_xlabel("ωt", color=GREY, fontsize=10, labelpad=1)
        main.set_title(get_text("lab.osc.title.history"), color=GREY, fontsize=9.5, loc="left", pad=6)
        mark_clipping(main, state.marks, *state.window, color)
        legend(main, "lower left")
        circle = [2 * math.pi * i / 180 for i in range(181)]
        plane.axhline(0, color=DARK_GREY, linewidth=0.8)
        plane.axvline(0, color=DARK_GREY, linewidth=0.8)
        plane.plot([math.cos(a) for a in circle], [math.sin(a) for a in circle], color=SLATE, linewidth=3.0, zorder=2)
        plane.plot(s.u, [v / OMEGA for v in s.v], color=color, linewidth=1.3, marker=MARKERS[s.method], markersize=marker_size(s.N // 3) - 1,
                   markeredgecolor=CARD, markeredgewidth=0.6, zorder=5)
        plane.scatter([s.u[0]], [s.v[0] / OMEGA], s=70, facecolors=CARD, edgecolors=WHITE, linewidths=1.6, zorder=7)
        plane.set_xlim(*state.window)
        plane.set_ylim(*state.window)
        plane.set_aspect("equal", adjustable="box")
        plane.set_xlabel("u", color=GREY, fontsize=10, labelpad=1)
        plane.set_title(get_text("lab.osc.title.plane"), color=GREY, fontsize=9.5, loc="left", pad=6)

    def press(self, key: str, state: OscillatorState, settings: dict) -> dict | None:
        if key in ("up", "down"):
            return None
        i = min(max(PRODUCTS.index(settings["product"]) + (1 if key == "right" else -1), 0), len(PRODUCTS) - 1)
        return settings | {"product": PRODUCTS[i]}

    def metrics(self, state: OscillatorState) -> list[Metric]:
        s = state.swing
        faithful = abs(s.amplitude - 1) < LOSS
        late = abs(s.phase_error) >= DRIFT
        return [Metric(get_text("lab.osc.metric.per_period"), f"{2 * math.pi / s.product:.1f}", tip=get_text("lab.osc.metric.per_period_tip"),
                       detail=get_text("lab.osc.metric.steps", steps=s.N, end=f"{s.times[-1]:.2f}")),
                Metric(get_text("lab.osc.metric.amplitude"), value(s.amplitude), "plain" if faithful else "error" if not s.stable else "warning",
                       get_text("lab.osc.metric.amplitude_tip"), detail=get_text("lab.osc.metric.growth", factor=f"{s.growth:.5f}")),
                Metric(get_text("lab.osc.metric.phase"), value(s.phase_error, 3) + " rad", "warning" if late else "plain",
                       get_text("lab.osc.metric.phase_tip"),
                       detail=get_text("lab.osc.metric.of_period", share=f"{100 * s.phase_error / (2 * math.pi):.1f}".replace("-", "−"))),
                Metric(get_text("lab.ode.metric.evaluations"), str(s.evaluations), tip=get_text("lab.ode.metric.evaluations_tip"))]

    def note(self, state: OscillatorState) -> str:
        s = state.swing
        if s.method == "euler":
            return get_text("lab.osc.note.euler", factor=f"{s.growth:.4f}")
        if not s.stable:
            return get_text("lab.osc.note.rk4_unstable", limit=f"{2 * math.sqrt(2):.3f}")
        if abs(s.amplitude - 1) >= LOSS or abs(s.phase_error) >= DRIFT:
            return get_text("lab.osc.note.rk4_inexact", loss=f"{100 * (1 - s.amplitude):.1f}", phase=value(s.phase_error, 2))
        return get_text("lab.osc.note.rk4_faithful")

    def caption(self, state: OscillatorState) -> str:
        return get_text("lab.osc.caption")

    def alert(self, state: OscillatorState) -> str:
        return get_text("lab.ode.alert.outside") if state.marks else ""

    def notice(self, state: OscillatorState) -> str:
        return get_text("lab.ode.notice.fitted") if state.fit else ""
