# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_least_squares.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import least_squares
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.validation.records.least_squares import normal_equations
from numerical_fundamentals.validation.problems import LeastSquaresProblem

def discrete(basis, x, y) -> LeastSquaresProblem:
    return LeastSquaresProblem(tuple(parse(g, ("x",)) for g in basis), x=tuple(map(float, x)), y=tuple(map(float, y)))

def continuous(basis, f, a, b) -> LeastSquaresProblem:
    return LeastSquaresProblem(tuple(parse(g, ("x",)) for g in basis), f=parse(f, ("x",)), interval=(float(a), float(b)))

def coefficients(result) -> list[float]:
    return list(result.value)

def test_book_example_2_1_regression_line():
    result = normal_equations(discrete(["1", "x"], [0, 1, 2, 3, 4], [0, 1, 1, 4, 4]))
    assert result.table.column("gram") == [(5, 10), (10, 30)]
    assert result.table.column("rhs") == [10, 31]
    assert coefficients(result) == pytest.approx([-0.2, 1.1], abs=1e-15)

def test_book_example_3_1_and_the_books_sign_slip():
    """The book's (g1|f) = 6.76 takes cos 4.5 as +0.2108; with cos 4.5 = -0.2108 the sum is 4.946."""
    problem = discrete(["x", "cos(x)"], [0, 1.5, 3, 4.5, 6], [1.00, 1.57, 2.00, 4.30, 7.00])
    result = normal_equations(problem)
    gram = [v for row in result.table.column("gram") for v in row]
    assert gram == pytest.approx([67.5, 1.948, 1.948, 2.951], abs=1e-3)
    assert result.table.column("rhs") == pytest.approx([69.705, 4.946], abs=1e-3)      # the book rounds 69.705 to 69.71

def test_book_example_3_2_continuous_line_for_exp():
    result = normal_equations(continuous(["1", "x"], "exp(x)", 0, 1))
    assert coefficients(result) == pytest.approx([4 * math.e - 10, 18 - 6 * math.e], abs=1e-12)

def test_book_example_5_3_legendre_basis_gives_a_diagonal_system():
    t = "(2*x/pi - 1)"
    result = normal_equations(continuous(["1", t, f"(3*{t}^2 - 1)/2"], "sin(x)", 0, math.pi))
    gram = [v for row in result.table.column("gram") for v in row]
    assert gram == pytest.approx([math.pi, 0, 0, 0, math.pi / 3, 0, 0, 0, math.pi / 5], abs=1e-13)
    assert coefficients(result) == pytest.approx([2 / math.pi, 0, 10 / math.pi * (1 - 12 / math.pi ** 2)], abs=1e-13)

def test_the_residual_is_orthogonal_to_the_basis():
    result = normal_equations(discrete(["1", "x", "x^2"], [0, 1, 2, 3, 4, 5], [1, 0, 3, 2, 6, 5]))
    orthogonality = result.bounds[0]
    assert orthogonality.actual < 1e-12

def test_agrees_with_numpy_lstsq():
    x, y = [0.0, 0.5, 1.2, 2.0, 2.4, 3.1], [1.0, 1.4, 2.1, 1.9, 3.3, 2.8]
    result = normal_equations(discrete(["1", "x", "sin(x)"], x, y))
    design = np.column_stack([np.ones(len(x)), x, np.sin(x)])
    reference = np.linalg.lstsq(design, y, rcond=None)[0]
    assert coefficients(result) == pytest.approx(list(reference), abs=1e-12)

def test_monomials_on_0_1_give_the_hilbert_matrix():
    result = normal_equations(continuous(["1", "x", "x^2", "x^3"], "exp(x)", 0, 1))
    gram = [v for row in result.table.column("gram") for v in row]
    assert gram == pytest.approx([1 / (i + j + 1) for i in range(4) for j in range(4)], abs=1e-15)
    assert result.steps[-1]["kappa"] > 1e4

