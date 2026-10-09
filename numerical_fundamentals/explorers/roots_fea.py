# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: roots_fea.py
# ==============================================================================
"""
The "FEA application" page of the Roots chapter: Newton's method as a nonlinear static analysis uses it, on the
smallest structure that needs it, computed by the app. No product is imitated.

A shallow two-bar truss: supports 2a = 2 m apart, apex h = 100 mm above them, steel bars E = 200 GPa, A = 500 mm^2,
linear elastic material with the strain (L - L0)/L0 and large rotations (a geometric nonlinearity). A vertical load
P = 30 kN pushes the apex down; the one unknown is its deflection w (downwards). With L = sqrt(a^2 + (h - w)^2):

    internal force    f_int(w) = 2 E A (h - w) (1/L - 1/L0)
    tangent           K_T(w) = d f_int / dw = 2 E A ((h - w)^2 / L^3 - 1/L + 1/L0)
    residual          R(w) = P_i - f_int(w)

The load is applied in n equal increments P_i = i P/n; in each one the chapter's cores drive |R| below 10^-6 P from
the previous equilibrium: newton_iteration (K_T updated at every iteration: Newton-Raphson) or fixed_point_iteration
with phi(w) = w + R(w)/K_frozen (K_T computed once, at the start of the increment: modified Newton). The limit load,
where K_T = 0, has a closed form: L^3 = a^2 L0. Forces in N and lengths in mm inside, kN and mm on the screen.
"""
import math
from dataclasses import dataclass

from numerical_fundamentals import roots
from numerical_fundamentals.explorers.base import Control, sci
from numerical_fundamentals.explorers.integration import short
from numerical_fundamentals.explorers.lab import Lab, Metric, box, fitted, lab_axes, legend
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, RED, SLATE, TEAL

E = 200e3                                   # N/mm^2 (200 GPa)
AREA = 500.0                                # mm^2
HALF_SPAN = 1000.0                          # mm
RISE = 100.0                                # mm
LOAD = 30e3                                 # N
RELATIVE_TOLERANCE = 1e-6                   # |R| < 10^-6 P
LIMIT = 50                                  # iterations per increment (the cores' default)
L0 = math.hypot(HALF_SPAN, RISE)
INCREMENTS = (1, 2, 4, 8)
TANGENTS = ("updated", "frozen")
COLORS = {"updated": BLUE, "frozen": GOLD}  # Newton's colour, and the fixed point's: a frozen tangent is one
CURVE_SAMPLES = 401

def length(w: float) -> float:
    return math.hypot(HALF_SPAN, RISE - w)

def internal_force(w: float) -> float:
    return 2 * E * AREA * (RISE - w) * (1 / length(w) - 1 / L0)

def tangent_stiffness(w: float) -> float:
    L = length(w)
    return 2 * E * AREA * ((RISE - w) ** 2 / L ** 3 - 1 / L + 1 / L0)

def limit_point() -> tuple[float, float]:
    """(w, P) where K_T = 0: L^3 = a^2 L0 gives L, then h - w = sqrt(L^2 - a^2)."""
    L = (HALF_SPAN ** 2 * L0) ** (1 / 3)
    w = RISE - math.sqrt(L * L - HALF_SPAN ** 2)
    return w, internal_force(w)

@dataclass(frozen=True)
class Increment:
    load: float                             # P_i, N
    iterates: tuple[float, ...]             # w from the previous equilibrium to this one, mm
    residuals: tuple[float, ...]            # |R(w)|, N
    stiffness: tuple[float, ...]            # the K used by each iteration (N/mm)

    @property
    def iterations(self) -> int:
        return len(self.iterates) - 1

    @property
    def converged(self) -> bool:
        return self.residuals[-1] < RELATIVE_TOLERANCE * LOAD

