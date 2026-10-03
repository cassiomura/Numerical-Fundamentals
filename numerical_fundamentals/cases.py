# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: cases.py
# ==============================================================================
"""
The fixed cases: cases/<chapter folder>/<CASE>/case.toml, and the chapter's
topics in cases/<chapter folder>/chapter.toml. Each case gives the problem
(functions as text), the method and its parameters, the answer key when the book
prints one, and a note: "verified", "known_difference" (it differs, and the note
says why) or "expected_failure" (a hypothesis is violated and the method fails as
the theory announces). Everything is computed in IEEE double. Every file is
validated when read; a mistake is refused with the file's path.
"""
import tomllib
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from numerical_fundamentals.expressions import ExpressionError, parse
from numerical_fundamentals.problems import (IntegrationProblem, InterpolationProblem, LeastSquaresProblem, LinearSystemProblem,
                                             NonlinearSystemProblem, ODEProblem, RepresentationProblem, RootProblem,
                                             SeriesProblem)

CASES_DIR = Path(__file__).resolve().parents[1] / "cases"

class CaseError(ValueError):
    """A case file that cannot be used, with its path and the reason."""

@dataclass(frozen=True)
class Chapter:
    number: int                 # the chapter of the book (1, floating point, is shown as the appendix)
    folder: str
    title: str
    label: str                  # what the chapter bar shows before the title

CHAPTERS = {c.number: c for c in (
    Chapter(2, "ch2_roots", "Roots of equations", "1"), Chapter(3, "ch3_linear_systems", "Linear systems", "2"),
    Chapter(4, "ch4_least_squares", "Least squares", "3"), Chapter(5, "ch5_interpolation", "Interpolation", "4"),
    Chapter(6, "ch6_integration", "Numerical integration", "5"), Chapter(7, "ch7_ode", "Ordinary differential equations", "6"),
    Chapter(1, "ch1_floating_point", "Floating point", "Appendix"))}

NOTE_KINDS = ("verified", "known_difference", "expected_failure")

@dataclass(frozen=True)
class CaseNote:
    kind: str
    summary: str                 # one sentence (status bar tooltip)
    details: tuple[str, ...]     # paragraphs (theory panel)

@dataclass(frozen=True)
class AnswerKey:
    columns: tuple[str, ...] = ()        # keys of the method's table columns
    rows: tuple[tuple, ...] = ()         # the printed rows, first row first
    value: str | tuple | None = None     # the printed final value (a vector or matrix as tuples of texts)
    tolerance: float = 0.0               # 0 = every printed digit agrees (rounded to the printed decimals)
    complete: bool = True                # the table has exactly these rows (False: only the first ones are printed)

@dataclass(frozen=True)
class Case:
    name: str
    chapter: int
    order: int
    title: str
    source: str | None                   # book reference, only for book examples
    problem: object
    method: str
    parameters: dict
    answer_key: AnswerKey | None
    note: CaseNote
    path: Path

@dataclass(frozen=True)
class Topic:
    name: str
    title: str
    principle: str                       # the idea that governs the topic, in two to four sentences
    example: str | None                  # case folder name of the main example (None while planned)
    variants: tuple[str, ...]            # other cases that show something new about the topic
    planned: bool                        # announced (it is in the course syllabus) but not built yet

METHOD_PROBLEMS = {"represent_in_base": "representation", "exponential_series": "series", "fixed_point": "root",
                   "newton": "root", "secant": "root", "newton_system": "nonlinear_system",
                   "gaussian_elimination": "linear_system", "lu_decomposition": "linear_system",
                   "cholesky": "linear_system",
                   "vandermonde": "interpolation", "lagrange": "interpolation",
                   "trapezoidal": "integration", "simpson": "integration", "gauss_legendre": "integration",
                   "normal_equations": "least_squares", "euler": "ode", "heun": "ode", "runge_kutta4": "ode"}
