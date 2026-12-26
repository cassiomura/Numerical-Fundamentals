# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: test_web_build.py
# ==============================================================================
"""
The build of the web version (web/build.py), run in CPython into a temporary directory (web/dist is never touched):
it writes the site's files; every address of the site is relative (GitHub Pages serves it from a sub-path); app.zip
holds the package without what needs Qt and without validation/, and its modules, the bridge among them, import in a
process where PySide6 cannot be imported; the page carries a strict Content-Security-Policy and no built file has an
inline script, an inline style or a style attribute; the one third party (Pyodide on jsDelivr) is pinned to an exact
version; code.json covers every function of every reading of "View code", its lines joining back to the source the
desktop's panel shows; theme.css defines every variable the shell uses; texts.json says the loading screen in both
languages; nothing private or personal is in the site; and two builds give the same bytes. Then the shell's sources
(web/shell/), read as text: every text the scripts read is one the bridge sends; no style attribute, inline script or
style, eval or string timer; markup set only at pinned places and only from fields web/README.md marks HTML; no colour
typed in a style sheet but in a custom property's definition; window.NF exposes the whole interface the screens use;
every icon the scripts ask for exists; both style sheets hover only under @media (hover: hover); app.js keeps the
address (a chapter's hash, the history). No window is created: the build imports Qt modules only for the tokens and the
theme.
"""
import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from numerical_fundamentals.gui import code_notes, lab_code
from tests.numerical.test_repository import PRIVATE

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
STAMPED = ("index.html", "app.js", "drawings.js", "cover.js", "lab.js", "code.js", "scene.js", "worker.js", "style.css", "lab.css",
           "scene.css")
SVG = "http://www.w3.org/2000/svg"
KINDS = {"default", "keyword", "control", "function", "class", "variable", "number", "string", "comment"}

def load(name: str):
    """A module of web/ (it is not a package), imported once (the same module tests/test_web.py loads); web/ goes on
    sys.path first, since the bridge imports bench.py beside it, as the worker's path has it."""
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, WEB / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    return load("build").build(tmp_path_factory.mktemp("web") / "dist")

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")

def imported_modules(source: str) -> list[str]:
    tree = ast.parse(source)
    found = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
    return found + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]

# ------------------------------------------------------------------------------ the files
def test_the_build_writes_the_site(site: Path) -> None:
    build = load("build")
    for name in (*STAMPED, "theme.css", "texts.json", "code.json", "cover.json", "version.json", "app.zip", ".nojekyll",
                 "icons/app.svg", "icons/mark.svg",
                 "fonts/OFL.txt", "fonts/symbols.ttf", "fonts/symbols-bold.ttf", "fonts/LICENSE_DEJAVU.txt",
                 *(f"fonts/{face}.woff2" for face in build.FACES)):
        assert (site / name).is_file(), name
    for folder in (ROOT / "numerical_fundamentals" / "gui" / "assets" / "icons", WEB / "icons"):   # the window's and the web's own
        icons = sorted(path.name for path in folder.glob("*.svg"))
        assert icons and all((site / "icons" / name).is_file() for name in icons), folder.name
    assert not list((site / "fonts").glob("selawk*.ttf"))            # the .ttf of web/fonts are read, never shipped
    version = json.loads(read(site / "version.json"))
    from numerical_fundamentals import __version__
    assert version == {"version": __version__, "build": version["build"], "pyodide": build.PYODIDE_VERSION}
    assert re.fullmatch(r"[0-9a-f]{12}", version["build"])
    for name in STAMPED:
        assert "{{" not in read(site / name), name                                   # every place stamped
    assert f'data-build="{version["build"]}"' in read(site / "index.html")
    assert f'const PYODIDE = "{build.PYODIDE_URL}";' in read(site / "worker.js")
    keys = build.scene_package().keys()                                # the scenes written, and their keys stamped
    assert keys and f'"{" ".join(keys)}".split(' in read(site / "scene.js")
    assert sorted(path.relative_to(site).as_posix() for path in (site / "scenes").rglob("*.json")) == sorted(
        f"scenes/{language}/{key}.json" for language in ("en", "pt_BR") for key in keys)

def test_the_cover_is_the_bridges_boot_view(site: Path) -> None:
    """cover.json lets the page show the cover before Python has started: it is the bridge's own boot view in each
    language. The cover's drawings are computed in the page (drawings.js), so the site holds no picture of them."""
    bridge = load("build").bridge_module()
    covers = json.loads(read(site / "cover.json"))
    assert set(covers) == {"en", "pt_BR"}
    from numerical_fundamentals import i18n
    kept = i18n.current_language()
    for language, view in covers.items():
        request = {"op": "boot", "saved": {"language": language}, "language": language, "motion": True}
        booted = bridge.Bridge().handle(json.dumps(request))[0]
        i18n.set_language(kept)
        assert view == json.loads(booted), language
        assert view["surface"] == "cover" and view["language"] == language and len(view["cover"]["cards"]) == 6
    assert covers["en"]["cover"]["cards"][0]["title"] != covers["pt_BR"]["cover"]["cards"][0]["title"]
    assert not list(site.rglob("*.webp"))

