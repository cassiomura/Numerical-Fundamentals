# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_explorers.py
# ==============================================================================
"""The interactive views compute what the method computes, and find the piece under the mouse."""
import math

import pytest
from matplotlib.figure import Figure

from numerical_fundamentals import integration
from numerical_fundamentals.explorers.integration import draw_gap, draw_panels, panel_at, panel_state

def log10(x):
    return math.log10(x)

def test_the_trapezoids_add_up_to_the_rule_and_the_sections_to_the_integral():
    state = panel_state(log10, 6, 10, 8, 1)
    assert state.total == integration.trapezoidal(log10, 6, 10, 8)                 # the readable core's own value
    assert sum(state.areas) == pytest.approx(state.total, rel=1e-15)
    exact = 10 * math.log10(10) - 6 * math.log10(6) - 4 / math.log(10)            # x log10 x - x / ln 10
    assert state.exact == pytest.approx(exact, rel=1e-15)
    assert state.error == pytest.approx(3.5933116563 - 3.5939145701, abs=1e-10)
    assert all(area < exact_area for area, exact_area in zip(state.areas, state.exact_areas, strict=True))   # log is concave

def test_the_error_goes_like_h_squared():
    ratio = panel_state(log10, 6, 10, 16, 1).error / panel_state(log10, 6, 10, 32, 1).error
    assert ratio == pytest.approx(4, abs=0.01)

def test_the_trapezoid_under_the_mouse():
    state = panel_state(log10, 6, 10, 4, 1)
    assert panel_at(state, 7.5, 0.3) == 1
    assert panel_at(state, 10.0, 0.5) == 3                                     # the right end belongs to the last
    assert panel_at(state, 7.5, 0.95) is None                                  # above the top edge
    assert panel_at(state, 5.0, 0.3) is None and panel_at(state, None, None) is None

def test_the_drawings():
    state = panel_state(log10, 6, 10, 5, 1)
    figure = Figure()
    draw_panels(figure, log10, state, 2)
    assert len(figure.axes[0].patches) == 5
    draw_gap(figure, log10, state, 2)
    draw_gap(figure, log10, state, None)

def test_every_topic_has_an_interactive_view_that_computes_for_all_its_choices():
    from matplotlib.figure import Figure
    from numerical_fundamentals.cases import CHAPTERS, load_cases, load_topics
    from numerical_fundamentals.explorers import exploration_for
    from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
    for chapter in CHAPTERS:
        if chapter in CHAPTER_DESIGNS:                     # a redesigned chapter's topics are pages with labs (test_labs.py)
            continue
        cases = {c.name: c for c in load_cases(chapter)}
        for topic in load_topics(chapter, cases=list(cases.values())):
            if topic.planned:
                continue
            for name in (topic.example, *topic.variants):
                view = exploration_for(topic.name, cases[name])
                assert view is not None, name
                settings = view.settings()
                for control in view.controls:
                    for value in control.values[::7]:
                        state = view.state(settings | {control.key: value})
                        view.readouts(state)
                        view.note(state)
                state, figure = view.state(settings), Figure()
                view.draw(figure, state, None)
                view.draw(figure, state, 0)
                view.chosen(state, 0)
                view.draw_detail(figure, state, 0)

def test_simpson_and_gauss_use_the_cores():
    from numerical_fundamentals.explorers.integration import gauss_state
    assert panel_state(log10, 6, 10, 8, 2).total == integration.simpson(log10, 6, 10, 8)
    state = gauss_state(math.exp, 0, 1, 4, math.e - 1)
    assert state.total == integration.gauss_legendre(math.exp, 0, 1, 4)
    assert sum(r - l for l, r in state.cells) == pytest.approx(1)


def test_pa_equals_lu_after_every_stage_and_the_end_is_the_core():
    import numpy as np

    from numerical_fundamentals import linear_systems
    from numerical_fundamentals.explorers.linear_systems import packed_factors
    A = np.array([[4.0, 2, 3], [4, 3, 1], [2, 5, 1]])
    history = linear_systems.triangularize(A, np.array([9.0, 8, 8]), "partial")[1]
    for stage in range(len(history)):
        P, L, U, order = packed_factors(history, stage)
        assert np.allclose(P @ A, L @ U, rtol=0, atol=1e-14), stage
    core = linear_systems.lu_decomposition(A)
    for ours, theirs in zip(packed_factors(history, len(history) - 1)[:3], core, strict=True):
        assert np.array_equal(ours, theirs)
    assert packed_factors(history, 2)[3] == [0, 2, 1]                 # rows 2 and 3 exchanged at stage 2

