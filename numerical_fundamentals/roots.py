# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2, roots of equations f(x) = 0 (Humes et al. 1984, chapter 2): the readable numerical cores. Each function
is the method as the book states it and returns the whole sequence of iterates; validation/records turns it into the
book's table, checks the hypotheses of the theorems and reads the failures (a zero derivative, a divergence).

Two families: fixed_point_iteration and newton_iteration stop on the residual |f(x_k)|, the same test for both, and
Newton is written as the fixed-point iteration of phi_N (the chapter's laboratories); fixed_point, newton, secant and
newton_system stop as the book's examples do (its cases, and the Gauss points of chapter 5).
"""
import numpy as np

from numerical_fundamentals.linear_systems import gaussian_elimination

def fixed_point(phi, x0, k, precision, max_iterations=100):
    """
    Fixed-point iteration x_(n+1) = phi(x_n) (Humes 2.3b). When phi is a contraction on I, k = max |phi'| < 1
    (Theorem 3.1), the error is at most k/(1 - k) |x_n - x_(n-1)| (Corollary 3.1): stop when that bound reaches the
    precision.
    """
    x = x0
    iterates = [x]
    for n in range(max_iterations):
        x_new = phi(x)
        iterates.append(x_new)
        error_bound = k / (1 - k) * abs(x_new - x)
        if error_bound <= precision:
            break
        x = x_new
    return iterates

def fixed_point_iteration(phi, f, x0, tolerance, max_iterations=50):
    """
    The fixed-point iteration x_(k+1) = phi(x_k) (Humes 2.3b, (3.1)) for f(x) = 0 written as x = phi(x), stopped by
    the residual: the first iterate with |f(x_k)| < tolerance is the answer. The same test for every phi, so that two
    rules for the same equation are compared on equal terms.
    """
    x = x0
    iterates = [x]
    for k in range(max_iterations):
        if abs(f(x)) < tolerance:
            break
        x = phi(x)
        iterates.append(x)
    return iterates

def newton_phi(f, df):
    """
    Newton's iteration function phi_N(x) = x - f(x)/f'(x) (Humes 2.3c, (3.3) and (3.4)): the root of the tangent at
    x. Its derivative f f''/f'^2 vanishes at a simple root.
    """
    def phi(x):
        return x - f(x) / df(x)
    return phi

def newton_iteration(f, df, x0, tolerance, max_iterations=50):
    """Newton's method as what it is, the fixed-point iteration of phi_N, with the same residual test."""
    return fixed_point_iteration(newton_phi(f, df), f, x0, tolerance, max_iterations)

def newton(f, df, x0, precision, max_iterations=50):
    """
    Newton's method (Humes 2.3c, (3.4)): the next iterate is the root of the tangent at x_n, the first-order Taylor
    expansion of f. Stop when two iterates are within the precision.
    """
    x = x0
    iterates = [x]
    for n in range(max_iterations):
        x_new = x - f(x) / df(x)
        iterates.append(x_new)
        if abs(x_new - x) <= precision:
            break
        x = x_new
    return iterates

def secant(f, x0, x1, precision, max_iterations=50):
    """
    The secant method: Newton with f'(x_n) replaced by the slope of the line through the last two points, so each
    step evaluates f only once.
    """
    x_old, x = x0, x1
    f_old, fx = f(x0), f(x1)
    iterates = [x0, x1]
    for n in range(max_iterations):
        slope = (fx - f_old) / (x - x_old)
        x_new = x - fx / slope
        iterates.append(x_new)
        if abs(x_new - x) <= precision:
            break
        x_old, f_old = x, fx
        x, fx = x_new, f(x_new)
    return iterates

def newton_system(F, J, x0, precision, max_iterations=50):
    """
    Newton's method for F(x) = 0 in R^n (Humes 2.5, (5.4)): the Jacobian matrix takes the place of f'. Each step
    solves the linear system J(x) delta = -F(x) by Gaussian elimination (chapter 3), never inverting J. Stop when no
    component moves more than the precision.
    """
    x = np.array(x0, dtype=float)
    iterates = [x]
    for k in range(max_iterations):
        delta = gaussian_elimination(J(x), -F(x))
        x_new = x + delta
        iterates.append(x_new)
        if max(abs(x_new - x)) <= precision:
            break
        x = x_new
    return iterates
