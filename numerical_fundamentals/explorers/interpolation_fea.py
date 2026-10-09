# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: interpolation_fea.py
# ==============================================================================
"""
The "FEA application" page of the Interpolation chapter: two small structural examples computed by the app from the
chain field -> shape functions -> element matrices -> global system -> interpreted result (master directive, section 7).
No product is imitated; the numbers come from the readable cores: the shape functions of interpolation.py, the
Gauss-Legendre points of integration.legendre_rule for the element integrals, Cholesky of linear_systems for K u = F.

- A tapered bar, fixed at x = 0, pulled by P at x = L, area A(x) = A0 (1 - x/(2L)), linear elements: u_h is the nodal
  displacements interpolated by the hat functions, the strain du_h/dx is constant in each element and the stress
  sigma_h = E du_h/dx jumps between elements. The nodal values are not the exact displacements (the stiffness of an
  element averages the area, the exact solution integrates 1/A).
- A cantilever under a load growing from the support to the tip, q(x) = -2 q0 x/L, Euler-Bernoulli elements with
  cubic Hermite shape functions: the unknowns are the deflection v and the rotation theta = dv/dx (x to the right, v
  upwards, theta counterclockwise positive), the field is C1, the bending moment M_h = EI v_h'' is linear in each
  element and jumps at the nodes. For this uniform beam with a consistent load vector the nodal values coincide with the
  exact ones: a property of this example, said as such. (Under a uniform load and equal elements M_h would not jump at
  the nodes, since every element would add the same end moment q h^2/12: the growing load avoids that coincidence.)
Dimensionless data: E = A0 = L = P = 1, EI = 1, q0 = 1 (downwards).
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import integration, interpolation, linear_systems
from numerical_fundamentals.explorers.base import Control, sci
from numerical_fundamentals.explorers.interpolation import node_style, number_text
from numerical_fundamentals.explorers.lab import Lab, Metric, lab_axes, legend
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREEN, GREY, SLATE, TEAL, YELLOW

SAMPLES_PER_ELEMENT = 41

def gauss_on(a: float, b: float, points: int) -> list[tuple[float, float]]:
    """(x, weight) of the n-point Gauss-Legendre rule moved from [-1, 1] to [a, b]."""
    z, w = integration.legendre_rule(points)
    return [((a + b) / 2 + (b - a) / 2 * zi, (b - a) / 2 * wi) for zi, wi in zip(z, w)]

def solve_spd(K: np.ndarray, F: np.ndarray) -> np.ndarray:
    """K u = F for a symmetric positive definite K (supports applied): Cholesky, then two triangular systems."""
    return linear_systems.cholesky_solve(linear_systems.cholesky(K), F)

# ------------------------------------------------------------------------------
# The tapered bar, linear elements
# ------------------------------------------------------------------------------
def bar_area(x: float) -> float:
    return 1.0 - x / 2.0

def bar_exact_displacement(x: float) -> float:
    """u(x) = integral of P/(E A) from 0 to x = -2 ln(1 - x/2)."""
    return -2.0 * math.log(1.0 - x / 2.0)

def bar_exact_stress(x: float) -> float:
    return 1.0 / bar_area(x)

@dataclass(frozen=True)
class BarSolution:
    nodes: tuple[float, ...]
    u: tuple[float, ...]                  # nodal displacements from K u = F
    stress: tuple[float, ...]             # sigma_h of each element, E (u_{e+1} - u_e)/h

def solve_bar(elements: int) -> BarSolution:
    """Linear elements: k_e = (integral of E A B^T B dx) with B = [-1, 1]/h, the area integrated by two Gauss points."""
    nodes = interpolation.equally_spaced_nodes(elements + 1, 0.0, 1.0)
    K = np.zeros((elements + 1, elements + 1))
    for e in range(elements):
        a, b = nodes[e], nodes[e + 1]
        h = b - a
        stiffness = sum(w * bar_area(x) for x, w in gauss_on(a, b, 2)) / h ** 2
        K[e:e + 2, e:e + 2] += stiffness * np.array([[1.0, -1.0], [-1.0, 1.0]])
    F = np.zeros(elements + 1)
    F[-1] = 1.0
    u = np.concatenate([[0.0], solve_spd(K[1:, 1:], F[1:])])
    stress = tuple((u[e + 1] - u[e]) / (nodes[e + 1] - nodes[e]) for e in range(elements))
    return BarSolution(tuple(nodes), tuple(float(v) for v in u), stress)

@dataclass(frozen=True)
class BarState:
    solution: BarSolution
    smoothed: tuple[float, ...] | None    # nodal averages of the element stresses: a post-processing, not the solution

def smoothed_stress(solution: BarSolution) -> tuple[float, ...]:
    """At each node the average of the stresses of the elements that meet there (one element at the ends)."""
    s = solution.stress
    return tuple([s[0]] + [(s[k - 1] + s[k]) / 2 for k in range(1, len(s))] + [s[-1]])

class BarLab(Lab):
    """Displacement from nodal values, strain from derivatives, stress jumping between elements."""

    def __init__(self):
        counts = tuple(range(1, 9))
        self.controls = (Control("elements", get_text("lab.bar.elements"), counts, 2, lambda n: get_text("lab.bar.elements_show", n=n)),
                         Control("smooth", get_text("lab.bar.smooth"), (False, True), 0, check=True,
                                 tip=get_text("lab.bar.smooth_tip")))
        self.height = 380

    def state(self, settings: dict) -> BarState:
        solution = solve_bar(settings["elements"])
        return BarState(solution, smoothed_stress(solution) if settings["smooth"] else None)

    def draw(self, figure, s: BarState, hovered) -> None:
        top, bottom = lab_axes(figure, ((0.08, 0.5, 0.9, 0.4), (0.08, 0.1, 0.9, 0.3)), CARD)
        nodes, u = s.solution.nodes, s.solution.u
        xs = interpolation.equally_spaced_nodes(401, 0.0, 1.0)
        for x in nodes:
            for ax in (top, bottom):
                ax.axvline(x, color=DARK_GREY, linewidth=0.7, linestyle=(0, (2, 3)))
        top.plot(xs, [bar_exact_displacement(x) for x in xs], color=SLATE, linewidth=1.4, label=get_text("lab.bar.legend.exact_u"))
        top.plot(xs, [interpolation.piecewise_linear(nodes, u, x) for x in xs], color=GOLD, linewidth=2.2,
                 label=get_text("lab.bar.legend.uh"))
        node_style(top, nodes, u, get_text("lab.bar.legend.nodes"))
        top.set_ylabel("u", color=GREY, fontsize=9)
        top.tick_params(labelbottom=False)
        legend(top, "upper left", 3)
        bottom.plot(xs, [bar_exact_stress(x) for x in xs], color=SLATE, linewidth=1.4, label=get_text("lab.bar.legend.exact_s"))
        for e, sigma in enumerate(s.solution.stress):
            bottom.plot([nodes[e], nodes[e + 1]], [sigma, sigma], color=TEAL, linewidth=2.2,
                        label=get_text("lab.bar.legend.sh") if e == 0 else None)
        for k in range(1, len(nodes) - 1):
            bottom.plot([nodes[k], nodes[k]], [s.solution.stress[k - 1], s.solution.stress[k]], color=YELLOW, linewidth=1.2,
                        linestyle=(0, (1, 1.5)))
        if s.smoothed is not None:
            bottom.plot(nodes, s.smoothed, color=BLUE, linewidth=1.3, linestyle=(0, (5, 3)), marker="o", markersize=3,
                        label=get_text("lab.bar.legend.smoothed"))
        bottom.set_ylabel("σ", color=GREY, fontsize=9)
        bottom.set_xlabel("x / L", color=GREY, fontsize=9)
        legend(bottom, "upper left", 3)
        for ax in (top, bottom):
            ax.set_xlim(-0.02, 1.02)
        top.set_ylim(-0.05, 1.6)
        bottom.set_ylim(0.85, 2.25)

    def metrics(self, s: BarState) -> list[Metric]:
        nodes, u, stress = s.solution.nodes, s.solution.u, s.solution.stress
        nodal = max(abs(v - bar_exact_displacement(x)) for x, v in zip(nodes, u))
        jumps = max((abs(stress[k] - stress[k - 1]) for k in range(1, len(stress))), default=0.0)
        sampled = max(abs(stress[min(int(x * len(stress)), len(stress) - 1)] - bar_exact_stress(x))
                      for x in interpolation.equally_spaced_nodes(1001, 0.0, 1.0))
        return [Metric(get_text("lab.bar.metric.elements"), get_text("lab.bar.metric.elements_value", n=len(stress))),
                Metric(get_text("lab.bar.metric.nodal"), sci(nodal, 3), "error", get_text("lab.bar.metric.nodal_tip")),
                Metric(get_text("lab.bar.metric.jump"), number_text(jumps, 3), "accent", get_text("lab.bar.metric.jump_tip")),
                Metric(get_text("lab.bar.metric.stress"), number_text(sampled, 3), "error", get_text("lab.bar.metric.stress_tip"))]

    def note(self, s: BarState) -> str:
        return get_text("lab.bar.note_smoothed" if s.smoothed is not None else "lab.bar.note")

    def caption(self, s: BarState) -> str:
        return get_text("lab.bar.caption")

# ------------------------------------------------------------------------------
# The cantilever, cubic Hermite (Euler-Bernoulli) elements
# ------------------------------------------------------------------------------
def beam_load(x: float) -> float:
    """q(x) = -2x: downwards, growing from the clamped end to the tip (total load -1)."""
    return -2.0 * x

def beam_exact_moment(x: float) -> float:
    """M(x) = EI v''(x) = integral from x to L of q(s)(s - x) ds = -2/3 + x - x^3/3 (L = EI = 1)."""
    return -2.0 / 3.0 + x - x ** 3 / 3.0

def beam_exact_rotation(x: float) -> float:
    """theta = v', with theta(0) = 0."""
    return -2.0 * x / 3.0 + x ** 2 / 2.0 - x ** 4 / 12.0

