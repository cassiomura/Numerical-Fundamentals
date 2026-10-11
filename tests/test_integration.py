# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_integration.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import integration
from numerical_fundamentals.validation.analysis import _matches
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.integration import legendre_rule
from numerical_fundamentals.validation.records.integration import gauss_legendre, simpson, trapezoidal
from numerical_fundamentals.validation.problems import IntegrationProblem

def integral(f, a, b, exact=None, max_derivative=None) -> IntegrationProblem:
    return IntegrationProblem(parse(f, ("x",)), (float(a), float(b)), exact, max_derivative)

LOG10 = integral("log10(x)", 6, 10, exact=3.5939146)

# Book Table 2.1, n + 1 points: (z_i, w_i) for z_i >= 0, 8 decimals as printed
TABLE_2_1 = {2: [(0.57735027, 1.0)],
             3: [(0.0, 0.88888889), (0.77459667, 0.55555556)],
             4: [(0.33998104, 0.65214515), (0.86113631, 0.34785485)],
             5: [(0.0, 0.56888889), (0.53846931, 0.47862867), (0.90617985, 0.23692689)]}

@pytest.mark.parametrize("points", sorted(TABLE_2_1))
def test_legendre_rule_is_the_book_table_2_1(points):
    nodes, weights = legendre_rule(points)
    printed = sorted((round(z, 8), round(w, 8)) for z, w in zip(nodes, weights, strict=True) if z >= -1e-15)
    assert printed == sorted((abs(z), w) for z, w in TABLE_2_1[points])

@pytest.mark.parametrize("points", [1, 2, 6, 10, 20])
def test_legendre_rule_agrees_with_numpy(points):
    nodes, weights = legendre_rule(points)
    reference_nodes, reference_weights = np.polynomial.legendre.leggauss(points)
    assert nodes == pytest.approx(list(reference_nodes), abs=1e-14)
    assert weights == pytest.approx(list(reference_weights), abs=1e-14)

@pytest.mark.parametrize("points", [1, 2, 3, 5])
def test_gauss_legendre_is_exact_up_to_degree_2n_minus_1(points):
    nodes, weights = legendre_rule(points)
    for degree in range(2 * points):
        exact = 0.0 if degree % 2 else 2 / (degree + 1)
        assert sum(w * z ** degree for z, w in zip(nodes, weights, strict=True)) == pytest.approx(exact, abs=1e-14)
    degree = 2 * points                                       # the first degree it misses
    assert sum(w * z ** degree for z, w in zip(nodes, weights, strict=True)) != pytest.approx(2 / (degree + 1))

def test_book_example_1_3_trapezoids():
    """Every printed term c_i f(x_i) agrees with the book; its sum, accumulated with 8 digits, is 3.5933118 in the book
    and 3.59331166 in double (the case's known difference)."""
    problem = integral("log10(x)", 6, 10, exact=3.5939146, max_derivative=math.log10(math.e) / 36)
    result = trapezoidal(problem, subintervals=8)
    printed = ("0.77815125", "1.6258267", "1.6901961", "1.7501225", "1.80618", "1.8588379", "1.908485", "1.9554472", "1.0")
    assert all(_matches(p, v, 0) for p, v in zip(printed, result.table.column("cf"), strict=True))
    assert not _matches("3.5933118", result.value, 0) and result.value == pytest.approx(3.5933117, abs=1e-7)
    assert result.bounds[0].bound == pytest.approx(0.0010053113, rel=1e-8)
    assert result.bounds[0].satisfied

def test_book_examples_1_4_and_1_5_simpson():
    problem = integral("log10(x)", 6, 10, exact=3.5939146, max_derivative=6 * math.log10(math.e) / 6 ** 4)
    assert simpson(problem, subintervals=2).value == pytest.approx(3.5936742, abs=1e-7)
    result = simpson(problem, subintervals=8)
    assert result.value == pytest.approx(3.5939136, abs=2e-7)              # the book, with 8 digits, prints 3.5939136
    assert result.bounds[0].bound == pytest.approx(4 ** 5 / (2880 * 4 ** 4) * 6 * math.log10(math.e) / 6 ** 4, rel=1e-15)
    # The book prints 2.792528e-6 (and "2800" for 2880 in the formula): its intermediate values were rounded; the
    # formula (1.21) gives 2.7925314e-6, 1.2e-6 relative away.
    assert abs(result.bounds[0].bound - 2.792528e-6) / 2.792528e-6 < 2e-6

def test_simpson_needs_an_even_number_of_subintervals():
    result = simpson(LOG10, subintervals=3)
    assert result.failed and result.value is None

def test_book_example_2_1_gauss_three_points_against_simpson():
    problem = integral("x^4 + 1", -1, 1, exact=2.4)
    assert gauss_legendre(problem, points=3).value == pytest.approx(2.4, abs=1e-14)
    assert round(simpson(problem, subintervals=2).value, 7) == 2.6666667

def test_gauss_legendre_maps_the_interval():
    problem = integral("exp(x)", 0, 1, exact=math.e - 1)
    result = gauss_legendre(problem, points=4)
    assert result.value == pytest.approx(math.e - 1, abs=1e-8)
    assert result.function_evaluations == 4
    assert all(0 < x < 1 for x in result.table.column("x"))

def test_the_cores_on_plain_functions():
    assert integration.trapezoidal(lambda x: x, 0.0, 1.0, 4) == 0.5
    assert integration.simpson(lambda x: x ** 3, 0.0, 2.0, 2) == pytest.approx(4.0)           # exact for cubics
    assert integration.gauss_legendre(lambda x: x ** 5, -1.0, 2.0, 3) == pytest.approx((64 - 1) / 6)


def test_legendre_rule_uses_newton_of_chapter_2():
    """The story told by the code: the Gauss points are found by roots.newton, the method of chapter 2."""
    import numpy as np

    from numerical_fundamentals import integration, roots
    assert integration.newton is roots.newton
    for n in range(2, 13):
        points, weights = integration.legendre_rule(n)
        z, w = np.polynomial.legendre.leggauss(n)
        assert max(abs(a - b) for a, b in zip(points, z, strict=True)) < 1e-14
        assert max(abs(a - b) for a, b in zip(weights, w, strict=True)) < 1e-14
    assert integration.legendre_guess(4, 0) == pytest.approx(0.8660, abs=1e-3)      # near the largest root 0.8611


def test_legendre_roots_reproduce_the_book_table():
    """Humes 6.2, Table 2.1, four points: the roots of P_4 and their weights, every printed digit."""
    from numerical_fundamentals.validation.problems import LegendreProblem
    from numerical_fundamentals.validation.records.integration import legendre_roots
    result = legendre_roots(LegendreProblem(4))
    assert [round(z, 8) for z in result.table.column("z")] == [-0.86113631, -0.33998104, 0.33998104, 0.86113631]
    assert [round(w, 8) for w in result.table.column("w")] == [0.34785485, 0.65214515, 0.65214515, 0.34785485]
    assert all(1 <= steps <= 6 for steps in result.table.column("steps"))
    assert result.value == tuple(result.table.column("z"))
    assert all(step["iterates"][-1] == z for step, z in zip(result.steps, result.value, strict=True))
