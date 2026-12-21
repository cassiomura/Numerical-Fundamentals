# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: model.py
# ==============================================================================
"""
The "How it works" scenes of the web version: a SCENE is plain data, computed once at build time (web/build.py
write_scenes) by running the course's own cores on a small fixed example, and played by web/shell/scene.js, which only
moves, fades and reveals what was computed. No Qt, no matplotlib, no NumPy here; nothing of this package is shipped in
app.zip (the page fetches scenes/<language>/<key>.json). This docstring is THE API the scene modules are written from.

A SCENE MODULE (web/scenes/<name>.py, one of scenes.MODULES) and its texts (web/scenes/<name>.json):

    from numerical_fundamentals import integration as core          # geometry ONLY from the course's cores
    from .model import Plot, axes, circle, fade, line, text, track

    def gauss_legendre(say):                       # say: the Texts of this scene in the language being built
        plot = Plot((56, 24, 384, 236), (-0.1, 1.1), (0.0, 3.0))  # math (x, y) -> layout px, y down
        xs, weights = core.gauss_points(0.0, 1.0, 2)
        items = [*axes(plot, ("x", "y")),                         # on screen from t = 0: never an empty picture
                 circle(track((2.0, plot.at((0.0, 0.0))), (5.0, plot.at((xs[0], 0.0)))), 5, fill="BLUE",
                        opacity=fade(1.5, 2.0)),
                 text(plot.at((xs[0], 0.0)), say.tag("x1"), align="center", during=(5.0, None))]
        return say.scene(12.0, (0.0, 4.0, 8.0), items)            # duration, stage starts, items (painting order)

    SCENES = {"gauss_legendre": gauss_legendre}                   # key -> builder; the key is the bench's scene key

    web/scenes/integration.json, every key in both languages:
    {"en":    {"gauss_legendre.title": "Gauss-Legendre", "gauss_legendre.example": "Example: ...",
               "gauss_legendre.stage.1": "...", "gauss_legendre.stage.2": "...", "gauss_legendre.tag.x1": "x₁"},
     "pt_BR": {...the same keys...}}

THE TEXTS (Texts, the builder's `say`): say.title, say.example; say.stage(n) the caption of stage n (1-based, the
"<key>.stage.<n>" keys: say.scene reads them); say.tag(name) a drawn word or formula ("<key>.tag.<name>"), with
str.format places filled from keyword arguments. Every word the picture draws comes from the JSON, in both languages
(a symbol such as "x₁" too, so that a language may write it otherwise); the .py files hold no Portuguese.

THE RULES (Scene refuses a scene that breaks one, naming every problem; tests/test_web_scenes.py checks them again):
- One region, STAGE = 480 x 320 layout px, x to the right and y DOWN from its top-left corner; every item stays inside
  it at every time (a text's box is estimated from its role: ADVANCE em per character).
- 3 to 5 stages (STAGES_FEWEST, STAGES_MOST), the first at 0, each at least STAGE_LEAST = 3 s long (the last one until
  the duration); the duration at most LONGEST = 40 s. A caption is one or two sentences, at most CAPTION_MOST = 110
  characters: the ONLY explanatory sentences of the scene. The picture is never empty at t = 0.
- No number with more than 2 significant digits anywhere in the title, the example, a caption or a drawn text (no run
  of 3 digits, no decimal such as 1.25 or 0.125): a scene shows the method, never a readout. Write symbols (x₁, W₁, h).
- A curve that changes is a STEP track of computed curves (at least 8 per stage of motion); a point or a straight
  construction (a segment, a rectangle) may glide between two computed positions (linear or smooth).
- A stage's construction is complete before the next stage starts: a paused player rests on a stage's END (stage_end:
  REST_END before the next start), so write what leaves at the next stage's start, after it, never before it.

ITEMS, painted in the order of the items' tuple (later over earlier). Every property is a constant or a Track; every
item also takes `opacity` (0 to 1, multiplies every ink; at or below OPACITY_LEAST it is not painted), `clip` (a
constant rectangle (x, y, width, height) the item is cut to, or None; Plot.box cuts to the plot) and `during` (a
constant (start, end) in seconds: the item exists for start <= t < end, end None for "to the end"):
    line(a, b, color, width=1.5, dash=())                  a segment from point a to point b
    polyline(points, color, width=2.0, dash=(), closed=False)
    polygon(points, fill, fill_opacity=0.22, stroke=None, width=1.5)
    circle(centre, radius, fill=None, fill_opacity=1.0, stroke=None, width=1.5)
    rect(corner, size, fill=None, fill_opacity=0.22, stroke=None, width=1.5, radius=0.0)   corner the top-left, size (w, h)
    mark(centre, shape, size, fill=None, stroke=None, width=1.5, angle=0.0)
                                                           shape one of SHAPES: "square", "triangle" (an arrow's head
                                                           pointing along `angle`, radians, x right, y down), "diamond",
                                                           "cross"; size the half-width in px
    text(at, string, role="tag", color=None, align="left", halo=None)
                                                           at (x, y): y the MIDDLE of the line, x its left, centre or
                                                           right end by align; role one of ROLES; color by default the
                                                           role's; halo (default: the role's) a ring of the card's tone
                                                           around the letters, for a word over the picture
A point is (x, y); `points` a tuple of points; `dash` a tuple of lengths in px, on and off.

ROLES (no scene types a size): "tag" 15/600 WHITE with a halo (a symbol on the picture: x₁, W₁ f(x₁), a, b), "word"
15/400 MUTED (a short word on the picture), "formula" 17/400 WHITE (one formula, under the plot or beside it). The
player draws them in Selawik with the "Lab Symbols" face for what Selawik lacks.

COLORS by palette NAME (COLORS; to_json writes their hex, computed from numerical_fundamentals/palette.py and
fundamentals_ui/theme.py): the method's own lab hue for its construction (fixed point, trapezoids, Euler, piecewise
lines GOLD; Newton, Gauss, RK4, the least-squares line, Lagrange BLUE; Simpson, Hermite GREEN), SLATE the reference
(f, the exact solution), YELLOW the one thing changing in this stage, RED a fill-in or a growth, TEAL what is kept,
WHITE the solution point and the tags, PURPLE a second basis function, MUTED and GREY words, DARK_GREY the axes,
BACKGROUND the card's tone under the picture (the halos).

TRACKS: track((t0, v0), (t1, v1), ..., mode=SMOOTH), steps(...) (mode STEP) and fade(start, end, out, gone). Before
the first time the first value, after the last the last; between two keys:
    "linear"  v0 + (v1 - v0) s, s = (t - t0) / (t1 - t0)
    "smooth"  the same with s replaced by its smoothstep s² (3 − 2 s): a move that starts and ends at rest
    "step"    v0 held until t1 (strings, colours, a curve replaced by the next computed one)
Linear and smooth values are numbers or tuples of numbers of one shape (a point, a tuple of points), interpolated
element by element. Two keys at one time make a jump (never at the first key). fade(start, end, out, gone) is the usual
opacity: 0 until start, rising to `high` (1) at end, falling from out to 0 at gone (out None: it stays).

NUMBERS ARE ROUNDED when an item is made, so that what Python checks is what the page plays: times (track times, a
stage's start, `during`, the duration) to TIME_PLACES = 2 decimals, opacities to OPACITY_PLACES = 2, an angle to 3,
every other number (px) to PX_PLACES = 1.

PLOT: Plot(box, xs, ys) maps math coordinates into the stage: box (left, top, width, height) in px, xs = (x0, x1) and
ys = (y0, y1) the math ranges drawn there (y up in math, down on screen). plot.at((x, y)), plot.px(x), plot.py(y),
plot.curve(f, a, b, n) (the points of y = f(x) sampled n + 1 times), plot.points(pairs). axes(plot, names) is the
plot's two axes (DARK_GREY lines through the math origin, or along the box's edges where the origin is outside) and
their names as GREY tags at their ends: NEVER tick numbers.

THE EVALUATOR: frame(scene, t) -> Still(t, stage, caption, shapes), every item alive at t resolved to constants, in
painting order; scene.js implements the same three interpolations on to_json. to_json(scene) is the compact JSON the
build writes (from_json reads it back): {"version", "key", "title", "example", "language", "duration", "size",
"stages": [[start, caption], ...], "items": [{"kind", "during", ...properties}], "colors": {name: hex},
"roles": {name: {"size", "weight"}}}; a Track is {"track": [times], "values": [values], "mode": mode}.
"""
import json
import math
import re
from bisect import bisect_right
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from fundamentals_ui import theme
from numerical_fundamentals import palette

