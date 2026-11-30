# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_labs_ode.py
# ==============================================================================
"""The laboratory of the Ordinary differential equations chapter (the app's chapter 6), without Qt: the validation
list of the chapter's design."""
import itertools
import math

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, ode
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers import ode as evolution
from numerical_fundamentals.explorers.ode import RATES, STEPS, T_END, Y_WINDOW, classify, decay, exact, run, step_size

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

def test_overview_cannot_open_a_step_inspector_even_with_old_saved_settings():
    lab, settings, s = overview()
    assert not any(action.key == "inspect" for action in lab.actions)
    assert not any(control.key in ("watch", "stage") for control in lab.controls)
    old = settings | {"inspect": True, "watch": 3, "stage": 2}
    state = lab.state(old)
    fig = figure()
    lab.draw(fig, state, None)
    assert len(fig.axes) == 1
    assert lab.metrics(state) == lab.metrics(s)
    moved = lab.press("right", state, old)
    assert moved["N"] == 6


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
    assert not s.fit and s.window == Y_WINDOW
    assert [c.key for c in lab.controls if lab.shown(c, settings)] == ["N", "rate"]       # no selector: a click chooses the method
    assert [(a.key, a.toggle, a.quiet) for a in lab.actions] == [("why", False, False),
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
@pytest.mark.parametrize("method", ["euler", "rk4"])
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
    assert r.evaluations == len(calls) == N * {"euler": 1, "rk4": 4}[method]
    for n, step in enumerate(r.stages):
        assert step[0][:2] == (r.times[n], r.values[n])                    # the step starts from the numerical state
        assert all(k == -rate * Y for _t, Y, k in step)                    # every k is a slope: F at its own state

def test_the_state_of_k4_is_not_the_result_and_k2_k3_share_only_the_instant():
    r = run("rk4", 1.0, 8)
    for n, ((_t1, _y1, k1), (t2, y2, k2), (t3, y3, k3), (t4, y4, k4)) in enumerate(r.stages):
        assert t2 == t3 and y2 != y3 and t4 == pytest.approx(r.times[n + 1], abs=1e-15)
        assert y4 != r.values[n + 1]
        assert r.values[n + 1] == r.values[n] + r.h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)

@pytest.mark.parametrize("method", ["euler", "rk4"])
def test_the_amplification_factor_classifies_and_checks_but_never_replaces_the_integrator(method):
    for rate, N in itertools.product((0.5, 1.0, 2.7, 2.8, 4.0), (4, 6, 8, 40)):
        r = run(method, rate, N)
        assert r.factor == pytest.approx(evolution.FACTORS[method](-rate * 4.0 / N), rel=1e-15)
        for n in range(N):
            assert r.values[n + 1] == pytest.approx(r.factor * r.values[n], rel=1e-12, abs=1e-300)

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

def test_every_overview_choice_computes_and_draws():
    lab = lab_for("ode.overview")
    fig = figure()
    base = lab.settings()
    for focus, N, rate, fit in itertools.product(("", "euler", "rk4"), (160, 8, 6, 4), (0.5, 1.5, 4.0), (False, True)):
        settings = lab.adjust(base | {"focus": focus, "N": N, "rate": rate, "fit": fit}, "N", 8)
        s = lab.state(settings)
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

def test_arrows_move_the_step_size_and_rate_with_either_method_selected():
    for focus in ("", "euler", "rk4"):
        lab, settings, s = overview(focus=focus)
        right = lab.press("right", s, settings)
        assert right["N"] == 6 and right["focus"] == focus
        assert lab.press("left", lab.state(right), right)["N"] == 8
        assert lab.press("up", s, settings)["rate"] == 1.1
        assert lab.press("down", s, settings)["rate"] == 0.9
        assert lab.press("right", lab.state(settings | {"N": 4}), settings | {"N": 4})["N"] == 4
        assert lab.press("left", lab.state(settings | {"N": 160}), settings | {"N": 160})["N"] == 160


# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = overview()
    assert next(c for c in lab.controls if c.key == "N").ends == ("Passos menores", "Passos maiores")
    assert [m.title for m in lab.metrics(s)] == ["Euler: erro máximo nos instantes", "RK4: erro máximo nos instantes",
                                                 "Euler: comportamento observado", "RK4: comportamento observado"]
    assert [a.label for a in lab.actions[1:]] == ["Explorar precisão", "Explorar estabilidade", "Ajustar à trajetória"]
    assert lab.naming("why", s) == "Entender precisão e estabilidade  →"
    assert lab.note(s) == "Os métodos usam o mesmo passo, mas RK4 faz quatro avaliações por avanço."
    unstable = lab.state(lab.act("stability", s, settings))
    assert lab.note(unstable) == ("Euler cresce embora a referência decaia: o passo ultrapassou o seu limite de estabilidade. RK4 "
                                  "permanece limitado, mas ainda está longe da referência. Estabilidade não garante precisão.")
    alone = lab.state(lab.act("stability", s, settings) | {"focus": "euler"})
    assert lab.note(alone) == ("A referência decai, mas a aproximação cresce: o passo ultrapassou o limite de estabilidade deste "
                               "método.")
    assert lab.metrics(s)[2].value == "Decai sem alternância" and lab.metrics(s)[0].value == "0.1179"       # the decimal point stays
    assert lab.tip.startswith("Clique em uma curva") and "e<sub>max</sub>" in lab.caption(s)
