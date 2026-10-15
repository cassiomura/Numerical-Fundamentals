# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_labs_linear.py
# ==============================================================================
"""The redesigned Linear systems chapter (the app's chapter 1), without Qt: its laboratories run the readable cores,
keep a factorization while the matrix stays the same, show every frame of an elimination as a real equivalent system,
check the perturbed solutions against the closed forms of the family A(eps), and every number its pages quote is the
computed one. The generic checks of every lab and page are in tests/test_labs.py."""
import math

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals import i18n, linear_systems
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.linear_systems import (B_VALUES, ENTRIES, EPSILONS, FRAMES, REFERENCE, Factors,
                                                             equation_text, family, fitted_zoom, inside, line_ends, lu_factors,
                                                             measured, num, percent, quality, standard_window)
from numerical_fundamentals.explorers.linear_systems_fea import LOADS, statics, stiffness, system
from numerical_fundamentals.explorers.linear_systems_pages import (ANGLES, CHOLESKY_EXAMPLES, DELTA, HILBERT_SIZES,
                                                                   cholesky_progress, events, hilbert, hilbert_run, packed_factors,
                                                                   unpivoted_factors)
from numerical_fundamentals.gui.chapter_pages import page_texts
from numerical_fundamentals.gui.pages_linear_systems import LINEAR_SYSTEMS
from numerical_fundamentals.palette import RED

def figure(width: float = 10.9, height: float = 3.4) -> Figure:
    result = Figure(figsize=(width, height), dpi=100)
    FigureCanvasAgg(result)
    return result

def state(key: str, **changes):
    lab = lab_for(key)
    settings = lab.settings() | changes
    return lab, settings, lab.state(settings)

def pointer(fig, ax, x: float, y: float, dx: float = 0.0, dy: float = 0.0) -> MouseEvent:
    px, py = ax.transData.transform((x, y))
    return MouseEvent("motion_notify_event", fig.canvas, px + dx, py + dy)

def page_text() -> str:
    """Retained internal page data: its quoted numerical examples still agree with the cores."""
    return " ".join(text for text, _required in page_texts(LINEAR_SYSTEMS).values())

def frames(lab, settings: dict) -> list:
    """Every frame from these settings to the end of the step under way."""
    shown = []
    for _ in range(40):
        settings = lab.advance(lab.state(settings), settings)
        if settings is None:
            break
        shown.append((dict(settings), lab.state(settings)))
        if lab.at_rest(settings):
            break
    return shown

# ------------------------------------------------------------------------------ stage 1: understand the system
def test_the_laboratory_opens_on_the_system_of_the_guide():
    lab, settings, s = state("linear.overview")
    assert s.stage == "understand" and s.A.tolist() == [[1.0, 0.5], [0.5, 1.0]] and s.b.tolist() == [1.5, 1.5]
    assert s.x.tolist() == [1.0, 1.0] and s.x.tolist() == linear_systems.gaussian_elimination(s.A, s.b).tolist()
    assert [c.key for c in lab.controls if lab.shown(c, settings)] == ["stage", "b1", "b2"]     # only this stage's controls
    assert [a.key for a in lab.actions if lab.offered(a.key, settings)] == ["restore", "why"]
    assert lab.note(s) == "The crossing of the lines is the solution of the system." and lab.lead(s).startswith("What does solving mean?")
    assert lab.metrics(s) == []                                         # the solution is on the plot and in the panel
    fig = figure()
    lab.draw(fig, s, None)
    assert any(text.get_text() == "x = 1,   y = 1" for text in fig.axes[1].texts)
    assert any(text.get_text() == "(1, 1)" for text in fig.axes[0].texts)
    assert linear_systems.condition_number(s.A) == pytest.approx(3.0, rel=1e-12)

def test_dragging_a_line_changes_its_right_hand_side_and_nothing_else():
    lab, settings, s = state("linear.overview")
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    on_first = pointer(fig, ax, 0.5, 2.0, dx=3)                         # x + 0.5 y = 1.5 passes through (0.5, 2)
    assert lab.hit(fig, s, on_first) == ("drag", 0) and lab.grabbable(("drag", 0))
    assert lab.hit(fig, s, pointer(fig, ax, 2.0, 2.0)) is None
    handle = lab.grab(fig, s, on_first)
    assert handle[:2] == ("drag", 0)
    moved = lab.drag(fig, s, handle, pointer(fig, ax, 1.0, 2.0, dx=3), settings)      # half a unit to the right: b1 + 0.5
    assert moved["b1"] == 2.0 and moved["b2"] == 1.5                    # the pointer keeps its distance: no jump
    t = lab.state(moved)
    assert t.A.tolist() == s.A.tolist() and t.b.tolist() == [2.0, 1.5]  # the line shifted, its slope did not change
    assert t.x == pytest.approx(np.linalg.solve(t.A, t.b), abs=1e-15)
    other = figure()
    lab.draw(other, t, None)
    assert any(text.get_text() == "x = 1.667,   y = 0.6667" for text in other.axes[1].texts)
    assert lab.drag(fig, s, handle, pointer(fig, ax, 0.5, 2.0, dx=3), settings) is None     # not moved: nothing to do
    far = lab.drag(fig, s, handle, pointer(fig, ax, 2.4, 2.4), settings)
    assert far["b1"] == B_VALUES[-1]                                    # held at the slider's end
    assert lab.press("right", s, settings)["b1"] == 1.55 and lab.press("down", s, settings)["b2"] == 1.45

def test_the_lines_drawn_are_the_equations():
    lab, _settings, s = state("linear.overview", b1=2.0, b2=1.0)
    fig = figure()
    lab.draw(fig, s, None)
    lines = [line for line in fig.axes[0].get_lines() if len(line.get_xdata()) == 2 and line.get_linewidth() >= 2.4]
    assert len(lines) == 2
    for line, (a1, a2), c in zip(lines, s.A, s.b, strict=True):
        for x, y in zip(line.get_xdata(), line.get_ydata(), strict=True):
            assert a1 * x + a2 * y == pytest.approx(c, abs=1e-12)
    assert line_ends(0.0, 0.0, 1.0, s.window) is None
    assert line_ends(1.0, 0.0, 9.0, s.window) is None                   # a vertical line beyond the window
    away = lab.state(lab.settings() | {"b1": 3.0, "b2": 0.0})           # x = (4, −2): said on the plot, not clipped in silence
    assert lab.outside(away) == "The solution (4, −2) is outside the window" and lab.outside(s) == ""
    lab.draw(fig, away, None)
    assert any(text.get_text() == "▲  " + lab.outside(away) for text in fig.axes[0].texts)

