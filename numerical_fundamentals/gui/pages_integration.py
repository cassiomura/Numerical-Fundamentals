# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_integration.py
# ==============================================================================
"""
The page of the Numerical integration chapter (the app's chapter 5, the book's chapter 6): its Overview, the sentence
above the laboratory integration.overview (explorers/integration.py) and its optional titles. English defaults of the
texts; the Portuguese is in locales/pt_BR/content_integration.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    lead="An integral computed from a few values of the function, I ≈ Σ W_i f(x_i): three rules with the same number of "
         "points, and how their errors fall as the points grow.",
    lab="integration.overview",
    lab_title="Quadrature laboratory")

INTEGRATION = ChapterDesign(6, OVERVIEW)
