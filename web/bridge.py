# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: bridge.py
# ==============================================================================
"""
The web version's Python side, without Qt: what the window (numerical_fundamentals/gui/) does with the laboratories,
played for a page in a browser. It runs in Pyodide, in a Web Worker (web/shell/worker.js), on the same package the
desktop window runs: the cores, explorers/, chapters.py, i18n/ and the Qt-free modules of gui/
(chapter_pages, pages_*, code_notes, lab_code, localize, prose). What the web needs of the Qt modules of gui/ is ported
here in plain Python, behaviour for behaviour, and the names keep the window's so that the two read side by side:

    Bridge      gui/main_window.MainWindow   the cover, the chapter, the language, lab_states, the code panel,
                gui/cover.CoverView          the cover's texts, and its pictures' addresses (build.py draws them)
                gui/lab_window.LabWindow     a laboratory apart: on the web a layer over the chapter (at most one)
    View        gui/lab_views.LabView        one laboratory at work: its settings, the frames, the pointer, the figure
    Canvas      backend_qtagg's canvas       the figure's Agg canvas (drawn once per request)

The page asks by one call, Bridge.handle(request), a request being JSON text: {"op": ..., "size": ..., ...}. The answer
is (view, pixels, meta, blocks): the view as JSON text (everything the page draws, every text already in the language on
screen), the figure of the topmost surface as raw RGBA pixels (a NumPy array, rows from the top; None when the picture
on the page is still the right one, or on the cover), the pixels' geometry as JSON text, and an empty list (the fourth
item of the sibling project's worker, kept so that its worker.js runs unchanged). The figure is drawn by the laboratory
itself (Lab.draw) on a matplotlib Figure with an Agg canvas, at the CSS size the page measures times the device's pixel
ratio (up to 2): its dpi is 100 times that ratio, so explorers/lab.size measures it in CSS pixels, the labs' layout
pixels, and the fonts keep their size on a dense screen (the gotcha of the desktop's dpi). The pointer comes as CSS
pixels from the figure's top left and becomes matplotlib mouse events in device pixels from the bottom, as the Qt
canvas gives them, for the lab's hit, grab and drag.

The frames of a construction are played by the page's clock: while a motion plays, the view says how long the frame
stays and carries a token; the page asks for the next frame with it, and any change that stops the motion on the
desktop (a control, a command, a drag, a key, Restore, another surface) makes the token stale. The one setting the
desktop keeps in QSettings, the language, is given back to the page as `persist`, which keeps it in localStorage and
hands it back at the next start (boot). An error nothing handled never leaves handle: it is answered in the view's
`error`, and the page goes on (the desktop's log window). The wire is written down in web/README.md.
"""
import html
import json
import math
import re
import traceback

import numpy as np
from matplotlib.backend_bases import MouseButton, MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

import bench
from numerical_fundamentals import __version__, i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.explorers import LABS, lab_for
from numerical_fundamentals.explorers.base import minus
from numerical_fundamentals.explorers.lab import LAYOUT_DPI, LINK, Lab, matplotlib_defaults
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.code_notes import anchor_lines, locations, readable_source
from numerical_fundamentals.gui.lab_code import APART, READINGS, reading_for
from numerical_fundamentals.gui.localize import chapter_heading, chapter_title, page_text
from numerical_fundamentals.gui.prose import prose_html as window_prose
from numerical_fundamentals.i18n import LANGUAGES, get_text

OVERVIEW = "overview"           # the one page of a chapter (gui/main_window.OVERVIEW)
LEAST_WIDTH = 120               # CSS pixels: the narrowest figure drawn
MOST_RATIO = 2.0                # the device's pixel ratio is taken up to this (a phone at 3 draws at 2)
KEYS = ("left", "right", "up", "down")                  # the keys a figure answers to (gui/lab_views.KEYS)
POINTER = ("move", "press", "release", "leave")
OPS = ("boot", "language", "open", "home", "control", "pick", "action", "restore", "frame", "pointer", "key", "code",
       "apart_close", "render")
LATE = ("frame", "pointer", "key")                              # what the figure sends by itself: dropped on the cover
INLINE_STYLE = re.compile(r'\s+style="[^"]*"')

def plain(value):
    """A NumPy number as the Python number it holds: what a lab's own arithmetic leaves in a view."""
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"{type(value).__name__} is not JSON")

def dumps(value) -> str:
    """JSON text the page's JSON.parse reads: NumPy numbers as numbers, and no NaN or Infinity (an error instead)."""
    return json.dumps(value, ensure_ascii=False, allow_nan=False, default=plain)

def prose_html(text: str) -> str:
    """The window's rich text (gui/prose.prose_html) without its inline styles: the page's Content-Security-Policy
    allows no style attribute, and its style sheet gives the line spacing Qt reads from them. The only markup of the
    view that carries a style attribute is prose_html's (tests/test_web.py checks every view): the page strips none."""
    return INLINE_STYLE.sub("", window_prose(text))

# The numbers the page's scripts place the window's parts by (gui/widgets.py): the page cannot read the Qt modules, so
# they are said here and sent once in every view (checked against the window's numbers). The numbers the style sheets
# hold themselves (the chapter's column, the table beside, the commands' heights) are checked there.
GEOMETRY = {
    "code": {"width": 520, "beside_from": 1200, "below_least": 180, "below_most": 240},
}
# The cover's pictures: one per chapter and language, the chapter's laboratory in its first state drawn by build.py at
# its build (covers/<language>/<chapter>.webp beside the page); the cover shows them before Python has started.
COVER_PICTURES = "covers"
REPOSITORY_URL = "https://github.com/cassiomura/Numerical-Fundamentals"
MANY_COMMANDS = 4               # gui/lab_views.MANY_COMMANDS: more plot commands than this wrap to a second line
SLIDER_WIDTH = 110              # gui/lab_views (setMinimumWidth): a slider's least width when its control names none

