# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: ode.py
# ==============================================================================
"""
Chapter 7, ordinary differential equations (Humes et al. 1984, chapter 7): the readable numerical cores. One-step
methods for y' = F(t, y), y(t0) = y0, that match the Taylor series of y(t + h) without derivatives of F: Euler (2),
Heun, the Runge-Kutta method of order 2 (3), and the classical Runge-Kutta method of order 4 (3.11). y may be a
vector: a system, or an equation of higher order written as a system.
"""
import numpy as np

def euler(F, t0, y0, h, steps):
    """Euler's method (Humes 7.2, (2.1)): follow the tangent for one step, y_(l+1) = y_l + h F(t_l, y_l). Order h."""
    t = t0
    y = np.array(y0, dtype=float)
    solution = [(t, y)]
    for l in range(steps):
        y = y + h * F(t, y)
        t = t0 + (l + 1) * h
        solution.append((t, y))
    return solution

def heun(F, t0, y0, h, steps):
    """
    Heun's method, Runge-Kutta of order 2 (Humes 7.3, (3.10)): average the slope at the start and the slope at the
    end predicted by Euler. Order h^2.
    """
    t = t0
    y = np.array(y0, dtype=float)
    solution = [(t, y)]
    for l in range(steps):
        K1 = F(t, y)
        K2 = F(t + h, y + h * K1)
        y = y + h / 2 * (K1 + K2)
        t = t0 + (l + 1) * h
        solution.append((t, y))
    return solution

def runge_kutta4(F, t0, y0, h, steps):
    """
    The classical Runge-Kutta method of order 4 (Humes 7.3, (3.11)): four slopes, at the start, twice at the middle
    and at the end, weighted 1, 2, 2, 1. It matches the Taylor series up to h^4.
    """
    t = t0
    y = np.array(y0, dtype=float)
    solution = [(t, y)]
    for l in range(steps):
        K1 = F(t, y)
        K2 = F(t + h / 2, y + h / 2 * K1)
        K3 = F(t + h / 2, y + h / 2 * K2)
        K4 = F(t + h, y + h * K3)
        y = y + h / 6 * (K1 + 2 * K2 + 2 * K3 + K4)
        t = t0 + (l + 1) * h
        solution.append((t, y))
    return solution
