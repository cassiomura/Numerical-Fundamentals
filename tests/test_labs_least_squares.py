# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: test_labs_least_squares.py
# ==============================================================================
"""The laboratories of the redesigned Least squares chapter (the app's chapter 3), without Qt: the validation list of
the chapter's design (the discrete and the continuous best line, the change of basis that keeps the curve and the error, the
orthogonal extreme, x^2 in the orthogonal basis, the error of the closing experiment, the coefficients kept when a
function is added, the weighted sum against the integral), the state each mode keeps, and the numbers the pages quote."""
import math

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, least_squares
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.least_squares import (POINTS, Y_WINDOW, combine, one, orthogonal_expansion, phi1,
                                                            phi2, to_basis, to_line)
from numerical_fundamentals.explorers.least_squares_fea import exact_stress, recover
from numerical_fundamentals.explorers.least_squares_pages import area_between, midpoints

LINES = ((0.0, 1.0), (-0.17, 1.0), (0.25, 0.4), (-0.6, 2.0), (0.31, 0.0))
POSITIONS = (0.0, 0.05, 0.35, 0.5, 0.8, 1.0)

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
    """The Overview's lab after the controls changed one by one, as the window changes them."""
    lab = lab_for("least_squares.overview")
    settings = lab.settings()
    for key, value in changes.items():
        settings = lab.adjust(settings | {key: value}, key, settings[key])
    return lab, settings, lab.state(settings)

def command(lab, settings, key):
    settings = lab.act(key, lab.state(settings), settings)
    return settings, lab.state(settings)

def objective(a: float, b: float) -> float:
    """E(a, b) of the guide, integrated by hand."""
    return 1 / 5 - 2 * a / 3 - b / 2 + a * a + a * b + b * b / 3

# ------------------------------------------------------------------------------ 1 and 2: the two best lines
def test_the_lab_opens_on_five_points_and_the_line_x():
    lab, settings, s = overview()
    assert (s.mode, s.a, s.b) == ("points", 0.0, 1.0) and POINTS == (0.1, 0.3, 0.5, 0.7, 0.9)
    assert s.residuals == tuple(x * x - x for x in POINTS)                      # r_i = y_i - g(x_i), vertical
    assert s.S == pytest.approx(0.1669) and not s.optimal
    assert [m.value for m in lab.metrics(s)] == ["0.00 + 1.00x", "0.1669"]       # the line and the sum of squares, only
    assert lab.note(s).startswith("Moving the line shrinks some residuals")

def test_the_best_fit_of_the_five_points_is_x_minus_0_17():
    lab, settings, _s = overview()
    settings, s = command(lab, settings, "best_fit")
    assert (s.a, s.b) == pytest.approx((-0.17, 1.0), abs=1e-13) and s.S == pytest.approx(0.0224, abs=1e-15)
    assert s.optimal and [m.value for m in lab.metrics(s)] == ["−0.17 + 1.00x", "0.02240"]
    numpy_fit = np.linalg.lstsq(np.array([[1.0, x] for x in POINTS]), np.array([x * x for x in POINTS]), rcond=None)[0]
    assert (s.a, s.b) == pytest.approx(tuple(numpy_fit), abs=1e-13)
    for da, db in ((0.01, 0.0), (-0.01, 0.0), (0.0, 0.01), (0.0, -0.01)):         # any move raises the sum
        assert lab.sum_of_squares(s.a + da, s.b + db) > s.S
    moved = lab.press("up", s, settings)                                         # and the line can still be moved
    assert lab.state(moved).a == pytest.approx(-0.16) and not lab.state(moved).optimal

def test_the_best_line_of_the_interval_is_x_minus_one_sixth():
    lab, settings, _s = overview(mode="function")
    settings, s = command(lab, settings, "best_approximation")
    assert (s.a, s.b) == pytest.approx((-1 / 6, 1.0), abs=1e-13) and s.E == pytest.approx(1 / 180, abs=1e-16)
    assert s.optimal and lab.note(s).startswith("The best line still leaves an error")
    assert [m.value for m in lab.metrics(s)] == ["−0.1667 + 1.00x", "0.005556"]
    for a, b in LINES:                                                           # the objective, by quadrature and by hand
        assert lab.integrated_error(a, b) == pytest.approx(objective(a, b), abs=1e-15)

