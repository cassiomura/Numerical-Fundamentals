# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_labs.py
# ==============================================================================
"""The laboratories of the redesigned chapters (explorers/lab.py) and their pages (gui/chapter_pages.py), without Qt:
what they compute, what they claim, and that every page links to what exists."""
import itertools
import re

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.mathtext import MathTextParser

from numerical_fundamentals import i18n, interpolation
from numerical_fundamentals.validation.cases import load_topics
from numerical_fundamentals.explorers import LABS, lab_for
from numerical_fundamentals.explorers.interpolation import (CHECK_POINTS, COUNTS, REFERENCE_WINDOW, RELIABILITY, InterpolantCache,
                                                            check_grid, runge, runge_slope)
from numerical_fundamentals.explorers.interpolation_fea import (bar_exact_displacement, beam_exact_deflection, beam_exact_rotation,
                                                                beam_moment, solve_bar, solve_beam)
from numerical_fundamentals.gui import chapter_pages as cp
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, page_texts
from numerical_fundamentals.gui.code_notes import TOPIC_CODE

def shown_number(text: str) -> float:
    """A number as the strip writes it: 0.25, −1.5 or 5.551 × 10<sup>−17</sup>."""
    text = text.replace("−", "-")
    match = re.fullmatch(r"(\S+) × 10<sup>(\S+)</sup>", text)
    return float(match.group(1)) * 10 ** int(match.group(2)) if match else float(text)

def figure(width: float = 9, height: float = 5) -> Figure:
    result = Figure(figsize=(width, height))
    FigureCanvasAgg(result)
    return result

@pytest.fixture(scope="module")
def cache():
    return InterpolantCache(check_grid())

def overview(**changes):
    lab = lab_for("interpolation.overview")
    settings = lab.settings()
    for key, value in changes.items():
        settings = lab.adjust(settings | {key: value}, key, settings[key])
    return lab, settings, lab.state(settings)

# ------------------------------------------------------------------------------ the Overview's laboratory
def test_the_overview_starts_with_five_equally_spaced_nodes_and_lagrange():
    lab, settings, s = overview()
    assert (s.n, s.strategy, s.distribution) == (5, "lagrange", "uniform")
    assert s.window == REFERENCE_WINDOW and not s.custom
    assert [c.key for c in lab.controls] == ["n", "strategy", "distribution"]             # few controls, no Details row
    assert [(a.key, a.toggle) for a in lab.actions] == [("why", False), ("fit", True)]    # the page of what is shown, one scale command
    assert [(lab.link("why", overview(strategy=k, distribution=d)[2]), lab.naming("why", overview(strategy=k, distribution=d)[2]))
            for k, d in (("lagrange", "uniform"), ("lagrange", "chebyshev"), ("linear", "uniform"), ("hermite", "uniform"))] == [
        ("polynomial", "Understand the interpolating polynomial  →"),
        ("interpolation_error", "Why do the nodes and the pieces matter?  →"),
        ("interpolation_error", "Why do the nodes and the pieces matter?  →"), ("hermite", "Understand Hermite  →")]
    assert lab.controls[0].values == tuple(range(3, 22)) and lab.controls[0].shortcuts == (5, 11, 21)

def test_the_checking_grid_is_dense_independent_and_includes_the_ends():
    grid = check_grid()
    assert len(grid) == CHECK_POINTS == 2001 and grid[0] == -1.0 and grid[-1] == 1.0

def test_the_sampled_error_is_the_largest_gap_on_the_checking_grid(cache):
    for strategy, distribution, n in (("lagrange", "uniform", 11), ("lagrange", "chebyshev", 11), ("linear", "uniform", 6),
                                      ("hermite", "uniform", 9)):
        item = cache.get(strategy, distribution, n)
        assert item.error == max(abs(runge(x) - p) for x, p in zip(cache.grid, item.curve, strict=True))
        assert abs(runge(item.where) - item.curve[cache.grid.index(item.where)]) == item.error
    assert f"{cache.get('lagrange', 'uniform', 11).error:.2f}" == "1.92"           # the overshoot of Runge's example