METHOD_PARAMETERS = {"represent_in_base": set(), "exponential_series": set(),
                     "fixed_point": {"precision", "max_iterations", "contraction"},
                     "newton": {"precision", "max_iterations"}, "secant": {"precision", "max_iterations"},
                     "newton_system": {"precision", "max_iterations"}, "gaussian_elimination": {"pivoting"},
                     "lu_decomposition": set(), "cholesky": set(),
                     "vandermonde": set(), "lagrange": set(), "trapezoidal": {"subintervals"},
                     "simpson": {"subintervals"}, "gauss_legendre": {"points"}, "normal_equations": set(),
                     "euler": {"steps"}, "heun": {"steps"}, "runge_kutta4": {"steps"}}
# what each method cannot run without: problem fields and [method] parameters
METHOD_REQUIRES = {"fixed_point": (("phi", "x0"), ("precision",)),
                   "newton": (("df", "x0"), ("precision",)), "secant": (("x0", "x1"), ("precision",)),
                   "newton_system": (("F", "J", "variables", "x0"), ("precision",)),
                   "gaussian_elimination": (("A", "b"), ()), "lu_decomposition": (("A", "b"), ()),
                   "cholesky": (("A", "b"), ()),
                   "vandermonde": (("nodes", "point"), ()), "lagrange": (("nodes", "point"), ()),
                   "trapezoidal": (("f", "interval"), ("subintervals",)), "simpson": (("f", "interval"), ("subintervals",)),
                   "gauss_legendre": (("f", "interval"), ("points",)), "normal_equations": (("basis",), ()),
                   "euler": (("F", "interval", "y0"), ("steps",)), "heun": (("F", "interval", "y0"), ("steps",)),
                   "runge_kutta4": (("F", "interval", "y0"), ("steps",))}
PIVOTING = ("none", "partial")
TOP_KEYS = {"order", "title", "source", "problem", "method", "answer_key", "note"}
PROBLEM_KEYS = {"representation": {"kind", "value", "base", "digits"},
                "series": {"kind", "x", "terms", "exact"},
                "root": {"kind", "variable", "f", "df", "d2f", "phi", "dphi", "interval", "x0", "x1", "exact"},
                "linear_system": {"kind", "A", "b", "exact", "x0"},
                "nonlinear_system": {"kind", "variables", "F", "J", "x0", "exact"},
                "interpolation": {"kind", "nodes", "values", "slopes", "point", "f", "max_derivative"},
                "integration": {"kind", "f", "interval", "exact", "max_derivative"},
                "least_squares": {"kind", "basis", "x", "y", "f", "interval"},
                "ode": {"kind", "variables", "F", "interval", "y0", "exact", "eigenvalues"}}
ANSWER_KEYS = {"columns", "rows", "value", "tolerance", "complete"}
NOTE_KEYS = {"kind", "summary", "details"}
TOPIC_KEYS = {"name", "title", "principle", "example", "variants", "status"}

def number(value) -> float:
    """A number from a case: a TOML number, or a text without variables such as "pi/4" or "sqrt(5)"."""
    if isinstance(value, bool):
        raise ValueError(f"{value!r} is not a number")
    return parse(value, variables=()).value() if isinstance(value, str) else float(value)

def _vector(values, name: str) -> tuple[float, ...]:
    if not isinstance(values, list) or not values:
        raise ValueError(f"{name} must be a non-empty list of numbers")
    return tuple(number(v) for v in values)

def _matrix(rows, name: str) -> tuple[tuple[float, ...], ...]:
    if not isinstance(rows, list) or not rows or any(not isinstance(r, list) or len(r) != len(rows) for r in rows):
        raise ValueError(f"{name} must be a square matrix: a list of n rows of n numbers")
    return tuple(_vector(row, name) for row in rows)

def _key_value(value):
    """An answer-key value as text, kept as printed: a number, a vector (tuple) or a matrix (tuple of tuples)."""
    return tuple(_key_value(v) for v in value) if isinstance(value, list) else str(value)