# The page's own texts (i18n/locales/*/web.json) that no window text says, sent in the view's `texts`. What the page says
# before Python runs comes from the build's texts.json (web/build.BOOT_TEXTS) instead.
SHELL_TEXTS = {"busy": "web.busy", "error": "web.error", "error_details": "web.error_details", "close": "web.close",
               "chapters": "web.chapters", "nudge": "web.nudge", "nudge_left": "web.nudge_left",
               "nudge_right": "web.nudge_right", "nudge_up": "web.nudge_up", "nudge_down": "web.nudge_down",
               "controls": "web.controls", "metrics": "web.metrics",
               "about": "web.bench.about", "methods": "web.bench.methods", "tab_figure": "web.tab.figure",
               "tab_experiment": "web.tab.experiment", "tab_errors": "web.tab.errors", "scene_button": "web.scene.button",
               "scene_named": "web.scene.named", "scene_overline": "web.scene.overline",
               "scene_close": "web.scene.close", "scene_play": "web.scene.play", "scene_pause": "web.scene.pause",
               "scene_again": "web.scene.again", "scene_previous": "web.scene.previous", "scene_next": "web.scene.next",
               "scene_stages": "web.scene.stages", "scene_stage": "web.scene.stage", "scene_keys": "web.scene.keys"}
SCENE_OF = bench.SCENE_OF       # the reading (gui/lab_code) -> the scene that explains it: bench.scenes keys come from here
LAB_KEYS = {cls: key for key, cls in LABS.items()}   # a laboratory of no key (a test's) has no bench
# The controls the web words differently from the window: on the bench a control that carries a rule line or a "How it
# works" pill has a label line, so that the pill sits at the right of a name and not alone between two controls; the
# lessons of bench.SERIES read "Lesson".
LABEL_OF = {("linear.overview", "stage"): "web.bench.lesson", ("linear.overview", "method"): "web.bench.method",
            ("roots.overview", "method"): "web.bench.method", ("least_squares.overview", "mode"): "web.bench.lesson",
            ("interpolation.overview", "strategy"): "web.bench.strategy", ("linear.fill_in", "order"): "web.bench.order"}

class RequestError(ValueError):
    """A request the page should not have sent (an unknown op, a missing or malformed field): said in the view's error."""

def whole_inches(pixels: float, dpi: float) -> float:
    """A length in inches that gives back at least `pixels` at `dpi`: 820 pixels at 100 dpi are 8.2 inches, and 8.2 x 100
    is 819.99..., which matplotlib truncates to 819."""
    inches = pixels / dpi
    while inches * dpi < pixels:
        inches = math.nextafter(inches, math.inf)
    return inches

def density(ratio) -> float:
    """The device's pixel ratio a figure is drawn at: the page's, from 1 up to MOST_RATIO."""
    return min(max(float(ratio), 1.0), MOST_RATIO)

def set_size(figure: Figure, width: int, height: int, ratio: float) -> None:
    """A figure of `width` x `height` CSS pixels at `ratio` device pixels per CSS pixel: its dpi LAYOUT_DPI times the
    ratio (a screen at 200 %, as the desktop's canvas does), its size in whole device pixels."""
    dpi = LAYOUT_DPI * ratio
    figure.set_dpi(dpi)
    figure.set_size_inches(whole_inches(round(width * ratio), dpi), whole_inches(round(height * ratio), dpi), forward=False)

def same_hover(new, old) -> bool:
    """Two hovers of a lab (Lab.hit) alike. A hit may be a NumPy number (the abscissa under the pointer), and a NumPy
    number compared with a tuple such as ("node", i) is compared element by element, an array no `if` can read; hovers
    of different types are simply different."""
    return type(new) is type(old) and bool(new == old)

def mouse_event(canvas, name: str, x: float, y: float, button=None) -> MouseEvent:
    """A matplotlib mouse event at CSS pixels (x, y) from the top left of the canvas's figure: device pixels from its
    bottom, as the Qt canvas gives them."""
    ratio = canvas.figure.dpi / LAYOUT_DPI
    return MouseEvent(name, canvas, x * ratio, canvas.figure.bbox.height - y * ratio, button=button)

def position(control, value) -> int:
    """The index of a value among a control's values, or of the nearest one (gui/lab_views.position)."""
    if value in control.values:
        return control.values.index(value)
    return min(range(len(control.values)), key=lambda i: abs(control.values[i] - value))

def function_key(function) -> str:
    """The name of a function in the build's code.json: the last part of its module and its name, "roots.newton_phi"."""
    return f"{function.__module__.rsplit('.', 1)[-1]}.{function.__name__}"

def system_language(asked) -> str:
    """The language of a browser's first visit (fundamentals_ui/platform.system_language): Portuguese for any pt, English
    for anything else."""
    return "pt_BR" if isinstance(asked, str) and asked.replace("-", "_").lower().startswith("pt") else i18n.DEFAULT_LANGUAGE

def cover_picture(language: str, chapter: int) -> str:
    """The address of a cover's picture of a chapter in a language, relative to the page (web/build.py writes it)."""
    return f"{COVER_PICTURES}/{language}/{chapter}.webp"

def field(asked: dict, name: str, kind=None):
    """A field of the request, refused when it is missing or not of its kind."""
    if name not in asked:
        raise RequestError(f"the request {asked.get('op')!r} needs {name!r}")
    value = asked[name]
    if kind is not None and (not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool)):
        raise RequestError(f"{name!r} of {asked.get('op')!r} is not of the kind expected")
    return value

class Canvas(FigureCanvasAgg):
    """The Agg canvas of a view's figure. matplotlib's draw_idle draws at once on Agg; here it only says the picture must
    be drawn again: the bridge draws once per request."""
    wanted = False

    def draw_idle(self, *_args, **_kwargs) -> None:
        self.wanted = True

