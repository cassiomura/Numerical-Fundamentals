# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2: roots of equations, f(x) = 0. Humes et al. (1984) chapter 2.
Notation: x-bar the root, x-tilde its approximation, delta the precision.
Every method returns the table the book prints, stops with a reason instead of
raising on a numerical failure, and checks the hypotheses of its theorem.
"""
import math

from numerical_fundamentals import linear_systems
from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic, FloatingPointRangeError, Real
from numerical_fundamentals.problems import NonlinearSystemProblem, RootProblem
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

DIVERGENCE_LIMIT = 1e12        # |x| beyond this is taken as divergence

def _opposite(u, v) -> bool:
    """f(u) and f(v) of opposite signs, compared sign by sign: the product of two tiny values underflows to 0."""
    return (u > 0 and v < 0) or (u < 0 and v > 0)

def _finite(value: Real) -> bool:
    return math.isfinite(float(value)) and abs(float(value)) < DIVERGENCE_LIMIT

def _evaluate(expression, arithmetic: Arithmetic, x) -> Real | None:
    """f(x) in the arithmetic, or None if x is outside the domain (ln of a negative, division by zero, overflow)."""
    try:
        value = expression.at(arithmetic, x)
    except (ValueError, ZeroDivisionError, OverflowError, ArithmeticError):
        return None
    return value if math.isfinite(float(value)) else None

def _sign(value: Real | None) -> str:
    if value is None:
        return "undefined"
    return "+" if value > 0 else ("-" if value < 0 else "0")

def isolate_by_table(problem: RootProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """Isolation of the roots by a table of signs (Bolzano). Humes et al. (1984) 2.2, Example 2.1."""
    start = arithmetic.count.copy()
    rows, values = [], []
    for i, x in enumerate(problem.points):
        fx = _evaluate(problem.f, arithmetic, x)
        values.append(fx)
        rows.append((i, arithmetic.number(x), fx if fx is not None else "undefined", _sign(fx)))
    intervals = tuple((float(problem.points[i]), float(problem.points[i + 1])) for i in range(len(values) - 1)
                      if values[i] is not None and values[i + 1] is not None and _opposite(values[i], values[i + 1]))
    columns = (Column("i", "i"), Column("x", "x_i"), Column("fx", "f(x_i)"), Column("sign", r"\mathrm{sign}\,f(x_i)"))
    return MethodResult("isolate_by_table", intervals, IterationTable("Sign table", columns, tuple(rows)), StopReason.COMPLETED,
                        steps=tuple({"x": float(r[1]), "fx": None if v is None else float(v)} for r, v in zip(rows, values, strict=True)),
                        operations=arithmetic.count - start, function_evaluations=len(rows))

BISECTION_COLUMNS = (Column("i", "i"), Column("a", "a_i"), Column("b", "b_i"), Column("x", r"\tilde{x}_i"),
                     Column("eps", r"\varepsilon_i"), Column("sign", r"f(\tilde{x}_i)\,f(a_i)"))

def bisection(problem: RootProblem, precision: float, arithmetic: Arithmetic = DOUBLE,
              max_iterations: int = 100) -> MethodResult:
    """
    Bisection: halve [a, b], keeping the half where f changes sign. Humes et al. (1984) 2.3a, Table 3.1.
    x_i = (a_i + b_i)/2, eps_i = |b_i - a_i|/2; stops when eps_i <= delta, so x-bar = x_i +- eps_i.
    """
    if not precision > 0:
        raise ValueError(f"bisection: the precision must be positive, not {precision}")
    start = arithmetic.count.copy()
    a0, b0 = sorted(float(v) for v in problem.interval)
    a, b = arithmetic.number(a0), arithmetic.number(b0)
    fa, fb = _evaluate(problem.f, arithmetic, a), _evaluate(problem.f, arithmetic, b)
    evaluations = 2
    bolzano = HypothesisCheck(r"f(a)\,f(b) < 0", "Bolzano: a sign change in [a, b] guarantees a root (f continuous)",
                              holds=fa is not None and fb is not None and _opposite(fa, fb))
    if not bolzano.holds:
        return MethodResult("bisection", None, IterationTable("Table 3.1", BISECTION_COLUMNS, ()), StopReason.NO_SIGN_CHANGE,
                            hypotheses=(bolzano,), operations=arithmetic.count - start, function_evaluations=evaluations)
    predicted = max(1, math.ceil(math.log2((b0 - a0) / precision)))   # b0 > a0 here: Bolzano holds
    rows, steps, iterates = [], [], []
    stop, x, eps = StopReason.MAX_ITERATIONS, None, None
    for i in range(max_iterations):
        x = (a + b) / 2
        eps = abs(b - a) / 2
        fx = _evaluate(problem.f, arithmetic, x)
        evaluations += 1
        if fx is None:
            stop = StopReason.OUT_OF_DOMAIN
            break
        negative = _opposite(fx, fa)
        rows.append((i, a, b, x, eps, "0" if fx == 0 else ("-" if negative else "+")))
        steps.append({"a": float(a), "b": float(b), "x": float(x), "eps": float(eps)})
        iterates.append(float(x))
        if fx == 0:
            stop = StopReason.EXACT_ZERO
            break
        if eps <= precision:
            stop = StopReason.PRECISION_REACHED
            break
        new_a, new_b = (a, x) if negative else (x, b)
        if new_a == a and new_b == b:              # x_i equals an endpoint: this arithmetic cannot halve [a, b] any more
            stop = StopReason.STALLED
            break
        if negative:
            b = x
        else:
            a, fa = x, fx
    n = len(rows) - 1
    actual = abs(problem.exact - float(x)) if problem.exact is not None and x is not None else None
    bounds = (ErrorBound("A posteriori: the root is within eps_n of x_n", r"|\bar{x} - \tilde{x}_n| \leq \varepsilon_n",
                         bound=float(eps), actual=actual),
              ErrorBound("A priori: halving n + 1 times", r"|\bar{x} - \tilde{x}_n| \leq \frac{b - a}{2^{n+1}}",
                         bound=(b0 - a0) / 2 ** (n + 1), actual=actual)) if rows else ()
    prediction = HypothesisCheck(rf"n + 1 = \lceil \log_2 \frac{{b - a}}{{\delta}} \rceil = {predicted}",
                                 "Rows needed for the precision, known before computing",
                                 holds=stop is not StopReason.PRECISION_REACHED or len(rows) <= predicted)
    return MethodResult("bisection", x, IterationTable("Table 3.1", BISECTION_COLUMNS, tuple(rows)), stop, steps=tuple(steps),
                        hypotheses=(bolzano, prediction), bounds=bounds, operations=arithmetic.count - start,
                        function_evaluations=evaluations, iterates=tuple(iterates))

def grid(interval, samples: int = 401) -> list[float]:
    a, b = sorted(float(v) for v in interval)
    return [a + (b - a) * j / (samples - 1) for j in range(samples)]

def _values_on_grid(expression, interval, samples: int = 401) -> list[float] | None:
    """The expression on a grid of the interval, or None if it is undefined somewhere on it."""
    values = []
    for x in grid(interval, samples):
        try:
            value = expression.value_at(x)
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
        if not math.isfinite(value):
            return None
        values.append(value)
    return values

def _keeps_sign(values: list[float]) -> bool:
    """No sign change on the grid (zeros within round-off allowed)."""
    tolerance = 1e-12 * max(abs(v) for v in values) if values else 0.0
    return min(values) >= -tolerance or max(values) <= tolerance

def contraction_constant(problem: RootProblem, samples: int = 401) -> float | None:
    """k = max |phi'(x)| on the interval (Theorem 3.1 b), estimated on a grid."""
    if problem.dphi is None or problem.interval is None:
        return None
    values = _values_on_grid(problem.dphi, problem.interval, samples)
    return max(abs(v) for v in values) if values is not None else math.inf

