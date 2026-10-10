# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: cover.py
# ==============================================================================
"""
The pictures of the cover, the page the window opens on: one drawing per chapter, its method at work in its smallest
form. Each is the example of the chapter's own laboratory, computed here with the readable cores (nothing is sketched
by hand), and described as plain marks in the coordinates of the problem: gui/cover.py paints them. No Qt here.

A mark has a role, which the cover paints with one colour everywhere: the reference (the function, the exact
solution, the data), the method's answer, a second object beside it (another equation, another method, the
residuals), an auxiliary construction and an axis.
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import interpolation, least_squares, linear_systems, ode, roots
from numerical_fundamentals.explorers.integration import INTEGRANDS
from numerical_fundamentals.explorers.interpolation import runge
from numerical_fundamentals.explorers.least_squares import POINTS, one, target
from numerical_fundamentals.explorers.linear_systems import B_START, EPS, family
from numerical_fundamentals.explorers.ode import T_END, decay
from numerical_fundamentals.explorers.roots import START, TOLERANCE, cubic, cubic_slope

REFERENCE, ANSWER, SECOND, GUIDE, AXIS = "reference", "answer", "second", "guide", "axis"
LINE, AREA, DOTS = "line", "area", "dots"
SAMPLES = 121                   # the points of a drawn curve: each is a computed value, joined by straight strokes
TANGENTS = 3                    # Newton's steps drawn: the later ones are shorter than a pixel
NODES = 5                       # interpolation nodes, and the points of the trapezoidal rule (4 trapezoids)
STEPS = 8                       # the steps of the trajectories: h = 4/8
RATE = 1.0                      # lambda of y' = -lambda y

@dataclass(frozen=True)
class Mark:
    kind: str                                   # LINE (a polyline), AREA (a filled polygon) or DOTS
    points: tuple[tuple[float, float], ...]     # in the coordinates of the problem
    role: str
    dashed: bool = False                        # a line
    hollow: bool = False                        # dots: a ring, where a value is taken; filled, where an answer is

@dataclass(frozen=True)
class Picture:
    window: tuple[float, float, float, float]   # x from, x to, y from, y to: what the drawing shows
    marks: tuple[Mark, ...]                     # in the order they are painted

def line(points, role: str, dashed: bool = False) -> Mark:
    return Mark(LINE, tuple((float(x), float(y)) for x, y in points), role, dashed=dashed)

def dots(points, role: str, hollow: bool = False) -> Mark:
    return Mark(DOTS, tuple((float(x), float(y)) for x, y in points), role, hollow=hollow)

def area(points, role: str) -> Mark:
    return Mark(AREA, tuple((float(x), float(y)) for x, y in points), role)

def curve(f, a: float, b: float, role: str) -> Mark:
    xs = [a + (b - a) * i / (SAMPLES - 1) for i in range(SAMPLES)]
    return line([(x, f(x)) for x in xs], role)

# ------------------------------------------------------------------------------
# One picture per chapter (the keys of cases.CHAPTERS)
# ------------------------------------------------------------------------------
def linear_systems_picture() -> Picture:
    """Two equations as two lines; their crossing is the solution of A x = b, by elimination, read on the two axes."""
    A = family(EPS)
    b = np.array([B_START, B_START])
    x = linear_systems.gaussian_elimination(A, b)
    left, right, low, high = -1.0, 3.0, -0.45, 2.35
    axes = [line([(left, 0.0), (right, 0.0)], AXIS), line([(0.0, low), (0.0, high)], AXIS)]
    components = [line([(x[0], 0.0), x], GUIDE, dashed=True), line([(0.0, x[1]), x], GUIDE, dashed=True)]
    equations = [line([(s, (b[i] - A[i, 0] * s) / A[i, 1]) for s in (left, right)], role)
                 for i, role in ((0, REFERENCE), (1, SECOND))]
    return Picture((left, right, low, high), (*axes, *components, *equations, dots([x], ANSWER)))

def roots_picture() -> Picture:
    """Newton's method on the cubic of the laboratory: each tangent ends where the next iterate starts."""
    iterates = roots.newton_iteration(cubic, cubic_slope, START, TOLERANCE)
    left, right = 1.75, 3.15
    marks = [line([(left, 0.0), (right, 0.0)], AXIS), curve(cubic, left, right, REFERENCE)]
    drawn = iterates[:TANGENTS]
    for x_k, x_next in zip(drawn, iterates[1:], strict=False):
        marks.append(line([(x_k, 0.0), (x_k, cubic(x_k))], GUIDE, dashed=True))
        marks.append(line([(x_k, cubic(x_k)), (x_next, 0.0)], ANSWER))
    marks.append(dots([(x_k, cubic(x_k)) for x_k in drawn], ANSWER, hollow=True))
    marks.append(dots([(iterates[-1], 0.0)], ANSWER))
    return Picture((left, right, -4.5, 18.5), tuple(marks))

