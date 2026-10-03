# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_least_squares.py
# ==============================================================================
import math
from fractions import Fraction as F

import numpy as np
import pytest

from numerical_fundamentals.arithmetic import DoubleArithmetic, ExactArithmetic, FloatingPointSystem
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.least_squares import normal_equations
from numerical_fundamentals.problems import LeastSquaresProblem

def discrete(basis, x, y) -> LeastSquaresProblem:
    return LeastSquaresProblem(tuple(parse(g, ("x",)) for g in basis), x=tuple(F(str(v)) for v in x),
                               y=tuple(F(str(v)) for v in y))

def continuous(basis, f, a, b) -> LeastSquaresProblem:
    return LeastSquaresProblem(tuple(parse(g, ("x",)) for g in basis), f=parse(f, ("x",)), interval=(F(str(a)), F(str(b))))

def coefficients(result) -> list[float]:
    return [float(a) for a in result.value]

def test_book_example_2_1_regression_line():
    result = normal_equations(discrete(["1", "x"], [0, 1, 2, 3, 4], [0, 1, 1, 4, 4]), ExactArithmetic())
    assert [[v.fraction() for v in row] for row in result.table.column("gram")] == [[5, 10], [10, 30]]
    assert [v.fraction() for v in result.table.column("rhs")] == [10, 31]
    assert [a.fraction() for a in result.value] == [F(-1, 5), F(11, 10)]

def test_book_example_3_1_four_digits_and_the_books_sign_slip():
    """The book's (g1|f) = 6.76 takes cos 4.5 as +0.2108; with cos 4.5 = -0.2108 the sum is 4.946."""
    problem = discrete(["x", "cos(x)"], [0, 1.5, 3, 4.5, 6], [1.00, 1.57, 2.00, 4.30, 7.00])
    result = normal_equations(problem, FloatingPointSystem(digits=4))
    assert [[float(v) for v in row] for row in result.table.column("gram")] == [[67.5, 1.948], [1.948, 2.951]]
    assert [float(v) for v in result.table.column("rhs")] == [69.71, 4.946]

def test_book_example_3_2_continuous_line_for_exp():
    result = normal_equations(continuous(["1", "x"], "exp(x)", 0, 1), DoubleArithmetic())
    assert coefficients(result) == pytest.approx([4 * math.e - 10, 18 - 6 * math.e], abs=1e-12)

def test_book_example_5_3_legendre_basis_gives_a_diagonal_system():
    t = "(2*x/pi - 1)"
    result = normal_equations(continuous(["1", t, f"(3*{t}^2 - 1)/2"], "sin(x)", 0, "3.141592653589793"), DoubleArithmetic())
    gram = [float(v) for row in result.table.column("gram") for v in row]
    assert gram == pytest.approx([math.pi, 0, 0, 0, math.pi / 3, 0, 0, 0, math.pi / 5], abs=1e-13)
    assert coefficients(result) == pytest.approx([2 / math.pi, 0, 10 / math.pi * (1 - 12 / math.pi ** 2)], abs=1e-13)

def test_the_residual_is_orthogonal_to_the_basis():
    result = normal_equations(discrete(["1", "x", "x^2"], [0, 1, 2, 3, 4, 5], [1, 0, 3, 2, 6, 5]), DoubleArithmetic())
    orthogonality = result.bounds[0]
    assert orthogonality.actual < 1e-12

def test_agrees_with_numpy_lstsq():
    x, y = [0.0, 0.5, 1.2, 2.0, 2.4, 3.1], [1.0, 1.4, 2.1, 1.9, 3.3, 2.8]
    result = normal_equations(discrete(["1", "x", "sin(x)"], x, y), DoubleArithmetic())
    design = np.column_stack([np.ones(len(x)), x, np.sin(x)])
    reference = np.linalg.lstsq(design, y, rcond=None)[0]
    assert coefficients(result) == pytest.approx(list(reference), abs=1e-12)

def test_monomials_on_0_1_give_the_hilbert_matrix():
    result = normal_equations(continuous(["1", "x", "x^2", "x^3"], "exp(x)", 0, 1), DoubleArithmetic())
    gram = [float(v) for row in result.table.column("gram") for v in row]
    assert gram == pytest.approx([1 / (i + j + 1) for i in range(4) for j in range(4)], abs=1e-15)
    assert result.steps[-1]["kappa"] > 1e4