# ------------------------------------------------------------------------------
# One laboratory at work (gui/lab_views.LabView, without the widgets)
# ------------------------------------------------------------------------------
class View:
    """A laboratory on screen: its settings, its state, the frames that play, the pointer on its figure, and the figure
    itself (one per view, as each LabView has its canvas: the labs keep things between draws, such as linear_systems'
    Sheet). tools_inside / extras_inside: LabView's (False where the page puts them beside the lab's title)."""

    def __init__(self, bridge: "Bridge", lab: Lab, snapshot: dict | None = None, tools_inside: bool = True,
                 extras_inside: bool = True):
        self.bridge = bridge
        self.lab = lab
        self.serial = bridge.new_serial()                       # this view among every one the bridge made (Bridge.sent)
        self.tools_inside, self.extras_inside = tools_inside, extras_inside
        self.key = next((key for cls, key in LAB_KEYS.items() if isinstance(lab, cls)), "")   # "<subject>.<name>": the laboratory's key in explorers.LABS
        self.settings = dict(snapshot["settings"]) if snapshot else lab.settings()
        self.hovered = None
        self.handle = None
        self.state = None
        self.motion: str | None = None                          # "step" or "run" while frames play
        self.token = 0                                          # the frames' token: a new one at every start and halt
        self.alert = ("", False)
        self.figure = Figure()
        self.canvas = Canvas(self.figure)
        self.stale = True                                       # the figure waits for a draw
        self.drawn: tuple | None = None                         # the size and density it was drawn at
        self.draws = 0                                          # how many pictures it made: a new one is sent to the page
        self.refresh()

    # ------------------------------------------------------------------ the controls
    def control(self, key: str):
        found = next((c for c in self.lab.controls if c.key == key), None)
        if found is None:
            raise RequestError(f"no control {key!r} in this laboratory")
        return found

    def top(self, control) -> int:
        """The largest index the slider may take (Lab.limit), its last value otherwise."""
        top = self.lab.limit(control.key, self.settings)
        return len(control.values) - 1 if top is None else top

    def choose(self, key: str, value) -> None:
        if self.settings.get(key) == value:
            return
        self.halt()
        old = self.settings.get(key)
        self.settings = self.lab.adjust(dict(self.settings) | {key: value}, key, old)
        self.refresh()

    def set_control(self, key: str, value) -> None:
        """The page moved a control: a check box to true or false, a choice or a slider to the index of its value. A
        control that is not on show takes nothing (the page sent it before the answer that hid it)."""
        control = self.control(key)
        if control.check:
            if not isinstance(value, bool):
                raise RequestError(f"the check box {key!r} takes true or false")
            chosen = value
        else:
            if not isinstance(value, int) or isinstance(value, bool):
                raise RequestError(f"the control {key!r} takes the index of a value")
            most = len(control.values) - 1 if control.buttons else self.top(control)
            if not 0 <= value <= most:
                raise RequestError(f"the index {value} is outside the control {key!r}")
            chosen = control.values[value]
        if self.lab.shown(control, self.settings):
            self.choose(key, chosen)

    def set_value(self, key: str, index) -> None:
        """A shortcut of a slider (gui/lab_views.set_value): the slider moves, and with it the settings."""
        control = self.control(key)
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(control.shortcuts):
            raise RequestError(f"no shortcut {index!r} of the control {key!r}")
        if self.lab.shown(control, self.settings):
            self.choose(key, control.values[position(control, control.shortcuts[index])])

    def step(self, delta: int) -> bool:
        """The first slider on show one value further (gui/lab_views.step); False when none is on show."""
        for control in self.lab.controls:
            if control.check or control.buttons or not self.lab.shown(control, self.settings):
                continue
            index = min(max(position(control, self.settings[control.key]) + delta, 0), self.top(control))
            self.choose(control.key, control.values[index])
            return True
        return False

    def reset(self) -> None:
        """Restore: the lab's initial state."""
        if not self.lab.restore:
            raise RequestError("this laboratory has no Restore")
        self.halt()
        self.settings = self.lab.settings()
        self.refresh()

    def act(self, key: str) -> None:
        """A command (gui/lab_views.act): what it opens (Lab.link: a laboratory apart or the code), a motion started,
        paused or hurried, or a plain command. A command that is not on show or not enabled does nothing (the page
        sent it before the answer that changed it). "View code" (Action.opens) opens the code of a lab that names no
        link of its own (the laboratories apart: on the desktop that command finds no link and does nothing)."""
        action = next((a for a in self.lab.actions if a.key == key), None)
        if action is None:
            raise RequestError(f"no command {key!r} in this laboratory")
        if self.state is None or not self.lab.offered(key, self.settings):
            return
        pausing = action.motion == "run" and self.motion == "run"
        if not (self.lab.enabled(key, self.state) or pausing):
            return
        page = self.lab.link(key, self.state) or (LINK if action.opens else "")   # a lab with no link of its own: its code
        if page:
            self.halt()
            self.bridge.requested(self, page)
            return
        if pausing:                                             # Pause
            self.halt()
            self.refresh()
        elif action.motion == "step" and self.motion is not None and not self.lab.at_rest(self.settings):
            self.halt()                                         # impatient: the step under way, whole
            self.finish_step()
        elif action.motion:
            self.halt()
            settings = self.lab.rewind(key, self.state, dict(self.settings))      # a run at its end begins again
            if settings != self.settings:
                self.settings = settings
                self.state = self.lab.state(settings)
            self.play(action.motion)
        else:
            self.halt()
            self.settings = self.lab.act(key, self.state, dict(self.settings))
            self.refresh()

    # ------------------------------------------------------------------ frames (the page's clock, not a QTimer)
    def play(self, motion: str) -> None:
        """One step's frames ("step") or every frame to the end ("run"); with animations off, whole steps at once."""
        if motion == "step" and not self.bridge.motion_allowed:
            self.finish_step()
            return
        self.motion = motion
        self.token = self.bridge.new_token()
        self.next_frame()

    def frame(self, token) -> None:
        """The page's clock asks for the next frame: only of the motion it was given (any change since stopped it)."""
        if self.motion is not None and token == self.token:
            self.next_frame()

    def next_frame(self) -> None:
        if not self.bridge.motion_allowed:
            self.finish_step()
            if self.lab.advance(self.state, self.settings) is None:
                self.halt()
                self.refresh()
            return
        settings = self.lab.advance(self.state, self.settings)
        if settings is None:
            self.halt()
            self.refresh()
            return
        self.settings = settings
        if self.motion == "step" and self.lab.at_rest(settings):
            self.halt()
        self.refresh()

    def finish_step(self) -> None:
        """Every frame left of the step under way (or of the next one), shown at once."""
        for _frame in range(64):
            settings = self.lab.advance(self.state, self.settings)
            if settings is None:
                break
            self.settings = settings
            self.state = self.lab.state(settings)
            if self.lab.at_rest(settings):
                break
        self.refresh()

    def halt(self) -> None:
        if self.motion is not None:
            self.token = self.bridge.new_token()
        self.motion = None

    def snapshot(self) -> dict:
        return {"settings": dict(self.settings)}

    # ------------------------------------------------------------------ state
    def refresh(self) -> None:
        """A new state for the settings (gui/lab_views.refresh). Settings that cannot be computed keep the state and the
        figure they had, and say so on the figure's corner."""
        try:
            self.state = self.lab.state(self.settings)
        except (ArithmeticError, ValueError) as error:
            self.alert = (get_text("explorer.cannot", error=error), True)
            return
        self.hovered = None
        alert = self.lab.alert(self.state)
        self.alert = (alert or self.lab.notice(self.state), bool(alert))
        self.stale = True

    # ------------------------------------------------------------------ the pointer and the keys
    def ready(self) -> bool:
        """The figure the page shows, drawn for the state on screen: what hit, grab and drag measure on. A state changed
        by a request that drew nothing is drawn again at the size last sent."""
        if self.drawn is None or self.state is None:
            return False
        if self.stale:
            self.draw()
        return True

    def pointer(self, kind: str, x: float, y: float, touch: bool) -> None:
        """A press, a move, a release or the pointer leaving the figure (LabView.on_press, on_move, on_release and the
        canvas's leave). A touch has no hover: a tap shows what lies under it, and a finger that moves holding nothing
        is the page's (a scroll)."""
        if kind not in POINTER:
            raise RequestError(f"no pointer event {kind!r}")
        if not self.ready():
            return
        if kind == "leave":
            if self.handle is None:
                self.set_hovered(None)
            return
        if kind == "press":
            event = mouse_event(self.canvas, "button_press_event", x, y, MouseButton.LEFT)
            if touch and self.state is not None:
                self.set_hovered(self.lab.hit(self.figure, self.state, event))
            self.on_press(event)
        elif kind == "move":
            event = mouse_event(self.canvas, "motion_notify_event", x, y, MouseButton.LEFT if self.handle is not None else None)
            if self.handle is not None or not touch:
                self.on_move(event)
        else:
            self.handle = None

    def on_press(self, event) -> None:
        if self.state is None or event.inaxes is None:
            return
        self.handle = self.lab.grab(self.figure, self.state, event)
        if self.handle is not None:
            self.on_move(event)

    def on_move(self, event) -> None:
        if self.state is None:
            return
        if self.handle is not None:
            if event.inaxes is None:
                return
            settings = self.lab.drag(self.figure, self.state, self.handle, event, dict(self.settings))
            if settings is not None:
                self.halt()
                self.settings = settings
                self.refresh()
                self.hovered = self.handle
            return
        self.set_hovered(self.lab.hit(self.figure, self.state, event))

    def set_hovered(self, hovered) -> None:
        if not same_hover(hovered, self.hovered):
            self.hovered = hovered
            self.stale = True

    def press(self, key: str) -> None:
        """An arrow key on the figure: the lab's (Lab.press), else the first slider (gui/lab_views.eventFilter)."""
        if key not in KEYS:
            raise RequestError(f"no key {key!r} on the figure")
        settings = self.lab.press(key, self.state, dict(self.settings)) if self.state is not None else None
        if settings is not None:
            self.halt()
            self.settings = settings
            self.refresh()
        elif key in ("left", "right"):
            self.step(1 if key == "right" else -1)

    def cursor(self) -> str:
        """The pointer's shape (LabView): a hand for what can be dragged (closed while dragged), a pointing hand for what
        answers a click; "" for the usual arrow."""
        if self.handle is not None and self.lab.grabbable(self.hovered):
            return "grabbing"
        if self.lab.grabbable(self.hovered):
            return "grab"
        return "pointer" if self.lab.clickable(self.hovered) else ""

    def draggable(self) -> bool:
        """Whether a press on the figure can take hold of something (the lab has a drag): a phone then keeps the finger
        on the figure for the lab instead of scrolling the page with it."""
        return type(self.lab).drag is not Lab.drag

    # ------------------------------------------------------------------ the figure
    def draw(self) -> None:
        """The lab draws the state on screen, and the canvas renders it."""
        self.lab.draw(self.figure, self.state, self.hovered)
        self.repaint()

    def repaint(self) -> None:
        """The canvas renders the figure as it stands: a new picture for the page."""
        self.canvas.draw()
        self.draws += 1
        self.stale, self.canvas.wanted = False, False

    def least(self, width: int) -> int:
        return int(self.lab.height_for(width))

    def render(self, width: float, height: float | None, ratio: float) -> tuple:
        """The figure at `width` CSS pixels and `height` (None: the lab's least height for that width; a lab that does
        not stretch keeps exactly that one), drawn by the lab when anything changed, at `ratio` device pixels per CSS
        pixel. (pixels, meta): pixels None while no state could be computed."""
        wide = max(int(round(width)), LEAST_WIDTH)
        least = self.least(wide)
        tall = least if height is None or not self.lab.stretch else max(int(round(height)), least)
        ratio = density(ratio)
        size = (wide, tall, ratio)
        if size != self.drawn:
            set_size(self.figure, wide, tall, ratio)
            self.stale = True
        self.drawn = size
        if self.state is None:
            return None, {"width": wide, "height": tall, "least": least, "ratio": ratio}
        if self.stale:
            self.draw()
        elif self.canvas.wanted:
            self.repaint()
        pixels = np.asarray(self.canvas.buffer_rgba())
        meta = {"width": wide, "height": tall, "least": least, "ratio": ratio, "pixel_width": int(pixels.shape[1]),
                "pixel_height": int(pixels.shape[0]), "plots": self.plots(wide, tall)}
        return pixels, meta

    def plots(self, width: int, height: int) -> list:
        """The figure's PLOTS as drawn: [x, y, width, height] in CSS pixels from its top left, one per visible axes whose
        axis is on (a sheet of text or a matrix drawn with the axis off is not a plot). Every grab of every lab lies in
        one (tests/test_web.py): a phone keeps the finger only there, the rest of the figure scrolls the page."""
        found = []
        for ax in self.figure.axes:
            if not (ax.axison and ax.get_visible()):
                continue
            box = ax.get_position()                             # figure fractions from the bottom left, after the draw
            x0, x1 = max(box.x0, 0.0) * width, min(box.x1, 1.0) * width
            top, bottom = (1.0 - min(box.y1, 1.0)) * height, (1.0 - max(box.y0, 0.0)) * height
            if x1 > x0 and bottom > top:
                found.append([round(x0, 2), round(top, 2), round(x1 - x0, 2), round(bottom - top, 2)])
        return found

    # ------------------------------------------------------------------ what the page shows
    def controls_view(self) -> list:
        """Each control as LabView draws it (control_widget, refresh)."""
        found = []
        for control in self.lab.controls:
            value = self.settings.get(control.key, control.values[control.initial])
            label = get_text(LABEL_OF[self.key, control.key]) if (self.key, control.key) in LABEL_OF else control.label
            item = {"key": control.key, "label": label, "tip": control.tip, "visible": bool(self.lab.shown(control, self.settings)),
                    "alone": control.alone, "below": control.below}
            if control.check:
                item |= {"kind": "check", "checked": bool(value)}
            elif control.buttons:
                item |= {"kind": "buttons", "names": list(control.names), "index": control.values.index(value),
                         "series": (self.key, control.key) in bench.SERIES}
            else:
                item |= {"kind": "slider", "index": min(position(control, value), self.top(control)), "top": self.top(control),
                         "text": control.show(value), "ends": list(control.ends),
                         "width": control.width or SLIDER_WIDTH, "quiet": bool(control.shortcuts),
                         "fine_tip": get_text("lab.fine_tip") if control.shortcuts else "",
                         "shortcuts": [{"text": f"{v:g}", "checked": f"{value:g}" == f"{v:g}", "tip": get_text("lab.shortcut_tip", value=v)}
                                       for v in control.shortcuts]}
            found.append(item)
        return found

    def style_of(self, action) -> str:
        """The look of a command (LabView.build_commands' object names): link, primary, quiet, chip or plot."""
        if action.opens:
            return "link"
        if action.primary:
            return "primary"
        if action.quiet:
            return "quiet"
        return "chip" if self.lab.commands_below else "plot"

    def actions_view(self) -> list:
        """Each command as LabView shows it for the state on screen (refresh)."""
        found, state, lab = [], self.state, self.lab
        for action in lab.actions:
            playing = action.motion == "run" and self.motion == "run"
            named = lab.naming(action.key, state) if state is not None else ""
            if action.playing_label:
                label = action.playing_label if self.motion == "run" else named or action.label
            else:
                label = get_text("panel.view_code") if action.opens else named or action.label
            link = lab.link(action.key, state) if state is not None else ""
            found.append({"key": action.key, "label": label, "tip": action.tip, "visible": bool(lab.offered(action.key, self.settings)),
                          "apart": link in APART,           # it opens a layer: the page measures that figure, then asks for it
                          "enabled": bool(state is not None and lab.enabled(action.key, state)) or playing,
                          "toggle": action.toggle, "checked": bool(action.toggle and self.settings.get(action.key)),
                          "playing": playing, "style": self.style_of(action),
                          "place": "top" if lab.commands_below and action.top else "tools"})
        return found

    def view(self) -> dict:
        """The controls, the commands, the strip and the figure's words, as the laboratory's widget shows them."""
        lab, state = self.lab, self.state
        commands = [action for action in lab.actions if not (lab.commands_below and action.top)]
        metrics = []
        inside = state is not None and lab.metrics_in_figure(state)
        if state is not None and not inside:
            for metric in lab.metrics(state):
                metrics.append({"title": minus(metric.title), "value": minus(metric.value), "kind": metric.kind, "tip": minus(metric.tip),
                                "color": metric.color, "detail": minus(metric.detail), "detail_kind": metric.detail_kind})
        table = lab.table(state, self.hovered) if state is not None else None
        text, warning = self.alert
        note = minus(lab.note(state)) if state is not None else ""
        caption = minus(lab.caption(state)) if state is not None else ""
        return {"controls": self.controls_view(), "actions": self.actions_view(),
                "bench": bench.build(self.key, lab, state, self.settings),
                "restore": {"shown": bool(lab.restore), "label": get_text("lab.reset"), "tip": get_text("lab.reset_tip")},
                "lead": minus(lab.lead(state)) if state is not None else "",
                "metrics": metrics,
                "note": {"text": note, "label": get_text("lab.note")},
                "caption": {"text": caption, "label": get_text("lab.measures"), "tip": get_text("lab.measures_tip")},
                "alert": {"text": ("▲  " if warning else "") + minus(text), "warning": warning} if text else None,
                "table": {"columns": [minus(c) for c in table.columns], "rows": [[minus(c) for c in row] for row in table.rows],
                          "total": [minus(c) for c in table.total], "chosen": table.chosen} if table is not None else None,
                "tip": lab.tip or get_text("lab.figure_tip"),
                "cursor": self.cursor(), "draggable": self.draggable(), "holding": self.handle is not None,
                "playing": {"token": self.token, "ms": int(lab.frame_time(self.settings))} if self.motion is not None else None,
                "layout": {"commands_below": bool(lab.commands_below), "tools_row": bool(lab.tools_row),
                           "table_beside": bool(lab.table_beside), "stretch": bool(lab.stretch),
                           "tools_inside": self.tools_inside, "extras_inside": self.extras_inside,
                           "tools_wrap": (len(commands) > MANY_COMMANDS or any(a.quiet for a in commands)) and not lab.commands_below,
                           "height": int(lab.height), "least": self.least(self.drawn[0]) if self.drawn else None}}

