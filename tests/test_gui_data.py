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

ALL_CASES = [case for chapter in (1, 2, 3, 4, 5, 6, 7) for case in load_cases(chapter)]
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
    names = {chapter: {c.name for c in load_cases(chapter)} for chapter in (1, 2, 3, 4, 5, 6, 7)}
    for chapter, card in CORE_CARDS.items():
        assert card.bridge and card.cae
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
    case = next(c for c in load_cases(2) if c.name == "Fixed_point_two_over_x_plus_one")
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
    gauss = dict(result_lines(cases["Ill_conditioned"], run_case(cases["Ill_conditioned"])))
    assert gauss["Result"] == "(2.5, 2.5)" and gauss["det(A)"].startswith("0.02 ") and "Observed order" not in gauss
    assert gauss["κ∞(A)"].startswith("200 ")                      # ||A|| = 2, ||A^-1|| = 2 / 0.02
    seidel = dict(result_lines(cases["Gauss_Seidel_positive_definite"], run_case(cases["Gauss_Seidel_positive_definite"])))
    assert seidel["Iterations"] == "20"

@pytest.mark.parametrize("case", ALL_CASES, ids=[c.name for c in ALL_CASES])
def test_hypotheses_and_bounds_render(case):
    result = run_case(case)
    for _, latex, _ in hypothesis_lines(result):
        PARSER.parse(latex)
    for latex, _, _ in bound_lines(result):
        PARSER.parse(latex)

def test_no_control_characters_in_the_sources():
    """A backslash lost by a shell (\v, \f) turns r"\varphi" into a vertical tab that mathtext cannot read."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for path in list((root / "numerical_fundamentals").rglob("*.py")) + list((root / "tests").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert not any(c in text for c in "\x07\x08\x0b\x0c"), path.name

def test_polynomial_text_folds_signs_and_drops_zero_terms():
    from numerical_fundamentals.gui.summaries import polynomial_text
    assert polynomial_text([F(0), F(0), F(1, 2), F(-1, 6)]) == "0.5 x² − 0.166666666667 x³"
    assert polynomial_text([F("2.382"), F("-1.675"), F("2.05")]) == "2.382 − 1.675 x + 2.05 x²"
    assert polynomial_text([F(0)]) == "0"

def test_agreeing_digits():
    from numerical_fundamentals.gui.summaries import agreeing_digits, digit_spans
    assert agreeing_digits(0.62815651, 0.60653066) == 1           # 0.6 | 0.63 against 0.61
    assert agreeing_digits(3.74292, 3.743) == 4
    assert agreeing_digits(2.0, 2.0) == 17
    assert digit_spans("-0.0628", 2) == [("-0.062", True), ("8", False)]
    assert digit_spans("1.5", 5) == [("1.5", True)]

def test_result_digits_of_a_case_against_its_exact_value():
    from numerical_fundamentals.gui.summaries import result_digits
    case = next(c for c in load_cases(7) if c.name == "Euler_decay")
    markup = result_digits(case, run_case(case), "#000000", "#ff0000")
    assert markup is not None
    html, caption = markup
    assert '<span style="color:#000000">0.6</span><span style="color:#ff0000">2815650955' in html
    assert caption.startswith("1 significant digit agrees with the exact solution")
