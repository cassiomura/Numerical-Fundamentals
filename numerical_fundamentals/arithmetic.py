# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: arithmetic.py
# ==============================================================================
"""
The arithmetic every method computes in (Humes et al. 1984, chapter 1).

- DOUBLE: IEEE 754 double precision, the computer's own (Python float).
- FloatingPointSystem(B, t, m, M): the book's system of normalized numbers
  +-0.d1 d2 ... dt x B^e, d1 != 0, m <= e <= M. Every operation is done exactly
  (fractions.Fraction) and then rounded to t digits by fl(), as the book does by
  hand; this reproduces its tables digit by digit.

Methods are written once with Real numbers, whose operators round after every
operation and count it, so the same code runs "as in the book" or in double.
Elementary functions (sin, exp, ...) in a t-digit system are evaluated in
double and then rounded: the book takes their values from a table or a
calculator and rounds them.
"""
import math
from dataclasses import dataclass, fields
from enum import Enum
from fractions import Fraction

class Rounding(Enum):
    ROUND = "round"            # symmetric rounding: ties away from zero (the book's "arredondamento")
    CHOP = "chop"              # truncation ("truncamento")
    HALF_EVEN = "half_even"    # ties to even (IEEE 754)

class FloatingPointRangeError(ArithmeticError):
    """A result outside the exponent range [m, M] of the floating-point system."""

@dataclass
class OperationCount:
    additions: int = 0         # additions and subtractions
    multiplications: int = 0
    divisions: int = 0
    functions: int = 0         # evaluations of elementary functions (sin, exp, sqrt, ...)

    @property
    def total(self) -> int:
        return self.additions + self.multiplications + self.divisions + self.functions

    def copy(self) -> "OperationCount":
        return OperationCount(**{f.name: getattr(self, f.name) for f in fields(self)})

    def __sub__(self, other: "OperationCount") -> "OperationCount":
        return OperationCount(**{f.name: getattr(self, f.name) - getattr(other, f.name) for f in fields(self)})

    def __add__(self, other: "OperationCount") -> "OperationCount":
        return OperationCount(**{f.name: getattr(self, f.name) + getattr(other, f.name) for f in fields(self)})

FUNCTIONS = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "exp": math.exp, "ln": math.log,
             "log10": math.log10, "sqrt": math.sqrt, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh}

