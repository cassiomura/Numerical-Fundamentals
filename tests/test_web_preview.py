"""web/preview.py, the desktop shortcut's command: a free port, answers never cached, and no update over local changes."""
from __future__ import annotations

import functools
import http.server
import importlib.util
import shutil
import socket
import subprocess
import threading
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
    run("config", "user.email", "test@example.invalid")
    run("config", "user.name", "test")
    (tmp_path / "file.txt").write_text("one\n", encoding="utf-8")
    run("add", "file.txt")
    run("commit", "-q", "-m", "one")
    (tmp_path / "file.txt").write_text("changed here\n", encoding="utf-8")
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
    assert "(checked out)" in capsys.readouterr().out
    assert preview.ask_branch([], "main") is None
