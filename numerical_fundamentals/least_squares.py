# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4, least squares (Humes et al. 1984, chapter 4): the readable numerical cores. The g = sum a_k g_k closest
to f in the norm of an inner product, discrete (a table) or continuous (an integral). At the minimum the residual is
orthogonal to every g_k, which gives the normal system, solved by Cholesky (linear_systems.cholesky); a continuous inner
product is an integral computed by the Gauss-Legendre rule of chapter 6. The same orthogonality defines the Galerkin
method.
"""
import numpy as np

from numerical_fundamentals.integration import legendre_rule
from numerical_fundamentals.linear_systems import cholesky, cholesky_solve

def discrete_inner_product(points):
    """(u | v) = sum of u(x_i) v(x_i) over the points of the table (Humes 4.2)."""
    def inner_product(u, v):
        return sum(u(x) * v(x) for x in points)
    return inner_product

def continuous_inner_product(a, b, quadrature_points=40):
    """(u | v) = integral of u(x) v(x) over [a, b] (Humes 4.3, (3.8)), by Gauss-Legendre: exact up to degree 79."""
    points, weights = legendre_rule(quadrature_points)
    xs = [((b - a) * z + a + b) / 2 for z in points]

    def inner_product(u, v):
        return (b - a) / 2 * sum(w * u(x) * v(x) for x, w in zip(xs, weights))
    return inner_product

def normal_equations(basis, f, inner_product):
    """
    Least squares by the normal system (Humes 4.3, (3.4)): minimizing (r | r), r = f - sum a_k g_k, makes the residual
    orthogonal to every g_l, so sum_k (g_l | g_k) a_k = (g_l | f). The symmetric positive definite system is solved by
    Cholesky (linear_systems.cholesky); with an orthogonal basis it is diagonal.
    """
    G = np.array([[inner_product(g_l, g_k) for g_k in basis] for g_l in basis])
    c = np.array([inner_product(g_l, f) for g_l in basis])
    L = cholesky(G)
    return cholesky_solve(L, c)