def test_the_lu_view_solves_and_compares_with_numpy():
    from numerical_fundamentals.cases import load_cases
    from numerical_fundamentals.explorers.linear_systems import LUExploration
    case = next(c for c in load_cases(3) if c.name == "LU_permutation")
    view = LUExploration(case)
    state = view.state(view.settings())
    assert state.x == pytest.approx((1, 1, 1), abs=1e-15)
    titles = [r.title for r in view.readouts(state)]
    assert any("numpy.linalg.solve" in t for t in titles)

def test_the_cholesky_view_reveals_a_missing_support():
    from numerical_fundamentals.cases import load_cases
    from numerical_fundamentals.explorers.linear_systems import CholeskyExploration
    cases = {c.name: c for c in load_cases(3)}
    good = CholeskyExploration(cases["Cholesky_second_difference"])
    assert good.state(good.settings()).x == pytest.approx((1, 1, 1, 1), abs=1e-15)
    free = CholeskyExploration(cases["Cholesky_free_ends"])
    state = free.state(free.settings())
    assert state.x is None and state.failure == "zero pivot" and "sums to zero" in free.note(state)

def test_hilbert_runs_lose_the_digits_together_and_cholesky_stops_at_13():
    from numerical_fundamentals.explorers.linear_systems import hilbert_run
    run = hilbert_run(8)
    assert 1e10 < run.kappa < 1e11
    assert all(1e-9 < run.error(x) < 1e-5 for x in (run.lu, run.cholesky, run.numpy))
    assert hilbert_run(12).cholesky is not None and hilbert_run(13).cholesky is None
    assert hilbert_run(4).error(hilbert_run(4).lu) < 1e-11

def _system_case(A, b):
    from types import SimpleNamespace
    problem = SimpleNamespace(A=A, b=b, exact=None, n=len(b))
    return SimpleNamespace(problem=problem, method="cholesky", parameters={}, name="scratch")

def test_cholesky_view_never_shows_nan_as_a_solution():
    """A zero pivot with a zero column below it gives 0/0 in L, not an exception: the view must still stop."""
    from numerical_fundamentals.explorers.linear_systems import CholeskyExploration
    view = CholeskyExploration(_system_case(((0.0, 0.0), (0.0, 1.0)), (1.0, 1.0)))
    state = view.state(view.settings())
    assert state.x is None and state.failure != ""

def test_lu_view_on_a_singular_matrix_stops_without_raising():
    from numerical_fundamentals.explorers.linear_systems import LUExploration
    free = ((1.0, -1, 0, 0), (-1.0, 2, -1, 0), (0.0, -1, 2, -1), (0.0, 0, -1, 1))
    view = LUExploration(_system_case(free, (-1.0, 0, 0, 1)))
    state = view.state(view.settings())
    assert state.x is None and "stops" in view.note(state)


def test_the_legendre_view_finds_every_root_with_newton():
    import numpy as np

    from numerical_fundamentals.explorers.integration import legendre_state
    for n in range(2, 13):
        state = legendre_state(n)
        z, _ = np.polynomial.legendre.leggauss(n)
        assert max(abs(a - b) for a, b in zip(state.points, z, strict=True)) < 1e-14
        assert all(path[-1] == point for path, point in zip(state.paths, state.points, strict=True))

def test_the_legendre_view_ignores_the_mouse_away_from_the_roots():
    from matplotlib.figure import Figure

    from numerical_fundamentals.cases import load_cases
    from numerical_fundamentals.explorers import exploration_for
    case = next(c for c in load_cases(6) if c.name == "Legendre_roots_P4")
    view = exploration_for("legendre", case)
    state, figure = view.state(view.settings()), Figure()
    view.draw(figure, state, None)
    assert view.hit(figure, state, None) is None