FIXED_POINT_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("dx", r"|x_n - x_{n-1}|"),
                       Column("bound", r"\frac{k}{1-k}\,|x_n - x_{n-1}|"))

def _theorem_3_1(problem: RootProblem, k: float, inside: bool, k_given: bool = False) -> tuple[HypothesisCheck, ...]:
    phi_values = _values_on_grid(problem.phi, problem.interval)
    dphi_values = _values_on_grid(problem.dphi, problem.interval)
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

def fixed_point(problem: RootProblem, precision: float, arithmetic: Arithmetic = DOUBLE, max_iterations: int = 100,
                contraction: float | None = None) -> MethodResult:
    """
    Fixed-point iteration (successive approximations) x_{n+1} = phi(x_n). Humes et al. (1984) 2.3b:
    Theorem 3.1 (convergence when phi is a contraction on I), Corollary 3.1 (|x-bar - x_n| <= k/(1-k) |x_n - x_{n-1}|),
    Tables 3.3 and 3.4.
    """
    start = arithmetic.count.copy()
    k = contraction if contraction is not None else contraction_constant(problem)
    usable_k = k is not None and k < 1
    x = arithmetic.number(problem.x0)
    rows, steps, iterates = [(0, x, "", "")], [{"x": float(x), "phi": None}], [float(x)]
    stop, evaluations = StopReason.MAX_ITERATIONS, 0
    for n in range(1, max_iterations + 1):
        new = _evaluate(problem.phi, arithmetic, x)
        evaluations += 1
        if new is None:
            stop = StopReason.OUT_OF_DOMAIN
            break
        if not _finite(new):
            stop = StopReason.DIVERGED
            break
        dx = abs(new - x)
        bound = float(dx) * k / (1 - k) if usable_k else ""
        rows.append((n, new, dx, bound))
        steps[-1]["phi"] = float(new)
        steps.append({"x": float(new), "phi": None})
        iterates.append(float(new))
        x = new
        if (bound if usable_k else float(dx)) <= precision:
            stop = StopReason.PRECISION_REACHED
            break
        if len(rows) >= 3 and new == rows[-3][1] and dx != 0:     # x_n = x_{n-2}: a 2-cycle of this arithmetic
            stop = StopReason.CYCLE
            break
    hypotheses: tuple[HypothesisCheck, ...] = ()
    if problem.interval is not None and problem.dphi is not None:
        low, high = (arithmetic.number(v) for v in sorted(problem.interval))
        inside = all(low <= row[1] <= high for row in rows)
        hypotheses = _theorem_3_1(problem, contraction_constant(problem) if contraction is None else contraction, inside,
                                  k_given=contraction is not None)
    bounds = []
    actual = abs(problem.exact - float(x)) if problem.exact is not None else None
    if usable_k and len(rows) > 1:
        bounds.append(ErrorBound("Corollary 3.1 (a posteriori)", r"|\bar{x} - x_n| \leq \frac{k}{1-k}\,|x_n - x_{n-1}|",
                                 bound=float(rows[-1][3]), actual=actual))
        if problem.exact is not None:
            n = len(rows) - 1
            bounds.append(ErrorBound("A priori", r"|\bar{x} - x_n| \leq k^n\,|\bar{x} - x_0|",
                                     bound=k ** n * abs(problem.exact - float(problem.x0)), actual=actual))
    return MethodResult("fixed_point", x, IterationTable("Iterations", FIXED_POINT_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), hypotheses=hypotheses, bounds=tuple(bounds), operations=arithmetic.count - start,
                        function_evaluations=evaluations, iterates=tuple(iterates))

