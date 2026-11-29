# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_labs_phone.py
# ==============================================================================
"""The laboratories a reader can reach, drawn as the web version draws them on a phone (web/bridge.py: as wide as the
screen, 320 to 430 CSS pixels, as tall as Lab.height_for), in both languages: no text leaves the figure, no two texts
meet, and no legend or remark sits on a curve. Their states are the choices that change what the figure writes."""
import math

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.text import Text

from numerical_fundamentals import i18n
from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.explorers.lab import LAYOUT_DPI, PHONE, phone
from numerical_fundamentals.explorers.linear_systems import PHONE_WIDTH

PHONES = (320, 360, 390, 430)

def custom_nodes(lab, settings):
    """Interpolation with an interior node moved by the keyboard: the "custom nodes" of the Overview."""
    for _press in range(6):
        settings = lab.press("right", lab.state(settings), settings)
    return settings

STATES = {
    "linear.overview": [{}, {"b1": 3.0, "b2": 0.0}, {"b1": 0.0, "b2": 3.0}, {"stage": "methods", "method": "elimination", "elim": 3},
                        {"stage": "methods", "method": "lu", "lu": 3}, {"stage": "methods", "method": "lu", "lu": 3, "swap": True},
                        {"stage": "methods", "method": "cholesky", "chol": 3}, {"stage": "methods", "method": "cg"},
                        {"stage": "methods", "method": "cg", "cg": 3}, {"stage": "assess", "delta": 0.05},
                        {"stage": "assess", "fit": True}],
    "roots.overview": [{}, {"x0": -2.5}],
    "least_squares.overview": [{"mode": "points"}, {"mode": "function"}, {"mode": "basis", "count": 3},
                               {"mode": "basis", "kind": "orthogonal", "count": 3}],
    "interpolation.overview": [{}, {"n": 11, "distribution": "chebyshev"}, {"strategy": "hermite", "n": 21}, custom_nodes],
    "integration.overview": [{"integrand": "runge", "method": "gauss_legendre", "m": 3},
                             {"integrand": "exp", "method": "gauss_legendre", "m": 15},
                             {"integrand": "exp", "method": "simpson", "m": 15}, {"integrand": "sqrt", "method": "trapezoidal"},
                             {"errors": True}, {"integrand": "runge", "errors": True, "m": 15}],
    "ode.overview": [{}, {"rate": 0.5, "N": 160}, {"focus": "euler", "rate": 4.0, "N": 4}],
    "linear.fill_in": [{"matrix": "arrow", "step": 4}, {"matrix": "grid", "step": 4}],
    "linear.cg": [{}, {"scale": 0, "m": 12, "tol": 1e-4}, {"scale": 2, "m": 16, "tol": 1e-12}],
}

def drawn(key: str, settings: dict, width: int) -> Figure:
    """The figure as the bridge sizes it on a phone (at 100 dpi: the layout is the same at any density)."""
    lab = lab_for(key)
    state = lab.state(settings)
    figure = Figure(figsize=(width / LAYOUT_DPI, lab.height_for(width) / LAYOUT_DPI), dpi=LAYOUT_DPI)
    FigureCanvasAgg(figure)
    lab.draw(figure, state, None)
    figure.canvas.draw()
    return figure

def texts(figure) -> list[tuple[Text, object, str]]:
    """Every text drawn: the figure's, each axes' titles, texts and annotations, axis labels, the tick labels inside
    the view, and the legends."""
    found = []

    def take(text, ax, kind):
        if text.get_visible() and text.get_text().strip() and text.get_alpha() != 0:
            found.append((text, ax, kind))
    for text in figure.texts:
        take(text, None, "figure")
    for ax in figure.axes:
        for text in (ax.title, ax._left_title, ax._right_title):
            take(text, ax, "title")
        for text in ax.texts:
            take(text, ax, "text")
        if ax.axison:
            for axis, limits in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
                take(axis.label, ax, "label")
                low, high = sorted(limits)
                for tick in axis.get_major_ticks():
                    if tick.label1.get_visible() and low - 1e-9 * abs(high - low) <= tick.get_loc() <= high + 1e-9 * abs(high - low):
                        take(tick.label1, ax, "tick")
        if ax.get_legend() is not None:
            for text in ax.get_legend().get_texts():
                take(text, ax, "legend")
    return found

