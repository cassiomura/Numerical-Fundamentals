# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_roots_newton.py
# ==============================================================================
import math
from fractions import Fraction as F

import pytest

from numerical_fundamentals.arithmetic import FloatingPointSystem
from numerical_fundamentals.convergence import errors, method_order, observed_order
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.problems import RootProblem
from numerical_fundamentals.results import StopReason
from numerical_fundamentals.roots import newton, secant

ROOT = 0.45018361129487355
F2X = RootProblem(parse("2*x - cos(x)"), df=parse("2 + sin(x)"), x0=math.pi / 8, x1=math.pi / 4, exact=ROOT)

def test_book_example_3_6_four_digits():
    """Humes 2.3c, Example 3.6: from pi/8, 0.4508, 0.4502; in 4 digits f(0.4502) is exactly zero."""
    result = newton(F2X, precision=1e-4, arithmetic=FloatingPointSystem(digits=4))
    assert result.table.column("x") == [F("0.3927"), F("0.4508"), F("0.4502")]
    assert result.stop_reason is StopReason.EXACT_ZERO

def test_quadratic_convergence_in_double():
    result = newton(F2X, precision=1e-15)
    assert observed_order(errors(result.iterates, ROOT)) == pytest.approx(2, abs=0.3)

def test_secant_order_is_the_golden_ratio():
    result = secant(F2X, precision=1e-12)
    assert not result.stop_reason.failure          # near the root f may be exactly 0 in double: EXACT_ZERO is a success
    assert method_order("secant", result.iterates, ROOT) == pytest.approx(1.618, abs=0.25)   # x0, x1 are given, not computed

def test_double_root_converges_only_linearly():
    result = newton(RootProblem(parse("(x - 1)^2"), df=parse("2*(x - 1)"), x0=2, exact=1.0), precision=1e-12)
    assert observed_order(errors(result.iterates, 1.0)) == pytest.approx(1, abs=0.1)

def test_zero_derivative_stops():
    result = newton(RootProblem(parse("x^2 - 1"), df=parse("2*x"), x0=0), precision=1e-8)
    assert result.stop_reason is StopReason.ZERO_DERIVATIVE and result.failed

def test_convexity_conditions_hold_for_the_middle_root():
    """e^(-x) - 2x^2 - 0.5 on [-ln 4, -1]: the four conditions hold, Newton converges from any x0 in it."""
    problem = RootProblem(parse("exp(-x) - 2*x^2 - 0.5"), df=parse("-exp(-x) - 4*x"), d2f=parse("exp(-x) - 4"),
                          interval=(-math.log(4), -1), x0=-math.log(4), exact=-1.1591262240183688)
    result = newton(problem, precision=1e-3)
    assert all(h.holds for h in result.hypotheses)
    assert abs(float(result.value) - problem.exact) <= 1e-3

def test_bad_start_violates_the_conditions():
    problem = RootProblem(parse("cos(x)"), df=parse("-sin(x)"), d2f=parse("-cos(x)"), interval=(0.1, 3), x0=0.1,
                          exact=math.pi / 2)
    result = newton(problem, precision=1e-10)
    assert not all(h.holds for h in result.hypotheses)
    assert abs(float(result.value) - math.pi / 2) > 1          # it converged, but to another root
    assert not result.bounds                                    # the certificate proves a root near 7 pi/2, not a bound on x-bar
    assert result.hypotheses[-1].holds is False and "another root" in result.hypotheses[-1].description

def test_conditions_on_an_interval_outside_the_domain_do_not_raise():
    """x ln x - 3.2 on [0, 4]: ln 0 is undefined, so condition i) cannot be checked; it fails, it does not raise."""
    problem = RootProblem(parse("x*ln(x) - 3.2"), df=parse("ln(x) + 1"), d2f=parse("1/x"), interval=(0, 4), x0=3,
                          exact=2.954165523278883)
    result = newton(problem, precision=1e-10)
    assert not result.stop_reason.failure and not result.hypotheses[0].holds

def test_secant_with_equal_values_stops():
    """f(x_n) = f(x_{n-1}): the secant is horizontal and the next point does not exist."""
    result = secant(RootProblem(parse("x^2 - 4"), x0=-1, x1=1), precision=1e-10)
    assert result.stop_reason is StopReason.ZERO_DERIVATIVE

def test_book_example_5_1_newton_for_systems():
    """x^2 + y^2 = 2, x^2 - y^2 = 1 from (1, 1): x = 1.25, 1.225, 1.2247; y = 0.75, 0.7083, 0.7071 (book p. 31)."""
    from numerical_fundamentals.problems import NonlinearSystemProblem
    from numerical_fundamentals.roots import newton_system
    problem = NonlinearSystemProblem((parse("x^2 + y^2 - 2", ("x", "y")), parse("x^2 - y^2 - 1", ("x", "y"))),
                                     ((parse("2*x", ("x", "y")), parse("2*y", ("x", "y"))),
                                      (parse("2*x", ("x", "y")), parse("-2*y", ("x", "y")))),
                                     ("x", "y"), (1.0, 1.0), (1.5 ** 0.5, 0.5 ** 0.5))
    result = newton_system(problem, precision=1e-10)
    xs = [tuple(float(v) for v in row[1]) for row in result.table.rows[1:4]]
    assert xs == [pytest.approx(p, abs=5e-5) for p in [(1.25, 0.75), (1.225, 0.7083), (1.2247, 0.7071)]]
    assert not result.failed and abs(float(result.value[0]) - 1.5 ** 0.5) < 1e-12
    singular = newton_system(NonlinearSystemProblem(problem.F, problem.J, ("x", "y"), (0.0, 0.0)), precision=1e-10)
    assert singular.stop_reason is StopReason.SINGULAR
