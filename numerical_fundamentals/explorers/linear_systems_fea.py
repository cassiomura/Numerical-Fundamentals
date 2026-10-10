# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: linear_systems_fea.py
# ==============================================================================
"""
The "FEA application" page of the Linear systems chapter: the global system K u = F of the smallest structure that
shows what the chapter is about, computed by the app. No product is imitated.

A bar of four equal two-node elements along x (five nodes, one axial displacement each). Every element has the
stiffness k = EA/h and contributes k [[1, -1], [-1, 1]] to K; forces are in units of F and displacements in F/k. The
supports decide the matrix that is factored:

    left      node 1 held: its row and column leave the system; K is symmetric positive definite
    both      nodes 1 and 5 held
    none      nothing held: every row of K sums to zero, a rigid-body translation costs no energy, K is singular
    spring    node 1 on a spring k_s: positive definite for every k_s > 0 in exact arithmetic, and ill conditioned
              when k_s is small beside k (kappa_2 grows like k / k_s); below about 10^-16 k the spring disappears
              when it is added to k in double, and the matrix stored is the unsupported one

K is factored by Cholesky (linear_systems.cholesky, kept by explorers.linear_systems.Factors): another load case reuses
the factor, other supports are another matrix and another factorization. The reference displacements come from
statics, without any system: the axial force of each element is the sum of the loads on one side of it, and each
element stretches by its force over k.
"""
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import linear_systems
from numerical_fundamentals.explorers.base import Control
from numerical_fundamentals.explorers.integration import drawn, sub
from numerical_fundamentals.explorers.lab import LEGEND_INK, Lab, Metric, lab_axes
from numerical_fundamentals.explorers.linear_systems import (Grid, Sheet, cholesky_factors, column, num, quality, quality_text, split_boxes,
                                                             table, text_width)
from numerical_fundamentals.explorers.linear_systems_pages import cholesky_progress
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, RED, SLATE, TEAL, WHITE

ELEMENTS = 4
NODES = ELEMENTS + 1
SUPPORTS = ("left", "both", "none", "spring")
LOADS = {"tip": (0.0, 0.0, 0.0, 0.0, 1.0),                      # one force at the free end
         "spread": (0.125, 0.25, 0.25, 0.25, 0.125),            # a uniform load along the bar, as its nodal forces
         "balanced": (0.0, -1.0, 0.0, 1.0, 0.0)}                # two opposite forces: no resultant
SPRINGS = tuple(10.0 ** -e for e in range(0, 20, 2))            # k_s / k: 1, 10^-2, ..., 10^-18
STACK_WIDTH = 720
PANEL_HEIGHT = 250

def stiffness() -> np.ndarray:
    """K of the unsupported bar, assembled element by element (k = 1)."""
    K = np.zeros((NODES, NODES))
    for e in range(ELEMENTS):
        K[e:e + 2, e:e + 2] += np.array([[1.0, -1.0], [-1.0, 1.0]])
    return K

def free_nodes(supports: str) -> list[int]:
    held = {"left": [0], "both": [0, NODES - 1]}.get(supports, [])
    return [i for i in range(NODES) if i not in held]

def system(supports: str, spring: float, load: str) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """K and F of the unknown displacements, and the nodes they belong to."""
    K = stiffness()
    if supports == "spring":
        K[0, 0] += spring
    free = free_nodes(supports)
    return K[np.ix_(free, free)], np.array([LOADS[load][i] for i in free]), free

def statics(supports: str, spring: float, load: str) -> np.ndarray | None:
    """The nodal displacements from equilibrium alone (None without supports: no unique answer). The force of
    element e is the sum of the loads to its right (less the right reaction when both ends are held)."""
    forces = LOADS[load]
    axial = [sum(forces[e + 1:]) for e in range(ELEMENTS)]
    if supports == "none":
        return None
    if supports == "both":
        inner = [sum(forces[e + 1:NODES - 1]) for e in range(ELEMENTS)]
        reaction = sum(inner) / ELEMENTS
        axial = [value - reaction for value in inner]
    first = sum(forces) / spring if supports == "spring" else 0.0
    u = [first]
    for value in axial:
        u.append(u[-1] + value)
    return np.array(u)