def test_matrix_is_always_visible_without_data_or_quality_controls():
    lab = lab_for("linear.overview")
    assert not {"data", "quality"} & {a.key for a in lab.actions}
    assert not {"data", "quality"} & lab.settings().keys()
    for changes in ({}, {"stage": "methods", "method": "elimination"},
                    {"stage": "methods", "method": "lu"}, {"stage": "methods", "method": "cholesky"},
                    {"stage": "assess"}):
        s = lab.state(lab.settings() | changes)
        fig = figure()
        lab.draw(fig, s, None)
        assert "A" in {key[0] for key in lab.sheet.cells}
    zero = lab.state(lab.settings() | {"b1": 0.0, "b2": 0.0})
    assert zero.x.tolist() == [0.0, 0.0]

def test_conditioning_labels_and_measures_are_prominent_beside_the_graph():
    lab, _settings, s = state("linear.overview", stage="assess", eps=0.01, delta=1e-3)
    assert lab.controls[0].names[-1] == "Conditioning"
    assert next(c for c in lab.controls if c.key == "eps").label == "Matrix parameter ε"
    assert next(c for c in lab.controls if c.key == "delta").label == "Relative perturbation of b, δ"
    fig = figure()
    lab.draw(fig, s, None)
    texts = [artist.get_text() for artist in fig.axes[1].texts]
    for metric in lab.metrics(s):
        assert metric.title in texts and metric.value in texts
    assert any("largest amplification" in text for text in texts)

@pytest.mark.parametrize("language", ("en", "pt_BR"))
@pytest.mark.parametrize("width", (600, 820, 1100))
def test_conditioning_panel_fits_the_lab_at_its_declared_height(language, width):
    i18n.set_language(language)
    lab, _settings, s = state("linear.overview", stage="assess", eps=1e-4, delta=5e-2)
    fig = figure(width / 100, lab.height_for(width) / 100)
    lab.draw(fig, s, None)
    fig.canvas.draw()
    panel = fig.axes[1]
    bounds = panel.get_window_extent()
    renderer = fig.canvas.get_renderer()
    for title, value in zip(panel.texts[:6:2], panel.texts[1:6:2], strict=True):
        assert title.get_window_extent(renderer).x1 + 6 <= value.get_window_extent(renderer).x0
    for artist in panel.texts:
        extent = artist.get_window_extent(renderer)
        assert extent.x0 >= bounds.x0 - 2 and extent.x1 <= bounds.x1 + 2, artist.get_text()
        assert extent.y0 >= bounds.y0 - 2 and extent.y1 <= bounds.y1 + 2, artist.get_text()

def test_the_scaled_residual_names_its_zero_cases():
    assert measured(0.0, 0.0) == (0.0, "zero") and measured(1e-3, 0.0) == (None, "undefined") and measured(1.0, 4.0) == (0.25, "value")
    A, b = np.array([[1.0, 0.99], [0.99, 1.0]]), np.array([1.99, 1.99])
    x = np.array([2.0, 0.0])
    assert quality(A, x, b) == (linear_systems.scaled_residual(A, x, b), "value")
    assert quality(np.zeros((2, 2)), np.zeros(2), np.zeros(2)) == (0.0, "zero")

# ------------------------------------------------------------------------------ stage 2: elimination
def test_every_frame_of_the_elimination_is_a_real_equivalent_system():
    lab, settings, s = state("linear.overview", stage="methods")
    assert s.method == "elimination" and s.multiplier == 0.5 and lab.naming("next", s) == "Eliminate x from E₂"
    played = frames(lab, settings)
    assert [t.phase for _settings, t in played] == list(range(1, FRAMES)) + [0] and played[-1][1].step == 1
    e1, e2 = np.array([1.0, 0.5, 1.5]), np.array([0.5, 1.0, 1.5])
    for k, (_settings, t) in enumerate(played[:-1], start=1):
        alpha = 0.5 * k / FRAMES
        assert t.alpha == alpha and t.rows[0].tolist() == e1.tolist()
        assert t.rows[1].tolist() == (e2 - alpha * e1).tolist()                 # E2(t) = E2 − α(t) E1, computed
        assert t.crossing == pytest.approx([1.0, 1.0], abs=1e-14)                # the crossing does not move
        assert t.start.tolist() == e2.tolist()
    final = played[-1][1]
    core = linear_systems.triangularize(final.A, final.b, "partial")[0]
    assert final.rows.tolist() == [[1.0, 0.5, 1.5], [0.0, 0.75, 0.75]] and final.rows[1, 1:].tolist() == core[1, 1:].tolist()
    assert equation_text(*final.rows[1]) == "0.75y = 0.75" and lab.note(final).startswith("The system changes its form")

def test_elimination_goes_on_one_action_at_a_time():
    lab, settings, _s = state("linear.overview", stage="methods", elim=1)
    labels = []
    for _step in range(2):
        labels.append(lab.naming("next", lab.state(settings)))
        (settings, s), = frames(lab, settings)
    assert labels == ["Identify y", "Substitute into E₁"] and s.step == 3 and s.ended
    assert s.solution.tolist() == [1.0, 1.0] and not lab.enabled("next", s) and lab.advance(s, settings) is None
    assert [m.value for m in lab.metrics(s)] == ["0.75y = 0.75", "1", "1"]
    assert lab.press("left", s, settings)["elim"] == 2 and lab.press("right", lab.state(settings | {"elim": 0}), settings | {"elim": 0})["elim"] == 1
    assert lab.press("left", lab.state(settings | {"elim": 0, "phase": 5}), settings | {"elim": 0, "phase": 5}) == settings | {"elim": 0, "phase": 0}
    restored = lab.act("restore", s, settings | {"b1": 2.0})
    assert (restored["elim"], restored["b1"], restored["b2"]) == (0, 1.5, 1.5) and restored["stage"] == "methods"

