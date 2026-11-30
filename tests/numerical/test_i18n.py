# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: test_i18n.py
# ==============================================================================
import ast
import re
from pathlib import Path

import pytest

from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.gui.localize import collect_keys

from .conftest import TRANSLATED_CHAPTERS
PACKAGE = Path(i18n.__file__).resolve().parents[1]
WEB = PACKAGE.parent / "web"                    # the web version: its bridge asks for texts, its page names them too

def sources() -> list[Path]:
    """The Python that asks for texts: the package and the web version's modules (web/bridge.py, web/build.py)."""
    return [*PACKAGE.rglob("*.py"), *sorted(WEB.glob("*.py"))]

def shell_texts() -> str:
    """The web page's own files (web/shell/), which name the keys they show as plain strings."""
    return " ".join(path.read_text(encoding="utf-8") for path in sorted((WEB / "shell").glob("*")) if path.suffix in (".js", ".html"))

def test_the_language_starts_in_english_and_falls_back():
    assert i18n.current_language() == "en"
    assert i18n.get_text("lab.reset") == "Restore"
    assert i18n.get_text("no.such.key") == "[no.such.key]"
    assert i18n.get_text("no.such.key", "the default") == "the default"
    assert i18n.get_text("chapter.heading", label="1", title="Linear systems") == "Chapter 1: Linear systems"
    i18n.set_language("pt_BR")
    assert i18n.get_text("lab.reset") == "Restaurar"
    assert i18n.get_text("page.3.overview.lead", "x") != "x"                   # a content key, translated
    assert i18n.get_text("page.9.none.lead", "the English default") == "the English default"   # untranslated: its default
    with pytest.raises(ValueError):
        i18n.set_language("fr")

def test_every_english_text_has_its_portuguese_with_the_same_places():
    english, portuguese = i18n.catalog("en"), i18n.catalog("pt_BR")
    assert sorted(set(english) - set(portuguese)) == []
    for key, text in english.items():
        assert i18n.placeholders(text) == i18n.placeholders(portuguese[key]), key

@pytest.mark.parametrize("chapter", TRANSLATED_CHAPTERS)
def test_a_translated_chapter_has_every_text_it_shows(chapter):
    portuguese = i18n.catalog("pt_BR")
    required = collect_keys(chapter)
    assert required and f"chapter.{chapter}.title" in required
    assert sorted(set(required) - set(portuguese)) == []
    for key, english in required.items():
        assert i18n.placeholders(english) == i18n.placeholders(portuguese[key]), key

def test_no_text_of_the_catalogs_is_left_without_a_use():
    """Every key of Portuguese is an interface text, a text of a translated chapter or a chapter's title: a key that
    names nothing (a misspelling, a pruned topic) is refused."""
    allowed = set(i18n.catalog("en"))
    for chapter in TRANSLATED_CHAPTERS:
        allowed |= set(collect_keys(chapter))
    allowed |= {f"chapter.{n}.title" for n in CHAPTERS}
    assert sorted(set(i18n.catalog("pt_BR")) - allowed) == []

def key_names(paths) -> tuple[set[str], list[re.Pattern]]:
    """The strings of the code, and the keys it builds after a fixed prefix (an f-string or a "prefix." + name). A value
    put into a key is one dotted word: a key is dotted words, so a pattern never names a deeper key than the code builds."""
    literals, patterns = set(), []
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                literals.add(node.value)
            elif isinstance(node, ast.JoinedStr) and isinstance(node.values[0], ast.Constant) and "." in node.values[0].value:
                parts = [re.escape(v.value) if isinstance(v, ast.Constant) else r"[^.]+" for v in node.values]
                patterns.append(re.compile("".join(parts) + r"\Z"))
            elif (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and isinstance(node.left, ast.Constant)
                  and isinstance(node.left.value, str)):
                patterns.append(re.compile(re.escape(node.left.value) + r"[^.]+\Z"))
    return literals, patterns

