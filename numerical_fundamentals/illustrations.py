# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: illustrations.py
# ==============================================================================
"""
One still picture per topic, the idea of the method at a glance, in the style
of 3Blue1Brown: a dark screen, few elements, colour with a meaning (palette.py),
a short title above and the governing formula below. They are drawn with
matplotlib on a Figure (no pyplot, no Qt), and their numbers come from the
readable cores whenever a core computes them, so the picture shows what the
code does. The Overview shows them side by side, a topic page and the theory
panel show its own.
"""
import math
from collections.abc import Callable
from dataclasses import dataclass

import matplotlib
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, Polygon

from numerical_fundamentals.floating_point import exponential_series
from numerical_fundamentals.integration import legendre, legendre_rule
from numerical_fundamentals.interpolation import horner, lagrange, lagrange_basis, vandermonde
from numerical_fundamentals.least_squares import continuous_inner_product, discrete_inner_product, normal_equations
from numerical_fundamentals.linear_systems import condition_number, gaussian_elimination
from numerical_fundamentals.ode import euler
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, PURPLE, RED, TEAL, WHITE, YELLOW
from numerical_fundamentals.roots import fixed_point, newton_system

matplotlib.rcParams.update({"mathtext.fontset": "cm"})
TEXT_FONT = "cmr10"           # Computer Modern, shipped with matplotlib

@dataclass(frozen=True)
class Illustration:
    title: str
    caption: str              # the governing formula (mathtext)
    draw: Callable            # draw(ax): the picture on an axes without frame

def _plane(ax, xlim, ylim, axes: bool = True) -> None:
    """manim's simplest NumberPlane: two thin grey axes, no frame, no ticks."""
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor(BACKGROUND)
    for spine in ax.spines.values():
        spine.set_visible(False)
    if axes:
        ax.axhline(0, color=GREY, lw=1.0, zorder=0)
        ax.axvline(0, color=GREY, lw=1.0, zorder=0)

def _label(ax, x, y, text, color=WHITE, size=12, **kwargs) -> None:
    ax.text(x, y, text, color=color, fontsize=size, fontfamily=TEXT_FONT, **kwargs)

def _dot(ax, x, y, color=WHITE, size=6, zorder=5) -> None:
    ax.plot([x], [y], "o", color=color, ms=size, zorder=zorder)

def _arrow(ax, start, end, color=GOLD, width=1.6) -> None:
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, color=color, lw=width, zorder=4))

# ------------------------------------------------------------------------------ roots
def _fixed_point(ax) -> None:
    iterates = fixed_point(math.cos, 0.15, 0.85, 1e-3, max_iterations=12)
    _plane(ax, (-0.1, 1.25), (-0.1, 1.2))
    xs = np.linspace(-0.1, 1.25, 300)
    ax.plot(xs, xs, color=GREY, lw=1.3, ls=(0, (4, 4)))
    ax.plot(xs, np.cos(xs), color=BLUE, lw=2.6)
    path_x, path_y = [iterates[0]], [0.0]
    for x, x_new in zip(iterates, iterates[1:], strict=False):
        path_x += [x, x_new]
        path_y += [x_new, x_new]
    ax.plot(path_x, path_y, color=YELLOW, lw=1.5)
    _dot(ax, iterates[-1], iterates[-1], TEAL, 8)
    _label(ax, 1.05, 1.12, r"$y = x$", GREY, ha="right")
    _label(ax, 0.0, 1.06, r"$y = \varphi(x)$", BLUE)

