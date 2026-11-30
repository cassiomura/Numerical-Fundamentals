# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_labs_linear_fill.py
# ==============================================================================
"""The fill-in laboratory of chapter 1 (explorers/linear_systems_fill.py) and the cores it runs: the numbering of the
unknowns (P A P^T), the profile, the fill-in of A = L L^T and the reverse Cuthill-McKee ordering. The pattern of every
factor is checked against an independent symbolic elimination (the graph rule: eliminating an unknown links the
neighbours it still has), so that no fill-in is missed or invented by a cancellation. Then the window: the command of
the Cholesky case opens the laboratory in a window of its own, which keeps its state across languages."""
import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .conftest import discard
from numerical_fundamentals import i18n, linear_systems
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.linear_systems_fill import (MATRICES, MATRIX, ORDERS, SHUFFLED, arrow_matrix,
                                                                  grid_matrix, numbering)

KEY = "linear.fill_in"
EXPECTED_FILL = {("arrow", "natural"): 6, ("arrow", "reversed"): 0, ("arrow", "shuffled"): 1, ("arrow", "rcm"): 0,
                 ("grid", "natural"): 27, ("grid", "reversed"): 27, ("grid", "shuffled"): 35, ("grid", "rcm"): 22}

def figure(width: float = 13.4, height: float = 4.7) -> Figure:
    result = Figure(figsize=(width, height), dpi=100)
    FigureCanvasAgg(result)
    return result

def symbolic_pattern(A) -> set[tuple[int, int]]:
    """The non-zeros of L below the diagonal predicted from the pattern of A alone (elimination on the graph)."""
    n = len(A)
    neighbours = {i: {j for j in range(n) if j != i and A[i, j] != 0} for i in range(n)}
    pattern = set()
    for k in range(n):
        later = {j for j in neighbours[k] if j > k}
        pattern |= {(i, k) for i in later}
        for i in later:
            neighbours[i] |= later - {i}
    return pattern

def every_case():
    for matrix in MATRICES:
        A0 = MATRIX[matrix]()
        for order in ORDERS:
            yield matrix, order, linear_systems.reordered(A0, numbering(matrix, order, A0))

# ------------------------------------------------------------------------------ the cores
def test_reordering_is_p_a_p_transpose_and_keeps_the_solution():
    A = grid_matrix()
    order = list(SHUFFLED["grid"])
    P = np.eye(len(A))[order]
    B = linear_systems.reordered(A, order)
    assert np.array_equal(B, P @ A @ P.T)
    b = np.arange(1.0, len(A) + 1.0)
    x = linear_systems.cholesky_solve(linear_systems.cholesky(A), b)
    y = linear_systems.cholesky_solve(linear_systems.cholesky(B), P @ b)
    assert np.allclose(y, P @ x, rtol=1e-13, atol=1e-13)

def test_the_profile_and_the_fill_in_of_the_arrow():
    A = arrow_matrix()
    first = linear_systems.reordered(A, range(5))
    last = linear_systems.reordered(A, range(4, -1, -1))
    assert linear_systems.envelope(first) == [0, 0, 0, 0, 0]
    assert linear_systems.envelope(last) == [0, 1, 2, 3, 0]
    assert linear_systems.fill_in(first, linear_systems.cholesky(first)) == [(i, j) for i in range(5) for j in range(1, i)]
    assert linear_systems.fill_in(last, linear_systems.cholesky(last)) == []

@pytest.mark.parametrize("matrix, order, A", list(every_case()), ids=lambda v: v if isinstance(v, str) else "")
def test_the_factor_has_the_predicted_pattern_inside_the_profile(matrix, order, A):
    L = linear_systems.cholesky(A)
    assert np.allclose(L, np.linalg.cholesky(A), rtol=1e-13, atol=1e-14)
    below = {(i, j) for i in range(len(A)) for j in range(i) if L[i, j] != 0}
    assert below == symbolic_pattern(A)                                     # no cancellation hides or invents a fill-in
    first = linear_systems.envelope(A)
    assert all(j >= first[i] for i, j in below)                             # the profile holds every non-zero of L
    fill = linear_systems.fill_in(A, L)
    assert len(fill) == EXPECTED_FILL[(matrix, order)]
    assert all(A[i, j] == 0 and L[i, j] != 0 for i, j in fill)