PRESCRIBED_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("dx", r"|x_n - x_{n-1}|"),
                      Column("y", r"x_n \mp 2\delta"), Column("phi_y", r"\varphi(x_n \mp 2\delta)"))

def _phi_prime_keeps_sign(problem: RootProblem) -> tuple[HypothesisCheck, ...]:
    """The hypothesis of 2.4: phi' does not change sign on I, so the sequence is monotone or oscillating throughout."""
    if problem.dphi is None or problem.interval is None:
        return ()
    values = _values_on_grid(problem.dphi, problem.interval)
    return (HypothesisCheck(r"\varphi'(x)\ \mathrm{keeps\ its\ sign\ on}\ I", "phi' does not change sign on I (checked on a grid)",
                            holds=values is not None and _keeps_sign(values), on_grid=True),)

def fixed_point_prescribed_precision(problem: RootProblem, delta: float, arithmetic: Arithmetic = DOUBLE,
                                     max_iterations: int = 100) -> MethodResult:
    """
    Root with a prescribed precision delta, phi' without sign change. Humes et al. (1984) 2.4.
    x1, x2, x3 classify the sequence. Oscillating: the root lies between consecutive iterates; stop when
    |x_{n+1} - x_n| <= 2 delta and take the midpoint. Monotone decreasing: if x_n - 2 delta < phi(x_n - 2 delta) the root
    is in [x_n - 2 delta, x_n] and x-tilde = x_n - delta; otherwise continue from phi(x_n - 2 delta) (acceleration).
    Increasing: the mirror test with x_n + 2 delta. A small |x_n - x_{n-1}| alone proves nothing (slow convergence).
    """
    start = arithmetic.count.copy()
    two_delta = arithmetic.number(2 * delta)
    x = arithmetic.number(problem.x0)
    xs, evaluations = [x], 0
    for _ in range(3):
        new = _evaluate(problem.phi, arithmetic, xs[-1])
        evaluations += 1
        if new is None or not _finite(new):
            return MethodResult("fixed_point_prescribed_precision", None, IterationTable("Iterations", PRESCRIBED_COLUMNS, ()),
                                StopReason.OUT_OF_DOMAIN if new is None else StopReason.DIVERGED,
                                hypotheses=_phi_prime_keeps_sign(problem), operations=arithmetic.count - start,
                                function_evaluations=evaluations)
        xs.append(new)
    d1, d2 = float(xs[2] - xs[1]), float(xs[3] - xs[2])
    kind = "oscillating" if d1 * d2 < 0 else ("decreasing" if d2 < 0 else "increasing")
    rows = [(n, value, abs(value - xs[n - 1]) if n else "", "", "") for n, value in enumerate(xs)]
    steps = [{"kind": kind, "x": float(xs[0])}] + [{"x": float(v)} for v in xs[1:]]
    stop, value, x, n = StopReason.MAX_ITERATIONS, None, xs[-1], 3
    while n < max_iterations:
        if kind == "oscillating":
            previous = rows[-2][1]
            if abs(x - previous) <= two_delta:
                value, stop = (x + previous) / 2, StopReason.PRECISION_REACHED
                break
            new = _evaluate(problem.phi, arithmetic, x)
            evaluations += 1
            if new is None or not _finite(new):
                stop = StopReason.OUT_OF_DOMAIN if new is None else StopReason.DIVERGED
                break
            n += 1
            rows.append((n, new, abs(new - x), "", ""))
            steps.append({"x": float(new)})
            x = new
            continue
        y = x - two_delta if kind == "decreasing" else x + two_delta
        phi_y = _evaluate(problem.phi, arithmetic, y)
        evaluations += 1
        if phi_y is None or not _finite(phi_y):
            stop = StopReason.OUT_OF_DOMAIN if phi_y is None else StopReason.DIVERGED
            break
        rows[-1] = rows[-1][:3] + (y, phi_y)
        crossed = y < phi_y if kind == "decreasing" else y > phi_y
        if crossed:                                   # the root lies between y and x_n
            half = arithmetic.number(delta)
            value, stop = (x - half if kind == "decreasing" else x + half), StopReason.PRECISION_REACHED
            break
        n += 1
        rows.append((n, phi_y, abs(phi_y - x), "", ""))
        steps.append({"x": float(phi_y)})
        x = phi_y
    actual = abs(problem.exact - float(value)) if problem.exact is not None and value is not None else None
    bounds = (ErrorBound("Prescribed precision", r"|\bar{x} - \tilde{x}| \leq \delta", bound=delta, actual=actual),) \
        if value is not None else ()
    return MethodResult("fixed_point_prescribed_precision", value, IterationTable("Iterations", PRESCRIBED_COLUMNS, tuple(rows)),
                        stop, steps=tuple(steps), hypotheses=_phi_prime_keeps_sign(problem), bounds=bounds,
                        operations=arithmetic.count - start, function_evaluations=evaluations,
                        iterates=tuple(float(r[1]) for r in rows))

