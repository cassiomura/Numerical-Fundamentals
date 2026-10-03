# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: analysis.py
# ==============================================================================
"""
Runs the cases and builds the Compare views of each chapter, for the window, the
tests and scripts alike: run_case gives the MethodResult of a case (the record of
its method), note_consistency checks it against the case's note and answer key,
and compare_chapter gives the views that put the chapter's methods side by side.
"""
import math
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np

from numerical_fundamentals import integration, interpolation, linear_systems
from numerical_fundamentals.cases import CASES_DIR, Case, build_problem, number, read_chapter
from numerical_fundamentals.convergence import STARTING_POINTS, errors, method_order
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.records import floating_point as floating_point_records
from numerical_fundamentals.records import integration as integration_records
from numerical_fundamentals.records import interpolation as interpolation_records
from numerical_fundamentals.records import least_squares as least_squares_records
from numerical_fundamentals.records import linear_systems as linear_records
from numerical_fundamentals.records import ode as ode_records
from numerical_fundamentals.records import roots as root_records
from numerical_fundamentals.results import Column, IterationTable, MethodResult

METHODS: dict[str, Callable] = {
    "represent_in_base": floating_point_records.represent_in_base, "exponential_series": floating_point_records.exponential_series,
    "fixed_point": root_records.fixed_point, "newton": root_records.newton, "secant": root_records.secant,
    "newton_system": root_records.newton_system, "gaussian_elimination": linear_records.gaussian_elimination,
    "lu_decomposition": linear_records.lu_decomposition, "cholesky": linear_records.cholesky,
    "vandermonde": interpolation_records.vandermonde, "lagrange": interpolation_records.lagrange,
    "trapezoidal": integration_records.trapezoidal, "simpson": integration_records.simpson,
    "gauss_legendre": integration_records.gauss_legendre, "normal_equations": least_squares_records.normal_equations,
    "euler": ode_records.euler, "heun": ode_records.heun, "runge_kutta4": ode_records.runge_kutta4}
METHOD_TITLES = {
    "represent_in_base": "Representation in base B", "exponential_series": "Taylor series term by term",
    "fixed_point": "Fixed-point iteration", "newton": "Newton's method", "secant": "Secant method",
    "newton_system": "Newton's method for systems", "gaussian_elimination": "Gaussian elimination",
    "lu_decomposition": "PA = LU", "cholesky": "Cholesky, A = LLᵀ", "vandermonde": "Vandermonde system",
    "lagrange": "Lagrange's form", "trapezoidal": "Repeated trapezoidal rule", "simpson": "Repeated Simpson rule",
    "gauss_legendre": "Gauss-Legendre", "normal_equations": "Normal equations", "euler": "Euler's method",
    "heun": "Heun's method (Runge-Kutta 2)", "runge_kutta4": "Runge-Kutta 4"}

def run_case(case: Case, **overrides) -> MethodResult:
    return METHODS[case.method](case.problem, **{**case.parameters, **overrides})

# ------------------------------------------------------------------------------
# Answer keys and notes
# ------------------------------------------------------------------------------
def final_value(result: MethodResult):
    if isinstance(result.value, floating_point_records.Representation):
        return result.value.value
    return result.value

def _is_number(value) -> bool:
    try:
        Fraction(str(value))
    except ValueError:
        return False
    return True

def _text(value) -> str:
    if isinstance(value, (tuple, list)):
        return "(" + ", ".join(_text(v) for v in value) + ")"
    return repr(float(value)) if isinstance(value, float) else str(value)

def decimals(text: str) -> int:
    """How many decimal places a printed number shows: 0.72 -> 2, 1.80618 -> 5, 4 -> 0."""
    mantissa, _, exponent = text.lower().partition("e")
    places = len(mantissa.partition(".")[2])
    return max(0, places - int(exponent or 0))

