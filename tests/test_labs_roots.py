# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_labs_roots.py
# ==============================================================================
"""The redesigned Roots of equations chapter (the app's chapter 2), without Qt: its laboratories run the readable cores,
compare the fixed point and Newton with the same test, read every ending from what happened (never forced), and every
number its pages quote is the computed one. The generic checks of every lab and page are in tests/test_labs.py."""
import math

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, roots
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.roots import (EQUATIONS, ROOT, TOLERANCE, X_WINDOW, cubic, cubic_slope, frozen_phi, newton_run,
                                                    pair_text, phi_cbrt, phi_cube, phi_slope, stop_text)
from numerical_fundamentals.explorers.base import sci
from numerical_fundamentals.explorers.roots_fea import (LOAD, factorizations, internal_force, limit_point, solve,
                                                        tangent_stiffness)
from numerical_fundamentals.gui.chapter_pages import page_texts
from numerical_fundamentals.gui.pages_roots import ROOTS

def figure(width: float = 12, height: float = 4.5) -> Figure:
    result = Figure(figsize=(width, height))
    FigureCanvasAgg(result)
    return result

def state(key: str, **changes):
    lab = lab_for(key)
    settings = lab.settings() | changes
    return lab, settings, lab.state(settings)

def page_text() -> str:
    """Retained internal page data: its quoted numerical examples still agree with the cores."""
    return " ".join(text for text, _required in page_texts(ROOTS).values())

# ------------------------------------------------------------------------------ the cores
def test_newton_is_the_fixed_point_iteration_of_phi_n():
    phi = roots.newton_phi(cubic, cubic_slope)
    assert phi(2.0) == 2.0 - cubic(2.0) / cubic_slope(2.0) == 2.1
    assert roots.newton_iteration(cubic, cubic_slope, 2.0, TOLERANCE) == roots.fixed_point_iteration(phi, cubic, 2.0, TOLERANCE)

def test_the_counts_of_the_guide_come_from_the_cores():
    """x0 = 2, |f(x_k)| < 10^-8: Newton in 3 iterations, phi_1(x) = cbrt(2x + 5) in 10 (the reference of the chapter's design)."""
    newton = roots.newton_iteration(cubic, cubic_slope, 2.0, 1e-8)
    fixed = roots.fixed_point_iteration(phi_cbrt, cubic, 2.0, 1e-8)
    assert (len(newton) - 1, len(fixed) - 1) == (3, 10)
    assert abs(cubic(newton[-1])) < 1e-8 <= abs(cubic(newton[-2]))
    assert abs(cubic(fixed[-1])) < 1e-8 <= abs(cubic(fixed[-2]))
    assert [f"{x:.6f}" for x in newton] == ["2.000000", "2.100000", "2.094568", "2.094551"]   # the mockup's table

def test_the_residual_test_comes_before_the_step():
    assert roots.fixed_point_iteration(phi_cbrt, cubic, ROOT, 1e-8) == [ROOT]          # nothing to do at the root

def test_the_reference_root_is_cardanos():
    companion = np.roots([1, 0, -2, -5])                                            # numpy: the companion matrix's eigenvalues
    assert abs(cubic(ROOT)) < 1e-14 and ROOT == pytest.approx(companion[np.isreal(companion)].real[0], abs=1e-14)

# ------------------------------------------------------------------------------ the Overview
def test_the_overview_always_compares_complete_runs_without_step_controls():
    lab, settings, s = state("roots.overview")
    assert s.compare and s.x0 == 3.0
    assert [c.key for c in lab.controls] == ["method"]
    assert [a.key for a in lab.actions] == ["why"] and lab.restore
    assert lab.advance(s, settings) is None and lab.limit("pos", settings) is None
    assert s.fixed.iterates == tuple(roots.fixed_point_iteration(phi_cbrt, cubic, 3.0, TOLERANCE))
    assert s.newton.iterates == tuple(roots.newton_iteration(cubic, cubic_slope, 3.0, TOLERANCE))
    assert (s.newton.last, s.fixed.last) == (5, 11)
    assert lab.link("why", s) == "newton"
    other = lab.state(settings | {"method": "fixed", "compare": False, "pos": 1})
    assert other.compare and other.fixed == s.fixed and other.newton == s.newton
    assert lab.link("why", other) == "fixed_point"

