# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_labs_ode.py
# ==============================================================================
"""The laboratories of the redesigned Ordinary differential equations chapter (the app's chapter 6), without Qt: the
validation list of the chapter's design, and the numbers its pages quote."""
import itertools
import math

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, ode
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers import ode as evolution
from numerical_fundamentals.explorers import ode_fea, ode_pages
from numerical_fundamentals.explorers.ode import RATES, RESULT, STEPS, T_END, Y_WINDOW, classify, decay, exact, run, step_size

def figure(width: float = 11, height: float = 4.2) -> Figure:
    result = Figure(figsize=(width, height))
    FigureCanvasAgg(result)
    return result

class Pointer:
    """A matplotlib mouse event reduced to what the labs read."""
    def __init__(self, ax, x: float, y: float):
        self.inaxes, self.xdata, self.ydata = ax, x, y
        self.x, self.y = ax.transData.transform((x, y))

def overview(**changes):
    lab = lab_for("ode.overview")
    settings = lab.settings()
    for key, value in changes.items():
        settings = lab.adjust(settings | {key: value}, key, settings[key])
    return lab, settings, lab.state(settings)

# ------------------------------------------------------------------------------ the guide's reference case
def test_the_reference_case_of_the_guide():
    """lambda = 1, h = 0.5, T = 4: the reference values of the chapter's design, used as a check and never written in the interface."""
    euler, rk4 = run("euler", 1.0, 8), run("rk4", 1.0, 8)
    assert exact(1.0, T_END) == pytest.approx(0.01831563888873418, rel=1e-15)
    assert euler.values[-1] == 0.00390625
    assert rk4.values[-1] == pytest.approx(0.01837374028454905, rel=1e-13)
    assert euler.error == pytest.approx(0.1178794411714423, rel=1e-14)
    assert rk4.error == pytest.approx(0.000291403012585345, rel=1e-11)
    assert (euler.evaluations, rk4.evaluations) == (8, 32)

def test_the_overview_opens_on_both_methods_with_the_step_and_the_rate_of_the_guide():
    lab, settings, s = overview()
    assert s.both and [r.method for r in s.runs] == [r.method for r in s.active] == ["euler", "rk4"]
    assert (s.selected.rate, s.selected.N, s.selected.h) == (1.0, 8, 0.5)
    assert not s.inspect and not s.fit and s.window == Y_WINDOW
    assert [c.key for c in lab.controls if lab.shown(c, settings)] == ["N", "rate"]       # no selector: a click chooses the method
    assert [(a.key, a.toggle, a.quiet) for a in lab.actions] == [("why", False, False), ("inspect", True, False),
                                                                 ("accuracy", False, True), ("stability", False, True),
                                                                 ("fit", True, True)]
    assert (lab.link("why", s), lab.naming("why", s)) == ("stability", "Understand accuracy and stability  →")
    for focus, page, words in (("euler", "euler", "Understand Euler  →"), ("rk4", "runge_kutta", "Understand RK4  →")):
        one = lab.state(settings | {"focus": focus})
        assert (lab.link("why", one), lab.naming("why", one)) == (page, words)
    assert lab.tip.startswith("Click a curve, or its name in the legend")              # said by the figure, not by the caption
    both = lab.metrics(s)
    assert [m.title for m in both] == ["Euler: largest error at the instants", "RK4: largest error at the instants",
                                       "Euler: observed behaviour", "RK4: observed behaviour"]
    assert [m.value for m in both] == ["0.1179", "2.914 × 10<sup>−4</sup>", "Decays without alternating", "Decays without alternating"]
    assert [m.detail for m in both[:2]] == ["8 evaluations of F", "32 evaluations of F"] and both[0].color != both[1].color
    assert lab.note(s) == "The methods use the same step, but RK4 makes four evaluations per advance."
    s = lab.state(settings | {"focus": "euler"})
    step = next(c for c in lab.controls if c.key == "N")
    assert step.values == STEPS == (160, 80, 40, 32, 20, 16, 10, 8, 6, 5, 4)              # from the smallest step to the largest
    assert step.ends == ("Smaller steps", "Larger steps")
    assert step.show(8) == "h = 0.5  ·  N = 8" and step.show(6) == "h = 2/3 ≈ 0.667  ·  N = 6"
    assert (RATES[0], RATES[-1]) == (0.5, 4.0)
    error, evaluations, behaviour = lab.metrics(s)                                       # one method examined: its three
    assert (error.title, error.value) == ("Largest error at the instants", "0.1179") and "not a maximum over the whole" in error.tip
    assert (evaluations.value, evaluations.detail) == ("8", "1 per step × 8 steps") and "not counted" in evaluations.tip
    assert (behaviour.value, behaviour.detail) == ("Decays without alternating", "λh = 0.5,  R = 0.5")

def test_the_mesh_ends_at_four_and_the_step_is_never_the_rounded_text():
    for N in STEPS:
        r = run("euler", 1.0, N)
        assert r.times == tuple(4.0 * n / N for n in range(N + 1)) and r.times[-1] == T_END and r.h == 4.0 / N
    assert run("rk4", 4.0, 6).h == 4 / 6 != 0.667 and step_size(6) == "2/3 ≈ 0.667" and step_size(5) == "0.8"