def test_every_address_of_the_site_is_relative(site: Path) -> None:
    """The site is served from a sub-path (GitHub Pages): no address of it starts at the root of the host."""
    rooted = re.compile(r"""(?:src|href)=["']/(?!/)|url\(["']?/(?!/)|(?:fetch|Worker|importScripts)\(\s*["']/(?!/)""")
    for name in (*STAMPED, "theme.css"):
        assert rooted.findall(read(site / name)) == [], name
    own = re.compile(r"""(?:src|href)=["']([^"']+)["']|url\(["']?([^"')]+)""")
    for name in ("index.html", "style.css", "lab.css", "scene.css"):
        for found in own.finditer(read(site / name)):
            address = found.group(1) or found.group(2)
            if not address.startswith("https://"):
                assert (site / address.split("?")[0]).is_file(), (name, address)    # each address names a built file

# ------------------------------------------------------------------------------ app.zip
QT_FREE_GUI = ("__init__", "chapter_pages", "code_notes", "lab_code", "localize", "prose")

def test_the_archive_holds_the_package_without_qt_and_without_validation(site: Path) -> None:
    with zipfile.ZipFile(site / "app.zip") as archive:
        names = archive.namelist()
        assert names == sorted(names) and len(names) == len(set(names))
        assert "fundamentals_ui/__init__.py" in names and "fundamentals_ui/theme.py" in names
        assert "numerical_fundamentals/__init__.py" in names and "numerical_fundamentals/explorers/lab.py" in names
        assert "numerical_fundamentals/i18n/locales/pt_BR/explorer_roots.json" in names
        pages = [path.stem for path in (ROOT / "numerical_fundamentals" / "gui").glob("pages_*.py")]
        for module in (*QT_FREE_GUI, *pages):
            assert f"numerical_fundamentals/gui/{module}.py" in names, module             # the bridge imports them
        assert not [name for name in names if "/validation/" in name or name.endswith("__main__.py")]
        assert "bridge.py" in names and "bench.py" in names                  # the bridge and the bench's data beside it
        for name in names:
            if name.endswith(".py"):
                modules = imported_modules(archive.read(name).decode("utf-8"))
                assert not [module for module in modules if module.split(".")[0] in ("PySide6", "shiboken6")], name
                assert not [module for module in modules if module.startswith("numerical_fundamentals.validation")], name
            else:
                assert name.endswith(".json") and "/i18n/locales/" in name, name

def run_without_qt(folder: Path, code: str) -> subprocess.CompletedProcess:
    """Python code run in another process where PySide6 and shiboken6 cannot be imported, with `folder` (app.zip's
    contents) first on sys.path, as the worker puts it."""
    prelude = ("import sys\n"
               "sys.modules['PySide6'] = None\n"
               "sys.modules['shiboken6'] = None\n"
               f"sys.path.insert(0, {str(folder)!r})\n")
    environment = dict(os.environ, MPLBACKEND="Agg", PYTHONUTF8="1")
    return subprocess.run([sys.executable, "-c", prelude + code], cwd=folder, env=environment, capture_output=True,
                          text=True, encoding="utf-8", timeout=300)

@pytest.fixture(scope="module")
def unpacked(site: Path, tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("app")
    with zipfile.ZipFile(site / "app.zip") as archive:
        archive.extractall(folder)
    return folder

def test_every_shipped_module_imports_without_qt(unpacked: Path) -> None:
    modules = sorted(".".join(path.relative_to(unpacked).with_suffix("").parts).removesuffix(".__init__")
                     for path in unpacked.rglob("*.py") if path.name != "bridge.py")  # bench.py imports on its own
    code = ("import importlib\n"
            f"for name in {modules!r}:\n"
            "    importlib.import_module(name)\n"
            "import numerical_fundamentals, fundamentals_ui\n"
            f"assert numerical_fundamentals.__file__.startswith({str(unpacked)!r}), numerical_fundamentals.__file__\n"
            f"assert fundamentals_ui.__file__.startswith({str(unpacked)!r}), fundamentals_ui.__file__\n"
            "print('imported', len(sys.modules))\n")
    result = run_without_qt(unpacked, code)
    assert result.returncode == 0, result.stderr
    assert "imported" in result.stdout

def test_the_bridge_imports_without_qt(unpacked: Path) -> None:
    result = run_without_qt(unpacked, "import bridge\n"
                                      f"assert bridge.__file__.startswith({str(unpacked)!r}), bridge.__file__\n"
                                      "assert callable(bridge.Bridge)\n")
    assert result.returncode == 0, result.stderr

def test_the_shipping_rule_leaves_out_exactly_what_needs_qt_or_is_validation() -> None:
    """The rule is computed, not a list: what is left out imports Qt, imports what does, or is validation/."""
    build = load("build")
    found = build.sources()
    out = build.left_out(found)
    for name, why in out.items():
        assert why.startswith("imports ") or name.startswith("numerical_fundamentals.validation"), (name, why)
    assert {"numerical_fundamentals.gui.style", "fundamentals_ui.code", "fundamentals_ui.controls"} <= set(out)
    assert not {"numerical_fundamentals.gui.lab_code", "fundamentals_ui.theme", "numerical_fundamentals.palette"} & set(out)

# ------------------------------------------------------------------------------ the page's security
def policy_of(html: str) -> dict[str, list[str]]:
    """The directives of a page's Content-Security-Policy <meta>, each with its sources."""
    found = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', html)
    assert found, "no Content-Security-Policy"
    return {parts[0]: parts[1:] for parts in (item.split() for item in found.group(1).split(";")) if parts}

def test_the_page_carries_a_strict_content_security_policy(site: Path) -> None:
    """GitHub Pages sets no header: the page carries its policy as a <meta>, first in its head: no plugin, no <base>,
    no form, no frame, no inline script or style, no eval (WebAssembly only), scripts from the site and Pyodide's folder
    at its exact version; and a referrer policy that sends nothing to the CDN."""
    build = load("build")
    html = read(site / "index.html")
    head = html[html.index("<head>"):html.index("</head>")]
    assert head.index("Content-Security-Policy") < min(head.index("<link"), head.index("<title>"))
    assert '<meta name="referrer" content="no-referrer">' in head
    policy = policy_of(html)
    assert policy["default-src"] == ["'self'"] and policy["object-src"] == ["'none'"]
    assert policy["base-uri"] == ["'none'"] and policy["form-action"] == ["'none'"] and policy["frame-src"] == ["'none'"]
    assert policy["script-src"] == ["'self'", build.PYODIDE_URL, "'wasm-unsafe-eval'"]
    assert policy["style-src"] == ["'self'"] and policy["worker-src"] == ["'self'"] and policy["font-src"] == ["'self'"]
    assert policy["connect-src"] == ["'self'", build.PYODIDE_URL]
    every = " ".join(source for sources in policy.values() for source in sources)
    assert "'unsafe-eval'" not in every and "'unsafe-inline'" not in every and "*" not in every
    assert "frame-ancestors" not in policy                                             # ignored in a <meta>

def test_no_built_file_has_an_inline_script_or_style(site: Path) -> None:
    """The policy allows no inline script, style, handler or style attribute: the page styles through its style sheets
    and the CSSOM only, and never compiles a string as code."""
    html = read(site / "index.html")
    assert re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html) == []                     # no inline script
    assert not re.search(r"\son[a-z]+\s*=", html)                                       # no inline handler
    for path in [*site.glob("*.html"), *site.glob("*.js"), *site.glob("*.css"), *(site / "icons").glob("*.svg")]:
        text = read(path)
        assert "<style" not in text and not re.search(r"""\sstyle\s*=\s*["']""", text), path.name
        assert not re.search(r"setAttribute\(\s*[\"']style[\"']", text), path.name
        assert not re.search(r"\beval\(|new Function\(|set(?:Timeout|Interval)\(\s*[\"'`]|document\.write", text), path.name

