# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: test_labs_least_squares.py
# ==============================================================================
"""The laboratory of the Least squares chapter (the app's chapter 3), without Qt: the validation list of the chapter's
design (the discrete and the continuous best line, the automatic best approximation in either basis, x^2 in the
orthogonal basis, the error in each approximation space, the coefficients kept when a function is added) and the state
each mode keeps."""

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.least_squares import POINTS, Y_WINDOW, best_space, combine, one, phi1, phi2

LINES = ((0.0, 1.0), (-0.17, 1.0), (0.25, 0.4), (-0.6, 2.0), (0.31, 0.0))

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

@pytest.mark.parametrize("language, detail", [("en", "the minimum in this space"), ("pt_BR", "o mínimo neste espaço")])
def test_the_constant_space_optimum_is_not_claimed_to_be_the_best_line(language, detail):
    i18n.set_language(language)
    lab, _settings, s = overview(mode="basis", count=1)
    assert s.E == pytest.approx(4 / 45, abs=1e-14)
    assert lab.metrics(s)[-1].detail == detail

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

# ------------------------------------------------------------------------------ 6, 7 and 8: one more function
def test_x_squared_in_the_orthogonal_basis():
    c = best_space("orthogonal", 3)
    assert c == pytest.approx((1 / 3, 1 / 2, 1 / 6), abs=1e-15)
    g = combine(c, (one, phi1(1.0), phi2))
    assert [g(x) for x in (0.0, 0.2, 0.5, 0.9, 1.0)] == pytest.approx([x * x for x in (0.0, 0.2, 0.5, 0.9, 1.0)], abs=1e-15)

# ------------------------------------------------------------------------------ controls, mouse and keys
def test_each_mode_shows_its_own_few_controls_and_commands():
    lab, settings, _s = overview()
    expected = {"points": (["mode", "a", "b"], ["best_fit"]), "function": (["mode", "a", "b"], ["best_approximation"]),
                "basis": (["mode", "kind", "count"], [])}
    for mode, (controls, commands) in expected.items():
        current = lab.adjust(settings | {"mode": mode}, "mode", settings["mode"])
        assert [c.key for c in lab.controls if lab.shown(c, current)] == controls
        assert [a.key for a in lab.actions if lab.offered(a.key, current)] == ["why"] + commands
        state = lab.state(current)
        assert (lab.link("why", state), lab.naming("why", state)) == {
            "points": ("discrete", "Understand the fit of points  →"), "function": ("continuous", "Understand the projection  →"),
            "basis": ("orthogonal_basis", "Why does an orthogonal basis simplify?  →")}[mode]
    assert lab.controls[0].alone and lab.controls[3].names == ("Monomials", "Orthogonal")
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
    assert (turned["a"], turned["b"]) == (0.0, 0.6) and lab.state(turned).c == pytest.approx((0.0, 0.6))
    lab.draw(fig, s, "height")
    lab.draw(fig, s, ("point", 2))
    assert "−0.25" in fig.axes[0].texts[-1].get_text()                           # the residual under the mouse, and its square


def test_the_arrow_keys_move_what_the_mode_moves():
    lab, settings, s = overview()
    assert lab.press("up", s, settings)["a"] == 0.01 and lab.press("left", s, settings)["b"] == 0.99
    lab, settings, s = overview(mode="basis")
    assert lab.press("right", s, settings)["count"] == 3
    assert lab.press("left", s, settings)["count"] == 1
    assert lab.press("up", s, settings)["kind"] == "orthogonal"
    assert lab.press("down", s, settings)["kind"] == "monomial"
    assert lab.press("left", lab.state(settings | {"count": 1}), settings | {"count": 1})["count"] == 1
    assert lab.press("right", lab.state(settings | {"count": 3}), settings | {"count": 3})["count"] == 3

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
        for kind in ("monomial", "orthogonal"):
            for count in (1, 2, 3):
                s = lab.state(settings | {"mode": "basis", "kind": kind, "count": count})
                lab.draw(narrow, s, None)
                narrow.canvas.draw()
                assert len(narrow.axes) == 2

# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = overview()
    assert lab.note(s) == "Mover a reta reduz alguns resíduos e aumenta outros. O melhor ajuste considera todos."
    assert [c.label for c in lab.controls[1:4]] == ["Altura da reta", "Inclinação", "Base"]
    assert lab.controls[3].names == ("Monômios", "Ortogonal")
    assert [a.label for a in lab.actions[1:4]] == ["Mostrar melhor ajuste", "Mostrar melhor aproximação"]
    assert lab.naming("why", s) == "Entender o ajuste de pontos  →" and lab.controls[0].names[0] == "Ajustar pontos"
    s = lab.state(settings | {"mode": "basis", "kind": "orthogonal", "count": 3})
    assert "coeficientes" in lab.note(s) and "ortogonal" in lab.caption(s)
    assert "arredondamento" in lab.metrics(s)[-1].detail
@pytest.mark.parametrize("count,error", ((1, 4 / 45), (2, 1 / 180), (3, 0.0)))
def test_overview_best_spaces_are_independent_of_the_basis(count, error):
    lab, settings, _s = overview(mode="basis")
    canonical = lab.state(settings | {"count": count, "kind": "monomial"})
    orthogonal = lab.state(settings | {"count": count, "kind": "orthogonal"})
    assert len(canonical.c) == len(orthogonal.c) == count
    assert canonical.curve == pytest.approx(orthogonal.curve, abs=1e-13)
    assert canonical.E == pytest.approx(error, abs=1e-15)
    assert orthogonal.E == pytest.approx(error, abs=1e-15)
    assert not canonical.movable and canonical.optimal and orthogonal.optimal

def test_overview_orthogonal_enlargement_preserves_coefficients_and_saved_line():
    lab, settings, _s = overview(a=0.25, b=0.4, mode="basis")
    coefficients = [lab.state(settings | {"kind": "orthogonal", "count": n}).c for n in (1, 2, 3)]
    assert coefficients[2][:2] == coefficients[1] and coefficients[1][:1] == coefficients[0]
    back = lab.state(settings | {"mode": "function"})
    assert (back.a, back.b) == (0.25, 0.4)

@pytest.mark.parametrize("a,b", ((0.0, 1.0), (-0.6, 0.0), (-0.17, 1.0)))
def test_residual_squares_are_symbolic_and_anchor_on_the_residual_side(a, b):
    lab, settings, s = overview(a=a, b=b)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    assert len(ax.patches) == len(POINTS)
    for patch, x, residual in zip(ax.patches, POINTS, s.residuals, strict=True):
        assert patch.get_height() == pytest.approx(abs(residual))
        assert patch.get_y() == pytest.approx(min(x * x, s.a + s.b * x))
    assert ax.get_xlim() == (-0.045, 1.045) and ax.get_ylim() == Y_WINDOW
    lab.draw(fig, lab.state(settings | {"mode": "function"}), None)
    assert len(fig.axes[0].patches) == 0
    assert "not intervals in x" in lab.caption(s)


def test_automatic_basis_coefficients_are_computed_for_the_selected_space():
    lab, settings, _s = overview(mode="basis")
    expected = {"monomial": ((1 / 3,), (-1 / 6, 1.0), (0.0, 0.0, 1.0)),
                "orthogonal": ((1 / 3,), (1 / 3, 1 / 2), (1 / 3, 1 / 2, 1 / 6))}
    for kind, rows in expected.items():
        for count, coefficients in enumerate(rows, 1):
            s = lab.state(settings | {"kind": kind, "count": count})
            assert s.c == pytest.approx(coefficients, abs=1e-13)
    assert "rounding" in lab.metrics(lab.state(settings | {"count": 3}))[-1].detail

def test_residual_square_rendering_uses_equal_pixel_scales():
    lab, settings, s = overview(a=-0.17)
    fig = figure()
    lab.draw(fig, s, None)
    fig.canvas.draw()
    ax = fig.axes[0]
    ratios = []
    for patch, residual in zip(ax.patches, s.residuals, strict=True):
        x, y = patch.get_xy()
        start = ax.transData.transform((x, y))
        finish = ax.transData.transform((x + patch.get_width(), y + patch.get_height()))
        assert finish[0] - start[0] == pytest.approx(finish[1] - start[1])
        assert 0 < patch.get_alpha() < 0.3
        ratios.append((finish[0] - start[0]) * (finish[1] - start[1]) / residual ** 2)
    assert ratios == pytest.approx([ratios[0]] * len(ratios))
