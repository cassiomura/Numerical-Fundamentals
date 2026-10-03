# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: integration.py
# ==============================================================================
"""
Chapter 6, numerical integration (Humes et al. 1984, chapter 6): integrate the interpolating polynomial. The
repeated trapezoidal rule (1a) and Simpson's rule (1b), with their error bounds, and the Gauss-Legendre formulas (2),
whose points and weights are computed here, not copied from a table.

legendre_rule(n) is the reusable piece: the n points and weights on [-1, 1] for any n, the ones a finite element
code tabulates for its element integrals.
"""
import math

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic
from numerical_fundamentals.problems import IntegrationProblem
from numerical_fundamentals.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

# ------------------------------------------------------------------------------
# Gauss-Legendre points and weights
# ------------------------------------------------------------------------------
def legendre(n: int, x: float) -> tuple[float, float]:
    """P_n(x) and P_n'(x) by the three-term recurrence k P_k = (2k - 1) x P_(k-1) - (k - 1) P_(k-2), P_0 = 1, P_1 = x,
    and P_n' = n (x P_n - P_(n-1)) / (x^2 - 1)."""
    previous, current = 1.0, x
    for k in range(2, n + 1):
        previous, current = current, ((2 * k - 1) * x * current - (k - 1) * previous) / k
    return current, n * (x * current - previous) / (x * x - 1)

def legendre_rule(n: int, tolerance: float = 1e-15, max_iterations: int = 100) -> tuple[list[float], list[float]]:
    """
    The n-point Gauss-Legendre rule on [-1, 1] (Humes et al. 1984, 6.2, (2.8) to (2.10), Table 2.1): the points z_i are
    the n roots of the Legendre polynomial P_n, all real, distinct and inside (-1, 1) (Theorem 2.1), found by Newton's
    method (chapter 2) from z = cos(pi (i + 3/4) / (n + 1/2)); the weights w_i = integral of L_i over [-1, 1] equal
    2 / ((1 - z_i^2) P_n'(z_i)^2). Exact for every polynomial of degree up to 2n - 1. Returned in increasing order.
    """
    if n < 1:
        raise ValueError("a Gauss-Legendre rule needs at least one point")
    if n == 1:
        return [0.0], [2.0]
    nodes, weights = [], []
    for i in range(n):
        z = math.cos(math.pi * (i + 0.75) / (n + 0.5))
        for _ in range(max_iterations):
            value, slope = legendre(n, z)
            step = value / slope
            z -= step
            if abs(step) <= tolerance:
                break
        _, slope = legendre(n, z)
        nodes.append(z)
        weights.append(2 / ((1 - z * z) * slope * slope))
    order = sorted(range(n), key=lambda k: nodes[k])
    return [nodes[k] for k in order], [weights[k] for k in order]

# ------------------------------------------------------------------------------
# Newton-Cotes: trapezoids and Simpson
# ------------------------------------------------------------------------------
RULE_COLUMNS = (Column("i", "i"), Column("x", r"x_i"), Column("f", r"f(x_i)"), Column("c", r"c_i"), Column("cf", r"c_i\,f(x_i)"))

def _measured(problem: IntegrationProblem, value, bound: ErrorBound | None) -> tuple[ErrorBound, ...]:
    actual = abs(problem.exact - float(value)) if problem.exact is not None else None
    if bound is not None:
        return (ErrorBound(bound.description, bound.latex, bound.bound, actual),)
    if actual is None:
        return ()
    return (ErrorBound("Error against the exact integral (measured)", r"\left|\int_a^b f - I\right|", float("inf"), actual),)

def _newton_cotes(name: str, problem: IntegrationProblem, arithmetic: Arithmetic, subintervals: int,
                  coefficient, factor: int) -> tuple:
    """The rules h/factor * sum c_i f(x_i), x_i = a + i h, h = (b - a)/n: the table, the value and the evaluations."""
    a, b = (arithmetic.number(v) for v in problem.interval)
    h = (b - a) / subintervals
    rows, total = [], None
    for i in range(subintervals + 1):
        x = a + h * i
        fx = problem.f.at(arithmetic, x)
        c = coefficient(i)
        term = fx * c
        total = term if total is None else total + term
        rows.append((i, x, fx, c, term))
    value = h / factor * total
    return value, rows