def _matches(expected, actual, tolerance: float) -> bool:
    """A printed number against a computed one. Tolerance 0: every printed digit must agree, i.e. the computed value
    rounded to the printed decimal places is the printed number (0.7199999999999995 matches 0.72; 3.5933116563
    does not match 3.5933118). A positive tolerance: a relative one, for keys printed with fewer digits than they
    were checked to."""
    if isinstance(expected, (tuple, list)):          # a vector or a matrix: element by element
        return (isinstance(actual, (tuple, list)) and len(actual) == len(expected)
                and all(_matches(e, a, tolerance) for e, a in zip(expected, actual, strict=True)))
    if not _is_number(expected):
        return str(actual) == str(expected)
    if actual is None or isinstance(actual, str):
        return False
    want = Fraction(str(expected))
    if tolerance == 0:
        return round(Fraction(actual), decimals(str(expected))) == want
    return abs(Fraction(actual) - want) <= Fraction(tolerance) * max(1, abs(want))

def check_answer_key(case: Case, result: MethodResult) -> list[str]:
    key, problems = case.answer_key, []
    if key is None:
        return problems
    for r, row in enumerate(key.rows):
        if r >= len(result.table.rows):
            problems.append(f"row {r}: missing")
            continue
        for column, expected in zip(key.columns, row, strict=True):
            actual = result.table.column(column)[r]
            if not _matches(expected, actual, key.tolerance):
                problems.append(f"row {r}, {column}: expected {expected}, got {_text(actual)}")
    if key.rows and key.complete and len(result.table.rows) != len(key.rows):
        problems.append(f"{len(result.table.rows)} rows, the answer key has {len(key.rows)}")
    if key.value is not None:
        value = final_value(result)
        if value is None or not _matches(key.value, value, key.tolerance):
            problems.append(f"value: expected {key.value}, got {None if value is None else _text(value)}")
    return problems

def note_consistency(case: Case, result: MethodResult) -> str | None:
    mismatches = check_answer_key(case, result)
    bounds_hold = all(bound.satisfied for bound in result.bounds)
    kind = case.note.kind
    if kind == "verified":
        if result.failed:
            return f"verified, but the method failed: {result.stop_reason.text}"
        if not bounds_hold:
            return "verified, but an error bound does not hold"
        if mismatches:
            return "verified, but the answer key differs: " + "; ".join(mismatches)
    elif kind == "expected_failure":
        if not result.failed and bounds_hold:
            return "expected_failure, but the method succeeded and every bound holds"
        if mismatches:
            return "expected_failure, but the answer key differs: " + "; ".join(mismatches)
    elif kind == "known_difference":
        if case.answer_key is None:
            return "known_difference needs the answer key it differs from"
        if not mismatches:
            return "known_difference, but the answer key matches: make it verified"
    return None

# ------------------------------------------------------------------------------
# Compare views
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Series:
    label: str
    x: tuple[float, ...]
    y: tuple[float, ...]

@dataclass(frozen=True)
class CompareView:
    axis: str                       # "convergence", "cost", "robustness" or "conditioning"
    title: str
    kind: str                       # "lines", "loglog", "bars" or "table"
    xlabel: str = ""
    ylabel: str = ""
    log_y: bool = False
    series: tuple[Series, ...] = ()
    table: IterationTable | None = None
    note: str = ""

def compare_chapter(chapter: int, root: Path = CASES_DIR) -> tuple[CompareView, ...]:
    spec = read_chapter(chapter, root).get("compare")
    if not spec:
        return ()
    builders = {2: _compare_roots, 3: _compare_linear, 4: _compare_least_squares, 5: _compare_interpolation,
                6: _compare_integration, 7: _compare_ode}
    return builders[chapter](spec)

# ------------------------------------------------------------------------------
# Chapter 2
# ------------------------------------------------------------------------------
def _root_problem(table: dict):
    return build_problem({"kind": "root", **{k: v for k, v in table.items() if k != "title"}})

