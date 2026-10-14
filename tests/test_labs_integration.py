# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_labs_integration.py
# ==============================================================================
"""The redesigned Numerical integration chapter (the app's chapter 5), without Qt: its laboratories compute what the
cores compute, compare the rules at the same number of evaluations, say rounding as rounding, and every number its
pages quote is the computed one. The generic checks of every lab and page are in tests/test_labs.py."""
import math

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, integration
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.integration import EVALUATIONS, piece_error, pieces_of, rule_checks
from numerical_fundamentals.explorers.integration_fea import SHAPES, exact_bending_energy, pattern_energy, stiffness

GUIDE_M3 = {"trapezoidal": (1.753931092464825, 3.5649264e-2), "simpson": (1.718861151876593, 5.7932342e-4),
            "gauss_legendre": (1.718281004372522, 8.2408652e-7)}         # the reference values of the chapter's design, m = 3

def figure(width: float = 9, height: float = 5) -> Figure:
    result = Figure(figsize=(width, height))
    FigureCanvasAgg(result)
    return result

def quadrature(**changes):
    lab = lab_for("integration.overview")
    settings = lab.settings() | changes
    return lab, settings, lab.state(settings)

# ------------------------------------------------------------------------------ the Overview's laboratory
def test_the_quadrature_lab_opens_on_e_to_the_x_with_one_plot_and_four_choices_of_m():
    lab, _settings, s = quadrature()
    assert (s.item.key, s.method, s.m, s.view) == ("exp", "trapezoidal", 5, "rules")
    assert [c.key for c in lab.controls] == ["integrand", "method", "m"] and lab.controls[2].values == (3, 5, 9, 15)
    assert lab.controls[1].values == ("trapezoidal", "simpson", "gauss_legendre") and lab.controls[2].label == "Points m"
    assert [(a.key, a.toggle) for a in lab.actions] == [("why", False), ("errors", True)]
    assert (lab.link("why", s), lab.naming("why", s)) == ("newton_cotes", "Understand trapezoids and Simpson  →")
    gauss = lab.state(lab.settings() | {"method": "gauss_legendre"})
    assert (lab.link("why", gauss), lab.naming("why", gauss)) == ("gauss_legendre", "Why these points?  →")
    assert s.item.exact == math.e - 1 and (s.item.a, s.item.b) == (0.0, 1.0)

def test_the_reference_values_of_the_guide_for_three_evaluations():
    _lab, _settings, s = quadrature(m=3)
    for run in s.runs:
        value, error = GUIDE_M3[run.method]
        assert run.value == pytest.approx(value, abs=2e-15)
        assert run.error == pytest.approx(error, rel=1e-7)
    assert s.runs[0].value == integration.trapezoidal(math.exp, 0.0, 1.0, 2)             # the readable cores' own values
    assert s.runs[1].value == integration.simpson(math.exp, 0.0, 1.0, 2)
    assert s.runs[2].value == integration.gauss_legendre(math.exp, 0.0, 1.0, 3)

@pytest.mark.parametrize("key", ["exp", "runge", "sqrt", "sin"])
def test_every_rule_evaluates_f_the_same_number_of_times(key):
    for m in EVALUATIONS:
        _lab, _settings, s = quadrature(integrand=key, m=m)
        trapezoids, simpson, gauss = s.runs
        assert [run.evaluations for run in s.runs] == [m, m, m]                     # counted while the cores ran
        assert trapezoids.subintervals == simpson.subintervals == m - 1 and (m - 1) % 2 == 0   # Simpson's parity
        h = (s.item.b - s.item.a) / (m - 1)
        assert trapezoids.nodes == pytest.approx([s.item.a + i * h for i in range(m)], abs=1e-15)
        assert all(s.item.a < x < s.item.b for x in gauss.nodes)                       # Gauss does not use the ends
        for run in s.runs:
            assert sum(w * y for w, y in zip(run.weights, run.values, strict=True)) == pytest.approx(run.value, abs=1e-14)
            assert sum(run.weights) == pytest.approx(s.item.b - s.item.a, abs=1e-14)

def test_errors_at_rounding_are_said_and_a_computed_zero_is_a_zero():
    lab, _settings, s = quadrature(m=15)
    gauss = s.runs[2]
    assert gauss.error == 0 and gauss.at_rounding
    metric = next(m for m in lab.metrics(s) if m.title == "Error · Gauss-Legendre")
    assert metric.value == "0" and "computed zero" in metric.detail and metric.kind == "plain"
    lab, _settings, s = quadrature(m=9)
    gauss = s.runs[2]
    assert 0 < gauss.error <= gauss.rounding and "rounding level" in lab.metrics(s)[2].detail
    assert "rounding" in lab.note(s)
    lab, _settings, s = quadrature(m=5)
    assert not any(run.at_rounding for run in s.runs) and "rounding" not in lab.note(s)