def test_the_criterion_changes_with_the_mode_and_the_line_does_not():
    lab, settings, _s = overview()
    settings, fitted = command(lab, settings, "best_fit")
    settings = lab.adjust(settings | {"mode": "function"}, "mode", "points")
    s = lab.state(settings)
    assert (s.a, s.b) == (fitted.a, fitted.b) and not s.optimal                 # first entry: the line observed, not the optimum
    assert s.E > 1 / 180 and lab.note(s).startswith("The error is now measured along the whole interval")
    titles = [m.title for m in lab.metrics(s)]
    assert not any("Σ" in title for title in titles)                             # S and E never side by side
    assert "its area is not ‖f − g‖²" in lab.caption(s)
    settings = lab.adjust(settings | {"mode": "basis"}, "mode", "function")
    assert (lab.state(settings).a, lab.state(settings).b) == (fitted.a, fitted.b)

# ------------------------------------------------------------------------------ 3, 4 and 5: the change of basis
def test_any_line_goes_to_any_basis_and_back():
    for a, b in LINES:
        for t in POSITIONS:
            c0, c1 = to_basis(a, b, t)
            assert c1 == pytest.approx(b / (1 + t)) and c0 == pytest.approx(a + b * t / (1 + t))
            assert to_line(c0, c1, t) == pytest.approx((a, b), abs=1e-15)
            g = combine((c0, c1), (one, phi1(t)))
            assert [g(x) for x in (0.0, 0.3, 1.0)] == pytest.approx([a + b * x for x in (0.0, 0.3, 1.0)], abs=1e-15)

def test_the_slider_moves_the_basis_and_never_the_curve_or_the_error():
    lab, settings, start = overview(a=0.25, b=0.4, mode="basis")
    seen = set()
    for t in lab.controls[3].values:
        s = lab.state(lab.adjust(settings | {"t": t}, "t", settings["t"]))
        assert s.curve == pytest.approx(start.curve, abs=1e-15) and s.E == pytest.approx(start.E, abs=1e-16)
        assert s.c == pytest.approx(to_basis(0.25, 0.4, t))
        seen.add(lab.metrics(s)[1].value)                                        # the representation is updated
        assert lab.note(s).startswith("The curve is the same.")
    assert len(seen) == len(lab.controls[3].values)

def test_only_the_last_position_is_orthogonal():
    lab, settings, _s = overview(mode="basis")
    for t in lab.controls[3].values:
        s = lab.state(settings | {"t": t})
        assert s.cross == pytest.approx((1 - t) / 2, abs=1e-15)                 # (1 | phi_1) on [0, 1]
        cross = lab.metrics(s)[2]
        assert (cross.detail != "") == (t == 1.0) and ("orthogonal" in lab.note(s)) == (t == 1.0)
    assert least_squares.continuous_inner_product(0.0, 2.0)(one, phi1(1.0)) == pytest.approx(2.0)    # not on [0, 2]

def test_the_best_line_in_the_orthogonal_basis_is_one_third_and_one_half():
    lab, settings, _s = overview(mode="basis", t=1.0)
    settings, s = command(lab, settings, "best_approximation")
    assert s.c == pytest.approx((1 / 3, 1 / 2), abs=1e-13) and lab.metrics(s)[1].value == "0.3333 φ₀ + 0.50 φ₁"
    assert lab.metrics(s)[0].value == "{1, 2x − 1}"