def test_final_root_errors_iterations_and_actual_stop_reasons_are_shown():
    for x0 in (ROOT, 2.0, 0.0, -1.75):
        lab, _settings, s = state("roots.overview", x0=x0)
        metrics = lab.metrics(s)
        assert len(metrics) == 2
        for metric, run in zip(metrics, (s.fixed, s.newton), strict=True):
            assert metric.value == sci(abs(run.iterates[-1] - ROOT), 3)
            assert f"{run.last} iterations" in metric.detail
            assert stop_text(run) in metric.detail
            assert metric.detail_kind == ("ok" if run.met else "warning")
        assert "the residual, not the error" in lab.caption(s)
    assert s.newton.stop == "limit" and "limit of 50 iterations" in metrics[1].detail
    assert s.fixed.met and s.newton.residuals[-1] >= TOLERANCE

def test_shared_start_is_dragged_from_either_picture_and_moved_by_keyboard():
    lab, settings, s = state("roots.overview")
    fig = figure()
    lab.draw(fig, s, None)
    assert len(fig.axes) == 2
    for ax, point in zip(fig.axes, ((3.0, 3.0), (3.0, 0.0)), strict=True):
        event = MouseEvent("motion_notify_event", fig.canvas, *ax.transData.transform(point))
        assert lab.hit(fig, s, event) == "handle" and lab.grab(fig, s, event) == "handle"
        moved = lab.drag(fig, s, "handle", MouseEvent("motion_notify_event", fig.canvas, *ax.transData.transform((1.5, point[1]))), settings)
        assert moved["x0"] == pytest.approx(1.5, abs=0.011)
        t = lab.state(moved)
        assert t.fixed.iterates[0] == t.newton.iterates[0] == t.x0 and t.compare
    assert lab.press("up", s, settings)["x0"] == 3.1
    assert lab.press("left", s, settings)["x0"] == 2.9
    assert lab.start(settings, 9.0)["x0"] == 3.5 and lab.start(settings, -9.0)["x0"] == -2.5

def test_comparison_retains_computed_paths_and_marks_clipped_iterates():
    lab = lab_for("roots.overview")
    fig = figure()
    for x0 in (2.0, 0.8, -1.75):
        s = lab.state(lab.settings() | {"x0": x0})
        lab.draw(fig, s, None)
        assert len(fig.axes) == 2
        assert [ax.get_title(loc="left") for ax in fig.axes] == [f"Fixed point: {s.fixed.last} steps", f"Newton: {s.newton.last} steps"]
        assert all(ax.get_xlim() == X_WINDOW for ax in fig.axes)
    assert lab.alert(lab.state(lab.settings() | {"x0": 0.8})).startswith("x₁ = −75.3")
    narrow = figure(5.0, 5.0)
    lab.draw(narrow, s, None)
    assert narrow.axes[0].get_position().y0 > narrow.axes[1].get_position().y1

def test_the_step_formatting_helper_keeps_distinct_guesses_distinct():
    assert pair_text(3.0, 2.36) == ("3.00", "2.36")
    assert pair_text(2.0951, 2.0946) == ("2.0951", "2.0946")

# ------------------------------------------------------------------------------ fundamentals 1
def test_phi_1_satisfies_the_guarantee_on_2_3():
    """phi_1(I) inside I and |phi_1'| <= q < 1 on I = [2, 3], checked on a grid; the numbers the page quotes."""
    grid = [2 + i / 1000 for i in range(1001)]
    assert all(2 <= phi_cbrt(x) <= 3 for x in grid)
    q = max(abs(phi_slope("cbrt", x, 0.0)) for x in grid)
    assert q == phi_slope("cbrt", 2.0, 0.0) and f"{q:.4f}" == "0.1541"
    assert (f"{phi_cbrt(2.0):.4f}", f"{phi_cbrt(3.0):.4f}") == ("2.0801", "2.2240")
    text = page_text()
    assert "φ₁(2) = 2.0801 and φ₁(3) = 2.2240" in text and "q = φ₁′(2) = 0.1541" in text

