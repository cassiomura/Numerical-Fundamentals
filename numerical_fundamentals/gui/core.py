# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                               Title: core.py
# ==============================================================================
"""
The Overview card of each chapter not yet redesigned (a redesigned chapter has its
pages in gui/chapter_pages.py instead): one block per topic, in the order of
chapter.toml (a headline, why the topic exists, its idea told as its picture
shows it, a formula that completes the picture's own), where the chapter is at work inside a finite element solver
(in general terms), and the bridge to Quarteroni, Numerical Models for
Differential Problems. Plain data: no Qt here.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class CoreItem:
    topic: str                     # topic name of the same chapter (chapter.toml): its picture stands beside the text
    title: str                     # the idea as a headline
    goal: str                      # why the topic exists: the problem it solves, in one sentence
    formulas: tuple[str, ...]      # full mathtext strings, completing the picture's own formula
    text: str                      # the idea in plain words, told as the picture shows it
    leads_to: str = ""             # what this topic leads to: the next step of the story (CLAUDE.md, "The north")

@dataclass(frozen=True)
class CoreCard:
    chapter: int
    title: str
    items: tuple[CoreItem, ...]
    cae: tuple[str, ...]           # "In a finite element solver": where the chapter is at work, in general terms
    bridge: tuple[str, ...]        # "Next in Quarteroni"
    notes: tuple[tuple[str, tuple[str, ...]], ...] = ()   # extra asides before "In a finite element solver": (title, paragraphs)

CORE_CARDS: dict[int, CoreCard] = {}        # every chapter is redesigned: none is left