def certificate(problem: RootProblem, x: float, eps: float) -> HypothesisCheck:
    """f(x-tilde - eps) f(x-tilde + eps) < 0 proves a root within eps of x-tilde (Bolzano on [x - eps, x + eps])."""
    try:
        holds = problem.f.value_at(x - eps) * problem.f.value_at(x + eps) < 0
    except (ValueError, ZeroDivisionError, OverflowError):
        holds = False
    return HypothesisCheck(r"f(\tilde{x} - \varepsilon)\,f(\tilde{x} + \varepsilon) < 0",
                           "Certificate: a sign change proves |x-bar - x-tilde| < eps", holds=holds)

def _certified_bound(problem: RootProblem, x: float, eps: float,
                     check: HypothesisCheck) -> tuple[tuple[HypothesisCheck, ...], tuple[ErrorBound, ...]]:
    """The bound a sign-change certificate gives, or, when the certified root is not the expected x-bar, that finding."""
    if not check.holds:
        return (), ()
    actual = abs(problem.exact - x) if problem.exact is not None else None
    if actual is not None and actual > eps:          # a root is certified, but another one: no bound on |x-bar - x-tilde|
        return (HypothesisCheck(r"\tilde{x} \approx \bar{x}",
                                f"Converged to another root: x-tilde = {x:.10g}, x-bar = {problem.exact:.10g}",
                                holds=False),), ()
    return (), (ErrorBound("Certified by the sign change", r"|\bar{x} - \tilde{x}| < \varepsilon", eps, actual),)