def test_the_slopes_at_the_root_and_the_observed_ratios():
    lab, settings, s = state("roots.fixed_point")
    assert settings["x0"] == 3.0 and s.run.last == 11                                # the Overview's start and its 11 steps
    assert f"{s.slope:.3f}" == "0.152" and s.ratios[-1] == pytest.approx(s.slope, rel=1e-3)
    assert all(x > ROOT for x in s.run.iterates)                                     # from x0 = 3, one side: phi_1' > 0
    _lab, _settings, below = state("roots.fixed_point", x0=2.0)
    assert below.run.last == 10 and all(x < ROOT for x in below.run.iterates)        # and from x0 = 2, the other side
    _lab, _settings, cube = state("roots.fixed_point", phi="cube")
    assert f"{cube.slope:.2f}" == "6.58"
    _lab, _settings, newton = state("roots.fixed_point", phi="newton")
    assert abs(newton.slope) < 1e-12 and newton.ratios[-1] < 1e-3                    # far below phi_1's 0.152
    assert "φ₁′(r) = 0.152" in page_text() and "φ₂′(r) = 6.58" in page_text()

def test_phi_2_runs_away_until_the_double_range_overflows():
    lab, _settings, s = state("roots.fixed_point", phi="cube")
    assert s.run.stop == "overflow" and s.run.last == 6 and abs(s.run.iterates[-1]) > 1e200
    assert state("roots.fixed_point", phi="cube", x0=2.0)[2].run.last == 9
    with pytest.raises(OverflowError):
        cubic(s.run.iterates[-1])                                                    # the next test cannot even be evaluated
    assert lab.metrics(s)[2].value == "—" and "overflows" in lab.metrics(s)[1].detail

def test_a_frozen_slope_converges_or_not_by_where_it_was_frozen():
    _lab, _settings, at_two = state("roots.fixed_point", phi="frozen", x0=2.0)
    assert at_two.run.met and f"{at_two.slope:.3f}" == "-0.116"
    errors = [x - ROOT for x in at_two.run.iterates]
    assert all(a * b < 0 for a, b in zip(errors[1:], errors[2:], strict=False))     # alternating: phi' < 0
    _lab, _settings, at_three = state("roots.fixed_point", phi="frozen", x0=3.0)
    assert at_three.run.met and at_three.run.last == 34 and f"{at_three.slope:.3f}" == "0.554"
    _lab, _settings, at_zero = state("roots.fixed_point", phi="frozen", x0=0.0)
    assert at_zero.run.stop == "overflow"
    assert all(frozen_phi(EQUATIONS["cubic"], 0.0)(x) == phi_cube(x) for x in (-1.0, 0.5, 2.0))   # phi_2 is the slope frozen at 0

def test_the_interval_option_shows_only_for_phi_1_and_draws_the_square():
    lab, settings, s = state("roots.fixed_point", interval=True)
    interval = next(c for c in lab.controls if c.key == "interval")
    assert lab.shown(interval, settings) and not lab.shown(interval, settings | {"phi": "cube"})
    fig = figure()
    lab.draw(fig, s, None)
    assert s.interval and s.window[0] <= 2.0 and s.window[1] >= 3.0
    assert "every x₀ in [2, 3] converges" in lab.note(s)

# ------------------------------------------------------------------------------ fundamentals 2
def test_newton_on_the_cubic_converges_quadratically_with_the_predicted_constant():
    lab, _settings, s = state("roots.newton")
    measured = [ratio for ratio in s.ratios if ratio is not None]
    assert s.x0 == 3.0 and s.run.last == 5 and measured[-1] == pytest.approx(s.constant, rel=2e-3)   # the lab opens at x0 = 3
    assert "x³ − 2x − 5 from 3: five iterations" in page_text()
    lab, _settings, s = state("roots.newton", x0_cubic=2.0)
    assert s.run.last == 3 and f"{s.constant:.3f}" == "0.563"
    assert s.ratios[-1] == pytest.approx(s.constant, rel=1e-3)
    _lab, _settings, far = state("roots.newton", x0_cubic=0.8)
    assert far.errors[-1] == 0 and far.ratios[-1] is None                             # e_(k+1) at rounding: left out
    assert "f″(r)/(2f′(r)) = 0.563" in page_text()