def _convergence(runs: dict[str, MethodResult], exact: float) -> CompareView:
    series, orders = [], []
    for name, result in runs.items():
        errs = errors(result.iterates, exact)
        points = [(n, e) for n, e in enumerate(errs) if e > 0]
        series.append(Series(METHOD_TITLES[name], tuple(p[0] for p in points), tuple(p[1] for p in points)))
        order = method_order(name, result.iterates, exact)
        orders.append(f"{METHOD_TITLES[name]}: {order:.2f}" if order is not None else f"{METHOD_TITLES[name]}: n/a")
    return CompareView("convergence", "Error against iteration", "lines", "iteration n", r"$|\bar{x} - x_n|$", True,
                       tuple(series), note="Observed order p: " + ", ".join(orders))

COST_COLUMNS = (Column("method", "method"), Column("iterations", "n"), Column("evaluations", r"\mathrm{evaluations\ of}\ f,\ f'"),
                Column("error", r"|\bar{x} - \tilde{x}|"))

def _cost(runs: dict[str, MethodResult], exact: float) -> CompareView:
    rows = []
    for name, result in runs.items():
        rows.append((METHOD_TITLES[name], len(result.iterates) - STARTING_POINTS.get(name, 0), result.function_evaluations,
                     abs(exact - float(result.value)) if result.value is not None else ""))
    bars = tuple(Series(row[0], (0.0,), (float(row[2]),)) for row in rows)
    return CompareView("cost", "Evaluations to reach the precision", "bars", "", "evaluations", False, bars,
                       IterationTable("Cost", COST_COLUMNS, tuple(rows)),
                       note="Newton evaluates f and f' at every step; the secant method only f, and pays with a lower order.")

NEEDS = {"fixed_point": ("phi", "x0"), "newton": ("df", "x0"), "secant": ("x0", "x1")}

def _outcome(name: str, result: MethodResult, exact: float | None) -> str:
    if result.stop_reason.failure:
        return result.stop_reason.value.replace("_", " ")
    if exact is not None and (result.value is None or abs(float(result.value) - exact) > 1e-6):
        return "another root"
    return f"converged in {len(result.iterates) - STARTING_POINTS.get(name, 0)}"

def _robustness(items: list[dict], methods: dict) -> CompareView:
    columns = (Column("problem", "problem"),) + tuple(Column(name, METHOD_TITLES[name]) for name in methods)
    rows = []
    for item in items:
        problem = _root_problem(item)
        cells = [item["title"]]
        for name, params in methods.items():
            if any(getattr(problem, field) is None for field in NEEDS[name]):
                cells.append("n/a")
                continue
            cells.append(_outcome(name, METHODS[name](problem, **params), problem.exact))
        rows.append(tuple(cells))
    return CompareView("robustness", "Hard problems", "table", table=IterationTable("Robustness", columns, tuple(rows)),
                       note="n/a: the problem gives no data for that method (e.g. no iteration function).")

def _compare_roots(spec: dict) -> tuple[CompareView, ...]:
    problem = _root_problem(spec["problem"])
    runs = {name: METHODS[name](problem, **params) for name, params in spec["methods"].items()}
    builders = {"convergence": lambda: _convergence(runs, problem.exact), "cost": lambda: _cost(runs, problem.exact),
                "robustness": lambda: _robustness(spec["robustness"], spec["methods"])}
    return tuple(builders[axis]() for axis in spec["axes"])

# ------------------------------------------------------------------------------
# Chapter 3
# ------------------------------------------------------------------------------
def _linear_problem(item: dict):
    return build_problem({"kind": "linear_system", **{k: item[k] for k in ("A", "b", "exact", "x0") if k in item}})

def _max_error(x, exact) -> float:
    return max(abs(float(v) - e) for v, e in zip(x, exact, strict=True))

def _cramer_operations(n: int) -> int:
    """S_n of the book (section 1): A_n = n - 1 + n A_{n-1}, M_n = n + n M_{n-1}, S_n = (n + 1)(A_n + M_n) + n."""
    additions = multiplications = 0
    for m in range(2, n + 1):
        additions, multiplications = m - 1 + m * additions, m + m * multiplications
    return (n + 1) * (additions + multiplications) + n

