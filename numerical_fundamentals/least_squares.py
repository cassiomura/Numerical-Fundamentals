# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: least_squares.py
# ==============================================================================
"""
Chapter 4, least squares (Humes et al. 1984, chapter 4): the readable numerical cores. The g = sum a_k g_k closest
to f in the norm of an inner product, discrete (a table, each point with the same weight or with its own) or continuous
(an integral). At the minimum the residual is orthogonal to every g_k, which gives the normal system, solved by Cholesky
(linear_systems.cholesky); a continuous inner product is an integral computed by the Gauss-Legendre rule of chapter 6.
With an orthogonal basis the system is diagonal and each coefficient is computed on its own.
"""
import numpy as np

from numerical_fundamentals.integration import legendre_rule
from numerical_fundamentals.linear_systems import cholesky, cholesky_solve

def discrete_inner_product(points):
    """(u | v) = sum of u(x_i) v(x_i) over the points of the table (Humes 4.2)."""
    def inner_product(u, v):
        return sum(u(x) * v(x) for x in points)
    return inner_product

def weighted_inner_product(points, weights):
    """(u | v) = sum of w_i u(x_i) v(x_i): each point of the table counts with its weight w_i > 0. With the points and
    weights of a quadrature rule the sum approximates the integral of u v."""
    def inner_product(u, v):
        return sum(w * u(x) * v(x) for x, w in zip(points, weights))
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

def orthogonal_coefficients(basis, f, inner_product):
    """
    Least squares with an orthogonal basis (Humes 4.5): (g_l | g_k) = 0 for l != k, so the normal system is diagonal
    and each coefficient is found on its own, a_k = (g_k | f) / (g_k | g_k). No system is solved, and adding another
    orthogonal g_k leaves the coefficients already computed as they are.
    """
    return [inner_product(g_k, f) / inner_product(g_k, g_k) for g_k in basis]
