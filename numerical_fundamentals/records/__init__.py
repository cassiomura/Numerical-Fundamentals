# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: records
# ==============================================================================
"""
The bookkeeping around the readable numerical cores. A record function takes a case's problem, runs the core of its
method and builds what the window and the tests need (results.MethodResult): the table the book prints, what the
figure needs at each step, why the method stopped, the hypotheses of its theorem, the error bounds against the real
error and how many times f was evaluated. The cores never see any of this: what the window shows as the method's
code is the core alone.

Failures are read here, not tested inside the cores: an evaluation outside the domain of f or an overflow becomes
nan (Guarded), a division by zero or a singular matrix stops the core with an exception (attempt), and iterates that
leave every bound are cut (usable_prefix).
"""
import math

import numpy as np

from numerical_fundamentals.linear_systems import SingularMatrixError

DIVERGENCE_LIMIT = 1e12        # |x| beyond this is taken as divergence

class Guarded:
    """
    A function of the problem as the cores see it: an evaluation that fails (ln of a negative, an overflow) returns
    nan instead of raising, so the core runs on and the record finds where it went wrong. Counts the evaluations and
    remembers their arguments (the iterates, when a core stops with an exception).
    """

    def __init__(self, function, size: int | None = None):
        self.function, self.size = function, size
        self.calls, self.arguments, self.failure = 0, [], None

    def __call__(self, *arguments):
        self.calls += 1
        self.arguments.append(arguments)
        try:
            value = self.function(*arguments)
        except (ValueError, ZeroDivisionError, OverflowError) as error:
            self.failure = self.failure or ("domain" if isinstance(error, (ValueError, ZeroDivisionError)) else "overflow")
            value = math.nan if self.size is None else np.full(self.size, math.nan)
        return value

def attempt(core, *arguments):
    """Run a core; a division by zero or a singular matrix ends it: (result, None) or (None, the error)."""
    try:
        return core(*arguments), None
    except (ZeroDivisionError, SingularMatrixError) as error:
        return None, error

def finite(value) -> bool:
    values = np.atleast_1d(np.asarray(value, dtype=float))
    return bool(np.all(np.isfinite(values)) and np.all(np.abs(values) < DIVERGENCE_LIMIT))

def usable_prefix(iterates: list) -> tuple[list, bool]:
    """The iterates up to the first one that is not finite or beyond the divergence limit; True if some were cut."""
    for n, x in enumerate(iterates):
        if not finite(x):
            return list(iterates[:n]), True
    return list(iterates), False

def values_on_grid(expression, interval, samples: int = 401) -> list[float] | None:
    """An expression of one variable on a grid of the interval, or None if it is undefined somewhere on it."""
    a, b = sorted(float(v) for v in interval)
    values = []
    for j in range(samples):
        try:
            value = expression.value_at(a + (b - a) * j / (samples - 1))
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
        if not math.isfinite(value):
            return None
        values.append(value)
    return values

def keeps_sign(values: list[float]) -> bool:
    """No sign change on the grid (zeros within round-off allowed)."""
    tolerance = 1e-12 * max(abs(v) for v in values) if values else 0.0
    return min(values) >= -tolerance or max(values) <= tolerance

def evaluate(expression, x) -> float | None:
    """f(x), or None outside the domain."""
    try:
        value = expression.value_at(x)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None
    return value if math.isfinite(value) else None