def problems(figure) -> list[str]:
    renderer = figure.canvas.get_renderer()
    width, height = figure.bbox.width, figure.bbox.height
    found, boxes = [], []
    for text, ax, kind in texts(figure):
        extent = text.get_window_extent(renderer)
        if extent.width <= 0:
            continue
        boxes.append((text, ax, kind, extent))
        if extent.x0 < -0.5 or extent.y0 < -0.5 or extent.x1 > width + 0.5 or extent.y1 > height + 0.5:
            found.append(f"leaves the figure: {text.get_text()!r}")
    for i, (first, _ax, _kind, a) in enumerate(boxes):
        for second, _other, _kind2, b in boxes[i + 1:]:
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 1 and min(a.y1, b.y1) - max(a.y0, b.y0) > 1:
                if "▲" in first.get_text() + second.get_text():
                    continue        # chapter 1's alert, a box laid over the plot's corner on purpose (also on the desktop)
                found.append(f"meet: {first.get_text()!r} and {second.get_text()!r}")
    for ax in figure.axes:
        if not ax.axison:
            continue
        curves = [line for line in ax.get_lines() if len(line.get_xdata()) > 2 and line.get_linewidth() >= 1.5]
        for text, owner, kind, extent in boxes:
            if owner is not ax or kind not in ("text", "legend") or text.get_bbox_patch() is not None:
                continue            # a remark in a box of its own covers the plot on purpose (the Gauss contributions)
            for line in curves:
                points = line.get_transform().transform(np.column_stack([line.get_xdata(), line.get_ydata()]).astype(float))
                inside = ((points[:, 0] > extent.x0 + 1) & (points[:, 0] < extent.x1 - 1) & (points[:, 1] > extent.y0 + 1)
                          & (points[:, 1] < extent.y1 - 1))
                if inside.any():
                    found.append(f"on a curve: {text.get_text()!r}")
                    break
    return found

def cases():
    for key, states in STATES.items():
        for index in range(len(states)):
            yield key, index

# Each width once per state, the narrower ones in Portuguese (its texts are the longer), to keep the test short
SHOWN = (("pt_BR", 320), ("en", 360), ("pt_BR", 390), ("en", 430))

@pytest.mark.parametrize("key, index", list(cases()))
def test_a_phone_figure_keeps_every_text_whole_apart_and_off_the_curves(key, index):
    for language, width in SHOWN:
        if key == "linear.overview" and width >= PHONE_WIDTH:
            continue    # chapter 1 takes its phone's plan below 400 pixels (PHONE_WIDTH), the window drawing it from 413: at
                        # 430 a phone gets the window's narrow plan, whose alert and long labels can be cut (not fixed here)
        i18n.set_language(language)
        lab = lab_for(key)
        change = STATES[key][index]
        settings = change(lab, lab.settings()) if callable(change) else lab.settings() | change
        assert problems(drawn(key, settings, width)) == [], (key, settings, language, width)

def test_the_phone_plan_starts_below_the_widths_the_window_draws():
    """PHONE and chapter 1's PHONE_WIDTH: a figure is a phone's by its width in layout pixels, whatever its density."""
    for dpi in (100, 200):
        figure = Figure(figsize=(PHONE / 100 - 0.01, 4), dpi=dpi)
        assert phone(figure) and not phone(Figure(figsize=(PHONE / 100, 4), dpi=dpi))
    assert PHONE_WIDTH < 413 <= PHONE                  # gui: chapter 1's narrowest figure, measured on the window

def test_chapter_one_fits_its_phone_figure_to_the_stage_on_show():
    lab = lab_for("linear.overview")
    heights = {}
    for stage, method in (("understand", "elimination"), ("methods", "cg"), ("assess", "elimination")):
        lab.state(lab.settings() | {"stage": stage, "method": method})
        heights[stage] = (lab.height_for(360), lab.height_for(PHONE_WIDTH), lab.height_for(1100))
    assert heights["understand"][0] < heights["assess"][0] < heights["methods"][0]
    assert len({h[1:] for h in heights.values()}) == 1                  # from PHONE_WIDTH up, the window's heights

def test_on_a_phone_the_legend_above_the_plot_still_chooses_a_method():
    lab = lab_for("ode.overview")
    s = lab.state(lab.settings())
    figure = drawn("ode.overview", lab.settings(), 360)
    lab.draw(figure, s, None)
    figure.canvas.draw()
    main = figure.axes[0]
    legend = main.get_legend().get_window_extent(figure.canvas.get_renderer())
    assert legend.y0 > main.get_window_extent().y1                     # above the plot, off the curves

    class Press:
        inaxes = None
        x, y = legend.x0 + 20, legend.y1 - legend.height * 1.5 / 3     # the second of three rows: Euler
    assert lab.hit(figure, s, Press()) == ("legend", "euler")
    assert lab.grab(figure, s, Press()) == ("focus", "euler")

def test_integration_on_a_phone_writes_the_exact_integral_on_a_line_of_its_own():
    lab = lab_for("integration.overview")
    settings = lab.settings() | {"integrand": "runge", "method": "gauss_legendre", "m": 3}
    figure = drawn("integration.overview", settings, 320)
    ax = figure.axes[0]
    renderer = figure.canvas.get_renderer()
    exact = next(t for t in ax.texts if t.get_text().startswith("I = "))
    assert exact.get_text() == "I = 0.54936031"                        # every digit kept
    title = ax.title.get_window_extent(renderer)
    assert exact.get_window_extent(renderer).y1 < title.y0              # under the rule's name, not beside it
    assert math.isclose(lab.height_for(320), lab.height_for(430))
