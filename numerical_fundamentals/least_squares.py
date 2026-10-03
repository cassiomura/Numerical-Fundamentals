# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4, least squares (Humes et al. 1984, chapter 4): the g = sum a_k g_k closest to f in the norm of an inner
product, discrete (a table) or continuous (an integral). The minimum makes the residual orthogonal to every g_k, which
gives the normal system (g_l | g_k) a = (g_l | f), solved by the elimination of chapter 3; continuous inner products
are integrals computed by the Gauss-Legendre rule of chapter 6.

Orthogonality of the residual is the principle the Galerkin method is built on. Left out: the book's nonlinear
families (4) and harmonic analysis (6).
"""
import math
from fractions import Fraction

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic
from numerical_fundamentals.integration import legendre_rule
from numerical_fundamentals.linear_systems import back_substitution, condition_number, triangularize
from numerical_fundamentals.problems import LeastSquaresProblem
from numerical_fundamentals.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

QUADRATURE_POINTS = 40          # Gauss-Legendre points of a continuous inner product: exact for polynomials up to degree 79

def inner_product(problem: LeastSquaresProblem, u, v) -> float:
    """(u | v) in double: sum_i u(x_i) v(x_i) over the table, or the integral of u v over [a, b] by Gauss-Legendre."""
    if problem.discrete:
        return math.fsum(u(float(x)) * v(float(x)) for x in problem.x)
    a, b = (float(t) for t in problem.interval)
    nodes, weights = legendre_rule(QUADRATURE_POINTS)
    points = [((b - a) * z + a + b) / 2 for z in nodes]
    return (b - a) / 2 * math.fsum(w * u(x) * v(x) for x, w in zip(points, weights, strict=True))

def _target(problem: LeastSquaresProblem):
    """f as a function of x: the expression, or (table) the value at each tabulated x."""
    if problem.discrete:
        table = {float(x): float(y) for x, y in zip(problem.x, problem.y, strict=True)}
        return lambda x: table[x]
    return problem.f.value_at

COLUMNS = (Column("k", "k"), Column("g", r"g_k(x)"), Column("gram", r"(g_k\,|\,g_0) \ldots (g_k\,|\,g_m)"),
           Column("rhs", r"(g_k\,|\,f)"), Column("a", r"a_k"))

def normal_equations(problem: LeastSquaresProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """
    Least squares by the normal system (Humes et al. 1984, 4.2 and 4.3, (3.4), Examples 2.1, 3.1, 3.2 and 5.3):
    minimizing (r | r), r = f - sum a_k g_k, sets d/da_l = -2 (r | g_l) = 0, so sum_k (g_l | g_k) a_k = (g_l | f).
    A table's inner products are computed in the case's arithmetic (as the book, with 4 digits in Example 3.1); an
    integral's by Gauss-Legendre in double. The symmetric system is solved by Gaussian elimination with partial
    pivoting. With an orthogonal basis (5) it is diagonal: a_k = (g_k | f) / (g_k | g_k).
    """
    start = arithmetic.count.copy()
    basis, m = problem.basis, len(problem.basis)
    if problem.discrete:
        columns = [[g.at(arithmetic, arithmetic.number(x)) for x in problem.x] for g in basis]
        values = [arithmetic.number(y) for y in problem.y]

        def dot(u, v):
            total = None
            for p, q in zip(u, v, strict=True):
                total = p * q if total is None else total + p * q
            return total
        gram = [[dot(columns[i], columns[j]) for j in range(m)] for i in range(m)]
        rhs = [dot(columns[i], values) for i in range(m)]
    else:
        gram = [[arithmetic.number(Fraction(inner_product(problem, basis[i].value_at, basis[j].value_at))) for j in range(m)]
                for i in range(m)]
        rhs = [arithmetic.number(Fraction(inner_product(problem, basis[i].value_at, problem.f.value_at))) for i in range(m)]
    G = [[v.fraction() for v in row] for row in gram]
    kappa = condition_number(G)
    T = triangularize(G, [[v.fraction()] for v in rhs], arithmetic, "partial")
    labels = [g.text for g in basis]
    if T.singular_at is not None:
        rows = tuple((k, labels[k], tuple(gram[k]), rhs[k], "") for k in range(m))
        return MethodResult("normal_equations", None, IterationTable("Normal system", COLUMNS, rows), StopReason.SINGULAR,
                            operations=arithmetic.count - start)
    a = back_substitution(T.rows, [row[m] for row in T.rows], arithmetic)
    rows = tuple((k, labels[k], tuple(gram[k]), rhs[k], a[k]) for k in range(m))
    coefficients = [float(v) for v in a]
    f = _target(problem)

    def g(x: float) -> float:
        return math.fsum(c * gk.value_at(x) for c, gk in zip(coefficients, basis, strict=True))

    def r(x: float) -> float:
        return f(x) - g(x)
    orthogonality = max(abs(inner_product(problem, r, gk.value_at)) for gk in basis)
    residual = math.sqrt(max(inner_product(problem, r, r), 0.0))
    bound = ErrorBound("Residual orthogonal to every g_k (measured)", r"\max_k |(f - g\,|\,g_k)|", float("inf"), orthogonality)
    steps = tuple({"row": k, "coefficients": tuple(a), "kappa": kappa, "residual": residual} for k in range(m))
    return MethodResult("normal_equations", tuple(a), IterationTable("Normal system", COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=(bound,), operations=arithmetic.count - start)