def _convexity_conditions(problem: RootProblem) -> tuple[HypothesisCheck, ...]:
    """Sufficient conditions for convergence from any x0 in [a, b] (f in C2[a, b])."""
    a, b = sorted(float(v) for v in problem.interval)
    try:                                             # f may be undefined at an end point (ln 0): then i) fails
        fa, fb = problem.f.value_at(a), problem.f.value_at(b)
    except (ValueError, ZeroDivisionError, OverflowError):
        fa = fb = None
    df_values = _values_on_grid(problem.df, problem.interval)
    d2f_values = _values_on_grid(problem.d2f, problem.interval)
    try:
        phi_a, phi_b = a - fa / problem.df.value_at(a), b - fb / problem.df.value_at(b)
        maps_inside = a <= phi_a <= b and a <= phi_b <= b
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        maps_inside = False
    return (
        HypothesisCheck(r"f(a)\,f(b) < 0", "i) a sign change in [a, b]", holds=fa is not None and _opposite(fa, fb)),
        HypothesisCheck(r"f'(x) \neq 0", "ii) f' does not vanish on [a, b]",
                        holds=df_values is not None and (min(df_values) > 0 or max(df_values) < 0), on_grid=True),
        HypothesisCheck(r"f''(x)\ \mathrm{keeps\ its\ sign}", "iii) f'' does not change sign on [a, b]",
                        holds=d2f_values is not None and _keeps_sign(d2f_values), on_grid=True),
        HypothesisCheck(r"\varphi(a),\ \varphi(b) \in [a, b]", "iv) the first Newton step from a and from b stays in [a, b]",
                        holds=maps_inside),
    )

NEWTON_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("fx", "f(x_n)"), Column("dfx", "f'(x_n)"),
                  Column("dx", r"|x_n - x_{n-1}|"))