def _newton(ax) -> None:
    def f(x):
        return math.exp(x) - 2
    x0 = 0.15
    x1 = x0 - f(x0) / math.exp(x0)
    _plane(ax, (-0.25, 1.35), (-1.4, 2.0))
    xs = np.linspace(-0.25, 1.35, 300)
    ax.plot(xs, np.exp(xs) - 2, color=BLUE, lw=2.6)
    tx = np.array([x0 - 0.3, x1 + 0.35])
    ax.plot(tx, f(x0) + math.exp(x0) * (tx - x0), color=YELLOW, lw=2)
    for x in (x0, x1):
        ax.plot([x, x], [0, f(x)], color=GREY, lw=1.1, ls=(0, (3, 3)))
    _dot(ax, x0, f(x0), YELLOW, 7)
    _dot(ax, x0, 0)
    _dot(ax, x1, 0)
    _dot(ax, math.log(2), 0, TEAL, 8, 6)
    _label(ax, x0, 0.13, r"$x_n$", ha="center")
    _label(ax, x1 + 0.03, -0.3, r"$x_{n+1}$")
    _label(ax, math.log(2) - 0.03, 0.13, r"$\bar{x}$", TEAL, ha="right")
    _arrow(ax, (x0, -0.7), (x1, -0.7))
    _label(ax, (x0 + x1) / 2, -0.85, r"$-f(x_n)\,/\,f'(x_n)$", GOLD, 11, ha="center", va="top")
    _label(ax, 1.3, 1.7, r"$f$", BLUE, 14, ha="right")

def _newton_system(ax) -> None:
    def F(p):
        return np.array([p[0] ** 2 + p[1] ** 2 - 2, p[0] ** 2 - p[1] ** 2 - 1])

    def J(p):
        return np.array([[2 * p[0], 2 * p[1]], [2 * p[0], -2 * p[1]]])
    p0 = np.array([1.0, 1.0])
    p1 = newton_system(F, J, p0, 1e-3, max_iterations=1)[1]
    _plane(ax, (0.35, 1.75), (0.2, 1.35), axes=False)
    t = np.linspace(0, math.pi / 2, 200)
    ax.plot(math.sqrt(2) * np.cos(t), math.sqrt(2) * np.sin(t), color=BLUE, lw=2.6)
    s = np.linspace(0, 1.2, 200)
    ax.plot(np.cosh(s), np.sinh(s), color=TEAL, lw=2.6)
    for gradient in J(p0):                  # the zero line of each linearized equation passes through x^(k+1)
        direction = np.array([-gradient[1], gradient[0]]) / np.hypot(*gradient)
        ends = np.array([p1 - 0.5 * direction, p1 + 0.5 * direction])
        ax.plot(ends[:, 0], ends[:, 1], color=YELLOW, lw=1.5)
    _dot(ax, *p0)
    _dot(ax, *p1, YELLOW, 7)
    _dot(ax, math.sqrt(1.5), math.sqrt(0.5), TEAL, 8, 6)
    _label(ax, p0[0] + 0.04, p0[1] + 0.03, r"$\mathbf{x}^{(k)}$")
    _label(ax, p1[0] + 0.07, p1[1] - 0.03, r"$\mathbf{x}^{(k+1)}$", YELLOW, va="top")
    _label(ax, 0.42, 1.25, r"$F_1 = 0$", BLUE)
    _label(ax, 1.7, 0.6, r"$F_2 = 0$", TEAL, ha="right")

# ------------------------------------------------------------------------------ linear systems
def _bracket(ax, left, right, top, bottom) -> None:
    serif = 0.15
    for x, sign in ((left, 1), (right, -1)):
        ax.plot([x + sign * serif, x, x, x + sign * serif], [top, top, bottom, bottom], color=WHITE, lw=1.4)

def _dot_matrix(ax, left, n, colour_of, size=5) -> None:
    """An n x n matrix as dots in brackets: colour_of(i, j) gives the colour of an entry, or None for a zero."""
    for i in range(n):
        for j in range(n):
            colour = colour_of(i, j)
            if colour:
                _dot(ax, left + j + 0.5, n - i - 0.5, colour, size)
    _bracket(ax, left, left + n, n, 0)

