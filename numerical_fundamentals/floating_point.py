# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: floating_point.py
# ==============================================================================
"""
Appendix, floating point (Humes et al. 1984, 1.2): the readable cores of the two facts a numerical analyst keeps in
mind when computing in IEEE double. A decimal number such as 0.1 has no exact binary form, and subtracting nearly
equal numbers (cancellation) loses the digits the operands shared.
"""
import math
from fractions import Fraction

def represent_in_base(x, base, digits):
    """
    fl(x) = +-0.d_1 d_2 ... d_t x B^e (Humes 1.2a): normalize the mantissa into [1/B, 1), keep t digits and round to
    the nearest, ties to the even digit (IEEE 754). Works on the exact value of x: 0.1 is 1/10, not a double.
    """
    m = abs(Fraction(x))
    e = 0
    while m >= 1:
        m, e = m / base, e + 1
    while m < Fraction(1, base):
        m, e = m * base, e - 1
    scaled = m * base ** digits
    N = math.floor(scaled)
    rest = scaled - N
    if rest > Fraction(1, 2) or (rest == Fraction(1, 2) and N % 2 == 1):
        N = N + 1
    return N * Fraction(base) ** (e - digits)

def exponential_series(x, terms):
    """
    e^x = 1 + x + x^2/2! + x^3/3! + ..., summed term by term in double: each term is the previous one times x/k.
    Returns every partial sum.
    """
    term, total = 1.0, 1.0
    partial_sums = [total]
    for k in range(1, terms):
        term = term * x / k
        total = total + term
        partial_sums.append(total)
    return partial_sums