LINEAR, SMOOTH, STEP = "linear", "smooth", "step"
MODES = (LINEAR, SMOOTH, STEP)
STAGE = (480.0, 320.0)                 # layout px: the one region a scene draws in
STAGE_LEAST = 3.0                      # seconds: the shortest stage
STAGES_FEWEST, STAGES_MOST = 3, 5
LONGEST = 40.0                         # seconds: the longest scene
CAPTION_MOST = 110                     # characters of a stage's caption
DIGITS_MOST = 2                        # significant digits of any number a scene writes
REST_END = 0.01                        # seconds before a stage's end where a paused player rests (still that stage)
OPACITY_LEAST = 0.004                  # an item at or below this opacity is not painted
TIME_PLACES, OPACITY_PLACES, ANGLE_PLACES, PX_PLACES = 2, 2, 3, 1
OPACITIES = ("opacity", "fill_opacity")
EDGE = 0.5                             # px an item may reach past the stage's edge (a stroke's half width, rounding)
SAMPLE = 0.25                          # seconds between the times at which the rules check the items
SHAPES = ("square", "triangle", "diamond", "cross")
KINDS = ("line", "polyline", "polygon", "circle", "rect", "mark", "text")
ALIGNS = ("left", "center", "right")
COLORS = {
    "BLUE": palette.BLUE, "GOLD": palette.GOLD, "GREEN": palette.GREEN, "TEAL": palette.TEAL, "RED": palette.RED,
    "SLATE": palette.SLATE, "YELLOW": palette.YELLOW, "PURPLE": palette.PURPLE, "WHITE": theme.TEXT,
    "MUTED": theme.SECONDARY, "GREY": palette.GREY, "DARK_GREY": palette.DARK_GREY, "BACKGROUND": palette.BACKGROUND,
}
COLORED = ("color", "fill", "stroke")  # the properties that name a colour
ROLES = {                              # a text's size in layout px, its weight, its default colour and halo
    "tag": (15, 600, "WHITE", True),
    "word": (15, 400, "MUTED", False),
    "formula": (17, 400, "WHITE", False),
}
ADVANCE = 0.56                         # a character's mean advance in em, an upper estimate (the rules' text boxes)
NUMBER = re.compile(r"\d+(?:\.\d+)?")