def _lu_factorization(ax) -> None:
    n, order = 4, (0, 2, 1, 3)                     # one exchange: rows 2 and 3
    _plane(ax, (-0.6, 4 * n + 6.2), (-1.2, n + 0.6), axes=False)
    lefts = (0, n + 1.6, 2 * n + 3.6, 3 * n + 5.2)
    _dot_matrix(ax, lefts[0], n, lambda i, j: YELLOW if j == order[i] else None)
    _dot_matrix(ax, lefts[1], n, lambda i, j: WHITE)
    _dot_matrix(ax, lefts[2], n, lambda i, j: GOLD if j < i else (GREY if i == j else None))
    _dot_matrix(ax, lefts[3], n, lambda i, j: WHITE if j >= i else None)
    for x, sign in ((lefts[1] - 0.8, r"$\cdot$"), (lefts[2] - 1.0, "$=$"), (lefts[3] - 0.8, r"$\cdot$")):
        _label(ax, x, n / 2, sign, WHITE, 16, ha="center", va="center")
    for left, name, colour in zip(lefts, ("P", "A", "L", "U"), (YELLOW, WHITE, GOLD, WHITE), strict=True):
        _label(ax, left + n / 2, -0.7, f"${name}$", colour, 14, ha="center", va="center")

def _cholesky(ax) -> None:
    n = 4
    _plane(ax, (-0.6, 3 * n + 4.6), (-1.2, n + 0.6), axes=False)
    lefts = (0, n + 2.0, 2 * n + 3.6)
    _dot_matrix(ax, lefts[0], n, lambda i, j: WHITE if j <= i else GREY)
    _dot_matrix(ax, lefts[1], n, lambda i, j: YELLOW if i == j else (GOLD if j < i else None))
    _dot_matrix(ax, lefts[2], n, lambda i, j: YELLOW if i == j else (GOLD if j > i else None))
    _label(ax, lefts[1] - 1.0, n / 2, "$=$", WHITE, 16, ha="center", va="center")
    _label(ax, lefts[2] - 0.8, n / 2, r"$\cdot$", WHITE, 16, ha="center", va="center")
    for left, name, colour in zip(lefts, ("A = A^T", "L", "L^T"), (WHITE, GOLD, GOLD), strict=True):
        _label(ax, left + n / 2, -0.7, f"${name}$", colour, 14, ha="center", va="center")

def _conditioning(ax) -> None:
    _plane(ax, (0.8, 13.6), (-2.4, 18.5), axes=False)
    for n in range(2, 13):
        hilbert = np.array([[1 / (i + j + 1) for j in range(n)] for i in range(n)])
        lost = min(16.0, math.log10(condition_number(hilbert)))
        ax.bar(n, 16 - lost, width=0.62, color=TEAL, alpha=0.85)
        ax.bar(n, lost, width=0.62, bottom=16 - lost, color=RED, alpha=0.75)
    _label(ax, 2, -1.3, "$n = 2$", GREY, 11, ha="center", va="center")
    _label(ax, 12, -1.3, "$n = 12$", GREY, 11, ha="center", va="center")
    _label(ax, 1.0, 17.4, "correct digits", TEAL, 11)
    _label(ax, 13.4, 17.4, "digits lost", RED, 11, ha="right")

# ------------------------------------------------------------------------------ least squares
def _discrete(ax) -> None:
    xs = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [1.3, 1.6, 3.1, 3.0, 4.6, 4.9]
    table = dict(zip(xs, ys, strict=True))
    a0, a1 = normal_equations([lambda x: 1.0, lambda x: x], lambda x: table[x], discrete_inner_product(xs))
    _plane(ax, (-0.6, 5.6), (-0.3, 5.8))
    line = np.array([-0.4, 5.4])
    ax.plot(line, a0 + a1 * line, color=BLUE, lw=2.4)
    for x, y in zip(xs, ys, strict=True):
        ax.plot([x, x], [y, a0 + a1 * x], color=GOLD, lw=1.8)
        _dot(ax, x, y, WHITE, 6)
    _label(ax, 5.3, a0 + a1 * 5.3 - 0.75, r"$g(x)$", BLUE, 13, ha="right")
    _label(ax, 2.1, 2.1, r"$r_i$", GOLD, 13)

