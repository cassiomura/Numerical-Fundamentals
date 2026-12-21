# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_gui_data.py
# ==============================================================================
import dataclasses
import inspect
import re

from numerical_fundamentals import i18n
from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.validation.cases import load_topics
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, ChapterDesign
from numerical_fundamentals.gui.code_notes import TOPIC_CODE, anchor_lines, readable_source
from numerical_fundamentals.gui.localize import collect_keys

def test_every_chapter_is_its_overview():
    """A chapter is its Overview, one dominant laboratory: no theory page and no FEA application page."""
    assert [field.name for field in dataclasses.fields(ChapterDesign)] == ["chapter", "overview"]
    assert set(CHAPTER_DESIGNS) == set(CHAPTERS)
    for chapter, design in CHAPTER_DESIGNS.items():
        assert design.chapter == chapter and design.overview.lab.endswith(".overview")

def test_every_page_has_its_code_and_every_part_its_lines():
    """The Python code button: each page shows its cores, and each part's anchors are in that code (they follow the code)."""
    for name, code in TOPIC_CODE.items():
        source = readable_source(code)
        assert "def " in source and '"""' not in source, name
        assert code.parts, name
        for part in code.parts:
            assert part.name and part.text and part.anchors, (name, part.name)
            for anchor in part.anchors:
                assert anchor_lines(source, anchor), (name, part.name, anchor)

def test_every_validation_topic_keeps_its_core_and_every_lab_has_reading_units():
    from numerical_fundamentals.gui.lab_code import APART_READINGS, CHAPTER_READINGS, READINGS
    topics = {t.name for chapter in CHAPTERS for t in load_topics(chapter)}
    assert topics <= set(TOPIC_CODE)
    assert set(CHAPTER_READINGS) == set(CHAPTERS) and set(APART_READINGS) <= set(CHAPTERS)
    for keys in (*CHAPTER_READINGS.values(), *APART_READINGS.values()):    # a laboratory in a window of its own too
        for key in keys:
            reading = READINGS[key]
            assert reading.code(reading.function).parts, key
            for function in reading.functions:
                code = reading.code(function)
                assert code.functions == (function,)
                source = readable_source(code)
                assert 'def ' in source and '"""' not in source
                for part in code.parts:
                    assert all(anchor_lines(source, anchor) for anchor in part.anchors)

def window_texts() -> dict[str, str]:
    """Every text the window can show, by key: the English ones (catalogs and the defaults of the data) and the Portuguese."""
    texts = dict(i18n.catalog("en"))
    for chapter in CHAPTERS:
        texts |= collect_keys(chapter)
    return texts | {f"pt_BR: {key}": text for key, text in i18n.catalog("pt_BR").items()}

def test_what_the_window_never_says():
    """Three rules of the content: no commercial product is named (a claim about one needs a verifiable reference), the
    structural dynamics book is not named in the window, and no page points at another by its position."""
    refused = re.compile(r"\b(Ansys|Abaqus|Nastran|COMSOL|SolidWorks|Alves|Avelino)\b|\b(page|p.gina) \d", re.IGNORECASE)
    texts = window_texts()
    assert len(texts) > 1400                                                       # every text was collected
    for key, text in texts.items():
        found = refused.search(text)
        assert not found, f"{key}: {found.group()!r}"

def test_the_cores_take_no_arithmetic():
    """IEEE double only: no core has an arithmetic parameter, none imports the removed arithmetic module."""
    for code in TOPIC_CODE.values():
        for function in code.functions:
            assert "arithmetic" not in inspect.signature(function).parameters, function.__name__
            assert "arithmetic" not in inspect.getsource(inspect.getmodule(function))

def test_no_control_characters_in_the_sources():
    """A backslash lost by a shell (\v, \f) turns r"\varphi" into a vertical tab that mathtext cannot read."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]                                   # the repository (tests/numerical/..)
    paths = [path for folder in ("numerical_fundamentals", "fundamentals_ui", "web", "tests") for path in (root / folder).rglob("*.py")]
    assert len(paths) > 80, "the sources were not found: a moved folder would make this test pass without reading"
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert not any(c in text for c in "\x07\x08\x0b\x0c"), path.name
