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
                                               least_squares_fea, least_squares_pages, linear_systems, linear_systems_fea,
                                               linear_systems_pages, ode, ode_fea, ode_pages, roots, roots_fea)
from numerical_fundamentals.explorers.base import Exploration
from numerical_fundamentals.explorers.lab import Lab

EXPLORATIONS: dict = {}                    # every chapter is redesigned: none is left

LABS = {
    "linear.overview": linear_systems.SystemsLab,
    "linear.pivoting": linear_systems_pages.PivotingLab,
    "linear.cholesky": linear_systems_pages.CholeskyLab,
    "linear.sensitivity": linear_systems_pages.SensitivityLab,
    "linear.hilbert": linear_systems_pages.HilbertLab,
    "linear.bar": linear_systems_fea.BarLab,
    "roots.overview": roots.RootsLab,
    "roots.fixed_point": roots.FixedPointLab,
    "roots.newton": roots.NewtonLab,
    "roots.truss": roots_fea.TrussLab,
    "least_squares.overview": least_squares.ApproximationLab,
    "least_squares.fitting": least_squares_pages.FitLab,
    "least_squares.sampling": least_squares_pages.SamplingLab,
    "least_squares.coupling": least_squares_pages.CouplingLab,
    "least_squares.enlarge": least_squares_pages.EnlargeLab,
    "least_squares.recovery": least_squares_fea.RecoveryLab,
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
    "ode.overview": ode.EvolutionLab,
    "ode.refinement": ode_pages.RefinementLab,
    "ode.slopes": ode_pages.StepLab,
    "ode.order": ode_pages.OrderLab,
    "ode.stability": ode_pages.StabilityLab,
    "ode.oscillator": ode_fea.OscillatorLab,
}

def lab_for(key: str) -> Lab:
    """A new laboratory (its texts in the language chosen)."""
    return LABS[key]()

def exploration_for(topic: str, case: Case) -> Exploration | None:
    """The interactive view of a topic's example, or None when the topic has none yet."""
    build = EXPLORATIONS.get(topic)
    return build(case) if build is not None else None