def _continuous(ax) -> None:
    a0, a1 = normal_equations([lambda x: 1.0, lambda x: x], math.exp, continuous_inner_product(0.0, 1.5))
    _plane(ax, (-0.15, 1.65), (-0.3, 4.8))
    xs = np.linspace(0, 1.5, 200)
    fx, gx = np.exp(xs), a0 + a1 * xs
    ax.fill_between(xs, fx, gx, color=GOLD, alpha=0.3, lw=0)
    ax.plot(xs, fx, color=WHITE, lw=2.2)
    ax.plot(xs, gx, color=BLUE, lw=2.4)
    _label(ax, 1.47, 4.4, r"$f(x)$", WHITE, 13, ha="right")
    _label(ax, 1.55, a0 + a1 * 1.5 - 0.7, r"$g(x)$", BLUE, 13, ha="right")
    _label(ax, 0.75, 2.85, r"$(f - g)^2$", GOLD, 12, ha="center")

def _orthogonal_basis(ax) -> None:
    _plane(ax, (-0.6, 3.4), (-0.5, 2.6), axes=False)
    ax.set_aspect("equal")
    g1 = np.array([math.cos(0.3), math.sin(0.3)])
    g2 = np.array([-g1[1], g1[0]])
    f = np.array([2.3, 1.9])
    for g, name in ((g1, r"$g_1$"), (g2, r"$g_2$")):
        _arrow(ax, (0, 0), tuple(3.0 * g if g is g1 else 2.3 * g), GREY, 1.2)
        tip = 3.1 * g if g is g1 else 2.4 * g
        _label(ax, tip[0], tip[1], name, GREY, 13, ha="center", va="center")
    for g in (g1, g2):
        projection = (f @ g) * g
        ax.plot([f[0], projection[0]], [f[1], projection[1]], color=GREY, lw=1, ls=(0, (3, 3)))
        _arrow(ax, (0, 0), tuple(projection), GOLD, 2.2)
    _arrow(ax, (0, 0), tuple(f), BLUE, 2.4)
    _label(ax, f[0] + 0.08, f[1] + 0.05, r"$f$", BLUE, 14)
    p1 = (f @ g1) * g1
    _label(ax, p1[0] + 0.05, p1[1] - 0.3, r"$a_1 g_1$", GOLD, 12)

# ------------------------------------------------------------------------------ interpolation
def _polynomial(ax) -> None:
    nodes, values = [0.0, 1.0, 2.2, 3.2], [1.0, 2.4, 1.2, 2.2]
    _plane(ax, (-0.3, 3.5), (-1.1, 3.3))
    xs = np.linspace(-0.15, 3.35, 300)
    colors = (TEAL, GOLD, PURPLE, RED)
    for i in range(len(nodes)):
        ax.plot(xs, [values[i] * lagrange_basis(nodes, i, x) for x in xs], color=colors[i], lw=1.1, alpha=0.75)
    ax.plot(xs, [lagrange(nodes, values, x) for x in xs], color=BLUE, lw=2.8)
    for x, y in zip(nodes, values, strict=True):
        _dot(ax, x, y, YELLOW, 8)
    _label(ax, 3.4, 3.0, r"$p(x)$", BLUE, 13, ha="right")
    _label(ax, 3.4, -0.9, r"$y_i\,L_i(x)$", GREY, 12, ha="right")

def _interpolation_error(ax) -> None:
    def f(x):
        return 1 / (1 + 25 * x * x)
    nodes = [-1 + 0.2 * i for i in range(11)]
    values = [f(x) for x in nodes]
    _plane(ax, (-1.1, 1.1), (-0.6, 2.1))
    xs = np.linspace(-1, 1, 500)
    ax.plot(xs, [f(x) for x in xs], color=BLUE, lw=2.6)
    ax.plot(xs, [lagrange(nodes, values, x) for x in xs], color=RED, lw=1.8, ls=(0, (5, 2)))
    for x, y in zip(nodes, values, strict=True):
        _dot(ax, x, y, YELLOW, 6)
    _label(ax, 0.1, 1.0, r"$f(x) = \frac{1}{1 + 25x^2}$", BLUE, 12)
    _label(ax, -0.62, 1.8, r"$p_{10}(x)$", RED, 12)