# ------------------------------------------------------------------------------ rounding
def rounded(value, places: int):
    """A number, or a tuple of them, to `places` decimals (strings, booleans and None as they are)."""
    if isinstance(value, tuple):
        return tuple(rounded(v, places) for v in value)
    if isinstance(value, float):
        return round(value, places) + 0.0          # never -0.0
    return value

def places_of(name: str) -> int:
    return OPACITY_PLACES if name in OPACITIES else ANGLE_PLACES if name == "angle" else PX_PLACES

# ------------------------------------------------------------------------------ tracks
def blend(a, b, s: float):
    """a + (b - a) s, element by element for tuples of one shape."""
    if isinstance(a, tuple):
        return tuple(blend(x, y, s) for x, y in zip(a, b, strict=True))
    return a + (b - a) * s

def numeric(value) -> bool:
    if isinstance(value, tuple):
        return all(numeric(v) for v in value)
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def shape_of(value):
    return tuple(shape_of(v) for v in value) if isinstance(value, tuple) else None

def as_float(value):
    """Ints made floats, inside tuples too (a track's values keep one type)."""
    if isinstance(value, tuple):
        return tuple(as_float(v) for v in value)
    return float(value) if isinstance(value, int) and not isinstance(value, bool) else value

@dataclass(frozen=True)
class Track:
    """A property that changes with time: its values at its times (non-decreasing) and the mode between them."""
    times: tuple
    values: tuple
    mode: str = SMOOTH

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"unknown mode {self.mode!r}")
        if not self.times or len(self.times) != len(self.values):
            raise ValueError("a track needs as many values as times, at least one")
        if not all(math.isfinite(t) for t in self.times):
            raise ValueError("a track's times are finite numbers")
        object.__setattr__(self, "times", tuple(round(float(t), TIME_PLACES) for t in self.times))
        object.__setattr__(self, "values", tuple(as_float(v) for v in self.values))
        if any(b < a for a, b in zip(self.times, self.times[1:], strict=False)):
            raise ValueError("a track's times must not go back")
        if len(self.times) > 1 and self.times[1] == self.times[0]:
            raise ValueError("a jump at a track's first key is never seen: start the track with the value after it")
        if self.mode != STEP:
            first = shape_of(self.values[0])
            if not all(numeric(v) and shape_of(v) == first for v in self.values):
                raise ValueError("a linear or smooth track interpolates numbers or tuples of numbers of one shape")

    def at(self, t: float):
        """The value at time t."""
        times, values = self.times, self.values
        if t <= times[0]:
            return values[0]
        if t >= times[-1]:
            return values[-1]
        i = bisect_right(times, t) - 1
        if self.mode == STEP:
            return values[i]
        s = (t - times[i]) / (times[i + 1] - times[i])
        if self.mode == SMOOTH:
            s = s * s * (3.0 - 2.0 * s)
        return blend(values[i], values[i + 1], s)

    def rounded(self, places: int) -> "Track":
        return Track(self.times, tuple(rounded(v, places) for v in self.values), self.mode)

