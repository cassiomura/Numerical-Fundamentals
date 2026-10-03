# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: test_figures.py
# ==============================================================================
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from numerical_fundamentals.analysis import compare_chapter, run_case
from numerical_fundamentals.cases import load_cases
from numerical_fundamentals.figures import DEFAULT_COLORS, draw_case_view, draw_compare_view, step_count, views

ALL_CASES = [case for chapter in (1, 2, 3, 4, 5, 6, 7) for case in load_cases(chapter)]

@pytest.mark.parametrize("case", ALL_CASES, ids=[c.name for c in ALL_CASES])
def test_every_view_of_every_case_draws_at_every_step(case):
    result = run_case(case)
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    for view in views(case):
        for step in range(step_count(result)):
            draw_case_view(figure, case, result, view, step)
            figure.canvas.draw()
        assert figure.axes and figure.axes[0].get_title(loc="left")

@pytest.mark.parametrize("chapter", [1, 2])
def test_every_compare_view_draws(chapter):
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    for view in compare_chapter(chapter):
        draw_compare_view(figure, view)
        figure.canvas.draw()
        assert figure.axes[0].get_title(loc="left") == view.title

def test_step_count_is_the_number_of_rows():
    case = next(c for c in load_cases(2) if c.name == "Bisection_sqrt5")
    assert step_count(run_case(case)) == 7

def draw(case_name: str, chapter: int, view: str) -> Figure:
    case = next(c for c in load_cases(chapter) if c.name == case_name)
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    draw_case_view(figure, case, run_case(case), view)
    return figure

def test_number_line_shows_the_whole_system():
    low, high = draw("Toy_system", 1, "Number line").axes[0].get_xlim()
    assert low <= 0.1 and high >= 9900

def test_operations_axis_has_integer_ticks():
    ax = draw("Sum_left_first", 1, "Operations").axes[0]
    assert all(float(t).is_integer() for t in ax.get_xticks())

def test_legend_text_uses_the_theme_ink():
    case = next(c for c in load_cases(2) if c.name == "Fixed_point_two_over_x_plus_one")
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    colors = {**DEFAULT_COLORS, "ink": "#f1f1f1"}
    draw_case_view(figure, case, run_case(case), "Cobweb", colors=colors)
    assert all(to_hex(text.get_color()) == "#f1f1f1" for text in figure.axes[0].get_legend().get_texts())

def test_operations_bars_show_double_rounding_errors():
    """In IEEE double the errors are about 1e-17: computed with float - Fraction they would round to 0."""
    from numerical_fundamentals.arithmetic import DoubleArithmetic
    from numerical_fundamentals.expressions import parse
    from numerical_fundamentals.floating_point import evaluate_stepwise
    from numerical_fundamentals.problems import ExpressionProblem
    case = next(c for c in load_cases(1) if c.name == "Sum_left_first")
    result = evaluate_stepwise(ExpressionProblem(parse("0.1 + 0.2"), {}, None), DoubleArithmetic())
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    draw_case_view(figure, case, result, "Operations")
    assert max(patch.get_height() for patch in figure.axes[0].patches) > 0

def test_the_plot_follows_iterates_that_leave_the_interval():
    """Newton from 0.1 jumps to x1 = 10.07, far outside [0.1, 3]: the tangent view must still show it."""
    low, high = draw("Newton_bad_start", 2, "Tangents").axes[0].get_xlim()
    assert high > 10.07

def test_a_divergence_does_not_flatten_the_plot():
    """Book Example 3.3 (x = x^2 + 1.96x - 2.08 on [1, 2], 4 digits): x5 = 378800 must be left off the scale."""
    import dataclasses

    from numerical_fundamentals.cases import build_problem
    base = next(c for c in load_cases(2) if c.name == "Fixed_point_two_over_x_plus_one")
    problem = build_problem({"kind": "root", "f": "x^2 + 0.96*x - 2.08", "phi": "x^2 + 1.96*x - 2.08", "dphi": "2*x + 1.96",
                             "interval": [1, 2], "x0": 1.2, "exact": 1.04})
    case = dataclasses.replace(base, problem=problem, parameters={"precision": 1e-4}, arithmetic={"digits": 4},
                               answer_key=None)
    figure = Figure(figsize=(6, 4))
    FigureCanvasAgg(figure)
    draw_case_view(figure, case, run_case(case), "Cobweb", step=2)
    low, high = figure.axes[0].get_xlim()
    assert high < 10

def case_named(chapter: int, name: str):
    return next(c for c in load_cases(chapter) if c.name == name)

def test_views_depend_on_the_size_of_the_system():
    from numerical_fundamentals.figures import views
    assert views(case_named(3, "Gauss_partial_pivoting")) == ("Matrix",)
    assert views(case_named(3, "Ill_conditioned")) == ("Matrix", "Lines")
    assert views(case_named(3, "Gauss_Seidel_positive_definite")) == ("Error",)
    assert views(case_named(2, "Newton_system_circle_hyperbola")) == ("Curves", "Error")

def test_matrix_view_shows_the_stored_multipliers():
    texts = [t.get_text() for t in draw("Gauss_partial_pivoting", 3, "Matrix").axes[0].texts]
    assert {"0.815", "0.037", "0.000798", "52.1"} <= set(texts)