def _hermite(ax) -> None:
    nodes, values, slopes = [0.0, 1.0], [0.2, 1.0], [2.5, -1.5]
    a = vandermonde(nodes, values, slopes)
    _plane(ax, (-0.25, 1.25), (-0.3, 1.6))
    xs = np.linspace(-0.1, 1.1, 200)
    ax.plot(xs, [horner(a, x) for x in xs], color=BLUE, lw=2.6)
    for x, y, slope in zip(nodes, values, slopes, strict=True):
        dx = 0.14 / math.hypot(1, slope)
        ax.plot([x - dx, x + dx], [y - slope * dx, y + slope * dx], color=GOLD, lw=3)
        _dot(ax, x, y, YELLOW, 8)
    _label(ax, 0.08, 0.05, r"$p'(x_0) = y'_0$", GOLD, 12)
    _label(ax, 0.95, 1.2, r"$p'(x_1) = y'_1$", GOLD, 12, ha="right")

def _natural_spline(xs, ys):
    """The natural cubic spline with equally spaced knots: M_(i-1) + 4 M_i + M_(i+1) = 6 (y_(i+1) - 2 y_i + y_(i-1)) / h^2."""
    n, h = len(xs) - 1, xs[1] - xs[0]
    A = np.zeros((n - 1, n - 1))
    rhs = np.zeros(n - 1)
    for i in range(1, n):
        A[i - 1, i - 1] = 4
        if i > 1:
            A[i - 1, i - 2] = 1
        if i < n - 1:
            A[i - 1, i] = 1
        rhs[i - 1] = 6 * (ys[i + 1] - 2 * ys[i] + ys[i - 1]) / h ** 2
    M = [0.0, *gaussian_elimination(A, rhs), 0.0]

    def piece(i, x):
        left, right = xs[i + 1] - x, x - xs[i]
        return (M[i] * left ** 3 + M[i + 1] * right ** 3) / (6 * h) + (ys[i] - M[i] * h * h / 6) * left / h \
            + (ys[i + 1] - M[i + 1] * h * h / 6) * right / h
    return piece

def _splines(ax) -> None:
    xs, ys = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0], [1.0, 2.3, 1.3, 2.8, 1.9, 2.6]
    piece = _natural_spline(xs, ys)
    _plane(ax, (-0.3, 5.3), (-0.2, 3.4))
    for i in range(len(xs) - 1):
        local = np.linspace(xs[i], xs[i + 1], 60)
        ax.plot(local, [piece(i, x) for x in local], color=BLUE if i % 2 == 0 else TEAL, lw=2.8)
    for x, y in zip(xs, ys, strict=True):
        _dot(ax, x, y, YELLOW, 7)
    _label(ax, 2.5, 3.15, "one cubic per interval", GREY, 11, ha="center")

# ------------------------------------------------------------------------------ integration
def _integrand(x):
    return 1.2 + 0.6 * math.sin(1.4 * x) + 0.25 * x

def _rule_axes(ax):
    _plane(ax, (-0.3, 4.3), (-0.3, 2.6))
    xs = np.linspace(-0.1, 4.2, 300)
    ax.plot(xs, [_integrand(x) for x in xs], color=BLUE, lw=2.6, zorder=3)

def _trapezoids(ax) -> None:
    _rule_axes(ax)
    nodes = np.linspace(0, 4, 5)
    for left, right in zip(nodes, nodes[1:], strict=False):
        corners = [(left, 0), (left, _integrand(left)), (right, _integrand(right)), (right, 0)]
        ax.add_patch(Polygon(corners, closed=True, facecolor=TEAL, alpha=0.25, edgecolor=TEAL, lw=1.2))
    for x in nodes:
        _dot(ax, x, _integrand(x), YELLOW, 6)
    _label(ax, 0.5, 0.25, r"$h$", WHITE, 12, ha="center")

