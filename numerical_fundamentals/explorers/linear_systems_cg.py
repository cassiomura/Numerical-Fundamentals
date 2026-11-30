# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: linear_systems_cg.py
# ==============================================================================
"""
Chapter 1, Linear systems: the conjugate gradient with n large, opened from the conjugate gradient case of the Overview
(explorers/linear_systems.py shows its two steps on the 2 x 2 system) in a window of its own (gui/lab_window.py).
Without Qt (explorers/lab.py).

ConjugateGradientLab: the m x m grid of the fill-in laboratory (4 on the diagonal, -1 between neighbours) with its
unknowns in different scales, D A D with d_i from 1 to 10^s along the columns of the grid, b = A x*, x* = (1, ..., 1),
x0 = 0, solved by linear_systems.conjugate_gradient with M = I and with the Jacobi preconditioner M = diag(A). The
relative residual per iteration, the tolerance, the line k = n (at most n steps in exact arithmetic), and the iterations
against the condition number for every grid side. M^-1/2 A M^-1/2 is the grid without scale divided by 4, so Jacobi
gives back its condition number; with no scale M = 4 I and the iterates are the same.

The condition numbers of the grids (KAPPA) were computed once by linear_systems.condition_number (the singular values
by Jacobi rotations take seconds for n = 256) and are written here; tests/numerical/test_labs_linear_cg.py computes
them again. Everything else is computed when it is shown.
"""
import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from matplotlib.ticker import MaxNLocator

from numerical_fundamentals import linear_systems
from numerical_fundamentals.explorers.base import Control, sci
from numerical_fundamentals.explorers.integration import SUPERSCRIPTS
from numerical_fundamentals.explorers.lab import (LEGEND_INK, LEGEND_SIZE, PHONE, Lab, Metric, lab_axes, legend, page_link, phone,
                                                  size, width_of, wrap)
from numerical_fundamentals.explorers.linear_systems_fill import grid_matrix
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, GREY, SLATE, TEAL, WHITE, YELLOW

SCALES = (0, 1, 2)                          # d_i from 1 to 10^s
SIDES = tuple(range(4, 17))                 # the grid m x m, n = m^2 up to 256
TOLERANCES = (1e-4, 1e-8, 1e-12)
WIDE = 760                                  # pixels: narrower, the two panels are stacked
PHONE_HEIGHT = 960                          # pixels: a phone's figure (lab.phone): the two panels stacked, legends above them
PHONE_LEGEND = 21                           # pixels: a row of a phone's legend, between the title and the plot

KAPPA = {                                   # (s, m): (K2(A), K2(M^-1 A)), from linear_systems.condition_number
    (0, 4): (9.47213595499956, 9.47213595499956),
    (0, 5): (13.928203230275487, 13.928203230275487),
    (0, 6): (19.195669358089184, 19.195669358089184),
    (0, 7): (25.27414236908817, 25.27414236908817),
    (0, 8): (32.16343747752641, 32.16343747752641),
    (0, 9): (39.86345818906132, 39.86345818906132),
    (0, 10): (48.374150078708176, 48.374150078708176),
    (0, 11): (57.69548054098122, 57.69548054098122),
    (0, 12): (67.82742906960343, 67.82742906960343),
    (0, 13): (78.76998224097075, 78.76998224097075),
    (0, 14): (90.52313096777426, 90.52313096777426),
    (0, 15): (103.08686891981772, 103.08686891981772),
    (0, 16): (116.46119157748758, 116.46119157748758),
    (1, 4): (331.89484621405586, 9.47213595499956),
    (1, 5): (409.21362882611646, 13.928203230275503),
    (1, 6): (497.8009003741852, 19.19566935808919),
    (1, 7): (599.9042293180655, 25.274142369088118),
    (1, 8): (716.2814770655605, 32.16343747752636),
    (1, 9): (847.0742388610787, 39.863458189061234),
    (1, 10): (992.244667493164, 48.37415007870813),
    (1, 11): (1151.7345389807115, 57.69548054098116),
    (1, 12): (1325.5069687961602, 67.82742906960358),
    (1, 13): (1513.5499621439315, 78.76998224097113),
    (1, 14): (1715.87069652725, 90.52313096777374),
    (1, 15): (1932.4892123920035, 103.08686891981732),
    (1, 16): (2163.433502427342, 116.46119157748791),
    (2, 4): (30877.214707312345, 9.472135954999567),
    (2, 5): (35720.66869749333, 13.928203230275516),
    (2, 6): (40471.080195104936, 19.19566935808918),
    (2, 7): (45417.23674567948, 25.27414236908817),
    (2, 8): (50737.18687487353, 32.1634374775264),
    (2, 9): (56538.36867690462, 39.863458189061284),
    (2, 10): (62881.846021493686, 48.37415007870818),
    (2, 11): (69799.04305182392, 57.695480540981016),
    (2, 12): (77303.67928829978, 67.82742906960374),
    (2, 13): (85399.82536246526, 78.769982240971),
    (2, 14): (94086.88639374753, 90.52313096777415),
    (2, 15): (103362.41608355219, 103.08686891981718),
    (2, 16): (113223.564409985, 116.46119157748795),
}

