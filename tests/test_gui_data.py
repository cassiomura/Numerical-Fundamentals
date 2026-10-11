# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_gui_data.py
# ==============================================================================
import inspect

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.validation.cases import load_topics
from numerical_fundamentals.gui import chapter_pages as cp
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.code_notes import TOPIC_CODE, anchor_lines, readable_source

def test_every_chapter_says_where_the_story_goes_next():
    """The story of the mathematics: a redesigned chapter says it in a "bridge" aside of one of its pages."""
    for design in CHAPTER_DESIGNS.values():
        bridges = [block for page in design.pages for section in page.sections for block in section.blocks
                   if getattr(block, "kind", "") == "bridge"]
        assert bridges, design.chapter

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

def test_every_topic_has_its_code_and_every_code_is_shown_by_a_page():
    """A topic's page opens its code; a page that is not a topic's (a finite element application page) may have its own."""
    topics = {t.name for chapter in CHAPTERS for t in load_topics(chapter)}
    shown = {block.topic for design in CHAPTER_DESIGNS.values() for page in design.pages for section in page.sections
             for block, _prefix in cp.walk(section.blocks, "") if isinstance(block, cp.Code)}
    assert topics <= set(TOPIC_CODE) and set(TOPIC_CODE) == shown
    assert shown - topics == {"dynamics"}

def test_the_cores_take_no_arithmetic():
    """IEEE double only: no core has an arithmetic parameter, none imports the removed arithmetic module."""
    for code in TOPIC_CODE.values():
        for function in code.functions:
            assert "arithmetic" not in inspect.signature(function).parameters, function.__name__
            assert "arithmetic" not in inspect.getsource(inspect.getmodule(function))

def test_no_control_characters_in_the_sources():
    """A backslash lost by a shell (\v, \f) turns r"\varphi" into a vertical tab that mathtext cannot read."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for path in list((root / "numerical_fundamentals").rglob("*.py")) + list((root / "tests").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert not any(c in text for c in "\x07\x08\x0b\x0c"), path.name
