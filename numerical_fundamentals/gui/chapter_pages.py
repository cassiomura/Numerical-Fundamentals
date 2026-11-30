# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: chapter_pages.py
# ==============================================================================
"""
The page of each chapter as data, without Qt: a ChapterDesign holds the chapter's Overview, the one sentence above its
dominant laboratory, that laboratory's key and its optional titles. The six are declared in gui/pages_<subject>.py and
registered in CHAPTER_DESIGNS by chapter key. page_texts lists the texts of an Overview by their stable keys
(page.<n>.overview.<field>) for the translation. The small real-Python readings of a laboratory live in
gui/lab_code.py; the validation topics are separate data.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Overview:
    lead: str                          # the one sentence above the laboratory: the problem of the chapter
    lab: str                           # the key of the dominant laboratory
    lab_title: str                     # "" when the laboratory needs no title (its own controls say what it is)
    title: str = ""                    # the Overview's own title when it says more than the chapter's name

@dataclass(frozen=True)
class ChapterDesign:
    chapter: int
    overview: Overview

def page_texts(design: ChapterDesign) -> dict[str, str]:
    """{key: English text} of every text of the chapter's Overview."""
    base = f"page.{design.chapter}.overview"
    return {f"{base}.{name}": getattr(design.overview, name) for name in ("title", "lead", "lab_title")
            if getattr(design.overview, name)}

def _design_registry() -> dict[int, ChapterDesign]:
    from numerical_fundamentals.gui.pages_integration import INTEGRATION
    from numerical_fundamentals.gui.pages_interpolation import INTERPOLATION
    from numerical_fundamentals.gui.pages_least_squares import LEAST_SQUARES
    from numerical_fundamentals.gui.pages_linear_systems import LINEAR_SYSTEMS
    from numerical_fundamentals.gui.pages_ode import ODE
    from numerical_fundamentals.gui.pages_roots import ROOTS
    return {design.chapter: design for design in (LINEAR_SYSTEMS, ROOTS, LEAST_SQUARES, INTERPOLATION, INTEGRATION, ODE)}

CHAPTER_DESIGNS: dict[int, ChapterDesign] = _design_registry()
