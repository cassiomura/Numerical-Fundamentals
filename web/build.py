# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: build.py
# ==============================================================================
"""
The build of the web version: a static site in web/dist/ (a build product, git-ignored) that any static host serves,
from a sub-path too (GitHub Pages at https://<user>.github.io/Numerical-Fundamentals/): every address in it is
relative. No server and no build tool: the standard library, the project's own packages, matplotlib's DejaVu and the
fontTools that comes with matplotlib. The application's package runs in the browser under Pyodide (CPython on
WebAssembly) in a Web Worker (shell/worker.js); web/bridge.py plays the window's part there, without Qt.

    python web/build.py                                   builds web/dist/
    python -m http.server 8775 --directory web/dist       serves it here (.claude/launch.json: "web")
    python -m http.server 8776 --directory web            serves it from the sub-path /dist/ ("web-subpath")

The build itself imports PySide6 (installed wherever the project is: `pip install -e ".[dev]"`, locally and on CI),
because two things it exports live in modules that import Qt: the code's tokens (fundamentals_ui/code.python_tokens)
and the desktop's theme (gui/style.THEME and its type scale). The site never imports Qt.

What it writes (`build(dist)`; the directory is emptied first):
- index.html, app.js, cover.js, lab.js, code.js, scene.js, worker.js, style.css, lab.css, scene.css: the shell
  (web/shell/, SHELL_FILES), with {{BUILD}} (the build's fingerprint, the first 12 hex digits of a SHA-256 over
  everything the site holds, so a browser never mixes two builds: every address of the site's own files carries
  ?v=BUILD), {{PYODIDE}} (PYODIDE_URL), {{VERSION}} (numerical_fundamentals.__version__), {{CSP}} (the
  Content-Security-Policy below) and {{SCENES}} (the keys of the scenes written, separated by spaces) replaced.
- scenes/<language>/<key>.json: every "How it works" scene a module of web/scenes/ registers, in each language, as
  web/scenes/model.to_json writes it (the model is web/scenes/model.py's docstring). Built here, in CPython, from the
  course's cores; web/scenes/ is never in app.zip (the worker builds no scene: the page fetches the one it plays).
- app.zip: what the worker unpacks into Pyodide's in-memory file system (/app, put first on sys.path). Its members
  are the .py modules of numerical_fundamentals/ and fundamentals_ui/ that do not need Qt, the catalogs
  (numerical_fundamentals/i18n/locales/*/*.json) at their paths in the repository, and web/bridge.py and web/bench.py as bridge.py and bench.py.
  The rule (`left_out`, checked by tests/test_web_build.py): a module is left out when it imports PySide6 or shiboken6
  anywhere in it (a function's body too), when it imports a module left out by that rule (so gui/lab_window.py and
  __main__.py go with gui/widgets.py), and when it belongs to numerical_fundamentals.validation (the comparison with
  the book's answer keys and with SciPy: not part of the laboratory). A shipped module that imports
  numerical_fundamentals.validation stops the build (it would need a module split). Every member has the same date
  (ZIP_TIME), in the order of its name: the same sources give the same bytes.
- texts.json: what the page must say before Python has started, in both languages, from the catalogs' keys BOOT_TEXTS
  (the shell's own catalog, i18n/locales/<language>/web.json). A key missing from a language stops the build.
      {"en": {"web.loading": "...", "web.loading_python": "...", "web.loading_step": "Step {n} of {total}",
              "web.loading_failed": "...", "web.loading_stalled": "... {seconds} ...", "web.unsupported": "...",
              "web.retry": "...", "web.preparing": "..."},
       "pt_BR": {...the same keys...}}
- code.json: the Python source of every function a reading of "View code" can show (every function of every
  gui/lab_code.READINGS entry: the primary function and its related ones; CHAPTER_READINGS and APART_READINGS name
  readings of READINGS), coloured with fundamentals_ui/code.python_tokens:
      {"functions": {"<module>.<function>": {"source": "<text>", "lines": [[["<text>", "<kind>"], ...], ...]}, ...},
       "readings": {"<reading key>": ["<module>.<function>", ...], ...}}
  The key of a function is the last component of function.__module__, a dot and function.__name__ ("roots.newton_phi",
  "least_squares.combine" for explorers/least_squares.combine); two different functions with one key stop the build.
  "source" is exactly the text the desktop's code panel shows for that function (gui/widgets.CodePanel.show_code:
  code_notes.readable_source of Reading.code(function), i.e. the function without its docstring, dedented), so the
  0-based line numbers the bridge sends for the described parts index it. "lines" has one entry per line of
  source.split("\n"); each is a list of runs [text, kind] whose texts joined give that line exactly (an empty line is
  []). kind is a token class of python_tokens ("keyword", "control", "function", "class", "variable", "number",
  "string", "comment") or "default" for what it leaves plain (operators, blanks, punctuation). "readings" lists the
  keys of each reading's functions in the panel's order (its primary function first).
- theme.css: the desktop's colours and type scale as CSS custom properties on :root (never edit it; edit the Python):
      --theme-<name>    every #RRGGBB of fundamentals_ui/theme.py (SURFACE, RAISED, TEXT, SECONDARY, ACCENT, ...)
      --palette-<name>  every #RRGGBB of numerical_fundamentals/palette.py (BACKGROUND, BLUE, ..., CARD, TRACK, HOVER, ...)
      --style-<field>   every field of gui/style.THEME (window, surface, raised, ..., radius and button-radius in px)
      --code-<kind>     fundamentals_ui/code.CODE_COLORS (background, default, keyword, ..., line), VS Code's Dark+
      --size-<object>   the font size in pt of each object name of gui/style's sheet (a rule "QType#Name" or
      --weight-<object> "QType#Name[kind=\"k\"]", the latter as <name>-<k>), and its font weight where it sets one
  Names are lower case with "-" for "_" and for the camel case of an object name (CodeTitle: --size-code-title). Then
  one class per token kind, .tok-<kind> { color: var(--code-<kind>); }, for the runs of code.json.
- fonts/: Selawik 1.01 (web/fonts/, Microsoft's, SIL Open Font License 1.1, OFL.txt beside it): selawk.woff2 (400),
  selawksb.woff2 (600), selawkb.woff2 (700); and symbols.ttf / symbols-bold.ttf, matplotlib's own DejaVu Sans and
  DejaVu Sans Bold cut to the characters the site may show that Selawik lacks (symbol_characters: every character
  above ASCII in the shipped modules, the catalogs, the bridge, the shell and the scenes' modules and texts (web/scenes/),
  less those all three Selawik faces hold),
  their subscripts scaled and lowered to hang under the baseline (lower_subscripts), with DejaVu's licence
  (LICENSE_DEJAVU.txt). The figures are drawn by matplotlib with its own DejaVu, as on the desktop: no face is added to
  matplotlib (web/fonts' .ttf files are read here for their character maps only, never shipped).
- cover.json: the cover's view in each language, exactly what the bridge answers to `boot` in it (web/bridge.py, run
  here in CPython), so that the page shows the cover at once, before Pyodide has started:
      {"en": {<the view, as web/README.md "The view" says it>}, "pt_BR": {...}}
- covers/<language>/<chapter>.webp: the cover's pictures (the view's cover.cards[].picture), the chapter's laboratory in
  its first state drawn by the bridge at COVER_SIZE, then drawn again without its words (plain_figure: no legend, no
  hint, no label, no tick number; the plots stay where they are), cut to its plots (meta.plots), made 2 : 1 (a tall
  plot cut to COVER_TALLEST about its middle, then grown with the figure's own ground on both sides), scaled to COVER_PICTURE pixels and written as lossy WebP (Pillow, matplotlib's own dependency)
  without metadata: the same sources give the same bytes.
- icons/: the SVG icons of gui/assets/icons/ and of web/icons/ (the web's own: the bar's mark, the cover's arrow and
  close; 16 px line icons in currentColor that a CSS mask colours, as gui/style.icon does, but the mark, drawn in its
  own colours; a name in both folders stops the build), and the application's icon as icons/app.svg (the favicon).
- version.json: {"version": "<numerical_fundamentals.__version__>", "build": "<BUILD>", "pyodide": "<PYODIDE_VERSION>"}.
- .nojekyll: GitHub Pages serves every file as it is.

Third parties and privacy: the site is static and sets no cookie, runs no analytics and embeds no font, frame or
tracker of anyone else; the laboratory runs in the visitor's browser and nothing is sent anywhere. Its one third party
is jsDelivr (cdn.jsdelivr.net), which serves Pyodide at its exact version (PYODIDE_URL) and the packages Pyodide loads
(NumPy, matplotlib and theirs, checked by Pyodide against the SHA-256 of its pyodide-lock.json); a visit discloses
the visitor's IP address to the host and to jsDelivr, and the pages send no Referer (<meta name="referrer">). The
faces are served by the site itself.
"""
import ast
import dataclasses
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SHELL = WEB / "shell"
FONTS = WEB / "fonts"                   # Selawik 1.01 (github.com/microsoft/Selawik, SIL OFL 1.1) and its licence
DIST = WEB / "dist"
BRIDGE = WEB / "bridge.py"
BENCH = WEB / "bench.py"            # the bench's data, imported by the bridge: shipped beside it
PACKAGE = ROOT / "numerical_fundamentals"
SHARED = ROOT / "fundamentals_ui"
LOCALES = PACKAGE / "i18n" / "locales"
ASSETS = PACKAGE / "gui" / "assets"
WEB_ICONS = WEB / "icons"                # the web's own icons, beside the desktop's
PYODIDE_VERSION = "0.29.5"              # Python 3.13, NumPy 2.2.5, matplotlib 3.8.4 (its pyodide-lock.json)
PYODIDE_URL = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
SHELL_FILES = ("index.html", "app.js", "cover.js", "lab.js", "code.js", "scene.js", "worker.js", "style.css", "lab.css",
               "scene.css")
