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

The last two methods integrate the equation of motion of a structure, M u'' + C u' + K u = f(t), as it is written
after the spatial discretization, without turning it into a first-order system: the central difference method
(explicit) and the trapezoidal rule, or average acceleration (implicit), as Avelino Alves Filho presents them in
"Elementos Finitos: a base da tecnologia CAE / analise dinamica" (2nd ed., Erica, 2008), items 4.12.5 and 4.12.6.
Each returns the instants with the displacement and the velocity there. M, C, K are matrices and the systems are
solved, never inverted.
"""
import numpy as np

from numerical_fundamentals.linear_systems import gaussian_elimination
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

# ------------------------------------------------------------------------------
# The equation of motion M u'' + C u' + K u = f(t): the integrators of the structural dynamics book
# ------------------------------------------------------------------------------
def acceleration(M, C, K, f, t, u, v):
    """M a = f(t) - C v - K u solved for the acceleration (equations 4.76 and 4.87: a system, not an inverse)."""
    return gaussian_elimination(M, f(t) - C @ v - K @ u)

def central_difference(M, C, K, f, t0, tF, u0, v0, N):
    """
    The central difference method (Alves Filho, item 4.12.5, equations 4.72 to 4.78). The velocity and the
    acceleration at t_n are the first and the second difference centred at t_n; the equilibrium at t_n then gives
    u_(n+1) from u_n and u_(n-1) alone: the method is explicit. With M and C diagonal the system of each step is
    decoupled. Conditionally stable: h must stay below 2 / omega_max, omega_max the highest natural frequency.
    Returns [(t_n, u_n, v_n)] for n = 0 .. N; the last velocity needs u_(N+1), one step beyond.
    """
    h = (tF - t0) / N
    u = np.array(u0, dtype=float)
    v = np.array(v0, dtype=float)
    a = acceleration(M, C, K, f, t0, u, v)
    u_before = u - h * v + h ** 2 / 2 * a
    left = M / h ** 2 + C / (2 * h)
    states = []
    for n in range(N + 1):
        t = t0 + n * h
        right = f(t) - K @ u + M @ (2 * u - u_before) / h ** 2 + C @ u_before / (2 * h)
        u_next = gaussian_elimination(left, right)
        states.append((t, u, (u_next - u_before) / (2 * h)))
        u_before, u = u, u_next
    return states

def trapezoidal(M, C, K, f, t0, tF, u0, v0, N):
    """
    The trapezoidal rule, or average acceleration (Alves Filho, item 4.12.6, equations 4.79 to 4.90). The velocity
    and the displacement advance by the mean of the values at both ends of the step, and the equilibrium is written
    at t_(n+1): every step solves K_eff u_(n+1) = f_eff, with K_eff = 4 M / h^2 + 2 C / h + K, the same matrix at every
    step. Stable for every h; what limits h is the accuracy. Returns [(t_n, u_n, v_n)] for n = 0 .. N.
    """
    h = (tF - t0) / N
    u = np.array(u0, dtype=float)
    v = np.array(v0, dtype=float)
    a = acceleration(M, C, K, f, t0, u, v)
    K_eff = 4 / h ** 2 * M + 2 / h * C + K
    states = [(t0, u, v)]
    for n in range(N):
        t = t0 + (n + 1) * h
        f_eff = f(t) + M @ (4 / h ** 2 * u + 4 / h * v + a) + C @ (2 / h * u + v)
        u_next = gaussian_elimination(K_eff, f_eff)
        v_next = 2 / h * (u_next - u) - v
        a = 4 / h ** 2 * (u_next - u) - 4 / h * v - a
        u, v = u_next, v_next
        states.append((t, u, v))
    return states

def central_difference_factor(p):
    """
    What one step does to a free undamped mode u'' + omega^2 u = 0, p = h omega: u_(n+1) = (2 - p^2) u_n - u_(n-1), so
    the response is a combination of lambda^n with lambda^2 - (2 - p^2) lambda + 1 = 0. Returns the root of larger
    size: of size 1 while p <= 2 (the stability limit h <= 2 / omega), larger than 1 beyond it.
    """
    b = 2 - p ** 2
    if abs(b) <= 2:
        return complex(b / 2, (4 - b * b) ** 0.5 / 2)
    return complex((b + (1 if b > 0 else -1) * (b * b - 4) ** 0.5) / 2)

def trapezoidal_factor(p):
    """The same for the trapezoidal rule: of size 1 for every p, so the amplitude is kept; only the phase changes."""
    return (1 + 0.5j * p) / (1 - 0.5j * p)

