# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_floating_point.py
# ==============================================================================
import math
from fractions import Fraction as F

import pytest

from numerical_fundamentals.arithmetic import DOUBLE, FloatingPointSystem, Rounding
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.floating_point import enumerate_system, evaluate_stepwise, represent_in_base, unit_roundoff
from numerical_fundamentals.problems import ExpressionProblem, RepresentationProblem, SystemProblem
from numerical_fundamentals.results import StopReason

def test_unit_roundoff():
    assert unit_roundoff(FloatingPointSystem(digits=3)) == 0.005
    assert unit_roundoff(FloatingPointSystem(digits=3, rounding=Rounding.CHOP)) == 0.01
    assert unit_roundoff(DOUBLE) == 2.0 ** -53

def test_stepwise_non_associativity():
    fps = FloatingPointSystem(digits=3)
    result = evaluate_stepwise(ExpressionProblem(parse("(4.26 + 9.24) + 5.04", variables=())), fps)
    assert result.stop_reason is StopReason.COMPLETED
    assert result.table.column("exact") == [F("13.50"), F("18.54")]
    assert result.table.column("rounded") == [F("13.5"), F("18.5")]
    assert result.value.result.fraction() == F("18.5")
    assert result.value.exact_arithmetic == F("18.54")
    assert all(bound.satisfied for bound in result.bounds)

def test_truncation_and_rounding_errors_of_a_series():
    """e^x by four terms: exact arithmetic shows the truncation error, t digits add the rounding error."""
    problem = ExpressionProblem(parse("1 + x + x^2/2 + x^3/6"), {"x": 0.5}, exact=parse("exp(x)"))
    result = evaluate_stepwise(problem, FloatingPointSystem(digits=5))
    assert result.value.exact_arithmetic == F(1) + F(1, 2) + F(1, 8) + F(1, 48)
    assert result.value.true_value == pytest.approx(math.exp(0.5))
    assert float(result.value.result) == pytest.approx(1.6458, abs=1e-4)

def test_representation_of_3_6_in_base_2():
    result = represent_in_base(RepresentationProblem(F("3.6"), base=2, digits=8))
    assert result.value.digits == (1, 1, 1, 0, 0, 1, 1, 0)
    assert result.value.exponent == 2 and result.value.exact is False
    assert result.table.column("digit")[:9] == [1, 1, 1, 0, 0, 1, 1, 0, 0]      # 9th row: the rounding digit
    assert result.bounds[0].satisfied                                          # |3.6 - fl(3.6)| <= 1/2 B^(e-t)

def test_exact_representation_stops_early():
    result = represent_in_base(RepresentationProblem(F("0.625"), base=2, digits=8))
    assert result.value.exact and result.value.digits[:3] == (1, 0, 1)
    assert len(result.table.rows) == 3

def test_toy_system_of_the_book():
    """Humes Fig. 1.2: F(10, 2, 0, 4) has 90 positive numbers per exponent."""
    result = enumerate_system(SystemProblem(base=10, digits=2, min_exponent=0, max_exponent=4))
    assert result.table.column("count") == [90] * 5
    assert len(result.value) == 450 and result.value[0] == F("0.1") and result.value[-1] == F(9900)
    assert result.hypotheses[0].holds          # 2(B-1)B^(t-1)(M-m+1) + 1 = 901 numbers, zero and negatives included