def solve_increment(load: float, start: float, tangent: str) -> Increment:
    """The equilibrium at P_i from the previous one, by the chapter's cores."""
    def residual(w: float) -> float:
        return internal_force(w) - load

    tolerance = RELATIVE_TOLERANCE * LOAD
    if tangent == "updated":
        iterates = roots.newton_iteration(residual, tangent_stiffness, start, tolerance, LIMIT)
        used = tuple(tangent_stiffness(w) for w in iterates[:-1])
    else:
        frozen = tangent_stiffness(start)

        def phi(w: float) -> float:
            return w - residual(w) / frozen
        iterates = roots.fixed_point_iteration(phi, residual, start, tolerance, LIMIT)
        used = (frozen,) * (len(iterates) - 1)
    return Increment(load, tuple(iterates), tuple(abs(residual(w)) for w in iterates), used)

def solve(tangent: str, count: int) -> tuple[Increment, ...]:
    increments, w = [], 0.0
    for i in range(1, count + 1):
        step = solve_increment(LOAD * i / count, w, tangent)
        increments.append(step)
        w = step.iterates[-1]
    return tuple(increments)

def factorizations(tangent: str, increments: tuple[Increment, ...]) -> int:
    """Updated: one new K_T per iteration; frozen: one per increment."""
    if tangent == "updated":
        return sum(step.iterations for step in increments)
    return sum(1 for step in increments if step.iterations)

@dataclass(frozen=True)
class TrussState:
    tangent: str
    count: int
    increments: tuple[Increment, ...]
    ws: tuple[float, ...]                   # drawing samples of the path
    forces: tuple[float, ...]

    @property
    def iterations(self) -> int:
        return sum(step.iterations for step in self.increments)

    @property
    def deflection(self) -> float:
        return self.increments[-1].iterates[-1]

