# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_web_numbers.py
# ==============================================================================
"""
The numbers on the screen against the same Python outside the browser. The built site opens in a real browser, on
Pyodide; the test walks through every chapter and both laboratories apart as a reader does (every option, sliders,
commands, the arrow keys, a drag on the figure, Restore; the first state of each chapter on a phone too). Every request
the page sent is given, in the same order, to the repository's own bridge in CPython (the twin), and after each step:
- the VALUES: the laboratory's settings and state and what its figure draws (curves, points, areas, texts), taken in
  full precision from both sides, equal within 1e-9 relative (`close`);
- the VIEW: every answer the page received, its texts equal character by character, its numbers as above;
- the SCREEN: the page's own text (the strip, the question and its note, the table, the controls' values, the block,
  the alert, the measures of "About the experiment") equal to the twin's texts, no other number in sight, and the
  picture on the canvas the very pixels the browser's Python drew.
A planted error, one in a method and one in the page, must be found (the last test).

Nothing here is ever skipped: without Playwright, a browser or Pyodide the tests FAIL and say what to do. The browser
is NF_BROWSER (a path), else the container's Chromium, else the computer's Chrome or Edge (none is downloaded). Pyodide
comes from jsDelivr, as for a reader; NF_PYODIDE names a folder with the files of its release, for a machine that
cannot reach jsDelivr.
"""
import functools
import html
import http.server
import json
import math
import os
import re
import shutil
import sys
import threading
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pytest

from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import linear_systems_cg
from tests.test_web_build import load

RELATIVE = 1e-9
# What is left of a subtraction of nearly equal numbers (an error, a residual) is round-off, and the last bit of cos or exp
# is not the same in WebAssembly, Windows and Linux: 2.09e-14 there, 2.13e-14 here. Two numbers this near (64 eps_mach)
# are equal whatever their size; a TEXT that differs so is accepted and told in a warning, never in silence.
ROUND_OFF = 64 * sys.float_info.epsilon
CONTAINER = Path("/opt/pw-browsers/chromium")
DESKTOP, PHONE = {"width": 1440, "height": 900}, {"width": 390, "height": 844}
START, STEP = 240_000, 60_000                                       # ms: Pyodide's download and start; one answer

# Every request of the page and every answer of the worker, kept in the page as they pass.
TAP = """
window.wire = { asked: [], answered: {}, ready: 0 };
window.Worker = class extends window.Worker {
  constructor(...args) {
    super(...args);
    this.addEventListener("message", (event) => {
      const message = event.data || {};
      if (message.type === "reply") window.wire.answered[message.id] = { text: message.text, error: message.error || "" };
      if (message.type === "failed") window.wire.failed = message.error;
    });
  }
  postMessage(message, ...rest) {
    if (message && message.type === "ask") window.wire.asked.push([message.id, JSON.stringify(message.request)]);
    super.postMessage(message, ...rest);
  }
};
"""

# The numbers behind the screen, as {path: value}: the same source runs in the worker's Python and in this one.
VALUES = '''
import hashlib, json
import numpy as np

def walk(found, path, value, depth=0):
    if value is None or isinstance(value, (bool, int, float, str)):
        found[path] = value
    elif isinstance(value, np.generic):
        found[path] = value.item()
    elif isinstance(value, np.ndarray):
        walk(found, path, value.tolist(), depth)
    elif isinstance(value, dict):
        for key in value:
            walk(found, f"{path}[{key}]", value[key], depth + 1)
    elif isinstance(value, (set, frozenset)):
        walk(found, path, sorted(value, key=repr), depth)
    elif isinstance(value, (list, tuple)):
        found[path + ".length"] = len(value)
        for index, item in enumerate(value):
            walk(found, f"{path}[{index}]", item, depth + 1)
    elif callable(value):
        found[path] = "function"
    elif hasattr(value, "__dict__") and depth < 12:
        for key in vars(value):
            walk(found, f"{path}.{key}", vars(value)[key], depth + 1)
    else:
        raise TypeError(f"{path}: a {type(value).__name__} is compared with nothing")

def outline(points):
    """A closed outline from its lowest left corner, always the same way round: a band is a polygon in one matplotlib and
    a rectangle in another, with other corners first."""
    points = [tuple(map(float, p)) for p in points]
    if len(points) not in (4, 5):
        return points
    points = points[:4]
    corner = min(range(4), key=lambda i: (round(points[i][0], 9), round(points[i][1], 9)))
    points = points[corner:] + points[:corner]
    return points if points[1] <= points[3] else [points[0], *points[:0:-1]]

def values(bridge):
    found, view = {}, bridge.top()
    walk(found, "settings", view.settings)
    walk(found, "state", view.state)
    for a, ax in enumerate(view.figure.axes):
        for i, line in enumerate(ax.lines):
            walk(found, f"axes[{a}].line[{i}]", np.asarray(line.get_xydata(), float))
        for i, patch in enumerate(ax.patches):
            walk(found, f"axes[{a}].patch[{i}]", outline(patch.get_patch_transform().transform(patch.get_path().vertices)))
        for i, group in enumerate(ax.collections):
            walk(found, f"axes[{a}].points[{i}]", np.asarray(group.get_offsets(), float))
            for j, path in enumerate(group.get_paths()):
                walk(found, f"axes[{a}].area[{i}][{j}]", path.vertices)
        walk(found, f"axes[{a}].texts", [text.get_text() for text in ax.texts if text.get_visible()])
        walk(found, f"axes[{a}].titles", [ax.get_title(), ax.get_title("left"), ax.get_title("right"), ax.get_xlabel(), ax.get_ylabel()])
        walk(found, f"axes[{a}].limits", [*ax.get_xlim(), *ax.get_ylim()])
        legend = ax.get_legend()
        walk(found, f"axes[{a}].legend", [text.get_text() for text in legend.get_texts()] if legend else [])
    walk(found, "figure.texts", [text.get_text() for text in view.figure.texts if text.get_visible()])
    return json.dumps(found)

def picture(bridge):
    pixels = np.ascontiguousarray(bridge.top().canvas.buffer_rgba())
    return hashlib.sha256(pixels.tobytes()).hexdigest()
'''

