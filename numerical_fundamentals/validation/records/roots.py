# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: records/roots.py
# ==============================================================================
"""Records of chapter 2: the cores of roots.py run on a case, with the book's tables, Theorem 3.1, the convexity
conditions of Newton's method and the sign-change certificate."""
import numpy as np

from numerical_fundamentals import roots
from numerical_fundamentals.validation.problems import NonlinearSystemProblem, RootProblem
from numerical_fundamentals.validation.records import Guarded, attempt, evaluate, keeps_sign, usable_prefix, values_on_grid
from numerical_fundamentals.validation.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

def _opposite(u, v) -> bool:
    """f(u) and f(v) of opposite signs, compared sign by sign: the product of two tiny values underflows to 0."""
    return (u > 0 and v < 0) or (u < 0 and v > 0)

def _cut_reason(function: Guarded) -> StopReason:
    return StopReason.OUT_OF_DOMAIN if function.failure == "domain" else StopReason.DIVERGED

# ------------------------------------------------------------------------------
# Fixed point
# ------------------------------------------------------------------------------
def contraction_constant(problem: RootProblem, samples: int = 401) -> float | None:
    """k = max |phi'(x)| on the interval (Theorem 3.1 b), estimated on a grid."""
    if problem.dphi is None or problem.interval is None:
        return None
    values = values_on_grid(problem.dphi, problem.interval, samples)
    return max(abs(v) for v in values) if values is not None else float("inf")

FIXED_POINT_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("dx", r"|x_n - x_{n-1}|"),
                       Column("bound", r"\frac{k}{1-k}\,|x_n - x_{n-1}|"))

def _theorem_3_1(problem: RootProblem, k: float, inside: bool, k_given: bool) -> tuple[HypothesisCheck, ...]:
    phi_values = values_on_grid(problem.phi, problem.interval)
    dphi_values = values_on_grid(problem.dphi, problem.interval)
    checks = [
        HypothesisCheck(r"\varphi,\ \varphi' \ \mathrm{continuous\ on}\ I", "a) phi and phi' are defined and finite on I",
                        holds=phi_values is not None and dphi_values is not None, on_grid=True),
        HypothesisCheck(rf"k = \max_I |\varphi'(x)| = {k:.4g} < 1", "b) phi is a contraction on I" + (" (k given by the case)" if k_given else ""),
                        holds=k < 1, on_grid=not k_given),
        HypothesisCheck(r"x_n \in I\ \ \forall n", "c) every iterate stays in I", holds=inside),
    ]
    if dphi_values is not None:
        if min(dphi_values) >= 0:
            checks.append(HypothesisCheck(r"\varphi' \geq 0", "The iterates approach the root from one side (monotone)", True,
                                          on_grid=True))
        elif max(dphi_values) <= 0:
            checks.append(HypothesisCheck(r"\varphi' \leq 0", "The iterates oscillate around the root", True, on_grid=True))
    return tuple(checks)

def fixed_point(problem: RootProblem, precision: float, max_iterations: int = 100, contraction: float | None = None) -> MethodResult:
    k = contraction if contraction is not None else contraction_constant(problem)
    usable_k = k is not None and k < 1
    # without a contraction constant (k unknown or >= 1) the step itself is the stopping test: k/(1 - k) = 1 at k = 1/2
    phi = Guarded(problem.phi.value_at)
    iterates, cut = usable_prefix(roots.fixed_point(phi, problem.x0, k if usable_k else 0.5, precision, max_iterations))
    factor = k / (1 - k) if usable_k else 1.0
    rows, steps = [(0, iterates[0], "", "")], [{"x": iterates[0], "phi": None}]
    for n in range(1, len(iterates)):
        dx = abs(iterates[n] - iterates[n - 1])
        rows.append((n, iterates[n], dx, dx * factor if usable_k else ""))
        steps[-1]["phi"] = iterates[n]
        steps.append({"x": iterates[n], "phi": None})
    if cut:
        stop = _cut_reason(phi)
    elif len(iterates) > 1 and factor * abs(iterates[-1] - iterates[-2]) <= precision:
        stop = StopReason.PRECISION_REACHED
    else:
        stop = StopReason.MAX_ITERATIONS
    x = iterates[-1]
    hypotheses: tuple[HypothesisCheck, ...] = ()
    if problem.interval is not None and problem.dphi is not None:
        low, high = sorted(problem.interval)
        inside = all(low <= v <= high for v in iterates)
        hypotheses = _theorem_3_1(problem, k, inside, k_given=contraction is not None)
    bounds = []
    actual = abs(problem.exact - x) if problem.exact is not None else None
    if usable_k and len(rows) > 1:
        bounds.append(ErrorBound("Corollary 3.1 (a posteriori)", r"|\bar{x} - x_n| \leq \frac{k}{1-k}\,|x_n - x_{n-1}|",
                                 bound=float(rows[-1][3]), actual=actual))
        if problem.exact is not None:
            n = len(rows) - 1
            bounds.append(ErrorBound("A priori", r"|\bar{x} - x_n| \leq k^n\,|\bar{x} - x_0|",
                                     bound=k ** n * abs(problem.exact - problem.x0), actual=actual))
    return MethodResult("fixed_point", x, IterationTable("Iterations", FIXED_POINT_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), hypotheses=hypotheses, bounds=tuple(bounds), function_evaluations=phi.calls,
                        iterates=tuple(iterates))

