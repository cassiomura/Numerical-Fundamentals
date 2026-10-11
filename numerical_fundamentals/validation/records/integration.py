# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: records/integration.py
# ==============================================================================
"""Records of chapter 6: the cores of integration.py run on a case, with the table of points, coefficients and
values, and the book's error bounds (1.12) and (1.21) against the real error."""
from numerical_fundamentals import integration, roots
from numerical_fundamentals.validation.problems import IntegrationProblem, LegendreProblem
from numerical_fundamentals.validation.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

RULE_COLUMNS = (Column("i", "i"), Column("x", r"x_i"), Column("f", r"f(x_i)"), Column("c", r"c_i"), Column("cf", r"c_i\,f(x_i)"))

def _measured(problem: IntegrationProblem, value: float, bound: ErrorBound | None) -> tuple[ErrorBound, ...]:
    actual = abs(problem.exact - value) if problem.exact is not None else None
    if bound is not None:
        return (ErrorBound(bound.description, bound.latex, bound.bound, actual),)
    if actual is None:
        return ()
    return (ErrorBound("Error against the exact integral (measured)", r"\left|\int_a^b f - I\right|", float("inf"), actual),)

def _rule_rows(problem: IntegrationProblem, n: int, coefficient) -> tuple:
    a, b = problem.interval
    h = (b - a) / n
    rows = []
    for i in range(n + 1):
        x = a + i * h
        fx = problem.f.value_at(x)
        rows.append((i, x, fx, coefficient(i), coefficient(i) * fx))
    return tuple(rows)

def trapezoidal(problem: IntegrationProblem, subintervals: int = 4) -> MethodResult:
    n = subintervals
    a, b = problem.interval
    value = integration.trapezoidal(problem.f.value_at, a, b, n)
    rows = _rule_rows(problem, n, lambda i: 1 if i in (0, n) else 2)
    bound = None
    if problem.max_derivative is not None:
        bound = ErrorBound("Trapezoids (1.12)", r"|E_T| \leq \frac{(b-a)^3}{12\,n^2}\,\max_{[a,b]} |f''|",
                           (b - a) ** 3 / (12 * n * n) * problem.max_derivative)
    steps = tuple({"row": i, "subintervals": n} for i in range(len(rows)))
    return MethodResult("trapezoidal", value, IterationTable("Trapezoids", RULE_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_measured(problem, value, bound), function_evaluations=n + 1)

def simpson(problem: IntegrationProblem, subintervals: int = 4) -> MethodResult:
    n = subintervals
    if n % 2:
        return MethodResult("simpson", None, IterationTable("Simpson", RULE_COLUMNS, ()), StopReason.INVALID_PARAMETER)
    a, b = problem.interval
    value = integration.simpson(problem.f.value_at, a, b, n)
    rows = _rule_rows(problem, n, lambda i: 1 if i in (0, n) else (4 if i % 2 else 2))
    bound = None
    if problem.max_derivative is not None:
        m = n // 2
        bound = ErrorBound("Simpson (1.21)", r"|E_T| \leq \frac{(b-a)^5}{2880\,m^4}\,\max_{[a,b]} |f^{(4)}|",
                           (b - a) ** 5 / (2880 * m ** 4) * problem.max_derivative)
    steps = tuple({"row": i, "subintervals": n} for i in range(len(rows)))
    return MethodResult("simpson", value, IterationTable("Simpson", RULE_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_measured(problem, value, bound), function_evaluations=n + 1)

GAUSS_COLUMNS = (Column("i", "i"), Column("z", r"z_i"), Column("w", r"w_i"), Column("x", r"x_i"), Column("f", r"f(x_i)"),
                 Column("wf", r"w_i\,f(x_i)"))

def gauss_legendre(problem: IntegrationProblem, points: int = 2) -> MethodResult:
    a, b = problem.interval
    value = integration.gauss_legendre(problem.f.value_at, a, b, points)
    rows = []
    for i, (z, w) in enumerate(zip(*integration.legendre_rule(points), strict=True)):
        x = ((b - a) * z + a + b) / 2
        fx = problem.f.value_at(x)
        rows.append((i + 1, z, w, x, fx, w * fx))
    steps = tuple({"row": i} for i in range(len(rows)))
    return MethodResult("gauss_legendre", value, IterationTable("Gauss-Legendre", GAUSS_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=steps, bounds=_measured(problem, value, None), function_evaluations=points)

LEGENDRE_COLUMNS = (Column("i", "i"), Column("guess", r"z_i^{(0)}"), Column("steps", r"\mathrm{Newton\ steps}"),
                    Column("z", r"z_i"), Column("w", r"w_i"))
NEWTON_PRECISION, NEWTON_ITERATIONS = 1e-15, 100      # the defaults of integration.legendre_rule

def legendre_roots(problem: LegendreProblem) -> MethodResult:
    """The roots of P_n as legendre_rule finds them, with the Newton iterates of each root (from its starting guess)."""
    n = problem.degree
    points, weights = integration.legendre_rule(n, NEWTON_PRECISION, NEWTON_ITERATIONS)

    def P(z: float) -> float:
        return integration.legendre(n, z)[0]

    def dP(z: float) -> float:
        return integration.legendre(n, z)[1]

    rows, steps = [], []
    for i, (z, w) in enumerate(zip(points, weights, strict=True)):
        guess = integration.legendre_guess(n, n - 1 - i)      # legendre_rule counts the roots from the right
        iterates = roots.newton(P, dP, guess, NEWTON_PRECISION, NEWTON_ITERATIONS)
        rows.append((i + 1, guess, len(iterates) - 1, z, w))
        steps.append({"row": i, "iterates": tuple(iterates)})
    evaluations = 2 * sum(row[2] for row in rows)
    return MethodResult("legendre_roots", tuple(points), IterationTable("Roots of P_n", LEGENDRE_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=tuple(steps), function_evaluations=evaluations)
