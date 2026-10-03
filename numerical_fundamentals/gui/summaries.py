# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: summaries.py
# ==============================================================================
"""Text of the Results block and of the tables. Plain data: no Qt here."""
import math
from fractions import Fraction

from numerical_fundamentals.arithmetic import Real
from numerical_fundamentals.cases import Case
from numerical_fundamentals.convergence import method_order
from numerical_fundamentals.floating_point import Representation, StepwiseValue
from numerical_fundamentals.linear_systems import condition_number
from numerical_fundamentals.problems import LinearSystemProblem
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
