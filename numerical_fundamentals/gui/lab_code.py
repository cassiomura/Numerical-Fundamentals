# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: lab_code.py
# ==============================================================================
"""Small reading units of the real functions behind each Overview experiment.

The first function is the current operation; optional functions expose its dependencies
or the other method visible in a comparison. Source is inspected from the function that
the laboratory calls, never copied into an illustrative algorithm. Humes references use
verified chapter and topic names; extensions not covered there are identified explicitly.
Plain data, without Qt.
"""
from dataclasses import dataclass

from numerical_fundamentals import integration, interpolation, least_squares, linear_systems, ode, roots
from numerical_fundamentals.explorers.least_squares import combine
from numerical_fundamentals.explorers.linear_systems import cholesky_steps, lu_steps
from numerical_fundamentals.gui.code_notes import CodePart, MethodCode, anchor_lines, without_docstring
from numerical_fundamentals.gui.localize import code_of
from numerical_fundamentals.i18n import get_text

@dataclass(frozen=True)
class Reading:
    key: str
    topic: str
    function: object
    auxiliaries: tuple = ()

    @property
    def title(self) -> str:
        return get_text(f"reading.{self.key}.title")

    @property
    def note(self) -> str:
        return get_text(f"reading.{self.key}.note")

    @property
    def reference(self) -> str:
        return get_text(f"reading.{self.key}.reference")

    @property
    def functions(self) -> tuple:
        return (self.function, *self.auxiliaries)

    def code(self, function) -> MethodCode:
        """Only this real function, with notes anchored to lines it actually contains."""
        source = without_docstring(function)
        parts = []
        for part in code_of(self.topic).parts:
            anchors = tuple(anchor for anchor in part.anchors if anchor_lines(source, anchor))
            if anchors:
                parts.append(CodePart(anchors, part.name, part.text))
        for key, anchors in READING_PARTS.get(function, ()):
            parts.append(CodePart(anchors, get_text(f"reading.part.{key}.name"), get_text(f"reading.part.{key}.text")))
        return MethodCode((function,), tuple(parts))

READING_PARTS = {
    linear_systems.gaussian_elimination: (
        ("triangularize", ("M, history = triangularize(A, b, pivoting)",)),
        ("back_substitution", ("return back_substitution(M[:, :n], M[:, n])",)),
    ),
    combine: (
        ("combination", ("return sum(c * phi(x) for c, phi in zip(coefficients, basis))",)),
        ("curve", ("return g",)),
    ),
}

READINGS = {
    "elimination": Reading("elimination", "lu_factorization", linear_systems.gaussian_elimination,
                           (linear_systems.triangularize, linear_systems.back_substitution)),
    "lu": Reading("lu", "lu_factorization", linear_systems.lu_decomposition,
                  (lu_steps, linear_systems.forward_substitution, linear_systems.back_substitution)),
    "cholesky": Reading("cholesky", "cholesky", linear_systems.cholesky,
                        (cholesky_steps, linear_systems.forward_substitution, linear_systems.back_substitution)),
    "fill_in": Reading("fill_in", "fill_in", linear_systems.fill_in,
                       (linear_systems.cholesky, linear_systems.reordered, linear_systems.envelope,
                        linear_systems.reverse_cuthill_mckee)),
    "cg": Reading("cg", "cg", linear_systems.conjugate_gradient,
                  (linear_systems.jacobi_preconditioner, linear_systems.steepest_descent, linear_systems.norm)),
    "conditioning": Reading("conditioning", "conditioning", linear_systems.condition_number,
                            (linear_systems.singular_values, linear_systems.norm)),
    "newton": Reading("newton", "newton", roots.newton_phi,
                      (roots.fixed_point_iteration,)),
    "fixed": Reading("fixed", "fixed_point", roots.fixed_point_iteration,
                     (roots.newton_phi,)),
    "points": Reading("points", "discrete", combine,
                      (least_squares.normal_equations, least_squares.discrete_inner_product)),
    "function": Reading("function", "continuous", combine,
                        (least_squares.normal_equations, least_squares.continuous_inner_product)),
    "monomial": Reading("monomial", "orthogonal_basis", least_squares.normal_equations,
                        (combine, least_squares.continuous_inner_product, linear_systems.cholesky,
                         linear_systems.cholesky_solve)),
    "orthogonal": Reading("orthogonal", "orthogonal_basis", least_squares.orthogonal_coefficients,
                          (combine, least_squares.continuous_inner_product)),
    "polynomial": Reading("polynomial", "polynomial", interpolation.barycentric,
                          (interpolation.barycentric_weights,)),
    "linear": Reading("linear", "interpolation_error", interpolation.piecewise_linear,
                      (interpolation.interval_of,)),
    "hermite": Reading("hermite", "hermite", interpolation.piecewise_hermite,
                       (interpolation.cubic_hermite, interpolation.hermite_basis, interpolation.interval_of)),
    "trapezoidal": Reading("trapezoidal", "newton_cotes", integration.trapezoidal),
    "simpson": Reading("simpson", "newton_cotes", integration.simpson),
    "gauss_legendre": Reading("gauss_legendre", "gauss_legendre", integration.gauss_legendre,
                              (integration.gauss_points, integration.legendre_rule, integration.legendre,
                               integration.legendre_guess, roots.newton)),
    "euler": Reading("euler", "euler", ode.euler_step,
                     (ode.march, ode.euler_amplification, ode.runge_kutta4_step)),
    "rk4": Reading("rk4", "runge_kutta", ode.runge_kutta4_step,
                   (ode.march, ode.runge_kutta4_amplification, ode.euler_step)),
}

CHAPTER_READINGS = {
    3: ("elimination", "lu", "cholesky", "cg", "conditioning"),
    2: ("newton", "fixed"),
    4: ("points", "function", "monomial", "orthogonal"),
    5: ("polynomial", "linear", "hermite"),
    6: ("trapezoidal", "simpson", "gauss_legendre"),
    7: ("euler", "rk4"),
}

APART_READINGS = {               # the readings of the laboratories a chapter opens in a window of their own
    3: ("fill_in",),
}

# The laboratories that open apart (a window of their own; a layer over the page on the web): the request a command
# sends (Lab.link) -> the laboratory's key, the keys of its title, overline and heading, and its reading.
APART = {
    "fill_in": ("linear.fill_in", ("lab.fill.window.title", "lab.fill.window.overline", "lab.fill.window.heading"), "fill_in"),
    "cg_convergence": ("linear.cg", ("lab.cg.window.title", "lab.cg.window.overline", "lab.cg.window.heading"), "cg"),
}

def reading_for(chapter: int, state, settings: dict) -> Reading:
    """Choose the small unit from the mode currently producing the experiment."""
    if chapter == 3:
        key = "conditioning" if state.stage == "assess" else (state.method or "elimination")
    elif chapter == 2:
        key = state.method
    elif chapter == 4:
        key = settings.get("kind", "monomial") if state.mode == "basis" else state.mode
    elif chapter == 5:
        key = "polynomial" if state.strategy == "lagrange" else state.strategy
    elif chapter == 6:
        key = state.method
    else:
        key = state.focus or "euler"
    return READINGS[key]
