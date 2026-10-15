# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_roots_fixed_point.py
# ==============================================================================
import math

import pytest
from scipy.optimize import brentq

from numerical_fundamentals import roots
from numerical_fundamentals.validation.analysis import _matches
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.validation.problems import RootProblem
from numerical_fundamentals.validation.records.roots import contraction_constant, fixed_point
from numerical_fundamentals.validation.results import StopReason

QUARTER_PI = math.pi / 4
COS_HALF = RootProblem(parse("2*x - cos(x)"), phi=parse("cos(x)/2"), dphi=parse("-sin(x)/2"), interval=(0, QUARTER_PI),
                       x0=QUARTER_PI, exact=0.45018361129487355)

def test_the_core_is_the_iteration_and_its_stopping_test():
    """x_(n+1) = phi(x_n) until k/(1 - k) |x_n - x_(n-1)| <= precision: the core alone, on plain functions."""
    iterates = roots.fixed_point(lambda x: math.cos(x) / 2, QUARTER_PI, 0.36, 0.0002)
    assert iterates[0] == QUARTER_PI and iterates[1] == math.cos(QUARTER_PI) / 2
    assert 0.36 / 0.64 * abs(iterates[-1] - iterates[-2]) <= 0.0002 < 0.36 / 0.64 * abs(iterates[-2] - iterates[-3])

def test_book_example_3_5_every_printed_digit():
    """Humes 2.3b, Example 3.5: k <= 0.36, x0 = pi/4, x-bar = 0.4502 +- 0.0002. The book computed with 4 digits; in
    double every printed digit of its table agrees."""
    result = fixed_point(COS_HALF, precision=0.0002, contraction=0.36)
    book = ("0.7854", "0.3536", "0.4691", "0.4460", "0.4511", "0.4500", "0.4502")
    assert len(result.table.rows) == len(book)
    assert all(_matches(printed, x, 0) for printed, x in zip(book, result.table.column("x"), strict=True))
    assert result.stop_reason is StopReason.PRECISION_REACHED
    assert all(h.holds for h in result.hypotheses)

def test_contraction_constant_on_a_grid():
    assert contraction_constant(COS_HALF) == pytest.approx(math.sin(QUARTER_PI) / 2, rel=1e-6)

def test_book_table_3_4_diverges():
    phi1 = RootProblem(parse("x^2 + 0.96*x - 2.08"), phi=parse("x^2 + 1.96*x - 2.08"), dphi=parse("2*x + 1.96"),
                       interval=(1, 2), x0=1.2, exact=1.04)
    result = fixed_point(phi1, precision=1e-4)
    assert result.stop_reason is StopReason.DIVERGED and result.failed
    assert result.table.column("x")[:5] == pytest.approx([1.2, 1.712, 4.207, 23.87, 614.5], rel=1e-3)
    assert not result.hypotheses[1].holds          # Theorem 3.1 b): k = max|phi'| > 1 on [1, 2]

def test_out_of_domain_is_a_stop_not_an_error():
    phi3 = RootProblem(parse("x^2 + 0.96*x - 2.08"), phi=parse("sqrt(2.08 - 0.96*x)"), x0=3)
    assert fixed_point(phi3, precision=1e-6).stop_reason is StopReason.OUT_OF_DOMAIN

def test_cos_x_equals_x_agrees_with_an_independent_root_finder():
    problem = RootProblem(parse("cos(x) - x"), phi=parse("cos(x)"), dphi=parse("-sin(x)"), interval=(0, 1), x0=1)
    result = fixed_point(problem, precision=1e-10)
    assert result.value == pytest.approx(brentq(lambda x: math.cos(x) - x, 0, 1), abs=1e-9)
    assert result.function_evaluations == len(result.iterates) - 1

def test_theorem_3_1_labels_say_where_k_comes_from():
    given = fixed_point(COS_HALF, precision=1e-6, contraction=0.36).hypotheses
    contraction = next(h for h in given if "contraction" in h.description)
    assert not contraction.on_grid and "given" in contraction.description
    sampled = next(h for h in fixed_point(COS_HALF, precision=1e-6).hypotheses if "contraction" in h.description)
    assert sampled.on_grid
    sign = next(h for h in given if "oscillate" in h.description or "one side" in h.description)
    assert sign.on_grid