def track(*keys, mode: str = SMOOTH) -> Track:
    """A Track from (time, value) pairs in their order."""
    return Track(tuple(float(t) for t, _ in keys), tuple(v for _, v in keys), mode)

def steps(*keys) -> Track:
    """A Track that holds each value until the next time (strings, colours, a curve replaced by the next one)."""
    return track(*keys, mode=STEP)

def fade(start: float, end: float, out: float | None = None, gone: float | None = None, high: float = 1.0) -> Track:
    """The usual opacity: 0 until start, `high` from end (smoothly), and, given out and gone, back to 0 from out to gone."""
    keys = [(start, 0.0), (end, high)]
    if out is not None:
        keys += [(out, high), (out if gone is None else gone, 0.0)]
    return track(*keys)

# ------------------------------------------------------------------------------ items
class Item:
    """One thing painted: its kind (KINDS), its properties (constants or Tracks, every number rounded) and the span it
    exists in (during)."""
    __slots__ = ("kind", "props", "during")

    def __init__(self, kind: str, props: dict, during: tuple | None = None):
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        if isinstance(props.get("clip"), Track):
            raise ValueError("clip is a constant")
        for name in COLORED:
            for value in values_of(props.get(name)):
                if value is not None and value not in COLORS:
                    raise ValueError(f"{kind}: {value!r} is not a colour of the scenes ({', '.join(COLORS)})")
        self.kind = kind
        self.props = {name: (value.rounded(places_of(name)) if isinstance(value, Track)
                             else rounded(as_float(value), places_of(name))) for name, value in props.items()}
        self.during = None if during is None else (round(float(during[0]), TIME_PLACES),
                                                   None if during[1] is None else round(float(during[1]), TIME_PLACES))

    def alive(self, t: float) -> bool:
        if self.during is None:
            return True
        start, end = self.during
        return start <= t and (end is None or t < end)

    def resolve(self, t: float) -> dict | None:
        """The shape at time t, every property a constant; None when it does not exist then or cannot be seen."""
        if not self.alive(t):
            return None
        shape = {"kind": self.kind}
        for name, value in self.props.items():
            shape[name] = value.at(t) if isinstance(value, Track) else value
        return None if shape["opacity"] <= OPACITY_LEAST else shape

    def times(self) -> set[float]:
        """Every key time of its tracks and of its span (where the rules look at it, besides the regular samples)."""
        found = {t for value in self.props.values() if isinstance(value, Track) for t in value.times}
        if self.during is not None:
            found.add(self.during[0])
            if self.during[1] is not None:
                found.add(max(self.during[0], self.during[1] - REST_END))
        return found

    def __eq__(self, other) -> bool:
        return isinstance(other, Item) and (self.kind, self.props, self.during) == (other.kind, other.props, other.during)

    def __repr__(self) -> str:
        return f"Item({self.kind!r}, {self.props!r}, during={self.during!r})"