def _simpson(ax) -> None:
    _rule_axes(ax)
    nodes = np.linspace(0, 4, 5)
    for k in (0, 2):
        three = nodes[k:k + 3]
        local = np.linspace(three[0], three[-1], 60)
        values = [lagrange(list(three), [_integrand(x) for x in three], t) for t in local]
        ax.fill_between(local, values, color=TEAL, alpha=0.25, lw=0)
        ax.plot(local, values, color=TEAL, lw=1.4)
        ax.plot([three[-1], three[-1]], [0, _integrand(three[-1])], color=TEAL, lw=1)
    for x in nodes:
        _dot(ax, x, _integrand(x), YELLOW, 6)
    _label(ax, 1.0, 0.25, "one parabola per pair", WHITE, 11, ha="center")

def _gauss_legendre(ax) -> None:
    n = 4
    points, weights = legendre_rule(n)
    def f(z):
        return 1.1 + 0.5 * math.cos(2.2 * z) + 0.3 * z
    _plane(ax, (-1.15, 1.15), (-1.15, 2.0))
    zs = np.linspace(-0.999, 0.999, 300)           # (legendre also returns P_n', undefined at z = ±1)
    ax.plot(zs, [legendre(n, float(z))[0] for z in zs], color=PURPLE, lw=1.4, ls=(0, (4, 2)))
    ax.plot(zs, [f(z) for z in zs], color=BLUE, lw=2.6)
    left = -1.0
    for z, w in zip(points, weights, strict=True):
        ax.add_patch(Polygon([(left, 0), (left, f(z)), (left + w, f(z)), (left + w, 0)], closed=True, facecolor=TEAL,
                             alpha=0.22, edgecolor=TEAL, lw=1))
        ax.plot([z, z], [0, f(z)], color=GREY, lw=1, ls=(0, (3, 3)))
        _dot(ax, z, 0, YELLOW, 7)
        left += w
    _label(ax, 1.1, -0.95, r"$P_4(z)$", PURPLE, 12, ha="right")
    _label(ax, -1.1, 1.75, r"$f(z)$", BLUE, 12)

# ------------------------------------------------------------------------------ ordinary differential equations
def _euler(ax) -> None:
    solution = euler(lambda t, y: y, 0.0, [1.0], 0.5, 4)
    _plane(ax, (-0.15, 2.55), (-0.3, 7.8))
    ts = np.linspace(0, 2.1, 200)
    ax.plot(ts, np.exp(ts), color=BLUE, lw=2.6)
    points = [(t, float(y[0])) for t, y in solution]
    ax.plot(*zip(*points, strict=True), color=YELLOW, lw=2)
    for t, y in points:
        _dot(ax, t, y, YELLOW, 6)
    t, y = points[-1]
    ax.plot([t, t], [y, math.exp(t)], color=RED, lw=1.6, ls=(0, (3, 2)))
    _label(ax, t + 0.06, (y + math.exp(t)) / 2, "error", RED, 11, va="center")
    _label(ax, 1.9, 7.3, r"$y(t)$", BLUE, 13, ha="right")
    _label(ax, 2.5, 0.4, "the slope at the start of each step", YELLOW, 10, ha="right")

def _runge_kutta(ax) -> None:
    h, y0 = 1.0, 1.0                              # y' = y: each slope is the value where it is taken
    K1 = y0
    K2 = y0 + h / 2 * K1
    K3 = y0 + h / 2 * K2
    K4 = y0 + h * K3
    y1 = y0 + h / 6 * (K1 + 2 * K2 + 2 * K3 + K4)
    _plane(ax, (-0.15, 1.35), (0.75, 3.0), axes=False)
    for t in (0, h / 2, h):
        ax.axvline(t, color=DARK_GREY, lw=1.0, zorder=0)
    ts = np.linspace(-0.05, 1.15, 200)
    ax.plot(ts, np.exp(ts), color=BLUE, lw=2.4)
    for (t, y, slope, color, name, side) in ((0, y0, K1, YELLOW, "K_1", 1), (h / 2, y0 + h / 2 * K1, K2, GOLD, "K_2", -1),
                                              (h / 2, y0 + h / 2 * K2, K3, TEAL, "K_3", -1),
                                              (h, y0 + h * K3, K4, PURPLE, "K_4", 1)):
        dt = 0.07
        ax.plot([t - dt, t + dt], [y - slope * dt, y + slope * dt], color=color, lw=3)
        _dot(ax, t, y, color, 6)
        _label(ax, t + side * 0.1, y, rf"${name}$", color, 13, ha="left" if side > 0 else "right", va="center")
    _dot(ax, h, y1, WHITE, 8, 6)
    _label(ax, h + 0.1, y1 - 0.17, r"$y_1$", WHITE, 13, va="center")
    _label(ax, 0, 0.8, r"$t_l$", GREY, 12, ha="center")
    _label(ax, h / 2, 0.8, r"$t_l + h/2$", GREY, 12, ha="center")
    _label(ax, h, 0.8, r"$t_l + h$", GREY, 12, ha="center")