def test_the_notes_say_what_the_numbers_show():
    for m in (7, 9, 11, 13, 15):                                                       # the trapezoids win from m = 7
        _lab, _settings, s = quadrature(integrand="runge", m=m)
        assert min(s.runs, key=lambda run: run.error).method == "trapezoidal"
    simpson = [quadrature(integrand="runge", m=m)[2].runs[1].error for m in (5, 7)]
    assert simpson[1] > simpson[0]                                                    # not smaller at every step
    _lab, _settings, s = quadrature(integrand="sqrt", m=15)
    assert all(run.error > 1e-5 for run in s.runs)                                    # slow for every rule
    _lab, _settings, s = quadrature(integrand="sin", m=3)
    assert s.runs[0].value < 0 < s.item.exact                                         # the integral is signed

def test_plot_draws_the_chosen_rule_and_writes_the_exact_value():
    lab = lab_for("integration.overview")
    scales = []
    for method in ("trapezoidal", "simpson", "gauss_legendre"):
        s = lab.state(lab.settings() | {"method": method})
        fig = figure(9, 4)
        lab.draw(fig, s, None)
        ax, _panel = fig.axes
        scales.append(ax.get_ylim())
        regions = [c for c in ax.collections if isinstance(c, PolyCollection)]
        assert len(regions) >= 1                                                       # the exact region under f
        if method == "gauss_legendre":
            assert len(regions) == 2 and len(ax.patches) == s.m                        # weighted contributions plus exact region
        else:
            assert len(regions) > 2
        assert any("1.7182818" in t.get_text() and "e − 1" in t.get_text() for t in ax.texts)    # the reference, plainly
    assert scales[0] == scales[1] == scales[2]
    s = lab.state(lab.settings() | {"method": "gauss_legendre"})
    fig = figure(9, 4)
    lab.draw(fig, s, ("node", 1))
    assert "W₂ f(x₂)" in fig.axes[0].texts[-1].get_text()
    assert lab.hit(fig, s, None) is None

def test_the_errors_in_the_strip_have_two_digits():
    lab, _settings, s = quadrature(m=3)
    values = [m.value for m in lab.metrics(s)[:3]]
    assert values == ["3.6 × 10<sup>−2</sup>", "5.8 × 10<sup>−4</sup>", "8.2 × 10<sup>−7</sup>"]
    assert lab.metrics(s)[3].title.startswith("Exact integral") and lab.metrics(s)[3].value == "1.7182818"

def test_one_scale_per_function_holds_every_curve_drawn():
    lab = lab_for("integration.overview")
    for key in ("exp", "runge", "sqrt", "sin"):
        low, high = lab.window(key)
        for m in (3, 5, 15):
            s = lab.state(lab.settings() | {"integrand": key, "m": m})
            assert s.window == (low, high) and low < min(s.fx) and high > max(s.fx)

def test_the_error_view():
    lab, _settings, s = quadrature(errors=True)
    assert s.view == "errors" and set(s.errors) == {"trapezoidal", "simpson", "gauss_legendre"}
    fig = figure()
    lab.draw(fig, s, None)
    assert "|Q − I|" in lab.caption(s) and len(fig.axes) == 2

@pytest.mark.parametrize("key", ["exp", "runge", "sqrt", "sin"])
@pytest.mark.parametrize("m", [3, 5, 15])
def test_gauss_rectangles_show_signed_weighted_contributions_without_trimming(key, m):
    lab, _settings, s = quadrature(integrand=key, method="gauss_legendre", m=m)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    assert len(ax.patches) == m
    areas = []
    for rectangle, x, y, weight in zip(ax.patches, s.run.nodes, s.run.values, s.run.weights, strict=True):
        assert rectangle.get_width() == pytest.approx(weight)
        assert rectangle.get_x() + rectangle.get_width() / 2 == pytest.approx(x)
        assert rectangle.get_y() == 0 and rectangle.get_height() == y
        assert ax.get_xlim()[0] < rectangle.get_x()
        assert rectangle.get_x() + rectangle.get_width() < ax.get_xlim()[1]
        assert bool(rectangle.get_hatch()) == (y < 0)
        areas.append(rectangle.get_width() * rectangle.get_height())
    assert sum(areas) == pytest.approx(s.run.value, abs=1e-14)
    assert ax.patches[0].get_x() < s.item.a
    assert ax.patches[-1].get_x() + ax.patches[-1].get_width() > s.item.b
    assert "not a partition" in lab.caption(s)