def test_the_sliders_change_the_equation_and_every_number():
    lab, settings, s = overview()
    faster = lab.state(lab.adjust(settings | {"rate": 2.0}, "rate", 1.0))
    finer = lab.state(lab.adjust(settings | {"N": 16}, "N", 8))
    assert faster.selected.values != s.selected.values and faster.selected.error != s.selected.error
    assert faster.selected.values[1] == 0.0 and faster.selected.behaviour == "zero"               # lambda h = 1
    assert finer.selected.error < s.selected.error and finer.selected.evaluations == 16
    rk4 = lab.state(lab.adjust(settings | {"focus": "rk4", "rate": 2.0}, "rate", 1.0))
    assert (rk4.selected.method, rk4.selected.rate, rk4.selected.N, rk4.window) == ("rk4", 2.0, 8, s.window)   # the experiment is kept

# ------------------------------------------------------------------------------ the integrator, its stages and its count
@pytest.mark.parametrize("method", ["euler", "heun", "rk4"])
def test_the_stages_shown_are_the_ones_the_integrator_evaluated(method):
    """The trajectory is generated once by the general integrator, with a rule that counts its own calls; the lab's
    stages, values and count are those, never a second computation."""
    rate, N, calls = 1.7, 10, []
    rule = decay(rate)

    def F(t, y):
        calls.append(t)
        return rule(t, y)
    solution, stages = ode.march(evolution.STEPPERS[method], F, 0.0, T_END, [1.0], N)
    r = run(method, rate, N)
    assert r.values == tuple(float(y[0]) for _, y in solution)
    assert r.stages == tuple(tuple((float(t), float(Y[0]), float(k[0])) for t, Y, k in step) for step in stages)
    assert r.evaluations == len(calls) == N * {"euler": 1, "heun": 2, "rk4": 4}[method]
    for n, step in enumerate(r.stages):
        assert step[0][:2] == (r.times[n], r.values[n])                    # the step starts from the numerical state
        assert all(k == -rate * Y for _t, Y, k in step)                    # every k is a slope: F at its own state

def test_the_state_of_k4_is_not_the_result_and_k2_k3_share_only_the_instant():
    r = run("rk4", 1.0, 8)
    for n, ((_t1, _y1, k1), (t2, y2, k2), (t3, y3, k3), (t4, y4, k4)) in enumerate(r.stages):
        assert t2 == t3 and y2 != y3 and t4 == pytest.approx(r.times[n + 1], abs=1e-15)
        assert y4 != r.values[n + 1]
        assert r.values[n + 1] == r.values[n] + r.h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)

@pytest.mark.parametrize("method", ["euler", "heun", "rk4", "implicit"])
def test_the_amplification_factor_classifies_and_checks_but_never_replaces_the_integrator(method):
    for rate, N in itertools.product((0.5, 1.0, 2.7, 2.8, 4.0), (4, 6, 8, 40)):
        r = run(method, rate, N)
        assert r.factor == pytest.approx(evolution.FACTORS[method](-rate * 4.0 / N), rel=1e-15)
        for n in range(N):
            assert r.values[n + 1] == pytest.approx(r.factor * r.values[n], rel=1e-12, abs=1e-300)
    assert run("implicit", 4.0, 4).behaviour == "decay"

# ------------------------------------------------------------------------------ stability in the laboratory
def test_the_behaviours_of_the_test_problem():
    assert [classify(R) for R in (0.5, 0.0, -0.5, -1.0, 1.0, -1.7, 5.0)] == ["decay", "zero", "alternating", "boundary", "boundary",
                                                                           "growth", "growth"]
    cases = {(4.0, 6): ("growth", "decay"), (4.0, 8): ("boundary", "decay"), (4.0, 4): ("growth", "growth"),
             (3.0, 8): ("alternating", "decay"), (1.5, 6): ("zero", "decay"), (2.7, 4): ("growth", "decay"), (2.8, 4): ("growth", "growth")}
    for (rate, N), expected in cases.items():
        assert (run("euler", rate, N).behaviour, run("rk4", rate, N).behaviour) == expected, (rate, N)

def test_lambda_four_with_the_three_steps_of_the_guide():
    lab, settings, _s = overview()
    both = lab.state(lab.act("stability", None, settings))                            # lambda = 4, h = 2/3, both on the plot
    assert [r.behaviour for r in both.runs] == ["growth", "decay"]
    assert lab.note(both) == ("Euler grows although the reference decays: the step went beyond its stability limit. RK4 stays "
                              "bounded, but it is still far from the reference. Stability does not guarantee accuracy.")
    unstable = lab.state(lab.act("stability", None, settings) | {"focus": "euler"})
    assert (unstable.selected.rate, unstable.selected.N) == (4.0, 6)
    assert unstable.selected.values[:3] == pytest.approx((1.0, -5 / 3, 25 / 9)) and unstable.selected.behaviour == "growth"
    assert lab.note(unstable).startswith("The reference decays, but the approximation grows")
    stable = lab.state(lab.act("stability", None, settings) | {"focus": "rk4"})
    assert stable.selected.behaviour == "decay" and stable.selected.error > 0.7      # bounded, and far from the reference
    assert lab.note(stable).startswith("The trajectory stays bounded, but it is still far from the reference")
    assert all(0 < b < a for a, b in zip(stable.selected.values, stable.selected.values[1:], strict=False))
    for method in ("euler", "rk4"):                                                   # h = 1: both grow
        assert run(method, 4.0, 4).behaviour == "growth"
    assert run("euler", 4.0, 4).values == (1.0, -3.0, 9.0, -27.0, 81.0) and run("rk4", 4.0, 4).values[-1] == pytest.approx(625.0)