def test_the_curves_are_the_cores_on_the_grid(cache):
    nodes = interpolation.chebyshev_lobatto_nodes(13)
    values = [runge(x) for x in nodes]
    weights = interpolation.barycentric_weights(nodes)
    item = cache.get("lagrange", "chebyshev", 13)
    assert item.nodes == tuple(nodes) and item.values == tuple(values)
    assert item.curve[::97] == tuple(interpolation.barycentric(nodes, weights, values, x) for x in cache.grid[::97])
    hermite = cache.get("hermite", "uniform", 7)
    assert hermite.slopes == tuple(runge_slope(x) for x in hermite.nodes)

def test_the_distribution_shows_only_for_the_global_polynomial_and_the_pieces_keep_their_nodes():
    lab, settings, s = overview(distribution="chebyshev")
    distribution = next(c for c in lab.controls if c.key == "distribution")
    assert lab.shown(distribution, settings) and s.distribution == "chebyshev"
    for strategy in ("linear", "hermite"):
        changed = lab.adjust(settings | {"strategy": strategy}, "strategy", settings["strategy"])
        state = lab.state(changed)
        assert not lab.shown(distribution, changed) and state.distribution == "uniform"
        assert state.active.nodes == tuple(interpolation.equally_spaced_nodes(5))
    linear = lab.state(settings | {"strategy": "linear"})
    hermite = lab.state(settings | {"strategy": "hermite"})
    assert linear.active.nodes == hermite.active.nodes and linear.active.values == hermite.active.values

def test_hermite_says_it_uses_a_derivative_per_node():
    lab, _settings, s = overview(strategy="hermite")
    assert s.active.data_count == 10
    data = next(m for m in lab.metrics(s) if m.title == i18n.get_text("lab.interp.metric.data"))
    assert data.value == "5 values + 5 slopes"
    lab, _settings, s = overview()
    assert next(m for m in lab.metrics(s) if m.title == i18n.get_text("lab.interp.metric.data")).value == "5 values"

def test_the_measure_is_named_a_sampled_maximum():
    lab, _settings, s = overview()
    error = next(m for m in lab.metrics(s) if m.kind == "error")
    assert error.title == "Largest sampled error" and "sampled maximum" in error.tip and "not the exact maximum" in error.tip
    assert "2001" in lab.caption(s) and "ends included" in lab.caption(s)

def test_each_mode_has_its_message():
    messages = {(strategy, distribution): overview(strategy=strategy, distribution=distribution)[0].note(
                overview(strategy=strategy, distribution=distribution)[2])
                for strategy, distribution in (("lagrange", "uniform"), ("lagrange", "chebyshev"), ("linear", "uniform"),
                                               ("hermite", "uniform"))}
    assert messages[("lagrange", "uniform")].startswith("A curve can pass through every point")
    assert messages[("lagrange", "chebyshev")].startswith("The number of nodes is the same")
    assert messages[("linear", "uniform")].startswith("Each piece depends on two neighbouring values")
    assert messages[("hermite", "uniform")].startswith("Now each piece also honours the slopes")

def test_the_scale_is_stable_until_the_reader_fits_it_to_the_curve():
    lab, settings, s = overview(n=21)
    assert s.marks and "outside the window" in lab.alert(s)                     # Runge's overshoot is not clipped silently
    for key, value in (("n", 11), ("strategy", "linear"), ("strategy", "hermite")):  # comparisons keep the stable scale
        assert lab.state(lab.adjust(settings | {key: value}, key, settings[key])).window == REFERENCE_WINDOW
    fitted = lab.act("fit", s, settings)
    for n in (21, 11, 5):                                                       # on: the window holds the whole curve
        fit = lab.state(fitted | {"n": n})
        assert fit.custom and not fit.marks and lab.alert(fit) == ""
        assert fit.window[0] < min(fit.active.curve) and fit.window[1] > max(fit.active.curve)
    fig = figure()
    lab.draw(fig, fit, None)
    assert lab.notice(fit) == "Scale fitted to the curve"                       # said on the figure's corner, never silent
    assert not any("fitted" in text.get_text() for text in fig.axes[0].texts)  # and never over the curve
    back = lab.state(lab.act("fit", fit, fitted))
    assert back.window == REFERENCE_WINDOW and not back.custom
    lab, _settings, s = overview()
    assert not s.marks and lab.alert(s) == ""