def _linear_cost(spec: dict) -> CompareView:
    sizes = [int(n) for n in spec["sizes"]]
    x = tuple(float(n) for n in sizes)
    series = (Series("Cramer's rule (S_n)", x, tuple(float(_cramer_operations(n)) for n in sizes)),
              Series("Gaussian elimination, G_n = (4n³ + 9n² − 7n)/6", x,
                     tuple(float(linear_records.elimination_operations(n)) for n in sizes)),
              Series("PA = LU, the factorization alone", x, tuple(float(linear_records.lu_factor_operations(n)) for n in sizes)),
              Series("Cholesky A = LLᵀ, n(n + 1)(2n + 1)/6", x,
                     tuple(float(linear_records.cholesky_factor_operations(n)) for n in sizes)))
    return CompareView("cost", "Operations against the order n", "lines", "order n", "operations", True, series,
                       note="Cramer's rule with Laplace expansion grows like (n + 1)!, elimination like 2n³/3. The "
                       "factorization PA = LU is elimination without the right-hand side, and for a symmetric positive "
                       "definite matrix Cholesky needs about half of it, n³/3. The book's Table 1.1 prints M_8 = 62280 for "
                       "69280 and carries the slip into n = 9, 10 and 20.")

def _linear_outcome(result: MethodResult, exact) -> str:
    if result.stop_reason.failure or exact is None or result.value is None:
        return result.stop_reason.value.replace("_", " ")
    return f"error {_max_error(result.value, exact):.2g}"

LINEAR_RUNS = {"No pivoting": ("gaussian_elimination", {"pivoting": "none"}),
               "PA = LU": ("lu_decomposition", {}),
               "Cholesky": ("cholesky", {})}

def _linear_robustness(items: list[dict]) -> CompareView:
    columns = (Column("problem", "problem"),) + tuple(Column(label, label) for label in LINEAR_RUNS)
    rows = []
    for item in items:
        problem = _linear_problem(item)
        cells = [item["title"]]
        for method, parameters in LINEAR_RUNS.values():
            cells.append(_linear_outcome(METHODS[method](problem, **parameters), problem.exact))
        rows.append(tuple(cells))
    return CompareView("robustness", "Hard systems", "table", table=IterationTable("Robustness", columns, tuple(rows)),
                       note="error: max |x-bar_i - x_i| of the answer, in IEEE double. A tiny pivot destroys elimination "
                       "without pivoting; Cholesky needs a symmetric positive definite matrix and never pivots; an "
                       "ill-conditioned matrix loses about log10 κ digits whatever the direct method; a singular matrix, "
                       "such as a structure without supports, stops all of them at a zero pivot.")

def _compare_linear(spec: dict) -> tuple[CompareView, ...]:
    builders = {"cost": lambda: _linear_cost(spec["cost"]),
                "robustness": lambda: _linear_robustness(spec["robustness"])}
    return tuple(builders[axis]() for axis in spec["axes"])

# ------------------------------------------------------------------------------
# Chapter 4
# ------------------------------------------------------------------------------
def _compare_least_squares(spec: dict) -> tuple[CompareView, ...]:
    return tuple(_least_squares_conditioning(spec["conditioning"]) for axis in spec["axes"] if axis == "conditioning")