def test_the_boundary_of_euler_keeps_the_size_and_loses_the_decay():
    lab, _settings, s = overview(rate=4.0, N=8, focus="euler")                        # lambda h = 2
    assert s.selected.values == (1.0, -1.0) * 4 + (1.0,) and s.selected.behaviour == "boundary"
    assert lab.note(s) == "The result stays bounded, but it does not follow the decay."
    assert lab.metrics(s)[2].value == "Does not reproduce the decay" and lab.metrics(s)[2].kind == "warning"
    assert lab.note(lab.state(lab.settings() | {"rate": 4.0, "N": 8})).startswith("Euler stays bounded, but it does not follow the decay.")
    alternating = overview(rate=3.0, N=8, focus="euler")[2]
    assert alternating.selected.behaviour == "alternating" and min(alternating.selected.values) < 0
    assert overview(rate=3.0, N=8, focus="euler")[0].note(alternating) == ("The reference stays positive; the alternation was "
                                                                         "introduced by the method.")
    zero = overview(N=4, focus="euler")
    assert zero[2].selected.values[1:] == (0.0,) * 4 and "annihilates the solution after one step" in zero[0].note(zero[2])

def test_no_behaviour_is_a_seal_of_reliability():
    """A decay that is still far from the reference says so; the words of the strip never promise accuracy."""
    lab = lab_for("ode.overview")
    for rate, N, focus in itertools.product(RATES[::5], STEPS, ("euler", "rk4", "")):
        s = lab.state(lab.settings() | {"rate": rate, "N": N, "focus": focus})
        words = " ".join(m.value + m.detail for m in lab.metrics(s)).lower()
        assert "reliable" not in words and "accurate" not in words
        if any(r.behaviour == "decay" and r.error >= evolution.FAR for r in s.active):
            assert "Stability does not guarantee accuracy" in lab.note(s)

# ------------------------------------------------------------------------------ the figure
def test_negative_values_and_growth_are_drawn_as_computed_and_marked_when_outside():
    lab, settings, s = overview(rate=4.0, N=6)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    line = next(line for line in ax.get_lines() if len(line.get_xdata()) == 7)
    assert tuple(line.get_ydata()) == s.selected.values and min(line.get_ydata()) < -10      # nothing clipped or limited
    assert line.get_marker() == "o" and line.get_linestyle() == "-"                          # markers joined by straight segments
    outside = [(t, y) for t, y in zip(s.selected.times, s.selected.values, strict=True) if not Y_WINDOW[0] <= y <= Y_WINDOW[1]]
    assert dict(s.marks)["euler"] == tuple(outside) and len(outside) == 6
    assert lab.alert(s) == "Part of the trajectory is outside the window." and ax.get_ylim() == Y_WINDOW
    assert ax.get_yscale() == "linear"
    fitted = lab.state(lab.act("fit", s, settings))
    assert fitted.fit and not fitted.clipped and lab.alert(fitted) == "" and lab.notice(fitted) == "Scale fitted to the trajectory"
    assert fitted.window[0] < min(fitted.selected.values) and fitted.window[1] > max(fitted.selected.values)
    back = lab.state(lab.act("fit", fitted, lab.act("fit", s, settings)))
    assert back.window == Y_WINDOW                                                           # back to the region of the reference

def test_the_reference_stands_out_under_the_method():
    lab, _settings, s = overview()
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    reference = next(line for line in ax.get_lines() if len(line.get_xdata()) == evolution.SAMPLES)
    method = next(line for line in ax.get_lines() if len(line.get_xdata()) == 9)
    assert reference.get_linewidth() > method.get_linewidth() and reference.get_zorder() < method.get_zorder()
    assert list(reference.get_ydata()) == [exact(1.0, t) for t in reference.get_xdata()]
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert labels == ["reference: y(t) = exp(−λt)", "Euler: computed values", "RK4: computed values"]
    assert "The segments connect the computed values." in lab.caption(s)

def test_values_that_stop_being_finite_end_the_trajectory_and_are_reported():
    lab = lab_for("ode.overview")
    s = lab.state(lab.settings() | {"rate": 1e200})
    r = s.selected
    assert not r.complete and r.finite == 2 and r.error == math.inf and r.behaviour == "overflow"
    fig = figure()
    lab.draw(fig, s, None)
    assert max(len(line.get_xdata()) for line in fig.axes[0].get_lines() if line.get_marker() == "o") == 2      # nothing joined after it
    assert lab.alert(s) == "Euler: the values stop being finite at n = 2." and lab.metrics(s)[0].value == "∞"
    assert lab.note(s).startswith("Euler: the values stopped being finite.")
    assert lab.note(lab.state(lab.settings() | {"rate": 1e200, "focus": "euler"})).startswith("The values stopped being finite")
    lab.draw(fig, lab.state(lab.settings() | {"rate": 1e200, "inspect": True, "watch": 3}), None)