def test_elimination_works_on_the_system_the_reader_left():
    lab, _settings, s = state("linear.overview", stage="methods", b1=2.0, b2=0.5, elim=3)
    assert s.solution == pytest.approx(np.linalg.solve(s.A, s.b), abs=1e-15)
    assert s.rows[1].tolist() == [0.0, 0.75, -0.5]

# ------------------------------------------------------------------------------ stage 2: LU and Cholesky
def test_lu_shows_its_factors_step_by_step():
    lab, settings, s = state("linear.overview", stage="methods", method="lu")
    assert s.L is None and s.x is None and lab.metrics(s) == [] and lab.naming("next", s) == "Factor"
    assert [c.key for c in lab.controls if lab.shown(c, settings)] == ["stage", "method"]
    assert lab.link("why", s) == "lu_factorization" and lab.offered("why", settings)
    assert lab.naming("why", s) == "How does LU work?  →" and lab.offered("why", settings | {"stage": "understand"})
    cholesky = lab.state(settings | {"method": "cholesky"})
    assert (lab.link("why", cholesky), lab.naming("why", cholesky)) == ("cholesky", "How does Cholesky work?  →")
    labels = []
    for step in (1, 2, 3):
        (settings, s), = frames(lab, settings)
        labels.append(lab.naming("next", s))
        assert s.step == step
        if step == 1:
            assert s.P.tolist() == [[1, 0], [0, 1]] and s.L.tolist() == [[1, 0], [0.5, 1]] and s.U.tolist() == [[1, 0.5], [0, 0.75]]
            assert np.array_equal(s.P @ s.A, s.L @ s.U) and s.y is None and "P records the row exchanges" in lab.note(s)
        if step == 2:
            assert s.y.tolist() == [1.5, 0.75] and s.x is None
    assert labels == ["Solve Ly = Pb", "Solve Ux = y", "Solve Ux = y"] and s.x.tolist() == [1.0, 1.0] and s.ended
    assert [c.key for c in lab.controls if lab.shown(c, settings)] == ["stage", "method", "b1", "b2"]    # now b may change
    assert [m.value for m in lab.metrics(s)] == ["1", "1"] and not lab.offered("next", settings)    # nothing left to do

def test_a_new_right_hand_side_reuses_the_factors(monkeypatch):
    calls = {"factor": 0, "forward": 0}
    factor, forward = linear_systems.lu_decomposition, linear_systems.forward_substitution

    def counted_factor(A):
        calls["factor"] += 1
        return factor(A)

    def counted_forward(L, b):
        calls["forward"] += 1
        return forward(L, b)
    monkeypatch.setattr(linear_systems, "lu_decomposition", counted_factor)
    monkeypatch.setattr(linear_systems, "forward_substitution", counted_forward)
    lab = lab_for("linear.overview")                                         # built after the patch: it holds the counted core
    settings = lab.settings() | {"stage": "methods", "method": "lu", "lu": 3}
    s = lab.state(settings)
    for b1 in (1.6, 1.7, 1.8, 1.9, 2.0):
        settings = lab.adjust(settings | {"b1": b1}, "b1", settings["b1"])
        s = lab.state(settings)
        lab.state(settings)                                                  # drawn again: nothing is computed again
        assert s.x == pytest.approx(np.linalg.solve(s.A, s.b), abs=1e-15)
    assert calls == {"factor": 1, "forward": 6}                              # one factorization, six pairs of substitutions
    assert (s.factorizations, s.solved) == (1, 6) and [m.value for m in lab.metrics(s)][:2] == ["1", "6"]
    assert lab.note(s).startswith("Same matrix. Same factors. New solution.") and "takes new triangular substitutions" in lab.note(s)
    fig = figure()
    lab.draw(fig, s, None)
    assert any(text.get_text() == "Factorization available — reused" for text in fig.axes[1].texts)
    restored = lab.act("restore", s, settings)
    assert lab.state(restored).factorizations == 0 and restored["lu"] == 0

def test_another_matrix_discards_the_factors():
    keeper = lu_factors()
    A = family(0.5)
    first = keeper.of(A)
    assert keeper.of(A.copy()) is first and keeper.factorizations == 1       # the same matrix: the same factors
    keeper.solve(A, [1.5, 1.5])
    keeper.solve(A, [2.0, 1.5])
    keeper.solve(A, [2.0, 1.5])
    assert keeper.solved == 2
    second = keeper.of(family(0.01))
    assert second is not first and keeper.factorizations == 2 and keeper.solved == 0     # another matrix: factored again
    assert np.array_equal(second[1] @ second[2], second[0] @ family(0.01))
    keeper.forget()
    assert keeper.factors is None and keeper.factorizations == 0
    counted = Factors(lambda M: M * 2, lambda factors, b: (b, b))
    counted.of(np.eye(2))
    counted.of(np.eye(3))                                                    # another size is another matrix
    assert counted.factorizations == 2

def test_cholesky_builds_one_factor_and_its_mirror():
    lab, settings, s = state("linear.overview", stage="methods", method="cholesky")
    assert s.L is None and lab.lead(s).endswith("Cholesky requires a real, symmetric, positive definite matrix.")
    assert "Symmetry alone is not enough" in lab.note(s)
    fig = figure()
    lab.draw(fig, s, None)
    assert sum(1 for patch in fig.axes[1].patches) == 2                      # the symmetric pair of A, highlighted
    played = frames(lab, settings)
    assert [(t.step, t.phase) for _settings, t in played] == [(0, 1), (0, 2), (0, 3), (1, 0)]
    assert lab.frame_time(settings) > 10 * lab.frame_time(settings | {"method": "elimination"})     # entries are read, not watched
    settings, s = played[-1]
    assert s.L.tolist() == [[1.0, 0.0], [0.5, math.sqrt(0.75)]] and np.array_equal(s.U, s.L.T)
    assert np.allclose(s.L @ s.L.T, s.A, rtol=0, atol=1e-15)
    for k, (_settings, t) in enumerate(played[:3], start=1):                 # one entry more per frame
        lab.draw(fig, t, None)
        entries = [text.get_text() for text in fig.axes[1].texts]
        assert entries.count("·") == len(ENTRIES) - k
    lab.draw(fig, s, ("L", 1, 0))                                            # the entry under the mouse and its mirror
    marked = [patch for patch in fig.axes[1].patches]
    assert len(marked) == 2
    assert lab.sheet.cells[("Lt", 0, 1)] is not None and lab.hit(fig, s, None) is None
    cell = lab.sheet.cells[("L", 1, 0)]
    over = MouseEvent("motion_notify_event", fig.canvas, *fig.axes[1].transData.transform(cell))
    assert lab.hit(fig, s, over) == ("L", 1, 0)