def test_the_one_third_party_is_pinned_to_an_exact_version(site: Path) -> None:
    build = load("build")
    assert re.fullmatch(r"https://cdn\.jsdelivr\.net/pyodide/v\d+\.\d+\.\d+/full/", build.PYODIDE_URL)
    assert build.PYODIDE_VERSION in build.PYODIDE_URL
    outside = set()
    for path in [*site.glob("*.html"), *site.glob("*.js"), *site.glob("*.css"), *(site / "icons").glob("*.svg")]:
        outside |= set(re.findall(r"https?://[^\s\"'`)<>;]+", read(path)))
    assert outside <= {build.PYODIDE_URL, SVG}, outside

# ------------------------------------------------------------------------------ the data
def test_code_json_covers_every_reading_and_joins_back_to_the_desktops_source(site: Path) -> None:
    build = load("build")
    code = json.loads(read(site / "code.json"))
    assert set(code) == {"functions", "readings"}
    chosen = {key for table in (lab_code.CHAPTER_READINGS, lab_code.APART_READINGS) for keys in table.values() for key in keys}
    assert chosen <= set(lab_code.READINGS) == set(code["readings"])
    named = set()
    for key, reading in lab_code.READINGS.items():
        names = [build.function_key(function) for function in reading.functions]
        assert code["readings"][key] == names, key
        for function, name in zip(reading.functions, names, strict=True):
            entry = code["functions"][name]
            assert entry["source"] == code_notes.readable_source(reading.code(function)), name   # the panel's text
            lines = entry["source"].split("\n")
            assert len(entry["lines"]) == len(lines), name
            for runs, line in zip(entry["lines"], lines, strict=True):
                assert "".join(text for text, _ in runs) == line, name
                assert all(text and kind in KINDS for text, kind in runs), name
            named.add(name)
    assert named == set(code["functions"])
    newton = code["functions"]["roots.newton_phi"]["lines"][0]
    assert newton[:3] == [["def", "keyword"], [" ", "default"], ["newton_phi", "function"]], newton

def custom_properties(css: str) -> set[str]:
    return set(re.findall(r"(--[\w-]+)\s*:", css))

def test_theme_css_defines_every_variable_the_shell_uses(site: Path) -> None:
    """Every var(--name) of the shell is defined by theme.css, by one of the shell's own style sheets (style.css names
    the faces and the type the other sheet and the scripts may use) or set by one of its scripts (setProperty: a
    picture's width, an icon's address)."""
    css = read(site / "theme.css")
    defined = custom_properties(css)
    shared = set().union(*(custom_properties(read(path)) for path in site.glob("*.css")))
    shared |= {name for path in site.glob("*.js") for name in re.findall(r"""setProperty\(\s*["'`](--[\w-]+)""", read(path))}
    for name in ("--theme-surface", "--theme-accent", "--palette-blue", "--palette-card", "--style-window", "--style-surface",
                 "--style-text", "--style-muted", "--style-accent", "--style-radius", "--code-background", "--code-keyword",
                 "--size-page-title", "--size-code-source", "--weight-lab-title"):
        assert name in defined, name
    for path in [*site.glob("*.css"), *site.glob("*.js")]:
        text = read(path)
        used = set(re.findall(r"var\(\s*(--[\w-]+)", text))
        assert used <= defined | shared | custom_properties(text), (path.name, sorted(used - defined - shared - custom_properties(text)))
    kinds = {kind for entry in json.loads(read(site / "code.json"))["functions"].values() for runs in entry["lines"]
             for _, kind in runs}
    assert all(f".tok-{kind} {{ color: var(--code-{kind}); }}" in css for kind in kinds), kinds