def test_every_overview_choice_computes_and_draws():
    lab = lab_for("ode.overview")
    fig = figure()
    base = lab.settings()
    for focus, N, rate, view, fit in itertools.product(("", "euler", "rk4"), (160, 8, 6, 4), (0.5, 1.5, 4.0), ("", "inspect"),
                                                       (False, True)):
        settings = lab.adjust(base | {"focus": focus, "N": N, "rate": rate, "fit": fit}, "N", 8)
        if view:
            settings = lab.act(view, lab.state(settings), settings)
        for stage in ((1, 3, RESULT) if view == "inspect" else (RESULT,)):
            s = lab.state(settings | {"stage": stage})
            lab.draw(fig, s, None)
            for hovered in (("point", "euler", 1), ("point", "rk4", 1), ("legend", "rk4"), ("curve", "euler")):
                lab.draw(fig, s, hovered)
            fig.canvas.draw()
            assert lab.note(s) and lab.caption(s) and lab.metrics(s)

# ------------------------------------------------------------------------------ both methods, and one step from the inside
def test_both_methods_share_the_step_and_are_not_called_equal_in_cost():
    lab, settings, s = overview(rate=2.0, N=10)
    assert [(r.method, r.rate, r.N) for r in s.runs] == [("euler", 2.0, 10), ("rk4", 2.0, 10)]
    euler, rk4 = lab.metrics(s)[:2]
    assert (euler.detail, rk4.detail) == ("10 evaluations of F", "40 evaluations of F") and euler.color != rk4.color
    fig = figure()
    lab.draw(fig, s, None)
    shapes = {line.get_marker() for line in fig.axes[0].get_lines() if len(line.get_xdata()) == 11}
    assert shapes == {"o", "s"}                                                       # told apart by shape, not only by colour
    assert all(line.get_alpha() in (None, 1.0) for line in fig.axes[0].get_lines() if len(line.get_xdata()) == 11)

def test_a_click_on_a_curve_or_a_legend_name_examines_that_method_and_fades_the_other():
    lab, settings, s = overview()
    fig = figure()
    lab.draw(fig, s, None)
    main = fig.axes[0]
    rk4 = s.runs[1]
    on_rk4 = Pointer(main, rk4.times[3] + 0.1, rk4.values[3] + (rk4.values[4] - rk4.values[3]) * 0.2)     # on a segment, not a marker
    assert lab.hit(fig, s, on_rk4) == ("curve", "rk4") and lab.clickable(("curve", "rk4"))
    handle = lab.grab(fig, s, on_rk4)
    assert handle == ("focus", "rk4")
    chosen = lab.drag(fig, s, handle, on_rk4, settings)
    assert chosen["focus"] == "rk4"
    assert lab.drag(fig, s, handle, on_rk4, chosen) is None                              # held down: nothing more happens
    s = lab.state(chosen)
    assert not s.both and s.focus == "rk4" and [r.method for r in s.active] == ["rk4"] and s.selected.method == "rk4"
    assert [m.title for m in lab.metrics(s)] == ["Largest error at the instants", "Evaluations of F", "Observed behaviour"]
    lab.draw(fig, s, None)
    main = fig.axes[0]
    alphas = {len(line.get_xdata()) == 9 and line.get_marker(): line.get_alpha() for line in main.get_lines()
              if len(line.get_xdata()) == 9}
    assert alphas == {"o": evolution.FADED, "s": 1.0}                                  # Euler faded, RK4 whole
    legend = main.get_legend()
    assert [text.get_alpha() for text in legend.get_texts()][1:] == [pytest.approx(evolution.FADED + 0.2), None]
    # the name in the legend does the same; again on the one examined: back to both
    area = legend.get_window_extent(fig.canvas.get_renderer())
    centre = Pointer(main, 0.0, 0.0)
    centre.x, centre.y = (area.x0 + area.x1) / 2, area.y1 - area.height * 1.5 / 3             # the second row: Euler's
    assert lab.hit(fig, s, centre) == ("legend", "euler")
    assert lab.grab(fig, s, centre) == ("focus", "euler")
    centre.y = area.y1 - area.height * 2.5 / 3                                                # the third: RK4's, the one examined
    assert lab.grab(fig, s, centre) == ("focus", "")
    centre.y = area.y1 - area.height * 0.5 / 3                                                # the reference is not a method
    assert lab.hit(fig, s, centre) is None
    assert lab.grab(fig, s, Pointer(main, 3.4, 0.4)) == ("focus", "")                  # the empty plot: back to both
    assert lab.state(settings | {"focus": ""}).both and lab.state(settings | {"focus": ""}).selected.method == "euler"
    far = lab.state(settings | {"focus": "euler", "rate": 4.0, "N": 6})                 # what leaves the window concerns the examined
    assert [m for m, marks in far.marks] == ["euler"] and lab.alert(far) == "Part of the trajectory is outside the window."
    assert lab.alert(lab.state(settings | {"focus": "rk4", "rate": 4.0, "N": 6})) == ""

def test_examining_a_step_belongs_to_one_method_euler_when_none_was_chosen():
    lab, settings, s = overview()
    opened = lab.act("inspect", s, settings)
    assert opened["inspect"] and opened["focus"] == "euler"
    kept = lab.act("inspect", lab.state(opened), lab.adjust(opened | {"focus": "rk4"}, "focus", "euler"))
    assert not kept["inspect"] and kept["focus"] == "rk4"                               # closing keeps the method examined
    reopened = lab.state(lab.act("inspect", lab.state(kept), kept))
    assert reopened.inspect and reopened.focus == "rk4" and reopened.selected.method == "rk4"
    assert lab.state(settings | {"inspect": True}).focus == "euler"                     # never an inspector without a method

