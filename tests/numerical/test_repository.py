# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_repository.py
# ==============================================================================
"""What the repository publishes and what it tells an agent. These rules used to be prose only: a test keeps them for
whoever works here next, a person or an agent of any kind.

- what is private stays out of the repository, and the published files do not name it;
- nothing of the author's machine, no address and no secret is published;
- the instructions are one text (AGENTS.md; CLAUDE.md only imports it), short enough to be read whole, and every file
  they name exists;
- a text file is always opened with its encoding (the default of Windows is not UTF-8);
- the window never reaches the network and writes no file.
"""
import ast
import glob
import re
from pathlib import Path

import numerical_fundamentals

ROOT = Path(numerical_fundamentals.__file__).resolve().parents[1]          # the repository of the whole project
PACKAGE = ROOT / "numerical_fundamentals"
PRIVATE = ("docs/", "prototypes/", "Knowledge/", "CLAUDE.local.md")            # on the author's machine only
PUBLISHED_FOLDERS = ("numerical_fundamentals", "tests/numerical", "benchmarks/humes", ".github",
                     ".claude/skills/translate-topic")
TEXT = {".py", ".toml", ".json", ".md", ".yml", ".bat", ".svg"}
WING_AGENTS = PACKAGE / "AGENTS.md"
INSTRUCTIONS = ("numerical_fundamentals/AGENTS.md", "numerical_fundamentals/ARCHITECTURE.md",
                ".claude/skills/translate-topic/SKILL.md")

def published() -> list[Path]:
    """The text files a commit publishes for this wing: the package, its tests, the book's cases, the workflows, and
    what stands at the root of the project."""
    files = [path for folder in PUBLISHED_FOLDERS for path in (ROOT / folder).rglob("*")] + list(ROOT.glob("*"))
    return sorted(path for path in files if path.is_file() and path.suffix in TEXT and "__pycache__" not in path.parts
                  and path.name not in PRIVATE and ".egg-info" not in str(path))

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")

# ------------------------------------------------------------------------------ what is published
def test_the_private_material_stays_out_of_the_repository():
    ignored = read(ROOT / ".gitignore").split()
    assert all(name in ignored for name in PRIVATE)
    assert ".claude/settings.local.json" in ignored and ".claude/worktrees/" in ignored  # this machine's, never published
    assert not any(line in (".claude", ".claude/", ".claude/*") or line.startswith((".claude/rules", ".claude/skills"))
                   for line in ignored)                             # the GUI rules and the translation skill are published

def test_only_the_instructions_name_the_private_documents():
    """The code, the tests, the README and the changelog do not cite what a reader of the repository cannot open."""
    private = re.compile(r"master.directive|chapter_guides|design guide|CLAUDE\.local|knowledge_notes|docs/audits", re.IGNORECASE)
    allowed = {ROOT / "AGENTS.md", ROOT / "CLAUDE.md", WING_AGENTS, PACKAGE / "CLAUDE.md", Path(__file__).resolve()}
    assert len(published()) > 150
    for path in published():
        if path not in allowed:
            found = private.search(read(path))
            assert not found, f"{path}: {found.group()!r}"

def test_nothing_of_the_machine_and_no_secret_is_published():
    personal = re.compile(r"[A-Za-z]:\\Users\\|/Users/|/home/[a-z]|[\w.+-]+@[\w-]+\.[a-z]{2,}|BEGIN [A-Z ]*PRIVATE KEY"
                          r"|\bghp_\w{20}|\bgithub_pat_\w+|\bsk-[A-Za-z0-9]{20}")
    for path in published():
        if path != Path(__file__).resolve():
            found = personal.search(read(path))
            assert not found, f"{path}: {found.group()!r}"

