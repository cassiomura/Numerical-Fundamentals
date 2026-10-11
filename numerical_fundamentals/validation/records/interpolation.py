# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                      Title: records/interpolation.py
# ==============================================================================
"""Records of chapter 5: the cores of interpolation.py run on a case, with the Vandermonde system row by row, the
Lagrange basis at x-bar, the truncation error bound (4.2) and the error measured against f."""
import math

import numpy as np

from numerical_fundamentals import interpolation
from numerical_fundamentals.linear_systems import SingularMatrixError, condition_number
from numerical_fundamentals.validation.problems import InterpolationProblem
from numerical_fundamentals.validation.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

def polynomial(problem: InterpolationProblem, values=None):
    """p(x) as a function: Lagrange's form for a table of values, the Vandermonde coefficients when slopes are given."""
    values = problem.values if values is None else values
    if problem.slopes is None:
        return lambda x: interpolation.lagrange(problem.nodes, values, x)
    a = interpolation.vandermonde(problem.nodes, values, problem.slopes)
    return lambda x: interpolation.horner(a, x)

def _nodal_product(problem: InterpolationProblem) -> float:
    """|(x - x_0)(x - x_1) ... (x - x_n)| at x-bar."""
    return math.prod(abs(problem.point - x) for x in problem.nodes)

def _bounds(problem: InterpolationProblem, value: float) -> tuple[ErrorBound, ...]:
    """The book's bound (4.2) against the truncation error alone (f exact at the nodes), and the total error measured
    with the table's own values, which adds the error of the data."""
    if problem.f is None:
        return ()
    fx = problem.f.value_at(problem.point)
    bounds = []
    if problem.max_derivative is not None and problem.slopes is None:
        bound = _nodal_product(problem) / math.factorial(problem.conditions) * problem.max_derivative
        exact_data = polynomial(problem, [problem.f.value_at(x) for x in problem.nodes])
        bounds.append(ErrorBound("Truncation error (4.2): f exact at the nodes",
                                 r"|E(\bar{x})| \leq \frac{|(\bar{x} - x_0)\cdots(\bar{x} - x_n)|}{(n+1)!}\,\max_I |f^{(n+1)}|",
                                 bound=bound, actual=abs(fx - exact_data(problem.point))))
    bounds.append(ErrorBound("Total error with the table's values (measured)", r"|f(\bar{x}) - p(\bar{x})|",
                             bound=float("inf"), actual=abs(fx - value)))
    return tuple(bounds)

VANDERMONDE_COLUMNS = (Column("i", "i"), Column("condition", r"\mathrm{condition}"), Column("row", r"\mathrm{row\ of\ } X"),
                       Column("y", r"y_i"), Column("a", r"a_i"))

def _conditions(problem: InterpolationProblem) -> list[tuple[str, float, float]]:
    """("value", x_i, y_i) for each node, followed by ("slope", x_i, y'_i) where a slope is given."""
    rows = []
    for i, x in enumerate(problem.nodes):
        rows.append(("value", x, problem.values[i]))
        if problem.slopes is not None and problem.slopes[i] is not None:
            rows.append(("slope", x, problem.slopes[i]))
    return rows

def vandermonde(problem: InterpolationProblem) -> MethodResult:
    conditions = _conditions(problem)
    m = len(conditions)
    X = [[x ** j if kind == "value" else (j * x ** (j - 1) if j else 0.0) for j in range(m)] for kind, x, _ in conditions]
    labels = [f"p({x:.6g}) = {y:.6g}" if kind == "value" else f"p'({x:.6g}) = {y:.6g}" for kind, x, y in conditions]
    try:
        a = interpolation.vandermonde(problem.nodes, problem.values, problem.slopes)
        kappa = condition_number(np.array(X))
    except (SingularMatrixError, ZeroDivisionError):
        rows = tuple((i, labels[i], tuple(X[i]), conditions[i][2], "") for i in range(m))
        return MethodResult("vandermonde", None, IterationTable("Xa = y", VANDERMONDE_COLUMNS, rows), StopReason.SINGULAR)
    value = interpolation.horner(a, problem.point)
    rows = tuple((i, labels[i], tuple(X[i]), conditions[i][2], a[i]) for i in range(m))
    steps = tuple({"row": i, "coefficients": tuple(a), "kappa": kappa} for i in range(m))
    return MethodResult("vandermonde", value, IterationTable("Xa = y", VANDERMONDE_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_bounds(problem, value))

LAGRANGE_COLUMNS = (Column("i", "i"), Column("x", r"x_i"), Column("y", r"y_i"), Column("L", r"L_i(\bar{x})"),
                    Column("term", r"y_i\,L_i(\bar{x})"))

def lagrange(problem: InterpolationProblem) -> MethodResult:
    value = interpolation.lagrange(problem.nodes, problem.values, problem.point)
    rows = []
    for i, (x, y) in enumerate(zip(problem.nodes, problem.values, strict=True)):
        L = interpolation.lagrange_basis(problem.nodes, i, problem.point)
        rows.append((i, x, y, L, y * L))
    steps = tuple({"row": i} for i in range(len(rows)))
    return MethodResult("lagrange", value, IterationTable("Lagrange", LAGRANGE_COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=steps, bounds=_bounds(problem, value))
