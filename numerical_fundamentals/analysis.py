# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: analysis.py
# ==============================================================================
"""
Runs the cases and the Compare views, independent of any user interface. The
window, the tests and your own scripts all go through these functions:

    from numerical_fundamentals.analysis import run_case
    from numerical_fundamentals.cases import load_cases
    case = next(c for c in load_cases(2) if c.name == "Bisection_sqrt5")
    result = run_case(case)
    print(result.table.rows[-1], result.stop_reason.text)
"""
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from numerical_fundamentals import floating_point, integration, interpolation, least_squares, linear_systems, ode, roots
from numerical_fundamentals.arithmetic import (Arithmetic, DoubleArithmetic, ExactArithmetic, FloatingPointSystem, Real,
                                               Rounding)
from numerical_fundamentals.cases import CASES_DIR, Case, build_problem, number, read_chapter
from numerical_fundamentals.convergence import STARTING_POINTS, errors, method_order
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.problems import ExpressionProblem, LinearSystemProblem
from numerical_fundamentals.results import Column, IterationTable, MethodResult

METHODS: dict[str, Callable] = {
    "evaluate_stepwise": floating_point.evaluate_stepwise, "represent_in_base": floating_point.represent_in_base,
    "enumerate_system": floating_point.enumerate_system, "isolate_by_table": roots.isolate_by_table,
    "bisection": roots.bisection, "fixed_point": roots.fixed_point,
    "fixed_point_prescribed_precision": roots.fixed_point_prescribed_precision, "newton": roots.newton, "secant": roots.secant,
    "newton_system": roots.newton_system, "gaussian_elimination": linear_systems.gaussian_elimination,
    "lu_decomposition": linear_systems.lu_decomposition, "iterative_refinement": linear_systems.iterative_refinement,
    "inverse": linear_systems.inverse, "gauss_seidel": linear_systems.gauss_seidel, "jacobi": linear_systems.jacobi,
    "sassenfeld": linear_systems.sassenfeld, "vandermonde": interpolation.vandermonde, "lagrange": interpolation.lagrange,
    "trapezoidal": integration.trapezoidal, "simpson": integration.simpson, "gauss_legendre": integration.gauss_legendre,
    "normal_equations": least_squares.normal_equations, "euler": ode.euler, "heun": ode.heun,
    "runge_kutta4": ode.runge_kutta4}
METHOD_TITLES = {
    "evaluate_stepwise": "Operations step by step", "represent_in_base": "Representation in base B",
    "enumerate_system": "Floating-point system", "isolate_by_table": "Isolation by a sign table", "bisection": "Bisection",
    "fixed_point": "Fixed-point iteration", "fixed_point_prescribed_precision": "Fixed point, prescribed precision",
    "newton": "Newton's method", "secant": "Secant method", "newton_system": "Newton's method for systems",
    "gaussian_elimination": "Gaussian elimination", "lu_decomposition": "PA = LU", "iterative_refinement": "Iterative refinement",
    "inverse": "Inverse by elimination", "gauss_seidel": "Gauss-Seidel", "jacobi": "Jacobi (beyond the book)",
    "sassenfeld": "Sassenfeld's criterion", "vandermonde": "Vandermonde system", "lagrange": "Lagrange's form",
    "trapezoidal": "Repeated trapezoidal rule", "simpson": "Repeated Simpson rule", "gauss_legendre": "Gauss-Legendre",
    "normal_equations": "Normal equations", "euler": "Euler's method", "heun": "Heun's method (Runge-Kutta 2)",
    "runge_kutta4": "Runge-Kutta 4"}
NO_ARITHMETIC = {"represent_in_base", "enumerate_system", "sassenfeld"}

def make_arithmetic(spec: dict | None) -> Arithmetic:
    if spec is None:
        return DoubleArithmetic()
    if spec.get("exact"):
        return ExactArithmetic()
    return FloatingPointSystem(int(spec.get("base", 10)), int(spec["digits"]), spec.get("min_exponent"), spec.get("max_exponent"),
                               Rounding(spec.get("rounding", "round")))

