# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: preview.py
# ==============================================================================
"""
The web version on this computer, in one command: what a desktop shortcut runs to test a branch before it is published.

    python web/preview.py                      asks which branch to show (the most recent first; Enter keeps the one
                                               checked out), updates it, builds web/dist/, serves it, opens it
    python web/preview.py --branch NAME        switches to the branch NAME (fetched from origin), without asking
    python web/preview.py --no-update          builds and serves the working tree as it stands

The console opens with the course's mark and name in pixel art, then says each step in the system's language
(Portuguese or English, `LANGUAGE`; the words are in the catalogs' preview.json):
1. The branch (git): `git fetch --prune origin` (a branch deleted on GitHub, as after its merge, is forgotten here
   too); the branches on origin that have this file, the most recently committed
   first (at most CHOICES; `main` is marked as the published site), offered by number when the console can answer
   (Enter keeps the branch checked out); a branch without it is never checked out, so the shortcut always finds its
   command; `git checkout` of the one chosen or named; then `git pull --ff-only` when the branch follows one on
   origin. When the branch here still has no launcher after that (behind origin, with commits of its own the pull
   cannot pass), the branch it came from is checked out again and that is said. A working tree with changes of its
   own is never touched: the update is skipped and said, and the site is built from the tree as it stands. Without git, or outside a clone, nothing is updated.
2. The build: `web/build.py`, run by this same Python (the one that has the project installed); its own lines are
   shown only when it fails.
3. The server: web/dist/ on 127.0.0.1 only, at PORT, or at a free port when another program holds it (an old server
   left open would otherwise answer with an old build). Every answer says `Cache-Control: no-store`, so a reload
   always shows the build just made, and every file has its own type whatever the system's tables say (TYPES).
4. The browser opens at the address. The server stops by itself once the last tab of the site is closed: the page it
   serves (and only this server's: the site's own files are not changed) carries one more script, SCRIPT, which keeps
   a line open to ALIVE; when no page has held one for GRACE seconds, the server stops and the console closes. A reload
   reconnects well within GRACE. Ctrl+C stops it too.
A failure leaves the console open until Enter, with its reason.

A shortcut on the Windows desktop: target `cmd.exe /c python web\\preview.py`, "Start in" the clone's folder (python.exe,
not pythonw.exe: the console is the server's window and shows its steps).
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import locale
import os
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
HOST = "127.0.0.1"
PORT = 8775
CHOICES = 6                             # branches offered, the most recent first
PUBLISHED = "main"                      # the branch GitHub Pages publishes
LAUNCHER = "web/preview.py"             # this file: a branch without it would take the shortcut's command away
TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".json": "application/json",
         ".css": "text/css", ".svg": "image/svg+xml", ".webp": "image/webp", ".woff2": "font/woff2",
         ".zip": "application/zip", ".html": "text/html"}
ALIVE = "/__preview__/alive"            # the line a page keeps open while it is shown
SCRIPT = "/__preview__/alive.js"        # the script that opens it, added to the page by this server only
TAG = f'<script src="{SCRIPT}"></script>'
ALIVE_JS = ("// Added by web/preview.py, never part of the site: a line kept open to this computer's server, which stops\n"
            "// once no page of the site holds one.\n"
            f'const line = new EventSource("{ALIVE}");\n'
            "line.onerror = () => line.close();\n")
GRACE = 4.0                             # seconds with no page before the server stops (a reload takes far less)
PING = 1.0                              # seconds between two words on a page's line (a closed tab is found by them)

# ------------------------------------------------------------------------------ the console's words
LOCALES = ROOT / "numerical_fundamentals" / "i18n" / "locales"   # the course's catalogs: preview.json in each language


def catalog(folder: str) -> dict[str, str]:
    """The console's words in one language, read from the catalog itself (nothing needs to be installed)."""
    try:
        return json.loads((LOCALES / folder / "preview.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


TEXTS = {"en": catalog("en"), "pt": catalog("pt_BR")}


def system_language() -> str:
    """"pt" when the system speaks Portuguese, else "en": Windows' own language, else the locale."""
    if os.name == "nt":
        try:
            import ctypes
            return "pt" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16 else "en"   # LANG_PORTUGUESE
        except (AttributeError, OSError):
            pass
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(name):
            return "pt" if os.environ[name].lower().startswith("pt") else "en"
    found = (locale.getlocale()[0] or "").lower()
    return "pt" if found.startswith(("pt", "portuguese")) else "en"


LANGUAGE = system_language()


def words(key: str, **values) -> str:
    """A text of the console in its language (English when the catalog lacks it, the key when both do)."""
    text = TEXTS[LANGUAGE].get(f"preview.{key}") or TEXTS["en"].get(f"preview.{key}") or key
    return text.format(**values)


# ------------------------------------------------------------------------------ colours and pixel art
ANSI = re.compile(r"\x1b\[[0-9;]*m")
ACCENT, TEXT, MUTED = (99, 199, 210), (237, 242, 247), (139, 151, 166)        # fundamentals_ui.theme's
GOOD, WARN, BAD = (126, 211, 140), (240, 192, 112), (240, 128, 128)
COLOUR = False                          # set by `paint_console`: ANSI colours only on a console that reads them

# The course's mark (web/icons/mark.svg): A its accent, W its white dot. Two pixel rows make one console line.
MARK = (
    ".AAAAAAAAAAAA.",
    "AA..........AA",
    "A............A",
    "A............A",
    "A.....AWA....A",
    "A....A...A.A.A",
    "A....A....A..A",
    "A...A........A",
    "A...A........A",
    "A.AA.........A",
    "A............A",
    "A............A",
    "AA..........AA",
    ".AAAAAAAAAAAA.",
)
GLYPHS = {
    "N": ("X..X", "XX.X", "X.XX", "X..X", "X..X"), "U": ("X..X", "X..X", "X..X", "X..X", ".XX."),
    "M": ("X...X", "XX.XX", "X.X.X", "X...X", "X...X"), "E": ("XXX", "X..", "XX.", "X..", "XXX"),
    "R": ("XXX.", "X..X", "XXX.", "X.X.", "X..X"), "I": ("XXX", ".X.", ".X.", ".X.", "XXX"),
    "C": (".XXX", "X...", "X...", "X...", ".XXX"), "A": (".XX.", "X..X", "XXXX", "X..X", "X..X"),
    "L": ("X..", "X..", "X..", "X..", "XXX"), "F": ("XXX", "X..", "XX.", "X..", "X.."),
    "D": ("XXX.", "X..X", "X..X", "X..X", "XXX."), "T": ("XXX", ".X.", ".X.", ".X.", ".X."),
    "S": (".XXX", "X...", ".XX.", "...X", "XXX."),
}


def rgb(code: tuple[int, int, int]) -> str:
    return ";".join(map(str, code))


def tint(text: str, code: tuple[int, int, int], bold: bool = False, colour: bool | None = None) -> str:
    if not (COLOUR if colour is None else colour):
        return text
    return f"\x1b[{'1;' if bold else ''}38;2;{rgb(code)}m{text}\x1b[0m"


def lettered(word: str, mark: str) -> list[str]:
    """`word` in the 5-row pixel font, its pixels written `mark`, one empty column between letters."""
    return [".".join(GLYPHS[letter][row] for letter in word).replace("X", mark) for row in range(5)]


def halves(rows: list[str], colours: dict[str, tuple[int, int, int]], colour: bool) -> list[str]:
    """Pixel rows as console lines, two rows a line: ▀ ▄ █ in the pixel's colour (an empty pixel is the console's own)."""
    width = max(len(row) for row in rows)
    rows = [row.ljust(width, ".") for row in rows] + ([] if len(rows) % 2 == 0 else ["." * width])
    lines = []
    for top, bottom in zip(rows[::2], rows[1::2], strict=True):
        line = ""
        for up, down in zip(top, bottom, strict=True):
            if up == "." and down == ".":
                line += " "
            elif up == down:
                line += tint("█", colours[up], colour=colour)
            elif down == ".":
                line += tint("▀", colours[up], colour=colour)
            elif up == ".":
                line += tint("▄", colours[down], colour=colour)
            elif colour:                                        # two colours in one cell: the lower one as background
                line += f"\x1b[38;2;{rgb(colours[up])};48;2;{rgb(colours[down])}m▀\x1b[0m"
            else:
                line += "█"
        lines.append(line)
    return lines


def banner(version: str, colour: bool | None = None) -> list[str]:
    """The course's mark beside its name in pixel art, and the tagline under the name."""
    colour = COLOUR if colour is None else colour
    mark = halves(list(MARK), {"A": ACCENT, "W": TEXT}, colour)
    title = lettered("NUMERICAL", "T") + ["."] + lettered("FUNDAMENTALS", "A")
    name = halves(title, {"T": TEXT, "A": ACCENT}, colour)
    name.append(tint(words("tagline", version=version), MUTED, colour=colour))
    return ["  " + left + "   " + right for left, right in zip(mark, name, strict=True)]


def paint_console() -> None:
    """Colours when the output is a console that reads ANSI (on Windows, once virtual terminal processing is on), and
    a console that never stops on a character it cannot write."""
    global COLOUR
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    if sys.stdout is None or not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return
    if os.name == "nt":
        try:
            import ctypes
            kernel = ctypes.windll.kernel32
            handle = kernel.GetStdHandle(-11)                                      # STD_OUTPUT_HANDLE
            mode = ctypes.c_uint32()
            if not kernel.GetConsoleMode(handle, ctypes.byref(mode)):
                return
            if not kernel.SetConsoleMode(handle, mode.value | 0x0004):             # ENABLE_VIRTUAL_TERMINAL_PROCESSING
                return
        except (AttributeError, OSError):
            return
    COLOUR = True


def say(text: str = "") -> None:
    print(text, flush=True)


def step(state: str, name: str, text: str) -> None:
    """One line of the steps: ✓ done, ● going on, ! a warning, ✗ failed."""
    sign, code = {"done": ("✓", GOOD), "now": ("●", ACCENT), "warn": ("!", WARN), "fail": ("✗", BAD)}[state]
    say(f"  {tint(sign, code, bold=True)} {tint(name.ljust(7), TEXT, bold=True)} {text}")


def version() -> str:
    """The version of the tree being shown (numerical_fundamentals/__init__.py)."""
    try:
        found = re.search(r'__version__\s*=\s*"([^"]+)"',
                          (ROOT / "numerical_fundamentals" / "__init__.py").read_text(encoding="utf-8"))
    except OSError:
        return "?"
    return found.group(1) if found else "?"


# ------------------------------------------------------------------------------ 1. the branch
def git(*args: str) -> subprocess.CompletedProcess | None:
    """A git command in the clone, its output captured (as UTF-8); None when git is not installed."""
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=False)
    except FileNotFoundError:
        return None


def clean(status: str) -> bool:
    """`git status --porcelain` with no change of the working tree's own (ignored files are not listed)."""
    return not status.strip()


def holds(ref: str, path: str = LAUNCHER) -> bool:
    """The commit `ref` has the file `path`."""
    found = git("cat-file", "-e", f"{ref}:{path}")
    return found is not None and found.returncode == 0


def launchable(offered: list[tuple[str, str, str]], has=holds) -> list[tuple[str, str, str]]:
    """The branches whose commit on origin has this launcher (`has` is given the ref "origin/<name>")."""
    return [branch for branch in offered if has(f"origin/{branch[0]}")]


def branches() -> list[tuple[str, str, str]]:
    """The branches on origin that have this launcher, the most recently committed first: (name without "origin/", how
    long ago, subject)."""
    listed = git("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)%09%(committerdate:relative)%09%(subject)",
                 "refs/remotes/origin")
    if listed is None or listed.returncode != 0:
        return []
    found = []
    for line in listed.stdout.splitlines():
        name, _, rest = line.partition("\t")
        when, _, subject = rest.partition("\t")
        if name.startswith("origin/") and name != "origin/HEAD":
            found.append((name.removeprefix("origin/"), when, subject))
    return launchable(found)[:CHOICES]


def ask_branch(offered: list[tuple[str, str, str]], current: str) -> str | None:
    """The branch the person picks by its number; None (Enter, or an answer that is no number offered) keeps `current`."""
    if not offered:
        return None
    say("  " + tint(words("question"), TEXT, bold=True))
    say()
    width = max(len(name) for name, _, _ in offered)
    for number, (name, when, subject) in enumerate(offered, start=1):
        notes = []
        if name == current:
            notes.append(tint("◀ " + words("checked_out"), ACCENT, bold=True))
        if name == PUBLISHED:
            notes.append(tint("● " + words("published"), GOOD))
        say(f"   {tint(f'[{number}]', ACCENT, bold=True)} {tint(name.ljust(width), TEXT, bold=True)}  "
            f"{tint(when, MUTED)}  {'  '.join(notes)}".rstrip())
        say(f"       {tint(subject[:72], MUTED)}")
    say()
    try:
        answer = input("  " + words("prompt")).strip()
    except EOFError:
        return None
    say()
    if answer.isdigit() and 1 <= int(answer) <= len(offered):
        chosen = offered[int(answer) - 1][0]
        return None if chosen == current else chosen
    return None


def update(branch: str | None, choose=None) -> None:
    """Step 1: fetch, switch to `branch` (named, or picked by `choose` among the branches on origin), pull the branch
    checked out; never over local changes."""
    name = words("step_branch")
    inside = git("rev-parse", "--is-inside-work-tree")
    if inside is None or inside.returncode != 0:
        step("warn", name, words("not_clone"))
        return
    status = git("status", "--porcelain")
    if not clean(status.stdout):
        step("warn", name, words("dirty"))
        say(tint(status.stdout.rstrip(), MUTED))
        return
    fetched = git("fetch", "--prune", "origin")              # a branch GitHub deleted (merged) leaves the menu too
    if fetched.returncode != 0:
        step("warn", name, words("fetch_failed"))
        say(tint(fetched.stderr.strip(), MUTED))
    previous = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if previous == "HEAD":                                      # a detached head: come back to its commit
        previous = git("rev-parse", "HEAD").stdout.strip()
    if branch is None and choose is not None:
        branch = choose(branches(), previous)
    if branch and not (holds(f"origin/{branch}") or holds(branch)):
        step("warn", name, words("no_launcher", branch=branch, launcher=LAUNCHER))
        branch = None
    if branch:
        switched = git("checkout", branch)
        if switched.returncode != 0:
            step("fail", name, words("switch_failed", branch=branch))
            say(tint(switched.stderr.strip(), MUTED))
            return
    pull(name)
    if branch and not holds("HEAD"):
        # The branch here is not the one on origin: behind it, with commits of its own, `pull --ff-only` cannot bring
        # it up, and its own commit has no launcher (the local main of version 1.0 under a main that has one).
        step("warn", name, words("stale_launcher", branch=branch, launcher=LAUNCHER, previous=previous))
        git("checkout", previous)
        pull(name)


def pull(name: str) -> None:
    """`git pull --ff-only` when the branch checked out follows one on origin; a failure is said, not fatal."""
    if git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").returncode == 0:
        pulled = git("pull", "--ff-only")
        if pulled.returncode != 0:
            step("warn", name, words("pull_failed"))
            say(tint(pulled.stderr.strip(), MUTED))


def describe() -> str:
    """The branch and the commit being shown, for the console."""
    name = git("rev-parse", "--abbrev-ref", "HEAD")
    commit = git("log", "-1", "--format=%h %s")
    if name is None or name.returncode != 0:
        return words("not_clone")
    return words("showing", name=name.stdout.strip(), commit=commit.stdout.strip()[:60])


# ------------------------------------------------------------------------------ 3. the server
def free_port(wanted: int) -> int:
    """`wanted` when nothing listens there, else a port the system gives."""
    for port in (wanted, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise OSError("no free port")


def taken(port: int) -> bool:
    """Something already answers at the port (on Windows a second server could bind it beside the first)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.3)
        return probe.connect_ex((HOST, port)) == 0


class Handler(http.server.SimpleHTTPRequestHandler):
    """The static files of web/dist/, never cached by the browser, each with its own type whatever the system's tables
    say (Windows reads them from its registry, where a program can have set .js to text/plain: a browser then refuses
    the worker). The page gets SCRIPT, and ALIVE is the line it keeps open (`Server`)."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TYPES}

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args) -> None:              # the console shows the steps, not every request
        pass

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        page = Path(self.directory) / "index.html"
        if path == ALIVE and isinstance(self.server, Server):
            self.keep_alive()
        elif path == SCRIPT:
            self.send_text(ALIVE_JS, "text/javascript")
        elif path in ("/", "/index.html") and page.is_file():
            self.send_text(page.read_text(encoding="utf-8").replace("</head>", TAG + "</head>", 1), "text/html")
        else:
            super().do_GET()

    def send_text(self, text: str, kind: str) -> None:
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def keep_alive(self) -> None:
        """A page's line: a word every `ping` seconds until the page is gone (a write then fails) or the server stops."""
        server = self.server
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        server.opened()
        try:
            while not server.leaving.is_set():
                self.wfile.write(b": alive\n\n")
                self.wfile.flush()
                server.leaving.wait(server.ping)
        except OSError:
            pass
        finally:
            server.closed()


class Server(http.server.ThreadingHTTPServer):
    """web/dist/ for this computer's browser: `run` serves until no page has kept its line open for `grace` seconds,
    after one page at least opened it (before that it waits: a browser may be slow to start)."""

    daemon_threads = True

    def __init__(self, address, directory, grace: float = GRACE, ping: float = PING):
        super().__init__(address, functools.partial(Handler, directory=str(directory)))
        self.grace, self.ping = grace, ping
        self.pages = 0
        self.emptied: float | None = None                     # when the last page closed its line
        self.lock = threading.Lock()
        self.leaving = threading.Event()
        self.left = False                                     # stopped because its last page closed

    def opened(self) -> None:
        with self.lock:
            self.pages += 1
            self.emptied = None

    def closed(self) -> None:
        with self.lock:
            self.pages -= 1
            if self.pages == 0:
                self.emptied = time.monotonic()

    def abandoned(self) -> bool:
        with self.lock:
            return self.pages == 0 and self.emptied is not None and time.monotonic() - self.emptied >= self.grace

    def run(self) -> None:
        self.timeout = min(0.5, self.grace / 2)
        try:
            while not self.leaving.is_set():
                if self.abandoned():
                    self.left = True
                    break
                self.handle_request()
        finally:
            self.leave()

    def leave(self) -> None:
        """Stop: the lines still open end, and the socket closes."""
        if not self.leaving.is_set():
            self.leaving.set()
            self.server_close()


# ------------------------------------------------------------------------------ the command
def interactive() -> bool:
    """A person is at the console (the shortcut), who can read what went wrong."""
    return sys.stdin is not None and sys.stdin.isatty()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and open the web version on this computer.")
    parser.add_argument("--branch", help="switch to this branch first (fetched from origin), without asking")
    parser.add_argument("--no-update", action="store_true", help="build the working tree as it stands")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    options = parser.parse_args(argv)

    say()
    for line in banner(version()):
        say(line)
    say()
    if not options.no_update:
        update(options.branch, ask_branch if interactive() else None)
    step("done", words("step_branch"), describe())

    step("now", words("step_build"), words("building"))
    began = time.monotonic()
    built = subprocess.run([sys.executable, str(ROOT / "web" / "build.py")], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", check=False)
    if built.returncode != 0:
        step("fail", words("step_build"), words("build_failed"))
        say(built.stdout + built.stderr)
        return built.returncode
    step("done", words("step_build"), words("built", seconds=f"{time.monotonic() - began:.0f}"))

    port = options.port if not taken(options.port) else free_port(0)
    port = free_port(port)
    address = f"http://{HOST}:{port}/"
    server = Server((HOST, port), DIST)
    step("done", words("step_open"), tint(address, ACCENT, bold=True))
    say()
    say("  " + tint(words("how_to_stop"), MUTED))
    if not options.no_browser:
        webbrowser.open(address)
    try:
        server.run()
    except KeyboardInterrupt:
        say("  " + words("interrupted"))
        return 0
    if server.left:
        say("  " + tint(words("left"), ACCENT))
    return 0


def run(argv: list[str] | None = None) -> int:
    """`main`, and on a failure the console waits for Enter: the shortcut's window would otherwise close with the
    reason in it."""
    paint_console()
    try:
        code = main(argv)
    except Exception:
        traceback.print_exc(file=sys.stdout)
        code = 1
    if code and interactive():
        try:
            input(words("failed"))
        except EOFError:
            pass
    return code


if __name__ == "__main__":
    raise SystemExit(run())