def test_reverse_cuthill_mckee_reads_only_the_pattern_and_narrows_the_grid():
    A = grid_matrix()
    order = linear_systems.reverse_cuthill_mckee(A)
    assert sorted(order) == list(range(16))
    scaled = np.where(A != 0, 7.0 * A + 30.0 * np.eye(16), 0.0)            # other values, the same pattern
    assert linear_systems.reverse_cuthill_mckee(scaled) == order
    def profile(B):
        return sum(i - f + 1 for i, f in enumerate(linear_systems.envelope(B)))
    assert profile(linear_systems.reordered(A, order)) == 62 < profile(A) == 67
    two = np.zeros((4, 4))                                                  # two parts not linked: both are numbered
    two[:2, :2] = two[2:, 2:] = [[2.0, -1.0], [-1.0, 2.0]]
    assert sorted(linear_systems.reverse_cuthill_mckee(two)) == [0, 1, 2, 3]

def test_the_fixed_shuffles_are_numberings():
    for matrix, order in SHUFFLED.items():
        assert sorted(order) == list(range(len(MATRIX[matrix]())))

# ------------------------------------------------------------------------------ the laboratory
def test_the_laboratory_opens_on_the_arrow_before_any_column():
    lab = lab_for(KEY)
    s = lab.state(lab.settings())
    assert (s.matrix, s.order_key, s.step, s.n) == ("arrow", "natural", 0, 5)
    assert s.fill_now == () and np.array_equal(s.L, linear_systems.cholesky(s.A))
    assert lab.naming("next", s) == "Compute column 1"

@pytest.mark.parametrize("matrix, order", sorted(EXPECTED_FILL))
def test_the_columns_reveal_the_fill_in_of_the_core(matrix, order):
    lab = lab_for(KEY)
    settings = lab.settings() | {"matrix": matrix, "order": order}
    s = lab.state(settings)
    seen = []
    while not s.done:
        settings = lab.act("next", s, settings)
        s = lab.state(settings)
        assert all(j < s.step for _i, j in s.fill_now)
        seen.append(len(s.fill_now))
    assert seen == sorted(seen) and seen[-1] == EXPECTED_FILL[(matrix, order)] == len(s.fill)
    assert s.outside == 0 and s.check < 1e-14
    assert lab.naming("next", s) == "L complete" and not lab.enabled("next", s)
    assert lab.rewind("run", s, settings)["step"] == 0                       # "Factor again"
    metrics = {m.title: m for m in lab.metrics(s)}
    assert metrics["Fill-in"].value == str(len(s.fill)) and metrics["Fill-in"].detail == "0 outside the profile"
    assert metrics["Profile"].value == f"{s.profile} of {s.n * (s.n + 1) // 2}"

def test_a_new_matrix_or_numbering_starts_again():
    lab = lab_for(KEY)
    settings = lab.settings() | {"step": 3}
    assert lab.adjust(settings | {"order": "rcm"}, "order", "natural")["step"] == 0

def test_an_entry_of_l_under_the_mouse_says_where_it_came_from():
    lab = lab_for(KEY)
    settings = lab.settings() | {"step": 5}
    s = lab.state(settings)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[2]
    x, y = ax.transData.transform((2, 4))                                   # l_53: a fill-in of the arrow numbered naturally
    found = lab.hit(fig, s, MouseEvent("motion_notify_event", fig.canvas, x, y))
    assert found == ("L", 4, 2)
    value = f"{s.L[4, 2]:.3g}".replace("-", "−")
    assert lab.entry_text(s, 4, 2) == f"l₅₃ = {value}: fill-in. a₅₃ = 0, but l₅₁ l₃₁ + l₅₂ l₃₂ ≠ 0"
    assert lab.entry_text(s, 4, 0) == "l₅₁ = 0.5, where a₅₁ = 1"
    early = lab.state(settings | {"step": 2})                               # column 3 not computed yet: nothing to read
    assert lab.hit(fig, early, MouseEvent("motion_notify_event", fig.canvas, x, y)) is None
    grid = lab.state(settings | {"matrix": "grid", "step": 16})
    assert lab.entry_text(grid, 9, 5).startswith("l₁₀,₆ = ")                 # two-digit indices keep a comma