def test_a_nearly_horizontal_tangent_throws_the_iterate_far():
    lab, _settings, s = state("roots.newton", x0_cubic=0.8)
    assert f"{cubic_slope(0.8):.2f}" == "-0.08" and f"{s.run.iterates[1]:.1f}" == "-75.3" and s.run.last == 16
    assert lab.alert(s).startswith("x₁ = −75.3") and s.run.met
    assert "x₁ = −75.3, outside the window but not outside the" in page_text() and "16 iterations" in page_text()

def test_a_horizontal_tangent_stops_the_run_without_a_step():
    lab, _settings, s = state("roots.newton", equation="cos", x0_cos=0.0)
    assert s.run.stop == "flat" and s.run.iterates == (0.0,) and s.root is None
    with pytest.raises(ZeroDivisionError):
        roots.newton_iteration(math.cos, lambda x: -math.sin(x), 0.0, TOLERANCE)    # the core's own division
    fig = figure()
    lab.draw(fig, s, None)
    dashed = [line for line in fig.axes[0].get_lines() if line.get_linestyle() == "--"]
    assert dashed and all(y == 1.0 for y in dashed[0].get_ydata())                  # the horizontal tangent, drawn
    assert "horizontal" in lab.note(s) and "f′(x<sub>0</sub>) = 0" in lab.metrics(s)[0].detail

def test_cos_from_0_1_reaches_another_root_and_converges_faster_than_quadratically():
    lab, _settings, s = state("roots.newton", equation="cos", x0_cos=0.1)
    assert f"{s.run.iterates[1]:.2f}" == "10.07" and s.root == pytest.approx(3.5 * math.pi, abs=0)
    assert "another root, 7π/2" in lab.note(s)
    assert abs(s.constant) < 1e-12 and lab.metrics(s)[2].value == "0"                # f''(r) = -cos r = 0 at every root
    _lab, _settings, near = state("roots.newton", equation="cos", x0_cos=1.0)
    assert near.root == math.pi / 2 and "faster" in lab.note(near)
    assert "x₁ = 10.07 and converges to another root, 7π/2" in page_text()

def test_the_cycle_is_an_exact_repetition():
    lab, _settings, s = state("roots.newton", equation="cycle")
    assert s.run.stop == "cycle" and s.run.iterates == (0.0, 1.0, 0.0)
    assert "cycle" in lab.note(s) and "x₁ = 1 and x₂ = 0 exactly" in page_text()
    _lab, _settings, converging = state("roots.newton", equation="cycle", x0_cycle=-2.0)
    assert converging.run.met and converging.root == pytest.approx(-1.7692923542386314, abs=1e-15)

def test_every_newton_start_computes_and_draws():
    lab = lab_for("roots.newton")
    fig = figure()
    for key in ("cubic", "cos", "cycle"):
        control = next(c for c in lab.controls if c.key == f"x0_{key}")
        for x0 in control.values[::4]:
            s = lab.state(lab.settings() | {"equation": key, control.key: x0})
            lab.draw(fig, s, 0)
            assert lab.note(s) and lab.table(s, 0).rows and len(lab.table(s, None).rows) <= 10

def test_newton_for_systems_quoted_by_the_page():
    def F(v):
        return np.array([v[0] ** 2 + v[1] ** 2 - 2, v[0] ** 2 - v[1] ** 2 - 1])

    def J(v):
        return np.array([[2 * v[0], 2 * v[1]], [2 * v[0], -2 * v[1]]])
    iterates = roots.newton_system(F, J, [1.0, 1.0], 1e-12)
    assert [f"({x:.5g}, {y:.5g})" for x, y in iterates[1:4]] == ["(1.25, 0.75)", "(1.225, 0.70833)", "(1.2247, 0.70711)"]
    assert f"{iterates[3][0]:.5f}" == "1.22474"
    assert "(1.25, 0.75), (1.225, 0.70833) and (1.22474, 0.70711)" in page_text()

# ------------------------------------------------------------------------------ the FEA page
def test_the_tangent_stiffness_is_the_derivative_of_the_internal_force():
    for w in (0.0, 10.0, 30.0, 60.0):
        h = 1e-4
        numeric = (internal_force(w + h) - internal_force(w - h)) / (2 * h)
        assert tangent_stiffness(w) == pytest.approx(numeric, rel=1e-6)