# In the worker: its own `pyodide` and `bridge`, the ones the page uses.
IN_WORKER = """([source, name]) => {
  if (!self.probe) { self.probe = pyodide.toPy({}); pyodide.runPython(source, { globals: self.probe }); }
  return self.probe.get(name)(bridge);
}"""

# What the reader sees of the topmost laboratory: the parts by name, and every text in sight that has a digit.
SCREEN = r"""async () => {
  const root = document.querySelector("#apart:not([hidden])") || document.getElementById("chapter");
  const seen = (node) => !!node && node.checkVisibility();
  const say = (node) => node.textContent.replace(/\s+/g, " ").trim();
  const all = (query, from = root) => [...from.querySelectorAll(query)];
  const one = (query) => { const node = all(query).find(seen); return node ? say(node) : ""; };
  const about = all(".about-button").find(seen);
  if (about) about.click();
  const controls = {};
  for (const node of all('[data-focus^="c:"]').filter(seen)) {
    const [, key, index] = node.dataset.focus.split(":");
    if (node.type === "range") {
      const value = node.closest(".lab-control").querySelector(".lab-value");
      controls[key] = { index: Number(node.value), top: Number(node.max), text: say(value) };
    } else if (node.type === "checkbox") controls[key] = { checked: node.checked };
    else {
      controls[key] = controls[key] || { names: [], index: -1 };
      controls[key].names.push(say(node.querySelector(".step-name, .segment-text > span:first-child")));
      if (node.getAttribute("aria-checked") === "true") controls[key].index = Number(index);
    }
  }
  const height = (node) => parseFloat(node.style.getPropertyValue("--h"));
  const strip = all(".strip-item").filter(seen).map((item) => ({
    kind: item.dataset.kind, label: say(item.querySelector(".strip-label")),
    value: all(".strip-value", item).map(say).join(), chips: all(".strip-chip", item).map((chip) => [say(chip.firstChild), say(chip.lastChild)]),
    bars: all(".strip-bar", item).map(height), current: all(".strip-bar", item).findIndex((bar) => bar.classList.contains("current")) }));
  const place = (node, name) => parseFloat(node.style.getPropertyValue(name));
  const block = all(".bench-block").filter(seen).map((node) => ({
    title: all(".block-title", node).map(say).join(), label: all(".ruler-label", node).map(say).join(),
    names: all(".block-name", node).map(say), said: node.getAttribute("aria-label") || "",
    digits: all(".digits-bars", node).map((row) => row.getAttribute("aria-label")),
    heights: all(".digits-row", node).map((row) => all(".digits-bar", row).map(height)),
    weights: all(".weights-row", node).map((row) => all(".weights-dot", row).map((dot) => [place(dot, "--x"), place(dot, "--d")])),
    dot: all(".ruler-dot", node).map((dot) => place(dot, "--x")) }));
  const table = all(".lab-table-grid").filter(seen).map((grid) => [...grid.rows].map((row) => [...row.cells].map(say)));
  const measures = all(".about-measure").filter(seen).map(say);
  const texts = [], walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (/\d/.test(node.data) && seen(node.parentElement) && !node.parentElement.matches(".step-mark, .ruler-tick")) texts.push(node.data.replace(/\s+/g, " ").trim());
  }
  const canvas = all("canvas.lab-canvas").find(seen);
  let picture = "";
  if (canvas) {
    const pixels = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
    picture = [...new Uint8Array(await crypto.subtle.digest("SHA-256", pixels))].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  const found = { controls, strip, block, table, measures, texts, picture, question: one(".question, .exp-question"),
                  note: one(".question-note, .exp-note"), alert: one(".lab-alert"), caption: one(".about-caption") };
  if (about) about.click();
  if (about && all(".about-pop").some(seen)) document.querySelector(".about-pop-close").click();
  return found;
}"""