def _unknown(keys, allowed: set, where: str) -> None:
    extra = sorted(set(keys) - allowed)
    if extra:
        raise ValueError(f"unknown key(s) {', '.join(extra)} in {where} (allowed: {', '.join(sorted(allowed))})")

def _optional(table: dict, key: str, variables: tuple[str, ...]):
    return parse(table[key], variables) if key in table else None

def _interval(table: dict, name: str = "[a, b]") -> tuple[float, float]:
    a, b = (number(v) for v in table["interval"])
    if not a < b:
        raise ValueError(f"the interval {name} needs its ends in increasing order")
    return a, b

def build_problem(table: dict):
    kind = table.get("kind")
    if kind not in PROBLEM_KEYS:
        raise ValueError(f"unknown problem kind {kind!r} (allowed: {', '.join(PROBLEM_KEYS)})")
    _unknown(table, PROBLEM_KEYS[kind], "[problem]")
    if kind == "representation":
        return RepresentationProblem(Fraction(str(table["value"])), int(table["base"]), int(table["digits"]))
    if kind == "series":
        return SeriesProblem(number(table["x"]), int(table["terms"]), number(table["exact"]))
    if kind == "linear_system":
        A = _matrix(table["A"], "A")
        b = _vector(table["b"], "b")
        for name, vector in (("b", b), ("exact", table.get("exact")), ("x0", table.get("x0"))):
            if vector is not None and len(vector) != len(A):
                raise ValueError(f"{name} has {len(vector)} entries, but A is {len(A)} x {len(A)}")
        floats = {name: _vector(table[name], name) if name in table else None for name in ("exact", "x0")}
        return LinearSystemProblem(A, b, floats["exact"], floats["x0"])
    if kind == "nonlinear_system":
        names = tuple(table["variables"])
        F = tuple(parse(text, names) for text in table["F"])
        J = tuple(tuple(parse(text, names) for text in row) for row in table["J"])
        if len(F) != len(names) or len(J) != len(names) or any(len(row) != len(names) for row in J):
            raise ValueError(f"F needs {len(names)} functions and J {len(names)} x {len(names)} derivatives")
        for name in ("x0", "exact"):
            if name in table and len(table[name]) != len(names):
                raise ValueError(f"{name} has {len(table[name])} entries for {len(names)} variables")
        exact = _vector(table["exact"], "exact") if "exact" in table else None
        return NonlinearSystemProblem(F, J, names, _vector(table["x0"], "x0"), exact)
    if kind == "interpolation":
        return _interpolation(table)
    if kind == "ode":
        names = tuple(table.get("variables", ["y"]))
        F = tuple(parse(text, ("t",) + names) for text in table["F"])
        y0 = _vector(table["y0"], "y0")
        if len(F) != len(names) or len(y0) != len(names):
            raise ValueError(f"F and y0 need one entry for each of the {len(names)} variable(s)")
        exact = tuple(parse(text, ("t",)) for text in table["exact"]) if "exact" in table else None
        if exact is not None and len(exact) != len(names):
            raise ValueError(f"exact needs {len(names)} function(s) of t")
        eigenvalues = (tuple(complex(number(re), number(im)) for re, im in table["eigenvalues"])
                       if "eigenvalues" in table else None)
        return ODEProblem(F, names, _interval(table, "[t0, tF]"), y0, exact, eigenvalues)
    if kind == "least_squares":
        basis = tuple(parse(g, ("x",)) for g in table["basis"])
        if not basis:
            raise ValueError("basis needs at least one function g_k(x)")
        if "x" in table or "y" in table:
            x, y = _vector(table["x"], "x"), _vector(table["y"], "y")
            if len(x) != len(y):
                raise ValueError(f"x has {len(x)} entries and y {len(y)}")
            return LeastSquaresProblem(basis, x=x, y=y)
        return LeastSquaresProblem(basis, f=parse(table["f"], ("x",)), interval=_interval(table))
    if kind == "integration":
        return IntegrationProblem(parse(table["f"], ("x",)), _interval(table), number(table["exact"]) if "exact" in table else None,
                                  number(table["max_derivative"]) if "max_derivative" in table else None)
    variables = (table.get("variable", "x"),)
    interval = tuple(number(v) for v in table["interval"]) if "interval" in table else None
    return RootProblem(f=parse(table["f"], variables), df=_optional(table, "df", variables), d2f=_optional(table, "d2f", variables),
                       phi=_optional(table, "phi", variables), dphi=_optional(table, "dphi", variables), interval=interval,
                       x0=number(table["x0"]) if "x0" in table else None, x1=number(table["x1"]) if "x1" in table else None,
                       exact=number(table["exact"]) if "exact" in table else None)

