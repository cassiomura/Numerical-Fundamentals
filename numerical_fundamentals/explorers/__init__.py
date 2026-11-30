# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: explorers
# ==============================================================================
"""
The interactive views, without Qt (the window adds the controls and the mouse): LABS, the laboratories of the
chapters (explorers/lab.py, gui/lab_views.py), by key "<chapter's subject>.<name>": the Overview's lab of each chapter
and the two laboratories that open in a window of their own (gui/lab_code.APART).
"""
from numerical_fundamentals.explorers import (integration, interpolation, least_squares, linear_systems, linear_systems_cg,
                                               linear_systems_fill, ode, roots)
from numerical_fundamentals.explorers.lab import Lab

LABS = {
    "linear.overview": linear_systems.SystemsLab,
    "linear.fill_in": linear_systems_fill.FillInLab,
    "linear.cg": linear_systems_cg.ConjugateGradientLab,
    "roots.overview": roots.RootsLab,
    "least_squares.overview": least_squares.ApproximationLab,
    "interpolation.overview": interpolation.InterpolationLab,
    "integration.overview": integration.QuadratureLab,
    "ode.overview": ode.EvolutionLab,
}

def lab_for(key: str) -> Lab:
    """A new laboratory (its texts in the language chosen)."""
    return LABS[key]()