def test_the_original_function_stands_out_and_the_legend_reads_well():
    lab, _settings, s = overview()
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    reference, active = (line for line in ax.get_lines() if len(line.get_xdata()) == CHECK_POINTS)
    assert reference.get_linewidth() > active.get_linewidth() and reference.get_zorder() < active.get_zorder()
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert labels[0].startswith("original function") and ax.get_legend().get_texts()[0].get_fontsize() >= 11

def test_the_tangents_follow_the_derivative_in_the_plot_coordinates():
    lab, _settings, s = overview(strategy="hermite", n=7)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    tangents = [line for line in ax.get_lines() if len(line.get_xdata()) == 2 and line.get_linewidth() == 2.0]
    assert len(tangents) == 7
    for line, x, y, m in zip(tangents, s.active.nodes, s.active.values, s.active.slopes, strict=True):
        (x0, x1), (y0, y1) = line.get_xdata(), line.get_ydata()
        assert (y1 - y0) / (x1 - x0) == pytest.approx(m, rel=1e-9, abs=1e-12)  # along f'(x_i), in data coordinates
        assert (x0 + x1) / 2 == pytest.approx(x) and (y0 + y1) / 2 == pytest.approx(y)

def test_hovering_the_lines_highlights_the_piece_under_the_mouse():
    lab, _settings, s = overview(strategy="linear")
    fig = figure()
    lab.draw(fig, s, 0.3)
    nodes = s.active.nodes
    k = interpolation.interval_of(nodes, 0.3)
    highlighted = [line for line in fig.axes[0].get_lines() if line.get_linewidth() == 2.6]
    assert highlighted and min(highlighted[0].get_xdata()) >= nodes[k] and max(highlighted[0].get_xdata()) <= nodes[k + 1]
    assert "[0, 0.5]" in fig.axes[0].texts[-1].get_text()

def test_every_overview_choice_computes_and_draws():
    lab = lab_for("interpolation.overview")
    fig = figure()
    base = lab.settings()
    for n, strategy, distribution, fit in itertools.product((3, 4, 11, 21), ("lagrange", "linear", "hermite"),
                                                           ("uniform", "chebyshev"), (False, True)):
        settings = base | {"n": n, "strategy": strategy, "distribution": distribution, "fit": fit}
        s = lab.state(settings)
        lab.draw(fig, s, None)
        lab.draw(fig, s, 0.42)
        fig.canvas.draw()
        assert all("[" not in m.title for m in lab.metrics(s)) and lab.note(s)

# ------------------------------------------------------------------------------ numbers quoted in the prose
def test_the_numbers_quoted_by_the_pages_are_the_computed_ones(cache):
    def error(strategy, distribution, n):
        return cache.get(strategy, distribution, n).error
    assert (f"{error('lagrange', 'chebyshev', 5):.2f}", f"{error('lagrange', 'uniform', 5):.2f}") == ("0.46", "0.44")
    assert (f"{error('linear', 'uniform', 6):.2f}", f"{error('linear', 'uniform', 5):.2f}") == ("0.50", "0.18")
    assert (f"{error('linear', 'uniform', 11):.3f}", f"{error('linear', 'uniform', 7):.3f}") == ("0.067", "0.062")
    assert (f"{error('hermite', 'uniform', 5):.2f}", f"{error('linear', 'uniform', 5):.2f}") == ("0.22", "0.18")
    assert (f"{error('hermite', 'uniform', 11):.3f}", f"{error('linear', 'uniform', 11):.3f}") == ("0.013", "0.067")

