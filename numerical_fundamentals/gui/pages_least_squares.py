# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_least_squares.py
# ==============================================================================
"""
The page of the Least squares chapter (the app's chapter 3, the book's chapter 4): its Overview, the sentence above the
laboratory least_squares.overview (explorers/least_squares.py) and its optional titles. English defaults of the texts;
the Portuguese is in locales/pt_BR/content_least_squares.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    title="Least squares and orthogonal bases",
    lead="f(x) = x² on [0, 1] against a line g(x) = a + bx: find the line of least error, and see how the basis organizes "
         "the computation.",
    lab="least_squares.overview",
    lab_title="Approximation laboratory")

LEAST_SQUARES = ChapterDesign(4, OVERVIEW)
