# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_interpolation.py
# ==============================================================================
import numpy as np
import pytest

from numerical_fundamentals import interpolation
from numerical_fundamentals.validation.analysis import _matches
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.validation.problems import InterpolationProblem
from numerical_fundamentals.validation.records.interpolation import lagrange, vandermonde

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

def test_runge_global_interpolation_diverges_where_the_lines_converge():
    f = lambda x: 1 / (1 + 25 * x * x)                                         # noqa: E731
    grid = interpolation.equally_spaced_nodes(1001)
    def error(p):
        return max(abs(f(x) - p(x)) for x in grid)
    def global_p(n):
        xs = interpolation.equally_spaced_nodes(n)
        w = interpolation.barycentric_weights(xs)
        return lambda x: interpolation.barycentric(xs, w, [f(v) for v in xs], x)
    def lines(n):
        xs = interpolation.equally_spaced_nodes(n)
        return lambda x: interpolation.piecewise_linear(xs, [f(v) for v in xs], x)
    assert error(global_p(21)) > error(global_p(11)) > 1
    assert error(lines(81)) < error(lines(41)) / 3                             # O(h^2): about 4 when h halves

# ------------------------------------------------------------------------------ the cores of the redesigned pages
def runge(x):
    return 1 / (1 + 25 * x * x)