def values_of(value) -> tuple:
    return value.values if isinstance(value, Track) else (value,)

def item(kind: str, during, **props) -> Item:
    return Item(kind, props, during)

def line(a, b, color: str, width=1.5, dash=(), opacity=1.0, clip=None, during=None) -> Item:
    return item("line", during, a=a, b=b, color=color, width=width, dash=tuple(dash), opacity=opacity, clip=clip)

def polyline(points, color: str, width=2.0, dash=(), closed=False, opacity=1.0, clip=None, during=None) -> Item:
    return item("polyline", during, points=points, color=color, width=width, dash=tuple(dash), closed=closed,
                opacity=opacity, clip=clip)

def polygon(points, fill: str | None, fill_opacity=0.22, stroke=None, width=1.5, opacity=1.0, clip=None,
            during=None) -> Item:
    return item("polygon", during, points=points, fill=fill, fill_opacity=fill_opacity, stroke=stroke, width=width,
                opacity=opacity, clip=clip)

def circle(centre, radius, fill=None, fill_opacity=1.0, stroke=None, width=1.5, opacity=1.0, clip=None,
           during=None) -> Item:
    return item("circle", during, centre=centre, radius=radius, fill=fill, fill_opacity=fill_opacity, stroke=stroke,
                width=width, opacity=opacity, clip=clip)

def rect(corner, size, fill=None, fill_opacity=0.22, stroke=None, width=1.5, radius=0.0, opacity=1.0, clip=None,
         during=None) -> Item:
    return item("rect", during, corner=corner, size=size, fill=fill, fill_opacity=fill_opacity, stroke=stroke,
                width=width, radius=radius, opacity=opacity, clip=clip)

def mark(centre, shape: str, size, fill=None, stroke=None, width=1.5, angle=0.0, opacity=1.0, clip=None,
         during=None) -> Item:
    if shape not in SHAPES:
        raise ValueError(f"unknown shape {shape!r}")
    return item("mark", during, centre=centre, shape=shape, size=size, fill=fill, stroke=stroke, width=width,
                angle=angle, opacity=opacity, clip=clip)

def text(at, string, role: str = "tag", color=None, align: str = "left", halo=None, opacity=1.0, clip=None,
         during=None) -> Item:
    if role not in ROLES or align not in ALIGNS:
        raise ValueError(f"unknown role {role!r} or alignment {align!r}")
    if any("<" in str(value) for value in values_of(string)):
        raise ValueError("a scene's text holds no '<'")
    _, _, ink, ringed = ROLES[role]
    return item("text", during, at=at, string=string, role=role, color=color or ink, align=align,
                halo=ringed if halo is None else bool(halo), opacity=opacity, clip=clip)

# ------------------------------------------------------------------------------ the scene
@dataclass(frozen=True)
class Stage:
    start: float
    caption: str

    def __post_init__(self):
        object.__setattr__(self, "start", round(float(self.start), TIME_PLACES))

