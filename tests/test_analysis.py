# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_analysis.py
# ==============================================================================
import dataclasses

import pytest

from numerical_fundamentals.analysis import check_answer_key, compare_chapter, make_arithmetic, note_consistency, run_case
from numerical_fundamentals.arithmetic import DoubleArithmetic, FloatingPointSystem
from numerical_fundamentals.cases import AnswerKey, load_cases

ALL_CASES = [case for chapter in (1, 2, 3, 4, 5, 6, 7) for case in load_cases(chapter)]

@pytest.mark.parametrize("case", ALL_CASES, ids=[c.name for c in ALL_CASES])
def test_every_case_agrees_with_its_note(case):
    """verified: no failure, bounds hold, answer key matches; expected_failure: the method fails or a bound breaks and the
    printed rows still match; known_difference: an answer key that differs."""
    result = run_case(case)
    assert note_consistency(case, result) is None, (note_consistency(case, result), check_answer_key(case, result))

def test_make_arithmetic():
    assert isinstance(make_arithmetic(None), DoubleArithmetic)
    fps = make_arithmetic({"digits": 3, "rounding": "chop"})
    assert isinstance(fps, FloatingPointSystem) and fps.digits == 3 and fps.rounding.value == "chop"

def test_an_overridden_arithmetic_is_used():
    case = next(c for c in load_cases(2) if c.name == "Bisection_sqrt5")
    assert run_case(case, arithmetic=FloatingPointSystem(digits=2)).stop_reason.value == "stalled"

def test_a_wrong_answer_key_is_reported():
    case = next(c for c in load_cases(2) if c.name == "Bisection_sqrt5")
    wrong = dataclasses.replace(case, answer_key=AnswerKey(columns=("x",), rows=((2.6,),), complete=False))
    assert check_answer_key(wrong, run_case(wrong)) == ["row 0, x: expected 2.6, got 2.5"]
    assert note_consistency(wrong, run_case(wrong)) is not None

def test_compare_chapter_2_has_the_four_axes():
    views = compare_chapter(2)
    assert [v.axis for v in views] == ["convergence", "cost", "robustness", "rounding"]
    convergence = {s.label: s for s in views[0].series}
    assert len(convergence["Newton's method"].x) < len(convergence["Bisection"].x)
    robustness = views[2].table
    assert len(robustness.rows) == 4
    assert robustness.rows[0][robustness.columns.index(next(c for c in robustness.columns if c.key == "bisection"))] \
        == "no sign change"
    assert {s.label for s in views[3].series} == {"Bisection", "Fixed-point iteration", "Newton's method", "Secant method"}

def test_compare_chapter_1_rounding_order_matters():
    (view,) = compare_chapter(1)
    errors = {s.label: dict(zip(s.x, s.y, strict=True)) for s in view.series}
    assert errors["smallest term first, round"][3] < errors["largest term first, round"][3]

def test_no_compare_table(tmp_path):
    assert compare_chapter(7, root=tmp_path) == ()          # a chapter without chapter.toml has no Compare

def test_compare_convergence_note_gives_no_order_for_bisection():
    note = compare_chapter(2)[0].note
    assert "Bisection: n/a" in note and "Newton's method: 2.0" in note and "Secant method: n/a" not in note

def test_compare_cost_counts_computed_iterations():
    """n counts the iterates a method computed: x0 (and x1 for the secant) are given, not iterations."""
    from numerical_fundamentals.analysis import compare_chapter
    from numerical_fundamentals.convergence import STARTING_POINTS
    runs = {row[0]: row[1] for row in compare_chapter(2)[1].table.rows}
    assert runs == {"Bisection": 40, "Fixed-point iteration": 20 - STARTING_POINTS["fixed_point"],
                    "Newton's method": 5 - STARTING_POINTS["newton"], "Secant method": 8 - STARTING_POINTS["secant"]}

def test_compare_robustness_counts_computed_iterations():
    from numerical_fundamentals.analysis import compare_chapter
    table = compare_chapter(2)[2].table
    keys = [c.key for c in table.columns]
    contraction_lost = next(row for row in table.rows if row[0].startswith("Contraction lost"))
    assert contraction_lost[keys.index("newton")] == "converged in 4"      # x0 = 1.2, then 4 Newton steps

def test_exact_arithmetic_from_a_case():
    from numerical_fundamentals.arithmetic import ExactArithmetic
    assert isinstance(make_arithmetic({"exact": True}), ExactArithmetic)

def test_compare_chapter_3():
    views = compare_chapter(3)
    assert [v.axis for v in views] == ["convergence", "cost", "robustness", "rounding"]
    cost = {s.label: s for s in views[1].series}
    measured, formula = cost["Gaussian elimination (counted)"], cost["G_n = (4n³ + 9n² − 7n)/6"]
    assert measured.y == formula.y                                  # the counts are the book's formula, exactly
    assert cost["Cramer's rule (S_n)"].y[-1] > 1e3 * formula.y[-1]
    robustness = views[2].table
    singular = next(row for row in robustness.rows if row[0].startswith("Singular"))
    assert "singular" in singular[1]
    rounding = {s.label: s for s in views[3].series}
    assert rounding["Partial pivoting"].y[1] < rounding["No pivoting"].y[1]   # t = 3: Examples 4.1 and 4.2

@pytest.mark.parametrize("n, s_n", [(2, 11), (3, 59), (4, 319), (6, 13691), (7, 109591), (8, 986399)])
def test_cramer_counts_agree_with_table_1_1(n, s_n):
    """Book Table 1.1 where it is consistent. It prints M_8 = 62280 for 8 + 8 * 8659 = 69280 (its own Delta_8 = 109599
    needs 69280) and carries the slip into n = 9, 10, 20; Delta_5 = 224 and S_5 = 1349 should be 324 and 1949."""
    from numerical_fundamentals.analysis import _cramer_operations
    assert _cramer_operations(n) == s_n

def test_chapter_3_rounding_shows_pivoting_at_every_t_and_no_fake_errors():
    rounding = {s.label: s for s in compare_chapter(3)[3].series}
    no, partial = rounding["No pivoting"], rounding["Partial pivoting"]
    assert all(v > 1e-16 for s in rounding.values() for v in s.y)          # exact results are left out, never drawn as 1e-17
    assert all(p <= n for p, n in zip(partial.y, no.y, strict=True))
    assert no.y[0] > 0.5 and partial.y[-1] < 1e-8