SCENES = WEB / "scenes"                 # the "How it works" scenes, built here (write_scenes), never shipped in app.zip
# The page's Content-Security-Policy, stamped into index.html as a <meta> (GitHub Pages sets no header): the site's own
# files, Pyodide's folder of jsDelivr at its exact version (the worker's importScripts and fetches, should a browser
# apply the page's policy to its worker), WebAssembly compiled ('wasm-unsafe-eval', never 'unsafe-eval'), no inline
# script or style, no plugin, no <base>, no form, no frame, no media. A <meta> cannot carry frame-ancestors.
CSP = "; ".join((
    "default-src 'self'",
    f"script-src 'self' {PYODIDE_URL} 'wasm-unsafe-eval'",
    "worker-src 'self'",
    f"connect-src 'self' {PYODIDE_URL}",
    "img-src 'self'",
    "style-src 'self'",
    "font-src 'self'",
    "media-src 'none'",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-src 'none'",
))
ZIP_TIME = (2026, 1, 1, 0, 0, 0)        # every member of app.zip: the same bytes for the same sources
QT = ("PySide6", "shiboken6")
LEFT_OUT = ("numerical_fundamentals.validation",)       # the comparison with the book and with SciPy, not the laboratory
BOOT_TEXTS = ("web.loading", "web.loading_python", "web.loading_step", "web.loading_failed", "web.loading_stalled",
              "web.unsupported", "web.retry", "web.preparing")
