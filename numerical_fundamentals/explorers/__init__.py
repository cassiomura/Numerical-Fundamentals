# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: explorers
# ==============================================================================
"""
The interactive views, without Qt (the window adds the controls and the mouse). Two kinds:

- EXPLORATIONS: one Exploration per topic of a chapter not yet redesigned, built from the example open
  (gui/explorer_views.py); a topic's variants share its view when they share its method.
- LABS: the laboratories of a redesigned chapter (explorers/lab.py, gui/lab_views.py), by key
  "<chapter folder's subject>.<name>": the Overview's lab and the experiments of its fundamentals and FEA pages.
"""
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers import (integration, integration_fea, interpolation, interpolation_fea, least_squares,
                                               linear_systems, ode, roots, roots_fea)
from numerical_fundamentals.explorers.base import Exploration
from numerical_fundamentals.explorers.lab import Lab

EXPLORATIONS = {
    "lu_factorization": lambda case: (linear_systems.EliminationExploration(case) if case.method == "gaussian_elimination"
                                      else linear_systems.LUExploration(case)),
    "cholesky": linear_systems.CholeskyExploration,
    "conditioning": linear_systems.ConditioningExploration,
    "discrete": least_squares.DiscreteExploration,
    "continuous": lambda case: least_squares.ContinuousExploration(case),
    "orthogonal_basis": lambda case: least_squares.ContinuousExploration(case, orthogonal=True),
    "euler": ode.MarchExploration,
    "runge_kutta": ode.MarchExploration,
}

LABS = {
    "roots.overview": roots.RootsLab,
    "roots.fixed_point": roots.FixedPointLab,
    "roots.newton": roots.NewtonLab,
    "roots.truss": roots_fea.TrussLab,
    "interpolation.overview": interpolation.InterpolationLab,
    "interpolation.basis": interpolation.BasisLab,
    "interpolation.shape": interpolation.ShapeLab,
    "interpolation.reliability": interpolation.ReliabilityLab,
    "interpolation.hermite": interpolation.HermiteLab,
    "interpolation.bar": interpolation_fea.BarLab,
    "interpolation.beam": interpolation_fea.BeamLab,
    "integration.overview": integration.QuadratureLab,
    "integration.composite": integration.CompositeLab,
    "integration.gauss_rule": integration.GaussRuleLab,
    "integration.exactness": integration.ExactnessLab,
    "integration.legendre": integration.LegendreLab,
    "integration.element": integration_fea.ElementLab,
}

def lab_for(key: str) -> Lab:
    """A new laboratory (its texts in the language chosen)."""
    return LABS[key]()

def exploration_for(topic: str, case: Case) -> Exploration | None:
    """The interactive view of a topic's example, or None when the topic has none yet."""
    build = EXPLORATIONS.get(topic)
    return build(case) if build is not None else None
