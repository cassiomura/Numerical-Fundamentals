# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: summaries.py
# ==============================================================================
"""Text of the Results block and of the tables. Plain data: no Qt here."""
import html
import math
from fractions import Fraction

from numerical_fundamentals.arithmetic import Real
from numerical_fundamentals.cases import Case
from numerical_fundamentals.convergence import method_order
from numerical_fundamentals.floating_point import Representation, StepwiseValue
from numerical_fundamentals.library import CHECKS, describe, library_check, scipy_available
from numerical_fundamentals.linear_systems import condition_number
from numerical_fundamentals.problems import InterpolationProblem, LinearSystemProblem, ODEProblem
from numerical_fundamentals.results import MethodResult

def _finite_decimal(value: Fraction) -> bool:
    d = value.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1

def format_number(value) -> str:
    """Exact decimals as written (2.2421875); other values with 12 significant digits; text as it is; vectors and
    matrices as (a, b) and ((a, b), (c, d))."""
    if isinstance(value, (tuple, list)):
        return "(" + ", ".join(format_number(v) for v in value) + ")"
    if isinstance(value, Real):
        value = value.value
    if isinstance(value, str):
        return value
    if isinstance(value, Fraction):
        if _finite_decimal(value):
            text = f"{float(value):.15g}"
            if Fraction(text) == value:
                return text
        return f"{float(value):.12g}"
    if isinstance(value, float):
        return f"{value:.12g}"
    return str(value)

ITERATION_COUNTED = {"gauss_seidel", "jacobi", "iterative_refinement", "newton_system"}    # row 0 of their tables is x^(0)

def result_lines(case: Case, result: MethodResult) -> list[tuple[str, str]]:
    value = result.value
    if isinstance(value, StepwiseValue):
        text = (f"{format_number(value.result)} (exact arithmetic {format_number(value.exact_arithmetic)}, "
                f"true value {value.true_value:.10g})")
    elif isinstance(value, Representation):
        text = f"{'-' if value.sign < 0 else ''}0.{''.join(str(d) for d in value.digits)} × {case.problem.base}^{value.exponent} " \
               f"= {format_number(value.value)}" + (" (exact)" if value.exact else "")
    elif case.method == "enumerate_system":
        text = f"{len(value)} positive numbers"
    elif case.method == "isolate_by_table":
        text = ", ".join(f"[{a:g}, {b:g}]" for a, b in value)
    else:
        text = "none" if value is None else format_number(value)
    lines = [("Result", text), ("Stopped", result.stop_reason.text)]
    if result.steps and "det" in result.steps[-1]:
        lines.append(("det(A)", format_number(result.steps[-1]["det"]) + " (product of the computed pivots)"))
    if isinstance(case.problem, LinearSystemProblem):
        kappa = condition_number(case.problem.A)
        lines.append(("κ∞(A)", "∞ (A is singular)" if kappa is None else
                      f"{float(kappa):.3g} = ‖A‖∞ ‖A⁻¹‖∞, exact (beyond the book): up to about {max(0, math.log10(kappa)):.1f} "
                      "digits of the data can be lost"))
    if case.method == "vandermonde" and result.steps:
        coefficients = result.steps[-1]["coefficients"]
        lines.append(("p(x)", polynomial_text(coefficients)))
        kappa = result.steps[-1]["kappa"]
        lines.append(("κ∞(X)", "∞ (X is singular)" if kappa is None else f"{float(kappa):.3g} = ‖X‖∞ ‖X⁻¹‖∞ (beyond the book)"))
    if case.method == "normal_equations" and result.steps:
        state = result.steps[-1]
        lines.append(("√(r | r)", f"{state['residual']:.6g} (the least squares distance from f to the family)"))
        lines.append(("κ∞(G)", "∞ (singular)" if state["kappa"] is None else
                      f"{float(state['kappa']):.3g} = ‖G‖∞ ‖G⁻¹‖∞ of the normal system (beyond the book)"))
    if case.method in ITERATION_COUNTED:
        lines.append(("Iterations", str(len(result.table.rows) - 1)))
    if result.iterates and getattr(case.problem, "exact", None) is not None:
        order = method_order(case.method, result.iterates, case.problem.exact)
        lines.append(("Observed order", "n/a (needs three decreasing errors)" if order is None else f"{order:.2f}"))
    ops = result.operations
    if ops.total:
        lines.append(("Operations", f"{ops.total} (+/- {ops.additions}, × {ops.multiplications}, ÷ {ops.divisions}, "
                                    f"functions {ops.functions})"))
    if result.function_evaluations:
        lines.append(("Evaluations", str(result.function_evaluations)))
    check = library_check(case)
    if check is not None:
        lines.extend(describe(check))
    elif case.method in CHECKS and not scipy_available():
        lines.append(("Library", "install SciPy to compare with the library (pip install scipy)"))
    return lines

SUPERSCRIPTS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