def scaled_grid(m: int, s: int) -> np.ndarray:
    """D A D: the m x m grid with row and column i multiplied by d_i = 10^(s c / (m - 1)), c the column of unknown i."""
    d = np.array([10.0 ** (s * (k % m) / (m - 1)) for k in range(m * m)])
    return d[:, None] * grid_matrix(m) * d[None, :]

def power(value: float) -> str:
    exponent = round(math.log10(value))
    return f"10{str(exponent).translate(SUPERSCRIPTS)}"

@dataclass(frozen=True)
class Run:
    iterates: int
    residuals: tuple
    error: float                            # ||x_hat - x*|| / ||x*||
    converged: bool

@dataclass(frozen=True)
class Convergence:
    scale: int
    m: int
    tol: float
    plain: Run
    jacobi: Run
    kappa: float                            # K2(A)
    kappa_jacobi: float                     # K2(M^-1 A)
    sides: tuple                            # every grid side at this scale and tolerance: (m, K2(A), k, K2(M^-1 A), k_M)

    @property
    def n(self) -> int:
        return self.m * self.m

@lru_cache(maxsize=None)
def runs(m: int, s: int, tol: float) -> tuple[Run, Run]:
    """The conjugate gradient on the grid m x m at scale s, with M = I and with M = diag(A), from x0 = 0."""
    A = scaled_grid(m, s)
    x_star = np.ones(m * m)
    b = A @ x_star
    found = []
    for M in (None, linear_systems.jacobi_preconditioner(A)):
        x, _iterates, residuals = linear_systems.conjugate_gradient(A, b, M, tol=tol)
        error = linear_systems.norm(x - x_star) / linear_systems.norm(x_star)
        found.append(Run(len(residuals) - 1, tuple(residuals), error, residuals[-1] <= tol))
    return found[0], found[1]

def kappa(m: int, s: int) -> tuple[float, float]:
    """K2(A) and K2(M^-1 A), the latter as K2(M^-1/2 A M^-1/2), symmetric with the same eigenvalues."""
    if (s, m) in KAPPA:
        return KAPPA[(s, m)]
    A = scaled_grid(m, s)
    root = 1 / np.sqrt(linear_systems.jacobi_preconditioner(A))
    return linear_systems.condition_number(A), linear_systems.condition_number(root[:, None] * A * root[None, :])

def title(ax, text: str, location: str) -> None:
    """A panel's title and its legend: the legend inside the plot at `location`, or on a phone (lab.phone), where the
    plot is too narrow for it, in rows between the title and the plot."""
    if phone(ax.figure):
        rows = len(ax.get_legend_handles_labels()[1])
        room = ax.get_position().width * size(ax.figure)[0] + 30
        if width_of(ax.figure, text, 11) > room:                    # too long: broken after its comma first
            first, _comma, rest = text.partition(", ")
            text = "\n".join(wrap(ax.figure, part, 11, room) for part in ((first + ",", rest) if rest else (first,)))
        ax.set_title(text, color=WHITE, fontsize=11, loc="left", pad=10 + rows * PHONE_LEGEND * 72 / 100)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), frameon=False, fontsize=LEGEND_SIZE, labelcolor=LEGEND_INK,
                  handlelength=2.0, borderaxespad=0.2, labelspacing=0.3)
        return
    ax.set_title(text, color=WHITE, fontsize=11, loc="left", pad=10)
    legend(ax, location)

