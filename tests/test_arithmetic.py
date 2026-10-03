# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_arithmetic.py
# ==============================================================================
from fractions import Fraction as F

import pytest

from numerical_fundamentals.arithmetic import (DOUBLE, FloatingPointRangeError, FloatingPointSystem, OperationCount,
                                               Rounding)

def test_fl_rounds_symmetrically_to_t_digits():
    fps = FloatingPointSystem(digits=3)
    assert fps.fl(F("18.54")) == F("18.5")
    assert fps.fl(F("18.55")) == F("18.6")          # tie goes away from zero (the book's rounding)
    assert fps.fl(F("-18.55")) == F("-18.6")
    assert fps.fl(F("0.0012345")) == F("0.00123")

def test_fl_carry_raises_the_exponent():
    assert FloatingPointSystem(digits=3).fl(F("9.996")) == F("10.0")

def test_fl_chop_and_half_even():
    assert FloatingPointSystem(digits=3, rounding=Rounding.CHOP).fl(F("18.59")) == F("18.5")
    assert FloatingPointSystem(digits=3, rounding=Rounding.HALF_EVEN).fl(F("18.45")) == F("18.4")
    assert FloatingPointSystem(digits=3, rounding=Rounding.HALF_EVEN).fl(F("18.55")) == F("18.6")

def test_fl_in_base_2():
    fps = FloatingPointSystem(base=2, digits=8)
    # 3.6 = 11.1001 1001 1001...(2) = 0.11100110|0110... x 2^2: the 9th digit is 0, so it rounds down to 3.59375
    assert fps.decompose(F("3.6")) == (1, (1, 1, 1, 0, 0, 1, 1, 0), 2)
    assert fps.fl(F("3.6")) == F("3.59375")

def test_range_errors():
    fps = FloatingPointSystem(digits=2, min_exponent=0, max_exponent=4)
    with pytest.raises(FloatingPointRangeError, match="overflow"):
        fps.fl(F(10) ** 5)
    with pytest.raises(FloatingPointRangeError, match="underflow"):
        fps.fl(F("0.01"))

def test_decimal_data_is_read_exactly_even_when_chopping():
    fps = FloatingPointSystem(digits=3, rounding=Rounding.CHOP)
    assert fps.number(4.26).fraction() == F("4.26")                       # not 4.25 (binary 4.2599999...)

def test_non_associativity_of_the_book():
    fps = FloatingPointSystem(digits=3)
    a, b, c = fps.number(4.26), fps.number(9.24), fps.number(5.04)
    assert ((a + b) + c).fraction() == F("18.5")
    assert (a + (b + c)).fraction() == F("18.6")

def test_book_gauss_without_pivoting_three_digits():
    """Humes 3.4, Example 4.1: 3-digit elimination without pivoting gives (4.5, 0.0, 1.01) (throwaway spike, 2026-10-02)."""
    fps = FloatingPointSystem(digits=3)
    A = [[fps.number(v) for v in row] for row in ([1, 4, 52], [27, 110, -3], [22, 2, 14])]
    b = [fps.number(v) for v in (57, 134, 38)]
    for i in range(2):
        for j in range(i + 1, 3):
            m = A[j][i] / A[i][i]
            for c in range(i + 1, 3):
                A[j][c] = A[j][c] - m * A[i][c]
            b[j] = b[j] - m * b[i]
    x = [None, None, None]
    for i in (2, 1, 0):
        s = b[i]
        for j in range(i + 1, 3):
            s = s - A[i][j] * x[j]
        x[i] = s / A[i][i]
    assert [v.fraction() for v in x] == [F("4.5"), F(0), F("1.01")]

def test_operations_are_counted_and_traced():
    fps = FloatingPointSystem(digits=3)
    fps.trace = []
    start = fps.count.copy()
    x = fps.number(2) * fps.number(3) + fps.number(1) / fps.number(4)
    used = fps.count - start
    assert (used.additions, used.multiplications, used.divisions) == (1, 1, 1)
    assert [entry[0] for entry in fps.trace] == ["*", "/", "+"]
    assert x.fraction() == F("6.25")

def test_double_is_python_float():
    assert float(DOUBLE.number(0.1) + DOUBLE.number(0.2)) == 0.1 + 0.2
    assert isinstance(OperationCount().total, int)

def test_half_even_base_2_with_53_digits_is_ieee_double():
    fps = FloatingPointSystem(base=2, digits=53, rounding=Rounding.HALF_EVEN)
    for value in ("0.1", "2.47", "3.6", "1e-5", "123456.789"):
        assert fps.fl(F(value)) == F(float(value))

def test_functions_round_their_double_value():
    fps = FloatingPointSystem(digits=4)
    assert fps.function("cos", fps.number("0.3927")).fraction() == F("0.9239")

def test_operation_counts_add_up():
    total = OperationCount(1, 2, 3, 4) + OperationCount(10, 20, 30, 40)
    assert (total.additions, total.multiplications, total.divisions, total.functions) == (11, 22, 33, 44)