def test_the_claims_of_the_error_against_n_view(cache):
    """Odd n puts a node on the peak, even n does not; equally spaced: grows beyond about ten nodes; Chebyshev: decreases;
    the lines: decrease overall, not at every step."""
    def errors(strategy, distribution, counts):
        return [cache.get(strategy, distribution, n).error for n in counts]
    for parity in (range(9, 22, 2), range(10, 21, 2)):
        uniform = errors("lagrange", "uniform", parity)
        assert all(a < b for a, b in zip(uniform, uniform[1:], strict=False))
    for parity in (range(3, 22, 2), range(4, 21, 2)):
        chebyshev = errors("lagrange", "chebyshev", parity)
        assert all(a > b for a, b in zip(chebyshev, chebyshev[1:], strict=False))
    lines = errors("linear", "uniform", COUNTS)
    assert lines[-1] < lines[0] / 9 and any(a < b for a, b in zip(lines, lines[1:], strict=False))

def test_the_reliability_lab_compares_the_same_number_of_nodes():
    lab = lab_for("interpolation.reliability")
    s = lab.state(lab.settings())
    assert s.n == 11 and [(i.strategy, i.distribution) for i in s.shown] == list(RELIABILITY)
    assert {len(i.nodes) for i in s.shown} == {11}
    assert s.shown[1].error < s.shown[0].error / 10
    for view in ("curves", "convergence", "nodal"):
        state = lab.state(lab.settings() | {"view": view})
        lab.draw(figure(), state, None)
        assert lab.note(state) and lab.metrics(state)
    ratios = []
    for n in (11, 21):
        nodal = lab.state(lab.settings() | {"view": "nodal", "n": n})
        uniform, chebyshev = (max(values) for values in nodal.nodal)
        ratios.append(uniform / chebyshev)
    assert ratios[1] > ratios[0] > 4                                            # |w|, the factor the nodes bring, and its growth

# ------------------------------------------------------------------------------ fundamentals 1 and 3
def test_the_basis_lab():
    lab = lab_for("interpolation.basis")
    settings = lab.settings()
    s = lab.state(settings)
    assert lab.nodes == (-1.0, -0.5, 0.0, 0.5, 1.0) and s.values == tuple(runge(x) for x in lab.nodes)   # the Overview's opening
    assert s.degree == 4 and s.partition < 1e-14 and s.chosen == 2
    for i in range(5):
        assert [interpolation.lagrange_basis(lab.nodes, i, x) for x in lab.nodes] == [1.0 if j == i else 0.0 for j in range(5)]
    aligned = lab.state(lab.act("align", s, settings))
    assert aligned.degree == 0 and "line" in lab.note(aligned) and "at most 4" in lab.note(aligned)   # equal end values: a constant
    tilted = lab.state(lab.act("align", s, settings | {"values": (0.0,) + s.values[1:]}))
    assert tilted.degree == 1                                                    # other end values: a line of degree 1
    moved = lab.press("up", s, settings)
    assert moved["values"][2] == pytest.approx(1.1) and lab.state(moved).p != s.p
    assert lab.press("right", s, settings)["chosen"] == 3

class Pointer:
    """A matplotlib mouse event reduced to what the labs read."""
    def __init__(self, ax, x: float, y: float):
        self.inaxes, self.xdata, self.ydata = ax, x, y
        self.x, self.y = ax.transData.transform((x, y))