def _least_squares_conditioning(spec: dict) -> CompareView:
    """The condition number of the normal system on [a, b] against the degree: the monomials 1, x, ..., x^m (on [0, 1]
    their Gram matrix is Hilbert's) against the Legendre polynomials moved to [a, b] (a diagonal matrix)."""
    from numerical_fundamentals.least_squares import continuous_inner_product
    a, b = (number(v) for v in spec["interval"])
    t = f"(2*(x - {a})/{b - a} - 1)"
    legendre = ["1", t]
    for k in range(2, int(max(spec["degrees"])) + 1):          # k P_k = (2k - 1) t P_(k-1) - (k - 1) P_(k-2)
        legendre.append(f"((2*{k} - 1)*{t}*({legendre[-1]}) - ({k} - 1)*({legendre[-2]}))/{k}")
    bases = {"Monomials 1, x, …, xᵐ": [f"x^{k}" for k in range(int(max(spec["degrees"])) + 1)],
             "Legendre polynomials P₀, …, Pₘ": legendre}
    inner = continuous_inner_product(a, b)
    series = []
    for label, texts in bases.items():
        xs, ys = [], []
        for m in spec["degrees"]:
            basis = [parse(g, ("x",)).value_at for g in texts[: int(m) + 1]]
            gram = np.array([[inner(u, v) for v in basis] for u in basis])
            try:
                kappa = linear_systems.condition_number(gram)
            except linear_systems.SingularMatrixError:
                continue
            xs.append(float(m))
            ys.append(float(kappa))
        series.append(Series(label, tuple(xs), tuple(ys)))
    return CompareView("conditioning", "Condition number of the normal system against the degree", "lines", "degree m",
                       r"$\kappa_\infty\left((g_l\,|\,g_k)\right)$", True, tuple(series),
                       note=f"Continuous inner product on [{spec['interval'][0]}, {spec['interval'][1]}]. The monomials look "
                       "more and more alike as the degree grows: their Gram matrix (Hilbert's on [0, 1]) loses about one "
                       "digit per degree. An orthogonal basis makes the system diagonal, κ = 2m + 1.")

# ------------------------------------------------------------------------------
# Chapter 5
# ------------------------------------------------------------------------------
def piecewise_interpolant(nodes, values, degree: int) -> Callable[[float], float]:
    """The finite element interpolant: consecutive groups of degree + 1 nodes (sharing their end nodes) each carry
    their own Lagrange polynomial, P1 (linear) or P2 (quadratic) elements."""
    if (len(nodes) - 1) % degree:
        raise ValueError(f"{len(nodes)} nodes do not split into elements of degree {degree}")
    elements = [(nodes[k + degree], nodes[k:k + degree + 1], values[k:k + degree + 1]) for k in range(0, len(nodes) - 1, degree)]

    def p(x: float) -> float:
        for high, element_nodes, element_values in elements:
            if x <= high:
                return interpolation.lagrange(element_nodes, element_values, x)
        return interpolation.lagrange(elements[-1][1], elements[-1][2], x)
    return p