def exact(value) -> Fraction:
    """Exact rational value of data: decimal floats are read as written (4.26 is 426/100, not its binary neighbour)."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Not a finite number: {value}")
        return Fraction(repr(value))
    return Fraction(value)        # int or a string such as "0.96"

class Arithmetic:
    name = "arithmetic"

    def __init__(self):
        self.count = OperationCount()
        self.trace: list | None = None     # when a list, every binary operation is appended to it

    def round_value(self, value):
        raise NotImplementedError

    def from_exact(self, value: Fraction):
        """Stored value of an exact rational, rounded by this arithmetic."""
        raise NotImplementedError

    def number(self, value) -> "Real":
        """Data entering the computation (rounded, not counted)."""
        if isinstance(value, Real):
            return self.number(value.fraction()) if value.arithmetic is not self else value
        return Real(self.from_exact(exact(value)), self)

    def binary(self, symbol: str, left: "Real", right: "Real") -> "Real":
        a, b = left.value, right.value
        if symbol == "+":
            result, self.count.additions = a + b, self.count.additions + 1
        elif symbol == "-":
            result, self.count.additions = a - b, self.count.additions + 1
        elif symbol == "*":
            result, self.count.multiplications = a * b, self.count.multiplications + 1
        else:
            result, self.count.divisions = a / b, self.count.divisions + 1     # ZeroDivisionError propagates
        rounded = self.round_value(result)
        if self.trace is not None:
            self.trace.append((symbol, a, b, result, rounded))
        return Real(rounded, self)

    def function(self, name: str, x: "Real") -> "Real":
        self.count.functions += 1
        value = FUNCTIONS[name](float(x))           # ValueError (e.g. sqrt of a negative) propagates
        return Real(self.from_exact(Fraction(value)) if not isinstance(x.value, float) else value, self)

    def description(self) -> str:
        return self.name

    def latex(self) -> str:
        return r"\mathrm{IEEE\ double}"

class DoubleArithmetic(Arithmetic):
    """IEEE 754 double precision (53 bits, about 16 significant decimal digits)."""
    name = "IEEE double"

    def round_value(self, value):
        return float(value)

    def from_exact(self, value: Fraction) -> float:
        return float(value)

DOUBLE = DoubleArithmetic()

class ExactArithmetic(Arithmetic):
    """Exact rational arithmetic (no rounding): the result the formula gives with infinitely many digits."""
    name = "exact"

    def round_value(self, value) -> Fraction:
        return Fraction(value)

    def from_exact(self, value: Fraction) -> Fraction:
        return value

    def latex(self) -> str:
        return r"\mathrm{exact}"


class FloatingPointSystem(Arithmetic):
    """F(B, t, m, M): Humes et al. (1984) 1.2a. Exponent limits None = unbounded (the book's examples)."""

    def __init__(self, base: int = 10, digits: int = 4, min_exponent: int | None = None, max_exponent: int | None = None,
                 rounding: Rounding = Rounding.ROUND):
        super().__init__()
        if base < 2 or digits < 1:
            raise ValueError("base must be >= 2 and digits >= 1")
        self.base, self.digits = base, digits
        self.min_exponent, self.max_exponent, self.rounding = min_exponent, max_exponent, rounding
        self.name = f"F({base}, {digits}, {min_exponent}, {max_exponent}) {rounding.value}"

    def exponent(self, a: Fraction) -> int:
        """e such that B^(e-1) <= a < B^e (a > 0): the number is 0.d1 d2 ... x B^e with d1 != 0."""
        B, e = Fraction(self.base), 0
        while a >= B ** e:
            e += 1
        while a < B ** (e - 1):
            e -= 1
        return e

    def fl(self, x) -> Fraction:
        x = exact(x)
        if x == 0:
            return Fraction(0)
        sign, a, B, t = (1 if x > 0 else -1), abs(x), self.base, self.digits
        e = self.exponent(a)
        scaled = a / Fraction(B) ** (e - t)            # mantissa digits as a number in [B^(t-1), B^t)
        n = math.floor(scaled)
        rest = scaled - n
        if self.rounding is Rounding.ROUND and rest >= Fraction(1, 2):
            n += 1
        elif self.rounding is Rounding.HALF_EVEN and (rest > Fraction(1, 2) or (rest == Fraction(1, 2) and n % 2 == 1)):
            n += 1
        if n == B ** t:                                # carry: 0.999... rounds to 1.00 x B^(e+1)
            n, e = B ** (t - 1), e + 1
        if self.max_exponent is not None and e > self.max_exponent:
            raise FloatingPointRangeError(f"overflow: exponent {e} > M = {self.max_exponent} in {self.name}")
        if self.min_exponent is not None and e < self.min_exponent:
            raise FloatingPointRangeError(f"underflow: exponent {e} < m = {self.min_exponent} in {self.name}")
        return sign * n * Fraction(B) ** (e - t)

    def decompose(self, x) -> tuple[int, tuple[int, ...], int]:
        """fl(x) as (sign, (d1, ..., dt), e): x = sign * 0.d1...dt * B^e."""
        value = self.fl(x)
        if value == 0:
            return 1, (0,) * self.digits, 0
        sign, a = (1 if value > 0 else -1), abs(value)
        e = self.exponent(a)
        n = int(a / Fraction(self.base) ** (e - self.digits))
        digits = []
        for _ in range(self.digits):
            n, d = divmod(n, self.base)
            digits.append(d)
        return sign, tuple(reversed(digits)), e

    def round_value(self, value) -> Fraction:
        return self.fl(value)

    def from_exact(self, value: Fraction) -> Fraction:
        return self.fl(value)

    def description(self) -> str:
        return f"{self.digits} digits, base {self.base}, {'rounding' if self.rounding is Rounding.ROUND else self.rounding.value}"

    def latex(self) -> str:
        return rf"F({self.base},\,{self.digits},\,{self.min_exponent},\,{self.max_exponent})"

class Real:
    """A number of an arithmetic: every operation rounds its result and is counted."""
    __slots__ = ("value", "arithmetic")

    def __init__(self, value, arithmetic: Arithmetic):
        self.value, self.arithmetic = value, arithmetic

    def operand(self, other) -> "Real":
        return other if isinstance(other, Real) and other.arithmetic is self.arithmetic else self.arithmetic.number(other)

    def __add__(self, other):  return self.arithmetic.binary("+", self, self.operand(other))
    def __radd__(self, other): return self.arithmetic.binary("+", self.operand(other), self)
    def __sub__(self, other):  return self.arithmetic.binary("-", self, self.operand(other))
    def __rsub__(self, other): return self.arithmetic.binary("-", self.operand(other), self)
    def __mul__(self, other):  return self.arithmetic.binary("*", self, self.operand(other))
    def __rmul__(self, other): return self.arithmetic.binary("*", self.operand(other), self)
    def __truediv__(self, other):  return self.arithmetic.binary("/", self, self.operand(other))
    def __rtruediv__(self, other): return self.arithmetic.binary("/", self.operand(other), self)

    def __pow__(self, exponent: int):
        """Integer power by repeated multiplication (counted), as done by hand."""
        if not isinstance(exponent, int):
            raise TypeError("only integer powers; use exp/ln or sqrt")
        if exponent == 0:
            return self.arithmetic.number(1)
        result = self
        for _ in range(abs(exponent) - 1):
            result = result * self
        return self.arithmetic.number(1) / result if exponent < 0 else result

    def __neg__(self): return Real(-self.value, self.arithmetic)
    def __abs__(self): return Real(abs(self.value), self.arithmetic)
    def __float__(self): return float(self.value)

    def compare_value(self, other):
        return other.value if isinstance(other, Real) else (exact(other) if not isinstance(self.value, float) else float(other))

    def __lt__(self, other): return self.value < self.compare_value(other)
    def __le__(self, other): return self.value <= self.compare_value(other)
    def __gt__(self, other): return self.value > self.compare_value(other)
    def __ge__(self, other): return self.value >= self.compare_value(other)
    def __eq__(self, other): return self.value == self.compare_value(other)
    def __hash__(self): return hash(self.value)

    def fraction(self) -> Fraction:
        return self.value if isinstance(self.value, Fraction) else Fraction(self.value)

    def __repr__(self):
        return f"Real({float(self.value)!r}, {self.arithmetic.name})"
