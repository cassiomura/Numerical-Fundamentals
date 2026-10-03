# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_roots_fixed_point.py
# ==============================================================================
import math
from fractions import Fraction as F

import pytest
from scipy.optimize import brentq

from numerical_fundamentals.arithmetic import FloatingPointSystem
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.problems import RootProblem
from numerical_fundamentals.results import StopReason
from numerical_fundamentals.roots import contraction_constant, fixed_point, fixed_point_prescribed_precision

QUARTER_PI = math.pi / 4
COS_HALF = RootProblem(parse("2*x - cos(x)"), phi=parse("cos(x)/2"), dphi=parse("-sin(x)/2"), interval=(0, QUARTER_PI),
                       x0=QUARTER_PI, exact=0.45018361129487355)

def test_book_example_3_5_four_digits():
    """Humes 2.3b, Example 3.5: k <= 0.36, x0 = pi/4, x-bar = 0.4502 +- 0.0002."""
    result = fixed_point(COS_HALF, precision=0.0002, arithmetic=FloatingPointSystem(digits=4), contraction=0.36)
    assert result.table.column("x") == [F(v) for v in ("0.7854", "0.3536", "0.4691", "0.4460", "0.4511", "0.4500", "0.4502")]
    assert result.stop_reason is StopReason.PRECISION_REACHED
    assert all(h.holds for h in result.hypotheses)

def test_contraction_constant_on_a_grid():
    assert contraction_constant(COS_HALF) == pytest.approx(math.sin(QUARTER_PI) / 2, rel=1e-6)

def test_book_table_3_3_oscillates_in_four_digits():
    phi4 = RootProblem(parse("x^2 + 0.96*x - 2.08"), phi=parse("2.08/(x + 0.96)"), dphi=parse("-2.08/(x + 0.96)^2"),
                       interval=(1, 2), x0=1.2, exact=1.04)
    result = fixed_point(phi4, precision=1e-6, arithmetic=FloatingPointSystem(digits=4))
    assert result.stop_reason is StopReason.CYCLE and "alternate" in result.stop_reason.text
    assert sorted({float(v) for v in result.table.column("x")[-3:]}) == [1.039, 1.041]

def test_book_table_3_4_diverges():
    phi1 = RootProblem(parse("x^2 + 0.96*x - 2.08"), phi=parse("x^2 + 1.96*x - 2.08"), dphi=parse("2*x + 1.96"),
                       interval=(1, 2), x0=1.2, exact=1.04)
    result = fixed_point(phi1, precision=1e-4, arithmetic=FloatingPointSystem(digits=4))
    assert result.stop_reason is StopReason.DIVERGED and result.failed
    assert [float(v) for v in result.table.column("x")[:5]] == [1.2, 1.712, 4.207, 23.87, 614.5]
    assert not result.hypotheses[1].holds          # Theorem 3.1 b): k = max|phi'| > 1 on [1, 2]

def test_out_of_domain_is_a_stop_not_an_error():
    phi3 = RootProblem(parse("x^2 + 0.96*x - 2.08"), phi=parse("sqrt(2.08 - 0.96*x)"), x0=3)
    assert fixed_point(phi3, precision=1e-6).stop_reason is StopReason.OUT_OF_DOMAIN

def test_cos_x_equals_x_agrees_with_an_independent_root_finder():
    problem = RootProblem(parse("cos(x) - x"), phi=parse("cos(x)"), dphi=parse("-sin(x)"), interval=(0, 1), x0=1)
    result = fixed_point(problem, precision=1e-10)
    assert float(result.value) == pytest.approx(brentq(lambda x: math.cos(x) - x, 0, 1), abs=1e-9)

def test_prescribed_precision_oscillating_and_decreasing():
    oscillating = fixed_point_prescribed_precision(COS_HALF, delta=0.001)
    assert oscillating.steps[0]["kind"] == "oscillating"
    assert abs(float(oscillating.value) - COS_HALF.exact) <= 0.001
    newton_phi = RootProblem(parse("x^4 - 2"), phi=parse("(3*x^4 + 2)/(4*x^3)"), x0=1, exact=2 ** 0.25)
    decreasing = fixed_point_prescribed_precision(newton_phi, delta=0.001)
    assert decreasing.steps[0]["kind"] == "decreasing"
    assert abs(float(decreasing.value) - 2 ** 0.25) <= 0.001

def test_prescribed_precision_counts_evaluations_and_checks_its_hypothesis():
    """The method assumes phi' keeps its sign on I (Humes 2.4): checked when phi' and I are given."""
    problem = RootProblem(parse("x^4 - 2"), phi=parse("(3*x^4 + 2)/(4*x^3)"), dphi=parse("3*(x^4 - 2)/(4*x^4)"),
                          interval=(1.1, 1.3), x0=1.25, exact=2 ** 0.25)
    result = fixed_point_prescribed_precision(problem, delta=1e-6)
    assert result.function_evaluations >= 3
    (check,) = result.hypotheses
    assert not check.holds                     # phi' = 0 at the root: it changes sign on [1.1, 1.3]

def test_theorem_3_1_labels_say_where_k_comes_from():
    problem = RootProblem(parse("2*x - cos(x)"), phi=parse("cos(x)/2"), dphi=parse("-sin(x)/2"), interval=(0, math.pi / 4),
                          x0=math.pi / 4, exact=0.45018361129487355)
    given = fixed_point(problem, precision=1e-6, contraction=0.36).hypotheses
    contraction = next(h for h in given if "contraction" in h.description)
    assert not contraction.on_grid and "given" in contraction.description
    sampled = next(h for h in fixed_point(problem, precision=1e-6).hypotheses if "contraction" in h.description)
    assert sampled.on_grid
    sign = next(h for h in given if "oscillate" in h.description or "one side" in h.description)
    assert sign.on_grid