def test_texts_json_says_the_loading_screen_in_both_languages(site: Path) -> None:
    build = load("build")
    texts = json.loads(read(site / "texts.json"))
    assert set(texts) == {"en", "pt_BR"}
    for language, table in texts.items():
        assert set(table) == set(build.BOOT_TEXTS) and all(table.values()), language
    assert texts["en"] != texts["pt_BR"]
    for table in texts.values():                                   # app.js fills in the stage: "Step {n} of {total}"
        assert "{n}" in table["web.loading_step"] and "{total}" in table["web.loading_step"]

def test_a_failed_start_says_what_to_do_and_folds_the_technical_text(site: Path) -> None:
    """The sentence and "Try again" are in sight, in the language on screen; the browser's own text is only in the closed
    "Details", as in the error dialog."""
    texts = json.loads(read(site / "texts.json"))
    assert texts["en"]["web.loading_failed"] == "The laboratory could not be loaded. Check your internet connection and try again."
    assert texts["pt_BR"]["web.loading_failed"].endswith("Confira a internet e tente de novo.")
    assert (texts["en"]["web.error_details"], texts["pt_BR"]["web.error_details"]) == ("Details", "Detalhes")
    page = shell_text("index.html")
    details = re.search(r'<details[^>]*id="loading-details"[^>]*>(.*?)</details>', page, re.S)
    assert details and 'id="loading-details-text"' in details.group(1) and not re.search(r"<details[^>]*\sopen", page)
    script = code_of(shell_text("app.js"))
    failed = re.search(r"function failed\(error\)\s*\{(.*?)\n  \}", script, re.S).group(1)
    assert "details: String(error" in failed and "textContent" not in failed
    language = re.search(r"function setLanguage\(code\)\s*\{(.*?)\n  \}", script, re.S).group(1)
    assert "sayTrouble()" in language                              # the words follow the language chosen meanwhile

def test_a_failed_start_no_longer_says_it_is_preparing() -> None:
    """Failed, the title ("Preparing the laboratory") and the progress go; a slow download, still going on, keeps them."""
    css = re.sub(r"/\*.*?\*/", "", shell_text("style.css"), flags=re.S)
    rule = re.search(r"\.loading\.failed :is\(([^)]*)\) \{ display: none; \}", css)
    assert rule and {part.strip() for part in rule.group(1).split(",")} == {".loading-title", ".loading-meter", ".loading-step", ".loading-stage"}
    script = code_of(shell_text("app.js"))
    stalled = re.search(r"function stalled\(on\)\s*\{(.*?)\n  \}", script, re.S).group(1)
    assert 'classList.add("failed")' in re.search(r"function failed\(error\)\s*\{(.*?)\n  \}", script, re.S).group(1)
    assert "classList" not in stalled

def test_the_first_view_waits_for_every_script() -> None:
    """The screens are defined by the scripts after app.js: a view shown before they have run would be drawn by nobody, in
    silence. So the first view (and Python) waits for DOMContentLoaded, which follows every deferred script."""
    tags = re.findall(r"<script [^>]*>", shell_text("index.html"))
    assert len(tags) == 6 and "app.js" in tags[0] and all(" defer" in tag and " async" not in tag for tag in tags)
    script = code_of(shell_text("app.js"))
    waited = re.search(r'const (\w+) = new Promise\(\((\w+)\) => document\.addEventListener\("DOMContentLoaded", \2\b', script)
    assert waited and re.search(rf'Promise\.all\(\[data\("texts\.json"\), data\("cover\.json"\), {waited.group(1)}\]\)', script)

def test_the_start_downloads_everything_at_once() -> None:
    """Python, its packages and app.zip are asked for together, and matplotlib without what the course never imports."""
    worker = code_of(shell_text("worker.js"))
    start = re.search(r"async function start\(build\)\s*\{(.*?)\n\}", worker, re.S).group(1)
    assert start.index("app.zip") < start.index("await loadPyodide") and 'packages: ["numpy", "matplotlib"]' in start
    assert "loadPackage" not in worker and 'UNUSED = ["fonttools", "pytz"]' in worker
    page = shell_text("index.html")
    for name in ("texts.json", "cover.json"):
        assert f'<link rel="preload" href="{name}?v={{{{BUILD}}}}" as="fetch" crossorigin>' in page
    never = re.compile(r"^\s*(?:from|import)\s+(?:fontTools|pytz)\b", re.M)
    shipped = [path for path, name in load("build").shipped() if name.endswith(".py")]
    assert shipped and not [path.name for path in shipped if never.search(read(path))]

def test_a_text_missing_from_the_catalogs_stops_the_build_naming_its_key(monkeypatch) -> None:
    build = load("build")
    monkeypatch.setattr(build, "BOOT_TEXTS", (*build.BOOT_TEXTS, "web.no_such_text"))
    with pytest.raises(SystemExit, match="web.no_such_text"):
        build.texts()

