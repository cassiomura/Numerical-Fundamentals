# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: integration.py
# ==============================================================================
"""
Chapter 6, numerical integration (Humes et al. 1984, chapter 6): the readable numerical cores. Interpolate f, then
integrate the polynomial: the repeated trapezoidal rule (1a), Simpson's rule (1b) and the Gauss-Legendre formulas (2),
whose points and weights are computed here for any n, not copied from a table.
"""
import math

from numerical_fundamentals.roots import newton

def trapezoidal(f, a, b, n):
    """The repeated trapezoidal rule (Humes 6.1a, (1.10)): h/2 [f_0 + 2 f_1 + ... + 2 f_(n-1) + f_n], h = (b - a)/n."""
    h = (b - a) / n
    total = f(a) + f(b)
    for i in range(1, n):
        total = total + 2 * f(a + i * h)
    return h / 2 * total

def simpson(f, a, b, n):
    """
    The repeated Simpson rule (Humes 6.1b, (1.19)): a parabola through each pair of subintervals,
    h/3 [f_0 + 4 f_1 + 2 f_2 + ... + 4 f_(n-1) + f_n], n even.
    """
    h = (b - a) / n
    total = f(a) + f(b)
    for i in range(1, n):
        weight = 4 if i % 2 == 1 else 2
        total = total + weight * f(a + i * h)
    return h / 3 * total

def legendre(n, z):
    """P_n(z) and P_n'(z) by the three-term recurrence k P_k = (2k - 1) z P_(k-1) - (k - 1) P_(k-2), P_0 = 1, P_1 = z."""
    previous, current = 1.0, z
    for k in range(2, n + 1):
        previous, current = current, ((2 * k - 1) * z * current - (k - 1) * previous) / k
    derivative = n * (z * current - previous) / (z * z - 1)
    return current, derivative

def legendre_guess(n, i):
    """A starting guess near the i-th root of P_n, counted from the right: cos(pi (i + 3/4) / (n + 1/2))."""
    return math.cos(math.pi * (i + 0.75) / (n + 0.5))

def legendre_rule(n, precision=1e-15, max_iterations=100):
    """
    The n-point Gauss-Legendre rule on [-1, 1] (Humes 6.2, (2.8) to (2.10)): the points z_i are the n roots of the
    Legendre polynomial P_n (Theorem 2.1), found by Newton's method of chapter 2 (roots.newton) from a starting guess
    near each root; the weights are w_i = 2 / ((1 - z_i^2) P_n'(z_i)^2). Exact for every polynomial of degree up to
    2n - 1.
    """
    if n == 1:
        return [0.0], [2.0]

    def P(z):
        return legendre(n, z)[0]

    def dP(z):
        return legendre(n, z)[1]

    points, weights = [], []
    for i in range(n):
        z = newton(P, dP, legendre_guess(n, i), precision, max_iterations)[-1]
        points.append(z)
        weights.append(2 / ((1 - z * z) * dP(z) ** 2))
    return points[::-1], weights[::-1]

def gauss_points(a, b, n):
    """
    The n-point Gauss-Legendre rule moved from [-1, 1] to [a, b] (Humes 6.2, (2.9)): x_i = (a + b)/2 + (b - a)/2 z_i,
    and since dx = (b - a)/2 dz, the weights become W_i = (b - a)/2 w_i.
    """
    points, weights = legendre_rule(n)
    xs = [(a + b) / 2 + (b - a) / 2 * z for z in points]
    Ws = [(b - a) / 2 * w for w in weights]
    return xs, Ws

def gauss_legendre(f, a, b, n):
    """
    Gauss-Legendre with n points (Humes 6.2, (2.9)): the sum of W_i f(x_i) over the points and weights moved to [a, b].
    Choosing the points as well as the weights doubles the degree: n evaluations of f, exact up to degree 2n - 1.
    """
    xs, Ws = gauss_points(a, b, n)
    total = 0.0
    for x, W in zip(xs, Ws):
        total = total + W * f(x)
    return total