class TrussLab(Lab):
    """The load in increments; in each one, Newton iterations with the tangent updated or frozen."""

    def __init__(self):
        self.controls = (
            Control("tangent", get_text("lab.truss.tangent"), TANGENTS, 0, names=tuple(get_text(f"lab.truss.tangent.{t}") for t in TANGENTS),
                    tip=get_text("lab.truss.tangent_tip")),
            Control("increments", get_text("lab.truss.increments"), INCREMENTS, 0, names=tuple(str(n) for n in INCREMENTS),
                    tip=get_text("lab.truss.increments_tip")))
        self.height = 330
        w_limit, _p = limit_point()
        top = 1.35 * w_limit
        self.ws = tuple(top * i / (CURVE_SAMPLES - 1) for i in range(CURVE_SAMPLES))
        self.forces = tuple(internal_force(w) for w in self.ws)

    def height_for(self, width: int) -> int:
        return self.height if width >= 760 else 2 * 240

    def state(self, settings: dict) -> TrussState:
        tangent, count = settings["tangent"], settings["increments"]
        return TrussState(tangent, count, solve(tangent, count), self.ws, self.forces)

    def draw(self, figure, s: TrussState, hovered) -> None:
        width = figure.get_figwidth() * figure.dpi
        if width >= 760:
            left, low, total, height = box(figure, top=20, bottom=40, left=60, right=14)
            gap = 74 / width
            wide = (total - gap) * 0.55
            boxes = [(left, low, wide, height), (left + wide + gap, low, total - gap - wide, height)]
        else:
            boxes = [box(figure, top=20, bottom=40, left=60, right=14, gap=60, share=0.5),
                     box(figure, top=20, bottom=40, left=60, right=14, gap=60, share=0.5, lower=True)]
        path, history = lab_axes(figure, boxes, CARD)
        color = COLORS[s.tangent]
        w_limit, p_limit = limit_point()
        path.plot(s.ws, [f / 1e3 for f in s.forces], color=SLATE, linewidth=2.8, zorder=3, label=get_text("lab.truss.legend.path"))
        path.scatter([w_limit], [p_limit / 1e3], s=40, facecolors="none", edgecolors=GREY, linewidths=1.2, zorder=4)
        path.text(w_limit, p_limit / 1e3 * 1.04, get_text("lab.truss.limit_mark", p=f"{p_limit / 1e3:.1f}"), color=GREY, fontsize=8.5,
                  ha="center", va="bottom")
        for step in s.increments:
            level = step.load / 1e3
            path.axhline(level, color=DARK_GREY, linewidth=0.8, linestyle=(0, (3, 3)), zorder=1)
            for j in range(step.iterations):
                w, w_next = step.iterates[j], step.iterates[j + 1]
                path.plot([w, w_next], [internal_force(w) / 1e3, level], color=color, linewidth=1.3, zorder=5)
                path.plot([w_next, w_next], [level, internal_force(w_next) / 1e3], color=color, linewidth=0.9,
                          linestyle=(0, (2, 2)), zorder=4)
            path.scatter([step.iterates[-1]], [internal_force(step.iterates[-1]) / 1e3], s=36, color=TEAL, edgecolors=CARD,
                         linewidths=1.0, zorder=7)
        path.set_xlim(0, s.ws[-1])
        path.set_ylim(0, fitted([f / 1e3 for f in s.forces] + [0.0], 0.1)[1])
        path.set_xlabel(get_text("lab.truss.axis_w"), color=GREY, fontsize=9)
        path.set_ylabel(get_text("lab.truss.axis_force"), color=GREY, fontsize=9)
        legend(path, "lower right")
        k, floor = 0, RELATIVE_TOLERANCE / 1e4
        for i, step in enumerate(s.increments):
            ks = list(range(k, k + len(step.residuals)))
            values = [max(r / LOAD, floor) for r in step.residuals]
            history.semilogy(ks, values, color=color, linewidth=1.5, marker="o", markersize=3.5, zorder=4)
            if i:
                history.axvline(k - 0.5, color=DARK_GREY, linewidth=0.8, zorder=1)
            k += len(step.residuals)
        history.axhline(RELATIVE_TOLERANCE, color=RED, linewidth=1.0, linestyle=(0, (5, 3)), zorder=2)
        history.text(0.02, RELATIVE_TOLERANCE / 1.8, get_text("lab.truss.tolerance"), transform=history.get_yaxis_transform(),
                     ha="left", va="top", color=RED, fontsize=8.5)
        history.set_xlim(-0.6, k - 0.4)
        history.set_ylim(floor / 2, 3.0)
        history.set_xlabel(get_text("lab.truss.axis_iterations"), color=GREY, fontsize=9)
        history.set_ylabel("|R| / P", color=GREY, fontsize=9)
        history.grid(True, which="major", axis="y", color=DARK_GREY, linewidth=0.5, alpha=0.5)

    def metrics(self, s: TrussState) -> list[Metric]:
        color = COLORS[s.tangent]
        counts = " + ".join(str(step.iterations) for step in s.increments)
        converged = all(step.converged for step in s.increments)
        w_limit, p_limit = limit_point()
        return [Metric(get_text("lab.truss.metric.iterations"), str(s.iterations), "accent", get_text("lab.truss.metric.iterations_tip"),
                       color, get_text("lab.truss.metric.per_increment", counts=counts), "ok" if converged else "warning"),
                Metric(get_text("lab.truss.metric.factorizations"), str(factorizations(s.tangent, s.increments)), "plain",
                       get_text("lab.truss.metric.factorizations_tip")),
                Metric(get_text("lab.truss.metric.deflection"), f"{s.deflection:.4f} mm", "plain", get_text("lab.truss.metric.deflection_tip"),
                       detail=get_text("lab.truss.metric.residual", r=sci(s.increments[-1].residuals[-1] / LOAD, 2))),
                Metric(get_text("lab.truss.metric.limit"), f"{p_limit / 1e3:.2f} kN", "plain", get_text("lab.truss.metric.limit_tip"),
                       detail=f"w = {w_limit:.2f} mm")]

    def note(self, s: TrussState) -> str:
        if s.tangent == "updated":
            return get_text("lab.truss.note.updated")
        first = s.increments[0]
        factor = 1 - tangent_stiffness(first.iterates[-1]) / first.stiffness[0] if first.stiffness else 0.0
        return get_text("lab.truss.note.frozen", factor=short(factor, 3))

    def caption(self, s: TrussState) -> str:
        return get_text("lab.truss.caption")