def polynomial_text(coefficients) -> str:
    """a_0 + a_1 x + a_2 x² ... with the zero terms left out and the signs folded: 0.5 x² − 0.166666666667 x³."""
    terms = []
    for j, a in enumerate(coefficients):
        value = a.fraction() if isinstance(a, Real) else Fraction(a)
        if value == 0:
            continue
        power = "" if j == 0 else (" x" if j == 1 else f" x{str(j).translate(SUPERSCRIPTS)}")
        text = format_number(abs(value)) + power
        terms.append(("− " if value < 0 else "+ ") + text)
    if not terms:
        return "0"
    first = terms[0]
    return (first[2:] if first.startswith("+") else "−" + first[2:]) + "".join(" " + t for t in terms[1:])

def hypothesis_lines(result: MethodResult) -> list[tuple[str, str, str]]:
    return [("✓" if h.holds else "✗", f"${h.latex}$", h.description + (" (checked on a grid)" if h.on_grid else ""))
            for h in result.hypotheses]

def bound_lines(result: MethodResult) -> list[tuple[str, str, str]]:
    lines = []
    for b in result.bounds:
        bound = "measured" if b.bound == float("inf") else f"bound {b.bound:.3g}"
        actual = "" if b.actual is None else f", real error {b.actual:.3g}"
        lines.append((f"${b.latex}$", bound + actual, "✓" if b.satisfied else "✗"))
    return lines

# ------------------------------------------------------------------------------
# The result digit by digit
# ------------------------------------------------------------------------------
def agreeing_digits(value: float, reference: float) -> int:
    """The largest k such that value and reference, both rounded to k significant digits, are equal (17 when they are
    the same double): the digits a reader sees agree, which the relative error alone does not say."""
    if value == reference:
        return 17
    k = 0
    while k < 17 and float(f"{value:.{k + 1}g}") == float(f"{reference:.{k + 1}g}"):
        k += 1
    return k

def digit_spans(text: str, correct: int) -> list[tuple[str, bool]]:
    """Split a number's text after its first `correct` significant digits: [(agreeing part, True), (rest, False)]."""
    seen, started = 0, False
    for i, c in enumerate(text):
        if c.isdigit():
            started = started or c != "0"
            if started:
                if seen == correct:
                    return [(text[:i], True), (text[i:], False)] if i else [(text, False)]
                seen += 1
        elif c in "eE":
            break
    return [(text, True)]

def _reference(case: Case, result: MethodResult) -> tuple[object, str] | None:
    """The true answer of the case and where it comes from: the exact solution, or the library in double."""
    problem, value = case.problem, result.value
    if isinstance(value, StepwiseValue):
        return value.true_value, "the true value"
    if isinstance(value, Representation):
        return float(case.problem.value), "the decimal number"
    exact = getattr(problem, "exact", None)
    if exact is not None and not isinstance(problem, ODEProblem):
        return (tuple(exact) if isinstance(exact, (tuple, list)) else float(exact)), "the exact value"
    if isinstance(problem, ODEProblem) and problem.exact is not None:
        t = float(problem.interval[1])
        values = tuple(e.value_at(t) for e in problem.exact)
        return (values[0] if len(values) == 1 else values), "the exact solution"
    if isinstance(problem, InterpolationProblem) and problem.f is not None:
        return problem.f.value_at(float(problem.point)), "f(x̄)"
    check = library_check(case)
    if check is not None and check.kind == "same":
        return check.library_value, f"{check.function} (IEEE double)"
    return None

def result_digits(case: Case, result: MethodResult, ok_color: str, wrong_color: str) -> tuple[str, str] | None:
    """The Result as rich text, each number split into the digits that agree with the true answer (ok_color) and the
    ones that do not (wrong_color), with a caption. None when there is no true answer to compare with."""
    if result.value is None:
        return None
    reference = _reference(case, result)
    value = result.value.result if isinstance(result.value, StepwiseValue) else result.value
    if isinstance(value, Representation):
        value = value.value
    if reference is None:
        return None
    truth, source = reference
    values = value if isinstance(value, (tuple, list)) else (value,)
    truths = truth if isinstance(truth, (tuple, list)) else (truth,)
    if len(values) != len(truths) or any(isinstance(v, (tuple, list)) for v in values):
        return None
    parts, counts = [], []
    for v, r in zip(values, truths, strict=True):
        k = agreeing_digits(float(v), float(r))
        counts.append(k)
        text = format_number(v)
        parts.append("".join(f'<span style="color:{ok_color if good else wrong_color}">{html.escape(piece)}</span>'
                             for piece, good in digit_spans(text, k) if piece))
    body = parts[0] if len(parts) == 1 else "(" + ", ".join(parts) + ")"
    k = min(counts)
    if k >= 15:
        caption = f"every digit shown agrees with {source}"
    else:
        caption = f"{k} significant digit{'' if k == 1 else 's'} agree{'s' if k == 1 else ''} with {source}"
    return body, caption