# No request waits or is in flight, no motion plays, and it has been so for 120 ms (a resized figure asks after 90).
SETTLED = """() => {
  const view = NF.view, top = view && (view.apart || view.chapter);
  const rest = wire.failed || (wire.asked.length && NF.settled() && !(top && top.lab.playing) && document.getElementById("loading").hidden);
  if (!rest || wire.seen !== wire.asked.length) { wire.seen = wire.asked.length; wire.since = performance.now(); return false; }
  return performance.now() - wire.since > 120;
}"""

# ------------------------------------------------------------------------------ the comparison
def close(a, b) -> bool:
    """Two numbers of the two sides equal: the same, or within RELATIVE of the larger, or apart by round-off alone."""
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(a, str) or isinstance(b, str) or a is None or b is None:
            return False
        return a == b or (math.isnan(a) and math.isnan(b)) or abs(a - b) <= max(RELATIVE * max(abs(a), abs(b)), ROUND_OFF)
    return type(a) is type(b) and a == b

def differences(path: str, browser, python) -> list[str]:
    """Where two JSON values differ, each with its path and both values."""
    if isinstance(browser, dict) and isinstance(python, dict):
        found = [f"{path}: {key!r} on one side only" for key in sorted(set(browser) ^ set(python))]
        return found + [line for key in browser if key in python for line in differences(f"{path}.{key}", browser[key], python[key])]
    if isinstance(browser, list) and isinstance(python, list):
        if len(browser) != len(python):
            return [f"{path}: {len(browser)} items in the browser, {len(python)} in Python"]
        return [line for i, (a, b) in enumerate(zip(browser, python, strict=True)) for line in differences(f"{path}[{i}]", a, b)]
    return [] if close(browser, python) or round_off(browser, python) else [f"{path}: browser {browser!r}, Python {python!r}"]

SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
POWER = re.compile(r" × 10(?:<sup>([−-]?\d+)</sup>|([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)|\^\{([−-]?\d+)\})")
NUMBER = re.compile(r"[−-]?\d+(?:\.\d+)?(?:e-?\d+)?")

def apart(browser, python) -> list[tuple[str, str]] | None:
    """The numbers two texts with the same words write differently; None when they are not two such texts."""
    if not (isinstance(browser, str) and isinstance(python, str)):
        return None
    a, b = (POWER.sub(lambda m: "e" + next(filter(None, m.groups())).translate(SUPERSCRIPTS).replace("−", "-"), text)
            for text in (browser, python))
    if NUMBER.sub("#", a) != NUMBER.sub("#", b):
        return None
    return [(x, y) for x, y in zip(NUMBER.findall(a.replace("−", "-")), NUMBER.findall(b.replace("−", "-")), strict=True) if x != y]

def round_off(browser, python) -> bool:
    """Two texts with the same words whose numbers, where they are not written alike, are apart by round-off alone."""
    pairs = apart(browser, python)
    return pairs is not None and all(abs(float(x) - float(y)) <= ROUND_OFF for x, y in pairs)

def plain(text: str) -> str:
    """The words of a field of the view, HTML or not, as the page's textContent gives them."""
    return " ".join(html.unescape(re.sub(r"<[^>]*>", "", text)).split())

def percent(value: float) -> float:
    return 100 * min(max(value, 0.0), 1.0)

def near(shown: list, wanted: list, digits: float) -> bool:
    """Sizes of the page, written with a fixed number of decimals: `digits` is half a unit of the last."""
    return len(shown) == len(wanted) and all(abs(a - b) <= digits * 1.001 for a, b in zip(shown, wanted, strict=True))

FIGURE_TAB, EXPERIMENT_TAB = ("alert", "controls", "table", "strip"), ("question", "note", "caption", "measures", "blocks")