def test_the_inspector_starts_closed_and_uses_the_numerical_state():
    lab, settings, s = overview()
    opened = lab.act("inspect", s, settings)
    watch = next(c for c in lab.controls if c.key == "watch")
    stage = next(c for c in lab.controls if c.key == "stage")
    assert lab.shown(watch, opened) and not lab.shown(stage, opened) and lab.limit("watch", opened) == 7
    moved = lab.adjust(opened | {"watch": 3}, "watch", 0)
    e = lab.state(moved)
    state, slope, result = lab.metrics(e)
    assert e.watch == 3 and state.value == "y<sub>n</sub> = 0.125" and state.detail == "t<sub>n</sub> = 1.5"
    assert slope.value == "k<sub>1</sub> = −0.125" and result.value == "y<sub>n+1</sub> = 0.0625"
    assert e.selected.values[3] != exact(1.0, 1.5)                                    # not the exact solution
    assert lab.note(e) == "Euler keeps the initial slope during this advance."
    rk4 = lab.adjust(moved | {"focus": "rk4"}, "focus", "euler")
    assert lab.shown(stage, rk4) and stage.values == (1, 2, 3, 4, RESULT) and rk4["stage"] == RESULT
    r = lab.state(rk4)
    whole = lab.metrics(r)
    assert whole[2].value == f"y<sub>n+1</sub> = {evolution.value(r.selected.values[4])}"
    assert whole[3].title == "State of k₄" and whole[3].value == evolution.value(r.selected.stages[3][3][1]) != evolution.value(r.selected.values[4])
    third = lab.state(rk4 | {"stage": 3})
    t, Y, k = third.selected.stages[3][2]
    assert [m.value for m in lab.metrics(third)][1:] == [f"Y = {evolution.value(Y)}", f"k<sub>3</sub> = {evolution.value(k)}"]
    assert lab.metrics(third)[1].detail == f"t = {t:.4g}" and "same instant as k₂" in lab.note(third)
    notes = {lab.note(lab.state(rk4 | {"stage": j})) for j in (1, 2, 3, 4, RESULT)}
    assert len(notes) == 5

def test_the_observed_step_keeps_its_instant_when_the_mesh_changes():
    lab, settings, s = overview()
    settings = lab.adjust(lab.act("inspect", s, settings) | {"watch": 5}, "watch", 0)          # N = 8: t from 2.5 to 3
    assert settings["moment"] == 2.75
    for N, n in ((16, 11), (160, 110), (4, 2), (5, 3), (6, 4), (8, 5)):
        settings = lab.adjust(settings | {"N": N}, "N", settings["N"])
        r = lab.state(settings).selected
        assert settings["watch"] == n and r.times[n] <= 2.75 <= r.times[n + 1] and settings["moment"] == 2.75
    assert lab.press("right", lab.state(settings), settings)["watch"] == 6
    assert lab.press("left", lab.state(settings | {"watch": 0}), settings | {"watch": 0})["watch"] == 0
    assert lab.press("up", lab.state(settings), settings)["rate"] == 1.1
    closed = settings | {"inspect": False}
    assert lab.press("right", lab.state(closed), closed)["N"] == 6                               # then the arrows move the step

def test_a_click_on_the_trajectory_chooses_the_step_and_a_click_on_a_state_its_stage():
    lab, settings, s = overview(focus="rk4")
    fig = figure()
    lab.draw(fig, s, None)
    assert lab.grab(fig, s, Pointer(fig.axes[0], 1.7, 0.3)) == ("focus", "")                     # the inspector is closed: back to both
    settings = lab.act("inspect", s, settings)
    s = lab.state(settings)
    lab.draw(fig, s, None)
    main, detail = fig.axes
    handle = lab.grab(fig, s, Pointer(main, 1.7, 0.3))
    moved = lab.drag(fig, s, handle, Pointer(main, 1.7, 0.3), settings)
    assert handle == "interval" and moved["watch"] == 3 and moved["moment"] == 1.75             # t from 1.5 to 2
    s = lab.state(moved)
    lab.draw(fig, s, None)
    detail = fig.axes[1]
    t, Y, _k = s.selected.stages[3][1]
    assert lab.hit(fig, s, Pointer(detail, t, Y)) in (("stage", 2), ("stage", 3))                # two states at the same instant
    t, Y, _k = s.selected.stages[3][3]
    handle = lab.grab(fig, s, Pointer(detail, t, Y))
    assert handle == ("stage", 4) and lab.drag(fig, s, handle, Pointer(detail, t, Y), moved)["stage"] == 4
    assert lab.hit(fig, s, Pointer(fig.axes[0], s.selected.times[2], s.selected.values[2])) == ("point", "rk4", 2)
    euler = s.runs[0]                                                                          # the faded method is chosen by a click
    assert lab.grab(fig, s, Pointer(fig.axes[0], euler.times[2], euler.values[2])) == ("focus", "euler")
    assert lab.grab(fig, s, Pointer(fig.axes[0], 1.7, 0.3)) == "interval"                      # not on a curve: the step under it

