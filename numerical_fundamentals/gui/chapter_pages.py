# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: chapter_pages.py
# ==============================================================================
"""
Chapter documents as data, without Qt. The registered ChapterDesign contains an
Overview and only the optional FEA application page. _design_registry filters the
historical theory declarations kept in pages_<subject>.py, and omits their journey
footer; they have no public window route. Validation topics remain separate data.

A Page has a header and Sections of Prose, Bullets, Formula, Lab, Code, Chain,
Expandable, Aside, Arrival, RuleStudy and CaseTable blocks (the last two are filled by a bridge from the
product window: cae_fundamentals/shell/bridges.py). Stable text keys use named block ids (never positions),
except for numbered items within lists and code parts. page_texts enumerates the
registered document text for localization. The Overview experiment's small real
Python reading units live in gui/lab_code.py, not in separate theory pages.
"""
from dataclasses import dataclass, field, replace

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
class Arrival:
    id: str                            # where a bridge from a real case lands (the case, its rule, its points and weights)

@dataclass(frozen=True)
class RuleStudy:
    id: str                            # the integration-order study of the case's element (Alves Filho 6.4), computed

@dataclass(frozen=True)
class CaseTable:
    id: str                            # the fixed cases with Gauss-Legendre points, each a bridge back to its case

@dataclass(frozen=True)
class Section:
    id: str
    step: str                          # "observe", "experiment", "explain" (an overline), or "" (the FEA page)
    title: str
    blocks: tuple

@dataclass(frozen=True)
class Page:
    name: str                          # registered pages contain only the optional "fea"
    title: str
    question: str                      # the question the page answers, under its title
    sections: tuple[Section, ...]
    icon: str = ""

@dataclass(frozen=True)
class Overview:
    lead: str                          # the one sentence above the laboratory: the problem of the chapter
    lab: str                           # the key of the dominant laboratory
    lab_title: str                     # "" when the laboratory needs no title (its own controls say what it is)
    journey: str                       # legacy declaration; omitted from the registered design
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
        """Legacy data helper; registered designs have no theory subpages."""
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
    for name in ("title", "lead", "lab_title", "journey", "fea"):
        if getattr(overview, name):
            add(f"{base}.{name}", getattr(overview, name))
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
    return {design.chapter: replace(design, pages=(design.page(FEA),),
                                    overview=replace(design.overview, journey="", fea=""))
            for design in (LINEAR_SYSTEMS, ROOTS, LEAST_SQUARES, INTERPOLATION, INTEGRATION, ODE)}

CHAPTER_DESIGNS: dict[int, ChapterDesign] = _design_registry()