def test_lu_and_cholesky_agree_on_the_same_system():
    lab = lab_for("linear.overview")
    base = lab.settings() | {"stage": "methods", "lu": 3, "chol": 3}
    for b1, b2 in ((1.5, 1.5), (2.0, 0.5), (0.0, 3.0), (0.05, 2.95)):
        by_lu = lab.state(base | {"method": "lu", "b1": b1, "b2": b2})
        by_cholesky = lab.state(base | {"method": "cholesky", "b1": b1, "b2": b2})
        assert by_lu.b.tolist() == by_cholesky.b.tolist() and by_lu.A.tolist() == by_cholesky.A.tolist()
        assert by_cholesky.x == pytest.approx(by_lu.x, rel=1e-15, abs=1e-15)
        assert by_lu.x == pytest.approx(np.linalg.solve(by_lu.A, by_lu.b), abs=1e-15)
    assert lab.cholesky.factorizations == 1 and lab.lu.factorizations == 1 and lab.cholesky.solved == 4

# ------------------------------------------------------------------------------ stage 3: assess the solution
def test_the_controlled_experiment_of_the_guide():
    lab, settings, s = state("linear.overview", stage="assess", eps=0.01, delta=1e-3)
    assert s.kappa == pytest.approx(199.0, rel=1e-9) and s.kappa == linear_systems.condition_number(s.A)
    assert s.b == pytest.approx([1.99, 1.99], abs=1e-15) and s.db == pytest.approx([0.00199, -0.00199], abs=1e-15)
    assert s.data_change == pytest.approx(1e-3, rel=1e-12) and s.solution_change == pytest.approx(0.199, rel=1e-9)
    assert s.x == pytest.approx([1.0, 1.0], abs=1e-13) and s.x_tilde == pytest.approx([1.199, 0.801], abs=1e-11)
    assert s.x_tilde == pytest.approx(np.linalg.solve(s.A, s.b + s.db), abs=1e-12)      # solved, not copied from the formula
    assert 0 < s.error < 1e-12                                                          # the closed form only checks it
    assert [m.value for m in lab.metrics(s)] == ["0.1%", "19.9%", "199"]
    assert "0.1% in b became 19.9% in x" in lab.note(s) and "does not mean that the method failed" in lab.note(s)
    assert lab.lead(s) == "How much can a small change in the data alter the solution?"
    assert "solved numerically" in lab.caption(s) and "not a general measure of conditioning" in lab.controls[4].tip
    fig = figure()
    lab.draw(fig, s, None)
    words = " ".join(text.get_text() for text in fig.axes[1].texts)
    assert "Known reference" in words and "x* = (1, 1)" in words and "amplification in this family" in words
    assert [text.get_text() for text in fig.axes[0].get_legend().get_texts()] == ["E₁", "E₂", "perturbed system"]

def test_the_closed_forms_of_the_family_check_the_solver_everywhere():
    lab = lab_for("linear.overview")
    base = lab.settings() | {"stage": "assess"}
    for eps in EPSILONS:
        for delta in (0.0, 1e-4, 1e-3, 5e-2):
            s = lab.state(base | {"eps": eps, "delta": delta})
            kappa = (2 - eps) / eps
            assert s.kappa == pytest.approx(kappa, rel=1e-7)
            assert s.data_change == pytest.approx(delta, rel=1e-12, abs=0)
            assert s.x_tilde == pytest.approx([1 + delta * kappa, 1 - delta * kappa], rel=1e-9, abs=1e-9)
            assert s.solution_change == pytest.approx(delta * kappa, rel=1e-8, abs=1e-12)
    assert lab.solver.factorizations == len(EPSILONS)              # delta changes only b: one factorization per matrix
    assert 0.5 in EPSILONS and 0.01 in EPSILONS and EPSILONS[0] == 1e-4 and EPSILONS[-1] == 1.0

def test_the_presets_and_the_restore_of_the_third_stage():
    lab, settings, s = state("linear.overview", stage="assess")
    assert (s.eps, s.delta) == (0.5, 1e-3) and [m.value for m in lab.metrics(s)] == ["0.1%", "0.3%", "3"]
    assert "not very sensitive" in lab.note(s)
    assert [a.key for a in lab.actions if lab.offered(a.key, settings)] == ["less", "more", "restore", "fit", "why"]
    assert (lab.link("why", s), lab.naming("why", s)) == ("conditioning", "Understand conditioning  →")
    more = lab.act("more", s, settings)
    assert more["eps"] == 0.01 and lab.act("less", lab.state(more), more)["eps"] == 0.5
    assert lab.press("left", s, settings)["eps"] == 0.3 * 1 or lab.press("left", s, settings)["eps"] == pytest.approx(0.3)
    assert lab.press("up", s, settings)["delta"] == 2e-3
    changed = more | {"delta": 1e-2, "fit": True, "quality": True, "b1": 2.0, "lu": 3}
    restored = lab.act("restore", lab.state(changed), changed)
    assert (restored["eps"], restored["delta"], restored["fit"]) == (0.5, 1e-3, False)
    assert (restored["b1"], restored["lu"]) == (2.0, 3)                 # the other stages keep their state
    quiet = lab.state(settings | {"delta": 0.0})
    assert lab.metrics(quiet)[1].value == "0%" and "up to rounding" in lab.note(quiet)

