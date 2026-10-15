# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_explorers.py
# ==============================================================================
"""The factors a laboratory shows are the ones the core computes."""

def test_pa_equals_lu_after_every_stage_and_the_end_is_the_core():
    import numpy as np

    from numerical_fundamentals import linear_systems
    from numerical_fundamentals.explorers.linear_systems_pages import packed_factors
    A = np.array([[4.0, 2, 3], [4, 3, 1], [2, 5, 1]])
    history = linear_systems.triangularize(A, np.array([9.0, 8, 8]), "partial")[1]
    for stage in range(len(history)):
        P, L, U, order = packed_factors(history, stage)
        assert np.allclose(P @ A, L @ U, rtol=0, atol=1e-14), stage
    core = linear_systems.lu_decomposition(A)
    for ours, theirs in zip(packed_factors(history, len(history) - 1)[:3], core, strict=True):
        assert np.array_equal(ours, theirs)
    assert packed_factors(history, 2)[3] == [0, 2, 1]                 # rows 2 and 3 exchanged at stage 2
def interpolation_scene(**changes):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from numerical_fundamentals.explorers import lab_for
    lab = lab_for("interpolation.overview")
    settings = lab.settings() | changes
    fig = Figure(figsize=(10, 4))
    FigureCanvasAgg(fig)
    lab.draw(fig, lab.state(settings), None)
    return lab, settings, fig

def pointer(ax, x, y):
    from types import SimpleNamespace
    px, py = ax.transData.transform((x, y))
    return SimpleNamespace(inaxes=ax, xdata=x, ydata=y, x=px, y=py)

def test_interpolation_drag_changes_horizontal_node_and_recomputes_every_strategy():
    import pytest
    from numerical_fundamentals.explorers.interpolation import runge, runge_slope
    for strategy in ("lagrange", "linear", "hermite"):
        lab, settings, fig = interpolation_scene(strategy=strategy)
        s, ax = lab.state(settings), fig.axes[0]
        handle = lab.grab(fig, s, pointer(ax, 0.0, 1.0))
        assert lab.grabbable(handle)
        moved = lab.drag(fig, s, handle, pointer(ax, 0.2, -10.0), settings)
        after = lab.state(moved)
        assert after.active.nodes == (-1.0, -0.5, 0.2, 0.5, 1.0)
        assert after.distribution == "custom"
        assert after.active.values[2] == pytest.approx(0.5)
        assert after.active.values == tuple(runge(x) for x in after.active.nodes)
        assert after.active.curve != s.active.curve
        if strategy == "hermite":
            assert after.active.slopes == tuple(runge_slope(x) for x in after.active.nodes)

def test_interpolation_fixed_endpoints_and_node_order_survive_invalid_drags():
    lab, settings, fig = interpolation_scene()
    s, ax = lab.state(settings), fig.axes[0]
    for index in (0, 4):
        x, y = s.active.nodes[index], s.active.values[index]
        assert lab.grab(fig, s, pointer(ax, x, y)) is None
    handle = lab.grab(fig, s, pointer(ax, 0.0, 1.0))
    for x in (-1.2, -0.5, 0.5, 1.2):
        moved = lab.drag(fig, s, handle, pointer(ax, x, 1.0), settings)
        after = lab.state(settings if moved is None else moved)
        assert after.active.nodes == s.active.nodes

def test_custom_nodes_reset_on_count_or_distribution_and_restore():
    lab, settings, fig = interpolation_scene()
    s, ax = lab.state(settings), fig.axes[0]
    handle = lab.grab(fig, s, pointer(ax, 0.0, 1.0))
    moved = lab.drag(fig, s, handle, pointer(ax, 0.2, 1.0), settings)
    assert lab.state(moved | {"strategy": "hermite"}).distribution == "custom"
    for key, value in (("n", 11), ("distribution", "chebyshev")):
        reset = lab.adjust(moved | {key: value}, key, moved[key])
        assert lab.state(reset).distribution != "custom"
    assert lab.state(lab.settings()).active.nodes == s.active.nodes

def test_interpolation_keyboard_selects_and_moves_only_interior_nodes():
    lab, settings, _fig = interpolation_scene()
    s = lab.state(settings)
    moved = lab.press("right", s, settings)
    assert lab.state(moved).active.nodes[2] == 0.01
    selected = lab.press("up", s, settings)
    assert selected["chosen"] == 3
    moved = lab.press("left", lab.state(selected), selected)
    assert lab.state(moved).active.nodes[3] == 0.49
    for _ in range(12):
        selected = lab.press("up", lab.state(selected), selected)
        assert 0 < selected["chosen"] < 4

def test_interpolation_drag_does_not_accumulate_a_cache_of_positions():
    lab, settings, fig = interpolation_scene()
    s, ax = lab.state(settings), fig.axes[0]
    handle = lab.grab(fig, s, pointer(ax, 0.0, 1.0))
    for k in range(40):
        moved = lab.drag(fig, s, handle, pointer(ax, k / 100, 1.0), settings)
        lab.state(moved)
    assert len(lab.cache.known) <= 1