def test_a_dragged_point_keeps_its_distance_from_the_pointer():
    lab = lab_for("interpolation.basis")
    settings = lab.settings()
    s = lab.state(settings)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    x, y = lab.nodes[2], s.values[2]
    handle = lab.grab(fig, s, Pointer(ax, x, y + 0.08))                    # grabbed a little above the point
    assert handle == 2
    moved = lab.drag(fig, s, handle, Pointer(ax, x, y + 0.08 + 0.5), settings)
    assert moved["values"][2] == pytest.approx(round(y + 0.5, 2))                 # it moved by 0.5, no jump to the pointer
    lab = lab_for("interpolation.hermite")
    settings = lab.settings()
    s = lab.state(settings)
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    handle = lab.grab(fig, s, Pointer(ax, 0.0, s.values[0] + 0.05))
    assert handle == ("value", 0, 0)
    moved = lab.drag(fig, s, handle, Pointer(ax, 0.0, s.values[0] + 0.05 + 0.3), settings)
    assert moved["one_values"][0] == pytest.approx(round(s.values[0] + 0.3, 2))

def test_the_shape_lab_is_local_and_a_partition_of_unity():
    lab = lab_for("interpolation.shape")
    s = lab.state(lab.settings() | {"global": True})
    assert max(abs(sum(column) - 1) for column in zip(*s.hats, strict=True)) < 1e-15
    assert max(abs(a - b) for a, b in zip(s.field, s.global_curve, strict=True)) > 0.05
    lab.draw(figure(), s, 1)

def test_the_hermite_lab_checks_its_four_conditions_and_its_junction():
    lab = lab_for("interpolation.hermite")
    settings = lab.settings()
    s = lab.state(settings)
    piece = s.pieces[0]
    assert piece.x1 - piece.x0 == 0.5                                            # h = 0.5: the factor h matters
    assert (piece.y0, piece.y1, piece.m0, piece.m1) == (runge(0.0), runge(0.5), runge_slope(0.0), runge_slope(0.5))
    assert all(abs(shown_number(m.value)) < 1e-12 for m in lab.metrics(s)[1:])
    two = lab.state(settings | {"mode": "two"})
    value, slope, curvature = (shown_number(m.value) for m in lab.metrics(two))
    assert abs(value) < 1e-12 and abs(slope) < 1e-12 and abs(curvature) > 0.1
    assert two.nodes == (0.0, 0.5, 1.0)                                          # the laboratory's piece and its neighbour
    separate = lab.state(settings | {"mode": "two", "shared": False, "two_right": -1.5})
    assert abs(separate.pieces[1].slope(0.5) - separate.pieces[0].slope(0.5)) > 1
    assert "C⁰" in lab.note(separate)
    for state in (s, two, separate, lab.state(settings | {"parts": True})):
        lab.draw(figure(), state, None)

# ------------------------------------------------------------------------------ the FEA page
def test_the_bar_nodal_values_are_approximations_that_improve():
    errors = []
    for elements in (1, 2, 4, 8):
        solution = solve_bar(elements)
        errors.append(max(abs(u - bar_exact_displacement(x)) for x, u in zip(solution.nodes, solution.u, strict=True)))
        assert solution.u[0] == 0.0
        assert all(abs(solution.stress[k] - solution.stress[k - 1]) > 1e-3 for k in range(1, elements))   # jumps
    assert errors[0] > errors[1] > errors[2] > errors[3] > 1e-4                 # not exact at the nodes here

def test_the_beam_is_nodally_exact_here_c1_and_its_moment_jumps():
    for elements in (1, 2, 3, 6):
        solution = solve_beam(elements)
        for x, v, theta in zip(solution.nodes, solution.v, solution.theta, strict=True):
            assert v == pytest.approx(beam_exact_deflection(x), abs=1e-12)
            assert theta == pytest.approx(beam_exact_rotation(x), abs=1e-12)
        for k in range(1, elements):
            x = solution.nodes[k]
            assert abs(beam_moment(solution, k, x) - beam_moment(solution, k - 1, x)) > 1e-4
    assert solve_beam(1).v[-1] == pytest.approx(-11 / 60)                     # the tip deflection, exact

