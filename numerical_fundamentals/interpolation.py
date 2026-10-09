# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5, polynomial interpolation (Humes et al. 1984, chapter 5): the readable numerical cores. The polynomial
through a table by the Vandermonde system Xa = y (5.1), with slope rows for Hermite interpolation, in Lagrange's
form (5.2) and in Newton's form with divided differences (5.3). For the interactive pages: where to place n nodes
(equally spaced, or the Chebyshev-Lobatto points), Lagrange's form evaluated in barycentric form, straight lines
between consecutive nodes, and the cubic Hermite pieces built from values and slopes. Throughout, n is the number of
nodes x_0, ..., x_{n-1}.
"""
import math

import numpy as np

from numerical_fundamentals.linear_systems import gaussian_elimination

def vandermonde(nodes, values, slopes=None):
    """
    The coefficients a_0, ..., a_n of p(x) = a_0 + a_1 x + ... + a_n x^n (Humes 5.1, Proposition 1.1): one equation
    p(x_i) = y_i per node, a linear system solved by Gaussian elimination. A given slope adds the equation
    p'(x_i) = y'_i (Hermite interpolation).
    """
    given_slopes = slopes if slopes is not None else [None] * len(nodes)
    size = len(nodes) + sum(1 for s in given_slopes if s is not None)
    X, y = [], []
    for x, value, slope in zip(nodes, values, given_slopes):
        X.append([x ** j for j in range(size)])
        y.append(value)
        if slope is not None:
            X.append([j * x ** (j - 1) if j > 0 else 0.0 for j in range(size)])
            y.append(slope)
    return gaussian_elimination(np.array(X), np.array(y))

def horner(a, x):
    """p(x) = a_0 + x (a_1 + x (a_2 + ...)): nested multiplication, n products for degree n."""
    p = 0.0
    for coefficient in reversed(a):
        p = p * x + coefficient
    return p

def lagrange_basis(nodes, i, x):
    """L_i(x) = product over j != i of (x - x_j) / (x_i - x_j): 1 at its own node, 0 at every other (Humes (2.1))."""
    L = 1.0
    for j in range(len(nodes)):
        if j != i:
            L = L * (x - nodes[j]) / (nodes[i] - nodes[j])
    return L

def lagrange(nodes, values, x):
    """p(x) = y_0 L_0(x) + ... + y_n L_n(x) (Humes 5.2, (2.3)): the table's values weight the basis, no system to solve."""
    return sum(values[i] * lagrange_basis(nodes, i, x) for i in range(len(nodes)))

def divided_differences(nodes, values):
    """
    The coefficients f[x_0], f[x_0, x_1], ..., f[x_0, ..., x_{n-1}] of Newton's form (Humes 5.3, Proposition 3.3):
    f[x_i, ..., x_j] = (f[x_{i+1}, ..., x_j] - f[x_i, ..., x_{j-1}]) / (x_j - x_i), one column of the table at a time.
    The last one is the coefficient of x^(n-1) in p.
    """
    column = list(values)
    coefficients = [column[0]]
    for order in range(1, len(nodes)):
        column = [(column[i + 1] - column[i]) / (nodes[i + order] - nodes[i]) for i in range(len(column) - 1)]
        coefficients.append(column[0])
    return coefficients

def equally_spaced_nodes(n, a=-1.0, b=1.0):
    """n nodes from a to b with the same spacing h = (b - a)/(n - 1), the ends included."""
    return [(a * (n - 1 - i) + b * i) / (n - 1) for i in range(n)]

def chebyshev_lobatto_nodes(n):
    """
    The n Chebyshev-Lobatto points of [-1, 1], x_i = cos(i pi/(n - 1)), listed from -1 to 1. They are written as
    sin(pi (2i - n + 1)/(2(n - 1))), the same numbers, so that the list is exactly symmetric and the middle node of an
    odd n is exactly 0.
    """
    return [math.sin(math.pi * (2 * i - n + 1) / (2 * (n - 1))) for i in range(n)]

def barycentric_weights(nodes):
    """w_i = 1 / product over j != i of (x_i - x_j): computed once for the nodes, whatever the values."""
    weights = []
    for i in range(len(nodes)):
        product = 1.0
        for j in range(len(nodes)):
            if j != i:
                product = product * (nodes[i] - nodes[j])
        weights.append(1.0 / product)
    return weights

