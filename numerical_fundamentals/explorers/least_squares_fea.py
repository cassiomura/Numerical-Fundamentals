# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: least_squares_fea.py
# ==============================================================================
"""
The "FEA application" page of the Least squares chapter: a stress field recovered by a least squares fit, on the
smallest structure that shows it, computed by the app. No product is imitated.

A bar of length 1 with E A = 1, fixed at x = 0, free at x = 1, under the axial load q(x) = 2x per unit length. The exact
stress is sigma(x) = 1 - x^2. Linear elements on a mesh whose elements shrink towards the free end,
x_i = 1 - (1 - i/n)^1.5: K u = F by Cholesky, the load vector by Gauss-Legendre (exact here). The element stress
sigma_h = E du_h/dx is constant in each element and jumps at the nodes. For this uniform bar with an exactly integrated
load the nodal displacements are the exact ones, so each element stress is the mean of the exact stress over its
element: a property of this example, said as such.

The fit (the chapter's cores, least_squares.normal_equations with a weighted inner product):
    data      sigma_h sampled at the two Gauss points of each element (2n values)
    space     the continuous piecewise-linear fields on the same mesh: sigma* = sum of N_i s_i (n + 1 nodal values)
    weights   w_k = h_e/2, the quadrature weights (the sum is then the integral of (sigma_h - sigma*)^2: an L2
              projection), or w_k = 1, every sample counting the same
    result    the nodal values s_i, the residuals sigma_h - sigma* at the samples
Measured against the exact stress: the L2 norms of sigma_h - sigma and sigma* - sigma (3 Gauss points per element,
exact for these polynomials), the largest nodal error, and the difference of the integrals of sigma* and sigma_h.
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import integration, interpolation, least_squares, linear_systems
from numerical_fundamentals.explorers.base import Control, nearest, sci
from numerical_fundamentals.explorers.lab import Lab, Metric, Table, box, lab_axes, legend
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, SLATE, WHITE

ELEMENTS = (2, 4, 8)
WEIGHTS = ("quadrature", "equal")
GRADING = 1.5
SAMPLES_PER_ELEMENT = 2
CURVE_SAMPLES = 201

def load(x: float) -> float:
    return 2.0 * x

def exact_stress(x: float) -> float:
    return 1.0 - x * x

def mesh(elements: int) -> tuple[float, ...]:
    """The nodes: elements that shrink towards the free end, where the stress varies fastest."""
    return tuple(1.0 - (1.0 - i / elements) ** GRADING for i in range(elements + 1))

def hat(nodes, i: int):
    """The shape function N_i of the mesh: 1 at node i, 0 at the others, linear in between (chapter 4)."""
    unit = [1.0 if j == i else 0.0 for j in range(len(nodes))]

    def N(x: float) -> float:
        return interpolation.piecewise_linear(nodes, unit, x)
    return N

def solve_bar(nodes) -> tuple[float, ...]:
    """The nodal displacements: K u = F with the support applied, by Cholesky."""
    n = len(nodes) - 1
    K, F = np.zeros((n, n)), np.zeros(n)
    for e in range(n):
        left, right = nodes[e], nodes[e + 1]
        h = right - left
        xs, Ws = integration.gauss_points(left, right, 2)
        shares = (sum(W * load(x) * (right - x) / h for x, W in zip(xs, Ws)), sum(W * load(x) * (x - left) / h for x, W in zip(xs, Ws)))
        for local_i, i in enumerate((e - 1, e)):                    # the unknowns are u_1 ... u_n: node 0 is fixed
            if i < 0:
                continue
            F[i] += shares[local_i]
            for local_j, j in enumerate((e - 1, e)):
                if j >= 0:
                    K[i, j] += (1.0 if local_i == local_j else -1.0) / h
    u = linear_systems.cholesky_solve(linear_systems.cholesky(K), F)
    return (0.0, *(float(v) for v in u))

@dataclass(frozen=True)
class Recovery:
    nodes: tuple[float, ...]
    u: tuple[float, ...]
    element_stress: tuple[float, ...]       # sigma_h, one value per element
    xs: tuple[float, ...]                   # the sampling points (two per element)
    values: tuple[float, ...]               # sigma_h there
    weights: tuple[float, ...]
    nodal: tuple[float, ...]                # the fitted nodal values of sigma*
    residuals: tuple[float, ...]            # sigma_h - sigma* at the samples

    def recovered(self, x: float) -> float:
        return interpolation.piecewise_linear(self.nodes, self.nodal, x)

    @property
    def criterion(self) -> float:
        return sum(w * r * r for w, r in zip(self.weights, self.residuals, strict=True))

    @property
    def integral_gap(self) -> float:
        """The integral of sigma* minus the integral of sigma_h over the bar."""
        lengths = [b - a for a, b in zip(self.nodes, self.nodes[1:], strict=False)]
        smooth = sum(h * (self.nodal[e] + self.nodal[e + 1]) / 2 for e, h in enumerate(lengths))
        return smooth - sum(h * s for h, s in zip(lengths, self.element_stress, strict=True))

    @property
    def nodal_errors(self) -> tuple[float, ...]:
        return tuple(s - exact_stress(x) for x, s in zip(self.nodes, self.nodal, strict=True))

    def norm(self, field) -> float:
        """The L2 norm of field(element, x) - sigma(x) over the bar."""
        total = 0.0
        for e in range(len(self.nodes) - 1):
            xs, Ws = integration.gauss_points(self.nodes[e], self.nodes[e + 1], 3)
            total += sum(W * (field(e, x) - exact_stress(x)) ** 2 for x, W in zip(xs, Ws))
        return math.sqrt(total)

    @property
    def raw_norm(self) -> float:
        return self.norm(lambda e, x: self.element_stress[e])

    @property
    def recovered_norm(self) -> float:
        return self.norm(lambda e, x: self.recovered(x))

def recover(elements: int, weighting: str) -> Recovery:
    nodes = mesh(elements)
    u = solve_bar(nodes)
    stress = tuple((u[e + 1] - u[e]) / (nodes[e + 1] - nodes[e]) for e in range(elements))
    xs, values, weights = [], [], []
    for e in range(elements):
        points, Ws = integration.gauss_points(nodes[e], nodes[e + 1], SAMPLES_PER_ELEMENT)
        xs += list(points)
        values += [stress[e]] * SAMPLES_PER_ELEMENT
        weights += list(Ws) if weighting == "quadrature" else [1.0] * SAMPLES_PER_ELEMENT
    sampled = dict(zip(xs, values, strict=True))
    basis = [hat(nodes, i) for i in range(elements + 1)]
    nodal = tuple(float(v) for v in least_squares.normal_equations(basis, sampled.get, least_squares.weighted_inner_product(xs, weights)))
    residuals = tuple(value - interpolation.piecewise_linear(nodes, nodal, x) for x, value in zip(xs, values, strict=True))
    return Recovery(nodes, u, stress, tuple(xs), tuple(values), tuple(weights), nodal, residuals)

class RecoveryLab(Lab):
    """Element stresses of a bar fitted by a continuous nodal field: data, space, weights, field, residuals."""

    def __init__(self):
        self.controls = (
            Control("elements", get_text("lab.recovery.elements"), ELEMENTS, 1, names=tuple(str(n) for n in ELEMENTS),
                    tip=get_text("lab.recovery.elements_tip")),
            Control("weights", get_text("lab.recovery.weights"), WEIGHTS, 0,
                    names=tuple(get_text(f"lab.recovery.weights.{name}") for name in WEIGHTS), tip=get_text("lab.recovery.weights_tip")))
        self.height = 340
        self.xs = tuple(i / (CURVE_SAMPLES - 1) for i in range(CURVE_SAMPLES))
        self.exact = tuple(exact_stress(x) for x in self.xs)

    def state(self, settings: dict) -> Recovery:
        return recover(settings["elements"], settings["weights"])

    def draw(self, figure, s: Recovery, hovered) -> None:
        (ax,) = lab_axes(figure, (box(figure, top=18, bottom=40, left=56, right=14),), CARD)
        ax.axhline(0, color=DARK_GREY, linewidth=0.8)
        ax.plot(self.xs, self.exact, color=SLATE, linewidth=3.2, zorder=2, label=get_text("lab.recovery.legend.exact"))
        for e, stress in enumerate(s.element_stress):
            ax.plot([s.nodes[e], s.nodes[e + 1]], [stress, stress], color=GOLD, linewidth=2.2, zorder=3, solid_capstyle="butt",
                    label=get_text("lab.recovery.legend.element") if e == 0 else None)
        for x in s.nodes:
            ax.axvline(x, color=DARK_GREY, linewidth=0.7, linestyle=(0, (2, 3)), zorder=1)
        for x, value, r in zip(s.xs, s.values, s.residuals, strict=True):
            ax.plot([x, x], [value - r, value], color=GOLD, linewidth=1.2, zorder=4)
        ax.scatter(s.xs, s.values, s=30, color=WHITE, edgecolors=CARD, linewidths=0.8, zorder=6, label=get_text("lab.recovery.legend.samples"))
        ax.plot(s.nodes, s.nodal, color=BLUE, linewidth=2.3, marker="o", markersize=6, markeredgecolor=CARD, zorder=5,
                label=get_text("lab.recovery.legend.recovered"))
        if hovered is not None:
            ax.scatter([s.nodes[hovered]], [s.nodal[hovered]], s=220, facecolors="none", edgecolors=WHITE, linewidths=1.3, zorder=8)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.25, 1.25)
        ax.set_xlabel("x", color=SLATE, fontsize=9)
        legend(ax, "lower left")

    def hit(self, figure, s: Recovery, event):
        return nearest(figure.axes[0], list(zip(s.nodes, s.nodal, strict=True)), event, radius=16) if figure.axes else None

    def metrics(self, s: Recovery) -> list[Metric]:
        gap = s.integral_gap
        conserved = abs(gap) < 1e-12
        return [Metric(get_text("lab.recovery.metric.criterion"), sci(s.criterion, 3), "accent", get_text("lab.recovery.metric.criterion_tip")),
                Metric(get_text("lab.recovery.metric.raw"), sci(s.raw_norm, 3), "plain", get_text("lab.recovery.metric.norm_tip"), GOLD),
                Metric(get_text("lab.recovery.metric.recovered"), sci(s.recovered_norm, 3), "plain", get_text("lab.recovery.metric.norm_tip"),
                       BLUE),
                Metric(get_text("lab.recovery.metric.integral"), sci(gap, 2), "ok" if conserved else "warning",
                       get_text("lab.recovery.metric.integral_tip"),
                       detail=get_text("lab.recovery.metric.conserved" if conserved else "lab.recovery.metric.not_conserved"),
                       detail_kind="ok" if conserved else "warning")]

    def note(self, s: Recovery) -> str:
        return get_text("lab.recovery.note.equal" if s.weights[0] == 1.0 else "lab.recovery.note.quadrature")

    def caption(self, s: Recovery) -> str:
        return get_text("lab.recovery.caption")

    def table(self, s: Recovery, hovered) -> Table:
        def cell(value: float) -> str:
            text = f"{value:.4f}"
            return (text.lstrip("-") if float(text) == 0 else text).replace("-", "−")
        rows = tuple((str(i), cell(x), cell(value), cell(exact_stress(x)), cell(error))
                     for i, (x, value, error) in enumerate(zip(s.nodes, s.nodal, s.nodal_errors, strict=True)))
        return Table((get_text("lab.recovery.table.node"), "xᵢ", "σ*ᵢ", "σ(xᵢ)", "σ*ᵢ − σ(xᵢ)"), rows, chosen=hovered)