# ------------------------------------------------------------------------------ the coefficients, one at a time
def test_the_coefficients_are_moved_in_a_fixed_basis_that_keeps_the_line():
    lab, settings, start = overview(a=0.1, b=0.8, mode="basis", t=0.7)
    settings, s = command(lab, settings, "coefficients")
    assert s.experiment == "coefficients" and (settings["side"], s.t) == ("orthogonal", 1.0)       # the nearest extreme
    assert s.curve == pytest.approx(start.curve, abs=1e-15) and s.c == pytest.approx((0.5, 0.4))
    shown = [c.key for c in lab.controls if lab.shown(c, settings)]
    assert shown == ["mode", "side", "c0", "c1"]                                 # the slider of the basis gave its place
    settings = lab.adjust(settings | {"c0": 0.6}, "c0", settings["c0"])
    s = lab.state(settings)
    assert (s.a, s.b) == pytest.approx((0.2, 0.8)) and s.c == pytest.approx((0.6, 0.4))            # a = c0 - c1, b = 2 c1
    canonical = lab.adjust(settings | {"side": "canonical"}, "side", "orthogonal")
    other = lab.state(canonical)
    assert other.curve == pytest.approx(s.curve, abs=1e-15) and other.c == pytest.approx((0.2, 0.8)) and other.E == pytest.approx(s.E)
    assert "separately" in lab.note(s) and "depends on the other" in lab.note(other)
    back, s = command(lab, canonical, "coefficients")
    assert s.experiment == "change" and (s.a, s.b) == pytest.approx((0.2, 0.8))

def test_in_the_orthogonal_basis_each_best_coefficient_ignores_the_other():
    lab = lab_for("least_squares.coupling")
    settings = lab.settings()
    for a, b in LINES:
        coupled = lab.state(settings | {"a": a, "b": b})
        free = lab.state(settings | {"a": a, "b": b, "t": 1.0})
        assert free.best_c0 == pytest.approx(1 / 3) and free.best_c1 == pytest.approx(1 / 2)       # whatever the other is
        assert coupled.best_c0 == pytest.approx(1 / 3 - coupled.c[1] / 2)                          # a + b/2 = 1/3
        assert coupled.best == pytest.approx((-1 / 6, 1.0)) and free.best == pytest.approx((1 / 3, 1 / 2))
    assert np.array(lab.state(settings).G) == pytest.approx(np.array([[1.0, 0.5], [0.5, 1 / 3]]))  # the matrices of the page
    assert np.array(lab.state(settings | {"t": 1.0}).G) == pytest.approx(np.array([[1.0, 0.0], [0.0, 1 / 3]]), abs=1e-15)

def test_the_level_curves_are_those_of_the_error():
    lab = lab_for("least_squares.coupling")
    for t in POSITIONS:
        for a, b in LINES:
            s = lab.state(lab.settings() | {"t": t, "a": a, "b": b})
            (g00, g01), (_g10, g11) = s.G
            c0, c1 = s.c
            quadratic = s.ff - 2 * (s.d[0] * c0 + s.d[1] * c1) + g00 * c0 * c0 + 2 * g01 * c0 * c1 + g11 * c1 * c1
            assert quadratic == pytest.approx(s.E, abs=1e-14)
    settings = lab.settings() | {"t": 0.35}
    solved = lab.state(lab.act("best", lab.state(settings), settings))
    assert solved.E == pytest.approx(1 / 180) and solved.c == pytest.approx(solved.best)

# ------------------------------------------------------------------------------ 6, 7 and 8: one more function
def test_x_squared_in_the_orthogonal_basis():
    c = orthogonal_expansion()
    assert c == pytest.approx((1 / 3, 1 / 2, 1 / 6), abs=1e-15)
    g = combine(c, (one, phi1(1.0), phi2))
    assert [g(x) for x in (0.0, 0.2, 0.5, 0.9, 1.0)] == pytest.approx([x * x for x in (0.0, 0.2, 0.5, 0.9, 1.0)], abs=1e-15)

def test_the_closing_experiment_bends_the_best_line_into_the_parabola():
    lab, settings, _s = overview(a=0.25, b=0.4, mode="basis")
    settings, s = command(lab, settings, "extend")
    assert s.experiment == "extend" and s.c == pytest.approx((1 / 3, 1 / 2, 0.0)) and s.E == pytest.approx(1 / 180)
    assert s.curve == pytest.approx([x - 1 / 6 for x in lab.xs], abs=1e-15)      # its own start: the best line
    for q in lab.controls[-1].values:
        s = lab.state(settings | {"q": q})
        assert s.E == pytest.approx((1 - q) ** 2 / 180, abs=1e-16)
        assert s.c[:2] == pytest.approx((1 / 3, 1 / 2)) and s.c[2] == pytest.approx(q / 6)       # the first two stay
    assert s.curve == pytest.approx(lab.target, abs=1e-15) and "rounding" in lab.metrics(s)[-1].detail
    assert "enlarges" in lab.note(s) and [c.key for c in lab.controls if lab.shown(c, settings)] == ["mode", "q"]
    fig = figure()
    lab.draw(fig, s, None)
    assert any("the best line of the interval" in text.get_text() for text in fig.axes[0].texts)   # the change of context, said
    settings, s = command(lab, settings | {"q": 0.6}, "extend")
    assert (s.a, s.b, s.experiment) == (0.25, 0.4, "change")                     # the line explored was kept

