# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_web.py
# ==============================================================================
"""
The web version's bridge (web/bridge.py), driven from CPython as the page drives it in Pyodide: it boots on the cover in
either language (the language kept by the page, else the browser's), opens every chapter and draws its laboratory at a
desktop's size and at a phone's, in both languages, with pixels of the length their geometry says; it answers every
control, shortcut and command of every chapter, plays frames by their tokens to the end, drags what the desktop drags
(a line of chapter 1, the roots' x0, an interpolation node), selects an ODE method by its legend, takes the arrow keys,
opens the two laboratories apart from their commands and keeps them through a language change, keeps each chapter's
laboratory between visits and languages, shows the code panel's reading as gui/lab_code.reading_for chooses it, answers
a malformed request with an error and never raises, and imports no Qt: matplotlib draws with Agg.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import LABS
from numerical_fundamentals.gui.code_notes import anchor_lines, readable_source
from numerical_fundamentals.gui.lab_code import CHAPTER_READINGS, READINGS, reading_for

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DESKTOP = {"width": 1100, "height": 700, "ratio": 1.0}
PHONES = (360, 390, 412)
LANGUAGES = ("en", "pt_BR")
VIEW_FIELDS = {"app", "surface", "language", "bar", "persist", "texts", "geometry", "cover", "chapter", "code", "apart", "top",
               "error"}
LAB_FIELDS = {"controls", "actions", "restore", "lead", "metrics", "note", "caption", "alert", "table", "tip", "cursor",
              "draggable", "holding", "playing", "layout", "bench"}

def load():
    """web/bridge.py (web/ is not a package, and the bridge imports bench.py beside it), imported once."""
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    if "bridge" in sys.modules and Path(sys.modules["bridge"].__file__).resolve() == WEB / "bridge.py":
        return sys.modules["bridge"]
    spec = importlib.util.spec_from_file_location("bridge", WEB / "bridge.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["bridge"] = module
    spec.loader.exec_module(module)
    return module

@pytest.fixture(autouse=True)
def english():
    """The language is a global of the package: every test leaves it in English, as the window's tests do."""
    yield
    i18n.set_language("en")

def answer(bridge, request) -> tuple[dict, object, dict]:
    text, pixels, meta, blocks = bridge.handle(request if isinstance(request, str) else json.dumps(request))
    assert blocks == []
    return json.loads(text), pixels, json.loads(meta)

def ask(bridge, **request) -> tuple[dict, object, dict]:
    view, pixels, meta = answer(bridge, request)
    assert view["error"] == "", view["error"]
    return view, pixels, meta

def booted(language: str = "en", motion: bool = True):
    bridge = load().Bridge()
    ask(bridge, op="boot", saved={"language": language}, language="en-US", motion=motion)
    return bridge

def lab(view: dict) -> dict:
    return view["apart"]["lab"] if view["top"] == "apart" else view["chapter"]["lab"]

def control(view: dict, key: str) -> dict:
    return next(item for item in lab(view)["controls"] if item["key"] == key)

def action(view: dict, key: str) -> dict:
    return next(item for item in lab(view)["actions"] if item["key"] == key)

def choose(bridge, key: str, value, size=None) -> dict:
    """A control set to a value (an index found among the lab's own values)."""
    found = next(c for c in bridge.top().lab.controls if c.key == key)
    request = {"op": "control", "key": key, "value": value if found.check else found.values.index(value)}
    return ask(bridge, **request, **({"size": size} if size else {}))[0]

def css(ax, x: float, y: float) -> tuple[float, float]:
    """A point in the data coordinates of `ax` as the page gives it: CSS pixels from the figure's top left."""
    figure = ax.figure
    ratio = figure.dpi / 100
    px, py = ax.transData.transform((x, y))
    return float(px / ratio), float((figure.bbox.height - py) / ratio)

def drag(bridge, start: tuple[float, float], end: tuple[float, float], steps: int = 4) -> dict:
    ask(bridge, op="pointer", kind="press", x=start[0], y=start[1], size=DESKTOP)
    for k in range(1, steps + 1):
        t = k / steps
        ask(bridge, op="pointer", kind="move", x=start[0] + t * (end[0] - start[0]), y=start[1] + t * (end[1] - start[1]),
            size=DESKTOP)
    return ask(bridge, op="pointer", kind="release", x=end[0], y=end[1], size=DESKTOP)[0]

def check_pixels(pixels, meta: dict, width: int, ratio: float) -> None:
    assert pixels is not None and pixels.dtype.name == "uint8" and pixels.flags["C_CONTIGUOUS"]
    assert meta["pixel_width"] == round(width * ratio) and meta["pixel_height"] == round(meta["height"] * ratio)
    assert pixels.shape == (meta["pixel_height"], meta["pixel_width"], 4)
    assert len(pixels.tobytes()) == meta["pixel_width"] * meta["pixel_height"] * 4
    assert meta["height"] >= meta["least"] and not meta["same"]

# ------------------------------------------------------------------------------ the cover and the chapters
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_bridge_boots_on_the_cover(language):
    bridge = load().Bridge()
    view, pixels, meta = ask(bridge, op="boot", saved={}, language="pt-BR" if language == "pt_BR" else "en-GB", motion=True)
    assert set(view) == VIEW_FIELDS and view["surface"] == "cover" and view["top"] == "cover"
    assert pixels is None and meta == {}
    assert view["language"] == language and view["persist"] == {"language": language}
    i18n.set_language(language)
    cover = view["cover"]
    assert cover["title"] == i18n.get_text("cover.title") and cover["purpose"] == i18n.get_text("cover.purpose")
    assert [card["chapter"] for card in cover["cards"]] == list(CHAPTERS)
    assert [card["label"] for card in cover["cards"]] == [chapter.label for chapter in CHAPTERS.values()]
    assert all(set(card) == {"chapter", "label", "title", "name"} and card["title"] and card["name"] for card in cover["cards"])
    from numerical_fundamentals import __version__
    assert view["bar"]["about"]["sheet"]["version"].endswith(__version__) and view["bar"]["about"]["sheet"]["author_url"].startswith("https://")
    assert set(cover["states"]) == {"visited", "current"} and all(cover["states"].values())
    assert cover["rights"] == i18n.get_text("web.cover.rights") and view["bar"]["about"]["label"] and view["bar"]["about"]["tip"]
    outside = json.dumps(cover)                                    # the version, the links: About's
    assert __version__ not in outside and "http" not in outside
    bar = view["bar"]
    assert bar["home"]["current"] and not any(chapter["current"] for chapter in bar["chapters"])
    assert all(chapter["title"] and chapter["brief"] for chapter in bar["chapters"])     # a pill's long and short names
    assert [option["code"] for option in bar["language"]["options"]] == list(i18n.LANGUAGES)
    assert all(view["texts"].values()) and view["texts"]["busy"] == i18n.get_text("web.busy")

@pytest.mark.parametrize("language", LANGUAGES)
def test_a_chapters_bar_has_the_covers_own_about(language):
    """A desktop's chapter opens the same sheet as the cover: every view's bar carries it, in the language on screen."""
    bridge = load().Bridge()
    cover = ask(bridge, op="boot", saved={"language": language}, language=language, motion=True)[0]
    about = cover["bar"]["about"]
    assert set(about) == {"label", "tip", "sheet"} and all(about["sheet"].values())
    for number in CHAPTERS:
        assert ask(bridge, op="open", chapter=number, size=DESKTOP)[0]["bar"]["about"] == about

def test_the_language_the_page_kept_comes_first_and_is_read_defensively():
    bridge = load().Bridge()
    assert ask(bridge, op="boot", saved={"language": "pt_BR"}, language="en-US")[0]["language"] == "pt_BR"
    for saved in ("pt_BR", ["pt_BR"], {"language": 5}, {"language": "fr"}, None):
        assert ask(bridge, op="boot", saved=saved, language="en")[0]["language"] == "en"
    assert ask(bridge, op="boot", language="pt")[0]["language"] == "pt_BR"
    assert ask(bridge, op="language", language="en")[0]["persist"] == {"language": "en"}