COVER_SIZE = {"width": 720, "height": 360, "ratio": 1.5}   # a cover's picture: the laboratory drawn at this size (CSS px)
COVER_PICTURE = (640, 320)              # pixels of a cover's picture as written (2 : 1)
COVER_MARGIN = 2                        # CSS px kept around the plots (more catches a title's lower edge)
COVER_QUALITY = 82                      # WebP's quality
COVER_TALLEST = 1.4                     # width : height under which a tall plot loses rows (its middle kept) before it is grown
FACES = ("selawk", "selawksb", "selawkb")               # regular 400, semibold 600, bold 700
SYMBOLS = {"symbols.ttf": "DejaVuSans.ttf", "symbols-bold.ttf": "DejaVuSans-Bold.ttf"}    # the glyphs Selawik lacks
# The subscripts of the page's symbols (digits, signs, and the Latin letters U+1D62 to U+1D6A, U+2090 to U+209C, U+2C7C):
# DejaVu's stand on the baseline, as tall as its figures; beside Selawik's letters they read as "x1". They are scaled
# and lowered to Segoe UI's (its subscript one hangs 0.12 em under the baseline): SUBSCRIPT_SCALE of their size,
# SUBSCRIPT_DROP font units (of 2048) down. Only the page's subset: the figure keeps matplotlib's DejaVu.
SUBSCRIPTS = (*range(0x2080, 0x208F), *range(0x1D62, 0x1D6B), *range(0x2090, 0x209D), 0x2C7C)
SUBSCRIPT_SCALE = 0.88
SUBSCRIPT_DROP = 250
PLAIN = "default"                       # the kind of what python_tokens leaves uncoloured
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ------------------------------------------------------------------------------ app.zip
def module_name(path: Path) -> str:
    parts = path.relative_to(ROOT).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)