def test_the_window_stays_until_the_reader_fits_it_to_the_solution():
    lab, settings, s = state("linear.overview", stage="assess", eps=0.01, delta=1e-2)
    assert s.window == standard_window() and not inside(s.x_tilde, s.window)
    assert lab.outside(s) == "x̃ = (2.99, −0.99) is outside the window. Use Fit to the solution." and lab.framing(s) == ""
    fig = figure()
    lab.draw(fig, s, None)
    assert any(text.get_text() == "▲  " + lab.outside(s) for text in fig.axes[0].texts)
    fitted = lab.act("fit", s, settings)
    t = lab.state(fitted)
    assert t.zoom == 0.5 and inside(t.x_tilde, t.window) and lab.outside(t) == "" and lab.framing(t) == "Window ×2 wider around x*"
    lab.draw(fig, t, None)
    assert any(text.get_text() == "Window ×2 wider around x*" for text in fig.axes[0].texts)
    centre = [(low + high) / 2 for low, high in t.window]
    assert centre == pytest.approx(REFERENCE)                           # the reference stays in the middle
    close = lab.state(fitted | {"eps": 0.5, "delta": 1e-3})             # the two solutions 0.003 apart
    assert close.zoom == 200 and inside(close.x_tilde, close.window) and lab.framing(close) == "Window ×200 closer around x*"
    assert lab.state(fitted | {"delta": 0.0}).zoom == 1 and fitted_zoom(1e9) == 0.001
    for delta in (2e-2, 5e-2):                                          # the scale changes in steps, said on the plot
        assert inside(lab.state(fitted | {"delta": delta}).x_tilde, lab.state(fitted | {"delta": delta}).window)
    assert lab.state(lab.act("fit", t, fitted)).window == standard_window()

def test_the_perturbed_lines_are_computed_and_a_pair_stands_out_under_the_mouse():
    lab, _settings, s = state("linear.overview", stage="assess", eps=0.01, delta=1e-3, fit=True)
    fig = figure()
    lab.draw(fig, s, None)
    ax = fig.axes[0]
    dashed = [line for line in ax.get_lines() if len(line.get_xdata()) == 2 and line.get_color() == RED]
    assert len(dashed) == 2
    for line, (a1, a2), c in zip(dashed, s.A, s.b + s.db, strict=True):
        for x, y in zip(line.get_xdata(), line.get_ydata(), strict=True):
            assert a1 * x + a2 * y == pytest.approx(c, abs=1e-12)
    assert s.A @ s.x_tilde == pytest.approx(s.b + s.db, abs=1e-14)
    over = pointer(fig, ax, s.x_tilde[0], s.x_tilde[1], dx=40, dy=0)
    found = lab.hit(fig, s, over)
    assert found is None or found[0] == "line"                          # never draggable here
    on_line = pointer(fig, ax, 1.0 - 0.2, 1.0 + 0.2 / 0.99)            # on E1, away from the crossing
    assert lab.hit(fig, s, on_line)[0] == "line" and not lab.grabbable(lab.hit(fig, s, on_line))
    lab.draw(fig, s, ("line", 0))
    assert max(line.get_linewidth() for line in fig.axes[0].get_lines()) == 3.2

def test_the_perturbed_solution_retains_the_actual_solver_and_analytic_check():
    lab, _settings, s = state("linear.overview", stage="assess", eps=1e-4, delta=1e-3)
    assert quality(s.A, s.x_tilde, s.b + s.db)[0] < 1e-15
    assert s.error < 1e-12


def test_the_stages_keep_each_other_s_state():
    lab = lab_for("linear.overview")
    settings = lab.settings() | {"b1": 2.0}
    for key, value in (("stage", "methods"), ("method", "lu")):
        settings = lab.adjust(settings | {key: value}, key, settings[key])
    settings = settings | {"lu": 3}
    assert lab.state(settings).b.tolist() == [2.0, 1.5]                # the system of the first stage, in the second
    away = lab.adjust(settings | {"stage": "assess"}, "stage", "methods")
    assert lab.state(away).b == pytest.approx([1.5, 1.5]) and lab.state(away | {"eps": 0.01}).A[0, 1] == 0.99
    back = lab.adjust(away | {"eps": 0.01, "stage": "methods"}, "stage", "assess")
    s = lab.state(back)
    assert (s.method, s.step, s.b.tolist(), s.A.tolist()) == ("lu", 3, [2.0, 1.5], [[1.0, 0.5], [0.5, 1.0]])
    assert lab.adjust(settings | {"phase": 4, "method": "elimination"}, "method", "lu")["phase"] == 0

def test_every_state_of_the_laboratory_draws_wide_and_narrow():
    lab = lab_for("linear.overview")
    base = lab.settings()
    choices = [base | {"data": True, "quality": True}]
    choices += [base | {"stage": "methods", "method": "elimination", "elim": step, "phase": phase}
                for step, phase in ((0, 0), (0, 5), (1, 0), (2, 0), (3, 0))]
    choices += [base | {"stage": "methods", "method": method, key: step, "phase": phase}
                for method, key in (("lu", "lu"), ("cholesky", "chol")) for step in range(4) for phase in ((0, 2) if step == 0 else (0,))]
    choices += [base | {"stage": "assess", "eps": eps, "delta": delta, "fit": fit, "quality": True}
                for eps in (1.0, 0.5, 1e-4) for delta in (0.0, 5e-2) for fit in (False, True)]
    for width, height in ((10.9, 3.4), (6.0, 6.3)):
        fig = figure(width, height)
        for settings in choices:
            s = lab.state(settings)
            lab.draw(fig, s, None)
            fig.canvas.draw()
            texts = [lab.lead(s), lab.note(s), lab.caption(s), lab.outside(s), lab.framing(s)]
            assert lab.alert(s) == "" and lab.notice(s) == ""             # both are said on the plot, beside the panel
            texts += [m.title + m.value + m.tip for m in lab.metrics(s)] + [lab.naming(a.key, s) for a in lab.actions]
            texts += [text.get_text() for ax in fig.axes for text in ax.texts]
            assert not any("[lab." in text for text in texts) and lab.lead(s)
    assert lab.height_for(600) > lab.height_for(1100)                   # the panel goes under the plot
    assert num(1e-17) == "10⁻¹⁷" and num(-0.0) == "0" and num(2.5e8) == "2.5 × 10⁸" and percent(19.9) == "1990%"