def newton(problem: RootProblem, precision: float, arithmetic: Arithmetic = DOUBLE, max_iterations: int = 50) -> MethodResult:
    """
    Newton's method x_{n+1} = x_n - f(x_n)/f'(x_n): the fixed point with phi'(x-bar) = 0, i.e. the root of the tangent
    (first-order Taylor). Humes et al. (1984) 2.3c, (3.4); quadratic convergence when f'(x-bar) != 0.
    """
    start = arithmetic.count.copy()
    x = arithmetic.number(problem.x0)
    rows, steps, iterates = [], [], []
    stop, evaluations, previous_dx = StopReason.MAX_ITERATIONS, 0, None
    for n in range(max_iterations + 1):
        fx, dfx = _evaluate(problem.f, arithmetic, x), _evaluate(problem.df, arithmetic, x)
        evaluations += 2
        if fx is None or dfx is None:
            stop = StopReason.OUT_OF_DOMAIN
            break
        rows.append((n, x, fx, dfx, previous_dx if previous_dx is not None else ""))
        steps.append({"x": float(x), "fx": float(fx), "dfx": float(dfx)})
        iterates.append(float(x))
        if previous_dx is not None and previous_dx <= precision:
            stop = StopReason.PRECISION_REACHED
            break
        if fx == 0:
            stop = StopReason.EXACT_ZERO
            break
        if n == max_iterations:
            break
        if dfx == 0:
            stop = StopReason.ZERO_DERIVATIVE
            break
        new = x - fx / dfx
        if not _finite(new):
            stop = StopReason.DIVERGED
            break
        previous_dx, x = abs(new - x), new
    hypotheses = _convexity_conditions(problem) if problem.interval is not None and problem.d2f is not None else ()
    bounds = ()
    if not stop.failure:
        check = certificate(problem, float(x), precision)
        hypotheses = hypotheses + (check,)
        other, bounds = _certified_bound(problem, float(x), precision, check)
        hypotheses = hypotheses + other
    return MethodResult("newton", x, IterationTable("Iterations", NEWTON_COLUMNS, tuple(rows)), stop, steps=tuple(steps),
                        hypotheses=hypotheses, bounds=bounds, operations=arithmetic.count - start,
                        function_evaluations=evaluations, iterates=tuple(iterates))

SECANT_COLUMNS = (Column("n", "n"), Column("x", "x_n"), Column("fx", "f(x_n)"), Column("dx", r"|x_n - x_{n-1}|"))

def secant(problem: RootProblem, precision: float, arithmetic: Arithmetic = DOUBLE, max_iterations: int = 50) -> MethodResult:
    """
    Secant method: Newton with f'(x_n) replaced by the divided difference (f(x_n) - f(x_{n-1}))/(x_n - x_{n-1}).
    x_{n+1} = x_n - f(x_n)(x_n - x_{n-1})/(f(x_n) - f(x_{n-1})); order (1 + sqrt 5)/2, one evaluation of f per step.
    """
    start = arithmetic.count.copy()
    x_prev, x = arithmetic.number(problem.x0), arithmetic.number(problem.x1)
    f_prev, fx = _evaluate(problem.f, arithmetic, x_prev), _evaluate(problem.f, arithmetic, x)
    evaluations = 2
    if f_prev is None or fx is None:
        return MethodResult("secant", None, IterationTable("Iterations", SECANT_COLUMNS, ()), StopReason.OUT_OF_DOMAIN,
                            operations=arithmetic.count - start, function_evaluations=evaluations)
    rows = [(0, x_prev, f_prev, ""), (1, x, fx, abs(x - x_prev))]
    steps = [{"x": float(x_prev), "fx": float(f_prev)}, {"x": float(x), "fx": float(fx)}]
    iterates, stop = [float(x_prev), float(x)], StopReason.MAX_ITERATIONS
    for n in range(2, max_iterations + 2):
        if fx == 0:
            stop = StopReason.EXACT_ZERO
            break
        denominator = fx - f_prev
        if denominator == 0:
            stop = StopReason.ZERO_DERIVATIVE
            break
        new = x - fx * (x - x_prev) / denominator
        if not _finite(new):
            stop = StopReason.DIVERGED
            break
        f_new = _evaluate(problem.f, arithmetic, new)
        evaluations += 1
        if f_new is None:
            stop = StopReason.OUT_OF_DOMAIN
            break
        dx = abs(new - x)
        x_prev, f_prev, x, fx = x, fx, new, f_new
        rows.append((n, x, fx, dx))
        steps.append({"x": float(x), "fx": float(fx)})
        iterates.append(float(x))
        if dx <= precision:
            stop = StopReason.PRECISION_REACHED
            break
    hypotheses, bounds = (), ()
    if not stop.failure:
        check = certificate(problem, float(x), precision)
        hypotheses = (check,)
        other, bounds = _certified_bound(problem, float(x), precision, check)
        hypotheses = hypotheses + other
    return MethodResult("secant", x, IterationTable("Iterations", SECANT_COLUMNS, tuple(rows)), stop, steps=tuple(steps),
                        hypotheses=hypotheses, bounds=bounds, operations=arithmetic.count - start,
                        function_evaluations=evaluations, iterates=tuple(iterates))

