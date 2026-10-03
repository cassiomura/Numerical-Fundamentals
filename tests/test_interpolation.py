# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_interpolation.py
# ==============================================================================
import math
from fractions import Fraction as F

import numpy as np
import pytest

from numerical_fundamentals.arithmetic import DoubleArithmetic, ExactArithmetic, FloatingPointSystem
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.interpolation import interpolant, lagrange, piecewise_interpolant, vandermonde
from numerical_fundamentals.problems import InterpolationProblem

def table(nodes, values, point, slopes=None, f=None, max_derivative=None) -> InterpolationProblem:
    fractions = lambda xs: tuple(F(str(v)) for v in xs)                       # noqa: E731
    return InterpolationProblem(fractions(nodes), fractions(values), F(str(point)),
                                None if slopes is None else tuple(None if s is None else F(str(s)) for s in slopes),
                                None if f is None else parse(f, ("x",)), max_derivative)

EX_1_1 = table([1.3, 1.4, 1.5], [3.669, 4.055, 4.482], 1.32)
EX_4_1 = table([1.0, 1.1, 1.2], [2.718, 3.004, 3.320], 1.05, f="exp(x)", max_derivative=3.32)

def test_book_example_1_1_vandermonde():
    result = vandermonde(EX_1_1, ExactArithmetic())
    assert [a.fraction() for a in result.table.column("a")] == [F("2.382"), F("-1.675"), F("2.05")]
    assert result.value.fraction() == F("3.74292")

def test_book_example_2_1_lagrange():
    result = lagrange(EX_1_1, ExactArithmetic())
    assert [v.fraction() for v in result.table.column("L")] == [F("0.72"), F("0.36"), F("-0.08")]
    assert result.value.fraction() == F("3.74292")

def test_book_example_4_1_four_digits_and_the_truncation_bound():
    result = lagrange(EX_4_1, FloatingPointSystem(digits=4))
    assert result.value.fraction() == F("2.857")
    truncation = result.bounds[0]
    assert truncation.bound == pytest.approx(0.0002075)
    assert truncation.satisfied                             # |e^1.05 - p_e(1.05)|, exact data at the nodes
    total = result.bounds[1]
    assert total.actual > truncation.bound                  # the 4-digit data add their own error (chapter 1)

def test_hermite_cantilever_is_reproduced_exactly():
    """v(x) = x^2 (3 - x) / 6 (tip load, L = 1): v and v' at both ends give the cubic itself (the beam element)."""
    problem = table([0, 1], [0, F(1, 3)], 0.5, slopes=[0, 0.5], f="x^2*(3 - x)/6")
    result = vandermonde(problem, ExactArithmetic())
    assert [a.fraction() for a in result.table.column("a")] == [0, 0, F(1, 2), F(-1, 6)]
    assert result.value.fraction() == F(5, 48)

def test_hermite_basis_function_of_the_beam():
    problem = table([0, 1], [1, 0], 0.5, slopes=[0, 0])
    result = vandermonde(problem, ExactArithmetic())
    assert [a.fraction() for a in result.table.column("a")] == [1, 0, -3, 2]       # N1 = 1 - 3x^2 + 2x^3

def test_lagrange_basis_is_the_bar_shape_functions():
    """CAE Fundamentals' 3-node bar: nodes r = -1, +1, 0; N1 = -r(1 - r)/2, N2 = r(1 + r)/2, N3 = 1 - r^2."""
    problem = table([-1, 1, 0], [0, 1, 0.375], 0.5)
    result = lagrange(problem, ExactArithmetic())
    r = F(1, 2)
    assert [v.fraction() for v in result.table.column("L")] == [-r * (1 - r) / 2, r * (1 + r) / 2, 1 - r * r]
    assert result.value.fraction() == F("0.65625")

def test_the_interpolant_agrees_with_numpy():
    xs, ys = [0.0, 0.5, 1.5, 2.0], [1.0, -2.0, 0.5, 3.0]
    p = interpolant(xs, ys)
    coefficients = np.polyfit(xs, ys, 3)
    for x in (0.2, 1.1, 2.5):
        assert p(x) == pytest.approx(np.polyval(coefficients, x))

def test_runge_global_interpolation_diverges_where_piecewise_converges():
    f = lambda x: 1 / (1 + 25 * x * x)                                         # noqa: E731
    grid = [-1 + 2 * k / 1000 for k in range(1001)]
    def error(p):
        return max(abs(f(x) - p(x)) for x in grid)
    nodes = lambda n: [-1 + 2 * k / n for k in range(n + 1)]                  # noqa: E731
    assert error(interpolant(nodes(20), [f(x) for x in nodes(20)])) > error(interpolant(nodes(10), [f(x) for x in nodes(10)])) > 1
    p1, p1_fine = (piecewise_interpolant(nodes(n), [f(x) for x in nodes(n)], 1) for n in (40, 80))
    assert error(p1_fine) < error(p1) / 3                                      # O(h^2)
    p2 = piecewise_interpolant(nodes(80), [f(x) for x in nodes(80)], 2)
    assert error(p2) < error(p1_fine)

def test_vandermonde_counts_operations_and_reports_the_condition_number():
    result = vandermonde(EX_1_1, DoubleArithmetic())
    assert result.operations.total > 0
    assert math.isclose(float(result.value), 3.74292, rel_tol=1e-12)
    assert result.steps[-1]["kappa"] > 1000            # nodes 0.1 apart: the columns 1, x, x^2 are nearly parallel
