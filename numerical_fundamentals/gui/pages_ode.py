# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: pages_ode.py
# ==============================================================================
"""
The page of the Ordinary differential equations chapter (the app's chapter 6, the book's chapter 7): its Overview, the
sentence above the laboratory ode.overview (explorers/ode.py) and its optional titles. English defaults of the texts;
the Portuguese is in locales/pt_BR/content_ode.json. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import ChapterDesign, Overview

OVERVIEW = Overview(
    lead="y′ = −λy gives the slope at every state; Euler and RK4 build the next values from it, and the step decides what "
         "they do to the solution.",
    lab="ode.overview",
    lab_title="Time evolution laboratory")

ODE = ChapterDesign(7, OVERVIEW)
