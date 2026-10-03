# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_roots_bisection.py
# ==============================================================================
import math
from fractions import Fraction as F

import pytest
from scipy.optimize import brentq

from numerical_fundamentals.arithmetic import FloatingPointSystem
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.problems import RootProblem
from numerical_fundamentals.roots import bisection, isolate_by_table
from numerical_fundamentals.results import StopReason

SQRT5 = RootProblem(parse("x^2 - 5"), interval=(2, 3), exact=math.sqrt(5))

def test_book_table_3_1():
    """Humes 2.3a, Example 3.1: sqrt(5) = 2.2421875 +- 0.0078125 in 7 rows."""
    result = bisection(SQRT5, precision=0.01)
    rows = [(i, float(a), float(b), float(x), float(eps), sign) for i, a, b, x, eps, sign in result.table.rows]
    assert rows == [(0, 2, 3, 2.5, 0.5, "-"), (1, 2, 2.5, 2.25, 0.25, "-"), (2, 2, 2.25, 2.125, 0.125, "+"),
                    (3, 2.125, 2.25, 2.1875, 0.0625, "+"), (4, 2.1875, 2.25, 2.21875, 0.03125, "+"),
                    (5, 2.21875, 2.25, 2.234375, 0.015625, "+"), (6, 2.234375, 2.25, 2.2421875, 0.0078125, "-")]
    assert result.stop_reason is StopReason.PRECISION_REACHED and not result.failed
    assert all(bound.satisfied for bound in result.bounds)

def test_book_table_3_2_two_digits_stall():
    """Humes Table 3.2: with 2 digits the bisection of x^2 - 5 stops improving at 2.3."""
    result = bisection(SQRT5, precision=0.01, arithmetic=FloatingPointSystem(digits=2))
    assert result.stop_reason is StopReason.STALLED and result.failed
    assert result.value.fraction() == F("2.3")
    assert not result.bounds[0].satisfied              # |sqrt5 - 2.3| = 0.064 > eps = 0.05: the bound needs exact arithmetic

def test_iteration_count_is_predicted():
    result = bisection(RootProblem(parse("x^2 - 2"), interval=(1, 2), exact=math.sqrt(2)), precision=1e-5)
    assert len(result.table.rows) == 17
    assert result.hypotheses[1].holds

def test_reversed_interval_no_sign_change_and_exact_zero():
    assert bisection(RootProblem(parse("x^2 - 5"), interval=(3, 2)), 0.01).table.rows == bisection(SQRT5, 0.01).table.rows
    none = bisection(RootProblem(parse("x^2 + 1"), interval=(-1, 1)), 0.01)
    assert none.stop_reason is StopReason.NO_SIGN_CHANGE and none.table.rows == () and none.value is None
    assert bisection(RootProblem(parse("x - 2.5"), interval=(2, 3)), 0.01).stop_reason is StopReason.EXACT_ZERO

def test_agrees_with_an_independent_root_finder():
    problem = RootProblem(parse("2*x - cos(x)"), interval=(0, 1))
    result = bisection(problem, precision=1e-10)
    assert float(result.value) == pytest.approx(brentq(lambda x: 2 * x - math.cos(x), 0, 1), abs=1e-10)

def test_isolation_table():
    """Humes 2.2, Example 2.1: x ln x - 3.2 changes sign between 2 and 3."""
    result = isolate_by_table(RootProblem(parse("x*ln(x) - 3.2"), points=(1, 2, 3, 4)))
    assert result.value == ((2.0, 3.0),)
    assert result.table.column("sign") == ["-", "-", "+", "+"]

def test_isolation_survives_points_outside_the_domain():
    result = isolate_by_table(RootProblem(parse("ln(x)"), points=(-1, 0.5, 2)))
    assert result.table.column("sign") == ["undefined", "-", "+"] and result.value == ((0.5, 2.0),)

def test_tiny_values_keep_their_signs():
    """f = 1e-200 (x - 1): f(a) f(b) underflows to 0 in double, but the signs still differ."""
    problem = RootProblem(f=parse("1e-200*(x - 1)"), interval=(0, 3))
    result = bisection(problem, precision=1e-6)
    assert result.stop_reason is not StopReason.NO_SIGN_CHANGE and abs(float(result.value) - 1) < 1e-6
    assert isolate_by_table(RootProblem(f=parse("1e-200*(x - 1)"), points=(0, 2))).value

def test_degenerate_interval_and_bad_precision():
    assert bisection(RootProblem(f=parse("x - 2"), interval=(2, 2)), precision=0.1).stop_reason is StopReason.NO_SIGN_CHANGE
    with pytest.raises(ValueError, match="precision"):
        bisection(RootProblem(f=parse("x^2 - 5"), interval=(2, 3)), precision=0)
