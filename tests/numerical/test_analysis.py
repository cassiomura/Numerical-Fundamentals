# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_analysis.py
# ==============================================================================
import dataclasses

import pytest

from numerical_fundamentals.validation.analysis import _matches, check_answer_key, decimals, note_consistency, run_case
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.validation.cases import AnswerKey, load_cases

ALL_CASES = [case for chapter in CHAPTERS for case in load_cases(chapter)]

@pytest.mark.parametrize("case", ALL_CASES, ids=[c.name for c in ALL_CASES])
def test_every_case_agrees_with_its_note(case):
    """verified: no failure, bounds hold, answer key matches; expected_failure: the method fails or a bound breaks and the
    printed rows still match; known_difference: an answer key that differs."""
    result = run_case(case)
    assert note_consistency(case, result) is None, (note_consistency(case, result), check_answer_key(case, result))

def test_a_printed_number_is_matched_digit_by_digit():
    """Tolerance 0: the computed value rounded to the printed decimals must be the printed number."""
    assert decimals("0.72") == 2 and decimals("4") == 0 and decimals("1.5e-3") == 4
    assert _matches("0.72", 0.7199999999999995, 0) and _matches("3.74292", 3.7429200000000002, 0)
    assert not _matches("3.5933118", 3.5933116563375216, 0)          # the book's 8-digit sum differs in its last digit
    assert not _matches(("1.0", "0.998", "1.0"), (1.0, 1.0, 1.0), 0)
    assert _matches("2.5", 2.4, 0.05) and not _matches("2.5", 2.4, 0.01)

def test_a_wrong_answer_key_is_reported():
    case = next(c for c in load_cases(2) if c.name == "Newton_exp_minus_two")
    wrong = dataclasses.replace(case, answer_key=AnswerKey(columns=("x",), rows=((0.5,),), complete=False))
    assert check_answer_key(wrong, run_case(wrong)) == ["row 0, x: expected 0.5, got 0.0"]
    assert note_consistency(wrong, run_case(wrong)) is not None

@pytest.mark.parametrize("n, s_n", [(2, 11), (3, 59), (4, 319), (6, 13691), (7, 109591), (8, 986399)])
def test_cramer_counts_agree_with_table_1_1(n, s_n):
    """Book Table 1.1 where it is consistent. It prints M_8 = 62280 for 8 + 8 * 8659 = 69280 (its own Delta_8 = 109599
    needs 69280) and carries the slip into n = 9, 10, 20; Delta_5 = 224 and S_5 = 1349 should be 324 and 1949."""
    from numerical_fundamentals.validation.records.linear_systems import cramer_operations
    assert cramer_operations(n) == s_n

def test_hilbert_eight_loses_the_digits_kappa_predicts():
    case = next(c for c in load_cases(3) if c.name == "Hilbert_eight")
    error = max(abs(v - 1) for v in run_case(case).value)
    assert 1e-9 < error < 1e-5                       # of the order of κ₂ u ≈ 1.7e-6, a heuristic and not a bound

