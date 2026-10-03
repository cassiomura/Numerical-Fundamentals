# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_interpolation.py
# ==============================================================================
import numpy as np
import pytest

from numerical_fundamentals import interpolation
from numerical_fundamentals.analysis import _matches, piecewise_interpolant
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.problems import InterpolationProblem
from numerical_fundamentals.records.interpolation import lagrange, vandermonde

def table(nodes, values, point, slopes=None, f=None, max_derivative=None) -> InterpolationProblem:
    return InterpolationProblem(tuple(map(float, nodes)), tuple(map(float, values)), float(point),
                                None if slopes is None else tuple(None if s is None else float(s) for s in slopes),
                                None if f is None else parse(f, ("x",)), max_derivative)

EX_1_1 = table([1.3, 1.4, 1.5], [3.669, 4.055, 4.482], 1.32)
EX_4_1 = table([1.0, 1.1, 1.2], [2.718, 3.004, 3.320], 1.05, f="exp(x)", max_derivative=3.32)

def test_book_example_1_1_vandermonde_every_printed_digit():
    result = vandermonde(EX_1_1)
    assert all(_matches(printed, a, 0) for printed, a in zip(("2.382", "-1.675", "2.05"), result.table.column("a"), strict=True))
    assert _matches("3.74292", result.value, 0)
    assert result.steps[-1]["kappa"] > 1000            # nodes 0.1 apart: the columns 1, x, x^2 are nearly parallel

def test_book_example_2_1_lagrange_every_printed_digit():
    result = lagrange(EX_1_1)
    assert all(_matches(printed, L, 0) for printed, L in zip(("0.72", "0.36", "-0.08"), result.table.column("L"), strict=True))
    assert _matches("3.74292", result.value, 0)

def test_book_example_4_1_and_the_truncation_bound():
    result = lagrange(EX_4_1)
    assert _matches("2.857", result.value, 0)
    truncation = result.bounds[0]
    assert truncation.bound == pytest.approx(0.0002075)
    assert truncation.satisfied                             # |e^1.05 - p_e(1.05)|, exact data at the nodes
    total = result.bounds[1]
    assert total.actual > truncation.bound                  # the table's values, e^x to 4 digits, add their own error

def test_hermite_cantilever_is_reproduced():
    """v(x) = x^2 (3 - x) / 6 (tip load, L = 1): v and v' at both ends give the cubic itself."""
    result = vandermonde(table([0, 1], [0, 1 / 3], 0.5, slopes=[0, 0.5], f="x^2*(3 - x)/6"))
    assert result.table.column("a") == pytest.approx([0, 0, 0.5, -1 / 6], abs=1e-15)
    assert result.value == pytest.approx(5 / 48, abs=1e-15)

def test_hermite_basis_function():
    result = vandermonde(table([0, 1], [1, 0], 0.5, slopes=[0, 0]))
    assert result.table.column("a") == pytest.approx([1, 0, -3, 2], abs=1e-14)       # N1 = 1 - 3x^2 + 2x^3

def test_lagrange_basis_of_three_nodes():
    """Nodes r = -1, +1, 0: L_1 = -r(1 - r)/2, L_2 = r(1 + r)/2, L_3 = 1 - r^2."""
    r = 0.5
    result = lagrange(table([-1, 1, 0], [0, 1, 0.375], r))
    assert result.table.column("L") == pytest.approx([-r * (1 - r) / 2, r * (1 + r) / 2, 1 - r * r])
    assert result.value == pytest.approx(0.65625)

def test_the_cores_agree_with_numpy():
    xs, ys = [0.0, 0.5, 1.5, 2.0], [1.0, -2.0, 0.5, 3.0]
    coefficients = np.polyfit(xs, ys, 3)
    a = interpolation.vandermonde(xs, ys)
    for x in (0.2, 1.1, 2.5):
        assert interpolation.lagrange(xs, ys, x) == pytest.approx(np.polyval(coefficients, x))
        assert interpolation.horner(a, x) == pytest.approx(np.polyval(coefficients, x))

def test_runge_global_interpolation_diverges_where_piecewise_converges():
    f = lambda x: 1 / (1 + 25 * x * x)                                         # noqa: E731
    grid = [-1 + 2 * k / 1000 for k in range(1001)]
    def error(p):
        return max(abs(f(x) - p(x)) for x in grid)
    nodes = lambda n: [-1 + 2 * k / n for k in range(n + 1)]                  # noqa: E731
    def global_p(n):
        xs = nodes(n)
        return lambda x: interpolation.lagrange(xs, [f(v) for v in xs], x)
    assert error(global_p(20)) > error(global_p(10)) > 1
    p1, p1_fine = (piecewise_interpolant(nodes(n), [f(x) for x in nodes(n)], 1) for n in (40, 80))
    assert error(p1_fine) < error(p1) / 3                                      # O(h^2)
    p2 = piecewise_interpolant(nodes(80), [f(x) for x in nodes(80)], 2)
    assert error(p2) < error(p1_fine)