# ------------------------------------------------------------------------------ the instructions of the agents
def test_the_instructions_are_one_text_that_every_agent_reads_whole():
    """Codex reads AGENTS.md from the root of the repository down to the folder it works in, and stops at 32 KiB in
    all; Claude Code reads CLAUDE.md, which only imports it. Sizes are taken as Windows writes the files (two bytes at
    the end of each line)."""
    def windows_bytes(path):
        return len(read(path).replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
    assert windows_bytes(ROOT / "AGENTS.md") + windows_bytes(WING_AGENTS) < 31_500
    claude = read(PACKAGE / "CLAUDE.md")
    assert "@AGENTS.md" in claude.split() and len(claude) < 600                           # an import, not a second copy
    root = read(ROOT / "AGENTS.md")
    assert "numerical_fundamentals/AGENTS.md" in root                                     # an agent at the root finds it
    assert "the wing's rules govern where they differ" in root      # the root's FEM rules are the CAE's, not the wing's

def test_the_translation_skill_says_which_wing_it_serves():
    """Two translation systems live in the project (this wing's JSON catalogs in Humes's vocabulary; the CAE window's
    gui/translations.py in Alves Filho's): a request about the CAE's Portuguese must not load this skill."""
    description = next(line for line in read(ROOT / ".claude/skills/translate-topic/SKILL.md").splitlines()
                       if line.startswith("description:"))
    assert "numerical_fundamentals/" in description and "cae_fundamentals/gui/translations.py" in description

def test_the_rules_of_the_standalone_project_survive_the_split():
    """Rules the user gave the standalone project, kept word for word in the wing's instructions."""
    text = " ".join((read(WING_AGENTS) + read(PACKAGE / "ARCHITECTURE.md")).split())
    for rule in ("Other questions only when indispensable information is missing; routine reversible decisions are taken and reported.",
                 "no file of another author without its licence", "the faces (Segoe UI, Cambria, Consolas)",
                 "TOML in binary mode", "will give way to bridges from the CAE"):
        assert rule in text, rule

def quoted_paths(text: str) -> list[str]:
    """The names between backticks that are paths of published files (a private one, a command or a pattern with a
    blank in it is not)."""
    found = []
    for token in re.findall(r"`([^`\n]+)`", text):
        is_path = "/" in token or re.search(r"\w\.(py|toml|json|md|yml|bat)$", token)
        if is_path and not re.search(r"[\s%\\=$(]", token) and not token.startswith(PRIVATE):
            found.append(token)
    return found

def test_the_instructions_name_only_files_that_exist():
    """A module renamed or removed and still named by the instructions would send the next agent to nothing."""
    bases = ("", "numerical_fundamentals/", "numerical_fundamentals/gui/", "numerical_fundamentals/explorers/",
             "numerical_fundamentals/validation/", "numerical_fundamentals/i18n/", "numerical_fundamentals/i18n/locales/",
             "numerical_fundamentals/i18n/locales/*/", "benchmarks/humes/*/", "benchmarks/humes/*/*/", "tests/numerical/")
    for name in INSTRUCTIONS:
        paths = quoted_paths(read(ROOT / name))
        assert len(paths) > 10, name
        for token in paths:
            pattern = re.sub(r"<[^>]+>", "*", token).rstrip("/")
            assert any(glob.glob(str(ROOT / (base + pattern))) for base in bases), f"{name} names `{token}`, which does not exist"

# ------------------------------------------------------------------------------ robust on another machine
def calls(path: Path):
    return [node for node in ast.walk(ast.parse(read(path))) if isinstance(node, ast.Call)]

def keyword(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)

def test_every_text_file_is_opened_with_its_encoding():
    """Without it Python decodes with the code page of the machine (cp1252 on Windows): the accents of the Portuguese
    texts would be read wrong on a tester's computer and right on the developer's."""
    for path in published():
        if path.suffix != ".py":
            continue
        for call in calls(path):
            if isinstance(call.func, ast.Name) and call.func.id == "open":
                mode = call.args[1] if len(call.args) > 1 else keyword(call, "mode")
                binary = isinstance(mode, ast.Constant) and "b" in str(mode.value)
                assert binary or keyword(call, "encoding") is not None, f"{path}:{call.lineno}"
            elif isinstance(call.func, ast.Attribute) and call.func.attr in ("read_text", "write_text"):
                positional = len(call.args) > (0 if call.func.attr == "read_text" else 1)
                assert positional or keyword(call, "encoding") is not None, f"{path}:{call.lineno}"

def test_the_window_never_reaches_the_network_and_writes_no_file():
    """The application only computes and draws: its one way out is the link of the About sheet, opened by the browser,
    and its one record is the choice of language (QSettings). The launcher is the only file that installs anything."""
    forbidden = {"urllib", "http", "socket", "ssl", "ftplib", "smtplib", "requests", "subprocess", "pickle", "shutil",
                 "tempfile", "webbrowser"}
    for path in PACKAGE.rglob("*.py"):
        tree = ast.parse(read(path))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported |= {node.module.split(".")[0]} | {alias.name for alias in node.names}
        assert not imported & forbidden, f"{path}: {sorted(imported & forbidden)}"
        assert not any(name.startswith("QNetwork") or name == "QtNetwork" for name in imported), path
        writers = {"write_text", "write_bytes"} | (set() if "gui" in path.parts else {"savefig"})   # the window draws a
        for call in calls(path):                                                                    # formula in memory
            if isinstance(call.func, ast.Name):
                assert call.func.id not in ("eval", "exec", "compile", "__import__"), f"{path}:{call.lineno}"
                if call.func.id == "open":
                    mode = call.args[1] if len(call.args) > 1 else keyword(call, "mode")
                    assert not (isinstance(mode, ast.Constant) and set(str(mode.value)) & set("wax+")), f"{path}:{call.lineno}"
            elif isinstance(call.func, ast.Attribute):
                assert call.func.attr not in writers, f"{path}:{call.lineno}: {call.func.attr}"
    links = {path.name: read(path).count("openUrl(") for path in PACKAGE.rglob("*.py") if "openUrl(" in read(path)}
    assert links == {"cover.py": 1}                                                       # the author's profile
