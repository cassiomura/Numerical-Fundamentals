# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_interpolation.py
# ==============================================================================
"""
The page of the Interpolation chapter (the app's chapter 4, the book's chapter 5): its Overview, the sentence above the
laboratory interpolation.overview (explorers/interpolation.py) and its optional titles. English defaults of the texts;
the Portuguese is in locales/pt_BR/content_interpolation.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    lead="Runge's function, known at a few nodes: every construction passes through the same values, and what happens "
         "between them depends on where the nodes are, on building in pieces and on knowing the slopes.",
    lab="interpolation.overview",
    lab_title="Interpolation laboratory")

INTERPOLATION = ChapterDesign(5, OVERVIEW)