def test_an_orthogonal_function_keeps_the_coefficients_already_computed():
    lab = lab_for("least_squares.enlarge")
    orthogonal = lab.state(lab.settings() | {"kind": "orthogonal"}).rows
    monomial = lab.state(lab.settings()).rows
    assert [c for c, _E in orthogonal] == [pytest.approx(v, abs=1e-15) for v in ((1 / 3,), (1 / 3, 1 / 2), (1 / 3, 1 / 2, 1 / 6))]
    assert orthogonal[2][0][:2] == orthogonal[1][0] and orthogonal[1][0][:1] == orthogonal[0][0]   # digit by digit
    assert [c for c, _E in monomial] == [pytest.approx(v, abs=1e-12) for v in ((1 / 3,), (-1 / 6, 1.0), (0.0, 0.0, 1.0))]
    for (_c, E), (_m, same), exact in zip(orthogonal, monomial, (4 / 45, 1 / 180, 0.0), strict=True):
        assert E == pytest.approx(exact, abs=1e-15) and same == pytest.approx(exact, abs=1e-15)    # the same spaces
    for kind, count in (("monomial", 1), ("monomial", 3), ("orthogonal", 2), ("orthogonal", 3)):
        s = lab.state(lab.settings() | {"kind": kind, "count": count})
        lab.draw(figure(), s, None)
        table = lab.table(s, None)
        assert table.chosen == count - 1 and len(table.rows) == 3 and lab.note(s)
    assert lab.state(lab.settings() | {"kind": "orthogonal"}).cross < 1e-15 and lab.state(lab.settings()).cross == pytest.approx(0.5)

# ------------------------------------------------------------------------------ 9: the weighted sum and the integral
def test_the_weighted_sum_approaches_the_integral():
    lab = lab_for("least_squares.sampling")
    settings = lab.settings()
    s = lab.state(settings)
    assert s.count == 5 and s.xs == pytest.approx(POINTS) and (s.a, s.b) == pytest.approx((-0.17, 1.0))
    assert s.Q == pytest.approx(0.0224 / 5) and "Q₅ = S/5" in lab.note(s)        # the five points of the Overview
    gaps = {}
    for line in ("five", "interval"):
        for count in (5, 10, 20, 40):
            state = lab.state(settings | {"line": line, "count": count})
            gaps[line, count] = abs(state.Q - state.E)
            assert (state.a, state.b) == pytest.approx(lab.five if line == "five" else lab.whole)   # g fixed
        assert gaps[line, 5] > gaps[line, 10] > gaps[line, 20] > gaps[line, 40]
        assert 3.9 < gaps[line, 20] / gaps[line, 40] < 4.1                         # a midpoint rule: O(1/N^2) here
    assert lab.state(settings | {"line": "interval"}).E == pytest.approx(1 / 180)

def test_recomputing_the_line_is_said_and_approaches_the_best_line_of_the_interval():
    lab = lab_for("least_squares.sampling")
    assert lab.controls[0].values[0] == 2                                          # one sample determines no line
    for count in (2, 5, 17, 40):
        s = lab.state(lab.settings() | {"line": "each", "count": count})
        assert (s.a, s.b) == pytest.approx((-1 / 6 - 1 / (12 * count * count), 1.0), abs=1e-10)
        assert "the line changes with N" in lab.note(s) and s.xs == midpoints(count)