def run_case(case: Case, arithmetic: Arithmetic | None = None, **overrides) -> MethodResult:
    function, parameters = METHODS[case.method], {**case.parameters, **overrides}
    if case.method in NO_ARITHMETIC:
        return function(case.problem, **parameters)
    return function(case.problem, arithmetic=arithmetic if arithmetic is not None else make_arithmetic(case.arithmetic),
                    **parameters)

# ------------------------------------------------------------------------------
# Answer keys and notes
# ------------------------------------------------------------------------------
def final_value(result: MethodResult):
    if isinstance(result.value, floating_point.StepwiseValue):
        return result.value.result
    if isinstance(result.value, floating_point.Representation):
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
    return repr(float(value)) if isinstance(value, Real) else str(value)

def _matches(expected, actual, tolerance: float) -> bool:
    if isinstance(expected, (tuple, list)):          # a vector or a matrix: element by element
        return (isinstance(actual, (tuple, list)) and len(actual) == len(expected)
                and all(_matches(e, a, tolerance) for e, a in zip(expected, actual, strict=True)))
    if not _is_number(expected):
        return str(actual) == str(expected)
    if actual is None or isinstance(actual, str):
        return False
    want = Fraction(str(expected))
    got = actual.fraction() if isinstance(actual, Real) else Fraction(actual)
    return got == want if tolerance == 0 else abs(got - want) <= Fraction(tolerance) * max(1, abs(want))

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
    axis: str                       # "convergence", "cost", "robustness" or "rounding"
    title: str
    kind: str                       # "lines", "bars" or "table"
    xlabel: str = ""
    ylabel: str = ""
    log_y: bool = False
    series: tuple[Series, ...] = ()
    table: IterationTable | None = None
    note: str = ""

def _root_problem(table: dict):
    return build_problem({"kind": "root", **{k: v for k, v in table.items() if k != "title"}})

def _runs(problem, methods: dict, arithmetic_factory=DoubleArithmetic) -> dict[str, MethodResult]:
    return {name: METHODS[name](problem, arithmetic=arithmetic_factory(), **params) for name, params in methods.items()}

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

COST_COLUMNS = (Column("method", "method"), Column("iterations", "n"), Column("evaluations", r"\mathrm{evaluations}"),
                Column("additions", r"+,\ -"), Column("multiplications", r"\times"), Column("divisions", r"\div"),
                Column("functions", r"\sin,\ \exp\ldots"), Column("total", r"\mathrm{total}"), Column("error", r"|\bar{x} - \tilde{x}|"))

def _cost(runs: dict[str, MethodResult], exact: float) -> CompareView:
    rows = []
    for name, result in runs.items():
        ops = result.operations
        rows.append((METHOD_TITLES[name], len(result.iterates) - STARTING_POINTS.get(name, 0), result.function_evaluations, ops.additions, ops.multiplications,
                     ops.divisions, ops.functions, ops.total, abs(exact - float(result.value)) if result.value is not None else ""))
    bars = tuple(Series(row[0], (0.0,), (float(row[7]),)) for row in rows)
    return CompareView("cost", "Operations to reach the precision", "bars", "", "operations", False, bars,
                       IterationTable("Cost", COST_COLUMNS, tuple(rows)),
                       note="Newton evaluates f and f' at every step; the secant method only f.")

NEEDS = {"bisection": ("interval",), "fixed_point": ("phi", "x0"), "newton": ("df", "x0"), "secant": ("x0", "x1")}

def _outcome(name: str, result: MethodResult, exact: float | None) -> str:
    if result.stop_reason.failure:
        return result.stop_reason.value.replace("_", " ")
    if exact is None:
        return "false root"
    if result.value is None or abs(float(result.value) - exact) > 1e-6:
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
            cells.append(_outcome(name, METHODS[name](problem, arithmetic=DoubleArithmetic(), **params), problem.exact))
        rows.append(tuple(cells))
    return CompareView("robustness", "Hard problems", "table", table=IterationTable("Robustness", columns, tuple(rows)),
                       note="n/a: the problem gives no data for that method (e.g. no iteration function).")