@pytest.mark.parametrize("language", LANGUAGES)
def test_every_chapter_opens_and_draws_at_a_desktop_and_a_phone(language):
    bridge = booted(language)
    i18n.set_language(language)
    for n, chapter in CHAPTERS.items():
        view, pixels, meta = ask(bridge, op="open", chapter=n, size=DESKTOP)
        assert set(view) == VIEW_FIELDS and view["surface"] == "chapter" and view["apart"] is None
        assert set(view["chapter"]["lab"]) == LAB_FIELDS
        assert view["chapter"]["number"] == n and view["chapter"]["overline"] == i18n.get_text("page.chapter_overline",
                                                                                                label=chapter.label).upper()
        assert view["chapter"]["lead"].startswith("<p") and view["code"]["open"] is False
        assert next(item for item in view["bar"]["chapters"] if item["current"])["number"] == n
        check_pixels(pixels, meta, 1100, 1.0)
        assert meta["height"] == 700 and meta["surface"] == "chapter"
        assert ask(bridge, op="render", size=DESKTOP)[1] is None                            # the page has that picture
        for width in PHONES:
            _view, pixels, meta = ask(bridge, op="render", size={"width": width, "height": None, "ratio": 2.0})
            check_pixels(pixels, meta, width, 2.0)
            assert meta["height"] == meta["least"] == bridge.page.lab.height_for(width)
        assert ask(bridge, op="render", size={"width": 412, "height": None, "ratio": 2.0}, force=True)[1] is not None
    assert ask(bridge, op="home")[0]["surface"] == "cover"