# ------------------------------------------------------------------------------ privacy, determinism
def test_the_published_site_holds_nothing_private(site: Path) -> None:
    """No path of the machine that built it, no e-mail address, no name of the owner's private material, in the shell,
    the data or any member of app.zip (the faces' licences, other authors' texts, are not read)."""
    texts = {path.relative_to(site).as_posix(): read(path) for path in site.rglob("*")
             if path.suffix in (".html", ".js", ".css", ".json", ".svg")}
    with zipfile.ZipFile(site / "app.zip") as archive:
        texts |= {f"app.zip:{name}": archive.read(name).decode("utf-8") for name in archive.namelist()}
    machine = [r"[A-Za-z]:[\\/]+Users", r"/Users(?=/)", r"/home(?=/)", r"\.claude", re.escape(str(ROOT)), re.escape(ROOT.as_posix()),
               *(re.escape(name) for name in PRIVATE)]
    private = re.compile("|".join(machine), re.IGNORECASE)
    email = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}")
    for name, text in texts.items():
        assert not private.search(text), (name, private.search(text).group(0))
        assert not email.search(text), (name, email.search(text).group(0))

def test_two_builds_give_the_same_bytes(site: Path, tmp_path) -> None:
    again = load("build").build(tmp_path / "dist")
    first = {path.relative_to(site).as_posix(): path.read_bytes() for path in site.rglob("*") if path.is_file()}
    second = {path.relative_to(again).as_posix(): path.read_bytes() for path in again.rglob("*") if path.is_file()}
    assert sorted(first) == sorted(second)
    assert [name for name in first if first[name] != second[name]] == []

def test_the_build_never_empties_a_folder_it_did_not_write(tmp_path) -> None:
    (tmp_path / "notes.txt").write_text("kept", encoding="utf-8")
    with pytest.raises(SystemExit):
        load("build").build(tmp_path)
    assert read(tmp_path / "notes.txt") == "kept"

# ------------------------------------------------------------------------------ the shell's sources
SHELL = WEB / "shell"
SCRIPTS = ("app.js", "drawings.js", "cover.js", "lab.js", "code.js", "scene.js")
# The fields web/README.md marks HTML ("The view": chapter.lead, lab.lead, the metrics' title, value and detail, the
# note's and the caption's text, the table's cells, the code panel's note, a part's html, the reference): the last
# name of whatever the scripts set as markup.
HTML_FIELDS = {"lead", "title", "value", "detail", "text", "note", "html", "reference", "cell"}
# The only places markup is set (file, the line without its indentation): NF.el's "html" key and the tooltip asked
# with {html: true} (app.js); lab.js's setter of the HTML fields and its reader of their words (a template, inert).
MARKUP = {("app.js", 'else if (key === "html") node.innerHTML = value;'),
          ("app.js", 'if (node.dataset.tipHtml === "true") tip.innerHTML = words;'),
          ("lab.js", "node.innerHTML = html;"),
          ("lab.js", "template.innerHTML = words(text);")}
INTERFACE = ("el", "icon", "tip", "ask", "settled", "size", "view", "texts", "geometry", "screens", "phone", "onLayout", "reducedMotion", "busy",
             "announce", "layers", "about")

def shell_text(name: str) -> str:
    path = WEB / "shell" / name
    return read(path) if path.is_file() else ""

def code_of(text: str) -> str:
    """A script without its comments (what it says about texts and markup is not what it does)."""
    return re.sub(r"(?m)(?<![:\\\"'])//.*$", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))

def test_every_text_the_scripts_read_is_one_the_bridge_sends() -> None:
    """view.texts holds bridge.SHELL_TEXTS; before Python runs, app.js reads texts.json's build.BOOT_TEXTS."""
    bridge = load("bridge")
    build = load("build")
    read_names, boot = set(), set()
    for name in SCRIPTS:
        text = code_of(shell_text(name))
        read_names |= set(re.findall(r"""(?<![\w"'/.-])texts\.(\w+)""", text))
        read_names |= set(re.findall(r"""texts\[\s*["'](\w+)["']\s*\]""", text))
        boot |= set(re.findall(r"""bootText\(\s*["']([\w.]+)["']""", text))
    assert read_names, "the scripts read no text"
    assert read_names <= set(bridge.SHELL_TEXTS), sorted(read_names - set(bridge.SHELL_TEXTS))
    assert boot and boot <= set(build.BOOT_TEXTS), sorted(boot - set(build.BOOT_TEXTS))

def test_the_shell_has_no_style_attribute_inline_code_or_string_code() -> None:
    html = shell_text("index.html")
    assert re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html) == [] and "<style" not in html
    assert not re.search(r"\son[a-z]+\s*=", html)
    for name in (*SCRIPTS, "worker.js", "style.css", "lab.css", "scene.css", "index.html"):
        text = shell_text(name)
        assert not re.search(r"""\sstyle\s*=\s*["']""", text), name
        assert not re.search(r"""setAttribute\(\s*["']style["']|\bcssText\b""", text), name
        assert not re.search(r"""\beval\(|new Function\(|set(?:Timeout|Interval)\(\s*["'`]|document\.write""", text), name
    for name in SCRIPTS:
        assert not re.search(r"""[{,]\s*style\s*:\s*["'`]""", shell_text(name)), name      # NF.el refuses a style attribute

