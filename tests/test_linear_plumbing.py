# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_linear_plumbing.py
# ==============================================================================
from fractions import Fraction as F
from pathlib import Path

from numerical_fundamentals.analysis import check_answer_key
from numerical_fundamentals.cases import AnswerKey, build_problem, read_case
from numerical_fundamentals.gui.summaries import format_number
from numerical_fundamentals.problems import LinearSystemProblem, NonlinearSystemProblem
from numerical_fundamentals.results import (Column, HypothesisCheck, IterationTable, MethodResult, StopReason)

def test_linear_system_entries_are_exact():
    problem = build_problem({"kind": "linear_system", "A": [[0.47, 0.27], ["1/3", 2]], "b": [0.20, "2/3"],
                             "exact": [1, -1]})
    assert isinstance(problem, LinearSystemProblem)
    assert problem.A == ((F("0.47"), F("0.27")), (F(1, 3), F(2))) and problem.b == (F("0.2"), F(2, 3))
    assert problem.exact == (1.0, -1.0) and problem.x0 is None

def test_nonlinear_system_problem():
    problem = build_problem({"kind": "nonlinear_system", "variables": ["x", "y"], "F": ["x^2 + y^2 - 2", "x^2 - y^2 - 1"],
                             "J": [["2*x", "2*y"], ["2*x", "-2*y"]], "x0": [1, 1], "exact": ["sqrt(1.5)", "sqrt(0.5)"]})
    assert isinstance(problem, NonlinearSystemProblem)
    assert problem.F[0].value(x=1, y=1) == 0 and problem.J[1][1].value(x=1, y=3) == -6
    assert problem.x0 == (1.0, 1.0) and abs(problem.exact[0] - 1.5 ** 0.5) < 1e-15

def test_a_case_with_a_vector_answer_key(tmp_path):
    folder = tmp_path / "Case_V"
    folder.mkdir()
    (folder / "case.toml").write_text(
        'order = 1\ntitle = "t"\n[problem]\nkind = "linear_system"\nA = [[2, 1], [1, 3]]\nb = [3, 4]\n'
        '[method]\nname = "gaussian_elimination"\n[answer_key]\nvalue = [1, 1]\n[note]\nkind = "verified"\nsummary = "s"\n',
        encoding="utf-8")
    case = read_case(Path(folder / "case.toml"), chapter=3)
    assert case.answer_key.value == ("1", "1")

def _result(value, rows=()):
    return MethodResult("m", value, IterationTable("t", (Column("k", "k"), Column("x", "x")), tuple(rows)), StopReason.COMPLETED)

def test_vector_answer_keys_compare_element_by_element():
    class Case:
        answer_key = AnswerKey(("k", "x"), ((1, ("0.69", "-0.46")),), ("1", "2"), 0.0, True)
    assert check_answer_key(Case, _result((F(1), F(2)), [(1, (F("0.69"), F("-0.46")))])) == []
    problems = check_answer_key(Case, _result((F(1), F(3)), [(1, (F("0.69"), F("-0.47")))]))
    assert len(problems) == 2

def test_informative_checks_do_not_fail_a_method():
    sufficient = HypothesisCheck("M < 1", "Sassenfeld (sufficient)", holds=False, informative=True)
    result = MethodResult("m", None, IterationTable("t", (), ()), StopReason.PRECISION_REACHED, hypotheses=(sufficient,))
    assert not result.failed
    assert StopReason.SINGULAR.failure and "det" in StopReason.SINGULAR.text

def test_format_number_of_vectors_and_matrices():
    assert format_number((F("0.69"), F("-0.46"))) == "(0.69, -0.46)"
    assert format_number(((F(1), F(0)), (F(0), F(1)))) == "((1, 0), (0, 1))"

def test_nonlinear_system_vectors_must_match_the_variables():
    import pytest
    base = {"kind": "nonlinear_system", "variables": ["x", "y"], "F": ["x - 1", "y - 2"], "J": [["1", "0"], ["0", "1"]]}
    with pytest.raises(ValueError, match="x0"):
        build_problem({**base, "x0": [1, 1, 1]})
    with pytest.raises(ValueError, match="exact"):
        build_problem({**base, "x0": [1, 1], "exact": [1]})