def barycentric(nodes, weights, values, x):
    """
    Lagrange's form p(x) = sum of y_i L_i(x) rewritten as p(x) = (sum of w_i y_i/(x - x_i)) / (sum of w_i/(x - x_i)),
    the barycentric formula (Berrut and Trefethen, SIAM Review 46, 2004): the same polynomial, n terms per point. At a
    node the value is returned as it is.
    """
    numerator, denominator = 0.0, 0.0
    for x_i, w_i, y_i in zip(nodes, weights, values):
        if x == x_i:
            return y_i
        numerator = numerator + w_i * y_i / (x - x_i)
        denominator = denominator + w_i / (x - x_i)
    return numerator / denominator

def interval_of(nodes, x):
    """The k with x_k <= x <= x_{k+1}: the piece that contains x (the first or the last piece outside the nodes)."""
    k = 0
    while k < len(nodes) - 2 and x > nodes[k + 1]:
        k = k + 1
    return k

def piecewise_linear(nodes, values, x):
    """The straight line through the two nodes of the piece that contains x: p(x) = (1 - t) y_k + t y_{k+1}."""
    k = interval_of(nodes, x)
    t = (x - nodes[k]) / (nodes[k + 1] - nodes[k])
    return (1 - t) * values[k] + t * values[k + 1]

def hermite_basis(t):
    """H_00, H_10, H_01, H_11 at t in [0, 1]: each matches one of p(0), p'(0), p(1), p'(1) and vanishes on the others."""
    return (2 * t ** 3 - 3 * t ** 2 + 1,
            t ** 3 - 2 * t ** 2 + t,
            -2 * t ** 3 + 3 * t ** 2,
            t ** 3 - t ** 2)

def hermite_basis_slopes(t):
    """dH/dt of the four basis cubics."""
    return (6 * t ** 2 - 6 * t,
            3 * t ** 2 - 4 * t + 1,
            -6 * t ** 2 + 6 * t,
            3 * t ** 2 - 2 * t)

def hermite_basis_curvatures(t):
    """d2H/dt2 of the four basis cubics."""
    return (12 * t - 6,
            6 * t - 4,
            -12 * t + 6,
            6 * t - 2)

def cubic_hermite(x0, x1, y0, y1, m0, m1, x):
    """
    The cubic with p(x0) = y0, p(x1) = y1, p'(x0) = m0, p'(x1) = m1, with h = x1 - x0 and t = (x - x0)/h:
    p = H_00 y0 + h H_10 m0 + H_01 y1 + h H_11 m1. The slopes are derivatives in x, the basis is in t: dx = h dt gives
    the factor h.
    """
    h = x1 - x0
    t = (x - x0) / h
    H00, H10, H01, H11 = hermite_basis(t)
    return H00 * y0 + h * H10 * m0 + H01 * y1 + h * H11 * m1

def cubic_hermite_slope(x0, x1, y0, y1, m0, m1, x):
    """p'(x) of the same cubic: d/dx = (1/h) d/dt."""
    h = x1 - x0
    t = (x - x0) / h
    dH00, dH10, dH01, dH11 = hermite_basis_slopes(t)
    return (dH00 * y0 + h * dH10 * m0 + dH01 * y1 + h * dH11 * m1) / h

def cubic_hermite_curvature(x0, x1, y0, y1, m0, m1, x):
    """p''(x) of the same cubic: d2/dx2 = (1/h^2) d2/dt2."""
    h = x1 - x0
    t = (x - x0) / h
    d2H00, d2H10, d2H01, d2H11 = hermite_basis_curvatures(t)
    return (d2H00 * y0 + h * d2H10 * m0 + d2H01 * y1 + h * d2H11 * m1) / h ** 2

def piecewise_hermite(nodes, values, slopes, x):
    """On the piece [x_k, x_{k+1}] that contains x, the cubic with the values and slopes of its two nodes."""
    k = interval_of(nodes, x)
    return cubic_hermite(nodes[k], nodes[k + 1], values[k], values[k + 1], slopes[k], slopes[k + 1], x)