def test_markup_is_set_only_at_pinned_places_from_fields_marked_html() -> None:
    found = set()
    for name in SCRIPTS:
        for line in shell_text(name).splitlines():
            if re.search(r"\.(?:innerHTML|outerHTML)\s*=|insertAdjacentHTML|createContextualFragment", line):
                found.add((name, line.split("//")[0].strip()))
    assert found <= MARKUP, sorted(found - MARKUP)
    for name in SCRIPTS:
        text = code_of(shell_text(name))
        functions = set(re.findall(r"function\s+(\w+)", text))
        sources = [match.group(2) for match in re.finditer(r"(?<!function )\b(setHTML|html)\(\s*[\w.]+\s*,\s*([\w.\[\]]+)\s*\)", text)]
        sources += re.findall(r"\btip\(\s*[\w.]+\s*,\s*([\w.\[\]]+)\s*,\s*true\s*\)", text)
        sources += [value for value in re.findall(r"\bhtml:\s*([\w.\[\]]+)", text) if value not in functions | {"true", "false"}]
        for source in sources:
            assert re.split(r"[.\[\]]", source.rstrip("]"))[-1] in HTML_FIELDS, (name, source)

def test_no_colour_is_typed_in_a_style_sheet_but_in_a_custom_property() -> None:
    """The colours are theme.css's; a tone the desktop hard-codes is named once as a custom property."""
    for name in ("style.css", "lab.css", "scene.css"):
        text = re.sub(r"/\*.*?\*/", "", shell_text(name), flags=re.S)
        for body in re.findall(r"\{([^{}]*)\}", text):
            for declaration in body.split(";"):
                declaration = declaration.strip()
                if declaration and not declaration.startswith("--"):
                    assert not re.search(r"#[0-9A-Fa-f]{3,8}\b|\brgba?\(|\bhsla?\(", declaration), (name, declaration)

def test_the_readme_lists_the_texts_the_bridge_sends() -> None:
    """web/README.md's "The view" names every key of view.texts (bridge.SHELL_TEXTS), and nothing else."""
    readme = read(WEB / "README.md")
    block = re.search(r"^texts\s+\{(.*?)\}", readme, re.S | re.M)
    assert block, "the README's view has no texts"
    listed = {name.strip() for name in block.group(1).replace("\n", " ").split(",") if name.strip()}
    assert listed == set(load("bridge").SHELL_TEXTS), sorted(listed ^ set(load("bridge").SHELL_TEXTS))

def test_window_nf_exposes_the_whole_interface() -> None:
    text = shell_text("app.js")
    block = re.search(r"window\.NF\s*=\s*\{(.*?)\};", text, re.S)
    assert block, "app.js defines no window.NF"
    keys = set(re.findall(r"(?:^|[,{\s])(\w+)\s*(?=[:,}]|$)", block.group(1), re.M))
    assert set(INTERFACE) <= keys, sorted(set(INTERFACE) - keys)
    for name in SCRIPTS:
        script = shell_text(name)
        if "NF" in script and len(script.splitlines()) > 1:
            assert '"use strict";' in script and "(() => {" in script, name                # one strict IIFE per file

def test_every_icon_the_scripts_ask_for_exists() -> None:
    icons = {path.stem for folder in (ROOT / "numerical_fundamentals" / "gui" / "assets" / "icons", WEB / "icons")
             for path in folder.glob("*.svg")} | {"app"}
    asked = set()
    for name in SCRIPTS:
        text = shell_text(name)
        asked |= set(re.findall(r"""\bicon\(\s*["'](\w+)["']""", text))
        asked |= set(re.findall(r"icons/(\w+)\.svg", text))
    assert asked <= icons, sorted(asked - icons)
    own = {path.stem for path in (WEB / "icons").glob("*.svg")}
    assert own <= asked, sorted(own - asked)                          # the web ships no icon of its own that nothing shows
    assert 'href="icons/app.svg?v={{BUILD}}"' in (SHELL / "index.html").read_text(encoding="utf-8")   # the favicon

def css_rules(text: str) -> list[tuple[str, tuple[str, ...]]]:
    """Each rule of a style sheet: its prelude (a selector, or an at-rule's head) and the preludes of the blocks around
    it, outermost first."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    rules, stack, start = [], [], 0
    for at, character in enumerate(text):
        if character == "{":
            prelude = " ".join(text[start:at].split())
            rules.append((prelude, tuple(stack)))
            stack.append(prelude)
            start = at + 1
        elif character == "}":
            if stack:
                stack.pop()
            start = at + 1
        elif character == ";":
            start = at + 1
    return rules

def hover_outside_hover_media(name: str) -> list[str]:
    """The rules of a shell style sheet that hover outside @media (hover: hover): on a touch screen a hover sticks after
    a tap and shows a state that is not there."""
    hover = re.compile(r"@media[^{]*\(\s*hover\s*:\s*hover\s*\)")
    return [prelude for prelude, around in css_rules(shell_text(name))
            if ":hover" in prelude and not any(hover.search(outer) for outer in around)]

def test_style_css_hovers_only_where_a_pointer_hovers() -> None:
    assert css_rules(".a { x: 1; } @media (hover: hover) { .b:hover { y: 2; } }") == [
        (".a", ()), ("@media (hover: hover)", ()), (".b:hover", ("@media (hover: hover)",))]
    assert hover_outside_hover_media("style.css") == []

def test_lab_css_hovers_only_where_a_pointer_hovers() -> None:
    assert hover_outside_hover_media("lab.css") == []

def test_scene_css_hovers_only_where_a_pointer_hovers() -> None:
    assert hover_outside_hover_media("scene.css") == []

def test_about_is_at_the_right_of_the_language_on_a_desktop_and_not_in_a_phones_chapter() -> None:
    script = code_of(shell_text("app.js"))
    assert re.search(r"languageGroup\(model\.language\),\s*aboutButton\(model\.about\)\);", script)     # the last of the row
    phone = re.search(r"function phoneChapterBar\(.*?\n  \}", script, re.S)
    assert phone and "about" not in phone.group(0).lower()
    assert script.count("NF.about.open(") == 1 and "NF.about = {" in shell_text("cover.js")

def test_the_address_follows_the_place() -> None:
    """Back, a reload and a link reach a chapter (web/README.md, "The address"): the cover has no hash, a chapter is
    #/<n>; app.js writes the history, answers popstate and a hash typed by hand, and names the page after its place."""
    text = code_of(shell_text("app.js"))
    for needed in ("history.pushState(", "history.replaceState(", '"popstate"', '"hashchange"', '"#/"', "document.title ="):
        assert needed in text, needed
    handlers = {event: re.search(rf'addEventListener\(\s*"{event}",\s*(\w+)\)', text) for event in ("popstate", "hashchange")}
    assert all(handlers.values()) and len({found.group(1) for found in handlers.values()}) == 1      # one handler for both