def trapezoidal(problem: IntegrationProblem, arithmetic: Arithmetic = DOUBLE, subintervals: int = 4) -> MethodResult:
    """
    The repeated trapezoidal rule (Humes et al. 1984, 6.1a, (1.10), Examples 1.2 and 1.3): integrate the piecewise
    linear interpolant, h/2 [f_0 + 2 f_1 + ... + 2 f_(n-1) + f_n]. Error (1.11), bound (1.12):
    |E_T| <= (b - a)^3 / (12 n^2) max |f''|, of order h^2.
    """
    start = arithmetic.count.copy()
    n = subintervals
    value, rows = _newton_cotes("trapezoidal", problem, arithmetic, n, lambda i: 1 if i in (0, n) else 2, 2)
    bound = None
    if problem.max_derivative is not None:
        length = float(problem.interval[1] - problem.interval[0])
        bound = ErrorBound("Trapezoids (1.12)", r"|E_T| \leq \frac{(b-a)^3}{12\,n^2}\,\max_{[a,b]} |f''|",
                           length ** 3 / (12 * n * n) * problem.max_derivative)
    steps = tuple({"row": i, "subintervals": n} for i in range(len(rows)))
    return MethodResult("trapezoidal", value, IterationTable("Trapezoids", RULE_COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=steps, bounds=_measured(problem, value, bound), operations=arithmetic.count - start,
                        function_evaluations=n + 1)

def simpson(problem: IntegrationProblem, arithmetic: Arithmetic = DOUBLE, subintervals: int = 4) -> MethodResult:
    """
    The repeated Simpson rule (Humes et al. 1984, 6.1b, (1.19), Examples 1.4 and 1.5): integrate the parabola through
    each pair of subintervals, h/3 [f_0 + 4 f_1 + 2 f_2 + ... + 4 f_(2m-1) + f_(2m)], with an even number 2m of
    subintervals. Error (1.20), bound (1.21): |E_T| <= (b - a)^5 / (2880 m^4) max |f^(4)|, of order h^4.
    """
    start = arithmetic.count.copy()
    n = subintervals
    if n % 2:
        return MethodResult("simpson", None, IterationTable("Simpson", RULE_COLUMNS, ()), StopReason.INVALID_PARAMETER)
    value, rows = _newton_cotes("simpson", problem, arithmetic, n, lambda i: 1 if i in (0, n) else (4 if i % 2 else 2), 3)
    bound = None
    if problem.max_derivative is not None:
        length, m = float(problem.interval[1] - problem.interval[0]), n // 2
        bound = ErrorBound("Simpson (1.21)", r"|E_T| \leq \frac{(b-a)^5}{2880\,m^4}\,\max_{[a,b]} |f^{(4)}|",
                           length ** 5 / (2880 * m ** 4) * problem.max_derivative)
    steps = tuple({"row": i, "subintervals": n} for i in range(len(rows)))
    return MethodResult("simpson", value, IterationTable("Simpson", RULE_COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=steps, bounds=_measured(problem, value, bound), operations=arithmetic.count - start,
                        function_evaluations=n + 1)

# ------------------------------------------------------------------------------
# Gauss-Legendre
# ------------------------------------------------------------------------------
GAUSS_COLUMNS = (Column("i", "i"), Column("z", r"z_i"), Column("w", r"w_i"), Column("x", r"x_i"), Column("f", r"f(x_i)"),
                 Column("wf", r"w_i\,f(x_i)"))

def gauss_legendre(problem: IntegrationProblem, arithmetic: Arithmetic = DOUBLE, points: int = 2) -> MethodResult:
    """
    The Gauss-Legendre formula with n points (Humes et al. 1984, 6.2, (2.9), Example 2.1): the points z_i and weights
    w_i of legendre_rule(n) on [-1, 1], moved to [a, b] by x = ((b - a) z + (a + b)) / 2, and
    integral ~ (b - a)/2 sum w_i f(x_i). Choosing the points as well as the weights doubles the degree: exact up to
    2n - 1 with n evaluations of f.
    """
    start = arithmetic.count.copy()
    nodes, weights = legendre_rule(points)
    a, b = (arithmetic.number(v) for v in problem.interval)
    half, middle = (b - a) / 2, (a + b) / 2
    rows, total = [], None
    for i, (z, w) in enumerate(zip(nodes, weights, strict=True)):
        zi, wi = arithmetic.number(z), arithmetic.number(w)
        x = half * zi + middle
        fx = problem.f.at(arithmetic, x)
        term = wi * fx
        total = term if total is None else total + term
        rows.append((i + 1, zi, wi, x, fx, term))
    value = half * total
    steps = tuple({"row": i} for i in range(len(rows)))
    return MethodResult("gauss_legendre", value, IterationTable("Gauss-Legendre", GAUSS_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=steps, bounds=_measured(problem, value, None),
                        operations=arithmetic.count - start, function_evaluations=points)
