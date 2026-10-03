# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5, polynomial interpolation (Humes et al. 1984, chapter 5): the polynomial through a table by the
Vandermonde system Xa = y (1) and in Lagrange's form (2), with the truncation error (4.1) and its bound (4.2).

Chosen for the finite element solver of CAE Fundamentals: its shape functions are Lagrange polynomials (the 3-node
bar), and its beam element builds the Hermite cubic by a Vandermonde system with rows for v and v' (here: slopes).
Beyond the book, piecewise interpolation, the interpolant of the finite element method. The book's Newton form and
Newton-Gregory are left out: the solver does not use them.
"""
import math
from collections.abc import Callable
from fractions import Fraction

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic
from numerical_fundamentals.linear_systems import back_substitution, condition_number, triangularize
from numerical_fundamentals.problems import InterpolationProblem
from numerical_fundamentals.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

# ------------------------------------------------------------------------------
# The interpolant in double (figures, errors, Compare)
# ------------------------------------------------------------------------------
def interpolant(nodes, values, slopes=None) -> Callable[[float], float]:
    """p(x) through (x_i, y_i), and with p'(x_i) = y'_i where a slope is given (Hermite: the node counted twice, the
    divided difference f[x_i, x_i] = y'_i). Built once by divided differences, evaluated by nested multiplication."""
    z, f = [], []
    for i, x in enumerate(nodes):
        repeat = 2 if slopes is not None and slopes[i] is not None else 1
        z += [float(x)] * repeat
        f += [float(values[i])] * repeat
    slope_at = {float(nodes[i]): float(s) for i, s in enumerate(slopes or ()) if s is not None}
    coefficients, column = [f[0]], list(f)
    for order in range(1, len(z)):
        column = [slope_at[z[i]] if z[i + order] == z[i] else (column[i + 1] - column[i]) / (z[i + order] - z[i])
                  for i in range(len(column) - 1)]
        coefficients.append(column[0])

    def p(x: float) -> float:
        value = coefficients[-1]
        for k in range(len(coefficients) - 2, -1, -1):
            value = value * (x - z[k]) + coefficients[k]
        return value
    return p

def piecewise_interpolant(nodes, values, degree: int) -> Callable[[float], float]:
    """Beyond the book: the finite element interpolant. Consecutive groups of degree + 1 nodes (sharing their end
    nodes) each carry their own Lagrange polynomial: P1 (linear) or P2 (quadratic) elements."""
    if (len(nodes) - 1) % degree:
        raise ValueError(f"{len(nodes)} nodes do not split into elements of degree {degree}")
    elements = [(float(nodes[k]), float(nodes[k + degree]), interpolant(nodes[k:k + degree + 1], values[k:k + degree + 1]))
                for k in range(0, len(nodes) - 1, degree)]

    def p(x: float) -> float:
        for _, high, polynomial in elements:
            if x <= high:
                return polynomial(x)
        return elements[-1][2](x)
    return p

def _nodal_product(problem: InterpolationProblem) -> Fraction:
    """|(x - x_0)(x - x_1) ... (x - x_n)| at x-bar, a node with a slope counted twice."""
    product = Fraction(1)
    for i, x in enumerate(problem.nodes):
        repeat = 2 if problem.slopes is not None and problem.slopes[i] is not None else 1
        product *= abs(problem.point - x) ** repeat
    return product

def _bounds(problem: InterpolationProblem, value) -> tuple[ErrorBound, ...]:
    """The book's bound (4.2) against the truncation error alone (f exact at the nodes), and the total error measured
    with the table's own values, which adds the error of the data and of the arithmetic."""
    if problem.f is None:
        return ()
    x = float(problem.point)
    fx = problem.f.value_at(x)
    bounds = []
    if problem.max_derivative is not None and problem.slopes is None:
        m = problem.conditions
        bound = float(_nodal_product(problem)) / math.factorial(m) * problem.max_derivative
        exact_data = interpolant(problem.nodes, [problem.f.value_at(float(v)) for v in problem.nodes])
        bounds.append(ErrorBound("Truncation error (4.2): f exact at the nodes",
                                 r"|E(\bar{x})| \leq \frac{|(\bar{x} - x_0)\cdots(\bar{x} - x_n)|}{(n+1)!}\,\max_I |f^{(n+1)}|",
                                 bound=bound, actual=abs(fx - exact_data(x))))
    bounds.append(ErrorBound("Total error with the table's values (measured)", r"|f(\bar{x}) - p(\bar{x})|",
                             bound=float("inf"), actual=abs(fx - float(value))))
    return tuple(bounds)

# ------------------------------------------------------------------------------
# Vandermonde
# ------------------------------------------------------------------------------
VANDERMONDE_COLUMNS = (Column("i", "i"), Column("condition", r"\mathrm{condition}"), Column("row", r"\mathrm{row\ of\ } X"),
                       Column("y", r"y_i"), Column("a", r"a_i"))

def _conditions(problem: InterpolationProblem) -> list[tuple[str, Fraction, Fraction]]:
    """("value", x_i, y_i) for each node, followed by ("slope", x_i, y'_i) where a slope is given (the order of the
    beam element: v1, v1', v2, v2')."""
    rows = []
    for i, x in enumerate(problem.nodes):
        rows.append(("value", x, problem.values[i]))
        if problem.slopes is not None and problem.slopes[i] is not None:
            rows.append(("slope", x, problem.slopes[i]))
    return rows

def vandermonde(problem: InterpolationProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """
    The interpolating polynomial p(x) = a_0 + a_1 x + ... + a_n x^n by the linear system Xa = y (Humes et al. 1984,
    5.1, Proposition 1.1, Example 1.1): row i is (1, x_i, x_i^2, ..., x_i^n). A slope y'_i adds the row of
    p'(x_i) = a_1 + 2 a_2 x_i + ... (Hermite), as CAE Fundamentals' beam element does with [A]{C} = {V}. Solved by
    Gaussian elimination with partial pivoting (chapter 3); p(x-bar) by nested multiplication.
    """
    start = arithmetic.count.copy()
    conditions = _conditions(problem)
    m = len(conditions)
    X = tuple(tuple(x ** j if kind == "value" else (j * x ** (j - 1) if j else Fraction(0)) for j in range(m))
              for kind, x, _ in conditions)
    kappa = condition_number(X)
    T = triangularize(X, [[y] for _, _, y in conditions], arithmetic, "partial")
    labels = [f"p({_text(x)}) = {_text(y)}" if kind == "value" else f"p'({_text(x)}) = {_text(y)}" for kind, x, y in conditions]
    if T.singular_at is not None:
        rows = tuple((i, labels[i], X[i], conditions[i][2], "") for i in range(m))
        return MethodResult("vandermonde", None, IterationTable("Xa = y", VANDERMONDE_COLUMNS, rows), StopReason.SINGULAR,
                            operations=arithmetic.count - start)
    a = back_substitution(T.rows, [row[m] for row in T.rows], arithmetic)
    x = arithmetic.number(problem.point)
    value = a[m - 1]
    for j in range(m - 2, -1, -1):
        value = value * x + a[j]
    rows = tuple((i, labels[i], X[i], conditions[i][2], a[i]) for i in range(m))
    steps = tuple({"row": i, "coefficients": tuple(a), "kappa": kappa} for i in range(m))
    return MethodResult("vandermonde", value, IterationTable("Xa = y", VANDERMONDE_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_bounds(problem, value), operations=arithmetic.count - start)

def _text(value: Fraction) -> str:
    return f"{float(value):.6g}"

# ------------------------------------------------------------------------------
# Lagrange
# ------------------------------------------------------------------------------
LAGRANGE_COLUMNS = (Column("i", "i"), Column("x", r"x_i"), Column("y", r"y_i"), Column("L", r"L_i(\bar{x})"),
                    Column("term", r"y_i\,L_i(\bar{x})"))

def lagrange(problem: InterpolationProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """
    The interpolating polynomial in Lagrange's form (Humes et al. 1984, 5.2, (2.1) to (2.3), Example 2.1):
    L_i(x) = prod_{j != i} (x - x_j) / (x_i - x_j), so L_i(x_j) = delta_ij, and p(x) = sum_i y_i L_i(x). No system to
    solve: the L_i are the shape functions N_i of a finite element with these nodes.
    """
    start = arithmetic.count.copy()
    x = arithmetic.number(problem.point)
    nodes = [arithmetic.number(v) for v in problem.nodes]
    total, rows = None, []
    for i, xi in enumerate(nodes):
        numerator = denominator = None
        for j, xj in enumerate(nodes):
            if j != i:
                numerator = (x - xj) if numerator is None else numerator * (x - xj)
                denominator = (xi - xj) if denominator is None else denominator * (xi - xj)
        L = numerator / denominator if numerator is not None else arithmetic.number(1)
        term = L * arithmetic.number(problem.values[i])
        total = term if total is None else total + term
        rows.append((i, problem.nodes[i], problem.values[i], L, term))
    steps = tuple({"row": i} for i in range(len(rows)))
    return MethodResult("lagrange", total, IterationTable("Lagrange", LAGRANGE_COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=steps, bounds=_bounds(problem, total), operations=arithmetic.count - start)
