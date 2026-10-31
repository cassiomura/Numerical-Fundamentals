# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: explorers
# ==============================================================================
"""
The interactive views, without Qt (the window adds the controls and the mouse): LABS, the laboratories of the
chapters (explorers/lab.py, gui/lab_views.py), by key "<chapter's subject>.<name>": the Overview's lab and the
experiments of its fundamentals pages.
"""
from numerical_fundamentals.explorers import (integration, interpolation, least_squares, least_squares_pages, linear_systems,
                                               linear_systems_cg, linear_systems_fill, linear_systems_pages, ode, ode_pages, roots)
from numerical_fundamentals.explorers.lab import Lab

LABS = {
    "linear.overview": linear_systems.SystemsLab,
    "linear.pivoting": linear_systems_pages.PivotingLab,
    "linear.cholesky": linear_systems_pages.CholeskyLab,
    "linear.sensitivity": linear_systems_pages.SensitivityLab,
    "linear.hilbert": linear_systems_pages.HilbertLab,
    "linear.fill_in": linear_systems_fill.FillInLab,
    "linear.cg": linear_systems_cg.ConjugateGradientLab,
    "roots.overview": roots.RootsLab,
    "roots.fixed_point": roots.FixedPointLab,
    "roots.newton": roots.NewtonLab,
    "least_squares.overview": least_squares.ApproximationLab,
    "least_squares.fitting": least_squares_pages.FitLab,
    "least_squares.sampling": least_squares_pages.SamplingLab,
    "least_squares.coupling": least_squares_pages.CouplingLab,
    "least_squares.enlarge": least_squares_pages.EnlargeLab,
    "interpolation.overview": interpolation.InterpolationLab,
    "interpolation.basis": interpolation.BasisLab,
    "interpolation.shape": interpolation.ShapeLab,
    "interpolation.reliability": interpolation.ReliabilityLab,
    "interpolation.hermite": interpolation.HermiteLab,
    "integration.overview": integration.QuadratureLab,
    "integration.composite": integration.CompositeLab,
    "integration.gauss_rule": integration.GaussRuleLab,
    "integration.exactness": integration.ExactnessLab,
    "integration.legendre": integration.LegendreLab,
    "ode.overview": ode.EvolutionLab,
    "ode.refinement": ode_pages.RefinementLab,
    "ode.slopes": ode_pages.StepLab,
    "ode.order": ode_pages.OrderLab,
    "ode.stability": ode_pages.StabilityLab,
}

def lab_for(key: str) -> Lab:
    """A new laboratory (its texts in the language chosen)."""
    return LABS[key]()