@pytest.mark.parametrize("width", [5, 9])
@pytest.mark.parametrize("errors", [False, True])
def test_errors_stay_visible_in_the_figure_and_stack_below_when_narrow(width, errors):
    lab, _settings, s = quadrature(m=3, errors=errors)
    fig = figure(width, lab.height_for(int(width * 100)) / 100)
    lab.draw(fig, s, None)
    assert len(fig.axes) == 2
    plot, panel = fig.axes
    assert getattr(lab, "metrics_inside", False)
    assert len(lab.metrics(s)) == 4
    texts = [text.get_text() for text in panel.texts]
    assert all(name in texts for name in ("Trapezoids", "Simpson", "Gauss-Legendre"))
    assert all(value in texts for value in ("0.0356", "5.79 × 10⁻⁴", "8.24 × 10⁻⁷"))
    assert any("3 evaluations" in text for text in texts)
    if width == 5:
        assert panel.get_position().y1 < plot.get_position().y0
    else:
        assert panel.get_position().x0 > plot.get_position().x1


# ------------------------------------------------------------------------------ the cores the chapter shows
def test_the_degrees_of_exactness_of_the_rules():
    for k in (0, 1):                                                                   # trapezoids: constants and lines
        assert integration.trapezoidal(lambda x, k=k: x ** k, 0.0, 2.0, 4) == pytest.approx(2 ** (k + 1) / (k + 1), abs=1e-14)
    assert abs(integration.trapezoidal(lambda x: x * x, 0.0, 2.0, 4) - 8 / 3) > 1e-3
    for k in (0, 1, 2, 3):                                                             # Simpson: up to degree 3
        assert integration.simpson(lambda x, k=k: x ** k, 0.0, 2.0, 2) == pytest.approx(2 ** (k + 1) / (k + 1), abs=1e-14)
    assert abs(integration.simpson(lambda x: x ** 4, 0.0, 2.0, 2) - 32 / 5) > 1e-2
    for n in range(1, 9):                                                              # Gauss: up to degree 2n - 1
        for k in range(2 * n):
            exact = (2 ** (k + 1) - (-1) ** (k + 1)) / (k + 1)                         # on [-1, 2]
            assert integration.gauss_legendre(lambda x, k=k: x ** k, -1.0, 2.0, n) == pytest.approx(exact, rel=1e-13, abs=1e-13)
        assert abs(integration.gauss_legendre(lambda x, k=2 * n: x ** k, -1.0, 1.0, n) - 2 / (2 * n + 1)) > 1e-6         # far above rounding

def test_nodes_weights_symmetry_and_the_map_to_an_interval():
    for n in range(1, 41):
        z, w = integration.legendre_rule(n)
        c = rule_checks(n)
        assert c.converged and c.residual < 1e-13 and c.symmetry < 1e-15 and c.smallest_weight > 0
        assert abs(c.weight_sum) < 1e-14 and (n == 1 or c.gap > 0) and all(a < b for a, b in zip(z, z[1:], strict=False))
        if n <= 12:
            assert c.orthogonality < 1e-12
        xs, Ws = integration.gauss_points(2.0, 5.0, n)
        assert xs == [3.5 + 1.5 * zi for zi in z] and Ws == [1.5 * wi for wi in w] and sum(Ws) == pytest.approx(3.0, abs=1e-13)
    z, w = integration.legendre_rule(2)
    assert z == pytest.approx([-1 / math.sqrt(3), 1 / math.sqrt(3)], abs=2.3e-16) and w == pytest.approx([1.0, 1.0], abs=1e-15)

# ------------------------------------------------------------------------------ fundamentals 1 and 2
def test_the_composite_lab_measures_the_order_it_quotes():
    lab = lab_for("integration.composite")
    assert all(n % 2 == 0 for n in lab.controls[1].values)                            # Simpson's parity, every N
    base = lab.settings()
    assert (base["method"], base["n"], base["integrand"]) == ("trapezoidal", 4, "exp")
    trapezoids = lab.state(base | {"n": 2})
    simpson = lab.state(base | {"n": 2, "method": "simpson"})
    assert (f"{trapezoids.ratio:.2f}", f"{simpson.ratio:.1f}") == ("3.99", "15.7")    # quoted on the page
    pieces = sum(piece_error(trapezoids.item, trapezoids.run, piece) for piece in pieces_of(trapezoids.run))
    assert pieces == pytest.approx(trapezoids.run.signed_error, rel=1e-12)            # the integral of f − p is I − Q
    for method in ("trapezoidal", "simpson"):
        for n in (2, 8, 64):
            assert lab.state(base | {"integrand": "sin2", "method": method, "n": n}).run.at_rounding
    assert all(lab.state(base | {"integrand": "cube", "method": "simpson", "n": n}).run.at_rounding for n in (2, 6, 64))
    assert lab.state(base | {"integrand": "quartic", "method": "simpson", "n": 4}).ratio == pytest.approx(16, rel=1e-9)
    s = lab.state(base | {"integrand": "sin2"})
    assert next(m for m in lab.metrics(s) if m.title.startswith("Error ratio")).value == "—"
    for hovered in (None, 0, 1):
        lab.draw(figure(), lab.state(base | {"method": "simpson"}), hovered)

