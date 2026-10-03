# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: interpolation.py
# ==============================================================================
"""
Chapter 5, polynomial interpolation (Humes et al. 1984, chapter 5): the readable numerical cores. The polynomial
through a table by the Vandermonde system Xa = y (5.1), with slope rows for Hermite interpolation, and in Lagrange's
form (5.2), whose basis polynomials are the shape functions of a finite element.
"""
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