def sources() -> dict[str, Path]:
    """Every module of the two packages, by its dotted name."""
    found = {}
    for package in (PACKAGE, SHARED):
        for path in sorted(package.rglob("*.py")):
            if "__pycache__" not in path.parts:
                found[module_name(path)] = path
    return found

def imports(path: Path, known=()) -> set[str]:
    """The dotted names a file imports, anywhere in it (a function's body too), with their parent packages; a name
    imported from a package is counted as a module when it is one of `known`."""
    name = module_name(path) if path.is_relative_to(ROOT) and path.parent != WEB else path.stem
    package = name if path.name == "__init__.py" else name.rpartition(".")[0]
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor = package.split(".")[:len(package.split(".")) - node.level + 1]
                base = ".".join(anchor + ([node.module] if node.module else []))
            found.add(base)
            found |= {f"{base}.{alias.name}" for alias in node.names if f"{base}.{alias.name}" in known}
    return {".".join(module.split(".")[:end]) for module in found if module for end in range(1, module.count(".") + 2)}

def left_out(found: dict[str, Path]) -> dict[str, str]:
    """The modules app.zip leaves out, each with its reason: it imports Qt, it imports a module left out for Qt, or it
    belongs to LEFT_OUT. A shipped module that imports one of LEFT_OUT stops the build."""
    graph = {name: imports(path, found) for name, path in found.items()}
    why = {}
    for name, imported in graph.items():
        qt = sorted(module for module in imported if module.split(".")[0] in QT)
        if qt:
            why[name] = f"imports {qt[0]}"
        elif any(name == folder or name.startswith(folder + ".") for folder in LEFT_OUT):
            why[name] = "not part of the laboratory"
    changed = True
    while changed:
        changed = False
        for name, imported in graph.items():
            through = sorted(module for module in imported if module in why and why[module] != "not part of the laboratory")
            if name not in why and through:
                why[name] = f"imports {through[0]}, which needs Qt"
                changed = True
    for name, imported in graph.items():
        needed = sorted(module for module in imported if why.get(module) == "not part of the laboratory")
        if name not in why and needed:
            raise SystemExit(f"{found[name].relative_to(ROOT)} imports {needed[0]}, which the site does not ship: split the module")
    return why

def shipped() -> list[tuple[Path, str]]:
    """The files of app.zip and their names in it, in the order of the names: the modules that need no Qt, the
    catalogs, and the bridge (which must import nothing the site leaves out)."""
    found = sources()
    out = left_out(found)
    files = [(path, path.relative_to(ROOT).as_posix()) for name, path in found.items() if name not in out]
    files += [(path, path.relative_to(ROOT).as_posix()) for path in sorted(LOCALES.glob("*/*.json"))]
    for module in (BRIDGE, BENCH):
        needed = sorted(name for name in imports(module, found) if name in out or name.split(".")[0] in QT)
        if needed:
            raise SystemExit(f"web/{module.name} imports {needed[0]}, which the site does not ship")
    files += [(BRIDGE, "bridge.py"), (BENCH, "bench.py")]
    return sorted(files, key=lambda item: item[1])

def write_zip(target: Path) -> None:
    """app.zip, every member deflated at level 9 (a member written from a ZipInfo takes no level from the archive)."""
    with zipfile.ZipFile(target, "w") as archive:
        for path, name in shipped():
            archive.writestr(zipfile.ZipInfo(name, date_time=ZIP_TIME), text_bytes(path), compress_type=zipfile.ZIP_DEFLATED,
                             compresslevel=9)

def text_bytes(path: Path) -> bytes:
    """A text file of the repository as UTF-8 with LF line ends, whatever the working copy's (CRLF on Windows)."""
    return path.read_text(encoding="utf-8").encode("utf-8")

# ------------------------------------------------------------------------------ the page's faces
def strings(data) -> list[str]:
    if isinstance(data, str):
        return [data]
    if isinstance(data, dict):
        return [text for key, value in data.items() for text in (*strings(key), *strings(value))]
    if isinstance(data, list):
        return [text for value in data for text in strings(value)]
    return []

