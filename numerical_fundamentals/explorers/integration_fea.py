# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: integration_fea.py
# ==============================================================================
"""
The "FEA application" page of the Numerical integration chapter: one four-node quadrilateral (bilinear, isoparametric)
in plane stress, its stiffness k_e = integral over the element of B^T D B, computed on the reference square
[-1, 1]^2 as the sum over n x n Gauss-Legendre points of w_i w_j B^T D B det J (integration.legendre_rule, the points
of this chapter). No product is imitated; every number is computed here.

- The rectangle has a constant Jacobian: B^T D B det J is a polynomial of degree at most 2 in each of xi and eta, so
  2 x 2 points integrate it exactly, and 3 x 3 give the same matrix up to rounding.
- The distorted element has a Jacobian that varies inside it: B contains 1/det J, the integrand is a rational function,
  and no rule is exact; ELEMENT_REFERENCE x ELEMENT_REFERENCE points give the reference of the element's own integral.
- The bending pattern is u_i proportional to xi_i eta_i, on the rectangle the nodal values of a pure bending field,
  u = kappa x y (centred coordinates): with 1 x 1 point it stores no energy on either shape (a spurious zero-energy mode, "hourglass"); with 2 x 2 it stores more than the exact bending
  field, because the bilinear element also strains in shear (parasitic shear, a form of locking).
Dimensionless data: E = 1, nu = 0.3, thickness 1.
"""
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import integration
from numerical_fundamentals.explorers.base import Control, nearest, number, sci
from numerical_fundamentals.explorers.integration import drawn
from numerical_fundamentals.explorers.lab import Lab, Metric, lab_axes
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, SLATE, TEAL, YELLOW

YOUNG, POISSON = 1.0, 0.3
LENGTH, DEPTH = 2.0, 0.5                                 # the rectangle, centred on the origin
SHAPES = {"rectangle": ((-1.0, -0.25), (1.0, -0.25), (1.0, 0.25), (-1.0, 0.25)),
          "distorted": ((-1.0, -0.25), (1.0, -0.4), (0.6, 0.45), (-0.8, 0.2))}
CORNERS = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))       # (xi_i, eta_i), counterclockwise
RULES = (1, 2, 3)
MODES = ("bending", "stretch", "rotation")
ELEMENT_REFERENCE = 10                                   # points per direction for the reference of the element integral
CURVATURE, STRETCH, ROTATION = 0.2, 0.1, 0.1            # the size of each displacement pattern (small strains)
DRAWN = 1.6                                              # the displacements drawn magnified by this factor

def elasticity() -> np.ndarray:
    """D of plane stress: sigma = D epsilon, epsilon = (eps_x, eps_y, gamma_xy)."""
    c = YOUNG / (1.0 - POISSON ** 2)
    return c * np.array([[1.0, POISSON, 0.0], [POISSON, 1.0, 0.0], [0.0, 0.0, (1.0 - POISSON) / 2.0]])

def shape_derivatives(xi: float, eta: float) -> tuple[list[float], list[float]]:
    """dN_i/dxi and dN_i/deta of N_i = (1 + xi xi_i)(1 + eta eta_i)/4."""
    return ([c[0] * (1.0 + eta * c[1]) / 4.0 for c in CORNERS], [c[1] * (1.0 + xi * c[0]) / 4.0 for c in CORNERS])

def mapped(nodes, xi: float, eta: float) -> tuple[float, float]:
    """x(xi, eta) = sum of N_i x_i: the reference square onto the element."""
    shape = [(1.0 + xi * c[0]) * (1.0 + eta * c[1]) / 4.0 for c in CORNERS]
    return sum(n * p[0] for n, p in zip(shape, nodes)), sum(n * p[1] for n, p in zip(shape, nodes))