def _interpolation(table: dict) -> InterpolationProblem:
    """The table x_i, y_i (y_i from f when only f is given), slopes y'_i where given ("" elsewhere), and x-bar."""
    nodes = _vector(table["nodes"], "nodes")
    if len(set(nodes)) != len(nodes):
        raise ValueError("the nodes must be distinct (a slope counts a node twice: give it in slopes)")
    f = parse(table["f"], ("x",)) if "f" in table else None
    if "values" in table:
        values = _vector(table["values"], "values")
    elif f is not None:
        values = tuple(f.value_at(x) for x in nodes)
    else:
        raise ValueError("an interpolation needs values (or f to compute them)")
    slopes = None
    if "slopes" in table:
        slopes = tuple(None if s == "" else number(s) for s in table["slopes"])
    for name, vector in (("values", values), ("slopes", slopes)):
        if vector is not None and len(vector) != len(nodes):
            raise ValueError(f"{name} has {len(vector)} entries for {len(nodes)} nodes")
    maximum = number(table["max_derivative"]) if "max_derivative" in table else None
    return InterpolationProblem(nodes, values, number(table["point"]), slopes, f, maximum)

def read_case(path: Path, chapter: int) -> Case:
    path = Path(path)
    try:
        with open(path, "rb") as file:           # binary: tomllib decodes the UTF-8 itself
            data = tomllib.load(file)
        _unknown(data, TOP_KEYS, "the file")
        for table in ("problem", "method"):
            if not isinstance(data.get(table), dict):
                raise ValueError(f"[{table}] must be a table")
        method_table = dict(data["method"])
        method = method_table.pop("name")
        if method not in METHOD_PROBLEMS:
            raise ValueError(f"unknown method {method!r} (allowed: {', '.join(METHOD_PROBLEMS)})")
        _unknown(method_table, METHOD_PARAMETERS[method], f"[method] of {method}")
        if data["problem"].get("kind") != METHOD_PROBLEMS[method]:
            raise ValueError(f"method {method} needs a problem of kind {METHOD_PROBLEMS[method]!r}, "
                             f"not {data['problem'].get('kind')!r}")
        fields, parameters = METHOD_REQUIRES.get(method, ((), ()))
        missing = ([f"{name} in [problem]" for name in fields if name not in data["problem"]]
                   + [f"{name} in [method]" for name in parameters if name not in method_table])
        if missing:
            raise ValueError(f"{method} needs {', '.join(missing)}")
        if method_table.get("pivoting", "none") not in PIVOTING:
            raise ValueError(f"[method] pivoting must be one of {', '.join(PIVOTING)}, not {method_table['pivoting']!r}")
        for name in ("subintervals", "points", "steps"):
            if name in method_table and not (isinstance(method_table[name], int) and method_table[name] >= 1):
                raise ValueError(f"[method] {name} must be a positive integer, not {method_table[name]!r}")
        if method == "simpson" and method_table["subintervals"] % 2:
            raise ValueError("Simpson's rule needs an even number of subintervals")
        for name in ("precision", "delta", "contraction", "max_iterations"):
            if name in method_table and not (isinstance(method_table[name], (int, float)) and method_table[name] > 0):
                raise ValueError(f"[method] {name} must be a positive number, not {method_table[name]!r}")
        problem = build_problem(data["problem"])
        if method == "lagrange" and getattr(problem, "slopes", None) is not None:
            raise ValueError("slopes (Hermite) need the vandermonde method: Lagrange's form uses values only")
        key = data.get("answer_key")
        answer_key = None
        if key is not None:
            _unknown(key, ANSWER_KEYS, "[answer_key]")
            for r, row in enumerate(key.get("rows", ()), start=1):
                if len(row) != len(key.get("columns", ())):
                    raise ValueError(f"[answer_key] row {r} has {len(row)} value(s), but there are {len(key.get('columns', ()))} columns")
            answer_key = AnswerKey(tuple(key.get("columns", ())), tuple(tuple(r) for r in key.get("rows", ())),
                                   None if "value" not in key else _key_value(key["value"]), float(key.get("tolerance", 0.0)),
                                   bool(key.get("complete", True)))
        note = data["note"]
        _unknown(note, NOTE_KEYS, "[note]")
        if note["kind"] not in NOTE_KINDS:
            raise ValueError(f"unknown note kind {note['kind']!r} (allowed: {', '.join(NOTE_KINDS)})")
        return Case(path.parent.name, chapter, int(data["order"]), str(data["title"]), data.get("source"), problem, method,
                    method_table, answer_key, CaseNote(note["kind"], note["summary"], tuple(note.get("details", ()))),
                    path)
    except Exception as error:               # any mistake in the file is reported with its path, never a crash
        if isinstance(error, KeyError):
            detail = f"missing key {error}"
        elif isinstance(error, (tomllib.TOMLDecodeError, ValueError, ExpressionError)):
            detail = str(error)
        else:
            detail = f"{type(error).__name__}: {error}"
        raise CaseError(f"{path}: {detail}") from None