def symbol_characters() -> str:
    """The characters the page may show that Selawik does not have, in the order of their code points: every one above
    ASCII in what the site ships (the modules, the catalogs, the bridge) and in the shell, less those all three Selawik
    faces hold."""
    from fontTools.ttLib import TTFont
    written = set()
    paths = [path for path, _ in shipped()] + [SHELL / name for name in SHELL_FILES]
    paths += sorted(SCENES.glob("*.py")) + sorted(SCENES.glob("*.json"))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        written.update("".join(strings(json.loads(text))) if path.suffix == ".json" else text)
    held = None
    for face in FACES:
        with TTFont(FONTS / f"{face}.ttf", lazy=True) as font:
            cmap = set(font.getBestCmap())
        held = cmap if held is None else held & cmap
    return "".join(sorted((character for character in written if ord(character) > 127 and ord(character) not in held), key=ord))

def write_symbols(fonts: Path) -> str:
    """fonts/symbols.ttf and fonts/symbols-bold.ttf: matplotlib's own DejaVu Sans and DejaVu Sans Bold cut to
    symbol_characters(), TrueType (no brotli for woff2), every name record kept (DejaVu's copyright and licence) and the
    file's dates left as DejaVu's, so that the same sources give the same bytes; a character DejaVu has not either is
    left out. The subscripts are then lowered (lower_subscripts). The characters asked for."""
    import matplotlib
    from fontTools import subset
    from fontTools.ttLib import TTFont
    characters = symbol_characters()
    options = subset.Options()
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.bidi_closure = False      # fontTools 4.6x adds each glyph's mirror; the page is left to right
    options.drop_tables += ["FFTM", "hdmx", "LTSH", "VDMX"]     # FontForge's dates; the device metrics a moved glyph breaks
    for target, source in SYMBOLS.items():
        font = TTFont(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / source, recalcTimestamp=False)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=[ord(character) for character in characters])
        subsetter.subset(font)
        lower_subscripts(font)
        font.save(fonts / target)
        font.close()
    return characters

def lower_subscripts(font) -> list[str]:
    """Each subscript glyph of `font` (SUBSCRIPTS) drawn again scaled by SUBSCRIPT_SCALE about the origin and moved
    SUBSCRIPT_DROP units down, its components decomposed first (DejaVu's subscripts are composites of its superiors),
    without hinting, its advance scaled and its left side bearing its new xMin. Plain arithmetic on integers: the same
    font gives the same bytes. The glyphs moved, by name."""
    from fontTools.misc.roundTools import otRound
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    glyphs = font.getGlyphSet()
    table, metrics = font["glyf"], font["hmtx"]
    cmap = font.getBestCmap()
    moved = sorted({cmap[code] for code in SUBSCRIPTS if code in cmap})
    drawn = {}
    for name in moved:
        recording = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(TransformPen(pen, (SUBSCRIPT_SCALE, 0, 0, SUBSCRIPT_SCALE, 0, -SUBSCRIPT_DROP)))
        drawn[name] = pen.glyph()
    for name, glyph in drawn.items():
        glyph.recalcBounds(table)
        table[name] = glyph
        metrics[name] = (otRound(metrics[name][0] * SUBSCRIPT_SCALE), glyph.xMin if glyph.numberOfContours else 0)
    return moved

# ------------------------------------------------------------------------------ theme.css
def kebab(name: str) -> str:
    """CodeTitle, BUTTON_RADIUS, button_radius: code-title, button-radius."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name).replace("_", "-").lower()

def type_scale() -> dict[str, tuple[str, str | None]]:
    """The font size (pt) and weight of each object name of the desktop's style sheet that sets a size."""
    from numerical_fundamentals.gui import style
    scale = {}
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", style.style_sheet(style.THEME)):
        named = re.fullmatch(r'Q\w+#(\w+)(?:\[kind="(\w+)"\])?', selector.strip())
        size = re.search(r"font-size:\s*([\d.]+)pt", body)
        if named and size:
            weight = re.search(r"font-weight:\s*(\d+)", body)
            key = kebab(named.group(1)) + (f"-{named.group(2)}" if named.group(2) else "")
            scale.setdefault(key, (size.group(1), weight.group(1) if weight else None))
    return scale

