# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_labs_roots.py
# ==============================================================================
"""The Roots of equations chapter (the app's chapter 2), without Qt: its laboratory runs the readable cores, compares
the fixed point and Newton with the same test and reads every ending from what happened (never forced). The generic
checks of every lab are in tests/numerical/test_labs.py."""

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, roots
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.roots import (EQUATIONS, ROOT, TOLERANCE, X_WINDOW, cubic, cubic_slope, newton_run, phi_cbrt,
                                                    stop_text)
from numerical_fundamentals.explorers.base import sci

def figure(width: float = 12, height: float = 4.5) -> Figure:
    result = Figure(figsize=(width, height))
    FigureCanvasAgg(result)
    return result

def state(key: str, **changes):
    lab = lab_for(key)
    settings = lab.settings() | changes
    return lab, settings, lab.state(settings)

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
    assert s.x0 == 3.0
    assert [c.key for c in lab.controls] == ["method"]
    assert [a.key for a in lab.actions] == ["why"] and lab.restore
    assert lab.advance(s, settings) is None and lab.limit("pos", settings) is None
    assert s.fixed.iterates == tuple(roots.fixed_point_iteration(phi_cbrt, cubic, 3.0, TOLERANCE))
    assert s.newton.iterates == tuple(roots.newton_iteration(cubic, cubic_slope, 3.0, TOLERANCE))
    assert (s.newton.last, s.fixed.last) == (5, 11)
    assert lab.link("why", s) == "newton"
    other = lab.state(settings | {"method": "fixed", "compare": False, "pos": 1})
    assert other.fixed == s.fixed and other.newton == s.newton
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
        assert t.fixed.iterates[0] == t.newton.iterates[0] == t.x0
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

# ------------------------------------------------------------------------------ Newton for systems
def test_newton_for_systems_reaches_the_crossing_of_the_two_curves():
    def F(v):
        return np.array([v[0] ** 2 + v[1] ** 2 - 2, v[0] ** 2 - v[1] ** 2 - 1])

    def J(v):
        return np.array([[2 * v[0], 2 * v[1]], [2 * v[0], -2 * v[1]]])
    iterates = roots.newton_system(F, J, [1.0, 1.0], 1e-12)
    assert [f"({x:.5g}, {y:.5g})" for x, y in iterates[1:4]] == ["(1.25, 0.75)", "(1.225, 0.70833)", "(1.2247, 0.70711)"]
    assert f"{iterates[3][0]:.5f}" == "1.22474"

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

def test_newton_lab_runs_the_same_core_as_the_overview():
    lab = lab_for("roots.overview")
    assert newton_run(EQUATIONS["cubic"], 2.0).iterates == lab.state(lab.settings() | {"x0": 2.0}).newton.iterates