# ------------------------------------------------------------------------------ appendix: floating point
def _representation(ax) -> None:
    _plane(ax, (-0.15, 4.4), (-1.1, 1.3), axes=False)
    ax.plot([0, 4.3], [0, 0], color=GREY, lw=1.2)
    numbers = sorted({m / 8 * 2.0 ** e for e in range(-2, 4) for m in range(4, 8)} | {4.0})
    for x in numbers:
        if x <= 4.0:
            ax.plot([x, x], [-0.15, 0.15], color=TEAL, lw=1.8)
    for power in (0.5, 1.0, 2.0, 4.0):
        _label(ax, power, -0.5, f"{power:g}", WHITE, 12, ha="center")
    for low, gap in ((1.0, 0.25), (2.0, 0.5)):
        ax.annotate("", xy=(low, 0.45), xytext=(low + gap, 0.45),
                    arrowprops=dict(arrowstyle="<->", color=GOLD, lw=1.4))
        _label(ax, low + gap / 2, 0.58, f"{gap:g}", GOLD, 11, ha="center")
    x = 1.2
    _dot(ax, x, 0, YELLOW, 7)
    _arrow(ax, (x, -0.05), (1.25, -0.05), RED, 1.2)
    _label(ax, x - 0.05, 0.85, r"$x \mapsto fl(x)$", YELLOW, 12, ha="center")

def _cancellation(ax) -> None:
    sums = exponential_series(-20.0, 90)
    terms = [20.0 ** k / math.factorial(k) for k in range(len(sums))]
    ks = np.arange(len(terms))
    ax.set_facecolor(BACKGROUND)
    ax.set_yscale("log")
    ax.set_xlim(-2, 92)
    ax.set_ylim(1e-12, 1e10)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.minorticks_off()
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.plot(ks, terms, color=BLUE, lw=2.4)
    ax.plot(ks, [abs(s) if s != 0 else np.nan for s in sums], color=YELLOW, lw=1.6)
    exact = math.exp(-20)
    ax.axhline(exact, color=TEAL, lw=1.6, ls=(0, (4, 3)))
    ax.axhline(max(terms) * 2.0 ** -53, color=RED, lw=1.4, ls=(0, (2, 2)))
    _label(ax, 28, 1e8, r"$|x^k / k!|$", BLUE, 12)
    _label(ax, 0, 1e-11, r"$e^{-20} \approx 2 \times 10^{-9}$", TEAL, 12)
    _label(ax, 0, 4e-8, r"$u \cdot \max_k |x^k/k!|$", RED, 12)
    _label(ax, 88, 4e-8, r"$|S_k|$", YELLOW, 12, ha="right")