def strain_matrix(nodes, xi: float, eta: float) -> tuple[np.ndarray, float]:
    """B (3 x 8) and det J at (xi, eta). The derivatives in x and y solve J g = (dN/dxi, dN/deta) for each N_i, a
    2 x 2 system solved by Cramer's rule (no inverse is formed)."""
    d_xi, d_eta = shape_derivatives(xi, eta)
    j11 = sum(d * p[0] for d, p in zip(d_xi, nodes))
    j12 = sum(d * p[1] for d, p in zip(d_xi, nodes))
    j21 = sum(d * p[0] for d, p in zip(d_eta, nodes))
    j22 = sum(d * p[1] for d, p in zip(d_eta, nodes))
    det = j11 * j22 - j12 * j21
    B = np.zeros((3, 8))
    for i in range(4):
        dx = (j22 * d_xi[i] - j12 * d_eta[i]) / det
        dy = (j11 * d_eta[i] - j21 * d_xi[i]) / det
        B[0, 2 * i] = dx
        B[1, 2 * i + 1] = dy
        B[2, 2 * i] = dy
        B[2, 2 * i + 1] = dx
    return B, det

@dataclass(frozen=True)
class GaussPoint:
    xi: float
    eta: float
    weight: float                       # w_i w_j
    det: float                          # det J
    where: tuple[float, float]          # x(xi, eta)
    strain: tuple[float, float, float]  # B d for the displacement pattern
    density: float                      # (1/2) eps^T D eps

def stiffness(nodes, points: int) -> np.ndarray:
    """k_e = sum over the n x n points of w_i w_j B^T D B det J."""
    z, w = integration.legendre_rule(points)
    D = elasticity()
    k = np.zeros((8, 8))
    for xi, wi in zip(z, w):
        for eta, wj in zip(z, w):
            B, det = strain_matrix(nodes, xi, eta)
            k += wi * wj * (B.T @ D @ B) * det
    return k

def pattern(nodes, mode: str) -> np.ndarray:
    """The nodal displacements (u_1, v_1, ..., u_4, v_4) of a mode."""
    d = np.zeros(8)
    for i, (x, y) in enumerate(nodes):
        if mode == "bending":                            # kappa x y at the rectangle's nodes, written in (xi, eta)
            d[2 * i] = CURVATURE * (LENGTH / 2) * (DEPTH / 2) * CORNERS[i][0] * CORNERS[i][1]
        elif mode == "stretch":
            d[2 * i] = STRETCH * x
        else:
            d[2 * i], d[2 * i + 1] = -ROTATION * y, ROTATION * x
    return d

def exact_bending_energy() -> float:
    """The pure bending field of the rectangle (eps_x = kappa y, sigma_x = E kappa y, sigma_y = 0, no shear):
    U = (1/2) E kappa^2 integral of y^2 dA = E kappa^2 L d^3 / 24."""
    return YOUNG * CURVATURE ** 2 * LENGTH * DEPTH ** 3 / 24.0

@dataclass(frozen=True)
class ElementState:
    shape: str
    rule: int
    mode: str
    nodes: tuple[tuple[float, float], ...]
    displacement: tuple[float, ...]
    points: tuple[GaussPoint, ...]
    energy: float                       # (1/2) d^T k_e d with the rule chosen
    reference: float                    # the same with ELEMENT_REFERENCE x ELEMENT_REFERENCE points
    exact: float | None                 # the exact bending field's energy (the rectangle, bending pattern)