def beam_exact_deflection(x: float) -> float:
    """v, with v(0) = 0: -x^2/3 + x^3/6 - x^5/60."""
    return -x ** 2 / 3.0 + x ** 3 / 6.0 - x ** 5 / 60.0

def beam_shape(h: float, t: float) -> tuple[np.ndarray, np.ndarray]:
    """N and d2N/dx2 of an element of length h at t = (x - x_a)/h, for the unknowns (v_a, theta_a, v_b, theta_b)."""
    H00, H10, H01, H11 = interpolation.hermite_basis(t)
    C00, C10, C01, C11 = interpolation.hermite_basis_curvatures(t)
    N = np.array([H00, h * H10, H01, h * H11])
    B = np.array([C00, h * C10, C01, h * C11]) / h ** 2
    return N, B

@dataclass(frozen=True)
class BeamSolution:
    nodes: tuple[float, ...]
    v: tuple[float, ...]
    theta: tuple[float, ...]

def solve_beam(elements: int) -> BeamSolution:
    """k_e = integral of EI B^T B dx (degree 2 in x) and f_e = integral of q N dx (degree 4), by three Gauss points:
    exact for both."""
    nodes = interpolation.equally_spaced_nodes(elements + 1, 0.0, 1.0)
    size = 2 * (elements + 1)
    K, F = np.zeros((size, size)), np.zeros(size)
    for e in range(elements):
        a, b = nodes[e], nodes[e + 1]
        h = b - a
        k_e, f_e = np.zeros((4, 4)), np.zeros(4)
        for x, w in gauss_on(a, b, 3):
            N, B = beam_shape(h, (x - a) / h)
            k_e += w * np.outer(B, B)
            f_e += w * beam_load(x) * N
        K[2 * e:2 * e + 4, 2 * e:2 * e + 4] += k_e
        F[2 * e:2 * e + 4] += f_e
    d = np.concatenate([[0.0, 0.0], solve_spd(K[2:, 2:], F[2:])])
    return BeamSolution(tuple(nodes), tuple(float(v) for v in d[0::2]), tuple(float(t) for t in d[1::2]))

