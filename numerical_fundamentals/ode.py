# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: ode.py
# ==============================================================================
"""
Chapter 7, ordinary differential equations (Humes et al. 1984, chapter 7): one-step methods for the initial value
problem y' = F(t, y), y(t0) = y0, matching the Taylor series of y(t + h) without derivatives of F: Euler (2),
Heun's method, the Runge-Kutta method of order 2 (3), and the classical Runge-Kutta method of order 4 (3.11), for one
equation or a system. Beyond the book: the absolute stability of each method on y' = lambda y, the condition an
explicit time step must meet.
"""
from collections.abc import Callable

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic, Real
from numerical_fundamentals.problems import ODEProblem
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

COLUMNS = (Column("l", "l"), Column("t", r"t_l"), Column("y", r"y_l"), Column("K", r"K_1, \ldots"), Column("error", r"\max_i |y_i(t_l) - y_{l,i}|"))

def slopes(problem: ODEProblem, arithmetic: Arithmetic, t: Real, y: list[Real]) -> list[Real]:
    """F(t, y), one component per equation."""
    values = {"t": t, **dict(zip(problem.names, y, strict=True))}
    return [f(arithmetic, **values) for f in problem.F]

def _combine(y: list[Real], h: Real, *terms: tuple) -> list[Real]:
    """y + h * sum c K, component by component, for the pairs (c, K) given."""
    result = []
    for i in range(len(y)):
        increment = None
        for c, K in terms:
            term = K[i] if c == 1 else K[i] * c
            increment = term if increment is None else increment + term
        result.append(y[i] + h * increment)
    return result

# Each step returns the stage slopes K and the new y; R(z) is the factor on y' = lambda y, z = h lambda.
def _euler_step(problem, arithmetic, t, y, h):
    K1 = slopes(problem, arithmetic, t, y)
    return (K1,), _combine(y, h, (1, K1))

def _heun_step(problem, arithmetic, t, y, h):
    K1 = slopes(problem, arithmetic, t, y)
    K2 = slopes(problem, arithmetic, t + h, _combine(y, h, (1, K1)))
    half = arithmetic.number(1) / 2
    return (K1, K2), _combine(y, h, (half, K1), (half, K2))

def _rk4_step(problem, arithmetic, t, y, h):
    half_h = h / 2
    K1 = slopes(problem, arithmetic, t, y)
    K2 = slopes(problem, arithmetic, t + half_h, _combine(y, half_h, (1, K1)))
    K3 = slopes(problem, arithmetic, t + half_h, _combine(y, half_h, (1, K2)))
    K4 = slopes(problem, arithmetic, t + h, _combine(y, h, (1, K3)))
    sixth, third = arithmetic.number(1) / 6, arithmetic.number(1) / 3
    return (K1, K2, K3, K4), _combine(y, h, (sixth, K1), (third, K2), (third, K3), (sixth, K4))

AMPLIFICATION: dict[str, Callable[[complex], complex]] = {
    "euler": lambda z: 1 + z,
    "heun": lambda z: 1 + z + z * z / 2,
    "runge_kutta4": lambda z: 1 + z + z ** 2 / 2 + z ** 3 / 6 + z ** 4 / 24,
}
AMPLIFICATION_LATEX = {"euler": r"1 + z", "heun": r"1 + z + \frac{z^2}{2}",
                       "runge_kutta4": r"1 + z + \frac{z^2}{2} + \frac{z^3}{6} + \frac{z^4}{24}"}

def _stability(name: str, problem: ODEProblem, h: float) -> tuple[HypothesisCheck, ...]:
    """|R(h lambda)| <= 1 for every eigenvalue lambda of dF/dy given by the case: otherwise each step multiplies that
    component of the error (and of the solution) by more than 1."""
    if not problem.eigenvalues:
        return ()
    worst = max(abs(AMPLIFICATION[name](h * complex(lam))) for lam in problem.eigenvalues)
    return (HypothesisCheck(rf"\max_\lambda |R(h\lambda)| = {worst:.6g} \leq 1,\quad R(z) = {AMPLIFICATION_LATEX[name]}",
                            "Absolute stability: the step does not amplify the modes of y' = lambda y (beyond the book)",
                            holds=worst <= 1 + 1e-12),)

def _march(name: str, step, stages: int, problem: ODEProblem, arithmetic: Arithmetic, steps: int) -> MethodResult:
    start = arithmetic.count.copy()
    t0, tf = (arithmetic.number(v) for v in problem.interval)
    h = (tf - t0) / steps
    y = [arithmetic.number(v) for v in problem.y0]
    rows, errors, states = [], [], []
    t = t0
    for l in range(steps + 1):
        error = None
        if problem.exact is not None:
            error = max(abs(e.value_at(float(t)) - float(v)) for e, v in zip(problem.exact, y, strict=True))
            errors.append(error)
        states.append((float(t), tuple(float(v) for v in y)))
        if l == steps:
            rows.append((l, t, _show(y), "", "" if error is None else error))
            break
        K, new = step(problem, arithmetic, t, y, h)
        rows.append((l, t, _show(y), tuple(_show(k) for k in K), "" if error is None else error))
        y, t = new, t0 + h * (l + 1)
    bounds = ()
    if errors:
        bounds = (ErrorBound("Error at t_F (measured)", r"\max_i |y_i(t_F) - y_{n,i}|", float("inf"), errors[-1]),)
    trajectory = tuple(states)
    return MethodResult(name, _show(y), IterationTable("Steps", COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=tuple({"row": l, "trajectory": trajectory} for l in range(len(rows))),
                        hypotheses=_stability(name, problem, float(h)), bounds=bounds,
                        operations=arithmetic.count - start, function_evaluations=stages * steps, errors=tuple(errors))

def _show(vector: list[Real]):
    """One equation: the number itself, as the book's tables; a system: the vector."""
    return vector[0] if len(vector) == 1 else tuple(vector)

def euler(problem: ODEProblem, arithmetic: Arithmetic = DOUBLE, steps: int = 10) -> MethodResult:
    """
    Euler's method (Humes et al. 1984, 7.2, (2.1), Example 2.1): y_(l+1) = y_l + h F(t_l, y_l), the Taylor series cut
    after the first derivative; global error of order h. For a system, the same formula component by component.
    """
    return _march("euler", _euler_step, 1, problem, arithmetic, steps)

def heun(problem: ODEProblem, arithmetic: Arithmetic = DOUBLE, steps: int = 10) -> MethodResult:
    """
    Heun's method, the Runge-Kutta method of order 2 with a = b = 1/2, p = q = 1 (Humes et al. 1984, 7.3, (3.10),
    Example 3.1): K1 = F(t_l, y_l), K2 = F(t_l + h, y_l + h K1), y_(l+1) = y_l + h (K1 + K2) / 2.
    """
    return _march("heun", _heun_step, 2, problem, arithmetic, steps)

def runge_kutta4(problem: ODEProblem, arithmetic: Arithmetic = DOUBLE, steps: int = 10) -> MethodResult:
    """
    The classical Runge-Kutta method of order 4 (Humes et al. 1984, 7.3, (3.11), Example 3.2): K1 = F(t, y),
    K2 = F(t + h/2, y + h/2 K1), K3 = F(t + h/2, y + h/2 K2), K4 = F(t + h, y + h K3),
    y_(l+1) = y_l + h (K1 + 2 K2 + 2 K3 + K4) / 6; it matches the Taylor series up to h^4.
    """
    return _march("runge_kutta4", _rk4_step, 4, problem, arithmetic, steps)
