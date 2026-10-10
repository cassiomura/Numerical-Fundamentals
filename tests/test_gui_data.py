# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_gui_data.py
# ==============================================================================
from fractions import Fraction as F

import pytest
from matplotlib.mathtext import MathTextParser

from numerical_fundamentals.analysis import METHODS, run_case
from numerical_fundamentals.cases import CHAPTERS, load_cases, load_topics
from numerical_fundamentals.gui.code_notes import METHOD_CODE, TOPIC_CODE, anchor_lines, readable_source
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.gui.equations import equation_numbers, method_equations, problem_equations, result_equations
from numerical_fundamentals.gui.summaries import bound_lines, format_number, hypothesis_lines, result_lines
from numerical_fundamentals.gui.theory import THEORIES

ALL_CASES = [case for chapter in CHAPTERS for case in load_cases(chapter)]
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

def test_every_theory_renders():
    for key, theory in THEORIES.items():
        for step in theory.steps:
            for formula in step.formulas:
                PARSER.parse(formula)
        assert theory.summary and theory.source, key

def test_overview_cards_have_one_principle_per_topic():
    """A chapter has its old Overview card or, once redesigned, its pages (tests/test_labs.py checks those)."""
    assert set(CORE_CARDS) | set(CHAPTER_DESIGNS) == set(CHAPTERS) and not set(CORE_CARDS) & set(CHAPTER_DESIGNS)
    for chapter, card in CORE_CARDS.items():
        assert card.bridge and card.cae
        assert [item.topic for item in card.items] == [t.name for t in load_topics(chapter)], chapter   # one per topic, in order
        for item in card.items:
            for formula in item.formulas:
                PARSER.parse(formula)

def test_every_topic_says_what_it_leads_to():
    """The story of the mathematics: each topic leads to the next step; only the very last topic may end the story."""
    items = [item for chapter in CHAPTERS if chapter in CORE_CARDS for item in CORE_CARDS[chapter].items]   # window order
    assert all(item.leads_to for item in items[:-1]), [item.topic for item in items[:-1] if not item.leads_to]
    for design in CHAPTER_DESIGNS.values():                 # a redesigned chapter says it in a "bridge" aside of a page
        bridges = [block for page in design.pages for section in page.sections for block in section.blocks
                   if getattr(block, "kind", "") == "bridge"]
        assert bridges, design.chapter

def test_every_method_has_its_code_and_every_part_its_lines():
    """The Code tab: every method shows its cores, and each part's anchors are in that code (they follow the code)."""
    assert set(METHOD_CODE) == set(METHODS)
    for name, code in {**METHOD_CODE, **TOPIC_CODE}.items():
        source = readable_source(code)
        assert "def " in source and '"""' not in source, name
        assert code.parts, name
        for part in code.parts:
            assert part.name and part.text and part.anchors, (name, part.name)
            for anchor in part.anchors:
                assert anchor_lines(source, anchor), (name, part.name, anchor)

def test_topic_code_belongs_to_existing_topics():
    names = {t.name for chapter in CHAPTERS for t in load_topics(chapter)}
    assert set(TOPIC_CODE) <= names

def test_the_cores_take_no_arithmetic():
    """IEEE double only: no core has an arithmetic parameter, none imports the removed arithmetic module."""
    import inspect
    for code in METHOD_CODE.values():
        for function in code.functions:
            assert "arithmetic" not in inspect.signature(function).parameters, function.__name__
            assert "arithmetic" not in inspect.getsource(inspect.getmodule(function))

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

def test_summaries_of_vectors_matrices_and_the_determinant():
    from numerical_fundamentals.analysis import run_case
    from numerical_fundamentals.gui.summaries import result_lines
    cases = {c.name: c for c in load_cases(3)}
    hilbert = dict(result_lines(cases["Hilbert_eight"], run_case(cases["Hilbert_eight"])))
    assert hilbert["κ₂(A)"].startswith("1.53e+10 ")
    free = dict(result_lines(cases["Cholesky_free_ends"], run_case(cases["Cholesky_free_ends"])))
    assert free["Result"] == "none" and free["κ₂(A)"] == "∞ (A is singular to working precision)"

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
    assert polynomial_text([0.0, 0.0, 0.5, -1 / 6]) == "0.5 x² − 0.166666666667 x³"
    assert polynomial_text([2.382, -1.675, 2.05]) == "2.382 − 1.675 x + 2.05 x²"
    assert polynomial_text([F(0)]) == "0"

def test_agreeing_digits():
    from numerical_fundamentals.gui.summaries import agreeing_digits, digit_spans
    assert agreeing_digits(0.62815651, 0.60653066) == 1           # 0.6 | 0.63 against 0.61
    assert agreeing_digits(3.74292, 3.743) == 4
    assert agreeing_digits(2.0, 2.0) == 17
    assert agreeing_digits(2.500000000000011, 2.5) == 14         # 2.5 rounds to 2 at one digit, the computed value to 3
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