def theme_css() -> str:
    """The colours and the type scale of the desktop as CSS custom properties (the module docstring names them)."""
    from fundamentals_ui import theme
    from fundamentals_ui.code import CODE_COLORS
    from numerical_fundamentals import palette
    from numerical_fundamentals.gui import style
    lines = ["/* Written by web/build.py from fundamentals_ui/theme.py, fundamentals_ui/code.py, numerical_fundamentals/palette.py",
             "   and numerical_fundamentals/gui/style.py: never edit it. */", ":root {"]
    for module, prefix in ((theme, "theme"), (palette, "palette")):
        for name, value in sorted(vars(module).items()):
            if name.isupper() and isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
                lines.append(f"  --{prefix}-{kebab(name)}: {value};")
    for field in dataclasses.fields(style.THEME):
        value = getattr(style.THEME, field.name)
        lines.append(f"  --style-{kebab(field.name)}: {value}px;" if isinstance(value, int) else f"  --style-{kebab(field.name)}: {value};")
    for kind, value in CODE_COLORS.items():
        lines.append(f"  --code-{kind}: {value};")
    for name, (size, weight) in sorted(type_scale().items()):
        lines.append(f"  --size-{name}: {size}pt;")
        if weight:
            lines.append(f"  --weight-{name}: {weight};")
    lines.append("}")
    for kind in CODE_COLORS:
        if kind not in ("background", "line"):
            lines.append(f".tok-{kind} {{ color: var(--code-{kind}); }}")
    return "\n".join(lines) + "\n"

# ------------------------------------------------------------------------------ texts.json, code.json
def texts() -> dict:
    """BOOT_TEXTS in each language, from its own catalog (no fallback to English: a missing key stops the build)."""
    from numerical_fundamentals import i18n
    result = {}
    for language in i18n.LANGUAGES:
        catalog = i18n.catalog(language)
        for key in BOOT_TEXTS:
            if key not in catalog:
                raise SystemExit(f"texts.json: the key {key!r} is missing from numerical_fundamentals/i18n/locales/{language}/web.json")
        result[language] = {key: catalog[key] for key in BOOT_TEXTS}
    return result

def function_key(function) -> str:
    return f"{function.__module__.rpartition('.')[2]}.{function.__name__}"

def coloured(source: str, tokens) -> list[list[list[str]]]:
    """The runs [text, kind] of each line of the source (source.split("\\n")), from python_tokens' (line, column,
    length, kind); what no token covers is PLAIN, and neighbouring runs of one kind are joined."""
    lines = source.split("\n")
    marks = {}
    for line, column, length, kind in tokens:
        marks.setdefault(line, []).append((column, length, kind))
    result = []
    for number, text in enumerate(lines):
        runs, at = [], 0
        for column, length, kind in sorted(marks.get(number, ())):
            if column < at or column + length > len(text):
                raise SystemExit(f"code.json: a token out of its line {number}: {text!r}")
            runs += [[text[at:column], PLAIN], [text[column:column + length], kind]]
            at = column + length
        runs.append([text[at:], PLAIN])
        joined = []
        for piece, kind in runs:
            if not piece:
                continue
            if joined and joined[-1][1] == kind:
                joined[-1][0] += piece
            else:
                joined.append([piece, kind])
        result.append(joined)
    return result

def code() -> dict:
    """Every function of every reading of "View code", its source as the desktop's panel shows it, coloured."""
    from fundamentals_ui.code import python_tokens
    from numerical_fundamentals.gui import code_notes, lab_code
    for table in (lab_code.CHAPTER_READINGS, lab_code.APART_READINGS):
        for keys in table.values():
            missing = [key for key in keys if key not in lab_code.READINGS]
            if missing:
                raise SystemExit(f"code.json: the reading {missing[0]!r} is not in gui/lab_code.READINGS")
    functions, owners, readings = {}, {}, {}
    for key, reading in lab_code.READINGS.items():
        readings[key] = []
        for function in reading.functions:
            name = function_key(function)
            if owners.setdefault(name, function) is not function:
                raise SystemExit(f"code.json: two functions are called {name!r}")
            source = code_notes.readable_source(reading.code(function))
            functions.setdefault(name, {"source": source, "lines": coloured(source, python_tokens(source))})
            readings[key].append(name)
    return {"functions": dict(sorted(functions.items())), "readings": readings}

# ------------------------------------------------------------------------------ the cover, before Python starts
def bridge_module():
    """web/bridge.py as the module "bridge" (the one tests/test_web.py loads, when it is loaded already)."""
    import importlib.util
    found = sys.modules.get("bridge")
    if found is not None and Path(found.__file__).resolve() == BRIDGE:
        return found
    spec = importlib.util.spec_from_file_location("bridge", BRIDGE)
    module = importlib.util.module_from_spec(spec)
    sys.modules["bridge"] = module
    spec.loader.exec_module(module)
    return module

def answer(bridge, **request) -> tuple[dict, object, dict]:
    """A request to the bridge, its view and meta read; an error stops the build."""
    text, pixels, meta, _ = bridge.handle(json.dumps(request))
    view = json.loads(text)
    if view.get("error"):
        raise SystemExit(f"cover: the bridge answered {request['op']!r} with an error:\n{view['error']}")
    return view, pixels, json.loads(meta)

