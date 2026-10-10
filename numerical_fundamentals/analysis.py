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
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


from numerical_fundamentals.cases import CASES_DIR, Case, read_chapter
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.records import integration as integration_records
from numerical_fundamentals.records import interpolation as interpolation_records
from numerical_fundamentals.records import least_squares as least_squares_records
from numerical_fundamentals.records import linear_systems as linear_records
from numerical_fundamentals.records import ode as ode_records
from numerical_fundamentals.records import roots as root_records
from numerical_fundamentals.results import IterationTable, MethodResult

METHODS: dict[str, Callable] = {
    "fixed_point": root_records.fixed_point, "newton": root_records.newton, "secant": root_records.secant,
    "newton_system": root_records.newton_system, "gaussian_elimination": linear_records.gaussian_elimination,
    "lu_decomposition": linear_records.lu_decomposition, "cholesky": linear_records.cholesky,
    "vandermonde": interpolation_records.vandermonde, "lagrange": interpolation_records.lagrange,
    "trapezoidal": integration_records.trapezoidal, "simpson": integration_records.simpson,
    "gauss_legendre": integration_records.gauss_legendre,
    "legendre_roots": integration_records.legendre_roots, "normal_equations": least_squares_records.normal_equations,
    "euler": ode_records.euler, "heun": ode_records.heun, "runge_kutta4": ode_records.runge_kutta4}
METHOD_TITLES = {
    "fixed_point": "Fixed-point iteration", "newton": "Newton's method", "secant": "Secant method",
    "newton_system": "Newton's method for systems", "gaussian_elimination": "Gaussian elimination",
    "lu_decomposition": "PA = LU", "cholesky": "Cholesky, A = LLᵀ", "vandermonde": "Vandermonde system",
    "lagrange": "Lagrange's form", "trapezoidal": "Repeated trapezoidal rule", "simpson": "Repeated Simpson rule",
    "gauss_legendre": "Gauss-Legendre", "legendre_roots": "Roots of Pₙ by Newton's method", "normal_equations": "Normal equations", "euler": "Euler's method",
    "heun": "Heun's method (Runge-Kutta 2)", "runge_kutta4": "Runge-Kutta 4"}

def method_label(name: str) -> str:
    """The title of a method in the language chosen."""
    return get_text(f"method.{name}", METHOD_TITLES[name])

def run_case(case: Case, **overrides) -> MethodResult:
    return METHODS[case.method](case.problem, **{**case.parameters, **overrides})

# ------------------------------------------------------------------------------
# Answer keys and notes
# ------------------------------------------------------------------------------
def final_value(result: MethodResult):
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
    """The Compare views of a chapter. Since the redesign every chapter compares its methods inside its laboratories, so
    no chapter.toml has a [compare] table and none has a builder here."""
    spec = read_chapter(chapter, root).get("compare")
    if not spec:
        return ()
    return BUILDERS[chapter](spec)

BUILDERS: dict[int, Callable] = {}