def beam_moment(solution: BeamSolution, e: int, x: float) -> float:
    a, b = solution.nodes[e], solution.nodes[e + 1]
    return interpolation.cubic_hermite_curvature(a, b, solution.v[e], solution.v[e + 1], solution.theta[e], solution.theta[e + 1], x)

class BeamLab(Lab):
    """Deflection and rotation at the nodes, a C1 field between them, and a bending moment that still jumps."""

    def __init__(self):
        counts = tuple(range(1, 7))
        self.controls = (Control("elements", get_text("lab.bar.elements"), counts, 1, lambda n: get_text("lab.beam.elements_show", n=n)),)
        self.height = 380

    def state(self, settings: dict) -> BeamSolution:
        return solve_beam(settings["elements"])

    def draw(self, figure, s: BeamSolution, hovered) -> None:
        top, bottom = lab_axes(figure, ((0.08, 0.5, 0.9, 0.4), (0.08, 0.1, 0.9, 0.3)), CARD)
        xs = interpolation.equally_spaced_nodes(401, 0.0, 1.0)
        for x in s.nodes:
            for ax in (top, bottom):
                ax.axvline(x, color=DARK_GREY, linewidth=0.7, linestyle=(0, (2, 3)))
        top.plot(xs, [beam_exact_deflection(x) for x in xs], color=SLATE, linewidth=1.4, label=get_text("lab.beam.legend.exact_v"))
        top.plot(xs, [interpolation.piecewise_hermite(s.nodes, s.v, s.theta, x) for x in xs], color=GREEN, linewidth=2.2,
                 label=get_text("lab.beam.legend.vh"))
        node_style(top, s.nodes, s.v, get_text("lab.beam.legend.nodes"))
        top.set_ylabel("v", color=GREY, fontsize=9)
        top.tick_params(labelbottom=False)
        legend(top, "lower left", 3)
        bottom.plot(xs, [beam_exact_moment(x) for x in xs], color=SLATE, linewidth=1.4, label=get_text("lab.beam.legend.exact_m"))
        for e in range(len(s.nodes) - 1):
            a, b = s.nodes[e], s.nodes[e + 1]
            bottom.plot([a, b], [beam_moment(s, e, a), beam_moment(s, e, b)], color=TEAL, linewidth=2.2,
                        label=get_text("lab.beam.legend.mh") if e == 0 else None)
        for k in range(1, len(s.nodes) - 1):
            x = s.nodes[k]
            bottom.plot([x, x], [beam_moment(s, k - 1, x), beam_moment(s, k, x)], color=YELLOW, linewidth=1.2,
                        linestyle=(0, (1, 1.5)))
        bottom.set_ylabel("M", color=GREY, fontsize=9)
        bottom.set_xlabel("x / L", color=GREY, fontsize=9)
        legend(bottom, "lower right", 2)
        for ax in (top, bottom):
            ax.set_xlim(-0.02, 1.02)
        top.set_ylim(-0.23, 0.03)
        bottom.set_ylim(-0.78, 0.1)

    def metrics(self, s: BeamSolution) -> list[Metric]:
        nodal = max(max(abs(v - beam_exact_deflection(x)), abs(t - beam_exact_rotation(x)))
                    for x, v, t in zip(s.nodes, s.v, s.theta))
        xs = interpolation.equally_spaced_nodes(1001, 0.0, 1.0)
        between = max(abs(interpolation.piecewise_hermite(s.nodes, s.v, s.theta, x) - beam_exact_deflection(x)) for x in xs)
        jumps = max((abs(beam_moment(s, k, s.nodes[k]) - beam_moment(s, k - 1, s.nodes[k])) for k in range(1, len(s.nodes) - 1)),
                    default=0.0)
        return [Metric(get_text("lab.bar.metric.elements"), get_text("lab.beam.metric.elements_value", n=len(s.nodes) - 1)),
                Metric(get_text("lab.beam.metric.nodal"), sci(nodal, 2), "ok", get_text("lab.beam.metric.nodal_tip")),
                Metric(get_text("lab.beam.metric.between"), sci(between, 3), "error", get_text("lab.beam.metric.between_tip")),
                Metric(get_text("lab.beam.metric.jump"), number_text(jumps, 3), "accent", get_text("lab.beam.metric.jump_tip"))]

    def note(self, s: BeamSolution) -> str:
        return get_text("lab.beam.note")

    def caption(self, s: BeamSolution) -> str:
        return get_text("lab.beam.caption")