def on_screen(screen: dict, view: dict, part: str = "") -> list[str]:
    """What the page shows against the answer it was given (which `settle` compares with the twin's), character by character.
    part: the phone's tab on show, which holds only its own parts."""
    away = {"tab:figure": EXPERIMENT_TAB, "tab:experiment": FIGURE_TAB}.get(part, ())
    place = view["apart"] or view["chapter"]
    lab, found = place["lab"], []

    def same(name: str, shown, wanted) -> None:
        if name in away:
            assert not shown, f"{name} is in sight on the phone's other tab"
        elif shown != wanted:
            found.append(f"screen {name}: shows {shown!r}, its view says {wanted!r}")
    bench = lab["bench"]
    same("question", screen["question"], plain(bench["question"]))
    same("note", screen["note"], plain(lab["note"]["text"]))
    same("alert", screen["alert"], plain(lab["alert"]["text"]) if lab["alert"] else "")
    same("caption", screen["caption"], plain(lab["caption"]["text"]))
    same("measures", screen["measures"], [plain(f"{m['title']}: {m['value']}" + (f" · {m['detail']}" if m["detail"] else ""))
                                          for m in lab["metrics"]])
    wanted = {}
    for item in lab["controls"]:
        if item["visible"]:
            keys = {"check": ("checked",), "buttons": ("names", "index"), "slider": ("index", "top", "text")}[item["kind"]]
            wanted[item["key"]] = {key: plain(item[key]) if key == "text" else item[key] for key in keys}
    same("controls", screen["controls"], wanted)
    table = lab["table"]
    rows = [[table["columns"], *table["rows"], *([table["total"]] if table["total"] else [])]] if table else []
    same("table", screen["table"], [[[plain(cell) for cell in row] for row in grid] for grid in rows])
    same("strip", [(item["kind"], item["label"]) for item in screen["strip"]], [(i["kind"], plain(i["label"])) for i in bench["strip"]])
    for shown, item in zip(screen["strip"], bench["strip"], strict=False):
        if item["kind"] == "text":
            same("strip value", shown["value"], plain(item["value"]))
        elif item["kind"] == "chips":
            same("strip chips", shown["chips"], [[chip["name"], chip["word"]] for chip in item["chips"]])
        else:
            same("strip bar", shown["current"], item["current"])
            if not near(shown["bars"], [percent(h) for h in item["bars"]], 0.005):
                found.append(f"screen strip bars: shows {shown['bars']}, its view says {item['bars']}")
    block = bench["block"]
    same("blocks", len(screen["block"]), 1 if block else 0)
    if block and screen["block"]:
        shown = screen["block"][0]
        if block["kind"] == "ruler":
            same("ruler", shown["label"], plain(block["label"]))
            same("ruler's words", shown["said"].split(";")[0], plain(block["label"]))
            if not near(shown["dot"], [percent(block["value"] / block["most"])], 0.005):
                found.append(f"screen ruler: at {shown['dot']}, its view says {block['value']}")
        else:
            same("block", (shown["title"], shown["names"]), (plain(block["title"]), [row["name"] for row in block["rows"]]))
        if block["kind"] == "digits":
            same("digits", shown["digits"], [f"{row['name']}: {', '.join(map(str, row['values']))}" for row in block["rows"]])
            for bars, row in zip(shown["heights"], block["rows"], strict=False):
                if not near(bars, [percent(v / block["most"]) for v in row["values"]], 0.005):
                    found.append(f"screen digits' bars: {bars} for {row['values']}")
        elif block["kind"] == "weights":
            for dots, row in zip(shown["weights"], block["rows"], strict=False):
                if not (near([x for x, _ in dots], [percent(x) for x in row["nodes"]], 0.005)
                        and near([d for _, d in dots], [4 + 14 * size for size in row["sizes"]], 0.05)):
                    found.append(f"screen weights of {row['name']}: {dots}")
    pieces = {" ".join(html.unescape(piece).split()) for text in strings(place) for piece in re.split(r"<[^>]*>|\n", text)}
    found += [f"screen: {text!r} is on the page and in no text of its view" for text in screen["texts"] if text not in pieces]
    return found

def strings(data) -> list[str]:
    if isinstance(data, str):
        return [data]
    items = data.values() if isinstance(data, dict) else data if isinstance(data, list) else ()
    return [text for item in items for text in strings(item)]

# ------------------------------------------------------------------------------ the site in a browser
class Files(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **load("preview").TYPES}

    def log_message(self, format, *args) -> None:
        pass