ILLUSTRATIONS = {
    "fixed_point": Illustration("Converging is contracting", r"$x_{n+1} = \varphi(x_n),\quad |\varphi'| \leq k < 1$", _fixed_point),
    "newton": Illustration("Follow the tangent to zero", r"$x_{n+1} = x_n - \dfrac{f(x_n)}{f'(x_n)}$", _newton),
    "newton_system": Illustration("Linearize every equation", r"$J(\mathbf{x}^{(k)})\,\Delta = -F(\mathbf{x}^{(k)})$",
                                  _newton_system),
    "lu_factorization": Illustration("Factor once, solve many", r"$PA = LU,\qquad Ly = Pb,\quad Ux = y$", _lu_factorization),
    "cholesky": Illustration("One triangle, no pivoting", r"$A = LL^T,\qquad l_{jj} = \sqrt{a_{jj} - \sum_{k<j} l_{jk}^2}$",
                             _cholesky),
    "conditioning": Illustration("Hilbert matrices: digits lost",
                                 r"$\mathrm{digits\ lost} \approx \log_{10}\kappa(A),\qquad \kappa = \|A\|\,\|A^{-1}\|$",
                                 _conditioning),
    "discrete": Illustration("Minimize the squared residuals", r"$\min_a\ \sum_i\, \left(y_i - g(x_i)\right)^2$", _discrete),
    "continuous": Illustration("Minimize the squared gap", r"$\min_a\ \int_a^b \left(f(x) - g(x)\right)^2\,dx$", _continuous),
    "orthogonal_basis": Illustration("Project on each direction", r"$a_k = \dfrac{(f, g_k)}{(g_k, g_k)}$", _orthogonal_basis),
    "polynomial": Illustration("One polynomial through the points", r"$p(x) = \sum_i y_i\,L_i(x),\qquad L_i(x_j) = \delta_{ij}$",
                               _polynomial),
    "interpolation_error": Illustration("High degree, equal spacing: Runge",
                                        r"$|f(x) - p(x)| \leq \dfrac{\max|f^{(n+1)}|}{(n+1)!}\,\prod_i |x - x_i|$",
                                        _interpolation_error),
    "hermite": Illustration("Match the values and the slopes", r"$p(x_i) = y_i,\qquad p'(x_i) = y'_i$", _hermite),
    "splines": Illustration("Cubic pieces, joined smoothly", r"$s|_{[x_i,\,x_{i+1}]} \in P_3,\qquad s \in C^2$", _splines),
    "trapezoids": Illustration("Straight lines between the points",
                               r"$T = \dfrac{h}{2}\,\left[f_0 + 2f_1 + \cdots + 2f_{n-1} + f_n\right]$", _trapezoids),
    "simpson": Illustration("Parabolas through three points",
                            r"$S = \dfrac{h}{3}\,\left[f_0 + 4f_1 + 2f_2 + \cdots + 4f_{n-1} + f_n\right]$", _simpson),
    "gauss_legendre": Illustration("Points at the roots of $P_n$",
                                   r"$\int_{-1}^{1} f \approx \sum_i w_i\, f(z_i),\qquad P_n(z_i) = 0$", _gauss_legendre),
    "euler": Illustration("Follow the slope, step by step", r"$y_{l+1} = y_l + h\,F(t_l,\,y_l)$", _euler),
    "runge_kutta": Illustration("Four slopes in one step", r"$y_{l+1} = y_l + \dfrac{h}{6}\,(K_1 + 2K_2 + 2K_3 + K_4)$",
                                _runge_kutta),
    "representation": Illustration("The gaps double with each power of 2",
                                   r"$x = \pm\,(0.d_1 d_2 \ldots d_t)_2 \times 2^e,\qquad |x - fl(x)| \leq u\,|x|$",
                                   _representation),
    "cancellation": Illustration("Huge terms, tiny sum", r"$\sum_k \dfrac{(-20)^k}{k!} = e^{-20}$", _cancellation),
}

def draw_illustration(figure: Figure, topic: str, title_size: float = 13, caption_size: float = 13,
                      titled: bool = True) -> None:
    """The still picture of a topic on a figure: its title above (unless a headline beside it already says it), the
    picture, its formula below."""
    illustration = ILLUSTRATIONS[topic]
    figure.clear()
    figure.set_facecolor(BACKGROUND)
    ax = figure.add_axes((0.04, 0.2, 0.92, 0.66 if titled else 0.76))
    illustration.draw(ax)
    if titled:
        figure.text(0.5, 0.96, illustration.title, ha="center", va="top", color=WHITE, fontsize=title_size,
                    fontfamily=TEXT_FONT)
    figure.text(0.5, 0.04, illustration.caption, ha="center", va="bottom", color=WHITE, fontsize=caption_size)
