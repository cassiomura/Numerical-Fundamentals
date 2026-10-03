# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: floating_point.py
# ==============================================================================
"""
Chapter 1: what a floating-point system is and what it does to a computation.
Humes et al. (1984) 1.2: F(B, t, m, M), representation, operations.
"""
import math
from dataclasses import dataclass
from fractions import Fraction

from numerical_fundamentals.arithmetic import (DOUBLE, Arithmetic, DoubleArithmetic, ExactArithmetic, FloatingPointSystem,
                                               Real, Rounding)
from numerical_fundamentals.problems import ExpressionProblem, RepresentationProblem, SystemProblem
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

def unit_roundoff(arithmetic: Arithmetic) -> float:
    """Largest relative error of one rounding: |fl(x) - x| / |x| <= u."""
    if isinstance(arithmetic, FloatingPointSystem):
        spacing = float(arithmetic.base) ** (1 - arithmetic.digits)
        return spacing if arithmetic.rounding is Rounding.CHOP else spacing / 2
    if isinstance(arithmetic, DoubleArithmetic):
        return 2.0 ** -53
    return 0.0

@dataclass(frozen=True)
class StepwiseValue:
    result: Real                 # the value computed in the chosen arithmetic
    exact_arithmetic: Fraction   # the same formula without any rounding (only the truncation error is left)
    true_value: float            # the quantity the formula approximates

EXACT_OPERATION = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b}

def evaluate_stepwise(problem: ExpressionProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """Every operation of an expression with its exact and its rounded result. Humes et al. (1984) 1.2b."""
    start = arithmetic.count.copy()
    arithmetic.trace = []
    try:
        result = problem.expression(arithmetic, **problem.values)
        trace = arithmetic.trace
    finally:
        arithmetic.trace = None
    exact_value = problem.expression(ExactArithmetic(), **problem.values).fraction()
    true_value = problem.exact.value(**problem.values) if problem.exact is not None else float(exact_value)
    rows, steps, worst = [], [], 0.0
    for k, (symbol, a, b, _, rounded) in enumerate(trace, start=1):
        exact_op = EXACT_OPERATION[symbol](Fraction(a), Fraction(b))
        rows.append((k, a, symbol, b, exact_op, rounded))
        steps.append({"k": k, "exact": float(exact_op), "rounded": float(rounded)})
        if exact_op != 0:
            worst = max(worst, float(abs(Fraction(rounded) - exact_op) / abs(exact_op)))
    u = unit_roundoff(arithmetic)
    columns = (Column("k", "k"), Column("a", "a"), Column("op", r"\circ"), Column("b", "b"),
               Column("exact", r"a \circ b"), Column("rounded", r"fl(a \circ b)"))
    bounds = (ErrorBound("Relative error of each operation (largest)", r"\frac{|fl(a \circ b) - a \circ b|}{|a \circ b|} \leq u",
                         bound=u, actual=worst),
              ErrorBound("Total error against the true value", r"|x - \tilde{x}|", bound=float("inf"),
                         actual=abs(true_value - float(result))))
    return MethodResult("evaluate_stepwise", StepwiseValue(result, exact_value, true_value),
                        IterationTable("Operations", columns, tuple(rows)), StopReason.COMPLETED, steps=tuple(steps),
                        bounds=bounds, operations=arithmetic.count - start)

@dataclass(frozen=True)
class Representation:
    sign: int
    digits: tuple[int, ...]      # d1 ... dt
    exponent: int                # e: x = sign 0.d1...dt x B^e
    value: Fraction              # fl(x)
    exact: bool                  # x is represented without error

def represent_in_base(problem: RepresentationProblem) -> MethodResult:
    """
    Digits of x in base B by successive multiplications of the normalized mantissa (Humes et al. 1984 1.2a).
    Working on the mantissa m = |x| / B^e handles the integer and the fractional parts at once; the book converts
    them separately (divisions for the integer part, multiplications for the fraction) and gets the same digits.
    One digit beyond t is generated: it decides the rounding.
    """
    system = FloatingPointSystem(problem.base, problem.digits, rounding=problem.rounding)
    x, B = problem.value, problem.base
    rows: list[tuple] = []
    if x != 0:
        e = system.exponent(abs(x))
        m = abs(x) / Fraction(B) ** e
        for k in range(1, problem.digits + 2):
            product = m * B
            digit = math.floor(product)
            rows.append((k, m, product, digit))
            m = product - digit
            if m == 0:
                break
    sign, digits, exponent = system.decompose(x)
    value = system.fl(x)
    exact = value == x
    half = 0.5 if problem.rounding is not Rounding.CHOP else 1.0
    columns = (Column("k", "k"), Column("mantissa", "m_k"), Column("product", r"B\,m_k"), Column("digit", "d_k"))
    bounds = (ErrorBound("Representation error", r"|x - fl(x)| \leq \frac{1}{2} B^{e-t}" if half == 0.5 else r"|x - fl(x)| < B^{e-t}",
                         bound=half * float(B) ** (exponent - problem.digits), actual=float(abs(x - value))),)
    return MethodResult("represent_in_base", Representation(sign, digits, exponent, value, exact),
                        IterationTable("Successive multiplications by B", columns, tuple(rows)), StopReason.COMPLETED,
                        bounds=bounds)

def enumerate_system(problem: SystemProblem) -> MethodResult:
    """All positive numbers of F(B, t, m, M), exponent by exponent (Humes et al. 1984 1.2a, Fig. 1.2)."""
    B, t = problem.base, problem.digits
    numbers, rows = [], []
    for e in range(problem.min_exponent, problem.max_exponent + 1):
        scale = Fraction(B) ** (e - t)
        block = [n * scale for n in range(B ** (t - 1), B ** t)]
        numbers.extend(block)
        rows.append((e, block[0], block[-1], len(block), scale))
    expected = 2 * (B - 1) * B ** (t - 1) * (problem.max_exponent - problem.min_exponent + 1) + 1
    columns = (Column("e", "e"), Column("smallest", r"0.10\ldots0 \times B^e"), Column("largest", r"0.(B-1)\ldots \times B^e"),
               Column("count", "N"), Column("spacing", r"B^{e-t}"))
    hypotheses = (HypothesisCheck(rf"N_F = 2(B-1)B^{{t-1}}(M-m+1) + 1 = {expected}",
                                  "Numbers of the system, zero and negatives included", holds=2 * len(numbers) + 1 == expected),)
    return MethodResult("enumerate_system", tuple(numbers), IterationTable("Numbers by exponent", columns, tuple(rows)),
                        StopReason.COMPLETED, hypotheses=hypotheses)