# ------------------------------------------------------------------------------
# Newton's method for systems (chapter 2, section 5)
# ------------------------------------------------------------------------------
NEWTON_SYSTEM_COLUMNS = (Column("k", "k"), Column("x", r"x^{(k)}"), Column("F", r"F(x^{(k)})"),
                         Column("dx", r"\max_i |x_i^{(k)} - x_i^{(k-1)}|"))

def newton_system(problem: NonlinearSystemProblem, precision: float, arithmetic: Arithmetic = DOUBLE,
                  max_iterations: int = 50) -> MethodResult:
    """
    Newton's method for F(x) = 0 in R^n. Humes et al. (1984) 2.5, (5.4), Example 5.1: the linear system
    J(x^(k)) [x^(k+1) - x^(k)] = -F(x^(k)) is solved by Gaussian elimination with partial pivoting (chapter 3), never
    by inverting J. Stops when max_i |x_i^(k+1) - x_i^(k)| <= delta (the book gives no criterion: the scalar Newton's).
    """
    start = arithmetic.count.copy()
    names, n = problem.variables, len(problem.variables)
    x = [arithmetic.number(v) for v in problem.x0]

    def evaluate(expression, point):
        try:
            value = expression(arithmetic, **dict(zip(names, point, strict=True)))
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointRangeError):
            return None
        return value if _finite(value) else None

    rows, steps, evaluations = [], [], 0
    stop, dx = StopReason.MAX_ITERATIONS, ""
    for k in range(max_iterations + 1):
        F = [evaluate(f, x) for f in problem.F]
        evaluations += 1
        rows.append((k, tuple(x), tuple(F), dx))
        steps.append({"x": tuple(float(v) for v in x)})
        if any(v is None for v in F):
            stop = StopReason.OUT_OF_DOMAIN
            break
        if isinstance(dx, Real) and dx <= precision:
            stop = StopReason.PRECISION_REACHED
            break
        if k == max_iterations:
            break
        J = [[evaluate(d, x) for d in row] for row in problem.J]
        if any(v is None for row in J for v in row):
            stop = StopReason.OUT_OF_DOMAIN
            break
        delta = linear_systems.solve([[v.fraction() for v in row] for row in J], [(-v).fraction() for v in F], arithmetic)
        if delta is None:
            stop = StopReason.SINGULAR
            break
        new = [a + d for a, d in zip(x, delta, strict=True)]
        if any(not _finite(v) for v in new):
            stop = StopReason.DIVERGED
            break
        dx = max((abs(a - b) for a, b in zip(new, x, strict=True)), key=lambda v: v.fraction())
        x = new
    bounds = ()
    if problem.exact is not None and stop is StopReason.PRECISION_REACHED:
        actual = max(abs(float(v) - e) for v, e in zip(x, problem.exact, strict=True))
        bounds = (ErrorBound("Error against the exact solution (measured)", r"\max_i |\bar{x}_i - x_i^{(k)}|",
                             bound=float("inf"), actual=actual),)
    errors = tuple(max(abs(float(v) - e) for v, e in zip(row[1], problem.exact, strict=True)) for row in rows) \
        if problem.exact is not None else ()
    return MethodResult("newton_system", tuple(x), IterationTable("Iterations", NEWTON_SYSTEM_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), bounds=bounds, operations=arithmetic.count - start,
                        function_evaluations=evaluations * n, errors=errors)
