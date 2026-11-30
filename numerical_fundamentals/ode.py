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

Each method is one step: from the state (t, y) it returns y_(n+1) and the stages it evaluated, a list of
(instant, state, slope) with k_i = F(instant, state). The slopes k_i are the book's K_i: slopes, not increments. march
repeats a step N times over [t0, tF]. Beyond the book: the implicit Euler step, which solves an equation at every
step, and the amplification factors R(z) of each method on the test equation y' = lambda y.
"""
import numpy as np

from numerical_fundamentals.roots import newton

def euler_step(F, t, y, h):
    """Euler's method (Humes 7.2, (2.1)): follow the slope of the present state for the whole step. Order h."""
    k1 = F(t, y)
    y_next = y + h * k1
    return y_next, [(t, y, k1)]

def heun_step(F, t, y, h):
    """
    Heun's method, Runge-Kutta of order 2 (Humes 7.3, (3.10)): average the slope at the start and the slope at the
    end predicted by Euler. Order h^2.
    """
    k1 = F(t, y)
    y2 = y + h * k1
    k2 = F(t + h, y2)
    y_next = y + h / 2 * (k1 + k2)
    return y_next, [(t, y, k1), (t + h, y2, k2)]

def runge_kutta4_step(F, t, y, h):
    """
    The classical Runge-Kutta method of order 4 (Humes 7.3, (3.11)): four slopes, at the start, twice at the middle
    and at the end, each at a state predicted with the slope before it, weighted 1, 2, 2, 1. It matches the Taylor
    series up to h^4.
    """
    k1 = F(t, y)
    y2 = y + h / 2 * k1
    k2 = F(t + h / 2, y2)
    y3 = y + h / 2 * k2
    k3 = F(t + h / 2, y3)
    y4 = y + h * k3
    k4 = F(t + h, y4)
    y_next = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return y_next, [(t, y, k1), (t + h / 2, y2, k2), (t + h / 2, y3, k3), (t + h, y4, k4)]

def march(step, F, t0, tF, y0, N):
    """
    N equal steps of a one-step method from t0 to tF. The instants are t_n = t0 + n (tF - t0)/N, not a sum of
    rounded steps. Returns the solution [(t_n, y_n)] and, for each step, the stages it evaluated.
    """
    h = (tF - t0) / N
    t = t0
    y = np.array(y0, dtype=float)
    solution = [(t, y)]
    stages = []
    for n in range(N):
        y, evaluated = step(F, t, y, h)
        t = t0 + (n + 1) * (tF - t0) / N
        solution.append((t, y))
        stages.append(evaluated)
    return solution, stages

def euler(F, t0, tF, y0, N):
    return march(euler_step, F, t0, tF, y0, N)

def heun(F, t0, tF, y0, N):
    return march(heun_step, F, t0, tF, y0, N)

def runge_kutta4(F, t0, tF, y0, N):
    return march(runge_kutta4_step, F, t0, tF, y0, N)

def implicit_euler_step(F, dF, t, y, h, precision=1e-12):
    """
    The implicit (backward) Euler method for one equation: y_(n+1) = y_n + h F(t_(n+1), y_(n+1)), the slope taken at
    the end of the step. y_(n+1) is the root of g(Y) = Y - y_n - h F(t_(n+1), Y), found by Newton's method (chapter 2)
    from y_n; dF is the derivative of F with respect to y. Order h.
    """
    def g(Y):
        return Y - y - h * F(t + h, Y)

    def dg(Y):
        return 1 - h * dF(t + h, Y)
    y_next = newton(g, dg, y, precision)[-1]
    k1 = F(t + h, y_next)
    return y_next, [(t + h, y_next, k1)]

def implicit_euler(F, dF, t0, tF, y0, N):
    def step(F, t, y, h):
        return implicit_euler_step(F, dF, t, y, h)
    return march(step, F, t0, tF, y0, N)

def euler_amplification(z):
    """On y' = lambda y a step multiplies y by R(z), z = h lambda. Euler: the Taylor series of e^z cut after z."""
    return 1 + z

def heun_amplification(z):
    return 1 + z + z ** 2 / 2

def runge_kutta4_amplification(z):
    """The Taylor series of e^z up to z^4: what the four slopes reproduce on y' = lambda y."""
    return 1 + z + z ** 2 / 2 + z ** 3 / 6 + z ** 4 / 24

def implicit_euler_amplification(z):
    return 1 / (1 - z)
