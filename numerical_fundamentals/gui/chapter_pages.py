# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: chapter_pages.py
# ==============================================================================
"""
The pages of a redesigned chapter (master directive, sections 2 to 7), as plain data: no Qt here.

A ChapterDesign has an Overview (title, one sentence of purpose, the dominant lab with its question, a short context,
one card per fundamentals page, a line to the FEA page) and its Pages: two or three fundamentals, then the
"FEA application" page. A Page is a header (overline, title, question) and Sections. A fundamentals page reads
observe -> experiment -> explain, short enough for the whole chapter to take a professional 5 to 10 minutes; every
application to finite elements lives on the FEA page. Sections are made of Blocks:

    Prose(id, text)            a paragraph (gui/prose.py typesets x_n, h^(n+1), f', x-bar)
    Bullets(id, items)         a short list
    Formula(latex, id)         a display formula (mathtext); an id only when it has words to translate
    Lab(key)                   a laboratory of explorers.LABS, shown by gui/lab_views.LabView
    Code(topic)                a button that opens the readable cores of gui/code_notes.TOPIC_CODE in the Details panel
    Chain(id, steps)           a process drawn as steps joined by arrows
    Expandable(id, title, ..)  a closed section of specialist details, opened on demand
    Aside(id, kind, title, ..) a marked block: "fea" (the link to finite elements), "caution", "bridge" (another chapter)

Every text has a stable key, page.<chapter>.<page>.<section id>.<block id>[.<i>], whose English default lives here
(gui/localize.py looks it up in the language chosen and collect_keys lists it for the translations). Ids are short
words, never positions, so inserting a block never shifts another block's translation.

How a chapter plugs in: write its design (gui/pages_<chapter>.py), register it in CHAPTER_DESIGNS, give its labs to
explorers.LABS and its topic code to code_notes.TOPIC_CODE. The window (gui/main_window.py) then shows the new
Overview, the sidebar with "Fundamentals" and "FEA application", and these pages; a chapter not registered keeps its
older pages.
"""
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Prose:
    id: str
    text: str

@dataclass(frozen=True)
class Bullets:
    id: str
    items: tuple[str, ...]

@dataclass(frozen=True)
class Formula:
    latex: str
    id: str = ""                       # only for a formula with words in it (\mathrm{...}) to translate

@dataclass(frozen=True)
class Lab:
    key: str
    title: str = ""
    id: str = ""                       # needed when the lab has a title

@dataclass(frozen=True)
class Code:
    topic: str

@dataclass(frozen=True)
class Chain:
    id: str
    steps: tuple[str, ...]

@dataclass(frozen=True)
class Expandable:
    id: str
    title: str
    blocks: tuple

@dataclass(frozen=True)
class Aside:
    id: str
    kind: str                          # "fea", "caution" or "bridge"
    title: str
    blocks: tuple

@dataclass(frozen=True)
class Section:
    id: str
    step: str                          # "observe", "experiment", "explain" (an overline), or "" (the FEA page)
    title: str
    blocks: tuple

@dataclass(frozen=True)
class Page:
    name: str                          # a topic name of chapter.toml, or "fea"
    title: str
    question: str                      # the question the page answers, under its title
    sections: tuple[Section, ...]
    icon: str = ""

@dataclass(frozen=True)
class Card:
    page: str
    icon: str
    title: str
    text: str

@dataclass(frozen=True)
class Overview:
    lead: str                          # one or two sentences of purpose, under the title
    lab: str                           # the key of the dominant laboratory
    lab_title: str                     # "" when the laboratory needs no title (its own controls say what it is)
    lab_question: str
    cards: tuple[Card, ...]
    fea: str                           # the line that leads to the FEA page
    title: str = ""                    # the Overview's own title when it says more than the chapter's name

@dataclass(frozen=True)
class ChapterDesign:
    chapter: int
    overview: Overview
    pages: tuple[Page, ...] = field(default=())

    def page(self, name: str) -> Page:
        return next(page for page in self.pages if page.name == name)

    @property
    def fundamentals(self) -> tuple[Page, ...]:
        return tuple(page for page in self.pages if page.name != FEA)

FEA = "fea"

def walk(blocks: tuple, prefix: str):
    """Every block with the key prefix of its texts, nested blocks included (their prefix grows by the parent's id)."""
    for block in blocks:
        yield block, prefix
        if isinstance(block, (Expandable, Aside)):
            yield from walk(block.blocks, f"{prefix}.{block.id}")

def page_texts(design: ChapterDesign) -> dict[str, tuple[str, bool]]:
    """{key: (English text, required)} of every text of the chapter's pages: required prose, optional formulas."""
    n = design.chapter
    texts: dict[str, tuple[str, bool]] = {}

    def add(key: str, text: str, required: bool = True) -> None:
        if key in texts:
            raise ValueError(f"two texts share the key {key}")
        texts[key] = (text, required)

    overview = design.overview
    base = f"page.{n}.overview"
    for name in ("title", "lead", "lab_title", "lab_question", "fea"):
        if getattr(overview, name):
            add(f"{base}.{name}", getattr(overview, name))
    for card in overview.cards:
        add(f"{base}.card.{card.page}.title", card.title)
        add(f"{base}.card.{card.page}.text", card.text)
    for page in design.pages:
        prefix = f"page.{n}.{page.name}"
        add(f"{prefix}.title", page.title)
        add(f"{prefix}.question", page.question)
        for section in page.sections:
            key = f"{prefix}.{section.id}"
            add(f"{key}.title", section.title)
            for block, inner in walk(section.blocks, key):
                if isinstance(block, Prose):
                    add(f"{inner}.{block.id}", block.text)
                elif isinstance(block, Bullets):
                    for i, item in enumerate(block.items):
                        add(f"{inner}.{block.id}.{i}", item)
                elif isinstance(block, Chain):
                    for i, step in enumerate(block.steps):
                        add(f"{inner}.{block.id}.{i}", step)
                elif isinstance(block, (Expandable, Aside)):
                    add(f"{inner}.{block.id}.title", block.title)
                elif isinstance(block, Formula) and block.id:
                    add(f"{inner}.{block.id}", block.latex, required=False)
                elif isinstance(block, Lab) and block.title:
                    add(f"{inner}.{block.id}", block.title)
    return texts

def _design_registry() -> dict[int, ChapterDesign]:
    from numerical_fundamentals.gui.pages_integration import INTEGRATION
    from numerical_fundamentals.gui.pages_interpolation import INTERPOLATION
    from numerical_fundamentals.gui.pages_least_squares import LEAST_SQUARES
    from numerical_fundamentals.gui.pages_linear_systems import LINEAR_SYSTEMS
    from numerical_fundamentals.gui.pages_ode import ODE
    from numerical_fundamentals.gui.pages_roots import ROOTS
    return {design.chapter: design for design in (LINEAR_SYSTEMS, ROOTS, LEAST_SQUARES, INTERPOLATION, INTEGRATION, ODE)}

CHAPTER_DESIGNS: dict[int, ChapterDesign] = _design_registry()
