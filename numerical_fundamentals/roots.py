# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
Chapter 2, roots of equations f(x) = 0 (Humes et al. 1984, chapter 2): the readable numerical cores. Each function
is the method as the book states it and returns the whole sequence of iterates; records.py turns it into the book's
table, checks the hypotheses of the theorems and reads the failures (a zero derivative, a divergence).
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
