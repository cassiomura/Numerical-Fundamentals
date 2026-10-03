# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_floating_point.py
# ==============================================================================
import math
from fractions import Fraction as F

import numpy as np
import pytest

from numerical_fundamentals import floating_point
from numerical_fundamentals.problems import RepresentationProblem, SeriesProblem
from numerical_fundamentals.records.floating_point import exponential_series, represent_in_base

def test_single_and_double_precision_are_the_book_system_in_base_2():
    """IEEE 754: t = 24 (single) and t = 53 (double) binary digits, rounding to nearest with ties to even."""
    assert floating_point.represent_in_base(F("0.1"), 2, 24) == F(float(np.float32(0.1)))
    assert floating_point.represent_in_base(F("0.1"), 2, 53) == F(0.1)
    assert floating_point.represent_in_base(F("2.5"), 10, 1) == 2          # a tie goes to the even digit
    assert floating_point.represent_in_base(F("3.5"), 10, 1) == 4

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

def test_the_series_core_sums_term_by_term():
    sums = floating_point.exponential_series(1.0, 20)
    assert sums[:3] == [1.0, 2.0, 2.5] and sums[-1] == pytest.approx(math.e, abs=1e-15)

def test_cancellation_leaves_no_correct_digit():
    """e^-20 by its series in double: the terms reach 4.3e7, the answer is 2.1e-9, the sum is wrong in its first digit."""
    result = exponential_series(SeriesProblem(-20.0, 100, math.exp(-20)))
    assert result.steps[-1]["largest"] == pytest.approx(20 ** 20 / math.factorial(20))
    assert abs(result.value - math.exp(-20)) > math.exp(-20)
    positive = floating_point.exponential_series(20.0, 100)[-1]
    assert 1 / positive == pytest.approx(math.exp(-20), rel=1e-14)        # the remedy: no cancellation in e^20