def test_one_back_closes_one_layer() -> None:
    """Back over a layer closes it and writes the place again: the hashchange of that same step then finds the address
    it knows and must be dropped, or it would close the layer under it too. Only a popstate can be the Back of a
    layer's own entry (guardBack), which has the same address and so fires no hashchange."""
    text = code_of(shell_text("app.js"))
    body = re.search(r"function navigated\((\w+)\)\s*\{(.*?)\n  \}", text, re.S)
    assert body, "navigated(event)"
    event, code = body.groups()
    first = code.strip().splitlines()[0]
    assert "location.href === known" in first and f'{event}.type === "hashchange"' in first and "return" in first

# ------------------------------------------------------------------------------ the chapter's bench
BENCH_PARTS = ("lab-bench", "bench-row", "bench-name", "bench-icon", "bench-tabs", "bench-tab", "bench-panel", "bench-stage",
               "bench-strip", "bench-dock", "bench-grabber", "bench-foot", "bench-experiment")
DESK_PARTS = ("desk", "desk-aside", "question-card", "question-note", "about-button", "about-pop", "desk-controls",
              "aside-control", "control-head", "desk-commands", "desk-foot", "desk-main", "desk-figure", "desk-strip")
READING_PARTS = ("strip-items", "strip-item", "scene-pill", "rule-line", "bench-block", "digits", "weights", "ruler")
BENCH_TEXTS = {"tab_figure": "web.tab.figure", "tab_experiment": "web.tab.experiment", "controls": "web.controls",
               "about": "web.bench.about"}

def test_the_workbench_texts_are_sent_and_said_in_both_languages() -> None:
    """The workbench's own words (web/README.md, "The chapter's bench") travel in view.texts, written in both
    catalogs, each language its own words."""
    from numerical_fundamentals import i18n
    bridge = load("bridge")
    assert BENCH_TEXTS.items() <= bridge.SHELL_TEXTS.items()
    said = {}
    try:
        for language in i18n.LANGUAGES:
            i18n.set_language(language)
            said[language] = {name: i18n.get_text(key) for name, key in bridge.SHELL_TEXTS.items()}
    finally:
        i18n.set_language("en")
    for language, texts in said.items():
        assert all(text and not text.startswith("web.") for text in texts.values()), language
    assert said["pt_BR"]["about"] == "Sobre o experimento" and said["en"]["about"] == "About this experiment"
    assert all(said["en"][name] != said["pt_BR"][name] for name in BENCH_TEXTS)
    read = code_of(shell_text("lab.js"))
    assert all(f"texts.{name}" in read for name in BENCH_TEXTS), "lab.js reads every workbench text"

def test_the_workbench_is_built_and_styled() -> None:
    """lab.js builds the bench's parts and lab.css styles each of them: icon buttons of 44 x 44 px, fading edges on the
    three scrollers, the dock's most height from lab.js (--dock-most), and the stage and the dock scrolling inside
    themselves without chaining to the page."""
    script, sheet = shell_text("lab.js"), re.sub(r"/\*.*?\*/", "", shell_text("lab.css"), flags=re.S)
    for part in BENCH_PARTS + DESK_PARTS + READING_PARTS:
        assert f'"{part}' in script or f" {part}" in script, part
        assert re.search(rf"\.{part}\b", sheet), part
    rules = {prelude: body for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet)}
    icon = next(body for prelude, body in rules.items() if prelude.strip() == ".bench-icon")
    assert "width: 44px" in icon and "height: 44px" in icon
    for scroller in (".bench-stage.more", ".bench-dock.more", ".strip-items.more"):
        assert any(scroller in prelude and "mask-image" in body for prelude, body in rules.items()), scroller
    for scroller in (".bench-stage", ".bench-dock"):
        body = next(body for prelude, body in rules.items() if prelude.strip() == scroller)
        assert "overflow-y: auto" in body and "overscroll-behavior: contain" in body, scroller
    assert "var(--dock-most" in sheet and 'setProperty("--dock-most"' in script
    for name in ("BENCH_FROM", "DOCK_SHARE", "STAGE_GOOD", "DOCK_FLOOR"):
        assert re.search(rf"\b{name} = [\d.]+", script), name

