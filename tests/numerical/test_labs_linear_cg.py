# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_labs_linear_cg.py
# ==============================================================================
"""The conjugate gradient of chapter 1 and the cores it runs: the conjugate gradient with or without the Jacobi
preconditioner M = diag(A), and the gradient (steepest descent) it is compared with in two dimensions. The cores are
checked against the course's Cholesky solve and against numpy.linalg (here only); then the fourth method of the
Overview (explorers/linear_systems.py), the laboratory with n large (explorers/linear_systems_cg.py) and its window."""
import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .conftest import discard
from numerical_fundamentals import i18n, linear_systems
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.linear_systems import family
from numerical_fundamentals.explorers.linear_systems_cg import SIDES, scaled_grid
from numerical_fundamentals.explorers.linear_systems_fill import grid_matrix

KEY = "linear.cg"

def figure(width: float = 13.4, height: float = 4.7) -> Figure:
    result = Figure(figsize=(width, height), dpi=100)
    FigureCanvasAgg(result)
    return result

def spd(n: int, seed: int = 3) -> np.ndarray:
    B = np.random.default_rng(seed).normal(size=(n, n))
    return B @ B.T + n * np.eye(n)

# ------------------------------------------------------------------------------ the cores
@pytest.mark.parametrize("M", (None, "jacobi"))
def test_the_conjugate_gradient_solves_what_cholesky_solves(M):
    for A in (spd(12), scaled_grid(5, 2)):
        b = A @ np.arange(1.0, len(A) + 1)
        diagonal = linear_systems.jacobi_preconditioner(A) if M else None
        x, iterates, residuals = linear_systems.conjugate_gradient(A, b, diagonal, tol=1e-12)
        reference = linear_systems.cholesky_solve(linear_systems.cholesky(A), b)
        assert np.linalg.norm(x - reference) <= 1e-9 * np.linalg.norm(reference)
        assert residuals[0] == 1.0 and residuals[-1] <= 1e-12 < residuals[-2]          # x0 = 0: ||r0|| = ||b||
        assert len(iterates) == len(residuals) and np.array_equal(iterates[-1], x)
        for xk, rk in zip(iterates, residuals, strict=True):
            assert rk == pytest.approx(np.linalg.norm(b - A @ xk) / np.linalg.norm(b), rel=1e-6, abs=1e-14)

def test_the_jacobi_preconditioner_is_the_diagonal():
    A = spd(6)
    assert np.array_equal(linear_systems.jacobi_preconditioner(A), np.diag(A))

def test_two_unknowns_take_two_steps_along_a_orthogonal_directions():
    A = family(0.1)
    b = A @ np.ones(2)
    x, iterates, residuals = linear_systems.conjugate_gradient(A, b, x0=(-0.5, 2.0))
    assert len(iterates) == 3 and np.allclose(x, 1.0, atol=1e-14)
    first, second = iterates[1] - iterates[0], iterates[2] - iterates[1]
    assert abs(second @ A @ first) <= 1e-14 * np.linalg.norm(first) * np.linalg.norm(second)
    descent, _, slow = linear_systems.steepest_descent(A, b, x0=(-0.5, 2.0), max_iterations=1000)
    assert np.allclose(descent, 1.0, atol=1e-7) and len(slow) - 1 == 49 and slow[-1] <= 1e-8
    _, steps, _ = linear_systems.steepest_descent(A, b, x0=(-0.5, 2.0), max_iterations=1)
    assert np.allclose(steps[1], iterates[1])                       # the first step of both is along r0, the same length

def test_a_multiple_of_the_identity_changes_nothing():
    A = grid_matrix(4)
    b = A @ np.ones(16)
    _, plain, r_plain = linear_systems.conjugate_gradient(A, b)
    _, jacobi, r_jacobi = linear_systems.conjugate_gradient(A, b, linear_systems.jacobi_preconditioner(A))
    assert len(plain) == len(jacobi)
    assert max(np.max(np.abs(p - q)) for p, q in zip(plain, jacobi, strict=True)) <= 1e-12
    assert np.allclose(r_plain, r_jacobi, rtol=1e-9, atol=1e-15)

def test_jacobi_undoes_the_scale_of_the_unknowns():
    A0, A = grid_matrix(12), scaled_grid(12, 2)
    M = linear_systems.jacobi_preconditioner(A)
    root = 1 / np.sqrt(M)
    assert np.allclose(root[:, None] * A * root[None, :], A0 / 4, rtol=1e-12, atol=1e-15)
    b = A @ np.ones(144)
    _, plain, _ = linear_systems.conjugate_gradient(A, b, max_iterations=2000)
    _, jacobi, _ = linear_systems.conjugate_gradient(A, b, M)
    assert len(jacobi) - 1 == 33 < 144 < len(plain) - 1               # rounding: past n steps without M