# ------------------------------------------------------------------------------
# Newton and the secant
# ------------------------------------------------------------------------------
def certificate(problem: RootProblem, x: float, eps: float) -> HypothesisCheck:
    """f(x-tilde - eps) f(x-tilde + eps) < 0 proves a root within eps of x-tilde (Bolzano on [x - eps, x + eps])."""
    left, right = evaluate(problem.f, x - eps), evaluate(problem.f, x + eps)
    return HypothesisCheck(r"f(\tilde{x} - \varepsilon)\,f(\tilde{x} + \varepsilon) < 0",
                           "Certificate: a sign change proves |x-bar - x-tilde| < eps",
                           holds=left is not None and right is not None and _opposite(left, right))

def _certified_bound(problem: RootProblem, x: float, eps: float) -> tuple[tuple[HypothesisCheck, ...], tuple[ErrorBound, ...]]:
    """The certificate and the bound it gives, or, when the certified root is not the expected x-bar, that finding."""
    check = certificate(problem, x, eps)
    if not check.holds:
        return (check,), ()
    actual = abs(problem.exact - x) if problem.exact is not None else None
    if actual is not None and actual > eps:          # a root is certified, but another one: no bound on |x-bar - x-tilde|
        return (check, HypothesisCheck(r"\tilde{x} \approx \bar{x}",
                                       f"Converged to another root: x-tilde = {x:.10g}, x-bar = {problem.exact:.10g}",
                                       holds=False)), ()
    return (check,), (ErrorBound("Certified by the sign change", r"|\bar{x} - \tilde{x}| < \varepsilon", eps, actual),)

def _convexity_conditions(problem: RootProblem) -> tuple[HypothesisCheck, ...]:
    """Sufficient conditions for convergence from any x0 in [a, b] (f in C2[a, b])."""
    a, b = sorted(problem.interval)
    fa, fb = evaluate(problem.f, a), evaluate(problem.f, b)
    df_values = values_on_grid(problem.df, problem.interval)
    d2f_values = values_on_grid(problem.d2f, problem.interval)
    try:
        phi_a, phi_b = a - fa / problem.df.value_at(a), b - fb / problem.df.value_at(b)
        maps_inside = a <= phi_a <= b and a <= phi_b <= b
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        maps_inside = False
    return (
        HypothesisCheck(r"f(a)\,f(b) < 0", "i) a sign change in [a, b]", holds=fa is not None and fb is not None and _opposite(fa, fb)),
        HypothesisCheck(r"f'(x) \neq 0", "ii) f' does not vanish on [a, b]",
                        holds=df_values is not None and (min(df_values) > 0 or max(df_values) < 0), on_grid=True),
        HypothesisCheck(r"f''(x)\ \mathrm{keeps\ its\ sign}", "iii) f'' does not change sign on [a, b]",
                        holds=d2f_values is not None and keeps_sign(d2f_values), on_grid=True),
        HypothesisCheck(r"\varphi(a),\ \varphi(b) \in [a, b]", "iv) the first Newton step from a and from b stays in [a, b]",
                        holds=maps_inside),
    )

def _ending(iterates: list, cut: bool, error, function: Guarded, precision: float) -> StopReason:
    if error is not None:
        return StopReason.ZERO_DERIVATIVE
    if cut:
        return _cut_reason(function)
    if len(iterates) > 1 and abs(iterates[-1] - iterates[-2]) <= precision:
        return StopReason.PRECISION_REACHED
    return StopReason.MAX_ITERATIONS

NEWTON_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("fx", "f(x_n)"), Column("dfx", "f'(x_n)"),
                  Column("dx", r"|x_n - x_{n-1}|"))