@pytest.mark.parametrize("n", [3, 4, 5, 8, 11, 21])
def test_node_distributions(n):
    uniform, chebyshev = interpolation.equally_spaced_nodes(n), interpolation.chebyshev_lobatto_nodes(n)
    for nodes in (uniform, chebyshev):
        assert len(nodes) == n and nodes[0] == -1.0 and nodes[-1] == 1.0
        assert all(a < b for a, b in zip(nodes, nodes[1:], strict=False))                    # listed from -1 to 1, distinct
        assert all(nodes[i] == -nodes[n - 1 - i] for i in range(n))            # exactly symmetric
    assert chebyshev == pytest.approx(sorted(np.cos(np.arange(n) * np.pi / (n - 1))), abs=1e-15)
    assert uniform == pytest.approx(list(np.linspace(-1, 1, n)), abs=1e-15)
    if n % 2:
        assert uniform[n // 2] == 0.0 and chebyshev[n // 2] == 0.0

def test_barycentric_passes_through_the_nodes_without_dividing_by_zero():
    nodes = interpolation.chebyshev_lobatto_nodes(9)
    values = [runge(x) for x in nodes]
    weights = interpolation.barycentric_weights(nodes)
    for x, y in zip(nodes, values, strict=True):
        assert interpolation.barycentric(nodes, weights, values, x) == y      # exactly, returned as given
    for x in (-0.93, -0.1, 0.37, 0.999):
        assert interpolation.barycentric(nodes, weights, values, x) == pytest.approx(interpolation.lagrange(nodes, values, x), abs=1e-13)

@pytest.mark.parametrize("degree", [0, 1, 2, 4, 6])
def test_lagrange_reproduces_polynomials_of_degree_below_n(degree):
    """n = 7 nodes: every polynomial of degree at most 6 is its own interpolant, in both evaluations."""
    def q(x):
        return sum((-0.7) ** k * x ** k for k in range(degree + 1))
    nodes = [-1.0, -0.6, -0.15, 0.2, 0.5, 0.8, 1.3]
    values = [q(x) for x in nodes]
    weights = interpolation.barycentric_weights(nodes)
    for x in interpolation.equally_spaced_nodes(41, -1.2, 1.4):
        assert interpolation.barycentric(nodes, weights, values, x) == pytest.approx(q(x), abs=1e-12)
        assert interpolation.lagrange(nodes, values, x) == pytest.approx(q(x), abs=1e-12)

def test_divided_differences_are_newtons_form_of_the_book():
    """Humes 5.3, Example 3.1: x = 0, 1, 3, 4; y = -5, 1, 25, 55 -> f[x0] = -5, f[x0,x1] = 6, f[x0,x1,x2] = 2, f[...] = 1."""
    assert interpolation.divided_differences([0, 1, 3, 4], [-5, 1, 25, 55]) == [-5, 6, 2, 1]

def test_piecewise_linear_reproduces_affine_functions_and_is_local():
    nodes = [-1.0, -0.4, 0.1, 0.25, 1.0]                                       # uneven pieces
    values = [3 - 2 * x for x in nodes]
    for x in interpolation.equally_spaced_nodes(57):
        assert interpolation.piecewise_linear(nodes, values, x) == pytest.approx(3 - 2 * x, abs=1e-14)
    changed = list(values)
    changed[2] += 1.0
    assert interpolation.piecewise_linear(nodes, changed, 0.6) == interpolation.piecewise_linear(nodes, values, 0.6)
    assert interpolation.interval_of(nodes, -1.0) == 0 and interpolation.interval_of(nodes, 1.0) == 3
    assert interpolation.interval_of(nodes, 0.1) == 1                         # a node belongs to the piece on its left

def test_hermite_basis_matches_one_condition_each():
    value = [interpolation.hermite_basis(t) for t in (0.0, 1.0)]
    slope = [interpolation.hermite_basis_slopes(t) for t in (0.0, 1.0)]
    assert [list(v) for v in value] == [[1, 0, 0, 0], [0, 0, 1, 0]]
    assert [list(v) for v in slope] == [[0, 1, 0, 0], [0, 0, 0, 1]]

@pytest.mark.parametrize("x0, x1", [(0.0, 1.0), (0.0, 2.0), (-1.3, 0.45), (2.0, 2.25)])
def test_the_four_hermite_conditions_on_intervals_of_any_length(x0, x1):
    y0, y1, m0, m1 = 0.4, -1.1, 2.5, -0.7
    assert interpolation.cubic_hermite(x0, x1, y0, y1, m0, m1, x0) == pytest.approx(y0, abs=1e-14)
    assert interpolation.cubic_hermite(x0, x1, y0, y1, m0, m1, x1) == pytest.approx(y1, abs=1e-14)
    assert interpolation.cubic_hermite_slope(x0, x1, y0, y1, m0, m1, x0) == pytest.approx(m0, abs=1e-13)
    assert interpolation.cubic_hermite_slope(x0, x1, y0, y1, m0, m1, x1) == pytest.approx(m1, abs=1e-13)
    h, x = 1e-6, x0 + 0.37 * (x1 - x0)                                         # the slope is the derivative of the value
    numeric = (interpolation.cubic_hermite(x0, x1, y0, y1, m0, m1, x + h)
               - interpolation.cubic_hermite(x0, x1, y0, y1, m0, m1, x - h)) / (2 * h)
    assert interpolation.cubic_hermite_slope(x0, x1, y0, y1, m0, m1, x) == pytest.approx(numeric, rel=1e-6)

def test_hermite_reproduces_cubics_with_exact_slopes():
    def c(x):
        return 1.5 - x + 0.75 * x ** 2 - 0.4 * x ** 3
    def dc(x):
        return -1 + 1.5 * x - 1.2 * x ** 2
    def d2c(x):
        return 1.5 - 2.4 * x
    nodes = [-1.0, -0.2, 0.5, 2.0]
    values, slopes = [c(x) for x in nodes], [dc(x) for x in nodes]
    for x in interpolation.equally_spaced_nodes(61, -1.0, 2.0):
        assert interpolation.piecewise_hermite(nodes, values, slopes, x) == pytest.approx(c(x), abs=1e-13)
    k = interpolation.interval_of(nodes, 0.9)
    assert interpolation.cubic_hermite_curvature(nodes[k], nodes[k + 1], values[k], values[k + 1], slopes[k], slopes[k + 1],
                                                 0.9) == pytest.approx(d2c(0.9), abs=1e-12)

def test_piecewise_hermite_is_c1_but_not_c2_at_the_junctions():
    nodes = interpolation.equally_spaced_nodes(6)
    values = [runge(x) for x in nodes]
    slopes = [-50 * x / (1 + 25 * x * x) ** 2 for x in nodes]
    for k in range(1, len(nodes) - 1):
        left = (nodes[k - 1], nodes[k], values[k - 1], values[k], slopes[k - 1], slopes[k])
        right = (nodes[k], nodes[k + 1], values[k], values[k + 1], slopes[k], slopes[k + 1])
        x = nodes[k]
        assert interpolation.cubic_hermite(*left, x) == pytest.approx(interpolation.cubic_hermite(*right, x), abs=1e-15)
        assert interpolation.cubic_hermite_slope(*left, x) == pytest.approx(interpolation.cubic_hermite_slope(*right, x), abs=1e-12)
        assert abs(interpolation.cubic_hermite_curvature(*left, x) - interpolation.cubic_hermite_curvature(*right, x)) > 1e-3

def test_the_hermite_case_is_the_cubic_of_the_hermite_basis():
    """Hermite_two_points (sin x, values and slopes at 0 and pi/2) by the Vandermonde system and by the basis: one cubic."""
    import math
    result = vandermonde(table([0, math.pi / 2], [0, 1], math.pi / 4, slopes=[1, 0]))
    assert interpolation.cubic_hermite(0, math.pi / 2, 0, 1, 1, 0, math.pi / 4) == pytest.approx(result.value, abs=1e-14)
    assert f"{result.value:.5f}" == "0.69635"

def test_chebyshev_nodes_beat_equally_spaced_ones_on_runge_beyond_a_few_nodes():
    grid = interpolation.equally_spaced_nodes(2001)
    def error(nodes):
        weights, values = interpolation.barycentric_weights(nodes), [runge(x) for x in nodes]
        return max(abs(runge(x) - interpolation.barycentric(nodes, weights, values, x)) for x in grid)
    for n in (11, 15, 21):
        assert error(interpolation.chebyshev_lobatto_nodes(n)) < error(interpolation.equally_spaced_nodes(n)) / 10
    assert error(interpolation.chebyshev_lobatto_nodes(5)) > error(interpolation.equally_spaced_nodes(5))   # not with 5 nodes

def test_the_new_cores_agree_with_scipy():
    interpolate = pytest.importorskip("scipy.interpolate")
    nodes = interpolation.chebyshev_lobatto_nodes(13)
    values = [runge(x) for x in nodes]
    slopes = [-50 * x / (1 + 25 * x * x) ** 2 for x in nodes]
    weights = interpolation.barycentric_weights(nodes)
    reference = interpolate.BarycentricInterpolator(nodes, values)
    hermite = interpolate.CubicHermiteSpline(nodes, values, slopes)
    for x in interpolation.equally_spaced_nodes(37):
        assert interpolation.barycentric(nodes, weights, values, x) == pytest.approx(float(reference(x)), abs=1e-13)
        assert interpolation.piecewise_hermite(nodes, values, slopes, x) == pytest.approx(float(hermite(x)), abs=1e-13)
        assert interpolation.piecewise_linear(nodes, values, x) == pytest.approx(float(np.interp(x, nodes, values)), abs=1e-14)
