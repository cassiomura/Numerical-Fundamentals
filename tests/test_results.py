# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: test_results.py
# ==============================================================================
from fractions import Fraction as F

import pytest

from numerical_fundamentals.arithmetic import ExactArithmetic
from numerical_fundamentals.convergence import errors, observed_order, observed_orders
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

def test_stop_reasons_have_text_and_failure_flag():
    assert StopReason.PRECISION_REACHED.failure is False
    assert StopReason.DIVERGED.failure is True
    assert all(reason.text for reason in StopReason)

def test_table_column_access():
    table = IterationTable("Table 3.1", (Column("i", "i"), Column("x", r"\tilde{x}_i")), ((0, 2.5), (1, 2.25)))
    assert table.column("x") == [2.5, 2.25]

def test_bound_satisfied_and_failed_result():
    assert ErrorBound("a", "a", bound=1e-3, actual=5e-4).satisfied
    assert not ErrorBound("a", "a", bound=1e-3, actual=2e-3).satisfied
    table = IterationTable("t", (), ())
    assert not MethodResult("bisection", 1.0, table, StopReason.PRECISION_REACHED).failed
    broken = MethodResult("fixed_point", 1.0, table, StopReason.PRECISION_REACHED,
                          hypotheses=(HypothesisCheck("k<1", "contraction", holds=False),))
    assert broken.failed

def test_observed_orders():
    assert observed_order([0.5 ** n for n in range(1, 12)]) == pytest.approx(1)
    assert observed_orders([1e-1, 1e-2, 1e-4, 1e-8])[-1] == pytest.approx(2)
    golden = [0.1, 0.05]
    for _ in range(6):
        golden.append(golden[-1] * golden[-2])          # e_{n+1} = e_n e_{n-1}: order (1 + sqrt 5)/2
    assert observed_order(golden, floor=0) == pytest.approx(1.618, abs=0.02)
    assert observed_order([1.0]) is None
    assert errors([1.5, 2.0], 2.0) == [0.5, 0.0]

def test_exact_arithmetic_does_not_round():
    q = ExactArithmetic()
    assert (q.number(1) / q.number(3) * q.number(3)).fraction() == F(1)

def test_observed_order_needs_decreasing_errors():
    """The estimate compares successive error ratios: it means nothing when the error does not decrease
    (bisection's |x-bar - x_n| oscillates; an iteration converging to another root keeps a constant error)."""
    assert observed_order([0.5, 0.1, 0.3, 0.02, 0.06]) is None
    assert observed_order([9.4, 9.4, 9.4, 9.4]) is None

def test_observed_order_needs_the_whole_error_sequence_decreasing():
    """Bisection: |x-bar - x_n| goes up and down; a decreasing tail of three is luck, not an order."""
    assert observed_order([0.3, 0.05, 0.1, 0.04, 0.01, 0.002]) is None