# ------------------------------------------------------------------------------ controls, commands, frames
def sweep(bridge, closing: bool = True) -> int:
    """Every value of every control on show (a slider of many values at a sample of them), and every command offered
    and enabled, pressed once in each state of each choice; a command that opens a laboratory apart closes it again."""
    requests = 0

    def press_all() -> None:
        nonlocal requests
        view = bridge.view()
        for item in lab(view)["actions"]:
            if item["visible"] and item["enabled"]:
                pressed = ask(bridge, op="action", key=item["key"])[0]
                requests += 1
                if pressed["apart"] is not None and closing and view["apart"] is None:
                    assert ask(bridge, op="apart_close")[0]["apart"] is None
                if pressed["code"]["open"]:
                    ask(bridge, op="code", open=False)

    for item in lab(bridge.view())["controls"]:
        if item["kind"] != "buttons" or not item["visible"]:
            continue
        for index in range(len(item["names"])):
            ask(bridge, op="control", key=item["key"], value=index)
            requests += 1
            for other in lab(bridge.view())["controls"]:
                if other["key"] == item["key"] or not other["visible"]:
                    continue
                if other["kind"] == "check":
                    values = [not other["checked"], other["checked"]]
                elif other["kind"] == "buttons":
                    values = list(range(len(other["names"]))) + [other["index"]]
                else:
                    every = max(1, other["top"] // 12)
                    values = sorted(set(range(0, other["top"] + 1, every)) | {other["top"]}) + [other["index"]]
                    for shortcut in range(len(other["shortcuts"])):
                        ask(bridge, op="pick", key=other["key"], index=shortcut)
                for value in values:
                    ask(bridge, op="control", key=other["key"], value=value)
                    requests += 1
            press_all()
    press_all()
    if lab(bridge.view())["restore"]["shown"]:
        ask(bridge, op="restore")
    return requests

@pytest.mark.parametrize("n", list(CHAPTERS))
def test_every_control_and_command_of_a_chapter_answers_without_error(n):
    bridge = booted()
    ask(bridge, op="open", chapter=n)
    assert sweep(bridge) >= 3
    view, pixels, meta = ask(bridge, op="render", size=DESKTOP)
    check_pixels(pixels, meta, 1100, 1.0)
    assert view["top"] == "chapter"

def play(bridge) -> int:
    """The frames of the motion under way, asked by the page's clock with the token it was given, to the end."""
    frames = 0
    view = bridge.view()
    while lab(view)["playing"] is not None:
        playing = lab(view)["playing"]
        assert playing["ms"] > 0 and bridge.top().motion in ("step", "run")
        view = ask(bridge, op="frame", token=playing["token"])[0]
        frames += 1
        assert frames < 200
    return frames

def test_the_frames_of_elimination_play_by_their_tokens_to_the_end():
    bridge = booted()
    ask(bridge, op="open", chapter=3)
    choose(bridge, "stage", "methods")
    view = choose(bridge, "method", "elimination")
    steps = 0
    while action(view, "next")["visible"]:
        view = ask(bridge, op="action", key="next")[0]
        assert lab(view)["playing"] is not None or steps
        play(bridge)
        steps += 1
        view = bridge.view()
        assert steps < 10
    assert steps == 3 and bridge.page.settings["elim"] == 3
    ask(bridge, op="action", key="restore")
    view = ask(bridge, op="action", key="next")[0]                  # a change stops the motion: its token is stale
    token = lab(view)["playing"]["token"]
    choose(bridge, "method", "lu")
    before = dict(bridge.page.settings)
    view = ask(bridge, op="frame", token=token)[0]
    assert lab(view)["playing"] is None and bridge.page.settings == before

@pytest.mark.parametrize("language", LANGUAGES)
def test_every_chapter_says_restore_in_one_place(language):
    """Restore is the view's own field, never one of the commands: the page draws it alike in the six chapters."""
    bridge = booted(language)
    for n in CHAPTERS:
        view = lab(ask(bridge, op="open", chapter=n)[0])
        assert view["restore"]["shown"] and view["restore"]["label"] == {"en": "Restore", "pt_BR": "Restaurar"}[language]
        assert "restore" not in [a["key"] for a in view["actions"]]

@pytest.mark.parametrize("stage, method, changes, kept", [
    ("understand", None, {"b1": 2, "b2": 5}, {}),
    ("methods", "elimination", {"elim": 2}, {}),
    ("methods", "lu", {"lu": 3, "swap": True}, {"eps": 0.1}),
    ("methods", "cholesky", {"chol": 2}, {}),
    ("methods", "cg", {"cg": 2, "x0": (0.5, 0.5)}, {}),
    ("assess", None, {"delta": 0.01, "fit": True}, {"elim": 2})])
def test_restore_of_chapter_1_is_the_labs_own_and_keeps_the_lesson(stage, method, changes, kept):
    bridge = booted()
    ask(bridge, op="open", chapter=3)
    choose(bridge, "stage", stage)
    if method:
        choose(bridge, "method", method)
    page = bridge.page
    page.settings = page.settings | kept
    page.refresh()
    before = dict(page.settings)
    if "b1" in changes:
        changes = {key: page.lab.controls[2].values[index] for key, index in changes.items()}
    page.settings = before | changes
    page.refresh()
    assert page.settings != before
    ask(bridge, op="restore")
    assert page.settings == before                                  # this lesson's start; the others as they were

def test_without_motion_a_step_is_shown_whole_at_once():
    bridge = booted(motion=False)
    ask(bridge, op="open", chapter=3)
    choose(bridge, "stage", "methods")
    view = ask(bridge, op="action", key="next")[0]
    assert lab(view)["playing"] is None and bridge.page.settings["elim"] == 1 and bridge.page.settings["phase"] == 0

# ------------------------------------------------------------------------------ the pointer and the keys
def test_a_line_of_chapter_1_is_dragged_and_moves_b():
    bridge = booted()
    ask(bridge, op="open", chapter=3, size=DESKTOP)
    view = bridge.page
    s, ax = view.state, view.figure.axes[0]
    (xlo, xhi), (ylo, yhi) = s.window
    x = next(x for x in (xlo + f * (xhi - xlo) for f in (0.3, 0.35, 0.65, 0.7))
             if ylo < (s.b[0] - s.A[0, 0] * x) / s.A[0, 1] < yhi)
    start = css(ax, x, (s.b[0] - s.A[0, 0] * x) / s.A[0, 1])
    ask(bridge, op="pointer", kind="move", x=start[0], y=start[1], size=DESKTOP)
    assert lab(bridge.view())["cursor"] == "grab" and lab(bridge.view())["draggable"]
    before = dict(view.settings)
    done = drag(bridge, start, (start[0], start[1] - 40))
    assert bridge.page.settings["b1"] != before["b1"] and bridge.page.settings["b2"] == before["b2"]
    assert lab(done)["holding"] is False and control(done, "b1")["index"] != control(done, "b2")["index"]

def test_the_start_of_the_roots_is_dragged():
    bridge = booted()
    ask(bridge, op="open", chapter=2, size=DESKTOP)
    view = bridge.page
    x0 = view.settings["x0"]
    start = css(view.figure.axes[1], x0, 0.0)
    drag(bridge, start, (start[0] + 60, start[1]))
    assert bridge.page.settings["x0"] > x0

def test_an_interior_interpolation_node_is_dragged_along_f():
    bridge = booted()
    ask(bridge, op="open", chapter=5, size=DESKTOP)
    view = bridge.page
    nodes, values = view.state.active.nodes, view.state.active.values
    start = css(view.figure.axes[0], nodes[1], values[1])
    drag(bridge, start, (start[0] + 25, start[1]))
    positions = bridge.page.settings["positions"]
    assert positions is not None and positions[1] > nodes[1] and positions[0] == nodes[0]

def test_the_pointer_moves_from_an_interpolation_node_onto_the_plot():
    """Over a node the hover is ("node", i); off it, the abscissa as a NumPy number: comparing the two must not fail."""
    bridge = booted()
    ask(bridge, op="open", chapter=5, size=DESKTOP)
    nodes, values = bridge.page.state.active.nodes, bridge.page.state.active.values
    def node():                                                     # the figure is drawn anew at a move: its axes too
        return css(bridge.page.figure.axes[0], nodes[1], values[1])

    def aside():
        ax = bridge.page.figure.axes[0]
        low, high = ax.get_ylim()
        return css(ax, 0.5 * (nodes[1] + nodes[2]), low + 0.1 * (high - low))
    for point, hovered in ((node, ("node", 1)), (aside, None), (node, ("node", 1)), (aside, None)):
        x, y = point()
        ask(bridge, op="pointer", kind="move", x=x, y=y, size=DESKTOP)
        if hovered is None:
            assert isinstance(bridge.page.hovered, float)
        else:
            assert bridge.page.hovered == hovered

def test_a_click_on_the_ode_legend_examines_that_method():
    from numerical_fundamentals.explorers.ode import METHODS
    bridge = booted()
    ask(bridge, op="open", chapter=7, size=DESKTOP)
    figure = bridge.page.figure
    key = figure.axes[0].get_legend()
    area = key.get_window_extent(figure.canvas.get_renderer())
    rows = len(key.get_texts())
    ratio = figure.dpi / 100
    for row, method in enumerate(METHODS, start=1):
        y = area.y1 - (row + 0.5) * area.height / rows
        x, top = (area.x0 + 0.5 * area.width) / ratio, (figure.bbox.height - y) / ratio
        ask(bridge, op="pointer", kind="move", x=x, y=top, size=DESKTOP)
        assert lab(bridge.view())["cursor"] == "pointer"
        ask(bridge, op="pointer", kind="press", x=x, y=top, size=DESKTOP)
        ask(bridge, op="pointer", kind="release", x=x, y=top, size=DESKTOP)
        assert bridge.page.settings["focus"] == method
        ask(bridge, op="pointer", kind="press", x=x, y=top, size=DESKTOP, touch=True)    # a tap on it again: both
        ask(bridge, op="pointer", kind="release", x=x, y=top, size=DESKTOP, touch=True)
        assert bridge.page.settings["focus"] == ""
    assert lab(ask(bridge, op="pointer", kind="leave", x=0, y=0, size=DESKTOP)[0])["cursor"] == ""

def test_the_arrow_keys_reach_the_lab_or_its_first_slider():
    bridge = booted()
    ask(bridge, op="open", chapter=2)
    x0 = bridge.page.settings["x0"]
    ask(bridge, op="key", key="right")
    assert bridge.page.settings["x0"] == round(x0 + 0.1, 2)
    ask(bridge, op="open", chapter=7)
    N = bridge.page.settings["N"]
    ask(bridge, op="key", key="right")
    assert bridge.page.settings["N"] != N
    ask(bridge, op="open", chapter=4)
    b = control(bridge.view(), "b")["index"]
    view = ask(bridge, op="key", key="right")[0]
    assert control(view, "b")["index"] == b + 1
    ask(bridge, op="open", chapter=6)                               # no press, no slider: the key does nothing
    before = dict(bridge.page.settings)
    ask(bridge, op="key", key="left")
    assert bridge.page.settings == before
    ask(bridge, op="open", chapter=5)
    chosen = bridge.page.settings["chosen"]
    ask(bridge, op="key", key="up")
    assert bridge.page.settings["chosen"] != chosen

def test_a_key_the_lab_does_not_take_moves_its_first_slider_on_show():
    from numerical_fundamentals.explorers.base import Control
    from numerical_fundamentals.explorers.lab import Lab

    class Sliders(Lab):
        controls = (Control("hidden", "", (1, 2, 3), 0, visible=lambda s: False), Control("k", "", (1, 2, 3), 1))

        def state(self, settings):
            return dict(settings)

        def draw(self, figure, state, hovered):
            figure.clear()
    bridge = booted()
    view = load().View(bridge, Sliders())
    view.press("right")
    view.press("right")
    assert view.settings == {"hidden": 1, "k": 3}
    view.press("left")
    view.press("up")
    assert view.settings == {"hidden": 1, "k": 2}

# ------------------------------------------------------------------------------ the plots: where a phone keeps the finger
def inside(box: list, width: int, height: int) -> bool:
    x, y, w, h = box
    return w > 0 and h > 0 and -0.01 <= x and x + w <= width + 0.01 and -0.01 <= y and y + h <= height + 0.01

def test_every_lab_says_where_its_plots_are():
    """meta.plots: the boxes of the axes that are plots, inside the figure, at a desktop's size and a phone's; at least
    one in a lab that drags, in each of its modes, and in every laboratory apart."""
    bridge = booted()
    for n in CHAPTERS:
        ask(bridge, op="open", chapter=n)
        view = bridge.view()
        groups = [c for c in lab(view)["controls"] if c["kind"] == "buttons" and c["visible"]]
        for item in groups or [None]:
            for index in range(len(item["names"])) if item else [None]:
                if item:
                    ask(bridge, op="control", key=item["key"], value=index)
                for size in (DESKTOP, {"width": 320, "height": None, "ratio": 2.0}, {"width": 390, "height": None, "ratio": 2.0}):
                    view, _pixels, meta = ask(bridge, op="render", size=size, force=True)
                    assert all(inside(box, meta["width"], meta["height"]) for box in meta["plots"]), (n, meta["plots"])
                    assert len(meta["plots"]) == sum(ax.axison for ax in bridge.page.figure.axes)
                    if lab(view)["draggable"]:
                        assert meta["plots"], (n, item and item["key"], index)
    for method, command in (("cholesky", "fill_in"), ("cg", "cg_convergence")):
        open_apart(bridge, method, command)
        meta = ask(bridge, op="render", size={"width": 390, "height": None, "ratio": 2.0})[2]
        assert meta["surface"] == "apart" and meta["plots"]
        assert all(inside(box, meta["width"], meta["height"]) for box in meta["plots"])
        ask(bridge, op="apart_close")

@pytest.mark.parametrize("n, settings", [(3, {}), (3, {"stage": "methods", "method": "cg"}), (2, {}), (4, {}), (5, {}), (7, {})])
def test_every_grab_lies_in_a_plot(n, settings):
    """Sampled every 5 px of a phone's figure: wherever a press takes hold of something, that point is in a box of
    meta.plots (a drag never starts where a phone's finger scrolls the page)."""
    from matplotlib.backend_bases import MouseButton
    bridge = booted()
    ask(bridge, op="open", chapter=n)
    for key, value in settings.items():
        choose(bridge, key, value)
    meta = ask(bridge, op="render", size={"width": 390, "height": None, "ratio": 1.0})[2]
    view = bridge.page
    taken = 0
    for y in range(0, meta["height"], 5):
        for x in range(0, meta["width"], 5):
            event = load().mouse_event(view.canvas, "button_press_event", x, y, MouseButton.LEFT)
            if event.inaxes is None or view.lab.grab(view.figure, view.state, event) is None:
                continue
            taken += 1
            assert any(bx <= x <= bx + bw and by <= y <= by + bh for bx, by, bw, bh in meta["plots"]), (n, x, y)
    assert taken, n

def test_a_figure_with_no_plot_has_no_box():
    from numerical_fundamentals.explorers.lab import Lab

    class Sheet(Lab):
        def state(self, settings):
            return dict(settings)

        def draw(self, figure, state, hovered):
            figure.clear()
            ax = figure.add_axes((0.1, 0.1, 0.8, 0.8))
            ax.set_axis_off()
            ax.text(0.5, 0.5, "a sheet")
    view = load().View(booted(), Sheet())
    pixels, meta = view.render(390, None, 1.0)
    assert pixels is not None and meta["plots"] == []

# ------------------------------------------------------------------------------ the laboratories apart
def open_apart(bridge, method: str, command: str) -> dict:
    ask(bridge, op="open", chapter=3)
    choose(bridge, "stage", "methods")
    choose(bridge, "method", method)
    return ask(bridge, op="action", key=command, size=DESKTOP)

def test_the_fill_in_laboratory_opens_apart_plays_and_survives_a_language():
    bridge = booted()
    view, pixels, meta = open_apart(bridge, "cholesky", "fill_in")
    apart = view["apart"]
    assert view["top"] == "apart" and apart["key"] == "fill_in" and apart["lab_key"] == "linear.fill_in"
    assert apart["heading"] == i18n.get_text("lab.fill.window.heading") and set(apart["lab"]) == LAB_FIELDS
    assert meta["surface"] == "apart" and pixels is not None
    assert sweep(bridge, closing=False) >= 3
    ask(bridge, op="action", key="next")
    ask(bridge, op="action", key="next")
    view = ask(bridge, op="action", key="run")[0]
    assert action(view, "run")["playing"] and action(view, "run")["label"] == i18n.get_text("lab.fill.pause")
    play(bridge)
    view = bridge.view()
    step = bridge.apart.view.settings["step"]
    assert step == bridge.apart.view.state.n and action(view, "next")["enabled"] is False
    view = ask(bridge, op="action", key="why")[0]                   # its own code: the fill-in reading
    assert view["apart"]["code"]["open"] and view["apart"]["code"]["reading"] == "fill_in" and not view["code"]["open"]
    view = ask(bridge, op="language", language="pt_BR", size=DESKTOP)[0]
    i18n.set_language("pt_BR")
    assert view["apart"]["heading"] == i18n.get_text("lab.fill.window.heading") and bridge.apart.view.settings["step"] == step
    assert view["apart"]["code"]["open"] and view["apart"]["overline"] == i18n.get_text("lab.fill.window.overline").upper()
    assert bridge.page.settings["method"] == "cholesky"            # the chapter under it kept too
    view, pixels, meta = ask(bridge, op="apart_close", size=DESKTOP)
    assert view["apart"] is None and view["top"] == "chapter" and meta["surface"] == "chapter" and pixels is not None

def test_the_conjugate_gradient_laboratory_opens_apart_and_closes():
    bridge = booted()
    view = open_apart(bridge, "cg", "cg_convergence")[0]
    assert view["apart"]["key"] == "cg_convergence" and view["apart"]["lab_key"] == "linear.cg"
    m = control(view, "m")
    view = ask(bridge, op="control", key="m", value=m["index"] + 1, size=DESKTOP)[0]
    assert control(view, "m")["index"] == m["index"] + 1
    ask(bridge, op="key", key="right")
    settings = dict(bridge.apart.view.settings)
    view = ask(bridge, op="code", open=True)[0]
    assert view["apart"]["code"]["reading"] == "cg"
    view = ask(bridge, op="language", language="pt_BR")[0]
    assert bridge.apart.view.settings == settings and view["apart"]["code"]["open"]
    assert ask(bridge, op="home")[0]["apart"] is None and bridge.apart is None

# ------------------------------------------------------------------------------ states kept
def test_a_chapter_keeps_its_laboratory_between_visits_and_languages():
    bridge = booted()
    ask(bridge, op="open", chapter=2)
    ask(bridge, op="key", key="right")
    ask(bridge, op="control", key="method", value=0)
    kept = dict(bridge.page.settings)
    ask(bridge, op="open", chapter=4)
    choose(bridge, "mode", "function")
    ask(bridge, op="home")
    ask(bridge, op="open", chapter=2)
    assert bridge.page.settings == kept
    view = ask(bridge, op="language", language="pt_BR")[0]
    assert bridge.page.settings == kept and view["language"] == "pt_BR" and view["surface"] == "chapter"
    ask(bridge, op="home")
    ask(bridge, op="language", language="en")
    ask(bridge, op="open", chapter=4)
    assert bridge.page.settings["mode"] == "function"
    assert ask(bridge, op="boot", saved={"language": "en"})[0]["surface"] == "cover"      # a page started again
    ask(bridge, op="open", chapter=2)
    assert bridge.page.settings != kept

# ------------------------------------------------------------------------------ View code
def test_the_code_panel_reads_what_the_desktop_reads_and_follows_the_mode():
    bridge = booted()
    for n in CHAPTERS:
        ask(bridge, op="open", chapter=n)
        view = ask(bridge, op="action", key="why")[0]
        seen = set()
        states = [(None, None)] + [(item["key"], index) for item in lab(view)["controls"] if item["kind"] == "buttons" and item["visible"]
                                   for index in range(len(item["names"]))]
        for key, index in states:
            if key is not None:
                view = ask(bridge, op="control", key=key, value=index)[0]
            code = view["code"]
            reading = reading_for(n, bridge.page.state, bridge.page.settings)
            assert code["open"] and code["reading"] == reading.key and code["current"] == 0
            seen.add(reading.key)
            function = reading.functions[0]
            method = reading.code(function)
            assert code["source"] == readable_source(method) and '"""' not in code["source"]
            assert len(code["parts"]) == len(method.parts)
            for part, described in zip(code["parts"], method.parts, strict=True):
                assert part["lines"] == sorted({i for a in described.anchors for i in anchor_lines(code["source"], a)})
                assert part["lines"] and part["html"].startswith("<p")
            assert [f["name"] for f in code["functions"]] == [f.__name__ for f in reading.functions]
            assert code["key"] == load().function_key(function)
            assert code["locations"][0].startswith(function.__name__ + "  (")
        assert seen <= set(CHAPTER_READINGS[n]) and seen
        if len(code["functions"]) > 1:
            view = ask(bridge, op="code", function=1)[0]
            functions = reading_for(n, bridge.page.state, bridge.page.settings).functions
            assert view["code"]["current"] == 1 and view["code"]["key"] == load().function_key(functions[1])
            view = ask(bridge, op="code", function=0)[0]
            assert view["code"]["current"] == 0
        assert ask(bridge, op="code", open=False)[0]["code"]["open"] is False
    ask(bridge, op="open", chapter=2)                               # a mode that changes the reading starts it again
    ask(bridge, op="code", open=True)
    ask(bridge, op="code", function=1)
    view = ask(bridge, op="control", key="method", value=0)[0]
    assert view["code"]["reading"] == "fixed" and view["code"]["current"] == 0
    view = ask(bridge, op="language", language="pt_BR")[0]
    assert view["code"]["open"] and view["code"]["reading"] == "fixed"
    assert not ask(bridge, op="open", chapter=2)[0]["code"]["open"]     # a chapter opens with its panel closed

def test_every_function_a_reading_shows_has_one_key():
    bridge = load()
    keys = {}
    for reading in READINGS.values():
        for function in reading.functions:
            assert keys.setdefault(bridge.function_key(function), function) is function
    assert bridge.function_key(READINGS["newton"].function) == "roots.newton_phi"

# ------------------------------------------------------------------------------ errors
@pytest.mark.parametrize("request_", [
    "{not json", "[1, 2]", "", json.dumps({"op": "fly"}), json.dumps({"op": "open"}), json.dumps({"op": "open", "chapter": 99}),
    json.dumps({"op": "open", "chapter": "3"}), json.dumps({"op": "language", "language": "fr"}),
    json.dumps({"op": "control", "key": "N", "value": 0}), json.dumps({"op": "apart_close"}), json.dumps({"op": "code", "open": True})])
def test_a_malformed_request_on_the_cover_is_answered_with_an_error(request_):
    bridge = booted()
    view, pixels, meta = answer(bridge, request_)
    assert view["error"] and view["surface"] == "cover" and pixels is None and meta == {}

def strict(text: str):
    """JSON as the page's JSON.parse reads it: no NaN or Infinity."""
    def refuse(constant):
        raise ValueError(f"{constant} is not JSON")
    return json.loads(text, parse_constant=refuse)

def test_a_view_that_is_not_plain_json_still_reaches_the_page_as_json(monkeypatch):
    """A NumPy number is written as a number; a NaN, which the page's JSON.parse refuses, is an error the page shows,
    in a view it can read."""
    import numpy as np
    bridge = booted()
    plain = bridge.view
    monkeypatch.setattr(bridge, "view", lambda: {**plain(), "count": np.int64(3), "share": np.float32(0.5)})
    view = strict(bridge.handle(json.dumps({"op": "render"}))[0])
    assert view["count"] == 3 and view["share"] == 0.5 and view["error"] == ""
    monkeypatch.setattr(bridge, "view", lambda: {**plain(), "share": float("nan")})
    view = strict(bridge.handle(json.dumps({"op": "render"}))[0])
    assert view["error"] and view["surface"] == "cover" and view["count"] == 3   # the last view the page read

@pytest.mark.parametrize("request_", [
    {"op": "frame", "token": 1}, {"op": "pointer", "kind": "move", "x": 10, "y": 10}, {"op": "key", "key": "right"}])
def test_a_late_event_of_a_closed_laboratory_is_quietly_dropped_on_the_cover(request_):
    """A frame timer, a pointer or a key of the figure can still reach the bridge after the reader went back to the
    cover: there is no laboratory for it to reach, and the page must not show an error for what the reader never did."""
    bridge = booted()
    ask(bridge, op="open", chapter=5)
    ask(bridge, op="home")
    view, pixels, meta = ask(bridge, **request_)
    assert view["surface"] == "cover" and pixels is None and meta == {}

@pytest.mark.parametrize("request_", [
    {"op": "control", "key": "nothing", "value": 0}, {"op": "control", "key": "N", "value": 999},
    {"op": "control", "key": "N", "value": True}, {"op": "control", "key": "N"}, {"op": "pick", "key": "N", "index": 0},
    {"op": "action", "key": "nothing"}, {"op": "pointer", "kind": "wave", "x": 1, "y": 1}, {"op": "pointer", "kind": "press"},
    {"op": "key", "key": "enter"}, {"op": "frame"}, {"op": "code", "function": 0},
    {"op": "code", "open": True, "function": "roots.newton_phi"}, {"op": "code", "open": True, "function": 9},
    {"op": "render", "size": {"height": 3}},
    {"op": "render", "size": {"width": 400, "ratio": 0}}, {"op": "restore", "size": "big"}])
def test_a_malformed_request_in_a_chapter_is_answered_with_an_error(request_):
    bridge = booted()
    ask(bridge, op="open", chapter=7)
    view, _pixels, _meta = answer(bridge, request_)
    assert view["error"] and view["surface"] == "chapter" and set(view["chapter"]["lab"]) == LAB_FIELDS
    assert ask(bridge, op="render", size=DESKTOP)[1] is not None                 # and the page goes on

# ------------------------------------------------------------------------------ the bridge and the package
def test_the_laboratories_apart_are_one_registry():
    from numerical_fundamentals.gui import lab_code
    assert load().APART is lab_code.APART                                       # the bridge reads the package's own

def test_importing_the_bridge_loads_no_qt():
    """In a process where PySide6 cannot be imported, the bridge boots, opens a chapter, draws it and opens a laboratory
    apart, and no Qt module, nor a module of gui/ that needs one, was loaded."""
    script = """
import importlib.abc, importlib.util, json, sys
class Blocked(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("PySide6", "shiboken6"):
            raise ImportError("no Qt here: " + name)
        return None
sys.meta_path.insert(0, Blocked())
spec = importlib.util.spec_from_file_location("bridge", sys.argv[1])
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
b = bridge.Bridge()
size = {"width": 700, "height": 500, "ratio": 1}
for request in ({"op": "boot", "saved": {}}, {"op": "open", "chapter": 3, "size": size}, {"op": "control", "key": "stage", "value": 1},
                {"op": "control", "key": "method", "value": 2}, {"op": "action", "key": "fill_in", "size": size},
                {"op": "action", "key": "why", "size": size}):
    view = json.loads(b.handle(json.dumps(request))[0])
    assert view["error"] == "", view["error"]
gui = ("cover", "lab_views", "lab_window", "main_window", "page_views", "style", "widgets")
loaded = [name for name in sys.modules if name.split(".")[0] in ("PySide6", "shiboken6")
          or name in ["numerical_fundamentals.gui." + g for g in gui]
          or name in ("fundamentals_ui.code", "fundamentals_ui.controls", "fundamentals_ui.base_style", "fundamentals_ui.platform",
                      "matplotlib.backends.backend_qtagg", "numerical_fundamentals.validation")]
print(json.dumps(loaded))
"""
    environment = dict(os.environ, MPLBACKEND="Agg", PYTHONPATH=os.pathsep.join((str(ROOT), str(WEB))))
    done = subprocess.run([sys.executable, "-c", script, str(WEB / "bridge.py")], cwd=ROOT, env=environment, capture_output=True,
                          text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout.strip().splitlines()[-1]) == []


# ------------------------------------------------------------------------------ what the page's policy needs
def test_no_html_of_a_view_carries_an_inline_style():
    """The page's Content-Security-Policy allows no style attribute, and the page strips none: the window's rich text
    (gui/prose.prose_html, read by Qt with its inline line height) reaches the page without it, in a chapter, its code
    panel, and both laboratories apart with theirs."""
    bridge = booted()
    for chapter in CHAPTERS:
        view = ask(bridge, op="open", chapter=chapter)[0]
        opened = ask(bridge, op="code", open=True)[0]
        for found in (view, opened):
            assert "style=" not in json.dumps(found), chapter
    for method, command in (("cholesky", "fill_in"), ("cg", "cg_convergence")):
        view = open_apart(bridge, method, command)[0]
        opened = ask(bridge, op="code", open=True)[0]
        for found in (view, opened):
            assert "style=" not in json.dumps(found), command
        ask(bridge, op="apart_close")


def test_a_command_says_when_it_opens_a_laboratory_apart():
    """The page sends such a command without a size (nothing drawn at the chapter's box), then asks for the layer's
    figure at the box it measures: `apart` is true exactly for the commands whose link is a laboratory apart."""
    bridge = booted()
    ask(bridge, op="open", chapter=3)
    ask(bridge, op="control", key="stage", value=1)
    for method, opens in ((2, "fill_in"), (3, "cg_convergence")):
        view = ask(bridge, op="control", key="method", value=method)[0]
        flagged = [a["key"] for a in view["chapter"]["lab"]["actions"] if a["apart"] and a["visible"]]
        assert len(flagged) == 1, (method, flagged)
        view, pixels, meta = ask(bridge, op="action", key=flagged[0], size=None)
        assert view["apart"]["key"] == opens and pixels is None and meta == {}
        view, pixels, meta = ask(bridge, op="render", size={"width": 900, "height": 600, "ratio": 1})
        assert pixels is not None and meta["surface"] == "apart"
        ask(bridge, op="apart_close")
    view = ask(bridge, op="control", key="method", value=0)[0]
    assert not any(a["apart"] and a["visible"] for a in view["chapter"]["lab"]["actions"])

def test_a_readers_matplotlibrc_does_not_reach_the_figures():
    """The figures are laid out for matplotlib's own settings (DejaVu Sans, its sizes, its hinting): the bridge sets
    them back, whatever matplotlibrc the interpreter found."""
    import matplotlib
    foreign = {"font.family": ["serif"], "font.size": 14.0, "text.hinting": "no_hinting", "figure.dpi": 200.0}
    with matplotlib.rc_context(foreign):
        load().Bridge()
        assert {key: matplotlib.rcParams[key] for key in foreign} == {key: matplotlib.rcParamsDefault[key] for key in foreign}


# ------------------------------------------------------------------------------ the bench's data (web/bench.py)
BENCH_KEYS = {"question", "rules", "scenes", "block", "strip"}
SIGNIFICANT = re.compile(r"\d+(?:\.\d+)?")

def opened(language: str, chapter: int):
    bridge = booted(language)
    view = ask(bridge, op="open", chapter=chapter, size=DESKTOP)[0]
    return bridge, view

def digits_of(text: str) -> int:
    """The significant digits a reading writes: its first number, without the leading zeros of 0.00x."""
    number = SIGNIFICANT.search(text).group()
    return len(number.replace(".", "").lstrip("0")) or 1

def check_bench(item: dict, limit: int = 3) -> None:
    assert set(item) == BENCH_KEYS
    assert item["question"] and len(item["question"]) <= 90
    assert len(item["strip"]) <= 3
    for rule in item["rules"]:
        assert set(rule) == {"text", "name", "color"} and rule["text"] and rule["name"]
    for scene in item["scenes"]:
        assert set(scene) == {"key", "name", "place"} and scene["key"] in load().SCENE_OF.values()
    for reading in item["strip"]:
        assert reading["kind"] in ("text", "chips", "bars") and reading["label"]
        if reading["kind"] == "text":
            assert digits_of(reading["value"]) <= limit or "Q" in reading["label"], reading

def test_bench_is_a_field_of_every_lab_in_both_languages():
    for language in LANGUAGES:
        for chapter in CHAPTERS:
            bridge, view = opened(language, chapter)
            check_bench(lab(view)["bench"])

def test_short_writes_three_significant_digits_with_the_labs_minus():
    import bench
    assert bench.short(0.118034) == "0.118" and bench.short(1.7270) == "1.73" and bench.short(1.7270, 4) == "1.727"
    assert bench.short(-0.5) == "−0.5" and bench.short(0) == "0" and bench.short(1234.5) == "1230"
    assert bench.short(8.37e-10, 2) == "8.4 × 10⁻¹⁰" and bench.short(2.91e-4) == "2.91 × 10⁻⁴"
    assert bench.short(1e-8, 3) == "1 × 10⁻⁸" and bench.short(float("inf")) == "∞" and bench.short(-3e-5) == "−3 × 10⁻⁵"

LINEAR, ROOTS, FITTING, INTERPOLATION, INTEGRATION, EVOLUTION = 3, 2, 4, 5, 6, 7        # the chapters' numbers in the app

def benched(language: str, chapter: int) -> tuple:
    bridge, view = opened(language, chapter)
    check_bench(lab(view)["bench"])
    return bridge, lab(view)["bench"]

def moved(bridge, key: str, value) -> dict:
    bench = choose(bridge, key, value, DESKTOP)
    check_bench(lab(bench)["bench"], 4)
    return lab(bench)["bench"]

def test_bench_of_linear_systems_follows_the_stage_and_the_method():
    for language in LANGUAGES:
        bridge, first = benched(language, LINEAR)
        said = lambda key: i18n.get_text(f"web.bench.q.{key}")        # noqa: E731
        assert first["question"] == said("linear_understand") and first["rules"] == [] and first["scenes"] == [] and first["strip"] == []
        methods = moved(bridge, "stage", "methods")
        assert methods["question"] == said("linear_elimination")
        assert [r["text"] for r in methods["rules"]] == ["E₂ ← E₂ − m·E₁,  m = a₂₁ / a₁₁"]
        assert methods["scenes"] == [{"key": "elimination", "name": i18n.get_text("lab.lin.method.elimination"), "place": "method"}]
        for method, rule, scene in (("lu", "P A = L U;  ", "lu"), ("cholesky", "A = L Lᵀ,  ", "cholesky"),
                                    ("cg", "xₖ₊₁ = xₖ + αₖ pₖ,  rₖ = b − A xₖ", "cg")):
            item = moved(bridge, "method", method)
            assert item["question"] == said(f"linear_{method}") and item["rules"][0]["text"].startswith(rule)
            assert [s["key"] for s in item["scenes"]] == [scene] and item["strip"] == [] and item["block"] is None
        assessed = moved(bridge, "stage", "assess")
        assert assessed["question"] == said("linear_assess")
        assert assessed["rules"][0]["text"] == "‖Δx‖/‖x‖ ≤ κ(A) · ‖Δb‖/‖b‖"
        assert assessed["scenes"][0]["key"] == "conditioning" and assessed["scenes"][0]["place"] == "stage"
        (angle,) = assessed["strip"]
        assert angle["label"] == i18n.get_text("web.bench.angle") and re.fullmatch(r"(≈ \d+°|< 1°)", angle["value"])

def test_the_angle_between_the_equations_closes_as_epsilon_falls():
    bridge, _ = benched("en", LINEAR)
    moved(bridge, "stage", "assess")
    values = bridge.top().control("eps").values
    angle = lambda eps: moved(bridge, "eps", eps)["strip"][0]["value"]        # noqa: E731
    assert angle(max(values)) != angle(min(values))
    assert angle(min(values)) == "< 1°" and angle(max(values)).startswith("≈ ")

def test_bench_of_roots_counts_the_correct_digits():
    for language in LANGUAGES:
        bridge, bench = benched(language, ROOTS)
        names = [i18n.get_text("lab.roots.method.fixed"), i18n.get_text("lab.roots.method.newton")]
        assert bench["question"] == i18n.get_text("web.bench.q.roots")
        assert [r["color"] for r in bench["rules"]] == ["BLUE"] and bench["scenes"][0]["key"] == "newton"
        block = bench["block"]
        assert block["kind"] == "digits" and block["most"] == 15 and block["title"] == i18n.get_text("web.bench.digits")
        assert [row["name"] for row in block["rows"]] == names and [row["color"] for row in block["rows"]] == ["GOLD", "BLUE"]
        assert [item["label"] for item in bench["strip"][:2]] == names and len(bench["strip"]) == 3
        assert bench["strip"][2]["value"] == "|f(xₖ)| < 10⁻⁸"
        fixed = moved(bridge, "method", "fixed")
        assert fixed["rules"][0]["color"] == "GOLD" and fixed["rules"][0]["text"] == "xₖ₊₁ = φ(xₖ),  φ(x) = ∛(2x + 5)"

def test_the_digits_at_the_start_of_chapter_2():
    bridge, _ = benched("en", ROOTS)
    view = ask(bridge, op="control", key="method", value=0, size=DESKTOP)[0]
    state = bridge.top().state
    assert bridge.top().settings["x0"] == state.x0
    rows = {row["name"]: row["values"] for row in lab(view)["bench"]["block"]["rows"]}
    assert rows["Newton"][:3] == sorted(rows["Newton"])[:3] and all(0 <= v <= 15 for v in rows["Newton"])
    assert len(rows["Fixed point"]) == state.fixed.last + 1 and len(rows["Newton"]) == state.newton.last + 1
    bridge.top().settings["x0"] = 3.0
    bridge.top().refresh()
    block = lab(ask(bridge, op="render", size=DESKTOP)[0])["bench"]["block"]
    rows = {row["name"]: row["values"] for row in block["rows"]}
    assert rows["Fixed point"] == [0, 0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 9] and rows["Newton"] == [0, 0, 1, 3, 6, 13]

def test_bench_of_roots_speaks_in_the_labs_numbers():
    import bench as data
    bridge, bench = benched("en", ROOTS)
    state = bridge.top().state
    fixed, newton, stop = bench["strip"]
    assert fixed["value"] == f"|x₁₁ − r| ≈ {data.short(abs(state.fixed.iterates[-1] - 2.0945514815423265), 2)}"
    assert newton["value"].startswith("|x₅ − r| ≈ ") and stop["label"] == "Stop"

def test_the_roots_control_is_called_method_on_the_web():
    for language, word in (("en", "Method"), ("pt_BR", "Método")):
        bridge, view = opened(language, ROOTS)
        assert control(view, "method")["label"] == word
        assert view["texts"]["methods"] == i18n.get_text("web.bench.methods")

def test_bench_of_least_squares_by_mode_and_the_chips_of_the_basis():
    for language in LANGUAGES:
        bridge, bench = benched(language, FITTING)
        assert bench["question"] == i18n.get_text("web.bench.q.ls_points") and bench["scenes"][0]["key"] == "points"
        assert bench["rules"][0]["text"].endswith("rᵢ = yᵢ − g(xᵢ)") and bench["block"] is None
        assert [i["label"] for i in bench["strip"]] == ["S = Σ rᵢ²"]
        function = moved(bridge, "mode", "function")
        assert function["question"] == i18n.get_text("web.bench.q.ls_function") and function["scenes"][0]["key"] == "function"
        assert function["rules"][0]["text"].endswith("‖f − g‖² = ∫₀¹ (f − g)² dx")
        assert function["strip"][0]["label"] == "‖f − g‖²"
        basis = moved(bridge, "mode", "basis")
        assert basis["question"] == i18n.get_text("web.bench.q.ls_basis")
        assert basis["rules"][0]["text"] == "g = c₀φ₀ + c₁φ₁" and basis["scenes"][0]["place"] == "mode"
        chips, measure = basis["strip"]
        assert chips["kind"] == "chips" and chips["label"] == i18n.get_text("web.bench.chips") and measure["label"] == "‖f − g‖²"
        assert [c["name"] for c in chips["chips"]] == ["c₀", "c₁"] and chips["chips"][-1]["status"] == "new"
        assert chips["chips"][-1]["word"] == i18n.get_text("web.bench.chip.new")
        assert moved(bridge, "count", 3)["rules"][0]["text"] == "g = c₀φ₀ + c₁φ₁ + c₂φ₂"

def test_the_chips_say_what_adding_a_function_leaves_alone():
    bridge, _ = benched("en", FITTING)
    moved(bridge, "mode", "basis")
    for kind, scene in (("monomial", "orthogonal"), ("orthogonal", "orthogonal")):
        moved(bridge, "kind", kind)
        for count in (1, 2, 3):
            item = moved(bridge, "count", count)
            chips = item["strip"][0]["chips"]
            assert len(chips) == count and item["scenes"][0]["key"] == scene
            assert chips[-1]["status"] == "new" and all(c["status"] in ("kept", "changed") for c in chips[:-1])
            if kind == "orthogonal":
                assert all(c["status"] == "kept" for c in chips[:-1]), "an orthogonal basis keeps every coefficient"
            elif count > 1:
                assert any(c["status"] == "changed" for c in chips[:-1]), "monomials recompute the others"
    assert [c["word"] for c in moved(bridge, "count", 1)["strip"][0]["chips"]] == ["new"]
    for kind in ("monomial", "orthogonal"):                      # x² lies in the span of three functions: no round-off shown
        moved(bridge, "kind", kind)
        assert moved(bridge, "count", 3)["strip"][1]["value"] == "≈ 0"
        assert moved(bridge, "count", 2)["strip"][1]["value"] == "0.00556"

def test_bench_of_interpolation_has_the_bars_of_the_error_against_n():
    for language in LANGUAGES:
        bridge, bench = benched(language, INTERPOLATION)
        assert bench["rules"][0]["color"] == "BLUE" and bench["scenes"][0] == {
            "key": "polynomial", "name": i18n.get_text("lab.interp.strategy_button.lagrange"), "place": "strategy"}
        error, data, bars = bench["strip"]
        assert error["label"] == i18n.get_text("web.bench.error_max") and data["label"] == i18n.get_text("web.bench.data_used")
        assert bars["kind"] == "bars" and len(bars["bars"]) == 19 and bars["current"] == 2 and bars["color"] == "BLUE"
        assert all(0.04 <= h <= 1 for h in bars["bars"])
        assert bars["bars"][-1] > bars["bars"][2], "equally spaced nodes: the error grows with n (Runge)"
        linear = moved(bridge, "strategy", "linear")
        assert linear["rules"][0]["color"] == "GOLD" and linear["scenes"][0]["key"] == "linear"
        assert linear["strip"][2]["bars"][-1] < linear["strip"][2]["bars"][0]
        hermite = moved(bridge, "strategy", "hermite")
        assert hermite["rules"][0]["color"] == "GREEN" and hermite["scenes"][0]["key"] == "hermite"
        assert hermite["strip"][1]["value"] == i18n.get_text("lab.interp.metric.data_slopes", n=5)

def test_the_bars_follow_the_nodes_distribution_and_leave_when_nodes_are_dragged():
    bridge, bench = benched("en", INTERPOLATION)
    uniform = bench["strip"][2]["bars"]
    chebyshev = moved(bridge, "distribution", "chebyshev")["strip"][2]["bars"]
    assert uniform != chebyshev and chebyshev[-1] < uniform[-1]
    moved(bridge, "n", 7)
    view = bridge.top()
    view.settings["positions"] = list(view.state.active.nodes)
    view.settings["positions"][2] += 0.01
    view.refresh()
    item = lab(ask(bridge, op="render", size=DESKTOP)[0])["bench"]
    assert [reading["kind"] for reading in item["strip"]] == ["text", "text"]

def test_bench_of_integration_places_the_weights():
    for language in LANGUAGES:
        bridge, bench = benched(language, INTEGRATION)
        assert bench["question"] == i18n.get_text("web.bench.q.quad_rules") and bench["rules"] == []
        block = bench["block"]
        assert block["kind"] == "weights" and block["title"] == i18n.get_text("web.bench.weights")
        assert [row["color"] for row in block["rows"]] == ["GOLD", "GREEN", "BLUE"]
        assert [row["focus"] for row in block["rows"]] == [True, False, False]
        for row in block["rows"]:
            assert len(row["nodes"]) == len(row["sizes"]) == 5 and all(0 <= v <= 1 for v in row["nodes"] + row["sizes"])
        assert block["rows"][0]["nodes"] == [0.0, 0.25, 0.5, 0.75, 1.0]
        assert max(max(row["sizes"]) for row in block["rows"]) == 1.0
        (reading,) = bench["strip"]
        assert reading["label"] == f"Q · {i18n.get_text('lab.int.method.trapezoidal')}" and reading["value"].startswith("≈ ")
        assert digits_of(reading["value"]) == 4 and bench["scenes"][0]["key"] == "trapezoidal"
        gauss = moved(bridge, "method", "gauss_legendre")
        assert [row["focus"] for row in gauss["block"]["rows"]] == [False, False, True] and gauss["scenes"][0]["key"] == "gauss_legendre"
        assert gauss["strip"][0]["label"].endswith(i18n.get_text("lab.int.method.gauss_legendre"))
        errors = ask(bridge, op="action", key="errors", size=DESKTOP)[0]
        assert lab(errors)["bench"]["question"] == i18n.get_text("web.bench.q.quad_errors")

def test_the_weights_of_simpson_are_its_one_four_two_pattern():
    bridge, _ = benched("en", INTEGRATION)
    block = moved(bridge, "method", "simpson")["block"]
    simpson = block["rows"][1]
    assert simpson["focus"] and simpson["sizes"][1] > simpson["sizes"][2] > simpson["sizes"][0]
    assert abs(simpson["sizes"][1] ** 2 / simpson["sizes"][2] ** 2 - 2.0) < 1e-3

def test_bench_of_the_odes_has_two_rules_and_a_ruler():
    for language in LANGUAGES:
        bridge, bench = benched(language, EVOLUTION)
        assert bench["question"] == i18n.get_text("web.bench.q.ode")
        assert [(r["name"], r["color"]) for r in bench["rules"]] == [("Euler", "GOLD"), ("RK4", "BLUE")]
        assert [(s["key"], s["place"]) for s in bench["scenes"]] == [("euler", "rules"), ("rk4", "rules")]
        block = bench["block"]
        assert block["kind"] == "ruler" and block["label"] == "h·λ = 0.5" and block["value"] == 0.5 and block["most"] == 4
        assert [(z["from"], z["to"]) for z in block["zones"]] == [(0, 1), (1, 2), (2, 4)]
        assert block["zones"][0]["word"] == i18n.get_text("web.bench.zone.decays")
        assert block["marks"] == [{"at": 2.79, "name": "RK4", "color": "BLUE"}]
        euler, rk4 = bench["strip"]
        assert euler["label"] == "Euler" and euler["value"] == i18n.get_text("web.bench.cost", error="0.118", n=8)
        assert rk4["label"] == "RK4" and "32" in rk4["value"] and "2.91 × 10⁻⁴" in rk4["value"]
        stable = ask(bridge, op="action", key="stability", size=DESKTOP)[0]
        assert lab(stable)["bench"]["block"]["label"] == "h·λ = 2.7"
        assert lab(stable)["bench"]["block"]["value"] == 4 / 6 * 4

def test_the_ode_scenes_put_the_examined_method_first():
    bridge, _ = benched("en", EVOLUTION)
    bridge.top().settings["focus"] = "rk4"
    bridge.top().refresh()
    item = lab(ask(bridge, op="render", size=DESKTOP)[0])["bench"]
    assert [s["key"] for s in item["scenes"]] == ["rk4", "euler"] and len(item["rules"]) == 2

# The states that offer "How it works", by chapter: the control (key, index) pairs that reach each one.
SCENE_STATES = {LINEAR: [[("stage", 1), ("method", m)] for m in range(4)] + [[("stage", 2)]],
                ROOTS: [[("method", 0)], [("method", 1)]],
                FITTING: [[("mode", 0)], [("mode", 1)], [("mode", 2), ("kind", 0)], [("mode", 2), ("kind", 1)]],
                INTERPOLATION: [[("strategy", i)] for i in range(3)], INTEGRATION: [[("method", i)] for i in range(3)],
                EVOLUTION: [[]]}

def test_every_scene_the_bench_offers_is_one_web_scenes_builds():
    """Each state that offers "How it works" (chapter 1's stages and four methods, both root finders, the three modes and
    both bases of least squares, the three strategies, the three rules, Euler and RK4, the fill-in layer) names scenes
    that web/scenes registers, and together they are every scene it registers."""
    import scenes
    built, seen = set(scenes.keys()), set()
    for chapter, cases in SCENE_STATES.items():
        bridge = booted("pt_BR")
        for case in cases:
            ask(bridge, op="open", chapter=chapter, size=DESKTOP)
            view = None
            for key, index in case:
                view = ask(bridge, op="control", key=key, value=index, size=DESKTOP)[0]
            view = view or ask(bridge, op="render", size=DESKTOP)[0]
            offered = [scene["key"] for scene in lab(view)["bench"]["scenes"]]
            assert offered and set(offered) <= built, (chapter, case, offered)
            seen.update(offered)
    view = open_apart(booted("pt_BR"), "cholesky", "fill_in")[0]
    seen.update(scene["key"] for scene in lab(view)["bench"]["scenes"])
    assert seen == built

@pytest.mark.parametrize("language", LANGUAGES)
def test_a_control_that_carries_a_pill_has_a_label(language):
    """On the desktop's aside a scene's pill sits at the right of its control's label line: a control the window leaves
    unnamed (chapter 1's stage and method, chapter 3's mode, chapter 4's strategy, the fill-in's order) gets the web's own label, in the
    language on screen, so that the pill never floats alone between two controls."""
    bridge_module = load()
    for chapter, cases in SCENE_STATES.items():
        bridge = booted(language)
        for case in cases:
            view = ask(bridge, op="open", chapter=chapter, size=DESKTOP)[0]
            for key, index in case:
                view = ask(bridge, op="control", key=key, value=index, size=DESKTOP)[0]
            for scene in lab(view)["bench"]["scenes"]:
                if scene["place"] == "rules":
                    continue
                carrier = control(view, scene["place"])
                assert carrier["visible"] and carrier["label"].strip(), (language, chapter, case, scene)
    view = open_apart(booted(language), "cholesky", "fill_in")[0]
    places = [scene["place"] for scene in lab(view)["bench"]["scenes"]]
    assert places and all(control(view, place)["label"].strip() for place in places)
    assert all(key in i18n.catalog(language) for key in bridge_module.LABEL_OF.values())

def test_the_lessons_in_series_are_named_by_one_rule():
    """bench.SERIES names the controls whose values are lessons in an order (chapter 1's stage, chapter 3's mode): each
    is a `buttons` control of a laboratory of explorers.LABS with at least two values."""
    bench = load().bench
    assert bench.SERIES == {("linear.overview", "stage"), ("least_squares.overview", "mode")}
    for lab_key, key in bench.SERIES:
        found = next(c for c in LABS[lab_key]().controls if c.key == key)
        assert found.buttons and not found.check and len(found.values) >= 2, (lab_key, key)

@pytest.mark.parametrize("language", LANGUAGES)
def test_a_buttons_control_says_whether_its_values_are_lessons_in_series(language):
    """Every `buttons` control of every chapter and of the two laboratories apart carries `series`: true only for the
    lessons of bench.SERIES, which the bench labels "Lesson" in the language on screen; every other choice (methods,
    strategies, rules, functions, bases) is false, options side by side. Only `buttons` controls carry it."""
    bridge_module = load()
    bridge = booted(language)
    seen = set()
    views = [ask(bridge, op="open", chapter=n, size=DESKTOP)[0] for n in CHAPTERS]
    views += [open_apart(booted(language), "cholesky", "fill_in")[0], open_apart(booted(language), "cg", "cg_convergence")[0]]
    for view in views:
        surface = view["apart"] if view["top"] == "apart" else view["chapter"]
        for item in surface["lab"]["controls"]:
            if item["kind"] != "buttons":
                assert "series" not in item, (surface["lab_key"], item["key"])
                continue
            assert item["series"] is ((surface["lab_key"], item["key"]) in bridge_module.bench.SERIES), (surface["lab_key"], item["key"])
            if item["series"]:
                seen.add((surface["lab_key"], item["key"]))
                assert item["label"] == i18n.get_text("web.bench.lesson") and len(item["names"]) >= 2
    assert seen == bridge_module.bench.SERIES

def test_the_errors_tab_is_the_labs_own_toggle_and_only_the_workbench_takes_it():
    """lab.js's PLACES names chapter 5's errors command as the workbench's tab "Errors": it is a toggle command of that
    laboratory, and only the workbench (which builds the tablist) takes it out of the commands; the scrolling page of a
    phone in landscape keeps it as a chip, so the errors view is always reachable."""
    script = (WEB / "shell" / "lab.js").read_text(encoding="utf-8")
    places = re.search(r"const PLACES = \{(.*?)\n  \};", script, re.S)
    assert places, "lab.js has no PLACES"
    tabs = dict(re.findall(r'"([\w.]+)":\s*\{[^}]*\btab:\s*"(\w+)"', places.group(1)))
    assert tabs == {"integration.overview": "errors"}
    seen = set()
    bridge = booted("en")
    for number in (LINEAR, ROOTS, FITTING, INTERPOLATION, INTEGRATION, EVOLUTION):
        view = ask(bridge, op="open", chapter=number, size=DESKTOP)[0]
        key = view["chapter"]["lab_key"]
        if key in tabs:
            assert action(view, tabs[key])["toggle"], key
            seen.add(key)
    assert seen == set(tabs)
    assert 'mode === "bench" && a.key === n.tabKey' in script, "only the workbench takes the errors command as a tab"

def test_bench_of_the_layers_apart():
    for language in LANGUAGES:
        bridge = booted(language)
        view = open_apart(bridge, "cholesky", "fill_in")[0]
        item = lab(view)["bench"]
        check_bench(item)
        assert item["question"] == i18n.get_text("web.bench.q.fill_in") and view["top"] == "apart"
        assert [s["key"] for s in item["scenes"]] == ["fill_in"] and item["scenes"][0]["place"] == "order"
        assert [r["label"] for r in item["strip"]] == [m.title for m in bridge.apart.view.lab.metrics(bridge.apart.view.state)[:3]]
        assert item["rules"] == [] and item["block"] is None
        ask(bridge, op="apart_close", size=DESKTOP)
        view = open_apart(bridge, "cg", "cg_convergence")[0]
        item = lab(view)["bench"]
        check_bench(item)
        assert view["top"] == "apart" and item["scenes"] == [] and item["question"] == i18n.get_text("web.bench.q.cg")
        kappa, iterations = item["strip"]
        assert re.fullmatch(r"~10[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+ → ~10[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", kappa["value"])
        assert re.fullmatch(r"\d+ → \d+", iterations["value"]) and iterations["label"] == i18n.get_text("web.bench.cg_iterations")

def test_a_bench_costs_under_five_milliseconds_after_its_first_call():
    import time

    import bench
    bridge = load().Bridge()
    ask(bridge, op="boot", saved={}, language="en-US", motion=True)
    for chapter in CHAPTERS:
        ask(bridge, op="open", chapter=chapter, size=DESKTOP)
        view = bridge.top()
        bench.build(view.key, view.lab, view.state, view.settings)                  # the first call: the bars of chapter 4
        start = time.perf_counter()
        for _ in range(20):
            bench.build(view.key, view.lab, view.state, view.settings)
        assert (time.perf_counter() - start) / 20 < 0.005, chapter
    ask(bridge, op="open", chapter=FITTING, size=DESKTOP)
    ask(bridge, op="control", key="mode", value=2, size=DESKTOP)
    view = bridge.top()
    start = time.perf_counter()
    for _ in range(20):
        bench.build(view.key, view.lab, view.state, view.settings)
    assert (time.perf_counter() - start) / 20 < 0.005