@pytest.fixture(scope="module")
def browser():
    """The browser the module docstring names; a missing piece fails, never skips."""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        pytest.fail('Playwright is missing, so the numbers on the screen were compared with NOTHING: python -m pip install -e ".[dev]"')
    named = os.environ.get("NF_BROWSER") or (str(CONTAINER) if CONTAINER.exists() else "")
    ways = [{"executable_path": named}] if named else [{"channel": "chrome"}, {"channel": "msedge"}]
    with sync_playwright() as playwright:
        refused = []
        for way in ways:
            try:
                opened = playwright.chromium.launch(**way)
                break
            except Error as error:
                refused.append(f"{way}: {str(error).splitlines()[0]}")
        else:
            pytest.fail("No browser opened, so the numbers on the screen were compared with NOTHING: install Chrome or Edge, "
                        "or give a Chromium's path in NF_BROWSER. " + "; ".join(refused))
        yield opened
        opened.close()

@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    return load("build").build(tmp_path_factory.mktemp("numbers") / "dist")

class Reader:
    """A page of the built site and its twin, the repository's bridge in this Python, one step behind it."""

    def __init__(self, browser, folder: Path):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Files, directory=str(folder)))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.context = browser.new_context(viewport=DESKTOP, locale="en-US", reduced_motion="reduce")
        pyodide = os.environ.get("NF_PYODIDE")
        if pyodide:
            self.context.route(load("build").PYODIDE_URL + "*", lambda route: route.fulfill(
                path=Path(pyodide) / route.request.url.rsplit("/", 1)[1], headers={"Access-Control-Allow-Origin": "*"}))
        self.context.add_init_script(TAP)
        self.page = self.context.new_page()
        self.problems: list[str] = []
        self.rounded: set[tuple[str, str]] = set()                    # the texts that differ by round-off alone
        self.drags = self.frames = 0
        self.played: set[str] = set()                                 # the commands that play frames: each played once
        self.page.on("pageerror", lambda error: self.problems.append(f"the page raised {error}"))
        self.page.on("console", lambda said: self.problems.append(f"the console: {said.text}") if said.type == "error" else None)
        self.twin, self.view, self.replayed, self.steps = load("bridge").Bridge(), None, 0, 0
        self.probe: dict = {}
        exec(VALUES, self.probe)
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/")
        self.settle(START)
        assert self.replayed, "Python never answered in the browser"

    def close(self) -> None:
        self.context.close()
        self.server.shutdown()
        self.server.server_close()
        i18n.set_language("en")

    def settle(self, patience: int = STEP) -> None:
        """Wait for the page to rest, then give the twin the requests it has not had; a different answer is a problem."""
        self.page.wait_for_function(SETTLED, timeout=patience)
        wire = self.page.evaluate("""(from) => ({ failed: wire.failed || "", asked: wire.asked.slice(from),
                                                   answered: wire.asked.slice(from).map(([id]) => wire.answered[id] || null) })""",
                                  self.replayed)
        if wire["failed"]:
            pytest.fail(f"The laboratory did not start in the browser, so its numbers were compared with NOTHING (a machine "
                        f"that cannot reach jsDelivr names a folder with Pyodide's release in NF_PYODIDE): {wire['failed']}")
        for (_, request), answer in zip(wire["asked"], wire["answered"], strict=True):
            assert answer and answer["text"], f"no answer to {request}: {answer}"
            self.frames += '"op":"frame"' in request
            python, self.view = json.loads(self.twin.handle(request)[0]), json.loads(answer["text"])
            if python != self.view:
                found = differences("view", self.view, python)
                self.problems += [f"after {request}: {line}" for line in found]
                if not found:
                    self.rounded |= {pair for a, b in zip(strings(self.view), strings(python), strict=True) for pair in apart(a, b) or ()}
        self.replayed += len(wire["asked"])

    def check(self, name: str, part: str = "") -> None:
        """The state on screen: its values, its texts and its picture against the twin's."""
        self.settle()
        self.steps += 1
        worker = self.page.workers[0]
        browser, python = json.loads(worker.evaluate(IN_WORKER, [VALUES, "values"])), json.loads(self.probe["values"](self.twin))
        assert len(python) > 10, name
        found = differences("values", browser, python)
        screen = self.page.evaluate(SCREEN)
        found += on_screen(screen, self.view, part)
        if part != "tab:experiment" and screen["picture"] != worker.evaluate(IN_WORKER, [VALUES, "picture"]):
            found.append("screen: the picture is not the one Python drew")
        self.problems += [f"{name}: {line}" for line in found]

    # -------------------------------------------------------------------------- what a reader does
    def lab(self) -> dict:
        return (self.view["apart"] or self.view["chapter"])["lab"]

    def press(self, focus: str) -> None:
        root = "#apart" if self.view["apart"] else "#chapter"
        self.page.locator(f'{root} [data-focus="{focus}"]').first.click()
        self.settle()

    def slide(self, key: str, index: int) -> None:
        root = "#apart" if self.view["apart"] else "#chapter"
        self.page.locator(f'{root} [data-focus="c:{key}"]').first.evaluate(
            "(input, value) => { input.value = value; input.dispatchEvent(new Event('input', { bubbles: true })); }", index)
        self.settle()

    def open(self, chapter: int) -> None:
        self.settle()
        if not (self.view["chapter"] and self.view["chapter"]["number"] == chapter):     # a reload is there already
            self.page.evaluate("(number) => NF.open(number)", chapter)
            self.settle()
        assert self.view["chapter"]["number"] == chapter

    def drag(self) -> bool:
        """Take the first thing the figure lets the hand take, sampled every 6 px, and move it; False when there is none
        (a mode of the laboratory with nothing to hold)."""
        view = self.twin.top()
        event = load("bridge").mouse_event
        box = self.page.locator("canvas.lab-canvas:visible").last.bounding_box()
        for y in range(3, int(box["height"]), 6):
            for x in range(3, int(box["width"]), 6):
                at = event(view.canvas, "button_press_event", x, y, 1)
                if at.inaxes is None or view.lab.grab(view.figure, view.state, at) is None:
                    continue
                before = dict(view.settings)
                mouse = self.page.mouse
                mouse.move(box["x"] + x, box["y"] + y)
                mouse.down()
                mouse.move(box["x"] + x + 37, box["y"] + y - 23, steps=3)
                self.settle()
                mouse.up()
                self.settle()
                self.drags += self.twin.top().settings != before
                return True
        return False

    def vary(self, name: str) -> None:
        """The state on screen changed by every other hand: the sliders, the commands, a drag, an arrow; then Restore."""
        for item in self.lab()["controls"]:
            if item["visible"] and item["kind"] == "slider":
                self.slide(item["key"], (item["index"] + max(item["top"] // 3, 1)) % (item["top"] + 1))
                self.check(f"{name}, {item['key']} slid")
            elif item["visible"] and item["kind"] == "check":
                self.press("c:" + item["key"])
                self.check(f"{name}, {item['key']} checked")
        if self.lab()["draggable"] and self.drag():
            self.check(f"{name}, dragged")
            self.page.locator("canvas.lab-canvas:visible").last.press("ArrowRight")
            self.check(f"{name}, an arrow")
        for key in [a["key"] for a in self.lab()["actions"] if not a["apart"] and a["style"] != "link"]:
            if key not in self.played and any(a["key"] == key and a["visible"] and a["enabled"] for a in self.lab()["actions"]):
                frames = self.frames
                self.press("a:" + key)
                if self.frames > frames:
                    self.played.add(key)
                self.check(f"{name}, {key}")
        if self.lab()["restore"]["shown"]:
            self.press("restore")
            self.check(f"{name}, restored")

    def go(self, path: tuple) -> None:
        """The choices of `path`, [(control, index)], made again where a command or Restore undid them."""
        for key, index in path:
            if any(c["key"] == key and c["index"] != index for c in self.lab()["controls"]):
                self.press(f"c:{key}:{index}")

    def walk(self, name: str, path: tuple = ()) -> None:
        """Every option of every choice on show, one choice at a time, and inside it the choices it brings; each varied."""
        def groups(known) -> list:
            return [c for c in self.lab()["controls"] if c["kind"] == "buttons" and c["visible"] and c["key"] not in known]
        known = {key for key, _ in path}
        here = groups(known)
        if not here:
            self.vary(name)
        known |= {group["key"] for group in here}
        for group in here:
            for index in [*range(1, len(group["names"])), 0]:
                self.go((*path, (group["key"], index)))
                said = f"{name}, {group['names'][index]}"
                self.check(said)
                if groups(known):
                    self.walk(said, (*path, (group["key"], index)))
                else:
                    self.vary(said)

@pytest.fixture(scope="module")
def reader(browser, site: Path):
    opened = Reader(browser, site)
    yield opened
    opened.close()

def clean(reader: Reader) -> None:
    found, reader.problems = reader.problems, []
    if reader.rounded:
        warnings.warn(f"{len(reader.rounded)} readings differ by round-off alone (browser, Python): {sorted(reader.rounded)[:6]}", stacklevel=2)
        reader.rounded = set()
    assert not found, f"{len(found)} differences between the screen and Python:\n" + "\n".join(found[:40])

# ------------------------------------------------------------------------------ the tests
@pytest.mark.parametrize("chapter", list(CHAPTERS))
def test_the_screen_shows_the_numbers_python_computes(reader: Reader, chapter: int) -> None:
    reader.page.set_viewport_size(DESKTOP)
    reader.open(chapter)
    before, drags = reader.steps, reader.drags
    reader.check(f"chapter {CHAPTERS[chapter].label}")
    reader.walk(f"chapter {CHAPTERS[chapter].label}")
    assert reader.steps - before >= 7                                 # the walk went somewhere
    assert reader.drags > drags or not reader.lab()["draggable"], "nothing moved under the hand"
    clean(reader)

class InOrder(np.ndarray):
    """A matrix whose products add their terms one after another, as NumPy does in Pyodide, which has no BLAS."""

    def __matmul__(self, other):
        sums = np.add.accumulate(np.asarray(self) * np.asarray(other), axis=-1)[..., -1]
        return sums.view(InOrder) if self.ndim > 1 else float(sums)

def lab_apart(reader: Reader, method: int, command: str) -> None:
    reader.page.set_viewport_size(DESKTOP)
    reader.open(3)
    reader.go((("stage", 1), ("method", method)))
    reader.press("a:" + command)
    assert reader.view["apart"]["key"] == command
    reader.check(command)
    reader.walk(command)
    reader.press("apart-close")
    assert reader.view["apart"] is None
    clean(reader)

def test_the_fill_in_apart_shows_the_numbers_python_computes(reader: Reader) -> None:
    lab_apart(reader, 2, "fill_in")

def test_the_conjugate_gradient_apart_shows_the_numbers_python_computes(reader: Reader, monkeypatch) -> None:
    """KNOWN DIFFERENCE. On a badly scaled matrix the plain conjugate gradient goes on past n because of rounding, so its
    number of iterations depends on the order in which a product is summed: 406 on the site, where NumPy adds in order,
    and 393 to 396 with OpenBLAS, by processor (n = 144). Neither is wrong. The twin adds in order too, and then every
    number must agree; what this computer's own library gives is told in a warning."""
    own = [run.iterates for run in linear_systems_cg.runs(12, 2, 1e-8)]
    grid = linear_systems_cg.scaled_grid
    monkeypatch.setattr(linear_systems_cg, "scaled_grid", lambda m, s: grid(m, s).view(InOrder))
    linear_systems_cg.runs.cache_clear()
    try:
        in_order = [run.iterates for run in linear_systems_cg.runs(12, 2, 1e-8)]
        if own != in_order:
            warnings.warn(f"known difference, conjugate gradient, n = 144, iterations (plain, Jacobi): {in_order} on the site, "
                          f"{own} with this computer's BLAS", stacklevel=1)
        lab_apart(reader, 3, "cg_convergence")
    finally:
        linear_systems_cg.runs.cache_clear()

def test_a_phone_shows_the_same_numbers(reader: Reader) -> None:
    """The phone's workbench writes the same readings in other places: each chapter as it opens, both its tabs."""
    reader.page.set_viewport_size(PHONE)
    try:
        for chapter in CHAPTERS:
            reader.open(chapter)
            for tab in ("tab:figure", "tab:experiment"):
                reader.press(tab)
                reader.check(f"a phone, chapter {CHAPTERS[chapter].label}, {tab}", part=tab)
            reader.press("tab:figure")
    finally:
        reader.page.set_viewport_size(DESKTOP)
        reader.settle()
    clean(reader)

def test_a_planted_error_is_found(browser, site: Path, tmp_path) -> None:
    """The comparison can fail: a site whose Newton is wrong by one part in a million, and whose page writes a wrong
    digit in the strip, is caught on both counts (the repository's own files are not touched)."""
    planted = tmp_path / "dist"
    shutil.copytree(site, planted)
    with zipfile.ZipFile(site / "app.zip") as archive, zipfile.ZipFile(planted / "app.zip", "w") as other:
        for name in archive.namelist():
            text = archive.read(name).decode("utf-8")
            if name == "numerical_fundamentals/roots.py":
                right = "        return x - f(x) / df(x)\n"
                assert text.count(right) == 1
                text = text.replace(right, "        return x - 1.000001 * f(x) / df(x)\n")
            other.writestr(name, text)
    script, right = planted / "lab.js", 'el("span", { class: "strip-value" }, item.value)'
    text = script.read_text(encoding="utf-8")
    assert text.count(right) == 1
    script.write_text(text.replace(right, right.replace("item.value", 'item.value.replace("8", "9")')), encoding="utf-8")
    reader = Reader(browser, planted)
    try:
        reader.open(2)
        reader.check("planted")
    finally:
        reader.close()
    assert [line for line in reader.problems if "values.state.newton" in line], "the wrong Newton went unseen"
    assert [line for line in reader.problems if "screen strip value" in line], "the wrong digit went unseen"

# The bytecode the worker keeps: its entry's size once there is one, 0 if none comes (opened anew: the worker replaces it).
KEPT = """async (least) => { for (let i = 0; i < 100; i++) {
                              const cache = await caches.open("numerical-fundamentals-bytecode"), [key] = await cache.keys();
                              const kept = key && await cache.match(key), size = kept ? (await kept.arrayBuffer()).byteLength : 0;
                              if (size > least) return { size, address: new URL(key.url).search };
                              await new Promise((done) => setTimeout(done, 100)); }
                            return { size: 0, address: "" }; }"""
# Where matplotlib came from, whether this visit compiles, and how many compiled files it has.
COMPILED = """pyodide.runPython("import os, sys, matplotlib; f'{matplotlib.figure.__spec__.cached} {sys.dont_write_bytecode} "
              + "{sum(len(files) for *_, files in os.walk(sys.pycache_prefix))}'")"""

def again(reader: Reader) -> None:
    """The next visit: the page anew, and a twin that begins with it."""
    reader.page.reload()
    reader.twin, reader.replayed = load("bridge").Bridge(), 0
    reader.settle(START)

def test_a_return_visit_starts_from_the_kept_bytecode(browser, site: Path) -> None:
    """The first visit keeps the bytecode, the next one starts from it with the same numbers."""
    reader = Reader(browser, site)
    try:
        build = json.loads((site / "version.json").read_text(encoding="utf-8"))["build"]
        assert f"v={build}" in reader.page.evaluate(KEPT, 0)["address"]
        again(reader)
        cached, kept_only, files = reader.page.workers[0].evaluate(COMPILED).split()
        assert cached.startswith("/bytecode/") and kept_only == "True" and int(files) > 200
        reader.open(2)
        reader.check("a return visit")
        clean(reader)
    finally:
        reader.close()

def test_a_kept_bytecode_cut_short_is_kept_anew(browser, site: Path) -> None:
    """A kept file cut short costs one visit its saving, no more: that visit starts, replaces it, and the next one has it."""
    reader = Reader(browser, site)
    try:
        whole = reader.page.evaluate(KEPT, 0)["size"]
        assert whole
        reader.page.evaluate("""async () => { const cache = await caches.open("numerical-fundamentals-bytecode"), [key] = await cache.keys();
                                const whole = await (await cache.match(key)).arrayBuffer();
                                await cache.put(key, new Response(whole.slice(0, whole.byteLength / 2))); }""")
        again(reader)
        assert reader.page.workers[0].evaluate(COMPILED).split()[1] == "False"    # nothing of the cut file is used
        reader.open(2)
        reader.check("after a file cut short")
        assert reader.page.evaluate(KEPT, whole // 2)["size"] > 0.9 * whole, "the file cut short was not replaced"
        again(reader)
        assert reader.page.workers[0].evaluate(COMPILED).split()[1] == "True"
        clean(reader)
    finally:
        reader.close()

def test_a_storage_that_never_answers_does_not_hold_the_start(browser, site: Path, tmp_path) -> None:
    """Cache Storage silent for ever: the laboratory opens without it, and a start that fails still says so."""
    silent = tmp_path / "dist"
    shutil.copytree(site, silent)
    with open(silent / "worker.js", "a", encoding="utf-8") as script:
        script.write("\nfor (const name of ['open', 'match', 'delete']) caches[name] = () => new Promise(() => {});\n")
    reader = Reader(browser, silent)
    try:
        reader.open(2)
        reader.check("a silent storage")
        clean(reader)
        reader.context.route("**/app.zip*", lambda route: route.fulfill(status=404))    # a deleted file could still come from the browser's cache
        reader.page.reload()
        reader.page.wait_for_function("() => window.wire && wire.failed", timeout=START)
        assert "app.zip" in reader.page.evaluate("wire.failed")
    finally:
        reader.close()

def test_round_off_is_told_from_an_error() -> None:
    assert close(1.0, 1.0 + 1e-10) and not close(1.0, 1.0 + 1e-8) and close(2.09e-14, 2.13e-14) and not close(1e-9, 1.1e-9)
    assert close(3, 3) and not close(3, 4) and not close(None, 1.0) and not close("1", 1.0)
    assert round_off("2.087 × 10<sup>−14</sup>", "2.132 × 10<sup>−14</sup>") and round_off("≈ 5.8 × 10⁻¹⁵", "≈ 6.2 × 10⁻¹⁵")
    assert not round_off("0.167", "0.168") and not round_off("2.1 × 10⁻⁹", "2.2 × 10⁻⁹") and not round_off("5 steps", "6 steps")
    assert not round_off("Newton 1", "Euler 1")