# ------------------------------------------------------------------------------ LU with pivoting
def test_the_zero_pivot_needs_the_exchange():
    lab, settings, s = state("linear.pivoting")
    assert s.A.tolist() == [[0.0, 2.0], [1.0, 3.0]] and s.b.tolist() == [2.0, 4.0]
    assert [kind for kind, _k in s.steps] == ["observe", "pivot", "swap", "eliminate", "factors", "forward", "back"]
    labels = []
    while not s.ended:
        labels.append(lab.naming("next", s))
        settings = lab.act("next", s, settings)
        s = lab.state(settings)
    assert labels == ["Choose the pivot", "Swap the rows", "Eliminate", "Identify L and U", "Solve Ly = Pb", "Solve Ux = y"]
    P, L, U = linear_systems.lu_decomposition(s.A)
    assert P.tolist() == [[0, 1], [1, 0]] and np.array_equal(P @ s.A, L @ U) and s.check == 0.0
    assert np.array_equal(s.L, L) and np.array_equal(s.U, U) and s.order == (1, 0)
    assert s.x.tolist() == [1.0, 1.0] and s.y.tolist() == [4.0, 2.0] and s.eta == (0.0, "value")
    assert lab.naming("next", s) == "Solved" and not lab.enabled("next", s) and lab.enabled("other", s)
    off = lab.state(lab.settings() | {"partial": False, "step": 99})         # without pivoting the zero still forces the exchange
    assert off.x.tolist() == [1.0, 1.0] and off.order == (1, 0)
    assert lab.press("left", s, settings)["step"] == s.step - 1 and lab.act("back", lab.state(lab.settings()), lab.settings())["step"] == 0

def test_the_stages_of_the_three_by_three_are_the_core_s():
    lab, settings, s = state("linear.pivoting", example="three")
    assert [step for step in s.steps] == [("observe", 0), ("pivot", 0), ("eliminate", 0), ("pivot", 1), ("swap", 1), ("eliminate", 1),
                                           ("factors", 2), ("forward", 2), ("back", 2)]
    history = linear_systems.triangularize(s.A, s.b, "partial")[1]
    assert s.steps == tuple(events(history))
    swap = lab.state(settings | {"step": 4})
    assert swap.pivot_row == 2 and swap.order == (0, 2, 1) and swap.matrix[1].tolist() == history[1][1][2].tolist()
    assert swap.L.tolist() == [[1, 0, 0], [0.5, 1, 0], [1, 0, 1]]             # the multipliers moved with their rows
    fig = figure(10.9, 2.6)
    for step in range(len(s.steps)):
        t = lab.state(settings | {"step": step})
        lab.draw(fig, t, None)
        assert lab.note(t) and "[lab." not in lab.note(t)
        if t.U is None and t.stages:
            P, L, U, order = packed_factors(history, t.stages)
            assert np.allclose(P @ t.A, L @ U, rtol=0, atol=1e-14)
    end = lab.state(settings | {"step": 99})
    core = linear_systems.lu_decomposition(end.A)
    assert all(np.array_equal(ours, theirs) for ours, theirs in zip((np.eye(3)[list(end.order)], end.L, end.U), core, strict=True))
    assert end.x == pytest.approx([1, 1, 1], abs=1e-15) and end.largest == 1.0

def test_without_pivoting_the_tiny_pivot_ruins_a_well_conditioned_system():
    lab, _settings, good = state("linear.pivoting", example="tiny", step=99)
    assert good.x.tolist() == [1.0, 1.0] and good.largest == 1e-17 and good.eta[0] < 1e-16 and not lab.wrong(good)
    bad = lab.state(lab.settings() | {"example": "tiny", "partial": False, "step": 99})
    assert bad.x.tolist() == [0.0, 1.0] and bad.largest == 1e17 and lab.wrong(bad)
    assert bad.eta[0] > 0.2 and bad.check == 1.0                             # a large residual: the factors lost a₂₂
    assert f"{bad.kappa:.2f}" == "2.62" and bad.kappa == pytest.approx(np.linalg.cond(bad.A), rel=1e-12)
    assert "the trouble came from the algorithm" in lab.note(bad) and "(0, 1)" in lab.note(bad)
    P, L, U = unpivoted_factors(bad.A)
    assert P.tolist() == [[1, 0], [0, 1]] and L[1, 0] == 1e17
    assert "(0, 1) instead of (1, 1)" in page_text() and "κ₂(A) = 2.62" in page_text() and "10¹⁷" in page_text()

def test_the_pivoting_lab_reuses_its_factors_and_forgets_them_with_the_matrix():
    lab, settings, s = state("linear.pivoting", example="three", step=99)
    assert (s.factorizations, s.solved, s.load) == (1, 1, 0)
    for expected in ((2.0, -1.0, 0.0), (0.0, 3.0, -2.0)):
        settings = lab.act("other", s, settings)
        s = lab.state(settings)
        assert s.x == pytest.approx(expected, abs=1e-14) and s.b.tolist() == (s.A @ np.array(expected)).tolist()
    assert (s.factorizations, s.solved) == (1, 3) and "1 factorization, 3 right-hand sides solved" in lab.note(s)
    assert lab.state(lab.act("other", s, settings)).load == 0
    other = lab.adjust(settings | {"example": "zero"}, "example", "three")   # another matrix: back to its first action
    assert (other["step"], other["load"]) == (0, 0)
    t = lab.state(other | {"step": 99})
    assert (t.factorizations, t.solved) == (2, 1)
    assert lab.state(other).factorizations == 0                              # stepping back before the factors: forgotten