def _rounding_roots(problem, methods: dict, digits: list[int]) -> CompareView:
    series = []
    for name in methods:
        xs, ys = [], []
        for t in digits:
            precision = 0.5 * 10.0 ** (1 - t)
            parameters = {k: v for k, v in methods[name].items() if k != "precision"}
            key = "delta" if name == "fixed_point_prescribed_precision" else "precision"
            result = METHODS[name](problem, arithmetic=FloatingPointSystem(digits=t), **{key: precision}, **parameters)
            if result.value is not None:
                xs.append(float(t))
                ys.append(max(abs(float(result.value) - problem.exact), 1e-17))
        series.append(Series(METHOD_TITLES[name], tuple(xs), tuple(ys)))
    return CompareView("rounding", "Final error against the number of digits", "lines", "digits t",
                       r"$|\bar{x} - \tilde{x}|$", True, tuple(series),
                       note="Each method stops at the precision 0.5 · 10^(1−t) of its arithmetic.")

def _rounding_floating_point(spec: dict) -> CompareView:
    exact = number(spec["exact"])
    series = []
    for item in spec["series"]:
        expression = parse(item["expression"], variables=())
        for rounding in spec.get("roundings", ["round"]):
            xs, ys = [], []
            for t in spec["digits"]:
                result = floating_point.evaluate_stepwise(ExpressionProblem(expression),
                                                          FloatingPointSystem(digits=t, rounding=Rounding(rounding)))
                xs.append(float(t))
                ys.append(max(abs(exact - float(result.value.result)), 1e-17))
            series.append(Series(f"{item['label']}, {rounding}", tuple(xs), tuple(ys)))
    reference = tuple(0.5 * 10.0 ** (1 - t) * exact for t in spec["digits"])
    series.append(Series("u · S (one rounding)", tuple(float(t) for t in spec["digits"]), reference))
    return CompareView("rounding", "Error of the same sum in two orders", "lines", "digits t", "error", True, tuple(series),
                       note="Many roundings accumulate; the order of the operations decides how much.")

