# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: problems.py
# ==============================================================================
"""The data of each kind of problem, as read from a case (immutable)."""
from dataclasses import dataclass, field
from fractions import Fraction

from numerical_fundamentals.arithmetic import Rounding
from numerical_fundamentals.expressions import Expression

@dataclass(frozen=True)
class ExpressionProblem:
    """Chapter 1: an expression evaluated operation by operation (values of its variables given)."""
    expression: Expression
    values: dict = field(default_factory=dict)
    exact: Expression | None = None     # the true value (e.g. exp(0.5) for a truncated series); None = the expression itself

@dataclass(frozen=True)
class RepresentationProblem:
    """Chapter 1: a decimal number written in base B with t digits."""
    value: Fraction
    base: int
    digits: int
    rounding: Rounding = Rounding.ROUND

@dataclass(frozen=True)
class SystemProblem:
    """Chapter 1: the floating-point system F(B, t, m, M) itself."""
    base: int
    digits: int
    min_exponent: int
    max_exponent: int

@dataclass(frozen=True)
class RootProblem:
    """Chapter 2: f(x) = 0, with what each method needs."""
    f: Expression
    df: Expression | None = None        # f'
    d2f: Expression | None = None       # f''  (convexity conditions of Newton's method)
    phi: Expression | None = None       # iteration function of the fixed-point form x = phi(x)
    dphi: Expression | None = None      # phi'  (Theorem 3.1)
    interval: tuple[float, float] | None = None
    x0: float | None = None
    x1: float | None = None             # second starting point (secant)
    exact: float | None = None          # the root x-bar, when known
    points: tuple[float, ...] = ()      # abscissas of the isolation table

@dataclass(frozen=True)
class LinearSystemProblem:
    """Chapter 3: Ax = b, with exact entries (fractions) so that each arithmetic rounds the same data."""
    A: tuple[tuple[Fraction, ...], ...]
    b: tuple[Fraction, ...] | None = None
    exact: tuple[float, ...] | None = None    # the solution x-bar, when known
    x0: tuple[float, ...] | None = None       # starting vector of an iterative method (zero when absent)

    @property
    def n(self) -> int:
        return len(self.A)

@dataclass(frozen=True)
class NonlinearSystemProblem:
    """Chapter 2, 5: F(x) = 0 in R^n, with its Jacobian matrix J(x) of partial derivatives."""
    F: tuple[Expression, ...]
    J: tuple[tuple[Expression, ...], ...]
    variables: tuple[str, ...]
    x0: tuple[float, ...]
    exact: tuple[float, ...] | None = None