@dataclass(frozen=True)
class BarState:
    supports: str
    spring: float
    load: str
    K: np.ndarray
    F: np.ndarray
    free: tuple[int, ...]
    failed: int | None                      # the column where Cholesky met a root of a number that is not positive
    radicand: float | None
    u: np.ndarray | None                    # every node, the held ones zero
    reference: np.ndarray | None
    kappa: float | None
    eta: tuple | None
    error: float | None                     # ||u - reference|| / ||reference||
    factorizations: int
    solved: int

class BarLab(Lab):
    """K u = F of a bar of four elements: supports change the matrix, load cases only the right-hand side."""

    def __init__(self):
        self.controls = (
            Control("supports", get_text("lab.kuf.supports"), SUPPORTS, 0, names=tuple(get_text(f"lab.kuf.supports.{s}") for s in SUPPORTS)),
            Control("spring", "kₛ / k", SPRINGS, SPRINGS.index(1e-6), lambda v: num(v), visible=lambda settings: settings["supports"] == "spring",
                    tip=get_text("lab.kuf.spring_tip")),
            Control("load", get_text("lab.kuf.load"), tuple(LOADS), 0, names=tuple(get_text(f"lab.kuf.load.{k}") for k in LOADS)))
        self.height = 300
        self.commands_below = True
        self.keeper = cholesky_factors()

    def height_for(self, width: int) -> int:
        return self.height if width >= STACK_WIDTH else 250 + PANEL_HEIGHT + 46

    def state(self, settings: dict) -> BarState:
        supports, spring, load = settings["supports"], settings["spring"], settings["load"]
        K, F, free = system(supports, spring, load)
        _L, radicands, failed = cholesky_progress(K)
        reference = statics(supports, spring, load)
        u = kappa = eta = error = None
        if failed is None:
            _y, x = self.keeper.solve(K, F)                     # a new F: the same factor; a new K: factored again
            u = np.zeros(NODES)
            u[free] = x
            kappa = linear_systems.condition_number(K)
            eta = quality(K, x, F)
            size = linear_systems.norm(reference)
            error = linear_systems.norm(u - reference) / size if size else 0.0
        return BarState(supports, spring, load, K, F, tuple(free), failed, radicands[failed] if failed is not None else None, u,
                        reference, kappa, eta, error, self.keeper.factorizations, self.keeper.solved)

    def draw(self, figure, s: BarState, hovered) -> None:
        ax, panel = lab_axes(figure, split_boxes(figure, 0.56, STACK_WIDTH, PANEL_HEIGHT, left=62, bottom=40, top=34), CARD)
        sheet = Sheet(panel)
        xs = list(range(NODES))
        ax.axhline(0, color=DARK_GREY, linewidth=0.9, zorder=1)
        shown = s.u if s.u is not None else np.zeros(NODES)
        low, high = min(0.0, float(min(shown))), max(0.0, float(max(shown)))
        span = (high - low) or 1.0
        ax.set_ylim(low - 0.32 * span, high + 0.2 * span)
        ax.set_xlim(-0.45, NODES - 0.55)
        ax.set_xticks(xs)
        ax.set_xticklabels([str(i + 1) for i in xs])
        ax.set_xlabel(get_text("lab.kuf.axis_node"), color=GREY, fontsize=9)
        ax.set_ylabel("u", color=GREY, fontsize=10, rotation=0, labelpad=10)
        ax.yaxis.set_major_formatter(lambda value, _position: num(value, 3))
        if s.u is not None:
            ax.plot(xs, s.reference, color=SLATE, linewidth=4.2, zorder=3, solid_capstyle="round", label=get_text("lab.kuf.legend.statics"))
            ax.plot(xs, s.u, color=BLUE, linewidth=1.8, marker="o", markersize=6, zorder=5, label=get_text("lab.kuf.legend.solved"))
            ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False, fontsize=10.5, labelcolor=LEGEND_INK,
                      handlelength=2.4, borderaxespad=0.2)
        else:
            ax.text(0.5, 0.6, get_text("lab.kuf.no_solution"), transform=ax.transAxes, ha="center", va="center", color=RED, fontsize=12)
        base = ax.get_ylim()[0] + 0.1 * (ax.get_ylim()[1] - ax.get_ylim()[0])
        ax.plot([0, NODES - 1], [base, base], color=GREY, linewidth=3.0, zorder=2, solid_capstyle="round")      # the bar itself
        ax.scatter(xs, [base] * NODES, s=34, color=WHITE, zorder=4, linewidths=0)
        held = [i for i in xs if i not in s.free]
        ax.scatter(held, [base] * len(held), marker="s", s=150, color=TEAL, zorder=3, linewidths=0)
        if s.supports == "spring":
            ax.scatter([0], [base], marker="D", s=120, facecolors="none", edgecolors=TEAL, linewidths=1.6, zorder=3)
        for i, force in enumerate(LOADS[s.load]):
            if force:
                reach = 0.34 if force > 0 else -0.34
                ax.annotate("", xy=(i + reach, base), xytext=(i, base), zorder=6,
                            arrowprops={"arrowstyle": "-|>", "color": GOLD, "lw": 2.0, "shrinkA": 4, "shrinkB": 0, "mutation_scale": 13})
                ax.annotate(num(abs(force)), (i + reach / 2, base), xytext=(0, 8), textcoords="offset points", ha="center",
                            color=GOLD, fontsize=9.5, zorder=6)
        size = 11.0
        sheet.text(8, 14, "K u = F", WHITE, 12, "bold")
        names = "".join(f"u{sub(i + 1)} " for i in s.free)
        sheet.text(8 + text_width("K u = F", 12) + 22, 15, get_text("lab.kuf.unknowns", names=names.strip()), GREY, 9.5)
        diagonal = Grid("K", table(s.K), "K =", lambda i, j: WHITE if abs(i - j) <= 1 else DARK_GREY, digits=3)
        y = sheet.row(8, 30, [diagonal, Grid("F", column(s.F), "F =", GOLD, digits=3)], size) + 12
        if s.failed is not None:
            sheet.paragraph(8, y + 4, get_text("lab.kuf.panel.stopped", column=s.failed + 1, value=num(s.radicand, 3)), RED, 10)
            return
        sheet.text(8, y + 4, get_text("lab.kuf.panel.factored"), TEAL, 10)
        sheet.text(8, y + 26, get_text("lab.kuf.panel.counts", f=s.factorizations, s=s.solved), GREY, 10)

    def metrics(self, s: BarState) -> list[Metric]:
        if s.u is None:
            return [Metric("κ₂(K)", "∞", "error", get_text("lab.kuf.metric.kappa_tip"))]
        return [Metric("κ₂(K)", num(s.kappa, 3), "plain", get_text("lab.kuf.metric.kappa_tip")),
                Metric(get_text("lab.piv.metric.eta"), quality_text(*s.eta), "ok", get_text("lab.piv.metric.eta_tip")),
                Metric(get_text("lab.kuf.metric.error"), "0" if s.error == 0 else drawn(s.error, 2),
                       "error" if s.error > 1e-8 else "plain", get_text("lab.kuf.metric.error_tip"))]

    def note(self, s: BarState) -> str:
        if s.failed is not None:
            return get_text("lab.kuf.note.lost" if s.supports == "spring" else "lab.kuf.note.rigid")
        if s.supports == "spring":
            return get_text("lab.kuf.note.spring_balanced" if s.load == "balanced" else "lab.kuf.note.spring", kappa=num(s.kappa, 3))
        if s.solved > 1:
            return get_text("lab.kuf.note.reuse", f=s.factorizations, s=s.solved)
        return get_text(f"lab.kuf.note.{s.supports}")

    def caption(self, s: BarState) -> str:
        return get_text("lab.kuf.caption")