# ------------------------------------------------------------------------------ Cholesky
def test_cholesky_followed_column_by_column_is_the_core():
    for key, (A, _b) in CHOLESKY_EXAMPLES.items():
        assert np.array_equal(A, A.T), key
    A, _b = CHOLESKY_EXAMPLES["definite"]
    L, radicands, failed = cholesky_progress(A)
    assert failed is None and np.array_equal(L, linear_systems.cholesky(A))  # to the last bit
    assert [f"{d:.4g}" for d in radicands] == ["2", "1.5", "1.333", "1.25"]
    assert "2, 1.5, 1.333 and 1.25" in page_text()
    rng = np.random.default_rng(5)
    M = rng.normal(size=(6, 6))
    S = M @ M.T + 6 * np.eye(6)
    assert np.array_equal(cholesky_progress(S)[0], linear_systems.cholesky(S)) and cholesky_progress(S)[2] is None

def test_the_cholesky_lab_solves_the_definite_example():
    lab, settings, s = state("linear.cholesky")
    assert s.columns == 0 and lab.naming("next", s) == "Compute column 1" and s.last == 6
    labels = []
    while lab.enabled("next", s):
        labels.append(lab.naming("next", s))
        settings = lab.act("next", s, settings)
        s = lab.state(settings)
    assert labels == [f"Compute column {j}" for j in (1, 2, 3, 4)] + ["Solve Ly = b", "Solve Lᵀx = y"]
    assert s.x == pytest.approx([1, 1, 1, 1], abs=1e-15) and s.check < 1e-15 and lab.naming("next", s) == "Solved"
    fig = figure(10.9, 3.0)
    partial = lab.state(settings | {"step": 3})
    lab.draw(fig, partial, ("L", 2, 1))
    assert lab.entry(partial, ("L", 2, 1)) == (2, 1) and lab.entry(partial, ("Lt", 1, 2)) == (2, 1) and lab.entry(partial, ("L", 3, 3)) is None
    made = lab.made(partial, 2, 1)
    assert made.startswith("l₃₂ = (a₃₂ − Σ l₃ₖ l₂ₖ) / l₂₂ = (−1 − 0) / 1.225 = −0.8165")
    assert lab.made(partial, 1, 1) == "l₂₂ = √(a₂₂ − Σ l₂ₖ²) = √(2 − 0.5) = 1.225"
    cell = lab.sheet.cells[("L", 2, 1)]
    assert lab.hit(fig, partial, MouseEvent("motion_notify_event", fig.canvas, *fig.axes[0].transData.transform(cell))) == ("L", 2, 1)

def test_a_failed_root_is_not_called_a_singular_matrix():
    lab, _settings, s = state("linear.cholesky", example="indefinite", step=99)
    assert s.failed == 2 and s.radicands[2] == -4.0 and s.stopped and s.x is None and s.columns == 2
    assert s.L[:, :2].tolist() == [[2, 0], [1, 1], [1, 2]]                   # the columns before the one that failed
    assert s.lu == pytest.approx([1, 1, 1], abs=1e-15)                       # the matrix is nonsingular: PA = LU solves it
    assert "did not confirm that A is positive definite" in lab.note(s) and "does not make A singular" in lab.note(s)
    assert lab.naming("next", s) == "Stopped" and not lab.enabled("next", s)
    with pytest.raises(ValueError):
        linear_systems.cholesky(s.A)
    fig = figure(10.9, 3.0)
    lab.draw(fig, s, None)
    assert any(text.get_text() == "√(−4)" for text in fig.axes[0].texts)
    assert "at column 3 the number under the root is −4" in page_text()
    free = lab.state(lab.settings() | {"example": "semidefinite", "step": 99})
    assert free.failed == 3 and free.radicands[3] == 0.0 and free.lu is None
    assert "does not show that by itself" in lab.note(free) and "did not confirm" in lab.note(free)
    assert lab.metrics(free)[1].kind == "error" and lab.metrics(free)[1].value == "0"

# ------------------------------------------------------------------------------ conditioning
def test_the_amplification_depends_on_the_direction_and_kappa_is_its_largest_value():
    lab = lab_for("linear.sensitivity")
    for eps in (0.5, 0.1, 0.01):
        s = lab.state(lab.settings() | {"eps": eps})
        kappa = (2 - eps) / eps
        assert s.kappa == pytest.approx(kappa, rel=1e-9) and max(s.gains) == pytest.approx(kappa, rel=1e-9)
        assert min(s.gains) == pytest.approx(1.0, rel=1e-12)
        assert s.gains[ANGLES.index(135)] == max(s.gains) and s.gains[ANGLES.index(45)] == min(s.gains)
        A = family(eps)
        for i in (0, 7, 30):                                            # each image point solves A dx = db
            db = np.array(s.data[i]) * linear_systems.norm(A @ np.ones(2))
            assert A @ (np.array(s.image[i]) * math.sqrt(2.0)) == pytest.approx(db, abs=1e-15)
        assert all(math.hypot(*p) == pytest.approx(DELTA, rel=1e-12) for p in s.data)
    assert lab.keeper.factorizations == 3                               # one factorization for the 72 directions of each matrix
    s = lab.state(lab.settings() | {"eps": 0.01, "theta": 135})
    assert [m.value for m in lab.metrics(s)] == ["1%", "199%", "199", "199"] and "largest amplification" in lab.note(s)
    assert "with ε = 0.01, by 199%" in page_text()
    assert "smallest amplification" in lab.note(lab.state(lab.settings() | {"theta": 45}))
    assert "depending on the direction of the perturbation" in lab.note(lab.state(lab.settings()))

def test_the_direction_is_dragged_on_the_circle():
    lab, settings, s = state("linear.sensitivity")
    for size in ((10.9, 3.5), (5.6, 5.6)):
        fig = figure(*size)
        lab.draw(fig, s, None)
        left = fig.axes[0]
        assert lab.hit(fig, s, pointer(fig, left, 1.0, 0.0)) == "handle" and lab.hit(fig, s, pointer(fig, left, 0.0, -1.0)) is None
        assert lab.drag(fig, s, "handle", pointer(fig, left, -0.6, 0.6), settings)["theta"] == 135
        assert lab.drag(fig, s, "handle", pointer(fig, left, 0.5, -0.5), settings)["theta"] == 315
        assert lab.drag(fig, s, "handle", pointer(fig, left, 0.9, 0.0), settings) is None
        box = left.get_position()
        assert box.width * fig.get_figwidth() == pytest.approx(box.height * fig.get_figheight(), rel=1e-9)     # a circle is a circle