def test_the_gauss_rule_lab_follows_the_five_steps():
    lab = lab_for("integration.gauss_rule")
    s = lab.state(lab.settings())
    assert s.n == 3 and s.run.evaluations == 3
    table = lab.table(s, 1)
    assert len(table.rows) == 3 and table.chosen == 1 and table.total[-1] == f"{s.run.value:.10f}"
    assert float(table.total[2]) == pytest.approx(2.0) and float(table.total[4]) == pytest.approx(1.0)
    for row, z, w in zip(table.rows, s.z, s.w, strict=True):
        assert float(row[3]) == pytest.approx(0.5 + 0.5 * z, abs=1e-10) and float(row[4]) == pytest.approx(0.5 * w, abs=1e-10)
    lab.draw(figure(), s, 1)

def test_the_exactness_lab():
    lab = lab_for("integration.exactness")
    for n in range(1, 7):
        s = lab.state({"n": n})
        assert all(abs(s.difference(k)) <= s.scale for k in s.ks if k <= 2 * n - 1)
        assert abs(s.difference(2 * n)) > 1e5 * s.scale                             # k = 2n: missed
        assert all(abs(s.difference(k)) <= s.scale for k in s.ks if k % 2)            # odd powers, by symmetry
        lab.draw(figure(), s, 2 * n)
    assert lab.state({"n": 3}).rule[6] == pytest.approx(0.24, abs=1e-14)              # the book's x^6 with 3 points

def test_the_legendre_lab_and_its_newton_paths():
    lab = lab_for("integration.legendre")
    for n in range(1, 9):
        s = lab.state(lab.settings() | {"n": n, "newton": True})
        assert all(path[-1] == point for path, point in zip(s.paths, s.points, strict=True))
        lab.draw(figure(), s, 0)
        assert lab.note(s)
    assert lab.state(lab.settings()).n == 4 and "converged" in lab.note(lab.state(lab.settings() | {"newton": True}))

# ------------------------------------------------------------------------------ the FEA page
def test_the_quadrilateral_quotes_what_it_computes():
    rectangle = {n: stiffness(SHAPES["rectangle"], n) for n in (1, 2, 3, 10)}
    distorted = {n: stiffness(SHAPES["distorted"], n) for n in (1, 2, 3, 10)}
    assert abs(rectangle[2] - rectangle[10]).max() < 1e-14 and abs(rectangle[3] - rectangle[10]).max() < 1e-14
    assert abs(distorted[2] - distorted[10]).max() > 1e-3 > abs(distorted[3] - distorted[10]).max()
    for k in (*rectangle.values(), *distorted.values()):
        assert abs(k - k.T).max() < 1e-15
    for shape in ("rectangle", "distorted"):
        assert abs(pattern_energy(shape, 1, "bending")) < 1e-15                      # hourglass: no energy with 1 x 1
        assert pattern_energy(shape, 2, "bending") > 1e-3
        assert all(abs(pattern_energy(shape, n, "rotation")) < 1e-15 for n in (1, 2, 3))
        stretch = [pattern_energy(shape, n, "stretch") for n in (1, 2, 10)]
        assert max(stretch) - min(stretch) < 1e-15                                     # constant strain: one point suffices
        zeros = {n: int(sum(abs(v) < 1e-12 for v in np.linalg.eigvalsh(stiffness(SHAPES[shape], n)))) for n in (1, 2)}
        assert zeros == {1: 5, 2: 3}                                                   # two hourglass modes + three rigid
    assert f"{pattern_energy('rectangle', 2, 'bending') / exact_bending_energy():.2f}" == "7.25"   # quoted on the page

def test_the_element_lab_reads_and_draws():
    lab = lab_for("integration.element")
    base = lab.settings()
    assert (base["rule"], base["shape"], base["mode"]) == (2, "rectangle", "bending")
    for rule in (1, 2, 3):
        for shape in ("rectangle", "distorted"):
            for mode in ("bending", "stretch", "rotation"):
                s = lab.state(base | {"rule": rule, "shape": shape, "mode": mode})
                assert len(s.points) == rule * rule and lab.note(s) and lab.metrics(s)
                lab.draw(figure(), s, 0)
    reduced = lab.state(base | {"rule": 1})
    assert "spurious" in lab.note(reduced) and reduced.points[0].density < 1e-30

def test_the_integration_labs_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, _settings, s = quadrature()
    assert lab.controls[2].label == "Pontos m"
    assert lab.note(s).startswith("O mesmo número de pontos") and lab.metrics(s)[0].title == "Erro · Trapézios"
    assert lab_for("integration.element").controls[0].label == "Pontos de Gauss"
