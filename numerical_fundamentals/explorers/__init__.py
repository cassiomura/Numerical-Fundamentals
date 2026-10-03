# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: explorers
# ==============================================================================
"""
The interactive views of the topics, without Qt (the window adds the controls
and the mouse: gui/explorer_views.py). One Exploration per topic, built from the
example open; a topic's variants share its view when they share its method.
"""
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers import (floating_point, integration, interpolation, least_squares, linear_systems,
                                               ode, roots)
from numerical_fundamentals.explorers.base import Exploration

EXPLORATIONS = {
    "fixed_point": roots.FixedPointExploration,
    "newton": roots.NewtonExploration,
    "newton_system": roots.NewtonSystemExploration,
    "trapezoids": lambda case: integration.PanelExploration(case, degree=1),
    "simpson": lambda case: integration.PanelExploration(case, degree=2),
    "gauss_legendre": integration.GaussExploration,
    "lu_factorization": lambda case: (linear_systems.EliminationExploration(case) if case.method == "gaussian_elimination"
                                      else linear_systems.LUExploration(case)),
    "cholesky": linear_systems.CholeskyExploration,
    "conditioning": linear_systems.ConditioningExploration,
    "discrete": least_squares.DiscreteExploration,
    "continuous": lambda case: least_squares.ContinuousExploration(case),
    "orthogonal_basis": lambda case: least_squares.ContinuousExploration(case, orthogonal=True),
    "polynomial": interpolation.PolynomialExploration,
    "interpolation_error": interpolation.InterpolationErrorExploration,
    "hermite": interpolation.HermiteExploration,
    "euler": ode.MarchExploration,
    "runge_kutta": ode.MarchExploration,
    "representation": floating_point.RepresentationExploration,
    "cancellation": floating_point.CancellationExploration,
}

def exploration_for(topic: str, case: Case) -> Exploration | None:
    """The interactive view of a topic's example, or None when the topic has none yet."""
    build = EXPLORATIONS.get(topic)
    return build(case) if build is not None else None