def test_the_core_with_a_plain_inner_product():
    inner = least_squares.discrete_inner_product([0.0, 1.0, 2.0])
    a = least_squares.normal_equations([lambda x: 1.0, lambda x: x], lambda x: 2 * x + 1, inner)
    assert list(a) == pytest.approx([1.0, 2.0])


def test_the_normal_system_is_solved_by_cholesky():
    """The Gram matrix is symmetric positive definite (chapter 1): least squares uses Cholesky."""
    import inspect

    assert "cholesky" in inspect.getsource(least_squares.normal_equations)


def monomial(k):
    return lambda x: x ** k


def test_cholesky_solves_the_monomial_normal_systems_while_double_precision_allows():
    """Monomials on [0, 1] give Hilbert normal matrices, of order m + 1 for degree m. While eps_mach * kappa is below 1
    (up to degree 10, kappa about 5e14; the explorer goes only to degree 7) Cholesky must succeed. Beyond that the
    matrix is not positive definite to rounding, and the order of the additions decides: the factorization reaches
    degree 13 with the sum() of Python 3.11 and stops at degree 12 with the more accurate one of Python 3.12. Both are
    right; what the core owes is to stop at the negative number under the root, never to return numbers silently."""
    inner = least_squares.continuous_inner_product(0.0, 1.0)
    for m in range(13):
        basis = [monomial(k) for k in range(m + 1)]
        try:
            a = least_squares.normal_equations(basis, math.exp, inner)
        except ValueError:
            assert m > 10, m
            continue
        assert len(a) == m + 1 and all(math.isfinite(v) for v in a)


def test_a_dependent_basis_stops_as_singular_without_a_warning():
    """1, x, 2x + 1 on three points: the Gram matrix is singular, a zero pivot in Cholesky (no exception, no warning)."""
    import warnings

    from numerical_fundamentals.validation.results import StopReason

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        result = normal_equations(discrete(["1", "x", "2*x + 1"], [0, 1, 2], [1, 3, 2]))
    assert result.stop_reason == StopReason.SINGULAR
    assert result.value is None

def test_a_weighted_inner_product_counts_each_point_with_its_weight():
    product = least_squares.weighted_inner_product([0.0, 1.0, 2.0], [0.5, 1.0, 2.0])
    assert product(lambda x: x, lambda x: x + 1) == 0.5 * 0 * 1 + 1.0 * 1 * 2 + 2.0 * 2 * 3
    points = [0.1, 0.3, 0.5, 0.7, 0.9]
    equal = least_squares.weighted_inner_product(points, [0.2] * 5)
    plain = least_squares.discrete_inner_product(points)
    assert equal(math.sin, math.cos) == pytest.approx(plain(math.sin, math.cos) / 5)
    basis = [lambda x: 1.0, lambda x: x]
    scaled = least_squares.normal_equations(basis, lambda x: x * x, equal)       # a common factor does not move the fit
    assert list(scaled) == pytest.approx(list(least_squares.normal_equations(basis, lambda x: x * x, plain)))

def test_an_orthogonal_basis_gives_each_coefficient_on_its_own():
    product = least_squares.continuous_inner_product(0.0, 1.0)
    basis = [lambda x: 1.0, lambda x: 2 * x - 1, lambda x: 6 * x * x - 6 * x + 1]
    assert max(abs(product(basis[i], basis[j])) for i in range(3) for j in range(i)) < 1e-15
    assert [product(g, g) for g in basis] == pytest.approx([1.0, 1 / 3, 1 / 5])
    alone = least_squares.orthogonal_coefficients(basis, math.exp, product)
    solved = least_squares.normal_equations(basis, math.exp, product)            # the same projection, by the whole system
    assert alone == pytest.approx(list(solved), abs=1e-13)
    assert least_squares.orthogonal_coefficients(basis[:2], math.exp, product) == alone[:2]      # earlier ones kept
    assert alone[0] == pytest.approx(math.e - 1)                                 # the mean of e^x on [0, 1]
