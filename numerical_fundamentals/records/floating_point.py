# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: records/floating_point.py
# ==============================================================================
"""Records of the appendix: the digits of a representation by successive multiplications, and a series summed in
double with the size of its terms against the size of its sum (cancellation)."""
import math
from dataclasses import dataclass
from fractions import Fraction

from numerical_fundamentals import floating_point
from numerical_fundamentals.problems import RepresentationProblem, SeriesProblem
from numerical_fundamentals.results import Column, ErrorBound, IterationTable, MethodResult, StopReason

@dataclass(frozen=True)
class Representation:
    sign: int
    digits: tuple[int, ...]      # d1 ... dt
    exponent: int                # e: x = sign 0.d1...dt x B^e
    value: Fraction              # fl(x)
    exact: bool                  # x is represented without error

def _decompose(value: Fraction, base: int, digits: int) -> tuple[tuple[int, ...], int]:
    """(d1, ..., dt) and e of a number with t digits: value = 0.d1...dt x B^e."""
    m, e = abs(value), 0
    while m >= 1:
        m, e = m / base, e + 1
    while 0 < m < Fraction(1, base):
        m, e = m * base, e - 1
    result = []
    for _ in range(digits):
        m = m * base
        result.append(math.floor(m))
        m = m - math.floor(m)
    return tuple(result), e

def represent_in_base(problem: RepresentationProblem) -> MethodResult:
    x, B, t = problem.value, problem.base, problem.digits
    value = floating_point.represent_in_base(x, B, t)
    digits, exponent = _decompose(value, B, t)
    rows: list[tuple] = []
    m = abs(x) / Fraction(B) ** _decompose(x, B, t)[1]
    for k in range(1, t + 2):                     # one digit beyond t: it decides the rounding
        product = m * B
        digit = math.floor(product)
        rows.append((k, m, product, digit))
        m = product - digit
        if m == 0:
            break
    columns = (Column("k", "k"), Column("mantissa", "m_k"), Column("product", r"B\,m_k"), Column("digit", "d_k"))
    bounds = (ErrorBound("Representation error", r"|x - fl(x)| \leq \frac{1}{2} B^{e-t}",
                         bound=0.5 * float(B) ** (exponent - t), actual=float(abs(x - value))),)
    return MethodResult("represent_in_base", Representation(1 if x >= 0 else -1, digits, exponent, value, value == x),
                        IterationTable("Successive multiplications by B", columns, tuple(rows)), StopReason.COMPLETED,
                        bounds=bounds)

SERIES_COLUMNS = (Column("k", "k"), Column("term", r"\frac{x^k}{k!}"), Column("sum", r"S_k"), Column("error", r"|e^x - S_k|"))

def exponential_series(problem: SeriesProblem) -> MethodResult:
    sums = floating_point.exponential_series(problem.x, problem.terms)
    rows, term = [], 1.0
    for k, total in enumerate(sums):
        if k:
            term = term * problem.x / k
        rows.append((k, term, total, abs(problem.exact - total)))
    largest = max(abs(row[1]) for row in rows)
    bounds = (ErrorBound("Rounding of the largest term carried to the end (estimate)", r"|e^x - S_n| \approx u\,\max_k \frac{|x|^k}{k!}",
                         bound=float("inf"), actual=abs(problem.exact - sums[-1])),)
    steps = tuple({"row": k, "largest": largest} for k in range(len(rows)))
    return MethodResult("exponential_series", sums[-1], IterationTable("Partial sums", SERIES_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=steps, bounds=bounds, function_evaluations=0)