@dataclass(frozen=True)
class Scene:
    """A "How it works" scene: see the module's docstring. Made, it is checked (problems): a broken rule is refused."""
    key: str
    title: str
    example: str
    language: str
    duration: float
    stages: tuple
    items: tuple

    def __post_init__(self):
        object.__setattr__(self, "duration", round(float(self.duration), TIME_PLACES))
        object.__setattr__(self, "stages", tuple(self.stages))
        object.__setattr__(self, "items", tuple(self.items))
        found = problems(self)
        if found:
            raise ValueError(f"the scene {self.key!r} ({self.language}) breaks the rules:\n  " + "\n  ".join(found))

    def stage_at(self, t: float) -> int:
        """The index of the stage on screen at time t."""
        return max(0, bisect_right([stage.start for stage in self.stages], t) - 1)

    def ends(self) -> tuple:
        """Where each stage ends: the next one's start, the last one's the duration."""
        return tuple(stage.start for stage in self.stages[1:]) + (self.duration,)

    def stage_end(self, index: int) -> float:
        """The last instant still of stage `index`, where a paused player rests (its construction complete)."""
        if index + 1 < len(self.stages):
            return round(max(self.stages[index].start, self.stages[index + 1].start - REST_END), TIME_PLACES)
        return self.duration

@dataclass(frozen=True)
class Still:
    """What is on screen at a time: the stage (0-based), its caption, and the shapes alive, in painting order."""
    t: float
    stage: int
    caption: str
    shapes: list

def frame(scene: Scene, t: float) -> Still:
    """The scene at time t (clamped to [0, duration])."""
    t = min(max(float(t), 0.0), scene.duration)
    stage = scene.stage_at(t)
    shapes = [shape for shape in (each.resolve(t) for each in scene.items) if shape is not None]
    return Still(t, stage, scene.stages[stage].caption, shapes)

# ------------------------------------------------------------------------------ the rules
def long_numbers(string: str) -> list[str]:
    """The numbers of a text with more than DIGITS_MOST significant digits ("125", "1.25", "0.125"; not "0.25", "16")."""
    found = []
    for number in NUMBER.findall(string):
        significant = number.replace(".", "").lstrip("0")
        if len(significant) > DIGITS_MOST:
            found.append(number)
    return found

def reach(shape: dict) -> tuple[float, float, float, float]:
    """The box (x0, y0, x1, y1) a resolved shape covers; a text's from its role's size and ADVANCE per character."""
    kind = shape["kind"]
    if kind == "text":
        size = ROLES[shape["role"]][0]
        x, y = shape["at"]
        wide = ADVANCE * size * len(str(shape["string"]))
        x0 = x if shape["align"] == "left" else x - wide / 2 if shape["align"] == "center" else x - wide
        return (x0, y - size * 0.6, x0 + wide, y + size * 0.6)
    if kind == "circle":
        (x, y), r = shape["centre"], shape["radius"]
        return (x - r, y - r, x + r, y + r)
    if kind == "mark":
        (x, y), r = shape["centre"], shape["size"]
        return (x - r, y - r, x + r, y + r)
    if kind == "rect":
        (x, y), (w, h) = shape["corner"], shape["size"]
        return (min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h))
    points = [shape["a"], shape["b"]] if kind == "line" else list(shape["points"])
    xs, ys = [p[0] for p in points] or [0.0], [p[1] for p in points] or [0.0]
    return (min(xs), min(ys), max(xs), max(ys))

def seen(shape: dict) -> tuple[float, float, float, float]:
    """The box a resolved shape covers on screen: its reach cut to its clip."""
    x0, y0, x1, y1 = reach(shape)
    if shape.get("clip") is None:
        return (x0, y0, x1, y1)
    cx, cy, cw, ch = shape["clip"]
    return (max(x0, cx), max(y0, cy), min(x1, cx + cw), min(y1, cy + ch))

def texts_of(scene: Scene) -> list[str]:
    """Every string the scene writes: its title, example, captions and every value of its texts."""
    found = [scene.title, scene.example, *(stage.caption for stage in scene.stages)]
    for each in scene.items:
        if each.kind == "text":
            found += [str(value) for value in values_of(each.props["string"])]
    return found

