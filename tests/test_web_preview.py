"""web/preview.py, the desktop shortcut's command: a free port, answers never cached, and no update over local changes."""
from __future__ import annotations

import functools
import http.server
import importlib.util
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"


def load():
    spec = importlib.util.spec_from_file_location("web_preview", WEB / "preview.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preview = load()


@pytest.fixture(autouse=True)
def english(monkeypatch):
    """The console speaks the system's language: the tests read its English words."""
    monkeypatch.setattr(preview, "LANGUAGE", "en")


def started(directory, grace=0.3, ping=0.05):
    server = preview.Server((preview.HOST, 0), directory, grace=grace, ping=ping)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    return server, thread, f"http://{preview.HOST}:{server.server_address[1]}"


def site(tmp_path):
    (tmp_path / "index.html").write_text("<!DOCTYPE html><html><head><title>t</title></head><body></body></html>",
                                         encoding="utf-8")
    (tmp_path / "app.js").write_text("// the site's own", encoding="utf-8")
    return tmp_path


def test_the_page_gets_one_script_of_the_server_and_nothing_else_changes(tmp_path):
    server, thread, address = started(site(tmp_path))
    try:
        with urllib.request.urlopen(address + "/", timeout=5) as answer:
            page = answer.read().decode("utf-8")
        assert page == (tmp_path / "index.html").read_text(encoding="utf-8").replace("</head>", preview.TAG + "</head>")
        with urllib.request.urlopen(address + "/index.html?v=1", timeout=5) as answer:
            assert preview.TAG in answer.read().decode("utf-8")
        with urllib.request.urlopen(address + preview.SCRIPT, timeout=5) as answer:
            assert answer.headers["Content-Type"].startswith("text/javascript")
            assert preview.ALIVE in answer.read().decode("utf-8")
        with urllib.request.urlopen(address + "/app.js", timeout=5) as answer:
            assert answer.read() == b"// the site's own"
    finally:
        server.leave()
        thread.join(5)


def test_the_server_stops_once_its_last_page_is_closed(tmp_path):
    server, thread, address = started(site(tmp_path))
    time.sleep(0.6)
    assert thread.is_alive()                               # no page yet: it waits (the browser may be slow to open)
    line = urllib.request.urlopen(address + preview.ALIVE, timeout=5)
    assert line.headers["Content-Type"].startswith("text/event-stream")
    line.readline()
    time.sleep(0.6)
    assert thread.is_alive()                               # a page holds its line: it serves on
    line.close()
    thread.join(5)
    assert not thread.is_alive() and server.left


def test_a_reload_does_not_stop_the_server(tmp_path):
    server, thread, address = started(site(tmp_path), grace=1.0)
    try:
        first = urllib.request.urlopen(address + preview.ALIVE, timeout=5)
        first.readline()
        first.close()
        time.sleep(0.2)                                    # the page loads again, well within the grace
        second = urllib.request.urlopen(address + preview.ALIVE, timeout=5)
        second.readline()
        time.sleep(1.5)
        assert thread.is_alive()
        second.close()
        thread.join(5)
        assert not thread.is_alive()
    finally:
        server.leave()


def test_the_banner_is_pixel_art_of_even_lines_in_both_languages():
    for colour in (False, True):
        lines = preview.banner("2.0.0", colour=colour)
        plain = [preview.ANSI.sub("", line) for line in lines]
        assert len(plain) >= 7 and any(set(line) & set("▀▄█") for line in plain)
        assert max(len(line) for line in plain) <= 80
        assert any("2.0.0" in line for line in plain)
        assert not colour or any("\x1b[" in line for line in lines)
    for glyph in preview.GLYPHS.values():
        assert len(glyph) == 5 and len({len(row) for row in glyph}) == 1
    assert len({len(row) for row in preview.MARK}) == 1
    assert preview.TEXTS["en"] and set(preview.TEXTS["pt"]) == set(preview.TEXTS["en"])


def test_a_port_nothing_holds_is_kept_and_a_held_one_is_seen_as_taken():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as holder:
        holder.bind((preview.HOST, 0))
        holder.listen()
        port = holder.getsockname()[1]
        assert preview.taken(port)
        assert preview.free_port(port) != port
    assert not preview.taken(port)
    assert preview.free_port(port) == port


def test_every_answer_of_the_server_says_no_store(tmp_path):
    (tmp_path / "index.html").write_text("<!DOCTYPE html><title>t</title>", encoding="utf-8")
    server = http.server.ThreadingHTTPServer((preview.HOST, 0), functools.partial(preview.Handler, directory=str(tmp_path)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://{preview.HOST}:{port}/", timeout=5) as answer:
            assert answer.status == 200
            assert answer.headers["Cache-Control"] == "no-store"
    finally:
        server.shutdown()
        server.server_close()


def test_a_working_tree_is_clean_only_without_changes_of_its_own():
    assert preview.clean("")
    assert preview.clean("\n")
    assert not preview.clean(" M web/bridge.py\n")
    assert not preview.clean("?? notes.txt\n")


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_no_update_touches_a_working_tree_with_changes(tmp_path, monkeypatch, capsys):
    def run(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    run("init", "-q")
    (tmp_path / "file.txt").write_text("changed here\n", encoding="utf-8")      # a file of its own: not clean
    monkeypatch.setattr(preview, "ROOT", tmp_path)
    preview.update("some-branch")
    said = capsys.readouterr().out
    assert "changes of its own" in said
    assert (tmp_path / "file.txt").read_text(encoding="utf-8") == "changed here\n"


def test_a_branch_is_picked_by_its_number_and_enter_keeps_the_one_checked_out(monkeypatch, capsys):
    offered = [("claude/new-work", "2 hours ago", "Web: something"), ("main", "3 weeks ago", "Version 1.0.0")]
    for answer, chosen in (("1", "claude/new-work"), ("2", None), ("", None), ("9", None), ("x", None)):
        monkeypatch.setattr("builtins.input", lambda _prompt, said=answer: said)
        assert preview.ask_branch(offered, "main") == chosen
    assert preview.words("checked_out") in capsys.readouterr().out
    assert preview.ask_branch([], "main") is None


def test_scripts_and_python_are_served_with_their_own_types(tmp_path, monkeypatch):
    """Windows can map .js to text/plain in its registry, and a browser then refuses the worker and the modules."""
    import mimetypes
    mimetypes.init()
    for suffix in (".js", ".mjs", ".wasm", ".json", ".css", ".svg", ".webp", ".woff2", ".zip"):
        monkeypatch.setitem(mimetypes.types_map, suffix, "text/plain")         # what such a registry says
    for name in ("a.js", "b.mjs", "c.wasm", "d.json", "e.css", "f.svg", "g.webp", "h.woff2", "i.zip"):
        (tmp_path / name).write_bytes(b"x")
    server = http.server.ThreadingHTTPServer((preview.HOST, 0), functools.partial(preview.Handler, directory=str(tmp_path)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        expected = {"a.js": "text/javascript", "b.mjs": "text/javascript", "c.wasm": "application/wasm",
                    "d.json": "application/json", "e.css": "text/css", "f.svg": "image/svg+xml", "g.webp": "image/webp",
                    "h.woff2": "font/woff2", "i.zip": "application/zip"}
        for name, kind in expected.items():
            with urllib.request.urlopen(f"http://{preview.HOST}:{port}/{name}", timeout=5) as answer:
                assert answer.headers["Content-Type"].split(";")[0] == kind, name
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_a_branch_is_offered_only_when_it_holds_this_launcher():
    """A branch without web/preview.py (the main of version 1.0) would take the shortcut's own command away."""
    inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=preview.ROOT, capture_output=True, check=False)
    if inside.returncode != 0:
        pytest.skip("not a git clone")
    assert preview.holds("HEAD")
    assert not preview.holds("HEAD", "web/no-such-launcher.py")
    offered = [("new", "1 hour ago", "a"), ("old", "1 month ago", "b")]
    assert preview.launchable(offered, lambda ref: ref == "origin/new") == offered[:1]


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_a_local_branch_left_behind_without_the_launcher_is_left_again(tmp_path, monkeypatch, capsys):
    """origin's main has web/preview.py, the main here is version 1.0 with a commit of its own: `pull --ff-only` cannot
    bring it up, so the shortcut would find no command the next time. The branch it came from is checked out again."""
    def git(where, *args):
        subprocess.run(["git", "-c", "user.name=preview", "-c", "user.email=", *args], cwd=where, check=True,
                       capture_output=True)

    origin, clone = tmp_path / "origin", tmp_path / "clone"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    (origin / "old.txt").write_text("version 1.0\n", encoding="utf-8")
    git(origin, "add", ".")
    git(origin, "commit", "-q", "-m", "Version 1.0")
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    (clone / "own.txt").write_text("a commit of its own\n", encoding="utf-8")
    git(clone, "add", ".")
    git(clone, "commit", "-q", "-m", "Only here")
    (origin / "web").mkdir()
    (origin / "web" / "preview.py").write_text("# the launcher\n", encoding="utf-8")
    git(origin, "add", ".")
    git(origin, "commit", "-q", "-m", "The launcher")
    git(origin, "branch", "work")
    git(clone, "fetch", "-q", "origin")
    git(clone, "checkout", "-q", "-b", "work", "--track", "origin/work")

    monkeypatch.setattr(preview, "ROOT", clone)
    preview.update("main")
    said = capsys.readouterr().out
    here = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=clone, capture_output=True, text=True,
                          check=True)
    assert here.stdout.strip() == "work"
    assert (clone / "web" / "preview.py").is_file()
    assert "behind GitHub" in said and "back to work" in said


def test_a_failure_keeps_the_console_open_until_enter(monkeypatch, capsys):
    """The shortcut's console would close at once and take the reason with it."""
    asked = []
    monkeypatch.setattr("builtins.input", lambda prompt: asked.append(prompt) or "")
    monkeypatch.setattr(preview, "interactive", lambda: True)

    def broken(argv=None):
        raise RuntimeError("the build exploded")

    monkeypatch.setattr(preview, "main", broken)
    assert preview.run() == 1
    assert "the build exploded" in capsys.readouterr().out and asked
    asked.clear()
    monkeypatch.setattr(preview, "main", lambda argv=None: 2)
    assert preview.run() == 2 and asked
    asked.clear()
    monkeypatch.setattr(preview, "main", lambda argv=None: 0)
    assert preview.run() == 0 and not asked


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_a_branch_deleted_on_github_is_no_longer_offered(tmp_path, monkeypatch):
    """GitHub deletes a branch once its pull request is merged: the menu must stop offering it, not keep the clone's old
    copy of it as if it were still a version to test."""
    def git(where, *args):
        subprocess.run(["git", "-c", "user.name=preview", "-c", "user.email=", *args], cwd=where, check=True,
                       capture_output=True)

    origin, clone = tmp_path / "origin", tmp_path / "clone"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    (origin / "web").mkdir()
    (origin / "web" / "preview.py").write_text("# the launcher\n", encoding="utf-8")
    git(origin, "add", ".")
    git(origin, "commit", "-q", "-m", "The launcher")
    git(origin, "branch", "merged")
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(origin, "branch", "-q", "-D", "merged")

    monkeypatch.setattr(preview, "ROOT", clone)
    seen = []
    preview.update(None, lambda offered, current: seen.extend(name for name, _, _ in offered))
    assert seen == ["main"]