def test_interpolation_custom_curves_interpolate_the_moved_values_and_slopes():
    import pytest
    from numerical_fundamentals import interpolation
    from numerical_fundamentals.explorers.interpolation import runge, runge_slope
    lab, settings, fig = interpolation_scene()
    s, ax = lab.state(settings), fig.axes[0]
    handle = lab.grab(fig, s, pointer(ax, 0.0, 1.0))
    moved = lab.drag(fig, s, handle, pointer(ax, 0.2, 0.0), settings)
    for strategy in ("lagrange", "linear", "hermite"):
        active = lab.state(moved | {"strategy": strategy}).active
        for x, y in zip(active.nodes, active.values, strict=True):
            if strategy == "lagrange":
                actual = interpolation.barycentric(active.nodes, interpolation.barycentric_weights(active.nodes), active.values, x)
            elif strategy == "linear":
                actual = interpolation.piecewise_linear(active.nodes, active.values, x)
            else:
                actual = interpolation.piecewise_hermite(active.nodes, active.values, active.slopes, x)
            assert actual == pytest.approx(y, abs=1e-13)
        if strategy == "hermite":
            for a, b in zip(active.nodes, active.nodes[1:], strict=False):
                for x in (a, b):
                    slope = interpolation.cubic_hermite_slope(a, b, runge(a), runge(b),
                                                             runge_slope(a), runge_slope(b), x)
                    assert slope == pytest.approx(runge_slope(x), abs=1e-13)
        assert active.curve[1200] == pytest.approx(0.5, abs=1e-13)
    assert len(lab.cache.custom) == 3
    newer = lab.press("right", lab.state(moved), moved)
    lab.state(newer)
    assert len(lab.cache.custom) == 1

def test_interpolation_collisions_rejected_for_dense_chebyshev_nodes():
    from numerical_fundamentals.explorers.interpolation import runge
    lab, settings, fig = interpolation_scene(n=21, distribution="chebyshev")
    s, ax = lab.state(settings), fig.axes[0]
    for index in (1, 10, 19):
        handle = ("node", index)
        lab.grip = 0.0
        for x in (s.active.nodes[index - 1], s.active.nodes[index + 1], float("nan"), float("inf")):
            assert lab.drag(fig, s, handle, pointer(ax, x, runge(s.active.nodes[index])), settings) is None
        midpoint = (s.active.nodes[index] + s.active.nodes[index + 1]) / 2
        moved = lab.drag(fig, s, handle, pointer(ax, midpoint, -3.0), settings)
        after = lab.state(moved)
        assert all(a < b for a, b in zip(after.active.nodes, after.active.nodes[1:], strict=False))
        assert after.active.nodes[0] == -1.0 and after.active.nodes[-1] == 1.0

def test_interpolation_three_nodes_keyboard_never_selects_an_endpoint():
    lab, settings, _fig = interpolation_scene(n=3)
    for key in ("up", "down", "up", "down"):
        settings = lab.press(key, lab.state(settings), settings)
        assert settings["chosen"] == 1

def test_interpolation_custom_drawing_and_labels_work_in_both_languages():
    from numerical_fundamentals import i18n
    from numerical_fundamentals.explorers.interpolation import runge
    for language, label in (("en", "Custom nodes"), ("pt_BR", "Nós personalizados")):
        i18n.set_language(language)
        lab, settings, fig = interpolation_scene(positions=(-1.0, -0.5, 0.2, 0.5, 1.0))
        for strategy in ("lagrange", "linear", "hermite"):
            s = lab.state(settings | {"strategy": strategy})
            lab.draw(fig, s, ("node", 2))
            fig.canvas.draw()
            assert any(text.get_text() == label for text in fig.axes[0].texts)
            assert s.active.values[2] == runge(0.2)
            assert lab.note(s) and lab.tip


def test_interpolation_narrow_legend_fits_the_figure_in_portuguese():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from numerical_fundamentals import i18n
    from numerical_fundamentals.explorers import lab_for
    i18n.set_language("pt_BR")
    lab = lab_for("interpolation.overview")
    for width in (4.5, 5.5):
        fig = Figure(figsize=(width, 4.7))
        FigureCanvasAgg(fig)
        for strategy in ("lagrange", "linear", "hermite"):
            for distribution in ("uniform", "chebyshev"):
                s = lab.state(lab.settings() | {"strategy": strategy, "distribution": distribution})
                lab.draw(fig, s, None)
                fig.canvas.draw()
                legend_box = fig.axes[0].get_legend().get_window_extent(fig.canvas.get_renderer())
                assert legend_box.x0 >= 0 and legend_box.x1 <= fig.bbox.width
                assert legend_box.y0 >= 0 and legend_box.y1 <= fig.bbox.height