def compare_chapter(chapter: int, root: Path = CASES_DIR) -> tuple[CompareView, ...]:
    spec = read_chapter(chapter, root).get("compare")
    if not spec:
        return ()
    if chapter == 1:
        return (_rounding_floating_point(spec["rounding"]),)
    if chapter == 3:
        return _compare_linear(spec)
    if chapter == 4:
        return tuple(_least_squares_conditioning(spec["conditioning"]) for axis in spec["axes"] if axis == "conditioning")
    if chapter == 7:
        return tuple(_ode_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")
    if chapter == 5:
        return tuple(_interpolation_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")
    if chapter == 6:
        return tuple(_integration_convergence(spec["convergence"]) for axis in spec["axes"] if axis == "convergence")
    problem = _root_problem(spec["problem"])
    runs = _runs(problem, spec["methods"])
    builders = {"convergence": lambda: _convergence(runs, problem.exact), "cost": lambda: _cost(runs, problem.exact),
                "robustness": lambda: _robustness(spec["robustness"], spec["methods"]),
                "rounding": lambda: _rounding_roots(problem, spec["methods"], spec["rounding"]["digits"])}
    return tuple(builders[axis]() for axis in spec["axes"])

# ------------------------------------------------------------------------------
# Compare views of chapter 3
# ------------------------------------------------------------------------------
def _linear_problem(item: dict) -> LinearSystemProblem:
    return build_problem({"kind": "linear_system", **{k: item[k] for k in ("A", "b", "exact", "x0") if k in item}})

def _digits(item: dict) -> Arithmetic:
    return FloatingPointSystem(digits=int(item["digits"])) if "digits" in item else DoubleArithmetic()

def _max_error(x, exact) -> float:
    return max(abs(float(v) - e) for v, e in zip(x, exact, strict=True))

def _linear_convergence(items: list[dict]) -> CompareView:
    series = []
    for item in items:
        problem = _linear_problem(item)
        result = METHODS[item["method"]](problem, arithmetic=_digits(item), precision=item["precision"])
        points = [(k, e) for k, e in enumerate(result.errors) if e > 0]
        series.append(Series(item["label"], tuple(float(p[0]) for p in points), tuple(p[1] for p in points)))
    return CompareView("convergence", "Error against iteration", "lines", "iteration k", r"$\max_i |\bar{x}_i - x_i^{(k)}|$",
                       True, tuple(series), note="Gauss-Seidel gains a fixed factor per iteration (for order 2 the ratio "
                       "|a12 a21 / (a11 a22)| of Prop. 8.1); refinement stops when the working precision is reached.")

def _cramer_operations(n: int) -> int:
    """S_n of the book (section 1): A_n = n - 1 + n A_{n-1}, M_n = n + n M_{n-1}, S_n = (n + 1)(A_n + M_n) + n."""
    additions = multiplications = 0
    for m in range(2, n + 1):
        additions, multiplications = m - 1 + m * additions, m + m * multiplications
    return (n + 1) * (additions + multiplications) + n

def _linear_cost(spec: dict) -> CompareView:
    sizes = [int(n) for n in spec["sizes"]]
    counted, formula, cramer, seidel = [], [], [], []
    for n in sizes:
        A = [[4 if i == j else (-1 if abs(i - j) == 1 else 0) for j in range(n)] for i in range(n)]
        b = [sum(row) for row in A]                            # solution (1, ..., 1)
        problem = _linear_problem({"A": A, "b": b, "exact": [1] * n})
        counted.append(float(linear_systems.gaussian_elimination(problem, DoubleArithmetic()).operations.total))
        formula.append(float((4 * n ** 3 + 9 * n ** 2 - 7 * n) // 6))
        cramer.append(float(_cramer_operations(n)))
        seidel.append(float(linear_systems.gauss_seidel(problem, DoubleArithmetic(), precision=1e-8).operations.total))
    x = tuple(float(n) for n in sizes)
    series = (Series("Gaussian elimination (counted)", x, tuple(counted)), Series("G_n = (4n³ + 9n² − 7n)/6", x, tuple(formula)),
              Series("Cramer's rule (S_n)", x, tuple(cramer)), Series("Gauss-Seidel to Var ≤ 1e-8 (counted)", x, tuple(seidel)))
    return CompareView("cost", "Operations against the order n", "lines", "order n", "operations", True, series,
                       note="Counted by the arithmetic on the tridiagonal system 4 on the diagonal, -1 beside it: the count "
                       "equals the book's G_n exactly. Cramer with Laplace expansion grows like (n + 1)!. (The book's Table 1.1 "
                       "prints M_8 = 62280 for 69280 and carries the slip into n = 9, 10 and 20.)")

def _linear_outcome(result: MethodResult, exact) -> str:
    if result.stop_reason.failure:
        return result.stop_reason.value.replace("_", " ")
    if exact is None or result.value is None:            # nothing to compare with: say only how it stopped
        return result.stop_reason.value.replace("_", " ")
    return f"error {_max_error(result.value, exact):.2g}"

LINEAR_RUNS = {"No pivoting": ("gaussian_elimination", {"pivoting": "none"}),
               "Partial pivoting": ("gaussian_elimination", {"pivoting": "partial"}),
               "Refinement": ("iterative_refinement", {"precision": 1e-3}),
               "Gauss-Seidel": ("gauss_seidel", {"precision": 1e-3, "max_iterations": 30})}

def _linear_robustness(items: list[dict]) -> CompareView:
    columns = (Column("problem", "problem"),) + tuple(Column(label, label) for label in LINEAR_RUNS)
    rows = []
    for item in items:
        problem = _linear_problem(item)
        cells = [item["title"]]
        for method, parameters in LINEAR_RUNS.values():
            cells.append(_linear_outcome(METHODS[method](problem, arithmetic=_digits(item), **parameters), problem.exact))
        rows.append(tuple(cells))
    return CompareView("robustness", "Hard systems", "table", table=IterationTable("Robustness", columns, tuple(rows)),
                       note="error: max |x-bar_i - x_i| of the answer. Pivoting helps unless the rows are badly scaled; "
                       "refinement recovers digits unless the system is ill-conditioned; Gauss-Seidel depends on the "
                       "order of the equations, and on a singular system it can stop on Var <= epsilon without any "
                       "solution (Example 8.6).")

def _linear_rounding(spec: dict) -> CompareView:
    problem = _linear_problem(spec)
    series = []
    for label, (method, parameters) in list(LINEAR_RUNS.items())[:3]:
        xs, ys = [], []
        for t in spec["digits"]:
            if method == "iterative_refinement":
                parameters = {"precision": 0.5 * 10.0 ** (1 - t)}
            result = METHODS[method](problem, arithmetic=FloatingPointSystem(digits=int(t)), **parameters)
            error = _max_error(result.value, problem.exact) if result.value is not None else 0.0
            if error > 0:                              # an exact answer has no point on a log scale: left out
                xs.append(float(t))
                ys.append(error)
        series.append(Series(label, tuple(xs), tuple(ys)))
    return CompareView("rounding", "Final error against the number of digits", "lines", "digits t",
                       r"$\max_i |\bar{x}_i - \tilde{x}_i|$", True, tuple(series),
                       note="A pivot of 1e-5 (rows 1e-5 x1 + x2 = 1, x1 + x2 = 2): without pivoting the multiplier 1e5 "
                       "wipes out the second row up to t = 4 and the error never goes below 1e-5; with partial pivoting "
                       "it follows the arithmetic. Example 4.1 shows the same at t = 3.")

def _compare_linear(spec: dict) -> tuple[CompareView, ...]:
    builders = {"convergence": lambda: _linear_convergence(spec["convergence"]), "cost": lambda: _linear_cost(spec["cost"]),
                "robustness": lambda: _linear_robustness(spec["robustness"]), "rounding": lambda: _linear_rounding(spec["rounding"])}
    return tuple(builders[axis]() for axis in spec["axes"])

# ------------------------------------------------------------------------------
# Compare view of chapter 5
# ------------------------------------------------------------------------------
def _interpolation_convergence(spec: dict) -> CompareView:
    """Maximum error on the interval against the number of nodes: one global polynomial through equally spaced
    nodes, against the piecewise linear (P1) and quadratic (P2) interpolants of finite elements on the same nodes."""
    f = parse(spec["f"], ("x",))
    low, high = (number(v) for v in spec["interval"])
    grid = [low + (high - low) * k / 2000 for k in range(2001)]
    exact = [f.value_at(x) for x in grid]
    builders = {"One polynomial (degree n − 1)": lambda xs, ys: interpolation.interpolant(xs, ys),
                "Piecewise linear, P1": lambda xs, ys: interpolation.piecewise_interpolant(xs, ys, 1),
                "Piecewise quadratic, P2": lambda xs, ys: interpolation.piecewise_interpolant(xs, ys, 2)}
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
# Compare view of chapter 6
# ------------------------------------------------------------------------------
def _integration_convergence(spec: dict) -> CompareView:
    """Error against the number of evaluations of f, the cost of every rule: trapezoids (n + 1), Simpson (n + 1, n
    even) and Gauss-Legendre (n points), in IEEE double."""
    problem = build_problem({"kind": "integration", **{k: v for k, v in spec.items() if k != "evaluations"}})
    runs = {"Repeated trapezoidal rule": ("trapezoidal", "subintervals", lambda m: m - 1),
            "Repeated Simpson rule": ("simpson", "subintervals", lambda m: m - 1 if (m - 1) % 2 == 0 else None),
            "Gauss-Legendre": ("gauss_legendre", "points", lambda m: m)}
    series = []
    for label, (method, parameter, size) in runs.items():
        xs, ys = [], []
        for m in spec["evaluations"]:
            value = size(int(m))
            if not value:
                continue
            result = METHODS[method](problem, arithmetic=DoubleArithmetic(), **{parameter: value})
            error = abs(float(result.value) - problem.exact)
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
# Compare view of chapter 4
# ------------------------------------------------------------------------------
def _least_squares_conditioning(spec: dict) -> CompareView:
    """The condition number of the normal system on [a, b] against the degree: the monomials 1, x, ..., x^m (on [0, 1]
    their Gram matrix is Hilbert's) against the Legendre polynomials moved to [a, b] (a diagonal matrix)."""
    from numerical_fundamentals.linear_systems import condition_number
    from numerical_fundamentals.problems import LeastSquaresProblem
    a, b = (number(v) for v in spec["interval"])
    t = f"(2*(x - {a})/{b - a} - 1)"
    legendre = ["1", t]
    for k in range(2, int(max(spec["degrees"])) + 1):          # k P_k = (2k - 1) t P_(k-1) - (k - 1) P_(k-2)
        legendre.append(f"((2*{k} - 1)*{t}*({legendre[-1]}) - ({k} - 1)*({legendre[-2]}))/{k}")
    bases = {"Monomials 1, x, …, xᵐ": [f"x^{k}" for k in range(int(max(spec["degrees"])) + 1)],
             "Legendre polynomials P₀, …, Pₘ": legendre}
    series = []
    for label, texts in bases.items():
        xs, ys = [], []
        for m in spec["degrees"]:
            basis = tuple(parse(g, ("x",)) for g in texts[: int(m) + 1])
            problem = LeastSquaresProblem(basis, f=parse("x", ("x",)), interval=(Fraction(a), Fraction(b)))
            gram = [[Fraction(least_squares.inner_product(problem, u.value_at, v.value_at)) for v in basis] for u in basis]
            kappa = condition_number(gram)
            if kappa is not None:
                xs.append(float(m))
                ys.append(float(kappa))
        series.append(Series(label, tuple(xs), tuple(ys)))
    return CompareView("conditioning", "Condition number of the normal system against the degree", "lines", "degree m",
                       r"$\kappa_\infty\left((g_l\,|\,g_k)\right)$", True, tuple(series),
                       note=f"Continuous inner product on [{spec['interval'][0]}, {spec['interval'][1]}]. The monomials look "
                       "more and more alike as the degree grows: their Gram matrix (Hilbert's on [0, 1]) loses about one "
                       "digit per degree. An orthogonal basis makes the system diagonal, κ = 2m + 1.")

# ------------------------------------------------------------------------------
# Compare view of chapter 7
# ------------------------------------------------------------------------------
def _ode_convergence(spec: dict) -> CompareView:
    """The error at t_F against the step h, on a log-log scale: the slope is the order of the method."""
    problem = build_problem({"kind": "ode", **{k: v for k, v in spec.items() if k != "steps"}})
    series, orders = [], []
    for name in ("euler", "heun", "runge_kutta4"):
        hs, errs = [], []
        for n in spec["steps"]:
            result = METHODS[name](problem, arithmetic=DoubleArithmetic(), steps=int(n))
            if result.errors and result.errors[-1] > 0:
                hs.append(float(problem.interval[1] - problem.interval[0]) / int(n))
                errs.append(result.errors[-1])
        series.append(Series(METHOD_TITLES[name], tuple(hs), tuple(errs)))
        if len(errs) >= 2:
            import math
            orders.append(f"{METHOD_TITLES[name]}: {math.log(errs[-2] / errs[-1]) / math.log(hs[-2] / hs[-1]):.2f}")
    return CompareView("convergence", "Error at the end against the step h", "loglog", "step h",
                       r"$\max_i |y_i(t_F) - y_{n,i}|$", True, tuple(series),
                       note="Observed order (slope of the last segment): " + ", ".join(orders) + ". Halving h divides the "
                       "error by 2, 4 and 16: Runge-Kutta 4 costs four evaluations of F per step and still wins by far.")