def check_times(scene: Scene) -> list[float]:
    """The times at which the rules look: every SAMPLE seconds, every key time of every item, every stage's end."""
    times = {round(k * SAMPLE, TIME_PLACES) for k in range(int(scene.duration / SAMPLE) + 1)} | {scene.duration}
    for each in scene.items:
        times |= {t for t in each.times() if 0 <= t <= scene.duration}
    times |= {scene.stage_end(index) for index in range(len(scene.stages))}
    return sorted(times)

def problems(scene: Scene) -> list[str]:
    """Every rule of the module's docstring the scene breaks, one sentence each (empty: the scene is fine)."""
    found = []
    stages, duration = scene.stages, scene.duration
    if not scene.title or not scene.example:
        found.append("a scene has a title and an example")
    if not STAGES_FEWEST <= len(stages) <= STAGES_MOST:
        found.append(f"{len(stages)} stages: a scene has {STAGES_FEWEST} to {STAGES_MOST}")
    if duration > LONGEST:
        found.append(f"lasts {duration} s: at most {LONGEST}")
    starts = [stage.start for stage in stages]
    if not starts or starts[0] != 0:
        found.append("the first stage starts at 0")
    for index, (start, end) in enumerate(zip(starts, scene.ends(), strict=False)):
        if end - start < STAGE_LEAST - 1e-9:
            found.append(f"stage {index + 1} lasts {end - start:.2f} s: at least {STAGE_LEAST}")
    for index, stage in enumerate(stages):
        if not stage.caption or len(stage.caption) > CAPTION_MOST:
            found.append(f"the caption of stage {index + 1} has {len(stage.caption)} characters: 1 to {CAPTION_MOST}")
    for string in texts_of(scene):
        if long_numbers(string):
            found.append(f"{string!r} writes {long_numbers(string)[0]}: at most {DIGITS_MOST} significant digits")
    if found:
        return found
    if not frame(scene, 0.0).shapes:
        found.append("the picture is empty at t = 0 (a paused opening would show nothing)")
    width, height = STAGE
    outside = set()
    for t in check_times(scene):
        for index, each in enumerate(scene.items):
            shape = each.resolve(t)
            if shape is None or index in outside:
                continue
            x0, y0, x1, y1 = seen(shape)
            if x0 < -EDGE or y0 < -EDGE or x1 > width + EDGE or y1 > height + EDGE:
                outside.add(index)
                found.append(f"item {index} ({each.kind}) leaves the {width:g} x {height:g} stage at t = {t}: "
                             f"({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f})")
    return found

# ------------------------------------------------------------------------------ JSON
def encoded(value):
    if isinstance(value, Track):
        return {"track": list(value.times), "values": [encoded(v) for v in value.values], "mode": value.mode}
    if isinstance(value, tuple):
        return [encoded(v) for v in value]
    return value

def decoded(value):
    if isinstance(value, dict) and "track" in value:
        return Track(tuple(value["track"]), tuple(decoded(v) for v in value["values"]), value["mode"])
    if isinstance(value, list):
        return tuple(decoded(v) for v in value)
    return value

def as_data(scene: Scene) -> dict:
    """The scene as plain JSON-ready data (to_json's)."""
    return {"version": 1, "key": scene.key, "title": scene.title, "example": scene.example, "language": scene.language,
            "duration": scene.duration, "size": list(STAGE),
            "stages": [[stage.start, stage.caption] for stage in scene.stages],
            "items": [{"kind": each.kind, "during": encoded(each.during)}
                      | {name: encoded(value) for name, value in each.props.items()} for each in scene.items],
            "colors": dict(COLORS),
            "roles": {name: {"size": size, "weight": weight} for name, (size, weight, _, _) in ROLES.items()}}

def to_json(scene: Scene) -> str:
    """The scene as compact JSON, for the page's player (web/shell/scene.js)."""
    return json.dumps(as_data(scene), ensure_ascii=False, separators=(",", ":"))