def test_the_foot_holds_the_chapters_next_step_over_restore() -> None:
    """The one filled button of a chapter stands at the aside's foot, over the row of Restore and View code; a layer apart
    keeps its own among its commands. What the keyboard reaches is scrolled clear of the foot, which stays in sight."""
    script, sheet = shell_text("lab.js"), re.sub(r"/\*.*?\*/", "", shell_text("lab.css"), flags=re.S)
    assert re.search(r'const low = \(a\) => s\.name === "chapter" && a\.style === "primary";', script)
    foot = re.search(r'n\.foot = el\("div", \{ class: "desk-foot" \}(.*?)\);\n    const aside', script, re.S).group(1)
    assert foot.index("filter(low)") < foot.index('"desk-foot-row"') < foot.index("n.restore") < foot.index("...links")
    assert "position: sticky" in re.search(r"\.desk-foot \{([^}]*)\}", sheet).group(1)
    assert "scroll-padding-bottom" in re.search(r"\.desk-aside \{([^}]*)\}", sheet).group(1)

def test_a_phones_foot_never_holds_restore_alone_in_chapter_1() -> None:
    """The foot takes its height from the figure: in chapter 1's lessons with no next step (the control `method` is not on
    show) Restore is the first of the chips, and the foot, empty, is hidden. Only chapter 1 names such a control."""
    script, sheet = code_of(shell_text("lab.js")), shell_text("lab.css")
    places = re.search(r"const PLACES = \{(.*?)\n  \};", script, re.S).group(1)
    assert re.findall(r'"([\w.]+)": \{[^}]*\bstep: "(\w+)"', places) == [("linear.overview", "method")]
    body = re.search(r"function placeRestore\(.*?\n  \}\n", script, re.S).group(0)
    assert 'n.mode === "desktop"' in body and "c.key === step && c.visible) ? n.foot : n.chips" in body and "home.prepend(n.restore)" in body
    update = re.search(r"function updateLab\(.*?\n  \}\n", script, re.S).group(0)
    assert update.index("placeRestore(s, lab)") < update.index("n.chips.hidden = !shown(n.chips)") < update.index("n.foot.hidden = !shown(n.foot)")
    assert ".bench-chips .bench-restore" in sheet
    from numerical_fundamentals.explorers.linear_systems import STAGES, SystemsLab
    lab = SystemsLab()
    method = next(control for control in lab.controls if control.key == "method")
    for stage in STAGES:                                           # the control on show says where the next step is
        settings = lab.settings() | {"stage": stage}
        assert lab.shown(method, settings) == lab.offered("next", settings) == (stage == "methods")

def test_lessons_are_steps_and_options_an_equal_grid() -> None:
    """A `buttons` control flagged `series` (web/README.md, "Lessons and options") is drawn as numbered steps, a radio
    group whose steps say their place ("1 of 3"), never locked; any other is a grid of equal columns that lab.js
    settles (--columns), up to ONE_ROW options on one row and no option alone on a last row."""
    script, sheet = shell_text("lab.js"), re.sub(r"/\*.*?\*/", "", shell_text("lab.css"), flags=re.S)
    assert "c.series ? steps(" in script
    steps = re.search(r"function steps\(.*?\n  \}\n", script, re.S).group(0)
    for needed in ('role: "radiogroup"', 'role: "radio"', '"aria-posinset"', '"aria-setsize"', '"step-mark", "aria-hidden": "true"'):
        assert needed in steps, needed
    assert "disabled" not in steps and "locked" not in steps
    assert re.search(r"\bONE_ROW = 3\b", script) and 'setProperty("--columns"' in script
    assert re.search(r"count % c === 1\) continue", script)                  # never one option alone on a last row
    rules = {" ".join(prelude.split()): body for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet)}
    grid = next(body for prelude, body in rules.items() if prelude.startswith(".segmented.options,"))
    assert "display: grid" in grid and "repeat(var(--columns" in grid and "minmax(0, 1fr)" in grid
    for part in (".steps", ".step", ".step-mark", ".step.checked .step-mark"):
        assert part in rules, part

def motion_outside_reduced_motion_query(name: str) -> list[str]:
    """The rules of a shell style sheet that animate or transition outside @media (prefers-reduced-motion:
    no-preference) (a rule that only turns motion off is fine)."""
    text = re.sub(r"/\*.*?\*/", "", shell_text(name), flags=re.S)
    allowed = re.compile(r"@media[^{]*\(\s*prefers-reduced-motion\s*:\s*no-preference\s*\)")
    found, stack, start = [], [], 0
    for at, character in enumerate(text):
        if character == "{":
            stack.append(" ".join(text[start:at].split()))
            start = at + 1
        elif character == "}":
            body = text[start:at]
            moving = re.search(r"(?:^|;)\s*(?:animation|transition)\s*:(?!\s*none\b)", body)
            if stack and moving and not any(allowed.search(outer) for outer in stack[:-1]):
                found.append(stack[-1])
            if stack:
                stack.pop()
            start = at + 1
    return found

def test_the_style_sheets_move_only_where_the_reader_allows_it() -> None:
    assert motion_outside_reduced_motion_query("style.css") == []
    assert motion_outside_reduced_motion_query("lab.css") == []
    assert motion_outside_reduced_motion_query("scene.css") == []