def test_the_right_hand_side_zero_and_the_limit_of_iterations():
    A = spd(5)
    x, iterates, residuals = linear_systems.conjugate_gradient(A, np.zeros(5), x0=np.ones(5))
    assert np.array_equal(x, np.zeros(5)) and residuals == [0.0] and len(iterates) == 1
    x, _, residuals = linear_systems.steepest_descent(A, np.zeros(5))
    assert np.array_equal(x, np.zeros(5)) and residuals == [0.0]
    _, iterates, residuals = linear_systems.conjugate_gradient(scaled_grid(12, 2), np.ones(144), max_iterations=7)
    assert len(iterates) == 8 and residuals[-1] > 1e-8

def test_the_scaled_grid_multiplies_rows_and_columns():
    A = scaled_grid(4, 1)
    d = np.array([10 ** ((k % 4) / 3) for k in range(16)])
    assert np.allclose(A, d[:, None] * grid_matrix(4) * d[None, :])
    assert np.array_equal(scaled_grid(4, 0), grid_matrix(4))
    assert SIDES[0] == 4 and SIDES[-1] == 16

def test_the_tabulated_condition_numbers_are_the_grids():
    from numerical_fundamentals.explorers.linear_systems_cg import KAPPA, SCALES
    assert set(KAPPA) == {(s, m) for s in SCALES for m in SIDES}
    for (s, m), (plain, jacobi) in KAPPA.items():
        A = scaled_grid(m, s)
        root = 1 / np.sqrt(np.diag(A))
        for value, B in ((plain, A), (jacobi, root[:, None] * A * root[None, :])):
            eigenvalues = np.linalg.eigvalsh(B)
            assert value == pytest.approx(eigenvalues[-1] / eigenvalues[0], rel=1e-9), (s, m)
    for m in (4, 5):                                                        # small enough for the course's own core
        A = scaled_grid(m, 1)
        assert KAPPA[(1, m)][0] == pytest.approx(linear_systems.condition_number(A), rel=1e-12)

# ------------------------------------------------------------------------------ the fourth method of the Overview
def cg_case(**more):
    lab = lab_for("linear.overview")
    return lab, lab.settings() | {"stage": "methods", "method": "cg"} | more

def test_the_overview_offers_the_conjugate_gradient_as_a_fourth_method():
    lab, settings = cg_case()
    s = lab.state(settings)
    assert s.method == "cg" and s.x0 == (0.25, 2.25) and s.last == 2 and s.step == 0
    assert len(s.descent) - 1 == 25 and np.allclose(s.center, 1.0)
    assert lab.naming("next", s) == "First step" and lab.offered("cg_convergence", settings)
    assert not lab.offered("fill_in", settings) and lab.offered("fill_in", settings | {"method": "cholesky"})
    assert lab.link("cg_convergence", s) == "cg_convergence" and lab.link("why", s) == "cg"
    assert lab.metrics(s) == [] and lab.note(s).startswith("Drag x⁽⁰⁾")
    names = []
    while not s.ended:
        settings = lab.act("next", s, settings) if lab.advance(s, settings) is None else lab.advance(s, settings)
        s = lab.state(settings)
        names.append(lab.naming("next", s))
    assert s.step == 3 and np.allclose(s.x, 1.0) and s.solved == 1
    metrics = {m.title: m.value for m in lab.metrics(s)}
    assert metrics["Factorizations done"] == "0" and metrics["Right-hand sides solved"] == "1" and metrics["Gradient steps"] == "25" and metrics["Step k"] == "2 of 2"
    assert "25 steps" in lab.note(s)

def test_the_second_step_is_a_orthogonal_to_the_first():
    lab, settings = cg_case(cg=2)
    s = lab.state(settings)
    x0, x1, x2 = (np.array(v) for v in s.iterates)
    assert abs((s.A @ (x1 - x0)) @ (x2 - x1)) < 1e-15 and s.residuals[2] <= 1e-15

def test_x0_moves_before_the_first_step_and_a_new_b_iterates_again():
    lab, settings = cg_case()
    s = lab.state(settings)
    assert lab.press("up", s, settings)["x0"] == (0.25, 2.3)
    assert lab.press("right", s, settings)["x0"] == (0.3, 2.25)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    x, y = ax.transData.transform(s.x0)
    press = MouseEvent("button_press_event", fig.canvas, x, y)
    assert lab.hit(fig, s, press) == ("x0",) and lab.grab(fig, s, press) == ("x0",)
    x, y = ax.transData.transform((2.02, 0.49))
    moved = lab.drag(fig, s, ("x0",), MouseEvent("motion_notify_event", fig.canvas, x, y), settings)
    assert moved["x0"] == pytest.approx((2.0, 0.5))
    first = lab.state(settings | {"cg": 1})
    assert lab.press("right", first, settings | {"cg": 1})["cg"] == 2                  # after the start the arrows step
    origin = lab.state(settings | {"x0": (0.0, 0.0), "cg": 3})                         # b is an eigenvector of A(0.5)
    assert origin.last == 1 and lab.note(origin).startswith("From this x⁽⁰⁾")
    lab, settings = cg_case(cg=3)
    s = lab.state(settings)
    again = lab.state(settings | {"b1": 2.0})
    assert again.solved == 2 and np.allclose(again.x, linear_systems.gaussian_elimination(again.A, again.b))
    assert lab.note(again).startswith("A new b") and lab.state(settings | {"b1": 2.0}).solved == 2
    restored = lab.act("restore", again, settings | {"b1": 2.0})
    assert restored["cg"] == 0 and restored["x0"] == (0.25, 2.25) and lab.state(restored | {"cg": 3}).solved == 1