def load_cases(chapter: int, root: Path = CASES_DIR, errors: list | None = None) -> list[Case]:
    folder = Path(root) / CHAPTERS[chapter].folder
    cases = []
    for path in sorted(folder.glob("*/case.toml")):
        try:
            cases.append(read_case(path, chapter))
        except CaseError as error:
            if errors is None:
                raise
            errors.append((path, str(error)))
    return sorted(cases, key=lambda case: case.order)

def read_chapter(chapter: int, root: Path = CASES_DIR) -> dict:
    path = Path(root) / CHAPTERS[chapter].folder / "chapter.toml"
    if not path.is_file():
        return {}
    with open(path, "rb") as file:
        return tomllib.load(file)

def load_topics(chapter: int, root: Path = CASES_DIR, cases: list[Case] | None = None) -> list[Topic]:
    """The topics of a chapter, in the order of its chapter.toml; each example must be a case of the chapter."""
    path = Path(root) / CHAPTERS[chapter].folder / "chapter.toml"
    names = {case.name for case in (cases if cases is not None else load_cases(chapter, root))}
    topics = []
    for index, table in enumerate(read_chapter(chapter, root).get("topics", []), start=1):
        try:
            _unknown(table, TOPIC_KEYS, f"topic {index}")
            status = table.get("status", "built")
            if status not in ("built", "planned"):
                raise ValueError(f"topic {index}: status must be built or planned, not {status!r}")
            planned = status == "planned"
            example = table.get("example")
            variants = tuple(table.get("variants", ()))
            if not planned and example is None:
                raise ValueError(f"topic {table['name']}: a built topic needs an example")
            missing = [name for name in ((example,) if example else ()) + variants if name not in names]
            if missing:
                raise ValueError(f"topic {table['name']}: no case named {', '.join(missing)}")
            topics.append(Topic(str(table["name"]), str(table["title"]), str(table["principle"]), example, variants, planned))
        except KeyError as error:
            raise CaseError(f"{path}: topic {index}: missing key {error}") from None
        except ValueError as error:
            raise CaseError(f"{path}: {error}") from None
    return topics