class ElementLab(Lab):
    """One quadrilateral: its stiffness from n x n Gauss points, the geometry in the integrand, reduced integration."""

    def __init__(self):
        self.controls = (
            Control("rule", get_text("lab.element.rule"), RULES, RULES.index(2), names=tuple(f"{n} × {n}" for n in RULES),
                    tip=get_text("lab.element.rule_tip")),
            Control("shape", get_text("lab.element.shape"), tuple(SHAPES), 0,
                    names=tuple(get_text(f"lab.element.shape.{s}") for s in SHAPES)),
            Control("mode", get_text("lab.element.mode"), MODES, 0, names=tuple(get_text(f"lab.element.mode.{m}") for m in MODES),
                    tip=get_text("lab.element.mode_tip")))
        self.height = 330
        self.tools_row = True
        self.matrices: dict[tuple[str, int], np.ndarray] = {}

    def matrix(self, shape: str, points: int) -> np.ndarray:
        if (shape, points) not in self.matrices:
            self.matrices[(shape, points)] = stiffness(SHAPES[shape], points)
        return self.matrices[(shape, points)]

    def state(self, settings: dict) -> ElementState:
        shape, rule, mode = settings["shape"], settings["rule"], settings["mode"]
        nodes = SHAPES[shape]
        d = pattern(nodes, mode)
        z, w = integration.legendre_rule(rule)
        D = elasticity()
        points = []
        for xi, wi in zip(z, w):
            for eta, wj in zip(z, w):
                B, det = strain_matrix(nodes, xi, eta)
                strain = B @ d
                points.append(GaussPoint(xi, eta, wi * wj, det, mapped(nodes, xi, eta), tuple(float(s) for s in strain),
                                         float(0.5 * strain @ D @ strain)))
        energy = float(0.5 * d @ self.matrix(shape, rule) @ d)
        reference = float(0.5 * d @ self.matrix(shape, ELEMENT_REFERENCE) @ d)
        exact = exact_bending_energy() if shape == "rectangle" and mode == "bending" else None
        return ElementState(shape, rule, mode, nodes, tuple(float(v) for v in d), tuple(points), energy, reference, exact)

    def draw(self, figure, s: ElementState, hovered) -> None:
        width, height = figure.get_figwidth() * figure.dpi, figure.get_figheight() * figure.dpi
        square = min(height - 90, 0.26 * width)
        left = (46 / width, (height - square) / 2 / height + 4 / height, square / width, square / height)
        start = 46 + square + 150                              # the arrow, then the tick labels of the element
        right = (start / width, 40 / height, 1 - start / width - 16 / width, (height - 72) / height)
        reference, element = lab_axes(figure, (left, right), CARD)
        corners = list(CORNERS) + [CORNERS[0]]
        reference.fill([c[0] for c in corners], [c[1] for c in corners], color=DARK_GREY, alpha=0.35, linewidth=0)
        reference.plot([c[0] for c in corners], [c[1] for c in corners], color=GREY, linewidth=1.2)
        for k, p in enumerate(s.points):
            mine = k == hovered
            reference.scatter([p.xi], [p.eta], s=70 if mine else 46, color=YELLOW if mine else GOLD, zorder=5, linewidths=0)
        reference.set_xlim(-1.3, 1.3)
        reference.set_ylim(-1.3, 1.3)
        reference.set_aspect("equal", adjustable="box")
        reference.set_xticks([-1, 0, 1])
        reference.set_yticks([-1, 0, 1])
        reference.set_xlabel("ξ", color=GREY, fontsize=10)
        reference.set_ylabel("η", color=GREY, fontsize=10, rotation=0)
        reference.set_title(get_text("lab.element.reference_title"), color=GREY, fontsize=9, loc="left", pad=8)
        outline = list(s.nodes) + [s.nodes[0]]
        element.fill([p[0] for p in outline], [p[1] for p in outline], color=SLATE, alpha=0.10, linewidth=0)
        element.plot([p[0] for p in outline], [p[1] for p in outline], color=SLATE, linewidth=1.4,
                     label=get_text("lab.element.legend.undeformed"))
        moved = [(x + DRAWN * s.displacement[2 * i], y + DRAWN * s.displacement[2 * i + 1]) for i, (x, y) in enumerate(s.nodes)]
        moved = moved + [moved[0]]
        element.plot([p[0] for p in moved], [p[1] for p in moved], color=BLUE, linewidth=2.2,
                     label=get_text("lab.element.legend.deformed", factor=f"{DRAWN:g}"))
        element.scatter([p[0] for p in moved[:-1]], [p[1] for p in moved[:-1]], s=30, color=BLUE, zorder=5, linewidths=0)
        largest = max(p.density for p in s.points)
        for k, p in enumerate(s.points):
            mine = k == hovered
            share = p.density / largest if largest > 0 else 0.0
            element.scatter([p.where[0]], [p.where[1]], s=60 if mine else 44, zorder=6, linewidths=1.4,
                            facecolors=YELLOW if mine else (TEAL if share > 1e-12 else CARD), edgecolors=YELLOW if mine else TEAL)
        element.set_aspect("equal", adjustable="datalim")
        element.set_xlim(-1.35, 1.35)
        element.set_ylim(-0.75, 0.75)
        element.set_title(get_text("lab.element.element_title"), color=GREY, fontsize=9, loc="left", pad=8)
        element.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=GREY)
        if hovered is not None:
            p = s.points[hovered]
            element.text(0.01, 0.02, get_text("lab.element.hover", xi=f"{p.xi:.4f}", eta=f"{p.eta:.4f}", weight=f"{p.weight:.4f}",
                                              det=f"{p.det:.4f}", density=drawn(p.density)),
                         transform=element.transAxes, ha="left", va="bottom", color=YELLOW, fontsize=9, zorder=10)
        figure.text((46 + square + 24) / width, left[1] + left[3] / 2, "x(ξ, η)  →", color=GREY, fontsize=10, va="center")

    def hit(self, figure, s: ElementState, event):
        if event is None or len(figure.axes) < 2:
            return None
        if event.inaxes is figure.axes[0]:
            return nearest(figure.axes[0], [(p.xi, p.eta) for p in s.points], event, radius=14)
        return nearest(figure.axes[1], [p.where for p in s.points], event, radius=14)

    def metrics(self, s: ElementState) -> list[Metric]:
        dets = [p.det for p in s.points]
        spread = number(dets[0], 4) if max(dets) - min(dets) < 1e-12 else f"{number(min(dets), 4)} … {number(max(dets), 4)}"
        items = [Metric(get_text("lab.element.metric.points"), f"{s.rule} × {s.rule} = {s.rule ** 2}", "plain",
                        get_text("lab.element.metric.points_tip")),
                 Metric(get_text("lab.element.metric.det"), spread, "plain", get_text("lab.element.metric.det_tip")),
                 Metric(get_text("lab.element.metric.energy", n=s.rule), energy_text(s.energy), "accent",
                        get_text("lab.element.metric.energy_tip")),
                 Metric(get_text("lab.element.metric.reference", n=ELEMENT_REFERENCE), energy_text(s.reference), "plain",
                        get_text("lab.element.metric.reference_tip"), detail=difference_text(s.energy, s.reference))]
        if s.exact is not None:
            items.append(Metric(get_text("lab.element.metric.exact"), energy_text(s.exact), "plain",
                                get_text("lab.element.metric.exact_tip"),
                                detail=get_text("lab.element.metric.ratio", ratio=number(s.energy / s.exact, 3))))
        return items

    def note(self, s: ElementState) -> str:
        if s.mode == "bending":
            return get_text("lab.element.note.bending_reduced" if s.rule == 1 else "lab.element.note.bending")
        if s.mode == "rotation":
            return get_text("lab.element.note.rotation")
        return get_text(f"lab.element.note.stretch_{s.shape}")

    def caption(self, s: ElementState) -> str:
        return get_text("lab.element.caption", n=ELEMENT_REFERENCE)

def energy_text(value: float) -> str:
    """An energy: a value at the size of rounding is written as such (the rule sees no strain at its points)."""
    if abs(value) < 1e-15:
        return "0"
    mantissa, exponent = f"{value:.4e}".split("e")                 # one format for every energy, comparable at a glance
    return f"{mantissa.replace('-', '−')} × 10<sup>{str(int(exponent)).replace('-', '−')}</sup>"

def difference_text(value: float, reference: float) -> str:
    if reference == 0 or abs(value - reference) <= 1e-12 * max(abs(reference), 1e-300):
        return get_text("lab.element.metric.same")
    return get_text("lab.element.metric.relative", value=sci((value - reference) / reference, 2))

def pattern_energy(shape: str, points: int, mode: str) -> float:
    """(1/2) d^T k_e d of one displacement pattern with n x n points."""
    d = pattern(SHAPES[shape], mode)
    return float(0.5 * d @ stiffness(SHAPES[shape], points) @ d)