@pytest.mark.parametrize("width", (13.4, 7.0))
def test_every_step_of_the_fourth_method_draws_wide_and_narrow(width):
    lab, settings = cg_case()
    fig = figure(width, 3.8 if width > 8 else 7.0)
    for more in ({}, {"cg": 1}, {"cg": 2}, {"cg": 3}, {"x0": (1.0, 1.0)}, {"x0": (0.0, 0.0), "cg": 3}, {"cg": 3, "b2": 0.2}):
        s = lab.state(settings | more)
        lab.draw(fig, s, ("x0",))
        assert len(fig.axes) == 2

# ------------------------------------------------------------------------------ the laboratory apart: n large
def test_the_convergence_compares_jacobi_with_the_plain_method():
    lab = lab_for(KEY)
    settings = lab.settings()
    s = lab.state(settings)
    assert (s.scale, s.m, s.n, s.tol) == (2, 12, 144, 1e-8)
    assert s.jacobi.iterates == 33 and s.plain.iterates > s.n and s.plain.converged and s.jacobi.converged
    assert s.kappa_jacobi == pytest.approx(s.sides[SIDES.index(12)][3]) and s.kappa > 1e4
    assert s.jacobi.error < 1e-5 and s.plain.error < 1e-3
    assert lab.press("right", s, settings)["m"] == 13
    assert lab.press("left", lab.state(settings | {"m": 4}), settings | {"m": 4})["m"] == 4
    plain = lab.state(settings | {"scale": 0})
    assert plain.plain.iterates == plain.jacobi.iterates and plain.kappa == pytest.approx(plain.kappa_jacobi)
    assert "M = 4 I" in lab.note(plain) and f"{s.plain.iterates} iterations" in lab.note(s)
    metrics = {m.title: m for m in lab.metrics(s)}
    assert metrics["Iterations, Jacobi"].value == "33" and metrics["n"].value == "144"

@pytest.mark.parametrize("width", (13.4, 7.0))
def test_the_convergence_draws_wide_and_narrow(width):
    lab = lab_for(KEY)
    fig = figure(width, 4.7 if width > 8 else 8.2)
    for settings in ({}, {"scale": 0, "m": 4, "tol": 1e-12}, {"tol": 1e-4}, {"scale": 1, "m": 16}):
        lab.draw(fig, lab.state(lab.settings() | settings), None)
        assert len(fig.axes) == 2

def test_both_laboratories_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings = cg_case(cg=3)
    s = lab.state(settings)
    assert lab.naming("next", lab.state(settings | {"cg": 0})) == "Primeiro passo" and "25 passos" in lab.note(s)
    lab = lab_for(KEY)
    s = lab.state(lab.settings())
    assert [m.title for m in lab.metrics(s)][-2:] == ["Iterações, M = I", "Iterações, Jacobi"]

# ------------------------------------------------------------------------------ the window
@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w.select_chapter(3)
    w.show()
    yield w
    discard(w)

def test_the_fourth_method_opens_the_convergence_apart_and_its_own_code(window, qt_app):
    from numerical_fundamentals.gui.lab_window import LabWindow
    view = window.page_view.labs["linear.overview"]
    view.choose("stage", "methods")
    button = view.action_buttons["cg_convergence"]
    for method, offered in (("lu", False), ("cholesky", False), ("cg", True)):
        view.choose("method", method)
        qt_app.processEvents()
        assert button.isVisibleTo(window) == offered, method
    view.act("why")
    qt_app.processEvents()
    assert window.code_panel.reading.key == "cg" and not window.apart                 # the code, not the window
    before = dict(view.settings)
    view.act("cg_convergence")
    qt_app.processEvents()
    opened = window.apart.get("cg_convergence")
    assert isinstance(opened, LabWindow) and opened.request == "cg_convergence" and opened.isVisible()
    assert view.settings == before
    opened.view.choose("scale", 0)
    assert opened.code_panel.isHidden()
    opened.view.action_buttons["why"].click()                                  # "View code", pressed as the reader does
    qt_app.processEvents()
    assert not opened.code_panel.isHidden() and opened.code_panel.reading.key == "cg" and opened.view.settings["scale"] == 0
    window.set_language("pt_BR")
    qt_app.processEvents()
    again = window.apart.get("cg_convergence")
    assert again is not opened and again.view.settings["scale"] == 0
    assert again.windowTitle() == "Gradiente conjugado: convergência e pré-condicionamento"
    window.set_language("en")
