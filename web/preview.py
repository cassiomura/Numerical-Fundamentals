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

The steps, each said on the console:
1. The branch (git): `git fetch origin`; the branches on origin that have this file, the most recently committed
   first (at most CHOICES), offered by number when the console can answer (Enter keeps the branch checked out); a
   branch without it is never checked out, so the shortcut always finds its command; `git checkout` of the one chosen
   or named; then `git pull --ff-only` when the branch follows one on origin. A working tree with changes of its own
   is never touched: the update is skipped and said, and the site is built from the tree as it stands. Without git,
   or outside a clone, nothing is updated.
2. The build: `web/build.py`, run by this same Python (the one that has the project installed).
3. The server: web/dist/ on 127.0.0.1 only, at PORT, or at a free port when another program holds it (an old server
   left open would otherwise answer with an old build). Every answer says `Cache-Control: no-store`, so a reload
   always shows the build just made.
4. The browser opens at the address. The server runs until the console is closed or Ctrl+C is pressed.
A failure leaves the console open until Enter, with its reason; every file is served with its own type (TYPES),
whatever the system's tables say.

A shortcut on the Windows desktop: target `<python.exe> web\\preview.py`, "Start in" the clone's folder (python.exe,
not pythonw.exe: the console is the server's window and shows its steps).
"""
from __future__ import annotations

import argparse
import functools
import http.server
import socket
import subprocess
import sys
import traceback
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
HOST = "127.0.0.1"
PORT = 8775
CHOICES = 6                             # branches offered, the most recent first
LAUNCHER = "web/preview.py"             # this file: a branch without it would take the shortcut's command away
TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".json": "application/json",
         ".css": "text/css", ".svg": "image/svg+xml", ".webp": "image/webp", ".woff2": "font/woff2",
         ".zip": "application/zip", ".html": "text/html"}


def say(text: str) -> None:
    print(text, flush=True)


def git(*args: str) -> subprocess.CompletedProcess | None:
    """A git command in the clone, its output captured; None when git is not installed."""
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
    say("     Branches on GitHub, the most recent first:")
    for number, (name, when, subject) in enumerate(offered, start=1):
        mark = "  (checked out)" if name == current else ""
        say(f"       {number}. {name}{mark}  ({when}: {subject[:60]})")
    try:
        answer = input("     Number of the branch to show (Enter keeps the one checked out): ").strip()
    except EOFError:
        return None
    if answer.isdigit() and 1 <= int(answer) <= len(offered):
        chosen = offered[int(answer) - 1][0]
        return None if chosen == current else chosen
    return None


def update(branch: str | None, choose=None) -> None:
    """Step 1: fetch, switch to `branch` (named, or picked by `choose` among the branches on origin), pull the branch
    checked out; never over local changes."""
    inside = git("rev-parse", "--is-inside-work-tree")
    if inside is None or inside.returncode != 0:
        say("git: not a clone (or git is not installed): the site is built from the files as they are.")
        return
    status = git("status", "--porcelain")
    if not clean(status.stdout):
        say("git: the working tree has changes of its own: no update, the site is built from it as it stands.")
        say(status.stdout.rstrip())
        return
    fetched = git("fetch", "origin")
    if fetched.returncode != 0:
        say("git: fetch failed (offline?): the site is built from the branch as it is here.\n" + fetched.stderr.strip())
    if branch is None and choose is not None:
        branch = choose(branches(), git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip())
    if branch and not (holds(f"origin/{branch}") or holds(branch)):
        say(f"git: {branch} has no {LAUNCHER} (or is not on origin): it stays where it is, so this shortcut keeps working.")
        branch = None
    if branch:
        switched = git("checkout", branch)
        if switched.returncode != 0:
            say(f"git: could not switch to {branch}:\n{switched.stderr.strip()}")
            return
    if git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").returncode == 0:
        pulled = git("pull", "--ff-only")
        if pulled.returncode != 0:
            say("git: the branch could not be brought up to date (it has commits of its own here):\n" + pulled.stderr.strip())


def describe() -> str:
    """The branch and the commit being shown, for the console."""
    name = git("rev-parse", "--abbrev-ref", "HEAD")
    commit = git("log", "-1", "--format=%h %s")
    if name is None or name.returncode != 0:
        return "(not a git clone)"
    return f"{name.stdout.strip()} at {commit.stdout.strip()}"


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
    the worker)."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TYPES}

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and open the web version on this computer.")
    parser.add_argument("--branch", help="switch to this branch first (fetched from origin), without asking")
    parser.add_argument("--no-update", action="store_true", help="build the working tree as it stands")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    options = parser.parse_args(argv)

    say("1/4  Updating the branch...")
    if not options.no_update:
        update(options.branch, ask_branch if interactive() else None)
    say("     Showing " + describe())
    say("2/4  Building the site...")
    built = subprocess.run([sys.executable, str(ROOT / "web" / "build.py")], cwd=ROOT, check=False)
    if built.returncode != 0:
        say("The build failed: see the lines above.")
        return built.returncode
    port = options.port if not taken(options.port) else free_port(0)
    port = free_port(port)
    address = f"http://{HOST}:{port}/"
    server = http.server.ThreadingHTTPServer((HOST, port), functools.partial(Handler, directory=str(DIST)))
    say(f"3/4  Serving {DIST} at {address}")
    if not options.no_browser:
        say("4/4  Opening the browser. Close this window (or press Ctrl+C) to stop.")
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def interactive() -> bool:
    """A person is at the console (the shortcut), who can read what went wrong."""
    return sys.stdin is not None and sys.stdin.isatty()


def run(argv: list[str] | None = None) -> int:
    """`main`, and on a failure the console waits for Enter: the shortcut's window would otherwise close with the
    reason in it."""
    try:
        code = main(argv)
    except Exception:
        traceback.print_exc(file=sys.stdout)
        code = 1
    if code and interactive():
        try:
            input("Something went wrong (see above). Press Enter to close...")
        except EOFError:
            pass
    return code


if __name__ == "__main__":
    raise SystemExit(run())
