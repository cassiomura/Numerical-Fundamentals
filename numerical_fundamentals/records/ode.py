# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: records/ode.py
# ==============================================================================
"""Records of chapter 7: the cores of ode.py run on a case, with the steps, the error against the exact solution and
the absolute stability of the step on y' = lambda y (beyond the book)."""
from collections.abc import Callable

import numpy as np

from numerical_fundamentals import ode
from numerical_fundamentals.problems import ODEProblem
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

COLUMNS = (Column("l", "l"), Column("t", r"t_l"), Column("y", r"y_l"), Column("error", r"\max_i |y_i(t_l) - y_{l,i}|"))
CORES = {"euler": ode.euler, "heun": ode.heun, "runge_kutta4": ode.runge_kutta4}
STAGES = {"euler": 1, "heun": 2, "runge_kutta4": 4}

AMPLIFICATION: dict[str, Callable[[complex], complex]] = {
    "euler": lambda z: 1 + z,
    "heun": lambda z: 1 + z + z * z / 2,
    "runge_kutta4": lambda z: 1 + z + z ** 2 / 2 + z ** 3 / 6 + z ** 4 / 24,
}
AMPLIFICATION_LATEX = {"euler": r"1 + z", "heun": r"1 + z + \frac{z^2}{2}",
                       "runge_kutta4": r"1 + z + \frac{z^2}{2} + \frac{z^3}{6} + \frac{z^4}{24}"}

def right_hand_side(problem: ODEProblem):
    """F(t, y) as a function of a number t and a vector y, the way the cores call it."""
    def F(t, y):
        values = {"t": t, **dict(zip(problem.names, y, strict=True))}
        return np.array([f.value(**values) for f in problem.F])
    return F

def _stability(name: str, problem: ODEProblem, h: float) -> tuple[HypothesisCheck, ...]:
    """|R(h lambda)| <= 1 for every eigenvalue lambda of dF/dy given by the case: otherwise each step multiplies that
    component of the error (and of the solution) by more than 1."""
    if not problem.eigenvalues:
        return ()
    worst = max(abs(AMPLIFICATION[name](h * complex(lam))) for lam in problem.eigenvalues)
    return (HypothesisCheck(rf"\max_\lambda |R(h\lambda)| = {worst:.6g} \leq 1,\quad R(z) = {AMPLIFICATION_LATEX[name]}",
                            "Absolute stability: the step does not amplify the modes of y' = lambda y (beyond the book)",
                            holds=worst <= 1 + 1e-12),)

def _show(y):
    """One equation: the number itself, as the book's tables; a system: the vector."""
    return y[0] if len(y) == 1 else tuple(y)

def march(name: str, problem: ODEProblem, steps: int) -> MethodResult:
    t0, tf = problem.interval
    h = (tf - t0) / steps
    solution = CORES[name](right_hand_side(problem), t0, problem.y0, h, steps)
    rows, errors = [], []
    for l, (t, y) in enumerate(solution):
        error = ""
        if problem.exact is not None:
            error = max(abs(e.value_at(t) - v) for e, v in zip(problem.exact, y, strict=True))
            errors.append(error)
        rows.append((l, t, _show(y), error))
    bounds = ()
    if errors:
        bounds = (ErrorBound("Error at t_F (measured)", r"\max_i |y_i(t_F) - y_{n,i}|", float("inf"), errors[-1]),)
    trajectory = tuple((t, tuple(y)) for t, y in solution)
    return MethodResult(name, _show(solution[-1][1]), IterationTable("Steps", COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=tuple({"row": l, "trajectory": trajectory} for l in range(len(rows))),
                        hypotheses=_stability(name, problem, h), bounds=bounds,
                        function_evaluations=STAGES[name] * steps, errors=tuple(errors))

def euler(problem: ODEProblem, steps: int = 10) -> MethodResult:
    return march("euler", problem, steps)

def heun(problem: ODEProblem, steps: int = 10) -> MethodResult:
    return march("heun", problem, steps)

def runge_kutta4(problem: ODEProblem, steps: int = 10) -> MethodResult:
    return march("runge_kutta4", problem, steps)