def _compare_interpolation(spec: dict) -> tuple[CompareView, ...]:
    return tuple(_interpolation_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")

def _interpolation_convergence(spec: dict) -> CompareView:
    """Maximum error on the interval against the number of nodes: one global polynomial through equally spaced
    nodes, against the piecewise linear (P1) and quadratic (P2) interpolants of finite elements on the same nodes."""
    f = parse(spec["f"], ("x",))
    low, high = (number(v) for v in spec["interval"])
    grid = [low + (high - low) * k / 1000 for k in range(1001)]
    exact = [f.value_at(x) for x in grid]
    builders = {"One polynomial (degree n − 1)": lambda xs, ys: (lambda x: interpolation.lagrange(xs, ys, x)),
                "Piecewise linear, P1": lambda xs, ys: piecewise_interpolant(xs, ys, 1),
                "Piecewise quadratic, P2": lambda xs, ys: piecewise_interpolant(xs, ys, 2)}
    series = []
    for label, build in builders.items():
        xs_plot, ys_plot = [], []
        for n in spec["nodes"]:
            nodes = [low + (high - low) * k / (int(n) - 1) for k in range(int(n))]
            p = build(nodes, [f.value_at(x) for x in nodes])
            xs_plot.append(float(n))
            ys_plot.append(max(abs(e - p(x)) for x, e in zip(grid, exact, strict=True)))
        series.append(Series(label, tuple(xs_plot), tuple(ys_plot)))
    return CompareView("convergence", "Maximum error against the number of nodes", "lines", "nodes",
                       r"$\max_I |f(x) - p(x)|$", True, tuple(series),
                       note=f"f(x) = {spec['f']} on [{spec['interval'][0]}, {spec['interval'][1]}], equally spaced nodes. "
                       "The single polynomial diverges (Runge); the finite element interpolants converge like h² (P1) and "
                       "h³ (P2): the error estimate of the method, ‖u − u_h‖ ≤ C h^(p+1).")

# ------------------------------------------------------------------------------
# Chapter 6
# ------------------------------------------------------------------------------
def _compare_integration(spec: dict) -> tuple[CompareView, ...]:
    return tuple(_integration_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")

def _integration_convergence(spec: dict) -> CompareView:
    """Error against the number of evaluations of f, the cost of every rule: trapezoids (n + 1), Simpson (n + 1, n
    even) and Gauss-Legendre (n points)."""
    problem = build_problem({"kind": "integration", **{k: v for k, v in spec.items() if k != "evaluations"}})
    f, (a, b) = problem.f.value_at, problem.interval
    runs = {"Repeated trapezoidal rule": (lambda m: integration.trapezoidal(f, a, b, m - 1), lambda m: m >= 2),
            "Repeated Simpson rule": (lambda m: integration.simpson(f, a, b, m - 1), lambda m: m >= 3 and (m - 1) % 2 == 0),
            "Gauss-Legendre": (lambda m: integration.gauss_legendre(f, a, b, m), lambda m: m >= 1)}
    series = []
    for label, (rule, allowed) in runs.items():
        xs, ys = [], []
        for m in (int(v) for v in spec["evaluations"]):
            if not allowed(m):
                continue
            error = abs(rule(m) - problem.exact)
            if error > 0:
                xs.append(float(m))
                ys.append(error)
        series.append(Series(label, tuple(xs), tuple(ys)))
    return CompareView("convergence", "Error against the evaluations of f", "lines", "evaluations of f",
                       r"$\left|\int_a^b f - I\right|$", True, tuple(series),
                       note=f"The integral of {spec['f']} over [{spec['interval'][0]}, {spec['interval'][1]}]. Trapezoids "
                       "lose a factor 4 when n doubles (h²), Simpson 16 (h⁴); Gauss-Legendre, exact to degree 2n − 1, "
                       "reaches the double precision with a handful of points.")

# ------------------------------------------------------------------------------
# Chapter 7
# ------------------------------------------------------------------------------
def _compare_ode(spec: dict) -> tuple[CompareView, ...]:
    return tuple(_ode_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")

def _ode_convergence(spec: dict) -> CompareView:
    """The error at t_F against the step h, on a log-log scale: the slope is the order of the method."""
    problem = build_problem({"kind": "ode", **{k: v for k, v in spec.items() if k != "steps"}})
    series, orders = [], []
    for name in ("euler", "heun", "runge_kutta4"):
        hs, errs = [], []
        for n in spec["steps"]:
            result = METHODS[name](problem, steps=int(n))
            if result.errors and result.errors[-1] > 0:
                hs.append((problem.interval[1] - problem.interval[0]) / int(n))
                errs.append(result.errors[-1])
        series.append(Series(METHOD_TITLES[name], tuple(hs), tuple(errs)))
        if len(errs) >= 2:
            orders.append(f"{METHOD_TITLES[name]}: {math.log(errs[-2] / errs[-1]) / math.log(hs[-2] / hs[-1]):.2f}")
    return CompareView("convergence", "Error at the end against the step h", "loglog", "step h",
                       r"$\max_i |y_i(t_F) - y_{n,i}|$", True, tuple(series),
                       note="Observed order (slope of the last segment): " + ", ".join(orders) + ". Halving h divides the "
                       "error by 2, 4 and 16: Runge-Kutta 4 costs four evaluations of F per step and still wins by far.")
