# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_gui_data.py
# ==============================================================================
from fractions import Fraction as F

import pytest
from matplotlib.mathtext import MathTextParser

from numerical_fundamentals.analysis import METHODS, run_case
from numerical_fundamentals.cases import load_cases
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.gui.equations import equation_numbers, method_equations, problem_equations, result_equations
from numerical_fundamentals.gui.summaries import bound_lines, format_number, hypothesis_lines, result_lines
from numerical_fundamentals.gui.theory import THEORIES, code_source

ALL_CASES = [case for chapter in (1, 2, 3) for case in load_cases(chapter)]
PARSER = MathTextParser("agg")

def all_equations(case):
    return problem_equations(case) + method_equations(case.method) + result_equations(case.method)

@pytest.mark.parametrize("case", ALL_CASES, ids=[c.name for c in ALL_CASES])
def test_equations_render_have_theory_and_are_numbered(case):
    equations = all_equations(case)
    for equation in equations:
        PARSER.parse(equation.latex)
        assert equation.key in THEORIES, equation.key
        assert equation.explanation
    assert sorted(equation_numbers(case).values()) == list(range(1, len(equations) + 1))

def test_every_method_has_equations():
    assert all(method_equations(method) for method in METHODS)

def test_every_theory_renders_and_shows_live_code():
    for key, theory in THEORIES.items():
        for step in theory.steps:
            for formula in step.formulas:
                PARSER.parse(formula)
        assert theory.summary and theory.source, key
        if theory.code is not None:
            assert "def " in code_source(theory.code)

def test_core_cards_link_to_existing_cases():
    names = {chapter: {c.name for c in load_cases(chapter)} for chapter in (1, 2, 3)}
    for chapter, card in CORE_CARDS.items():
        assert card.bridge
        for item in card.items:
            for formula in item.formulas:
                PARSER.parse(formula)
            assert set(item.cases) <= names[chapter], set(item.cases) - names[chapter]

def test_format_number():
    assert format_number(F("2.2421875")) == "2.2421875"
    assert format_number(F(1, 3)) == "0.333333333333"
    assert format_number(0.1 + 0.2) == "0.3"
    assert format_number("") == ""

def test_summaries_of_a_case():
    case = next(c for c in load_cases(2) if c.name == "Fixed_point_cos_over_two")
    result = run_case(case)
    labels = [label for label, _ in result_lines(case, result)]
    assert labels[:2] == ["Result", "Stopped"]
    assert all(mark == "✓" for mark, _, _ in hypothesis_lines(result))
    assert all(mark == "✓" for _, _, mark in bound_lines(result))

def test_rounding_bounds_name_both_roundings():
    """The code uses B^(1-t) when chopping: the formula on screen must not claim 1/2 B^(1-t) only."""
    from numerical_fundamentals.gui.equations import RESULT_EQUATIONS
    for method in ("evaluate_stepwise", "represent_in_base"):
        assert "chop" in RESULT_EQUATIONS[method][0].latex

def test_summaries_of_vectors_matrices_and_the_determinant():
    from numerical_fundamentals.analysis import run_case
    from numerical_fundamentals.gui.summaries import result_lines
    cases = {c.name: c for c in load_cases(3)}
    gauss = dict(result_lines(cases["Gauss_fractions"], run_case(cases["Gauss_fractions"])))
    assert gauss["Result"] == "(1, -1, 3)" and gauss["det(A)"].startswith("-135 ") and "Observed order" not in gauss
    inverse = dict(result_lines(cases["Inverse_three_digits"], run_case(cases["Inverse_three_digits"])))
    assert inverse["Result"].startswith("((0.197, 0.1, 0.0997)")
    seidel = dict(result_lines(cases["Gauss_Seidel_four_digits"], run_case(cases["Gauss_Seidel_four_digits"])))
    assert seidel["Iterations"] == "6"
