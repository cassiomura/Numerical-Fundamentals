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
a malformed request with an error and never raises, and imports no Qt. Not a window test: matplotlib draws with Agg.
Two checks compare the bridge's copies of the window's numbers with the window's own modules (Qt): they are skipped where
the window tests are (no PySide6, or CI).
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui.code_notes import anchor_lines, readable_source
from numerical_fundamentals.gui.lab_code import CHAPTER_READINGS, READINGS, reading_for

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DESKTOP = {"width": 1100, "height": 700, "ratio": 1.0}
PHONES = (360, 390, 412)
LANGUAGES = ("en", "pt_BR")
ON_CI = bool(os.environ.get("CI"))
VIEW_FIELDS = {"app", "surface", "language", "bar", "persist", "texts", "geometry", "cover", "chapter", "code", "apart", "top",
               "error"}
LAB_FIELDS = {"controls", "actions", "restore", "lead", "metrics", "note", "caption", "alert", "table", "tip", "cursor",
              "draggable", "holding", "playing", "layout"}

def load():
    """web/bridge.py (web/ is not a package), imported once."""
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
    assert cover["title"] == i18n.get_text("cover.title") and cover["lead"] == i18n.get_text("cover.lead")
    assert [card["chapter"] for card in cover["cards"]] == list(CHAPTERS)
    assert [card["label"] for card in cover["cards"]] == [chapter.label for chapter in CHAPTERS.values()]
    for card in cover["cards"]:
        n = card["chapter"]
        assert card["title"] and card["role"] == i18n.get_text(f"cover.role.{n}")
        assert card["methods"] == i18n.get_text(f"web.cover.methods.{n}") and " · " in card["methods"]
        assert card["picture"] == f"covers/{language}/{n}.webp"                  # web/build.py renders it from the lab
    from numerical_fundamentals import __version__
    assert cover["version"].endswith(__version__) and cover["about"]["version"] == cover["version"]
    assert cover["about"]["author_url"].startswith("https://")
    assert cover["source"]["url"] == "https://github.com/cassiomura/Numerical-Fundamentals" and cover["source"]["label"]
    assert cover["reference"] == i18n.get_text("web.cover.reference") and "{title}" in cover["reference"]   # cover.js sets the title
    visit = cover["visit"]                                                      # progress is a colour and a "Continue"
    assert "{n}" in visit["visited_count"] and "{total}" in visit["visited_count"]
    assert "{chapter}" in visit["resume"] and "{chapter}" in visit["begin"] and visit["unlocked"]
    assert set(visit["states"]) == {"visited", "current", "unseen"} and all(visit["states"].values())
    bar = view["bar"]
    assert bar["home"]["current"] and not any(chapter["current"] for chapter in bar["chapters"])
    assert all(chapter["title"] and chapter["brief"] for chapter in bar["chapters"])     # a pill's long and short names
    assert [option["code"] for option in bar["language"]["options"]] == list(i18n.LANGUAGES)
    assert all(view["texts"].values()) and view["texts"]["busy"] == i18n.get_text("web.busy")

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
    if bridge.top().lab.restore:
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

# ------------------------------------------------------------------------------ the bridge and the window
@pytest.mark.gui
@pytest.mark.skipif(ON_CI, reason="no display on CI: skipped as the window tests are")
def test_the_laboratories_apart_and_the_numbers_are_the_windows():
    pytest.importorskip("PySide6")
    from numerical_fundamentals.gui import lab_views, page_views, widgets
    from numerical_fundamentals.gui import lab_code, lab_window
    bridge = load()
    assert bridge.APART is lab_code.APART is lab_window.APART                    # one registry, read by both
    # the web's cover and bar are its own (2.0): only the code panel's width is the window's
    assert set(bridge.GEOMETRY) == {"code"}
    assert bridge.GEOMETRY["code"]["width"] == widgets.CODE_PANEL_WIDTH
    assert bridge.MANY_COMMANDS == lab_views.MANY_COMMANDS
    # the numbers the style sheet holds itself: the chapter's column, the table beside the figure
    lab_css = (WEB / "shell" / "lab.css").read_text(encoding="utf-8")
    assert f"width: min({page_views.OVERVIEW_COLUMN}px," in lab_css
    assert f".lab-table.beside {{ flex: 0 0 {lab_views.BESIDE_WIDTH}px;" in lab_css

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
    environment = dict(os.environ, MPLBACKEND="Agg", PYTHONPATH=str(ROOT))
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