def test_the_integral_of_the_squared_error_is_not_the_squared_area():
    def antiderivative(x: float) -> float:
        return x ** 3 / 3 - x ** 2 / 2 + x / 6
    low, high = (1 - math.sqrt(1 / 3)) / 2, (1 + math.sqrt(1 / 3)) / 2             # the roots of x^2 - x + 1/6
    exact = antiderivative(low) - (antiderivative(high) - antiderivative(low)) + antiderivative(1.0) - antiderivative(high)
    assert area_between(-1 / 6, 1.0) == pytest.approx(exact, abs=1e-15)
    assert area_between(0.0, 1.0) == pytest.approx(1 / 6) and area_between(-0.6, 0.0) == pytest.approx(1 / 3 + 0.6)
    lab = lab_for("least_squares.sampling")
    s = lab.state(lab.settings() | {"line": "interval"})
    assert s.area ** 2 < 0.8 * s.E
    for count, line in ((2, "five"), (7, "interval"), (40, "each")):
        state = lab.state(lab.settings() | {"count": count, "line": line})
        lab.draw(figure(11, 5), state, None)
        assert len(lab.metrics(state)) == 5

# ------------------------------------------------------------------------------ controls, mouse and keys
def test_each_mode_shows_its_own_few_controls_and_commands():
    lab, settings, _s = overview()
    expected = {"points": (["mode", "a", "b"], ["best_fit"]), "function": (["mode", "a", "b"], ["best_approximation"]),
                "basis": (["mode", "t"], ["best_approximation", "coefficients", "extend"])}
    for mode, (controls, commands) in expected.items():
        current = lab.adjust(settings | {"mode": mode}, "mode", settings["mode"])
        assert [c.key for c in lab.controls if lab.shown(c, current)] == controls
        assert [a.key for a in lab.actions if lab.offered(a.key, current)] == ["why"] + commands
        state = lab.state(current)
        assert (lab.link("why", state), lab.naming("why", state)) == {
            "points": ("discrete", "Understand the fit of points  →"), "function": ("continuous", "Understand the projection  →"),
            "basis": ("orthogonal_basis", "Why does an orthogonal basis simplify?  →")}[mode]
    assert lab.controls[0].alone and lab.controls[3].ends == ("Canonical", "Orthogonal")
    assert not any("next" in action.label.lower() for action in lab.actions)     # sliders and direct manipulation, no stepping

def test_the_line_is_dragged_by_its_two_handles_and_keeps_the_grab():
    lab, settings, s = overview()
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    assert lab.hit(fig, s, Pointer(ax, 0.0, 0.0)) == "height" and lab.hit(fig, s, Pointer(ax, 1.0, 1.0)) == "tilt"
    assert lab.grabbable("height") and not lab.grabbable(("point", 2)) and lab.hit(fig, s, Pointer(ax, 0.5, 0.25)) == ("point", 2)
    handle = lab.grab(fig, s, Pointer(ax, 0.0, 0.03))                            # grabbed a little above the ring
    moved = lab.drag(fig, s, handle, Pointer(ax, 0.0, 0.03 - 0.2), settings)
    assert (moved["a"], moved["b"]) == (-0.2, 1.0)                               # it moved by 0.2: no jump to the pointer
    handle = lab.grab(fig, s, Pointer(ax, 1.0, 1.0))
    turned = lab.drag(fig, s, handle, Pointer(ax, 1.0, 0.6), settings)
    assert (turned["a"], turned["b"]) == (0.0, 0.6) and turned["c1"] == pytest.approx(0.6)
    lab.draw(fig, s, "height")
    lab.draw(fig, s, ("point", 2))
    assert "−0.25" in fig.axes[0].texts[-1].get_text()                           # the residual under the mouse, and its square

def test_in_the_orthogonal_basis_the_line_turns_about_its_middle():
    lab, settings, _s = overview(mode="basis", t=1.0)
    settings, s = command(lab, settings, "coefficients")
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    assert lab.handles(s) == [(0.5, 0.5), (1.0, 1.0)]                            # the ring where 2x - 1 = 0
    handle = lab.grab(fig, s, Pointer(ax, 1.0, 1.0))
    turned = lab.state(lab.drag(fig, s, handle, Pointer(ax, 1.0, 0.8), settings))
    assert turned.c == pytest.approx((0.5, 0.3)) and (turned.a, turned.b) == pytest.approx((0.2, 0.6))
    assert turned.curve[100] == pytest.approx(0.5)                               # the middle stayed where it was

