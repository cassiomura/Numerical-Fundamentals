# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: localize.py
# ==============================================================================
"""
The explanations in the language chosen: each piece of data (a chapter, the texts of a page, the parts of the code of a
page) comes back with its texts looked up in i18n by key. The English text stays in the data and is the default, so a
language translates only the keys it has; the formulas have optional keys (a formula is translated only where it has
words in it). Plain data: no Qt here.

Keys (the language catalogs repeat them):
    chapter.<n>.title
    page.<n>.overview.<field>           (title, lead, lab_title, journey)
    page.<n>.<page>.title | question | <section>.<...>
                                        (the pages of a chapter, gui/chapter_pages.py)
    code.topic.<topic>.<i>.name | text  (the parts of the code of a page, gui/code_notes.py)

collect_keys(chapter) runs every function below on the data of a chapter and returns the required keys with their
English text: what a translation of that chapter has to have (tests/test_i18n.py).
"""
from dataclasses import replace

from numerical_fundamentals.chapters import CHAPTERS, Chapter
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, Code, page_texts, walk
from numerical_fundamentals.gui.code_notes import TOPIC_CODE, CodePart, MethodCode
from numerical_fundamentals.i18n import catalog, get_text

_recorded: dict[str, tuple[str, bool]] | None = None        # key: (English text, required)

def _t(key: str, default: str, required: bool = True) -> str:
    """The text of a key; while collect_keys runs, every key asked for is noted with its English text."""
    if _recorded is not None:
        _recorded[key] = (default, required)
    return get_text(key, default)

def chapter_title(chapter: Chapter) -> str:
    return _t(f"chapter.{chapter.number}.title", chapter.title)

def chapter_heading(number: int) -> str:
    chapter = CHAPTERS[number]
    return get_text("chapter.heading", label=chapter.label, title=chapter_title(chapter))

def page_text(key: str, default: str) -> str:
    """A text of the pages of a chapter (gui/chapter_pages.py) in the language chosen."""
    return get_text(key, default)

def code_of(topic: str) -> MethodCode:
    """The code of a page, with the parts described in the language chosen."""
    code = TOPIC_CODE[topic]
    parts = tuple(CodePart(p.anchors, _t(f"code.topic.{topic}.{i}.name", p.name), _t(f"code.topic.{topic}.{i}.text", p.text))
                  for i, p in enumerate(code.parts))
    return replace(code, parts=parts)

def collect_keys(chapter: int, required: bool = True) -> dict[str, str]:
    """The keys of a chapter with their English text: the required ones (the prose, which a translation has to have) or,
    with required=False, the optional ones (the formulas, translated only where they have words)."""
    global _recorded
    _recorded = {}
    try:
        chapter_title(CHAPTERS[chapter])
        from numerical_fundamentals.gui.lab_code import APART_READINGS, CHAPTER_READINGS, READINGS
        for key in CHAPTER_READINGS[chapter] + APART_READINGS.get(chapter, ()):
            reading = READINGS[key]
            code_of(reading.topic)
            for field in ("title", "note", "reference"):
                _t(f"reading.{key}.{field}", catalog("en")[f"reading.{key}.{field}"])
        design = CHAPTER_DESIGNS[chapter]
        for page in design.pages:
            for section in page.sections:
                for block, _prefix in walk(section.blocks, ""):
                    if isinstance(block, Code):
                        code_of(block.topic)
        _recorded.update(page_texts(design))
        return {key: text for key, (text, needed) in _recorded.items() if needed == required}
    finally:
        _recorded = None
