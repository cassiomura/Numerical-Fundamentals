# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: convergence.py
# ==============================================================================
"""
Measured convergence: errors of the iterates and the observed order p from
e_{n+1} ~ C e_n^p, that is p ~ ln(e_{n+1}/e_n) / ln(e_n/e_{n-1}).
"""
import math

def errors(iterates, exact: float) -> list[float]:
    return [abs(float(x) - exact) for x in iterates]

def observed_orders(errs: list[float]) -> list[float]:
    orders = []
    for e0, e1, e2 in zip(errs, errs[1:], errs[2:], strict=False):
        if e0 > 0 and e1 > 0 and e2 > 0 and e1 != e0:
            orders.append(math.log(e2 / e1) / math.log(e1 / e0))
    return orders

def observed_order(errs: list[float], floor: float = 1e-12) -> float | None:
    """The last estimate computed from errors above `floor` (below it round-off dominates); None if too few, or if
    the errors do not decrease all along (the ratio formula assumes e_{n+1} < e_n; bisection's error goes up and down)."""
    usable = [e for e in errs if e > floor]
    if len(usable) < 3 or any(later >= earlier for earlier, later in zip(usable, usable[1:], strict=False)):
        return None
    return observed_orders(usable)[-1]

# iterates a method is given rather than computes (x0; x0 and x1 for the secant): left out of the observed order
STARTING_POINTS = {"fixed_point": 1, "fixed_point_prescribed_precision": 1, "newton": 1, "secant": 2}

def method_order(method: str, iterates, exact: float) -> float | None:
    """Observed order of a method's run, measured on the iterates it computed."""
    return observed_order(errors(iterates, exact)[STARTING_POINTS.get(method, 0):])