def test_every_english_text_is_named_by_the_code():
    """A key no code names (a removed control, metric or page) is left in neither catalog: the code's strings (the web
    version's too), the keys it builds after a fixed prefix, the chapters' TOML files and the web page's files are all
    the names there are."""
    literals, patterns = key_names(sources())
    tomls = " ".join(path.read_text(encoding="utf-8") for root in (PACKAGE, PACKAGE.parent / "benchmarks" / "humes")
                     for path in root.rglob("*.toml")) + " " + shell_texts()
    unused = [key for key in sorted(i18n.catalog("en"))
              if key not in literals and key not in tomls and not any(pattern.match(key) for pattern in patterns)]
    assert unused == []

def test_every_chapter_has_its_title_in_portuguese():
    assert all(f"chapter.{n}.title" in i18n.catalog("pt_BR") for n in CHAPTERS)

def test_a_key_is_defined_in_one_file_only(tmp_path, monkeypatch):
    folder = tmp_path / "xx"
    folder.mkdir()
    (folder / "a.json").write_text('{"k": "1"}', encoding="utf-8")
    (folder / "b.json").write_text('{"k": "2"}', encoding="utf-8")
    monkeypatch.setattr(i18n, "LOCALES_DIR", tmp_path)
    with pytest.raises(ValueError, match="already defined"):
        i18n.catalog.__wrapped__("xx")

def test_the_portuguese_text_is_not_in_the_code():
    """The code, its names and its comments are English: a letter that only Portuguese has stays in the catalogs
    (the sources of the package and of the web version, apart from the catalogs themselves)."""
    portuguese = re.compile("[ãõçáéíóúâêôà]")
    for path in sources():
        text = path.read_text(encoding="utf-8").replace("Português (Brasil)", "").replace("Céa", "")   # the name of the language, Céa's lemma
        assert not portuguese.search(text), f"{path}: {portuguese.search(text).group()!r}"

LITERAL_CALLS = {"QLabel", "QPushButton", "QToolButton", "SectionHeading", "setText", "setToolTip", "addItem", "addTab",
                 "setWindowTitle", "setPlaceholderText"}

def literal_texts(path: Path) -> list[tuple[int, str]]:
    """The strings with two letters in a row passed as the text of a widget: an interface text written in the code."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        if name not in LITERAL_CALLS:
            continue
        arguments = list(node.args) + [k.value for k in node.keywords if k.arg == "text"]
        for argument in arguments:
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str) and re.search("[A-Za-z]{2}", argument.value):
                found.append((node.lineno, argument.value))
    return found

@pytest.mark.parametrize("name", ["main_window.py", "widgets.py", "page_views.py", "lab_views.py"])
def test_the_widgets_hold_no_text_of_their_own(name):
    assert literal_texts(PACKAGE / "gui" / name) == []

def keys_asked_for() -> tuple[set[str], set[str]]:
    """The keys the code asks get_text for (the package's and the web version's): the literal ones, and the beginnings
    of those written as f-strings."""
    literal, prefixes = set(), set()
    for path in sources():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "get_text" and node.args):
                continue
            key = node.args[0]
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                literal.add((key.value, len(node.args) > 1 or any(k.arg == "default" for k in node.keywords)))
            elif isinstance(key, ast.JoinedStr) and isinstance(key.values[0], ast.Constant):
                prefixes.add(key.values[0].value)
    return literal, prefixes

def test_every_key_the_code_asks_for_exists():
    """A key written in the code but missing from the English catalog would show as [key]: refused here (the keys of
    the data, with a default in the call or in localize.py, are the other source)."""
    english = set(i18n.catalog("en"))
    literal, prefixes = keys_asked_for()
    assert sorted(key for key, has_default in literal if key not in english and not has_default) == []
    assert sorted(p for p in prefixes if not any(k.startswith(p) for k in english) and not p.startswith(("code.", "chapter.", "page.", "card."))) == []