# ------------------------------------------------------------------------------
# The application (gui/main_window.MainWindow, without the window)
# ------------------------------------------------------------------------------
class Code:
    """What a code panel shows (gui/widgets.CodePanel): open or not, its reading's key, and the function chosen."""

    def __init__(self):
        self.open = False
        self.context: str | None = None                         # the reading on show (main_window.code_context)
        self.function = 0                                       # the index of the function read (CodePanel.function_index)

    def show(self, reading) -> None:
        """A reading shown from its first function (CodePanel.show_reading)."""
        self.open, self.context, self.function = True, reading.key, 0

    def follow(self, reading) -> None:
        """An active mode that changed brings its own reading (main_window.refresh_lab_code)."""
        if self.open and reading.key != self.context:
            self.show(reading)

class Apart:
    """A laboratory apart (gui/lab_window.LabWindow): on the web a layer over the chapter, its own code panel."""

    def __init__(self, bridge: "Bridge", request: str, snapshot: dict | None = None):
        key, self.texts, self.reading = APART[request]
        self.request = request
        self.view = View(bridge, lab_for(key), snapshot)
        self.code = Code()

class Bridge:
    """The cover, the chapter, the language, the laboratories' states and the code panel: what the page asks, answered."""

    def __init__(self):
        matplotlib_defaults()
        self.chapter = next(iter(CHAPTERS))
        self.on_cover = True
        self.page: View | None = None                           # the chapter's laboratory on screen (OverviewView's)
        self.page_key: str | None = None                        # "<chapter>.overview"
        self.lab_states: dict[str, dict] = {}                   # "<chapter>.<page>" -> {lab key: snapshot}
        self.apart: Apart | None = None                         # the laboratory apart, over the chapter
        self.code = Code()                                      # the chapter's code panel
        self.motion_allowed = True
        self.tokens = 0
        self.serials = 0
        self.sent = None                                        # what the page shows of the figure
        self.shown: str | None = None                           # the last view the page read, as JSON text

    def new_token(self) -> int:
        """A frame token no view has given before (a view built again never matches an old frame)."""
        self.tokens += 1
        return self.tokens

    def new_serial(self) -> int:
        """A number no view has had before: what the page shows is told apart by it, never by an id() Python reuses."""
        self.serials += 1
        return self.serials

    # ------------------------------------------------------------------ the page's one call
    def handle(self, request: str):
        """Answer a request of the page (JSON text): (the view as JSON text, the figure's pixels or None, their meta as
        JSON text, []). Nothing raises out of it: an error is the view's `error` (a traceback, or what was wrong with the
        request), and the page goes on."""
        error, asked = "", {}
        try:
            try:
                asked = json.loads(request)
            except (TypeError, ValueError) as unread:
                raise RequestError(f"the request is not JSON text ({unread})") from None
            if not isinstance(asked, dict):
                asked = {}
                raise RequestError("a request is a JSON object")
            self.carry_out(asked)
        except RequestError as refused:
            error = str(refused)
        except Exception:                                       # the window's report_error: shown, and the page goes on
            error = traceback.format_exc()
        pixels, meta = None, {}
        try:
            pixels, meta = self.picture(asked.get("size"), bool(asked.get("force")))
        except RequestError as refused:
            error = error or str(refused)
        except Exception:
            error = error or traceback.format_exc()
        try:
            view = self.view()
            view["error"] = error
            text = self.shown = dumps(view)
        except Exception:                                       # the last view the page read, with what went wrong
            last = json.loads(self.shown) if self.shown else {"surface": "cover", "top": "cover",
                                                              "language": i18n.current_language()}
            text = dumps({**last, "error": error or traceback.format_exc()})
        try:
            told = dumps(meta)
        except Exception:
            pixels, told = None, "{}"
        return text, pixels, told, []

    def top(self) -> View | None:
        """The laboratory on the topmost surface: the one apart, else the chapter's (None on the cover)."""
        if self.on_cover:
            return None
        return self.apart.view if self.apart is not None else self.page

    def carry_out(self, asked: dict) -> None:
        op = asked.get("op")
        if op not in OPS:
            raise RequestError(f"no operation {op!r}")
        if op == "boot":
            self.boot(asked.get("saved"), asked.get("language"), asked.get("motion", True))
        elif op == "language":
            self.set_language(field(asked, "language", str))
        elif op == "open":
            self.select_chapter(field(asked, "chapter", int))
        elif op == "home":
            self.show_cover()
        elif op == "render":
            return
        elif op == "code":
            self.show_code(asked)
        elif op == "apart_close":
            self.close_apart()
        else:
            view = self.top()
            if view is None and op in LATE:                     # a figure's timer, pointer or key outliving its chapter
                return
            if view is None:
                raise RequestError(f"{op!r} has no laboratory on the cover")
            if op == "control":
                view.set_control(field(asked, "key", str), field(asked, "value"))
            elif op == "pick":
                view.set_value(field(asked, "key", str), field(asked, "index", int))
            elif op == "action":
                view.act(field(asked, "key", str))
            elif op == "restore":
                view.reset()
            elif op == "frame":
                view.frame(field(asked, "token", int))
            elif op == "pointer":
                view.pointer(field(asked, "kind", str), float(field(asked, "x", (int, float))), float(field(asked, "y", (int, float))),
                             bool(asked.get("touch", False)))
            elif op == "key":
                view.press(field(asked, "key", str))

    # ------------------------------------------------------------------ the language, kept by the page
    def boot(self, saved, language, motion) -> None:
        """The first request: the language the page kept (persist), else the browser's (the first run follows the
        system's, gui/main_window.first_run_language); whether the reader allows motion (prefers-reduced-motion)."""
        saved = saved if isinstance(saved, dict) else {}       # what a browser kept is read defensively
        kept = saved.get("language")
        i18n.set_language(kept if isinstance(kept, str) and kept in LANGUAGES else system_language(language))
        self.motion_allowed = motion is not False
        self.lab_states = {}
        self.apart = None
        self.page = self.page_key = None
        self.code = Code()
        self.show_cover()

    def persist(self) -> dict:
        return {"language": i18n.current_language()}

    def set_language(self, language: str) -> None:
        """Another language, at once (gui/main_window.set_language): the laboratory apart comes back in it as it was, and
        the chapter on screen is shown again with its state (its code panel too, from its first function)."""
        if language not in LANGUAGES:
            raise RequestError(f"no language {language!r}")
        if language == i18n.current_language():
            return
        i18n.set_language(language)
        if self.apart is not None:
            request, snapshot, code_open = self.apart.request, self.apart.view.snapshot(), self.apart.code.open
            self.apart = Apart(self, request, snapshot)
            if code_open:
                self.apart.code.show(READINGS[self.apart.reading])
        if self.on_cover:
            return
        code_open = self.code.open
        self.save_page_state()
        self.show_page()
        if code_open:
            self.show_lab_code()

    # ------------------------------------------------------------------ navigation
    def show_cover(self) -> None:
        """The cover: the map of the chapters; the chapter left keeps its state, the layer apart closes."""
        if self.page is not None:
            self.page.halt()
        self.save_page_state()
        self.apart = None
        self.code.open = False
        self.on_cover = True
        self.page = None

    def select_chapter(self, chapter: int) -> None:
        if chapter not in CHAPTERS:
            raise RequestError(f"no chapter {chapter!r}")
        self.save_page_state()                                  # the page left (another chapter's) keeps its state
        self.apart = None
        self.on_cover = False
        self.chapter = chapter
        self.code.open = False
        self.show_page()

    def save_page_state(self) -> None:
        """Keep the laboratory of the page on screen (its settings)."""
        if self.page is None or self.page_key is None:
            return
        self.lab_states.setdefault(self.page_key, {})[CHAPTER_DESIGNS[self.chapter].overview.lab] = self.page.snapshot()

    def show_page(self) -> None:
        """The Overview of the chapter (its one page), with the state it was left in (OverviewView, PageScroll.add_lab)."""
        design = CHAPTER_DESIGNS[self.chapter]
        self.page_key = f"{self.chapter}.{OVERVIEW}"
        key = design.overview.lab
        lab = lab_for(key)
        titled = bool(design.overview.lab_title)
        self.page = View(self, lab, self.lab_states.get(self.page_key, {}).get(key),
                         tools_inside=not titled or lab.commands_below, extras_inside=not titled)

    def requested(self, view: View, topic: str) -> None:
        """A command that opens something (main_window.requested, LabWindow's page_requested): from the chapter, a
        laboratory apart or the code reading; from the laboratory apart, its own code."""
        if self.apart is not None and view is self.apart.view:
            self.apart.code.show(READINGS[self.apart.reading])
        elif topic in APART:
            self.apart = Apart(self, topic)
        else:
            self.show_lab_code()

    def close_apart(self) -> None:
        """The layer apart closed by the reader: forgotten, as the window closed (WA_DeleteOnClose)."""
        if self.apart is None:
            raise RequestError("no laboratory apart is open")
        self.apart = None

    # ------------------------------------------------------------------ View code (main_window.show_lab_code)
    def chapter_reading(self):
        view = self.page
        return reading_for(self.chapter, view.state, view.settings)

    def show_lab_code(self) -> None:
        """An optional reading unit next to the unchanged experiment."""
        if self.page is None or self.page.state is None:
            return
        self.code.show(self.chapter_reading())

    def show_code(self, asked: dict) -> None:
        """The op "code" on the topmost surface: the panel opened (the reading of the mode on screen) or closed, and a
        related function chosen by its index."""
        if self.on_cover:
            raise RequestError("the cover has no code panel")
        apart = self.apart
        code = apart.code if apart is not None else self.code
        if "open" in asked:
            opened = field(asked, "open", bool)
            if opened and not code.open:
                if apart is not None:
                    code.show(READINGS[apart.reading])
                else:
                    self.show_lab_code()
            elif not opened:
                code.open = False
        if "function" in asked:
            if not code.open:
                raise RequestError("the code panel is closed")
            functions = (READINGS[apart.reading] if apart is not None else self.chapter_reading()).functions
            chosen = field(asked, "function", int)
            if not 0 <= chosen < len(functions):
                raise RequestError(f"no function {chosen!r} in this reading")
            code.function = chosen

    # ------------------------------------------------------------------ the picture
    def picture(self, size, force: bool = False) -> tuple:
        """The figure of the topmost surface at the page's size, or None when the page already shows it. (pixels, meta)."""
        view = self.top()
        if view is None or not size:
            if view is None:
                self.sent = None
            return None, {}
        if not isinstance(size, dict) or not isinstance(size.get("width"), (int, float)) or isinstance(size.get("width"), bool):
            raise RequestError("size needs a width in CSS pixels")
        height, ratio = size.get("height"), size.get("ratio", 1.0)
        if height is not None and (not isinstance(height, (int, float)) or isinstance(height, bool)):
            raise RequestError("the height of size is a number of CSS pixels, or null")
        if not isinstance(ratio, (int, float)) or isinstance(ratio, bool) or not ratio > 0:
            raise RequestError("the ratio of size is a positive number")
        pixels, meta = view.render(float(size["width"]), None if height is None else float(height), float(ratio))
        meta["surface"] = "apart" if self.apart is not None else "chapter"
        sent = (view.serial, view.draws, meta["width"], meta["height"], meta["ratio"])
        same = pixels is not None and sent == self.sent and not force
        self.sent = sent if pixels is not None else None
        if same:
            return None, meta | {"same": True}
        meta["same"] = False
        return (None if pixels is None else np.ascontiguousarray(pixels)), meta

    # ------------------------------------------------------------------ what the page shows
    def bar_view(self) -> dict:
        """The chapter bar (main_window.build_toolbar, retranslate_static, fit_chapter_bar): Home, the six chapters with
        their full and short names and their tooltip, the language box."""
        chapters = [{"number": n, "label": c.label, "title": chapter_title(c), "brief": get_text(f"app.chapter_short.{n}"),
                     "full": f"{c.label}  {chapter_title(c)}", "short": f"{c.label}  {get_text(f'app.chapter_short.{n}')}",
                     "tip": chapter_heading(n),
                     "current": not self.on_cover and n == self.chapter} for n, c in CHAPTERS.items()]
        return {"home": {"label": get_text("cover.button"), "tip": get_text("cover.button_tip"), "current": self.on_cover},
                "chapters": chapters,
                "language": {"label": get_text("app.language"), "current": i18n.current_language(),
                             "options": [{"code": code, "name": name} for code, name in LANGUAGES.items()]}}

    def cover_view(self) -> dict:
        """The cover: its words, a card per chapter (its picture's address, its title, its role, the methods it shows),
        the words of the reader's visit (the page keeps which chapters were opened and fills them in), the book, the
        project's repository, and the sheet of the author and the book (gui/cover.AboutSheet's fields)."""
        language = i18n.current_language()
        cards = []
        for n, chapter in CHAPTERS.items():
            cards.append({"chapter": n, "label": chapter.label, "title": chapter_title(chapter), "role": get_text(f"cover.role.{n}", ""),
                          "name": chapter_heading(n), "methods": get_text(f"web.cover.methods.{n}"),
                          "picture": cover_picture(language, n)})
        about = {name: get_text(f"cover.{name}") for name in (
            "about_title", "about_close", "about_close_mark", "author_label", "author_name", "author_note",
            "author_link", "author_url", "literature_label", "book_title", "book_authors", "book_edition", "book_note", "book_cited")}
        about["version"] = get_text("cover.version", version=__version__)
        visit = {name: get_text(f"web.cover.{name}") for name in ("visit", "visited_none", "visited_count", "unlocked", "resume", "begin")}
        visit["states"] = {state: get_text(f"web.cover.state.{state}") for state in ("visited", "current", "unseen")}
        return {"purpose": get_text("cover.purpose"), "title": get_text("cover.title"), "lead": get_text("cover.lead"),
                "version": about["version"], "chapters_label": get_text("web.cover.chapters"), "cards": cards, "visit": visit,
                "reference": get_text("web.cover.reference"), "about_label": about["about_title"],
                "source": {"label": get_text("web.cover.source"), "tip": get_text("web.cover.source_tip"), "url": REPOSITORY_URL},
                "about": about}

    def code_view(self, code: Code, reading, follow: bool) -> dict:
        """A code panel as CodePanel.show_code fills it: the reading's title and note, the functions that can be read, the
        one chosen with its source (without its docstring), its described parts with the 0-based lines each marks, its
        file and the book's reference. `follow`: the reading follows the active mode (the chapter's panel). Closed, or
        with no reading (the cover): {open: false, close}."""
        if not code.open or reading is None:
            return {"open": False, "close": get_text("panel.close")}
        if follow:
            code.follow(reading)
        functions = reading.functions
        index = min(code.function, len(functions) - 1)
        function = functions[index]
        method = reading.code(function)
        source = readable_source(method)
        parts = []
        for part in method.parts:
            lines = sorted({line for anchor in part.anchors for line in anchor_lines(source, anchor)})
            name = html.escape(part.name)                       # gui/widgets.PartRow: the name in bold
            parts.append({"lines": lines, "html": prose_html(f"{part.name}: {part.text}").replace(f"{name}:", f"<b>{name}</b>:", 1)})
        note = reading.note if index == 0 else get_text("panel.related_function", function=function.__name__)
        return {"open": True, "close": get_text("panel.close"), "reading": reading.key, "chip": get_text("panel.python"),
                "title": reading.title, "note": prose_html(note) if note else "",
                "functions": [{"name": f.__name__} for f in functions], "current": index,
                "functions_label": get_text("panel.functions"), "functions_tip": get_text("panel.functions_tip"),
                "key": function_key(function), "name": function.__name__, "source": source,
                "parts_heading": get_text("panel.parts") if parts else "", "parts": parts, "locations": locations(method),
                "reference": prose_html(reading.reference) if reading.reference else ""}

    def chapter_view(self) -> dict:
        """The chapter's page (page_views.OverviewView): overline, title, lead, the laboratory's title and the laboratory."""
        n = self.chapter
        chapter, overview = CHAPTERS[n], CHAPTER_DESIGNS[n].overview
        base = f"page.{n}.{OVERVIEW}"
        title = page_text(f"{base}.title", overview.title) if overview.title else get_text(f"chapter.{n}.title", chapter.title)
        return {"number": n, "label": chapter.label, "lab_key": overview.lab,
                "overline": get_text("page.chapter_overline", label=chapter.label).upper(), "title": title,
                "lead": prose_html(page_text(f"{base}.lead", overview.lead)),
                "lab_title": page_text(f"{base}.lab_title", overview.lab_title) if overview.lab_title else "",
                "lab": self.page.view()}

    def apart_view(self) -> dict | None:
        apart = self.apart
        if apart is None:
            return None
        title, overline, heading = apart.texts
        return {"key": apart.request, "lab_key": APART[apart.request][0], "title": get_text(title),
                "overline": get_text(overline).upper(), "heading": get_text(heading), "lab": apart.view.view(),
                "code": self.code_view(apart.code, READINGS[apart.reading], follow=False),
                "close": {"label": get_text("web.apart.close"), "tip": get_text("web.apart.close_tip")}}

    def view(self) -> dict:
        surface = "cover" if self.on_cover or self.page is None else "chapter"
        view = {"app": get_text("cover.title"), "surface": surface, "language": i18n.current_language(),
                "bar": self.bar_view(), "persist": self.persist(), "texts": {name: get_text(key) for name, key in SHELL_TEXTS.items()},
                "geometry": GEOMETRY, "cover": None, "chapter": None, "code": self.code_view(self.code, None, follow=False),
                "apart": None, "top": "cover"}
        if surface == "cover":
            view["cover"] = self.cover_view()
        else:
            view["chapter"] = self.chapter_view()
            reading = self.chapter_reading() if self.page.state is not None else None
            view["code"] = self.code_view(self.code, reading, follow=True)
            view["apart"] = self.apart_view()
            view["top"] = "apart" if self.apart is not None else "chapter"
        return view