def least_squares_picture() -> Picture:
    """Five values of x^2 and the line of least squared error through them, by the normal system; the residuals."""
    a, b = least_squares.normal_equations([one, lambda x: x], target, least_squares.discrete_inner_product(POINTS))

    def fitted(x):
        return a + b * x
    residuals = [line([(x, target(x)), (x, fitted(x))], SECOND) for x in POINTS]
    return Picture((-0.02, 1.02, -0.27, 1.03),
                   (line([(0.0, 0.0), (1.0, 0.0)], AXIS), curve(target, 0.0, 1.0, REFERENCE), *residuals,
                    line([(0.0, fitted(0.0)), (1.0, fitted(1.0))], ANSWER), dots([(x, target(x)) for x in POINTS], REFERENCE)))

def interpolation_picture() -> Picture:
    """Runge's function and the polynomial through five of its values, equally spaced: Lagrange's form."""
    nodes = interpolation.equally_spaced_nodes(NODES)
    values = [runge(x) for x in nodes]
    polynomial = curve(lambda x: interpolation.lagrange(nodes, values, x), -1.0, 1.0, ANSWER)
    return Picture((-1.04, 1.04, -0.5, 1.12), (line([(-1.0, 0.0), (1.0, 0.0)], AXIS), curve(runge, -1.0, 1.0, REFERENCE),
                                               polynomial, dots(zip(nodes, values, strict=True), REFERENCE)))

def integration_picture() -> Picture:
    """The square root on [0, 1] and the repeated trapezoidal rule with five points: the areas drawn are the rule."""
    integrand = INTEGRANDS["sqrt"]
    f, a, b = integrand.f, integrand.a, integrand.b
    xs = [a + (b - a) * i / (NODES - 1) for i in range(NODES)]
    top = [(x, f(x)) for x in xs]
    marks = [area([(a, 0.0), *top, (b, 0.0)], ANSWER), line([(a - 0.04, 0.0), (b + 0.04, 0.0)], AXIS)]
    marks += [line([(x, 0.0), (x, f(x))], ANSWER) for x in xs[1:]]
    marks += [curve(f, a, b, REFERENCE), line(top, ANSWER), dots(top, REFERENCE)]
    return Picture((a - 0.04, b + 0.04, -0.1, 1.1), tuple(marks))

def ode_picture() -> Picture:
    """y' = -lambda y from y(0) = 1: the exact decay, and eight steps by Euler's method and by Runge-Kutta 4."""
    F = decay(RATE)
    euler, _ = ode.euler(F, 0.0, T_END, 1.0, STEPS)
    runge_kutta, _ = ode.runge_kutta4(F, 0.0, T_END, 1.0, STEPS)
    slow = [(t, float(y)) for t, y in euler]
    fine = [(t, float(y)) for t, y in runge_kutta]
    return Picture((-0.12, T_END + 0.12, -0.1, 1.1),
                   (line([(0.0, 0.0), (T_END, 0.0)], AXIS), curve(lambda t: math.exp(-RATE * t), 0.0, T_END, REFERENCE),
                    line(slow, SECOND), dots(slow, SECOND), dots(fine, ANSWER)))

PICTURES = {3: linear_systems_picture, 2: roots_picture, 4: least_squares_picture, 5: interpolation_picture,
            6: integration_picture, 7: ode_picture}

def picture(chapter: int) -> Picture:
    return PICTURES[chapter]()