def test_the_arrow_keys_move_what_the_mode_moves():
    lab, settings, s = overview()
    assert lab.press("up", s, settings)["a"] == 0.01 and lab.press("left", s, settings)["b"] == 0.99
    lab, settings, s = overview(mode="basis")
    assert lab.press("right", s, settings)["t"] == 0.05 and lab.press("up", s, settings) is None
    assert lab.press("left", s, settings)["t"] == 0.0                            # never past the canonical basis
    settings, s = command(lab, settings, "extend")
    assert lab.press("right", s, settings)["q"] == 0.05

def test_a_line_that_leaves_the_window_is_marked_not_clipped_in_silence():
    lab, _settings, s = overview(a=0.6, b=2.0)
    assert s.marks and s.marks[0][1] > Y_WINDOW[1] and "outside the window" in lab.alert(s)
    lab, _settings, s = overview()
    assert not s.marks and lab.alert(s) == ""

def test_every_state_of_the_overview_draws():
    lab, settings, _s = overview()
    fig = figure()
    for mode in ("points", "function", "basis"):
        for a, b in LINES:
            current = lab.adjust(settings | {"a": a, "b": b, "mode": mode}, "mode", "points")
            for hovered in (None, "height", ("point", 1), ("gap", 0.42)):
                lab.draw(fig, lab.state(current), hovered)
                fig.canvas.draw()
            assert lab.note(lab.state(current)) and lab.caption(lab.state(current))
    for narrow in (figure(5.5, 5), figure(11, 4.2)):                             # stacked panels, or side by side
        for key in ("coefficients", "extend"):
            current, s = command(lab, settings | {"mode": "basis", "t": 0.3}, key)
            lab.draw(narrow, s, None)
            narrow.canvas.draw()
            assert len(narrow.axes) == 2

# ------------------------------------------------------------------------------ fundamentals 1
def test_the_fit_lab_solves_the_normal_system_of_the_page():
    lab = lab_for("least_squares.fitting")
    settings = lab.settings()
    s = lab.state(settings)
    B = np.array([[1.0, x] for x in POINTS])
    y = np.array([x * x for x in POINTS])
    assert B.T @ B == pytest.approx(np.array([[5.0, 2.5], [2.5, 1.65]])) and B.T @ y == pytest.approx(np.array([1.65, 1.225]))
    assert s.c == pytest.approx((-0.17, 1.0)) and s.S == pytest.approx(0.0224) and s.text == "−0.17 + 1.00x"
    assert s.orthogonality < 1e-13 and abs(sum(s.residuals)) < 1e-13             # B^T r = 0, to rounding
    assert lab.table(s, 2).total[-1] == "0.02240" and lab.table(s, 2).chosen == 2
    parabola = lab.state(settings | {"family": "parabola"})
    assert parabola.S < 1e-24 and "zero" in lab.note(parabola)                   # the data lie in the family
    cosine = lab.state(settings | {"family": "cosine"})
    reference = np.linalg.lstsq(np.array([[1.0, math.cos(math.pi * x)] for x in POINTS]), y, rcond=None)[0]
    assert cosine.c == pytest.approx(tuple(reference)) and "not to x" in lab.note(cosine)
    assert np.linalg.cond(B.T @ B) == pytest.approx(np.linalg.cond(B) ** 2)      # the page: the normal system squares it

def test_the_data_of_the_fit_lab_are_dragged():
    lab = lab_for("least_squares.fitting")
    settings = lab.settings()
    s = lab.state(settings)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    handle = lab.grab(fig, s, Pointer(ax, 0.5, 0.25 + 0.02))
    assert handle == 2 and lab.grabbable(handle)
    moved = lab.drag(fig, s, handle, Pointer(ax, 0.5, 0.25 + 0.02 + 0.4), settings)
    assert moved["ys"][2] == pytest.approx(0.65) and moved["chosen"] == 2
    after = lab.state(moved)
    assert after.S > s.S and after.c != s.c and after.orthogonality < 1e-13
    assert lab.press("right", s, settings)["chosen"] == 3 and lab.press("up", s, settings)["ys"][2] == pytest.approx(0.30)
    for family in ("line", "parabola", "cosine"):
        lab.draw(fig, lab.state(moved | {"family": family}), 2)

