# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: results.py
# ==============================================================================
"""
What every method returns: the value, the table the book would print, what the
figure needs at each step, why it stopped, the hypotheses of the theorem that
guarantees it, the error bounds against the real error, and how many times f was
evaluated. Built by records.py around the readable numerical cores: a failure is
reported as a stop reason, never raised to the window.
"""
from dataclasses import dataclass
from enum import Enum

class StopReason(Enum):
    COMPLETED = "completed"
    PRECISION_REACHED = "precision_reached"
    EXACT_ZERO = "exact_zero"
    MAX_ITERATIONS = "max_iterations"
    DIVERGED = "diverged"
    SINGULAR = "singular"
    NOT_POSITIVE_DEFINITE = "not_positive_definite"
    ZERO_DERIVATIVE = "zero_derivative"
    OUT_OF_DOMAIN = "out_of_domain"
    INVALID_PARAMETER = "invalid_parameter"

    @property
    def text(self) -> str:
        return STOP_TEXT[self]

    @property
    def failure(self) -> bool:
        return self not in (StopReason.COMPLETED, StopReason.PRECISION_REACHED, StopReason.EXACT_ZERO)

STOP_TEXT = {
    StopReason.COMPLETED: "Completed.",
    StopReason.PRECISION_REACHED: "Stopped: the requested precision was reached.",
    StopReason.EXACT_ZERO: "Stopped: f is exactly zero at the iterate.",
    StopReason.MAX_ITERATIONS: "Stopped: the maximum number of iterations was reached without convergence.",
    StopReason.DIVERGED: "Stopped: the iterates diverge.",
    StopReason.SINGULAR: "Stopped: a zero pivot with only zeros below it, so det(A) = 0 (no unique solution).",
    StopReason.NOT_POSITIVE_DEFINITE: "Stopped: Cholesky needs A symmetric positive definite; A is not symmetric, or a "
                                      "number under a square root is negative.",
    StopReason.ZERO_DERIVATIVE: "Stopped: division by zero (zero derivative or zero denominator).",
    StopReason.OUT_OF_DOMAIN: "Stopped: an iterate left the domain of the function.",
    StopReason.INVALID_PARAMETER: "Not started: the parameters do not fit the method (Simpson's rule needs an even number "
                                  "of subintervals).",
}

@dataclass(frozen=True)
class Column:
    key: str
    latex: str        # header as a mathtext body, e.g. r"\tilde{x}_i"

@dataclass(frozen=True)
class IterationTable:
    title: str                          # e.g. "Table 3.1" (book) or "Iterations"
    columns: tuple[Column, ...]
    rows: tuple[tuple, ...]

    def column(self, key: str) -> list:
        index = [c.key for c in self.columns].index(key)
        return [row[index] for row in self.rows]

@dataclass(frozen=True)
class HypothesisCheck:
    latex: str
    description: str
    holds: bool
    on_grid: bool = False               # checked by sampling on a grid, not proved
    informative: bool = False           # a sufficient condition only: when it fails, the method may still work

@dataclass(frozen=True)
class ErrorBound:
    description: str
    latex: str
    bound: float
    actual: float | None = None         # |exact - approximation| when the exact value is known

    @property
    def satisfied(self) -> bool:
        return self.actual is None or self.actual <= self.bound * (1 + 1e-12)

@dataclass(frozen=True)
class MethodResult:
    method: str
    value: object
    table: IterationTable
    stop_reason: StopReason
    steps: tuple[dict, ...] = ()
    hypotheses: tuple[HypothesisCheck, ...] = ()
    bounds: tuple[ErrorBound, ...] = ()
    function_evaluations: int = 0
    iterates: tuple[float, ...] = ()
    errors: tuple[float, ...] = ()       # vector methods: max_i |x-bar_i - x_i| of each table row, when x-bar is known

    @property
    def failed(self) -> bool:
        return self.stop_reason.failure or any(not h.holds and not h.informative for h in self.hypotheses)
