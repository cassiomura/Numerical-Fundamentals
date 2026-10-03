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

@dataclass(frozen=True)
class InterpolationProblem:
    """Chapter 5: a table x_i, y_i (and, for Hermite, slopes y'_i), the point x-bar to interpolate, and optionally the
    function itself (for the error) with M = max |f^(n+1)| on the interval, as the book takes it in (4.2)."""
    nodes: tuple[Fraction, ...]
    values: tuple[Fraction, ...]
    point: Fraction
    slopes: tuple[Fraction | None, ...] | None = None     # y'_i where given (None elsewhere)
    f: Expression | None = None
    max_derivative: float | None = None

    @property
    def conditions(self) -> int:
        """How many conditions the polynomial meets: its degree is at most this minus one."""
        return len(self.nodes) + sum(1 for s in self.slopes or () if s is not None)

@dataclass(frozen=True)
class IntegrationProblem:
    """Chapter 6: the integral of f over [a, b], with the exact value when known and M = max |f^(k)| on [a, b] for the
    error bound of the rule (k = 2 for the trapezoids, 4 for Simpson), as the book takes it."""
    f: Expression
    interval: tuple[Fraction, Fraction]
    exact: float | None = None
    max_derivative: float | None = None

@dataclass(frozen=True)
class LeastSquaresProblem:
    """Chapter 4: the best g = a_0 g_0 + ... + a_m g_m in the least squares sense, for a table (x_i, y_i) (discrete
    inner product, sum over the points) or for a function f on [a, b] (continuous inner product, an integral)."""
    basis: tuple[Expression, ...]
    x: tuple[Fraction, ...] | None = None
    y: tuple[Fraction, ...] | None = None
    f: Expression | None = None
    interval: tuple[Fraction, Fraction] | None = None

    @property
    def discrete(self) -> bool:
        return self.x is not None

@dataclass(frozen=True)
class ODEProblem:
    """Chapter 7: the initial value problem y' = F(t, y), y(t0) = y0, for one equation or a system, integrated up to
    t_F; optionally the exact solution and the eigenvalues lambda of dF/dy, for the absolute stability of the step."""
    F: tuple[Expression, ...]
    names: tuple[str, ...]
    interval: tuple[Fraction, Fraction]
    y0: tuple[Fraction, ...]
    exact: tuple[Expression, ...] | None = None
    eigenvalues: tuple[complex, ...] | None = None
