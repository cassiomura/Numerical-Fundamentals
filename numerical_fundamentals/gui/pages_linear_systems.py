# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_linear_systems.py
# ==============================================================================
"""
The page of the Linear systems chapter (the app's chapter 1, the book's chapter 3): its Overview, the sentence above the
laboratory linear.overview (explorers/linear_systems.py) and its optional titles. English defaults of the texts; the
Portuguese is in locales/pt_BR/content_linear_systems.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    lead="A x = b in its smallest form, two equations and two unknowns: enough to see elimination, factors that are "
         "reused, and a solution that small changes in the data can move.",
    lab="linear.overview",
    lab_title="Linear systems laboratory")

LINEAR_SYSTEMS = ChapterDesign(3, OVERVIEW)
