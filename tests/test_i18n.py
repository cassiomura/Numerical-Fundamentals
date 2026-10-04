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
from numerical_fundamentals.cases import CHAPTERS
from numerical_fundamentals.gui.localize import collect_keys
from numerical_fundamentals.illustrations import ILLUSTRATIONS

TRANSLATED_CHAPTERS = (3,)             # chapter 1 of the window, "Linear systems": the pilot of the Portuguese
PACKAGE = Path(i18n.__file__).resolve().parents[1]

def test_the_language_starts_in_english_and_falls_back():
    assert i18n.current_language() == "en"
    assert i18n.get_text("topic.run") == "Run"
    assert i18n.get_text("no.such.key") == "[no.such.key]"
    assert i18n.get_text("no.such.key", "the default") == "the default"
    assert i18n.get_text("page.compare_title", title="Linear systems") == "Compare: Linear systems"
    i18n.set_language("pt_BR")
    assert i18n.get_text("topic.run") == "Executar"
    assert i18n.get_text("core.3.cholesky.goal", "x").startswith("Resolver sistemas")      # a content key, translated
    assert i18n.get_text("core.2.newton.goal", "the English default") == "the English default"   # untranslated: its default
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
    assert len(required) > 100
    assert sorted(set(required) - set(portuguese)) == []
    for key, english in required.items():
        assert i18n.placeholders(english) == i18n.placeholders(portuguese[key]), key

def test_no_text_of_the_catalogs_is_left_without_a_use():
    """Every key of Portuguese is an interface text, a text of a translated chapter, a formula of one, a chapter's title or
    a picture's caption: a key that names nothing (a misspelling, a pruned topic) is refused."""
    allowed = set(i18n.catalog("en"))
    for chapter in TRANSLATED_CHAPTERS:
        allowed |= set(collect_keys(chapter)) | set(collect_keys(chapter, required=False))
    allowed |= {f"chapter.{n}.title" for n in CHAPTERS}
    allowed |= {f"illustration.{topic}.{part}" for topic in ILLUSTRATIONS for part in ("title", "caption")}
    assert sorted(set(i18n.catalog("pt_BR")) - allowed) == []

def test_every_chapter_has_its_title_in_portuguese():
    assert all(i18n.has_text(f"chapter.{n}.title", "pt_BR") for n in CHAPTERS)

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
    (the sources of the package, apart from the catalogs themselves)."""
    portuguese = re.compile("[ãõçáéíóúâêôà]")
    for path in PACKAGE.rglob("*.py"):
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

@pytest.mark.parametrize("name", ["main_window.py", "widgets.py", "explorer_views.py"])
def test_the_widgets_hold_no_text_of_their_own(name):
    assert literal_texts(PACKAGE / "gui" / name) == []

def keys_asked_for() -> tuple[set[str], set[str]]:
    """The keys the code asks get_text for: the literal ones, and the beginnings of those written as f-strings."""
    literal, prefixes = set(), set()
    for path in PACKAGE.rglob("*.py"):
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
    assert sorted(p for p in prefixes if not any(k.startswith(p) for k in english) and not p.startswith(("core.", "case.", "topic.",
           "theory.", "equation.", "code.", "method.", "illustration.", "compare.", "stop.", "chapter."))) == []