def test_the_drawn_step_is_made_of_computed_objects():
    """Euler: the advance is the segment from (t_n, y_n) along k1. RK4: one stroke per stage, along its slope, at its state."""
    for method, strokes in (("euler", 1), ("rk4", 4)):
        r = run(method, 4.0, 6)
        fig = figure(5, 4)
        ax = fig.add_subplot()
        evolution.draw_step(ax, r, 1, RESULT)
        advance = next(line for line in ax.get_lines() if list(line.get_xdata()) == [r.times[1], r.times[2]])
        assert list(advance.get_ydata()) == [r.values[1], r.values[2]]
        short = [line for line in ax.get_lines() if len(line.get_xdata()) == 2 and line.get_solid_capstyle() == "round"]
        assert len(short) == strokes
        for line, (t, Y, k) in zip(short, r.stages[1], strict=True):
            (x0, x1), (y0, y1) = line.get_xdata(), line.get_ydata()
            assert (y1 - y0) / (x1 - x0) == pytest.approx(k, rel=1e-9) and (x0 + x1) / 2 == pytest.approx(t) and (y0 + y1) / 2 == pytest.approx(Y)
        through = next(line for line in ax.get_lines() if line.get_linestyle() == "--" and line.get_linewidth() == 1.4)
        assert through.get_ydata()[0] == pytest.approx(exact(4.0, through.get_xdata()[0], r.values[1], r.times[1]))

# ------------------------------------------------------------------------------ the fundamentals pages
@pytest.mark.parametrize("key, method, order", [("ode.refinement", "euler", 1), ("ode.order", "heun", 2), ("ode.order", "rk4", 4)])
def test_the_refinement_computes_three_runs_and_shows_the_order(key, method, order):
    lab = lab_for(key)
    for N in ode_pages.BASES:
        settings = lab.settings() | {"N": N} | ({"method": method} if key == "ode.order" else {})
        s = lab.state(settings)
        assert [r.N for r in s.runs] == [N, 2 * N, 4 * N] and s.errors == tuple(r.error for r in s.runs)       # h, h/2, h/4: real runs
        assert s.steps == (4 / N, 2 / N, 1 / N) and s.expected == order
        local = lab.state(settings | {"measure": "local"})
        assert local.expected == order + 1
        assert local.errors == tuple(abs(run(method, 1.0, 1, h).values[1] - math.exp(-h)) for h in local.steps)   # not divided by h
        if N >= 16:                                                             # the asymptotic range of this example
            assert s.order == pytest.approx(order, abs=0.08) and local.order == pytest.approx(order + 1, abs=0.04)
        for state in (s, local):
            lab.draw(figure(), state, 1)
            assert lab.note(state) and lab.caption(state) and len(lab.metrics(state)) == 4
    assert "not divided by h" in lab.caption(local)

def test_the_step_lab_shows_one_two_and_four_slopes():
    lab = lab_for("ode.slopes")
    assert lab.state(lab.settings()).method == "heun"
    counts = {}
    for method in ode_pages.STEP_METHODS:
        r = lab.state(lab.settings() | {"method": method})
        counts[method] = r.evaluations
        assert r.times == (0.0, 1.0) and r.errors[1] == abs(r.values[1] - math.exp(-1))
        fig = figure()
        lab.draw(fig, r, None)
        if method != "euler":
            t, Y, _k = r.stages[0][-1]
            assert lab.hit(fig, r, Pointer(fig.axes[0], t, Y)) == len(r.stages[0])
            lab.draw(fig, r, 2)
        assert lab.metrics(r)[0].value == str(r.evaluations) and lab.note(r)
    assert counts == {"euler": 1, "heun": 2, "rk4": 4}
    heun = lab.state(lab.settings())
    assert heun.stages[0] == ((0.0, 1.0, -1.0), (1.0, 0.0, -0.0)) and heun.values[1] == 0.5        # the mean of the two slopes

def test_the_stability_lab_reads_the_factors_and_marches_the_integrators():
    lab = lab_for("ode.stability")
    limit = ode_pages.rk4_limit()
    assert limit == pytest.approx(2.7853, abs=5e-5) and ode.runge_kutta4_amplification(-limit) == pytest.approx(1.0, abs=1e-13)
    for q in ode_pages.PRODUCTS:
        s = lab.state(lab.settings() | {"q": q, "implicit": True})
        euler, rk4, implicit = s.runs
        assert (euler.h, euler.rate, euler.N) == (1.0, q, 8)
        assert euler.factor == pytest.approx(1 - q) and implicit.factor == pytest.approx(1 / (1 + q)) and 0 < implicit.factor < 1
        assert implicit.values[-1] == pytest.approx((1 + q) ** -8, rel=1e-12)             # each step solved by Newton
        assert (classify(rk4.factor) == "growth") == (q > limit) and (classify(euler.factor) == "growth") == (q > 2.0 + 1e-9)
        assert all(abs(r.values[-1]) <= 1 for r in s.runs) == all(abs(r.factor) <= 1 + 1e-12 for r in s.runs)
        assert lab.note(s).startswith("Implicit Euler")
    notes = {q: lab.note(lab.state(lab.settings() | {"q": q})) for q in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)}
    assert notes[0.5].startswith("Both factors lie between 0 and 1") and notes[1.0].startswith("q = 1")
    assert "alternating sign" in notes[1.5] and notes[2.0].startswith("q = 2") and "stable, not accurate" in notes[2.5]
    assert "2.7853" in notes[3.0]
    grown = lab.state(lab.settings() | {"q": 3.0})
    assert lab.alert(grown) and lab.alert(lab.state(lab.settings())) == ""
    assert lab.press("right", grown, lab.settings())["q"] == 0.55
    for q, implicit in itertools.product((0.05, 1.0, 2.0, 3.2), (False, True)):
        state = lab.state(lab.settings() | {"q": q, "implicit": implicit})
        lab.draw(figure(), state, None)
        assert len(lab.metrics(state)) == (4 if implicit else 3)