def test_every_lab_computes_for_its_choices_and_says_something():
    for key in LABS:
        lab = lab_for(key)
        settings = lab.settings()
        fig = figure()
        for control in lab.controls:
            for value in control.values[::3]:
                state = lab.state(settings | {control.key: value})
                lab.draw(fig, state, None)
                texts = [lab.note(state), lab.caption(state), lab.alert(state)] + [m.title + m.value + m.tip for m in lab.metrics(state)]
                assert not any(re.search(r"\[lab\.", text) for text in texts), key
                assert all(isinstance(lab.naming(action.key, state), str) for action in lab.actions), key

def test_the_labs_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, _settings, s = overview(strategy="hermite")
    assert lab.note(s) == "Agora cada trecho respeita também as inclinações nas extremidades."
    assert any(m.value == "5 valores + 5 derivadas" for m in lab.metrics(s))
    assert next(m for m in lab.metrics(s) if m.kind == "error").title == "Maior erro amostrado"

# ------------------------------------------------------------------------------ the pages
@pytest.mark.parametrize("chapter", sorted(CHAPTER_DESIGNS))
def test_the_pages_of_a_redesigned_chapter_link_to_what_exists(chapter):
    design = CHAPTER_DESIGNS[chapter]
    topics = [t.name for t in load_topics(chapter)]
    assert [page.name for page in design.fundamentals] == topics                # one page per topic, in order
    assert 2 <= len(topics) <= 3 and design.pages[-1].name == cp.FEA            # the directive's sidebar
    assert all(page.icon for page in design.fundamentals)                      # the Overview's cards are made from the pages
    for page in design.fundamentals:                                           # a page opens from the main laboratory's experiment
        opening = page.sections[0].blocks[0]
        assert isinstance(opening, cp.Prose) and opening.id == "lab" and opening.text.startswith("In the laborator"), page.name
        assert opening.text.rstrip().endswith("?") and 40 <= len(opening.text.split()) <= 90, page.name
    assert design.overview.lead and design.overview.journey                    # one sentence above the lab, one line of journey
    lab = lab_for(design.overview.lab)                                         # contextual access: a link to a page of the chapter
    assert [a.key for a in lab.actions if a.opens] == ["why"]
    assert lab.link("why", lab.state(lab.settings())) in topics + [""]
    assert design.overview.lab in LABS
    parser = MathTextParser("agg")
    for page in design.pages:
        assert page.sections
        for section in page.sections:
            for block, _prefix in cp.walk(section.blocks, ""):
                if isinstance(block, cp.Lab):
                    assert block.key in LABS
                elif isinstance(block, cp.Code):
                    assert block.topic in TOPIC_CODE
                elif isinstance(block, cp.Formula):
                    parser.parse(block.latex)
    texts = page_texts(design)
    assert len(texts) > 50 and all(text for text, _required in texts.values())

def test_a_fundamentals_page_reads_observe_experiment_explain_and_leaves_fea_to_its_page():
    for design in CHAPTER_DESIGNS.values():
        for page in design.fundamentals:
            assert [section.step for section in page.sections] == ["observe", "experiment", "explain"], page.name
            asides = [block.kind for section in page.sections for block, _ in cp.walk(section.blocks, "")
                      if isinstance(block, cp.Aside)]
            assert cp.FEA not in asides, page.name                              # every application is on the FEA page
        fea = design.page(cp.FEA)
        assert any(isinstance(block, cp.Lab) for section in fea.sections for block in section.blocks)

@pytest.mark.parametrize("chapter", sorted(CHAPTER_DESIGNS))
def test_a_chapter_reads_in_five_to_ten_minutes(chapter):
    """About 200 to 250 words a minute for technical prose: the whole chapter, its expandable details included."""
    words = sum(len(text.split()) for text, _required in page_texts(CHAPTER_DESIGNS[chapter]).values())
    assert 1000 <= words <= 2300, words
