# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_labs_linear.py
# ==============================================================================
"""The Linear systems chapter (the app's chapter 1), without Qt: its Overview's laboratory runs the readable cores,
keeps a factorization while the matrix stays the same, shows every frame of an elimination as a real equivalent system
and checks the perturbed solutions against the closed forms of the family A(eps). The generic checks of every lab are
in tests/numerical/test_labs.py; the two laboratories apart have their own modules."""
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
                                                             num, percent, standard_window)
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
    changed = more | {"delta": 1e-2, "fit": True, "b1": 2.0, "lu": 3}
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
    assert linear_systems.scaled_residual(s.A, s.x_tilde, s.b + s.db) < 1e-15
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
    choices = [base]
    choices += [base | {"stage": "methods", "method": "elimination", "elim": step, "phase": phase}
                for step, phase in ((0, 0), (0, 5), (1, 0), (2, 0), (3, 0))]
    choices += [base | {"stage": "methods", "method": method, key: step, "phase": phase}
                for method, key in (("lu", "lu"), ("cholesky", "chol")) for step in range(4) for phase in ((0, 2) if step == 0 else (0,))]
    choices += [base | {"stage": "assess", "eps": eps, "delta": delta, "fit": fit}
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

# ------------------------------------------------------------------------------ the language
def test_the_labs_of_the_chapter_speak_portuguese():
    i18n.set_language("pt_BR")
    lab, settings, s = state("linear.overview")
    assert lab.note(s) == "O encontro das retas é a solução do sistema."
    assert lab.lead(s) == "O que significa resolver? Duas equações, duas retas. A solução precisa pertencer às duas."
    assert lab.controls[0].names == ("Entender o sistema", "Explorar os métodos", "Condicionamento")
    assert lab.controls[1].names == ("Eliminação", "LU com pivoteamento", "Cholesky", "Gradiente conjugado")
    methods = lab.state(settings | {"stage": "methods", "method": "lu", "lu": 1})
    assert lab.note(methods) == "P registra as trocas de linhas. L registra os multiplicadores. U contém o sistema triangular."
    assess = lab.state(settings | {"stage": "assess", "eps": 0.01})
    assert [m.title for m in lab.metrics(assess)] == ["Mudança nos dados", "Mudança na solução", "Condicionamento κ₂(A)"]
    assert "Não significa, por si só, que o método falhou." in lab.note(assess)
    assert [a.label for a in lab.actions[1:4]] == ["Pouco sensível", "Mais sensível", "Restaurar"]
