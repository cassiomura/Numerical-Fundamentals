# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: chapters.py
# ==============================================================================
"""
The six chapters, in the order of the window: each uses the ones before it (Newton's method solves linear systems,
Gauss points are roots found by Newton, an implicit step is an equation to solve), not the order of the book. A chapter keeps the number it has in the book (Humes et al. 1984) as its key, in the code, in the keys of
its texts and in the name of its folder of cases; the reader sees its label, 1 to 6.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Chapter:
    number: int                 # the chapter of the book: the key of CHAPTER_DESIGNS and of the texts
    folder: str                 # its folder in benchmarks/humes/
    title: str
    label: str                  # what the chapter bar shows before the title

CHAPTERS = {c.number: c for c in (
    Chapter(3, "ch3_linear_systems", "Linear systems", "1"), Chapter(2, "ch2_roots", "Roots of equations", "2"),
    Chapter(4, "ch4_least_squares", "Least squares", "3"), Chapter(5, "ch5_interpolation", "Interpolation", "4"),
    Chapter(6, "ch6_integration", "Numerical integration", "5"), Chapter(7, "ch7_ode", "Ordinary differential equations", "6"))}