class ConjugateGradientLab(Lab):
    """The conjugate gradient with n large: what the Jacobi preconditioner changes, and what it does not."""

    def __init__(self):
        self.controls = (
            Control("scale", "", SCALES, SCALES.index(2), names=tuple(get_text(f"lab.cg.scale.{s}") for s in SCALES),
                    tip=get_text("lab.cg.scale_tip")),
            Control("m", get_text("lab.cg.side"), SIDES, SIDES.index(12), lambda m: f"{m} × {m}", tip=get_text("lab.cg.side_tip")),
            Control("tol", "", TOLERANCES, TOLERANCES.index(1e-8), names=tuple(power(t) for t in TOLERANCES),
                    tip=get_text("lab.cg.tol_tip")))
        self.actions = (page_link(),)
        self.height = 470
        self.commands_below = True

    def height_for(self, width: int) -> int:
        if width < PHONE:
            return PHONE_HEIGHT
        return self.height if width >= WIDE else 820

    # ------------------------------------------------------------------ the state
    def state(self, settings: dict) -> Convergence:
        m, s, tol = settings["m"], settings["scale"], settings["tol"]
        plain, jacobi = runs(m, s, tol)
        sides = []
        for side in SIDES:
            p, j = runs(side, s, tol)
            k_plain, k_jacobi = kappa(side, s)
            sides.append((side, k_plain, p.iterates, k_jacobi, j.iterates))
        return Convergence(s, m, tol, plain, jacobi, *kappa(m, s), tuple(sides))

    def press(self, key: str, s: Convergence, settings: dict) -> dict | None:
        if key not in ("left", "right"):
            return None
        i = SIDES.index(s.m) + (1 if key == "right" else -1)
        return settings | {"m": SIDES[min(max(i, 0), len(SIDES) - 1)]}

    # ------------------------------------------------------------------ drawing
    def boxes(self, figure) -> list[tuple[float, float, float, float]]:
        """The residuals (0.6 of the width) and the iterations side by side; in a narrow figure one above the other."""
        width, height = size(figure)
        left, right, top, bottom, gap = 62, 16, 36, 46, 70
        if phone(figure):                                           # wider margins, each legend between title and plot
            left, right, upper, lower = 74, 36, 36 + PHONE_LEGEND * 3, 52 + PHONE_LEGEND * 2     # a title on two lines
            each = (height - upper - lower - 2 * bottom) / 2
            return [(left / width, (2 * bottom + lower + each) / height, (width - left - right) / width, each / height),
                    (left / width, bottom / height, (width - left - right) / width, each / height)]
        if width >= WIDE:
            usable = width - left - right - gap
            first = usable * 0.6
            return [(left / width, bottom / height, first / width, (height - top - bottom) / height),
                    ((left + first + gap) / width, bottom / height, (usable - first) / width, (height - top - bottom) / height)]
        each = (height - 2 * top - 2 * bottom) / 2
        return [(left / width, (2 * bottom + top + each) / height, (width - left - right) / width, each / height),
                (left / width, bottom / height, (width - left - right) / width, each / height)]

    def draw(self, figure, s: Convergence, hovered) -> None:
        curves, points = lab_axes(figure, self.boxes(figure), CARD)
        self.residuals(curves, s)
        self.iterations(points, s)

    @staticmethod
    def residuals(ax, s: Convergence) -> None:
        """||r_k|| / ||b|| per iteration, on a logarithmic scale; the tolerance, and the line k = n."""
        method, compared, n = s.jacobi.residuals, s.plain.residuals, s.n
        small = phone(ax.figure)
        right = max(len(method) - 1, len(compared) - 1, n) * 1.06
        ax.set_xlim(-0.02 * right, right)
        values = [r for r in (*method, *compared) if r > 0]
        low = max(min(values + [s.tol]) / 3, 1e-18)
        ax.set_yscale("log")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5) if small else MaxNLocator(integer=True))
        ax.set_ylim(low, 10.0)
        ax.axhline(s.tol, color=TEAL, linewidth=1.3, linestyle=(0, (6, 4)), zorder=2, label=get_text("lab.cg.legend.tol"))
        near_edge = n > (0.5 if small else 0.75) * right
        ax.axvline(n, color=GREY, linewidth=1.0, linestyle=(0, (2, 4)), zorder=2)
        if small:                                                   # a phone: at the top, the decade the curves leave empty
            ax.annotate(get_text("lab.cg.k_n", n=n), (n, 10.0), xytext=(-5 if near_edge else 5, -6), textcoords="offset points",
                        color=GREY, fontsize=10, ha="right" if near_edge else "left", va="top", zorder=4)
        else:
            ax.annotate(get_text("lab.cg.k_n", n=n), (n, low), xytext=(-5 if near_edge else 5, 8), textcoords="offset points",
                        color=GREY, fontsize=10, ha="right" if near_edge else "left", va="bottom", zorder=4)
        for values, color, width, alpha, label in ((compared, SLATE, 4.0, 0.55, get_text("lab.cg.legend.plain")),
                                                   (method, BLUE, 2.0, 1.0, get_text("lab.cg.legend.jacobi"))):
            k = [i for i, r in enumerate(values) if r > 0]
            ax.plot(k, [values[i] for i in k], color=color, linewidth=width, alpha=alpha, zorder=3, label=label)
            if values is compared and len(compared) == len(method):
                continue                                        # the same count: written once
            end = (len(values) - 1, max(values[-1], low))
            ax.scatter([end[0]], [end[1]], s=36, color=color, zorder=5)
            if small:                                               # a phone: under the point's right, into the margin
                ax.annotate(str(end[0]), end, xytext=(5, -3), textcoords="offset points", color=color, fontsize=10.5,
                            zorder=6, va="top", annotation_clip=False)
            else:
                ax.annotate(str(end[0]), end, xytext=(6, -14), textcoords="offset points", color=color, fontsize=10.5, zorder=6)
        ax.set_xlabel(get_text("lab.cg.axis.k"), color=GREY, fontsize=10)
        ax.set_ylabel("‖r⁽ᵏ⁾‖₂ / ‖b‖₂", color=GREY, fontsize=10)
        title(ax, get_text("lab.cg.title.residual"), "upper right")

    @staticmethod
    def iterations(ax, s: Convergence) -> None:
        """The iterations to the tolerance against K2, both logarithmic: one point per grid side and method."""
        ax.set_xscale("log")
        ax.set_yscale("log")
        for side, k_plain, i_plain, k_jacobi, i_jacobi in s.sides:
            ring = side == s.m
            ax.scatter([k_plain], [max(i_plain, 1)], s=110 if ring else 60, facecolors="none",
                       edgecolors=YELLOW if ring else SLATE, linewidths=2.0 if ring else 1.4, zorder=4)
            ax.scatter([k_jacobi], [max(i_jacobi, 1)], s=60 if ring else 22, color=BLUE, edgecolors=YELLOW if ring else BLUE,
                       linewidths=2.0 if ring else 0, zorder=5)
        ax.set_xlabel(get_text("lab.cg.axis.kappa"), color=GREY, fontsize=10)
        ax.set_ylabel(get_text("lab.cg.axis.iterations", tol=power(s.tol)), color=GREY, fontsize=10)
        if phone(ax.figure):                                        # at the figure's edge, whatever the tick labels' width
            ax.yaxis.set_label_coords(-(ax.get_position().x0 * size(ax.figure)[0] - 17) / (ax.get_position().width
                                                                                              * size(ax.figure)[0]), 0.5)
        ax.scatter([], [], s=60, facecolors="none", edgecolors=SLATE, linewidths=1.4, label=get_text("lab.cg.legend.kappa_plain"))
        ax.scatter([], [], s=24, color=BLUE, label=get_text("lab.cg.legend.kappa_jacobi"))
        title(ax, get_text("lab.cg.title.kappa"), "upper left")

    # ------------------------------------------------------------------ what to read
    def lead(self, s: Convergence) -> str:
        return get_text("lab.cg.lead")

    def metrics(self, s: Convergence) -> list[Metric]:
        return [
            Metric("n", str(s.n)),
            Metric("κ₂(A)", sci(s.kappa), tip=get_text("lab.cg.metric.kappa_tip"), color=SLATE),
            Metric("κ₂(M⁻¹A)", sci(s.kappa_jacobi), tip=get_text("lab.cg.metric.kappa_jacobi_tip"), color=BLUE),
            self.run_metric(get_text("lab.cg.metric.plain"), s.plain, SLATE),
            self.run_metric(get_text("lab.cg.metric.jacobi"), s.jacobi, BLUE, "accent"),
        ]

    @staticmethod
    def run_metric(title: str, run: Run, color: str, kind: str = "plain") -> Metric:
        value = str(run.iterates) if run.converged else get_text("lab.cg.metric.not_converged", k=run.iterates)
        return Metric(title, value, kind if run.converged else "warning", get_text("lab.cg.metric.iterations_tip"), color,
                      detail=get_text("lab.cg.metric.error", error=sci(run.error, 2)))

    def note(self, s: Convergence) -> str:
        if s.scale == 0:
            return get_text("lab.cg.note.no_scale")
        return get_text("lab.cg.note.scale", plain=s.plain.iterates, jacobi=s.jacobi.iterates, n=s.n)

    def caption(self, s: Convergence) -> str:
        return get_text("lab.cg.caption")