def newton(problem: RootProblem, precision: float, max_iterations: int = 50) -> MethodResult:
    f, df = Guarded(problem.f.value_at), Guarded(problem.df.value_at)
    iterates, error = attempt(roots.newton, f, df, problem.x0, precision, max_iterations)
    if error is not None:                              # f'(x_n) = 0: the iterates are where f was evaluated
        iterates = [arguments[0] for arguments in f.arguments]
    iterates, cut = usable_prefix(iterates)
    stop = _ending(iterates, cut, error, f, precision)
    rows, steps = [], []
    for n, x in enumerate(iterates):
        fx, dfx = evaluate(problem.f, x), evaluate(problem.df, x)
        rows.append((n, x, fx if fx is not None else "undefined", dfx if dfx is not None else "undefined",
                     abs(x - iterates[n - 1]) if n else ""))
        steps.append({"x": x, "fx": fx if fx is not None else float("nan"), "dfx": dfx})
    hypotheses = _convexity_conditions(problem) if problem.interval is not None and problem.d2f is not None else ()
    bounds = ()
    if not stop.failure:
        checks, bounds = _certified_bound(problem, iterates[-1], precision)
        hypotheses = hypotheses + checks
    return MethodResult("newton", iterates[-1], IterationTable("Iterations", NEWTON_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), hypotheses=hypotheses, bounds=bounds,
                        function_evaluations=f.calls + df.calls, iterates=tuple(iterates))

SECANT_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("fx", "f(x_n)"), Column("dx", r"|x_n - x_{n-1}|"))

def secant(problem: RootProblem, precision: float, max_iterations: int = 50) -> MethodResult:
    f = Guarded(problem.f.value_at)
    iterates, error = attempt(roots.secant, f, problem.x0, problem.x1, precision, max_iterations)
    if error is not None:                              # f(x_n) = f(x_(n-1)): a horizontal secant
        iterates = [arguments[0] for arguments in f.arguments]
    iterates, cut = usable_prefix(iterates)
    stop = _ending(iterates, cut, error, f, precision)
    rows, steps = [], []
    for n, x in enumerate(iterates):
        fx = evaluate(problem.f, x)
        rows.append((n, x, fx if fx is not None else "undefined", abs(x - iterates[n - 1]) if n else ""))
        steps.append({"x": x, "fx": fx if fx is not None else float("nan")})
    hypotheses, bounds = (), ()
    if not stop.failure:
        hypotheses, bounds = _certified_bound(problem, iterates[-1], precision)
    return MethodResult("secant", iterates[-1], IterationTable("Iterations", SECANT_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), hypotheses=hypotheses, bounds=bounds, function_evaluations=f.calls,
                        iterates=tuple(iterates))

# ------------------------------------------------------------------------------
# Newton for systems
# ------------------------------------------------------------------------------
NEWTON_SYSTEM_COLUMNS = (Column("k", "k"), Column("x", r"x^{(k)}"), Column("F", r"F(x^{(k)})"),
                         Column("dx", r"\max_i |x_i^{(k)} - x_i^{(k-1)}|"))

def system_functions(problem: NonlinearSystemProblem):
    """F(x) and J(x) as functions of a vector, the way the core calls them."""
    names = problem.variables

    def F(x):
        return np.array([f.value(**dict(zip(names, x, strict=True))) for f in problem.F])

    def J(x):
        return np.array([[d.value(**dict(zip(names, x, strict=True))) for d in row] for row in problem.J])
    return F, J

def newton_system(problem: NonlinearSystemProblem, precision: float, max_iterations: int = 50) -> MethodResult:
    n = len(problem.variables)
    plain_F, plain_J = system_functions(problem)
    F, J = Guarded(plain_F, size=n), Guarded(plain_J, size=(n, n))
    iterates, error = attempt(roots.newton_system, F, J, problem.x0, precision, max_iterations)
    if error is not None:                              # J(x^(k)) singular
        iterates = [np.array(arguments[0]) for arguments in F.arguments]
    iterates, cut = usable_prefix(iterates)
    if error is not None:
        stop = StopReason.SINGULAR
    elif cut:
        stop = _cut_reason(F)
    elif len(iterates) > 1 and max(abs(iterates[-1] - iterates[-2])) <= precision:
        stop = StopReason.PRECISION_REACHED
    else:
        stop = StopReason.MAX_ITERATIONS
    rows, steps = [], []
    for k, x in enumerate(iterates):
        try:
            values = tuple(plain_F(x))
        except (ValueError, ZeroDivisionError, OverflowError):
            values = ("undefined",) * n
        rows.append((k, tuple(x), values, max(abs(x - iterates[k - 1])) if k else ""))
        steps.append({"x": tuple(x)})
    x = iterates[-1]
    bounds = ()
    if problem.exact is not None and stop is StopReason.PRECISION_REACHED:
        actual = max(abs(v - e) for v, e in zip(x, problem.exact, strict=True))
        bounds = (ErrorBound("Error against the exact solution (measured)", r"\max_i |\bar{x}_i - x_i^{(k)}|",
                             bound=float("inf"), actual=actual),)
    errors = tuple(max(abs(v - e) for v, e in zip(row[1], problem.exact, strict=True)) for row in rows) \
        if problem.exact is not None else ()
    return MethodResult("newton_system", tuple(x), IterationTable("Iterations", NEWTON_SYSTEM_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), bounds=bounds, function_evaluations=F.calls * n, errors=errors)
