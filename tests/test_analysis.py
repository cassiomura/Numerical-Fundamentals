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

def test_compare_chapter_2():
    views = compare_chapter(2)
    assert [v.axis for v in views] == ["convergence", "cost", "robustness"]
    convergence = {s.label: s for s in views[0].series}
    assert len(convergence["Newton's method"].x) < len(convergence["Fixed-point iteration"].x)
    assert "Newton's method: 2.0" in views[0].note
    robustness = views[2].table
    keys = [c.key for c in robustness.columns]
    contraction_lost = next(row for row in robustness.rows if row[0].startswith("Contraction lost"))
    assert contraction_lost[keys.index("Fixed-point iteration")] == "diverged"
    assert contraction_lost[keys.index("Newton's method")] == "converged in 5"

def test_compare_cost_counts_evaluations():
    """n counts the iterates a method computed: x0 (and x1 for the secant) are given, not iterations."""
    rows = {row[0]: row for row in compare_chapter(2)[1].table.rows}
    newton, secant = rows["Newton's method"], rows["Secant method"]
    assert newton[2] == 2 * newton[1]                   # f and f' at every step
    assert secant[2] == secant[1] + 1                   # f once per step, plus f(x0) and f(x1)

def test_no_compare_table(tmp_path):
    assert compare_chapter(7, root=tmp_path) == ()          # a chapter without chapter.toml has no Compare

def test_compare_chapter_3():
    views = compare_chapter(3)
    assert [v.axis for v in views] == ["cost", "robustness"]
    cost = {s.label: s for s in views[0].series}
    elimination = next(s for label, s in cost.items() if label.startswith("Gaussian"))
    assert cost["Cramer's rule (S_n)"].y[-1] > 1e3 * elimination.y[-1]
    robustness = views[1].table
    tiny = next(row for row in robustness.rows if row[0].startswith("Tiny pivot"))
    assert tiny[1] == "error 1" and tiny[2] == "error 0"
    singular = next(row for row in robustness.rows if row[0].startswith("Singular"))
    assert singular[1] == "singular"

@pytest.mark.parametrize("n, s_n", [(2, 11), (3, 59), (4, 319), (6, 13691), (7, 109591), (8, 986399)])
def test_cramer_counts_agree_with_table_1_1(n, s_n):
    """Book Table 1.1 where it is consistent. It prints M_8 = 62280 for 8 + 8 * 8659 = 69280 (its own Delta_8 = 109599
    needs 69280) and carries the slip into n = 9, 10, 20; Delta_5 = 224 and S_5 = 1349 should be 324 and 1949."""
    from numerical_fundamentals.analysis import _cramer_operations
    assert _cramer_operations(n) == s_n

@pytest.mark.parametrize("chapter", [4, 7])
def test_the_other_compare_views(chapter):
    (view,) = compare_chapter(chapter)
    assert all(len(s.x) == len(s.y) > 3 for s in view.series)

def test_interpolation_compares_inside_its_laboratories():
    """The redesigned Interpolation chapter (5) has no Compare page: its comparison of the global polynomial and the
    pieces against n lives in the Reliability laboratory (tests/test_labs.py)."""
    assert compare_chapter(5) == ()

def test_integration_compares_in_its_overview_laboratory():
    """The redesigned Numerical integration chapter (6) has no Compare page: the three rules are compared at the same
    number of evaluations in the Overview's laboratory, its error against m on demand (tests/test_labs.py)."""
    assert compare_chapter(6) == ()

def test_chapter_3_compares_the_direct_solvers():
    views = {v.axis: v for v in compare_chapter(3)}
    assert set(views) == {"cost", "robustness"}
    rows = {row[0]: row[1:] for row in views["robustness"].table.rows}
    assert next(c for t, c in rows.items() if t.startswith("Rows that sum")) == ("singular", "singular", "singular")
    assert next(c for t, c in rows.items() if t.startswith("Tiny pivot"))[2] == "not positive definite"
    hilbert = next(c for t, c in rows.items() if "8 x 8" in t)
    assert all(cell.startswith("error") and 1e-9 < float(cell.split()[1]) < 1e-4 for cell in hilbert)

def test_hilbert_eight_loses_the_digits_kappa_predicts():
    case = next(c for c in load_cases(3) if c.name == "Hilbert_eight")
    error = max(abs(v - 1) for v in run_case(case).value)
    assert 1e-9 < error < 1e-5                       # κ u ≈ 3.8e-6 bounds it; about 6 to 9 digits survive

