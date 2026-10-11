# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_roots_newton.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import roots
from numerical_fundamentals.validation.analysis import _matches
from numerical_fundamentals.validation.convergence import errors, method_order, observed_order
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.validation.problems import NonlinearSystemProblem, RootProblem
from numerical_fundamentals.validation.records.roots import newton, newton_system, secant
from numerical_fundamentals.validation.results import StopReason

ROOT = 0.45018361129487355
F2X = RootProblem(parse("2*x - cos(x)"), df=parse("2 + sin(x)"), x0=math.pi / 8, x1=math.pi / 4, exact=ROOT)

def test_the_cores_on_plain_functions():
    iterates = roots.newton(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 1e-12)
    assert iterates[:3] == [1.0, 1.5, 1.5 - (1.5 ** 2 - 2) / 3]
    assert iterates[-1] == pytest.approx(math.sqrt(2), abs=1e-15)
    secants = roots.secant(lambda x: x * x - 2, 1.0, 2.0, 1e-12)
    assert secants[:3] == [1.0, 2.0, 2.0 - 2.0 / 3.0]
    with pytest.raises(ZeroDivisionError):            # f'(x0) = 0: the core does not hide it, the record reads it
        roots.newton(lambda x: x * x - 1, lambda x: 2 * x, 0.0, 1e-8)

def test_book_example_3_6_every_printed_digit():
    """Humes 2.3c, Example 3.6: from pi/8, 0.4508, 0.4502 (the book in 4 digits; every printed digit agrees)."""
    result = newton(F2X, precision=1e-4)
    book = ("0.3927", "0.4508", "0.4502")
    assert all(_matches(printed, x, 0) for printed, x in zip(book, result.table.column("x")[:3], strict=True))
    assert result.stop_reason is StopReason.PRECISION_REACHED

def test_quadratic_convergence_in_double():
    result = newton(F2X, precision=1e-15)
    assert observed_order(errors(result.iterates, ROOT)) == pytest.approx(2, abs=0.3)
    assert result.function_evaluations == 2 * (len(result.iterates) - 1)      # f and f' at every step

def test_secant_order_is_the_golden_ratio_with_one_evaluation_per_step():
    result = secant(F2X, precision=1e-12)
    assert not result.stop_reason.failure
    assert method_order("secant", result.iterates, ROOT) == pytest.approx(1.618, abs=0.25)   # x0, x1 are given, not computed
    assert result.function_evaluations == len(result.iterates) - 1

def test_double_root_converges_only_linearly():
    result = newton(RootProblem(parse("(x - 1)^2"), df=parse("2*(x - 1)"), x0=2, exact=1.0), precision=1e-12)
    assert observed_order(errors(result.iterates, 1.0)) == pytest.approx(1, abs=0.1)

def test_zero_derivative_stops():
    result = newton(RootProblem(parse("x^2 - 1"), df=parse("2*x"), x0=0), precision=1e-8)
    assert result.stop_reason is StopReason.ZERO_DERIVATIVE and result.failed
    assert result.table.column("x") == [0.0]

def test_convexity_conditions_hold_for_the_middle_root():
    """e^(-x) - 2x^2 - 0.5 on [-ln 4, -1]: the four conditions hold, Newton converges from any x0 in it."""
    problem = RootProblem(parse("exp(-x) - 2*x^2 - 0.5"), df=parse("-exp(-x) - 4*x"), d2f=parse("exp(-x) - 4"),
                          interval=(-math.log(4), -1), x0=-math.log(4), exact=-1.1591262240183688)
    result = newton(problem, precision=1e-3)
    assert all(h.holds for h in result.hypotheses)
    assert abs(result.value - problem.exact) <= 1e-3

def test_bad_start_violates_the_conditions():
    problem = RootProblem(parse("cos(x)"), df=parse("-sin(x)"), d2f=parse("-cos(x)"), interval=(0.1, 3), x0=0.1,
                          exact=math.pi / 2)
    result = newton(problem, precision=1e-10)
    assert not all(h.holds for h in result.hypotheses)
    assert abs(result.value - math.pi / 2) > 1                 # it converged, but to another root
    assert not result.bounds                                    # the certificate proves a root near 7 pi/2, not a bound on x-bar
    assert result.hypotheses[-1].holds is False and "another root" in result.hypotheses[-1].description

def test_conditions_on_an_interval_outside_the_domain_do_not_raise():
    """x ln x - 3.2 on [0, 4]: ln 0 is undefined, so condition i) cannot be checked; it fails, it does not raise."""
    problem = RootProblem(parse("x*ln(x) - 3.2"), df=parse("ln(x) + 1"), d2f=parse("1/x"), interval=(0, 4), x0=3,
                          exact=2.954165523278883)
    result = newton(problem, precision=1e-10)
    assert not result.stop_reason.failure and not result.hypotheses[0].holds

def test_an_iterate_outside_the_domain_is_a_stop():
    result = newton(RootProblem(parse("ln(x)"), df=parse("1/x"), x0=3), precision=1e-10)
    assert result.stop_reason is StopReason.OUT_OF_DOMAIN

def test_secant_with_equal_values_stops():
    """f(x_n) = f(x_{n-1}): the secant is horizontal and the next point does not exist."""
    result = secant(RootProblem(parse("x^2 - 4"), x0=-1, x1=1), precision=1e-10)
    assert result.stop_reason is StopReason.ZERO_DERIVATIVE

def test_book_example_5_1_newton_for_systems():
    """x^2 + y^2 = 2, x^2 - y^2 = 1 from (1, 1): x = 1.25, 1.225, 1.2247; y = 0.75, 0.7083, 0.7071 (book p. 31)."""
    xy = ("x", "y")
    problem = NonlinearSystemProblem((parse("x^2 + y^2 - 2", xy), parse("x^2 - y^2 - 1", xy)),
                                     ((parse("2*x", xy), parse("2*y", xy)), (parse("2*x", xy), parse("-2*y", xy))),
                                     xy, (1.0, 1.0), (1.5 ** 0.5, 0.5 ** 0.5))
    result = newton_system(problem, precision=1e-10)
    xs = [row[1] for row in result.table.rows[1:4]]
    assert xs == [pytest.approx(p, abs=5e-5) for p in [(1.25, 0.75), (1.225, 0.7083), (1.2247, 0.7071)]]
    assert not result.failed and abs(result.value[0] - 1.5 ** 0.5) < 1e-12
    singular = newton_system(NonlinearSystemProblem(problem.F, problem.J, xy, (0.0, 0.0)), precision=1e-10)
    assert singular.stop_reason is StopReason.SINGULAR

def test_newton_system_core_solves_by_elimination():
    iterates = roots.newton_system(lambda v: np.array([v[0] ** 2 + v[1] ** 2 - 2, v[0] ** 2 - v[1] ** 2 - 1]),
                                   lambda v: np.array([[2 * v[0], 2 * v[1]], [2 * v[0], -2 * v[1]]]), [1, 1], 1e-12)
    assert list(iterates[1]) == [1.25, 0.75]