# ------------------------------------------------------------------------------ the FEA page
def test_the_oscillator_is_integrated_as_a_system_by_the_general_cores():
    s = ode_fea.swing("rk4", 0.1)
    assert s.N == 188 and s.times[-1] == pytest.approx(18.8) and s.evaluations == 4 * 188 and (s.u[0], s.v[0]) == (1.0, 0.0)
    assert max(abs(u - math.cos(t)) for t, u in zip(s.times, s.u, strict=True)) < 2e-5
    solution, _stages = ode.runge_kutta4(ode_fea.oscillator(1.0), 0.0, 18.8, [1.0, 0.0], 188)
    assert s.u[-1] == pytest.approx(float(solution[-1][1][0]), rel=1e-12)

@pytest.mark.parametrize("product", ode_fea.PRODUCTS)
def test_the_amplitude_and_the_phase_are_those_of_the_amplification_factor(product):
    """The amplitude and the phase error are read from what one step does to the mode, R(i h omega); for Euler and RK4
    the computed states show the same numbers (the angle of each step on the branch nearest to h omega)."""
    for method in ("euler", "rk4"):
        s = ode_fea.swing(method, product)
        R = evolution.FACTORS[method](1j * product)
        assert s.growth == pytest.approx(abs(R), rel=1e-12) and s.amplitude == pytest.approx(abs(R) ** s.N, rel=1e-9)
        assert s.state_amplitude == pytest.approx(s.amplitude, rel=1e-9)                # the computed state agrees
        turn = math.atan2(R.imag, R.real)
        turn += 2 * math.pi * round((product - turn) / (2 * math.pi))                 # the branch nearest to h omega
        assert s.phase_error == pytest.approx(s.N * (turn - product), abs=1e-9)
        assert s.state_phase_error == pytest.approx(s.phase_error, abs=1e-9)
    euler = ode_fea.swing("euler", product)
    assert euler.growth == pytest.approx(math.sqrt(1 + product ** 2), rel=1e-13) and not euler.stable     # for any h > 0
    assert ode_fea.swing("rk4", product).stable == (product <= 2 * math.sqrt(2))

def test_the_oscillator_lab_draws_and_says_what_it_measures():
    lab = lab_for("ode.oscillator")
    settings = lab.settings()
    assert (settings["method"], settings["product"]) == ("euler", 0.1)
    for method, product, fit in itertools.product(ode_fea.METHODS, (0.05, 0.3, 1.0, 2.0, 2.1, 2.8, 2.9, 3.0), (False, True)):
        state = lab.state(settings | {"method": method, "product": product, "fit": fit})
        lab.draw(figure(), state, None)
        assert len(lab.metrics(state)) == 4 and lab.note(state) and "phase error" in lab.caption(state)
        assert bool(lab.alert(state)) == bool(state.marks) and (not fit or not state.marks)
    notes = {product: lab.note(lab.state(settings | {"method": "rk4", "product": product})) for product in (0.1, 1.0, 2.9)}
    assert notes[0.1].startswith("With this step RK4 keeps") and notes[1.0].startswith("Stable, but not faithful") and "2.828" in notes[2.9]
    assert lab.note(lab.state(settings)).startswith("Explicit Euler multiplies the amplitude by 1.0050")
    assert lab.press("right", lab.state(settings), settings)["product"] == 0.2

def test_the_central_difference_method_and_the_trapezoidal_rule_on_the_mode():
    """Both integrate u'' + omega^2 u = 0 itself. The central difference response is exactly cos(n Omega h) with
    cos(Omega h) = 1 - (h omega)^2 / 2, so its period is shorter; the trapezoidal one is exactly cos(n theta) with
    theta = 2 arctan(h omega / 2), so its period is longer. The first is stable up to h omega = 2 (the book's 2 /
    omega_max), the second for every h omega, and neither changes the amplitude where it is stable."""
    for product in (0.1, 0.5, 1.0, 1.9, 2.0):
        s = ode_fea.swing("central", product)
        omega_h = math.acos(1 - product ** 2 / 2)
        assert all(u == pytest.approx(math.cos(n * omega_h), abs=1e-9) for n, u in enumerate(s.u))
        assert s.stable and s.amplitude == pytest.approx(1.0, abs=1e-9) and s.phase_error == pytest.approx(s.N * (omega_h - product))
        assert s.phase_error > 0                                                     # ahead: a shorter period
    for product in (0.1, 1.0, 2.0, 3.0):
        s = ode_fea.swing("trapezoidal", product)
        theta = 2 * math.atan(product / 2)
        assert all(u == pytest.approx(math.cos(n * theta), abs=1e-9) for n, u in enumerate(s.u))
        assert s.stable and s.amplitude == pytest.approx(1.0, abs=1e-9) and s.phase_error < 0       # late: a longer period
        assert s.state_amplitude == pytest.approx(1.0, abs=1e-9)                     # the invariant of the rule
    assert ode_fea.swing("central", 2.0).stable and not ode_fea.swing("central", 2.1).stable
    unstable = ode_fea.swing("central", 2.1)
    assert unstable.growth == pytest.approx(1.877, abs=5e-4) and max(abs(u) for u in unstable.u) > 50
    lab = lab_for("ode.oscillator")
    settings = lab.settings()
    assert lab.note(lab.state(settings | {"method": "central", "product": 2.1})).startswith("hω went beyond 2")
    assert lab.note(lab.state(settings | {"method": "central", "product": 0.1})).startswith("Explicit and conditionally stable. With")
    assert lab.note(lab.state(settings | {"method": "central", "product": 1.0})).startswith("Explicit and conditionally stable: it keeps")
    assert lab.note(lab.state(settings | {"method": "trapezoidal", "product": 1.0})).startswith("Implicit and stable for every hω: the")
    assert [m.title for m in lab.metrics(lab.state(settings | {"method": "central"}))][3] == "Work per step"
    assert [m.title for m in lab.metrics(lab.state(settings | {"method": "rk4"}))][3] == "Evaluations of F"