def from_json(written: str) -> Scene:
    """A scene from to_json's text."""
    data = json.loads(written)
    items = tuple(Item(record["kind"], {name: decoded(value) for name, value in record.items()
                                        if name not in ("kind", "during")}, decoded(record["during"]))
                  for record in data["items"])
    return Scene(data["key"], data["title"], data["example"], data["language"], data["duration"],
                 tuple(Stage(start, caption) for start, caption in data["stages"]), items)

# ------------------------------------------------------------------------------ the texts
@cache
def catalog(path: Path) -> dict:
    """A scene module's JSON: {language: {key: text}}."""
    return json.loads(path.read_text(encoding="utf-8"))

class Texts:
    """The texts of one scene in one language, from the JSON beside its module (`say` in a builder)."""

    def __init__(self, path: Path, key: str, language: str):
        self.path, self.key, self.language = Path(path), key, language

    def text(self, name: str, **places) -> str:
        table = catalog(self.path).get(self.language, {})
        full = f"{self.key}.{name}"
        if full not in table:
            raise KeyError(f"{self.path.name}: no text {full!r} in {self.language!r}")
        return table[full].format(**places) if places else table[full]

    @property
    def title(self) -> str:
        return self.text("title")

    @property
    def example(self) -> str:
        return self.text("example")

    def stage(self, number: int) -> str:
        """The caption of stage `number`, counted from 1."""
        return self.text(f"stage.{number}")

    def tag(self, name: str, **places) -> str:
        """A word or formula the picture draws."""
        return self.text(f"tag.{name}", **places)

    def stages(self, starts) -> tuple:
        """The stages starting at `starts`, each with its caption."""
        return tuple(Stage(start, self.stage(number)) for number, start in enumerate(starts, start=1))

    def scene(self, duration: float, starts, items) -> Scene:
        """The scene of this key: its title, example and captions from the JSON, its stages at `starts`."""
        return Scene(self.key, self.title, self.example, self.language, duration, self.stages(starts), tuple(items))

# ------------------------------------------------------------------------------ the plot
@dataclass(frozen=True)
class Plot:
    """Math coordinates (x right, y UP) in the stage's px (y down): box (left, top, width, height), xs and ys the math
    ranges drawn there."""
    box: tuple
    xs: tuple
    ys: tuple

    def px(self, x: float) -> float:
        left, _, width, _ = self.box
        return left + (x - self.xs[0]) / (self.xs[1] - self.xs[0]) * width

    def py(self, y: float) -> float:
        _, top, _, height = self.box
        return top + (self.ys[1] - y) / (self.ys[1] - self.ys[0]) * height

    def at(self, point) -> tuple[float, float]:
        return (self.px(point[0]), self.py(point[1]))

    def points(self, pairs) -> tuple:
        return tuple(self.at(pair) for pair in pairs)

    def curve(self, f, a: float, b: float, n: int = 64) -> tuple:
        """The points of y = f(x) for n + 1 equally spaced x from a to b."""
        return tuple(self.at((a + (b - a) * k / n, f(a + (b - a) * k / n))) for k in range(n + 1))

def axes(plot: Plot, names: tuple = ("x", "y"), opacity=1.0, during=None) -> list[Item]:
    """The plot's two axes, DARK_GREY lines through the math origin (along the box's bottom or left edge where the origin
    is outside), and their names as GREY tags beyond their ends. Never a tick number."""
    left, top, width, height = plot.box
    x0 = plot.px(0.0) if plot.xs[0] <= 0 <= plot.xs[1] else left
    y0 = plot.py(0.0) if plot.ys[0] <= 0 <= plot.ys[1] else top + height
    return [line((left, y0), (left + width, y0), "DARK_GREY", width=1.0, opacity=opacity, during=during),
            line((x0, top), (x0, top + height), "DARK_GREY", width=1.0, opacity=opacity, during=during),
            text((left + width + 8, y0), names[0], color="GREY", opacity=opacity, during=during),
            text((x0, top - 12), names[1], color="GREY", align="center", opacity=opacity, during=during)]
