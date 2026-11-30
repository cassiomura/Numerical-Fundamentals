# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: pages_roots.py
# ==============================================================================
"""
The page of the Roots of equations chapter (the app's chapter 2, the book's chapter 2): its Overview, the sentence above
the laboratory roots.overview (explorers/roots.py) and its optional titles. English defaults of the texts; the
Portuguese is in locales/pt_BR/content_roots.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    lead="x³ − 2x − 5 = 0 has one real root, r ≈ 2.0946. Two methods approach it by turning each guess into the next one.",
    lab="roots.overview",
    lab_title="")

ROOTS = ChapterDesign(2, OVERVIEW)