def test_the_limit_point_is_where_the_tangent_vanishes():
    w, p = limit_point()
    assert abs(tangent_stiffness(w)) < 1e-6 * tangent_stiffness(0.0)
    assert p >= max(internal_force(x / 10) for x in range(1000))                     # the peak of the path
    assert f"{p / 1e3:.1f}" == "38.1" and "38.1 kN" in page_text()

def test_updated_and_frozen_tangents_reach_the_same_equilibrium_at_their_own_cost():
    reference = solve("updated", 1)[-1].iterates[-1]
    assert abs(internal_force(reference) - LOAD) < 1e-6 * LOAD
    for tangent in ("updated", "frozen"):
        for count in (1, 2, 4, 8):
            increments = solve(tangent, count)
            assert all(step.converged for step in increments)
            # the test bounds the residual, so the deflections agree to about |R| / K_T, not to rounding
            assert increments[-1].iterates[-1] == pytest.approx(reference, abs=2e-6 * LOAD / tangent_stiffness(reference))
    updated, frozen = solve("updated", 1), solve("frozen", 1)
    assert (updated[0].iterations, frozen[0].iterations) == (4, 23)
    assert (factorizations("updated", updated), factorizations("frozen", frozen)) == (4, 1)
    assert factorizations("frozen", solve("frozen", 4)) == 4
    shown = [f"{r / LOAD:.2g}" for r in updated[0].residuals]
    assert shown == ["1", "0.22", "0.026", "0.00062", "3.9e-07"]
    assert "1, 0.22, 0.026, 6.2 × 10⁻⁴, 3.9 × 10⁻⁷" in page_text()

def test_more_increments_need_fewer_iterations_each_but_more_in_all_here():
    totals = {count: sum(step.iterations for step in solve("updated", count)) for count in (1, 2, 4, 8)}
    assert totals[1] < totals[2] < totals[4] < totals[8]
    assert max(step.iterations for step in solve("updated", 8)) <= min(step.iterations for step in solve("updated", 1))

def test_the_frozen_factor_is_the_observed_rate():
    lab, _settings, s = state("roots.truss", tangent="frozen")
    first = s.increments[0]
    factor = 1 - tangent_stiffness(first.iterates[-1]) / first.stiffness[0]
    ratios = [b / a for a, b in zip(first.residuals[-4:-1], first.residuals[-3:], strict=True)]
    assert all(r == pytest.approx(factor, rel=0.02) for r in ratios)
    assert f"{factor:.3g}" in lab.note(s)

def test_the_truss_lab_draws_its_two_panels():
    lab = lab_for("roots.truss")
    for tangent in ("updated", "frozen"):
        for count in (1, 8):
            s = lab.state(lab.settings() | {"tangent": tangent, "increments": count})
            fig = figure()
            lab.draw(fig, s, None)
            assert len(fig.axes) == 2 and lab.note(s) and len(lab.metrics(s)) == 4

# ------------------------------------------------------------------------------ Portuguese
def test_the_labs_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, _settings, s = state("roots.overview", compare=True, x0=2.0)
    assert lab.note(s).startswith("Newton satisfez o teste em 3 iterações, o ponto fixo em 10")
    assert [a.key for a in lab.actions] == ["why"] and lab.controls[0].label == "Código de"
    assert lab.naming("why", s) == "Entender Newton  →"
    assert lab.naming("why", state("roots.overview", method="fixed")[2]) == "Entender o ponto fixo  →"
    assert "10 iterações" in lab.metrics(s)[0].detail and "3 iterações" in lab.metrics(s)[1].detail
    assert lab.lead(s) == "Mesma equação, mesmo início, mesmo critério de parada: os dois caminhos."
    lab, _settings, s = state("roots.newton", equation="cos", x0_cos=0.0)
    assert "horizontal" in lab.note(s) and "não está definido" in lab.note(s)
    lab, _settings, s = state("roots.truss", tangent="frozen")
    assert lab.note(s).startswith("Tangente congelada: uma iteração de ponto fixo")

def test_newton_lab_runs_the_same_core_as_the_overview():
    lab = lab_for("roots.overview")
    assert newton_run(EQUATIONS["cubic"], 2.0).iterates == lab.state(lab.settings() | {"x0": 2.0}).newton.iterates