def test_the_hilbert_runs_keep_a_small_residual_while_the_error_grows():
    assert hilbert(3).tolist() == [[1, 1 / 2, 1 / 3], [1 / 2, 1 / 3, 1 / 4], [1 / 3, 1 / 4, 1 / 5]]
    runs = {n: hilbert_run(n) for n in HILBERT_SIZES}
    assert all(run.lu_eta < 1e-15 for run in runs.values())             # the residual: rounding level in every size
    assert runs[8].kappa == pytest.approx(np.linalg.cond(hilbert(8)), rel=1e-6) and f"{runs[8].kappa:.3e}" == "1.526e+10"
    assert 1e-9 < runs[8].lu_error < 1e-5 and 1e-9 < runs[8].cholesky_error < 1e-5
    assert runs[4].lu_error < 1e-11 < runs[10].lu_error < runs[12].lu_error
    for run in runs.values():                                           # nothing is forced: a failure is what the core met
        H = hilbert(run.n)
        if run.failed is None:
            linear_systems.cholesky(H)
        else:
            assert run.cholesky_error is None and cholesky_progress(H)[1][run.failed] <= 0
    lab, _settings, s = state("linear.hilbert")
    assert s.n == 8 and "does not guarantee a small error" in lab.note(s) and "heuristic" in lab.caption(s)
    fig = figure()
    for n in HILBERT_SIZES:
        t = lab.state(lab.settings() | {"n": n})
        lab.draw(fig, t, None)
        assert len(lab.metrics(t)) == 4 and lab.note(t)
    assert "not a rule for this size" in lab.note(lab.state(lab.settings() | {"n": 14}))

# ------------------------------------------------------------------------------ the FEA page
def test_the_bar_s_matrix_and_its_reference_from_statics():
    K = stiffness()
    assert K.tolist() == [[1, -1, 0, 0, 0], [-1, 2, -1, 0, 0], [0, -1, 2, -1, 0], [0, 0, -1, 2, -1], [0, 0, 0, -1, 1]]
    assert K @ np.ones(5) == pytest.approx(np.zeros(5), abs=0)          # a rigid translation costs nothing
    for supports, spring in (("left", 0.0), ("both", 0.0), ("spring", 1.0), ("spring", 1e-2)):
        for load in LOADS:
            reduced, F, free = system(supports, spring, load)
            u = np.zeros(5)
            u[free] = np.linalg.solve(reduced, F)
            assert statics(supports, spring, load) == pytest.approx(u, abs=1e-12), (supports, load)
    assert statics("none", 0.0, "tip") is None

def test_supports_decide_the_matrix_and_load_cases_reuse_the_factor():
    lab, settings, s = state("linear.bar")
    assert s.failed is None and s.u == pytest.approx([0, 1, 2, 3, 4], abs=1e-14) and s.error < 1e-14
    assert (s.factorizations, s.solved) == (1, 1) and s.kappa == pytest.approx(np.linalg.cond(s.K), rel=1e-10)
    for load, solved in (("spread", 2), ("balanced", 3)):
        s = lab.state(settings | {"load": load})
        assert (s.factorizations, s.solved) == (1, solved) and "the factor was reused" in lab.note(s)
    both = lab.state(settings | {"supports": "both", "load": "balanced"})
    assert (both.factorizations, both.solved) == (2, 1) and both.K.shape == (3, 3) and "factored again" in lab.note(both)
    free = lab.state(settings | {"supports": "none"})
    assert free.failed == 4 and free.radicand == 0.0 and free.u is None and free.factorizations == 2
    assert "rigid-body translation" in lab.note(free) and lab.metrics(free)[0].value == "∞"
    fig = figure(10.9, 3.2)
    for state_ in (s, both, free):
        lab.draw(fig, state_, None)
    lab.draw(figure(6.0, 5.6), s, None)

def test_a_weak_spring_keeps_the_residual_small_and_lets_the_error_grow():
    lab, settings, _s = state("linear.bar", supports="spring")
    errors = []
    for spring in (1.0, 1e-6, 1e-12, 1e-14):
        s = lab.state(settings | {"spring": spring})
        assert s.failed is None and s.eta[0] < 1e-15
        assert s.reference[0] == pytest.approx(1 / spring) and s.kappa > 1 / spring
        errors.append(s.error)
    assert errors[0] < 1e-14 and errors[1] < errors[2] < errors[3] and errors[3] > 1e-3
    assert "the error of u is what the conditioning allows" in lab.note(s)
    lost = lab.state(settings | {"spring": 1e-18})
    assert lost.failed == 4 and lost.radicand == 0.0 and "too soft to survive the sum" in lab.note(lost)
    assert np.array_equal(lost.K, stiffness())                         # the stored matrix is the unsupported one

# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = state("linear.overview")
    assert lab.note(s) == "O encontro das retas é a solução do sistema."
    assert lab.lead(s) == "O que significa resolver? Duas equações, duas retas. A solução precisa pertencer às duas."
    assert lab.controls[0].names == ("Entender o sistema", "Explorar os métodos", "Condicionamento")
    assert lab.controls[1].names == ("Eliminação", "LU com pivoteamento", "Cholesky")
    methods = lab.state(settings | {"stage": "methods", "method": "lu", "lu": 1})
    assert lab.note(methods) == "P registra as trocas de linhas. L registra os multiplicadores. U contém o sistema triangular."
    assess = lab.state(settings | {"stage": "assess", "eps": 0.01})
    assert [m.title for m in lab.metrics(assess)] == ["Mudança nos dados", "Mudança na solução", "Condicionamento κ₂(A)"]
    assert "Não significa, por si só, que o método falhou." in lab.note(assess)
    assert [a.label for a in lab.actions[1:4]] == ["Pouco sensível", "Mais sensível", "Restaurar"]
    lab, _settings, s = state("linear.cholesky", example="indefinite", step=99)
    assert "Cholesky não confirmou que A é definida positiva" in lab.note(s)