def card_picture(pixels, meta: dict) -> bytes:
    """A cover's picture from a laboratory's figure: its plots and COVER_MARGIN around them (what stands outside the
    plots, a title or a panel of text, is left out: cut in half it would read badly), the box made 2 : 1 about its centre,
    shorter by cutting, wider or taller by the figure's ground, scaled to COVER_PICTURE, WebP without metadata."""
    import io

    from PIL import Image
    figure = Image.fromarray(pixels, "RGBA").convert("RGB")
    ratio = meta["ratio"]
    plots = meta["plots"]
    left = round((min(x for x, _, _, _ in plots) - COVER_MARGIN) * ratio)
    top = round((min(y for _, y, _, _ in plots) - COVER_MARGIN) * ratio)
    right = round((max(x + w for x, _, w, _ in plots) + COVER_MARGIN) * ratio)
    bottom = round((max(y + h for _, y, _, h in plots) + COVER_MARGIN) * ratio)
    inside = (max(left, 0), max(top, 0), min(right, figure.width), min(bottom, figure.height))
    plot = figure.crop(inside)
    aim = COVER_PICTURE[0] / COVER_PICTURE[1]
    width, height = plot.size
    if width / height < aim:                                    # too tall: the middle rows, then the ground at the sides
        kept = min(height, round(width / COVER_TALLEST))
        plot = plot.crop((0, (height - kept) // 2, width, (height - kept) // 2 + kept))
        grown = Image.new("RGB", (round(kept * aim), kept), figure.getpixel((0, 0)))
        grown.paste(plot, ((grown.width - width) // 2, 0))
        plot = grown
    else:                                                       # too wide: the figure's ground above and below
        grown = Image.new("RGB", (width, round(width / aim)), figure.getpixel((0, 0)))
        grown.paste(plot, (0, (grown.height - height) // 2))
        plot = grown
    buffer = io.BytesIO()
    plot.resize(COVER_PICTURE, Image.Resampling.LANCZOS).save(buffer, "WEBP", quality=COVER_QUALITY, method=6)
    return buffer.getvalue()

def plain_figure(view) -> tuple:
    """A view's figure as drawn, drawn again by its canvas without its words, for a cover's picture at card size (where
    a legend, a hint or a tick number reads as noise): the figure's texts, the legends, the axes' texts (an arrow keeps
    its arrow, without words), titles, axis labels and tick numbers hidden. The lab does not draw again, so its plots
    stay where they were. (pixels, plots), plots as View.plots gives them."""
    import numpy as np
    from matplotlib.text import Annotation
    figure = view.figure
    for text in figure.texts:
        text.set_visible(False)
    for ax in figure.axes:
        if ax.get_legend() is not None:
            ax.get_legend().set_visible(False)
        for text in ax.texts:
            if isinstance(text, Annotation) and text.arrow_patch is not None:
                text.set_text("")
            else:
                text.set_visible(False)
        for place in ("center", "left", "right"):
            ax.set_title("", loc=place)
        ax.xaxis.label.set_visible(False)
        ax.yaxis.label.set_visible(False)
        ax.tick_params(labelbottom=False, labelleft=False, labeltop=False, labelright=False)
    view.canvas.draw()
    width, height, _ = view.drawn
    return np.asarray(view.canvas.buffer_rgba()), view.plots(width, height)

def cover(dist: Path) -> dict:
    """cover.json's views, one per language, and the pictures they name, written into `dist`. The bridge is the one the
    page runs, here in CPython; the language of the package is given back as it was."""
    from numerical_fundamentals import i18n
    bridge = bridge_module()
    before = i18n.current_language()
    views = {}
    try:
        for language in sorted(i18n.LANGUAGES):
            page = bridge.Bridge()
            views[language], _, _ = answer(page, op="boot", saved={"language": language}, language=language, motion=True)
            for card in views[language]["cover"]["cards"]:
                _, pixels, meta = answer(page, op="open", chapter=card["chapter"], size=COVER_SIZE, force=True)
                pixels, meta["plots"] = plain_figure(page.page)
                target = dist / card["picture"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(card_picture(pixels, meta))
    finally:
        i18n.set_language(before)
    return views

# ------------------------------------------------------------------------------ the scenes
def scene_package():
    """web/scenes/, imported as the package `scenes` (web/ is not a package: its folder is put on the path)."""
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    import scenes
    return scenes

def write_scenes(folder: Path) -> list[Path]:
    """Every scene a module of web/scenes/ registers, in every language, as model.to_json writes it:
    folder/<language>/<key>.json. The files written, in order."""
    from numerical_fundamentals import i18n
    package = scene_package()
    written = []
    for language in sorted(i18n.LANGUAGES):
        (folder / language).mkdir(parents=True, exist_ok=True)
        for key in package.keys():
            path = folder / language / f"{key}.json"
            path.write_bytes(package.model.to_json(package.build(key, language)).encode("utf-8"))
            written.append(path)
    return written

# ------------------------------------------------------------------------------ the site
def write_json(path: Path, data) -> None:
    path.write_bytes(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

def emptied(dist: Path) -> None:
    """`dist` made empty: only an empty directory or one this build wrote (its .nojekyll, written first, so that a
    build stopped half way is recognised too) is ever removed."""
    if dist.exists():
        if any(dist.iterdir()) and not (dist / ".nojekyll").is_file():
            raise SystemExit(f"{dist} is not a site written by web/build.py: it is left as it is")
        shutil.rmtree(dist)
    (dist / "icons").mkdir(parents=True)
    (dist / "fonts").mkdir()
    (dist / ".nojekyll").write_bytes(b"")                   # GitHub Pages serves every file as it is

def build(dist: Path = DIST) -> Path:
    """The whole site in `dist` (emptied first); its path."""
    import matplotlib
    from numerical_fundamentals import __version__
    dist = Path(dist)
    emptied(dist)
    write_zip(dist / "app.zip")
    write_json(dist / "texts.json", texts())
    write_json(dist / "code.json", code())
    write_json(dist / "cover.json", cover(dist))

    write_scenes(dist / "scenes")
    (dist / "theme.css").write_bytes(theme_css().encode("utf-8"))
    for face in FACES:
        shutil.copyfile(FONTS / f"{face}.woff2", dist / "fonts" / f"{face}.woff2")
    (dist / "fonts" / "OFL.txt").write_bytes(text_bytes(FONTS / "OFL.txt"))
    write_symbols(dist / "fonts")
    shutil.copyfile(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "LICENSE_DEJAVU", dist / "fonts" / "LICENSE_DEJAVU.txt")
    for icon in sorted([*(ASSETS / "icons").glob("*.svg"), *WEB_ICONS.glob("*.svg")]):
        if (dist / "icons" / icon.name).exists():
            raise SystemExit(f"icons: {icon.name} is both the desktop's and the web's: rename the web's")
        (dist / "icons" / icon.name).write_bytes(text_bytes(icon))
    (dist / "icons" / "app.svg").write_bytes(text_bytes(ASSETS / "app_icon.svg"))
    shell = {name: (SHELL / name).read_text(encoding="utf-8") for name in SHELL_FILES}
    digest = hashlib.sha256()
    for path in sorted(path for path in dist.rglob("*") if path.is_file()):
        digest.update(path.relative_to(dist).as_posix().encode("utf-8") + b"\0" + path.read_bytes())
    for name, text in shell.items():
        digest.update(name.encode("utf-8") + b"\0" + text.encode("utf-8"))
    stamp = digest.hexdigest()[:12]
    for name, text in shell.items():
        text = (text.replace("{{BUILD}}", stamp).replace("{{PYODIDE}}", PYODIDE_URL).replace("{{VERSION}}", __version__)
                .replace("{{CSP}}", CSP).replace("{{SCENES}}", " ".join(scene_package().keys())))
        (dist / name).write_bytes(text.encode("utf-8"))
    write_json(dist / "version.json", {"version": __version__, "build": stamp, "pyodide": PYODIDE_VERSION})
    return dist

if __name__ == "__main__":
    site = build(Path(sys.argv[1]).resolve()) if len(sys.argv) > 1 else build()     # another folder: `build.py <folder>`
    files = [path for path in site.rglob("*") if path.is_file()]
    size = sum(path.stat().st_size for path in files)
    shown = site.relative_to(ROOT).as_posix() if site.is_relative_to(ROOT) else site.name
    print(f"{shown}: {len(files)} files, {size / 1024:.0f} KiB, app.zip "
          f"{(site / 'app.zip').stat().st_size / 1024:.0f} KiB (Pyodide {PYODIDE_VERSION} from jsDelivr)")