# ------------------------------------------------------------------------------ the FEA page
def test_the_bar_of_the_fea_page_and_its_element_stresses():
    for elements in (2, 4, 8):
        s = recover(elements, "quadrature")
        assert s.u == pytest.approx([x - x ** 3 / 3 for x in s.nodes], abs=1e-13)     # nodal displacements exact here
        for e, stress in enumerate(s.element_stress):                                 # hence the mean of the exact stress
            a, b = s.nodes[e], s.nodes[e + 1]
            assert stress == pytest.approx(1 - (a * a + a * b + b * b) / 3, abs=1e-12)
        lengths = [b - a for a, b in zip(s.nodes, s.nodes[1:], strict=False)]
        assert all(left > right for left, right in zip(lengths, lengths[1:], strict=False))   # shorter towards the free end
        assert len(s.xs) == 2 * elements and len(s.nodal) == elements + 1

def test_the_fitted_stress_field_is_the_weighted_least_squares_fit():
    for weighting in ("quadrature", "equal"):
        s = recover(4, weighting)
        B = np.array([[max(0.0, 1 - abs(x - node) / (h_left if x < node else h_right)) for node, h_left, h_right in
                       zip(s.nodes, [1.0] + [b - a for a, b in zip(s.nodes, s.nodes[1:], strict=False)],
                           [b - a for a, b in zip(s.nodes, s.nodes[1:], strict=False)] + [1.0], strict=True)] for x in s.xs])
        root = np.sqrt(np.array(s.weights))
        reference = np.linalg.lstsq(B * root[:, None], np.array(s.values) * root, rcond=None)[0]
        assert s.nodal == pytest.approx(tuple(reference), abs=1e-12)
        assert np.abs(B.T @ (np.array(s.weights) * np.array(s.residuals))).max() < 1e-14     # the residual, orthogonal

def test_the_numbers_the_fea_page_quotes():
    quadrature, equal = recover(4, "quadrature"), recover(4, "equal")
    assert (f"{quadrature.raw_norm:.3f}", f"{quadrature.recovered_norm:.3f}") == ("0.074", "0.020")
    worst = max(quadrature.nodal_errors, key=abs)
    assert f"{worst:.3f}" == "0.046" and quadrature.nodal_errors.index(worst) == 4 and exact_stress(1.0) == 0.0
    assert abs(quadrature.integral_gap) < 1e-14 and f"{equal.integral_gap:.4f}" == "-0.0061"
    assert equal.nodal != pytest.approx(quadrature.nodal, abs=1e-3)
    lab = lab_for("least_squares.recovery")
    for elements in (2, 4, 8):
        for weighting in ("quadrature", "equal"):
            s = lab.state({"elements": elements, "weights": weighting})
            lab.draw(figure(), s, 1)
            kept = lab.metrics(s)[-1]
            assert (kept.kind == "ok") == (weighting == "quadrature") and len(lab.table(s, 1).rows) == elements + 1
            assert s.recovered_norm < s.raw_norm                                      # here; not a general promise

# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = overview()
    assert lab.note(s) == "Mover a reta reduz alguns resíduos e aumenta outros. O melhor ajuste considera todos."
    assert [c.label for c in lab.controls[1:4]] == ["Altura da reta", "Inclinação", "Mudar a base"]
    assert lab.controls[3].ends == ("Canônica", "Ortogonal")
    assert [a.label for a in lab.actions[1:4]] == ["Mostrar melhor ajuste", "Mostrar melhor aproximação", "Manipular coeficientes"]
    assert lab.naming("why", s) == "Entender o ajuste de pontos  →" and lab.controls[0].names[0] == "Ajustar pontos"
    settings, s = command(lab, settings | {"mode": "basis"}, "extend")
    assert lab.note(s).startswith("Acrescentamos uma função-base. Agora o espaço também contém a própria parábola.")
