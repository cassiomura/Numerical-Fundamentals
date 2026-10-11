# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: records/least_squares.py
# ==============================================================================
"""Records of chapter 4: the core of least_squares.py run on a case, with the normal system row by row, its condition
number, the distance from f to the family and the orthogonality of the residual."""
import math

import numpy as np

from numerical_fundamentals import least_squares
from numerical_fundamentals.linear_systems import SingularMatrixError, condition_number
from numerical_fundamentals.validation.problems import LeastSquaresProblem
from numerical_fundamentals.validation.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

def inner_product_of(problem: LeastSquaresProblem):
    if problem.discrete:
        return least_squares.discrete_inner_product(problem.x)
    return least_squares.continuous_inner_product(*problem.interval)

def target(problem: LeastSquaresProblem):
    """f as a function of x: the expression, or (table) the value at each tabulated x."""
    if problem.discrete:
        table = dict(zip(problem.x, problem.y, strict=True))
        return lambda x: table[x]
    return problem.f.value_at

COLUMNS = (Column("k", "k"), Column("g", r"g_k(x)"), Column("gram", r"(g_k\,|\,g_0) \ldots (g_k\,|\,g_m)"),
           Column("rhs", r"(g_k\,|\,f)"), Column("a", r"a_k"))

def normal_equations(problem: LeastSquaresProblem) -> MethodResult:
    inner, f = inner_product_of(problem), target(problem)
    basis = [g.value_at for g in problem.basis]
    m = len(basis)
    G = [[inner(basis[l], basis[k]) for k in range(m)] for l in range(m)]
    c = [inner(basis[l], f) for l in range(m)]
    labels = [g.text for g in problem.basis]
    singular = False
    try:
        with np.errstate(divide="ignore", invalid="ignore"):
            a = least_squares.normal_equations(basis, f, inner)
            singular = not np.all(np.isfinite(a))
            if not singular:
                kappa = condition_number(np.array(G))
    except (SingularMatrixError, ValueError, ZeroDivisionError):
        singular = True
    if singular:
        rows = tuple((k, labels[k], tuple(G[k]), c[k], "") for k in range(m))
        return MethodResult("normal_equations", None, IterationTable("Normal system", COLUMNS, rows), StopReason.SINGULAR)
    rows = tuple((k, labels[k], tuple(G[k]), c[k], a[k]) for k in range(m))

    def g(x: float) -> float:
        return sum(coefficient * gk(x) for coefficient, gk in zip(a, basis, strict=True))

    def r(x: float) -> float:
        return f(x) - g(x)
    orthogonality = max(abs(inner(r, gk)) for gk in basis)
    residual = math.sqrt(max(inner(r, r), 0.0))
    bound = ErrorBound("Residual orthogonal to every g_k (measured)", r"\max_k |(f - g\,|\,g_k)|", float("inf"), orthogonality)
    steps = tuple({"row": k, "coefficients": tuple(a), "kappa": kappa, "residual": residual} for k in range(m))
    return MethodResult("normal_equations", tuple(a), IterationTable("Normal system", COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=(bound,))
