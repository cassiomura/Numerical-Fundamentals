# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: localize.py
# ==============================================================================
"""
The explanations in the language chosen: each piece of data (a chapter, a topic, a case and its note, an Overview
card, a theory, an equation, the parts of a method's code) comes back with its texts looked up in i18n by key. The
English text stays in the data and is the default, so a language translates only the keys it has; the formulas have
optional keys (a formula is translated only where it has words in it). Plain data: no Qt here.

Keys (the language catalogs repeat them):
    chapter.<n>.title
    topic.<n>.<topic>.title | principle
    case.<case>.title | source | note.summary | note.details.<i>
    core.<n>.<topic>.title | goal | text | leads_to | formula.<i>      core.<n>.cae.<i> | bridge.<i> | note.<j>.title | note.<j>.<i>
    theory.<key>.title | summary | source | step.<i>.heading | step.<i>.formula.<j>
    equation.<key>.explanation | latex
    method.<method>                                                    code.<method | topic.<topic>>.<i>.name | text
    compare.<n>.robustness.<i>.title    (read by analysis.py, which builds the Compare views)
    page.<n>.overview.<field> | card.<page>.title | text       page.<n>.<page>.title | question | <section>.<...>
                                        (the pages of a redesigned chapter, gui/chapter_pages.py)

collect_keys(chapter) runs every function below on the data of a chapter and returns the required keys with their
English text: what a translation of that chapter has to have (tests/test_i18n.py).
"""
from dataclasses import replace

from numerical_fundamentals.analysis import METHOD_TITLES
from numerical_fundamentals.cases import CHAPTERS, Case, CaseNote, Chapter, Topic, load_cases, load_topics, read_chapter
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS, page_texts
from numerical_fundamentals.gui.code_notes import METHOD_CODE, TOPIC_CODE, CodePart, MethodCode
from numerical_fundamentals.gui.core import CORE_CARDS, CoreCard, CoreItem
from numerical_fundamentals.gui.equations import Equation, method_equations, problem_equations, result_equations
from numerical_fundamentals.gui.theory import THEORIES, Theory, TheoryStep
from numerical_fundamentals.i18n import get_text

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

def topic_of(chapter: int, topic: Topic) -> Topic:
    return replace(topic, title=_t(f"topic.{chapter}.{topic.name}.title", topic.title),
                   principle=_t(f"topic.{chapter}.{topic.name}.principle", topic.principle))

def case_title(case: Case) -> str:
    return _t(f"case.{case.name}.title", case.title)

def case_source(case: Case) -> str | None:
    return None if case.source is None else _t(f"case.{case.name}.source", case.source)

def note_of(case: Case) -> CaseNote:
    note = case.note
    return CaseNote(note.kind, _t(f"case.{case.name}.note.summary", note.summary),
                    tuple(_t(f"case.{case.name}.note.details.{i}", text) for i, text in enumerate(note.details)))

def method_title(method: str) -> str:
    return _t(f"method.{method}", METHOD_TITLES[method])

def core_item_of(chapter: int, item: CoreItem) -> CoreItem:
    key = f"core.{chapter}.{item.topic}"
    return replace(item, title=_t(f"{key}.title", item.title), goal=_t(f"{key}.goal", item.goal), text=_t(f"{key}.text", item.text),
                   leads_to=_t(f"{key}.leads_to", item.leads_to) if item.leads_to else "",
                   formulas=tuple(_t(f"{key}.formula.{i}", f, required=False) for i, f in enumerate(item.formulas)))

def core_card_of(card: CoreCard) -> CoreCard:
    n = card.chapter
    return replace(card, title=chapter_title(CHAPTERS[n]),
                   items=tuple(core_item_of(n, item) for item in card.items),
                   cae=tuple(_t(f"core.{n}.cae.{i}", text) for i, text in enumerate(card.cae)),
                   bridge=tuple(_t(f"core.{n}.bridge.{i}", text) for i, text in enumerate(card.bridge)),
                   notes=tuple((_t(f"core.{n}.note.{j}.title", title), tuple(_t(f"core.{n}.note.{j}.{i}", text) for i, text in enumerate(texts)))
                               for j, (title, texts) in enumerate(card.notes)))

def theory_of(key: str) -> Theory:
    theory = THEORIES[key]
    steps = tuple(TheoryStep(_t(f"theory.{key}.step.{i}.heading", s.heading),
                             tuple(_t(f"theory.{key}.step.{i}.formula.{j}", f, required=False) for j, f in enumerate(s.formulas)))
                  for i, s in enumerate(theory.steps))
    return Theory(_t(f"theory.{key}.title", theory.title), _t(f"theory.{key}.summary", theory.summary), steps,
                  _t(f"theory.{key}.source", theory.source))

def equation_of(equation: Equation) -> Equation:
    key = f"equation.{equation.key}"
    return replace(equation, latex=_t(f"{key}.latex", equation.latex, required=False),
                   explanation=_t(f"{key}.explanation", equation.explanation))

def page_text(key: str, default: str) -> str:
    """A text of the pages of a redesigned chapter (gui/chapter_pages.py) in the language chosen."""
    return get_text(key, default)

def code_of(method: str, topic: str | None = None) -> MethodCode:
    """The code of a topic (when the topic has its own) or of a method, with the parts described in the language."""
    scope, code = (f"topic.{topic}", TOPIC_CODE[topic]) if topic in TOPIC_CODE else (method, METHOD_CODE[method])
    parts = tuple(CodePart(p.anchors, _t(f"code.{scope}.{i}.name", p.name), _t(f"code.{scope}.{i}.text", p.text))
                  for i, p in enumerate(code.parts))
    return replace(code, parts=parts)

def collect_keys(chapter: int, required: bool = True) -> dict[str, str]:
    """The keys of a chapter with their English text: the required ones (the prose, which a translation has to have) or,
    with required=False, the optional ones (the formulas, translated only where they have words)."""
    global _recorded
    _recorded = {}
    try:
        cases = load_cases(chapter)
        chapter_title(CHAPTERS[chapter])
        for topic in load_topics(chapter, cases=cases):
            topic_of(chapter, topic)
        for case in cases:
            case_title(case)
            case_source(case)
            note_of(case)
            method_title(case.method)
            for equation in method_equations(case.method) + result_equations(case.method) + problem_equations(case):
                theory_of(equation.key)
                equation_of(equation)
            code_of(case.method)
        for topic in load_topics(chapter, cases=cases):
            if topic.name in TOPIC_CODE:
                code_of(cases[0].method, topic.name)
        if chapter in CORE_CARDS:
            core_card_of(CORE_CARDS[chapter])
        if chapter in CHAPTER_DESIGNS:
            _recorded.update(page_texts(CHAPTER_DESIGNS[chapter]))
        for index, item in enumerate(read_chapter(chapter).get("compare", {}).get("robustness", ())):
            _recorded[f"compare.{chapter}.robustness.{index}.title"] = (item["title"], True)
        return {key: text for key, (text, needed) in _recorded.items() if needed == required}
    finally:
        _recorded = None
