# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_analysis.py
# ==============================================================================
import dataclasses

import pytest

from numerical_fundamentals.analysis import _matches, check_answer_key, compare_chapter, decimals, note_consistency, run_case
from numerical_fundamentals.cases import CHAPTERS, AnswerKey, load_cases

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

def test_roots_compare_in_their_overview_laboratory():
    """The redesigned Roots chapter (2) has no Compare page: the fixed point and Newton are compared step by step on the
    same equation, from the same start, with the same test, in the Overview's laboratory (tests/test_labs_roots.py)."""
    assert compare_chapter(2) == ()

def test_no_compare_table(tmp_path):
    assert compare_chapter(7, root=tmp_path) == ()          # a chapter without chapter.toml has no Compare

@pytest.mark.parametrize("n, s_n", [(2, 11), (3, 59), (4, 319), (6, 13691), (7, 109591), (8, 986399)])
def test_cramer_counts_agree_with_table_1_1(n, s_n):
    """Book Table 1.1 where it is consistent. It prints M_8 = 62280 for 8 + 8 * 8659 = 69280 (its own Delta_8 = 109599
    needs 69280) and carries the slip into n = 9, 10, 20; Delta_5 = 224 and S_5 = 1349 should be 324 and 1949."""
    from numerical_fundamentals.records.linear_systems import cramer_operations
    assert cramer_operations(n) == s_n

def test_least_squares_compares_inside_its_laboratories():
    """The redesigned Least squares chapter (4) has no Compare page: the canonical and the orthogonal basis are compared
    on the same line in the Overview's laboratory and on its Orthogonal bases page (tests/test_labs_least_squares.py)."""
    assert compare_chapter(4) == ()

def test_differential_equations_compare_in_their_laboratories():
    """The redesigned Ordinary differential equations chapter (7) has no Compare page: Euler and RK4 are compared with
    the same step in the Overview's laboratory, and the errors against h (the former Convergence view) are the
    refinement laboratories of the Euler and Runge-Kutta pages (tests/test_labs_ode.py)."""
    assert compare_chapter(7) == ()

def test_interpolation_compares_inside_its_laboratories():
    """The redesigned Interpolation chapter (5) has no Compare page: its comparison of the global polynomial and the
    pieces against n lives in the Reliability laboratory (tests/test_labs.py)."""
    assert compare_chapter(5) == ()

def test_linear_systems_compares_inside_its_laboratories():
    """The redesigned Linear systems chapter (3) has no Compare page: LU and Cholesky solve the same system in the
    Overview's laboratory, the costs are on the fundamentals pages and the failures in their labs (tests/test_labs_linear.py)."""
    assert compare_chapter(3) == ()

def test_integration_compares_in_its_overview_laboratory():
    """The redesigned Numerical integration chapter (6) has no Compare page: the three rules are compared at the same
    number of evaluations in the Overview's laboratory, its error against m on demand (tests/test_labs.py)."""
    assert compare_chapter(6) == ()

def test_hilbert_eight_loses_the_digits_kappa_predicts():
    case = next(c for c in load_cases(3) if c.name == "Hilbert_eight")
    error = max(abs(v - 1) for v in run_case(case).value)
    assert 1e-9 < error < 1e-5                       # of the order of κ₂ u ≈ 1.7e-6, a heuristic and not a bound