# ------------------------------------------------------------------------------ the numbers the pages quote
def test_the_numbers_quoted_by_the_pages_are_the_computed_ones():
    euler = ode_pages.refine("euler", "global", 8)
    assert [f"{ratio:.2f}" for ratio in euler.ratios] == ["2.29", "2.12"]
    rk4 = ode_pages.refine("rk4", "global", 8)
    assert [f"{ratio:.1f}" for ratio in rk4.ratios] == ["19.7", "17.8"]
    assert f"{ode_pages.rk4_limit():.4f}" == "2.7853" and f"{ode_pages.rk4_limit():.2f}" == "2.79"
    stable = run("rk4", 4.0, 6)                                                       # q = 8/3
    assert (f"{stable.factor:.3f}", f"{math.exp(-8 / 3):.3f}") == ("0.835", "0.069") and run("euler", 4.0, 6).behaviour == "growth"
    assert f"{ode_fea.swing('euler', 0.1).amplitude:.2f}" == "2.55"
    one = ode_fea.swing("rk4", 1.0)
    assert (f"{one.amplitude:.2f}", f"{one.phase_error:.2f}") == ("0.90", "-0.10") and f"{2 * math.pi / 1.0:.1f}" == "6.3"
    assert f"{ode_fea.swing('rk4', 2.0).amplitude:.2f}" == "0.07" and f"{2 * math.sqrt(2):.2f}" == "2.83"
    assert ode_fea.swing("rk4", 2.8).stable and not ode_fea.swing("rk4", 2.9).stable
    central, trapezoidal = ode_fea.swing("central", 1.0), ode_fea.swing("trapezoidal", 1.0)
    assert (f"{central.phase_error:.2f}", f"{trapezoidal.phase_error:.2f}") == ("0.85", "-1.31")
    assert f"{ode_fea.swing('central', 2.1).growth:.2f}" == "1.88" and f"{ode_fea.swing('central', 0.1).phase_error:.3f}" == "0.008"

def test_the_implicit_euler_formula_of_the_page():
    """y_(n+1) = y_n / (1 + lambda h) on the test problem, for any h, from the general implicit step."""
    for rate, h in ((1.0, 0.5), (4.0, 1.0), (4.0, 50.0)):
        y_next, _stage = ode.implicit_euler_step(decay(rate), lambda t, y, rate=rate: -rate, 0.0, np.array([1.0]), h)
        assert float(y_next[0]) == pytest.approx(1 / (1 + rate * h), rel=1e-13)

# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = overview()
    assert next(c for c in lab.controls if c.key == "N").ends == ("Passos menores", "Passos maiores")
    assert [m.title for m in lab.metrics(s)] == ["Euler: erro máximo nos instantes", "RK4: erro máximo nos instantes",
                                                 "Euler: comportamento observado", "RK4: comportamento observado"]
    assert [a.label for a in lab.actions[1:]] == ["Examinar um passo", "Explorar precisão", "Explorar estabilidade", "Ajustar à trajetória"]
    assert lab.naming("why", s) == "Entender precisão e estabilidade  →"
    assert lab.note(s) == "Os métodos usam o mesmo passo, mas RK4 faz quatro avaliações por avanço."
    unstable = lab.state(lab.act("stability", s, settings))
    assert lab.note(unstable) == ("Euler cresce embora a referência decaia: o passo ultrapassou o seu limite de estabilidade. RK4 "
                                  "permanece limitado, mas ainda está longe da referência. Estabilidade não garante precisão.")
    alone = lab.state(lab.act("stability", s, settings) | {"focus": "euler"})
    assert lab.note(alone) == ("A referência decai, mas a aproximação cresce: o passo ultrapassou o limite de estabilidade deste "
                               "método.")
    assert lab.note(lab.state(lab.act("inspect", s, settings))) == "Euler mantém a inclinação inicial durante este avanço."
    assert lab.metrics(s)[2].value == "Decai sem alternância" and lab.metrics(s)[0].value == "0.1179"       # the decimal point stays
    assert lab.tip.startswith("Clique em uma curva") and "e<sub>max</sub>" in lab.caption(s)