@pytest.mark.parametrize("width", (13.4, 7.0))
def test_every_state_draws_wide_and_narrow(width):
    lab = lab_for(KEY)
    fig = figure(width, 4.7 if width > 8 else 7.8)
    for matrix in MATRICES:
        for order in ORDERS:
            for step in (0, 3, 99):
                s = lab.state(lab.settings() | {"matrix": matrix, "order": order, "step": step})
                lab.draw(fig, s, ("L", s.n - 1, 0) if step else None)
                assert len(fig.axes) == 3

def test_the_end_notes_tell_the_arrow_apart_and_speak_portuguese():
    lab = lab_for(KEY)
    full = lab.state(lab.settings() | {"step": 5})
    empty = lab.state(lab.settings() | {"order": "reversed", "step": 5})
    assert lab.note(full).startswith("Unknown 1 is linked to all the others")
    assert lab.note(empty).startswith("With the linked unknown numbered last")
    assert "6 fill-in entries" in lab.note(full) and "0 fill-in entries" in lab.note(empty)
    i18n.set_language("pt_BR")
    lab = lab_for(KEY)
    s = lab.state(lab.settings() | {"matrix": "grid", "step": 16})
    assert lab.note(s).startswith("27 entradas de fill-in, todas dentro do perfil (67 entradas)")
    assert lab.naming("next", s) == "L completa"
    assert [m.title for m in lab.metrics(s)][:3] == ["Não nulos de A", "Não nulos de L", "Fill-in"]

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

def cholesky_case(window):
    view = window.page_view.labs["linear.overview"]
    view.choose("stage", "methods")
    return view

def test_only_the_cholesky_case_offers_the_fill_in_laboratory(window, qt_app):
    view = cholesky_case(window)
    button = view.action_buttons["fill_in"]
    for method, offered in (("elimination", False), ("lu", False), ("cholesky", True)):
        view.choose("method", method)
        qt_app.processEvents()
        assert button.isVisibleTo(window) == offered, method
    view.choose("stage", "assess")
    qt_app.processEvents()
    assert not button.isVisibleTo(window)

def test_the_command_opens_one_window_of_its_own(window, qt_app):
    from numerical_fundamentals.gui.lab_window import LabWindow
    view = cholesky_case(window)
    view.choose("method", "cholesky")
    before = dict(view.settings)
    view.act("fill_in")
    qt_app.processEvents()
    opened = window.apart.get("fill_in")
    assert isinstance(opened, LabWindow) and opened.request == "fill_in" and opened.isWindow() and opened.isVisible()
    assert view.settings == before and window.code_panel.isHidden()          # the Overview is left as it was
    view.act("fill_in")
    assert window.apart.get("fill_in") is opened                                  # raised, never a second one
    opened.view.choose("matrix", "grid")
    opened.view.act("next")
    assert opened.code_panel.isHidden()
    opened.view.action_buttons["why"].click()                                  # "View code", pressed as the reader does
    qt_app.processEvents()
    assert not opened.code_panel.isHidden() and opened.code_panel.reading.key == "fill_in"
    assert opened.view.settings["step"] == 1                                # the code leaves the laboratory as it was

def test_the_window_comes_back_in_the_other_language_with_its_state(window, qt_app):
    from PySide6.QtWidgets import QLabel
    view = cholesky_case(window)
    view.choose("method", "cholesky")
    window.show_apart("fill_in")
    window.apart.get("fill_in").view.choose("order", "rcm")
    window.set_language("pt_BR")
    qt_app.processEvents()
    again = window.apart.get("fill_in")
    assert again.view.settings["order"] == "rcm"
    assert again.windowTitle() == "Fill-in e reordenação"
    assert "Fill-in e reordenação" in [label.text() for label in again.findChildren(QLabel)]
    again.close()
    qt_app.processEvents()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert window.apart.get("fill_in") is None                                    # closed by the reader: forgotten
    window.set_language("en")

def test_the_fill_in_window_closes_with_the_main_window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w.select_chapter(3)
    w.show()
    w.show_apart("fill_in")
    opened = w.apart.get("fill_in")
    w.close()
    assert not opened.isVisible()
    discard(w)
