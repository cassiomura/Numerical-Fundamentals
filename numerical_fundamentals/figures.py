# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: figures.py
# ==============================================================================
"""
The pictures of each method, drawn with matplotlib on a Figure (no pyplot, no
Qt): the window embeds the figure, the tests draw it off screen. Each view is
drawn up to a step (a row of the table), so the stepper replays the method.
"""
import math
from fractions import Fraction

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from numerical_fundamentals.analysis import CompareView
from numerical_fundamentals.cases import Case
from numerical_fundamentals.floating_point import Representation
from numerical_fundamentals.interpolation import interpolant
from numerical_fundamentals.problems import InterpolationProblem, ODEProblem
from numerical_fundamentals.results import MethodResult

DEFAULT_COLORS = {"background": "#fbfcf8", "ink": "#222b27", "muted": "#5e6b64", "grid": "#cbd8c6", "grid_minor": "#e3ebe0",
                  "curve": "#1d5ba6", "accent": "#1d5ba6", "highlight": "#b83a2e", "past": "#a3aea6",
                  "series": ("#1d5ba6", "#b83a2e", "#7a4fa3", "#c27c0e", "#c04f8a", "#8c6d1f"),
                  "heading_font": "Bahnschrift"}       # the light theme of gui.style (the computation pad)

def _heading_family(colors: dict) -> str:
    """The heading font if matplotlib can find it, so a machine without it gets no warning."""
    from matplotlib import font_manager
    wanted = colors.get("heading_font")
    names = {f.name for f in font_manager.fontManager.ttflist}
    return wanted if wanted in names else "DejaVu Sans"
VIEWS = {"evaluate_stepwise": ("Operations",), "represent_in_base": ("Number line",), "enumerate_system": ("Number line",),
         "isolate_by_table": ("Function",), "bisection": ("Intervals", "Error"), "fixed_point": ("Cobweb", "Error"),
         "fixed_point_prescribed_precision": ("Cobweb", "Error"), "newton": ("Tangents", "Error"), "secant": ("Secants", "Error"),
         "newton_system": ("Curves", "Error"), "gaussian_elimination": ("Matrix", "Lines"), "lu_decomposition": ("Matrix",),
         "iterative_refinement": ("Error",), "inverse": ("Matrix",), "gauss_seidel": ("Lines", "Error"), "jacobi": ("Lines", "Error"),
         "sassenfeld": ("Betas",), "vandermonde": ("Polynomial", "Error"), "lagrange": ("Polynomial", "Basis", "Error"),
         "trapezoidal": ("Rule",), "simpson": ("Rule",), "gauss_legendre": ("Rule",), "normal_equations": ("Fit", "Residual"),
         "euler": ("Solution", "Phase", "Error"), "heun": ("Solution", "Phase", "Error"),
         "runge_kutta4": ("Solution", "Phase", "Error")}

def step_count(result: MethodResult) -> int:
    return max(1, len(result.table.rows))

def _axes(figure: Figure, colors: dict, title: str):
    figure.clear()
    figure.set_facecolor(colors["background"])
    ax = figure.add_subplot(1, 1, 1)
    ax.set_facecolor(colors["background"])
    for name, spine in ax.spines.items():
        spine.set_color(colors["muted"])
        spine.set_visible(name in ("left", "bottom"))
    ax.tick_params(colors=colors["muted"], labelsize=8)
    ax.minorticks_on()                       # the ruled paper of a computation pad: fine squares inside coarse ones
    ax.tick_params(which="minor", length=0)
    ax.grid(True, which="major", color=colors["grid"], linewidth=0.7)
    ax.grid(True, which="minor", color=colors.get("grid_minor", colors["grid"]), linewidth=0.4)
    ax.set_axisbelow(True)
    ax.set_title(title, color=colors["ink"], fontsize=11, fontfamily=_heading_family(colors), loc="left")
    return ax

def _sample(expression, low: float, high: float, points: int = 400) -> tuple[np.ndarray, np.ndarray]:
    xs = np.linspace(low, high, points)
    ys = np.empty_like(xs)
    for i, x in enumerate(xs):
        try:
            ys[i] = expression.value_at(float(x))
        except (ValueError, ZeroDivisionError, OverflowError):
            ys[i] = np.nan
    ys[np.abs(ys) > 1e6] = np.nan
    return xs, ys

def _range(case: Case, result: MethodResult, step: int) -> tuple[float, float]:
    problem = case.problem
    shown = [v for v in result.iterates[: step + 2] if math.isfinite(v) and abs(v) < 1e6]
    if problem.interval is not None:
        a, b = sorted(float(v) for v in problem.interval)
        reach = 3 * (b - a)                  # iterates that leave I are followed this far; a divergence stays readable
        values = [a, b] + [v for v in shown if a - reach <= v <= b + reach]
    else:
        values = shown or [0.0, 1.0]
    if problem.exact is not None:
        values.append(problem.exact)
    low, high = min(values), max(values)
    pad = 0.1 * (high - low) if high > low else 1.0
    return low - pad, high + pad

def _zero_line(ax, colors) -> None:
    ax.axhline(0, color=colors["ink"], linewidth=0.8)

def _function(ax, case, low, high, colors) -> None:
    xs, ys = _sample(case.problem.f, low, high)
    ax.plot(xs, ys, color=colors["curve"], linewidth=1.6, label=f"$f({case.problem.f.variables[0]})$")
    _zero_line(ax, colors)

def _draw_intervals(ax, case, result, step, colors) -> None:
    low, high = _range(case, result, step)
    _function(ax, case, low, high, colors)
    current = result.steps[step]
    ax.axvspan(current["a"], current["b"], color=colors["accent"], alpha=0.12)
    for k in range(step):
        ax.hlines(0, result.steps[k]["a"], result.steps[k]["b"], color=colors["past"], linewidth=6, alpha=0.25)
    ax.plot([current["x"]], [case.problem.f.value_at(current["x"])], "o", color=colors["highlight"])
    ax.set_xlim(low, high)

def _draw_cobweb(ax, case, result, step, colors) -> None:
    problem = case.problem
    low, high = _range(case, result, step)
    xs, ys = _sample(problem.phi, low, high)
    ax.plot(xs, ys, color=colors["curve"], linewidth=1.6, label=r"$\varphi(x)$")
    ax.plot([low, high], [low, high], color=colors["muted"], linewidth=1.0, label="$y = x$")
    points = [s["x"] for s in result.steps]
    path_x, path_y = [points[0]], [0.0]          # start on the x axis at x0, as in the book's Fig. 3.3
    for k in range(min(step, len(points) - 1)):
        path_x += [points[k], points[k + 1]]
        path_y += [points[k + 1], points[k + 1]]
    ax.plot(path_x, path_y, color=colors["highlight"], linewidth=1.0)
    ax.plot([points[min(step, len(points) - 1)]], [0], "o", color=colors["highlight"])
    ax.set_xlim(low, high)
    finite = ys[np.isfinite(ys)]
    if finite.size:
        ax.set_ylim(min(low, finite.min()), max(high, finite.max()))
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_tangents(ax, case, result, step, colors, secant: bool = False) -> None:
    low, high = _range(case, result, step)
    _function(ax, case, low, high, colors)
    steps = result.steps
    for k in range(min(step, len(steps) - 1) + 1):
        x, fx = steps[k]["x"], steps[k]["fx"]
        if secant and k >= 1:
            x_prev, f_prev = steps[k - 1]["x"], steps[k - 1]["fx"]
            if fx != f_prev:
                root = x - fx * (x - x_prev) / (fx - f_prev)
                ax.plot([x_prev, root], [f_prev, 0], color=colors["past"] if k < step else colors["highlight"], linewidth=1)
        elif not secant and steps[k].get("dfx"):
            root = x - fx / steps[k]["dfx"]
            ax.plot([x, root], [fx, 0], color=colors["past"] if k < step else colors["highlight"], linewidth=1)
        ax.plot([x], [fx], "o", color=colors["highlight"] if k == step else colors["past"], markersize=4)
    ax.set_xlim(low, high)

def _draw_error(ax, case, result, step, colors) -> None:
    exact = case.problem.exact
    if exact is None:
        ax.text(0.5, 0.5, "The exact root is not known", ha="center", va="center", transform=ax.transAxes, color=colors["muted"])
        return
    errs = [abs(v - exact) for v in result.iterates[: step + 1]]
    pairs = [(n, e) for n, e in enumerate(errs) if e > 0]
    if pairs:
        ax.semilogy([p[0] for p in pairs], [p[1] for p in pairs], "o-", color=colors["curve"], markersize=4)
    ax.set_xlabel("n", color=colors["muted"])
    ax.set_ylabel(r"$|\bar{x} - x_n|$", color=colors["muted"])

def _draw_isolation(ax, case, result, step, colors) -> None:
    points = [s["x"] for s in result.steps]
    low, high = min(points), max(points)
    pad = 0.05 * (high - low or 1)
    _function(ax, case, low - pad, high + pad, colors)
    for k, s in enumerate(result.steps[: step + 1]):
        if s["fx"] is not None:
            ax.plot([s["x"]], [s["fx"]], "o", color=colors["highlight"] if k == step else colors["accent"])

def _draw_operations(ax, case, result, step, colors) -> None:
    rows = result.table.rows[: step + 1]
    # exact rational arithmetic: float - Fraction would round a double's error of 1e-17 back to 0
    errors = [float(abs(Fraction(r[5]) - Fraction(r[4])) / abs(Fraction(r[4]))) if r[4] != 0 else 0.0 for r in rows]
    ax.bar([r[0] for r in rows], errors, color=colors["accent"])
    u = result.bounds[0].bound
    if u > 0:
        ax.axhline(u, color=colors["highlight"], linestyle="--", linewidth=1, label="unit roundoff u")
        ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("operation k", color=colors["muted"])
    ax.set_ylabel("relative rounding error", color=colors["muted"])

def _draw_number_line(ax, case, result, step, colors) -> None:
    ax.get_yaxis().set_visible(False)
    if isinstance(result.value, Representation):
        problem = case.problem
        spacing = float(problem.base) ** (result.value.exponent - problem.digits)
        center = float(result.value.value)
        for k in range(-4, 5):
            ax.axvline(center + k * spacing, color=colors["past"], linewidth=1)
        ax.axvline(float(problem.value), color=colors["highlight"], linewidth=1.5, label="x")
        ax.axvline(center, color=colors["accent"], linewidth=2, label="fl(x)")
        ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])
        return
    numbers = [float(v) for v in result.value]
    ax.set_xscale("log")
    ax.vlines(numbers, 0, 1, color=colors["past"], linewidth=0.6)
    ax.set_xlim(min(numbers) / 1.5, max(numbers) * 1.5)       # vlines do not autoscale a log axis
    e, smallest, largest = result.table.rows[min(step, len(result.table.rows) - 1)][:3]
    ax.axvspan(float(smallest), float(largest), color=colors["accent"], alpha=0.15)
    ax.set_xlabel(f"positive numbers of the system; highlighted: exponent {e}", color=colors["muted"])

# ------------------------------------------------------------------------------
# Chapter 3 (and Newton for systems): matrices, the 2 x 2 lines, errors, betas
# ------------------------------------------------------------------------------
def _short(value) -> str:
    """A matrix entry as the book writes it: 0.815, -1400, 52.1 (exact decimals as they are, others to 4 digits)."""
    exact = value.fraction() if hasattr(value, "fraction") else Fraction(value)
    text = f"{float(exact):.6g}"
    if Fraction(text) != exact:
        text = f"{float(exact):.4g}"
    return "0" if text == "-0" else text

def _draw_matrix_grid(ax, matrix, columns_of_a: int, zeroed: int, pivot, colors, left: float = 0.0,
                      label: str | None = None) -> float:
    """Draw an (augmented) matrix as text: the multipliers below the staircase in the muted colour, the pivot boxed,
    a dashed bar before the right-hand sides. Returns the x coordinate where the matrix ends."""
    n, width = len(matrix), len(matrix[0])
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            below = j < zeroed and i > j and j < columns_of_a
            x, y = left + j + 0.5 + (0.4 if j >= columns_of_a else 0), n - i - 0.5
            box = dict(boxstyle="circle,pad=0.25", fill=False, edgecolor=colors["highlight"]) if pivot == (i, j) else None
            ax.text(x, y, _short(value), ha="center", va="center", fontsize=9, bbox=box,
                    color=colors["muted"] if below else colors["ink"], style="italic" if below else "normal")
    staircase_x, staircase_y = [left], [n]
    for k in range(min(zeroed, n)):                    # the staircase line under which the multipliers live
        staircase_x += [left + k, left + k + 1]
        staircase_y += [n - k - 1, n - k - 1]
    if zeroed:
        ax.plot(staircase_x[1:], staircase_y[1:], color=colors["accent"], linewidth=1)
    if width > columns_of_a:
        bar = left + columns_of_a + 0.2
        ax.plot([bar, bar], [0, n], color=colors["muted"], linestyle="--", linewidth=0.8)
    end = left + width + (0.4 if width > columns_of_a else 0)
    ax.plot([left, left], [0, n], color=colors["ink"], linewidth=1.2)
    ax.plot([end, end], [0, n], color=colors["ink"], linewidth=1.2)
    if label:
        ax.text(left + (end - left) / 2, n + 0.35, label, ha="center", va="bottom", fontsize=10, color=colors["ink"])
    return end

def _matrix_axes(ax) -> None:
    ax.set_axis_off()
    ax.set_aspect("auto")

def _draw_matrix(ax, case, result, step, colors) -> None:
    _matrix_axes(ax)
    state = result.steps[min(step, len(result.steps) - 1)]
    n = case.problem.n
    if "L" in state:                                    # PA = LU: the two factors and the row order
        end = _draw_matrix_grid(ax, state["L"], n, 0, None, colors, label="L")
        end = _draw_matrix_grid(ax, state["U"], n, 0, None, colors, left=end + 1, label="U")
        ax.text(end + 0.6, n / 2, "P: rows " + ", ".join(str(p) for p in state["P"]), va="center", fontsize=9,
                color=colors["muted"])
        ax.set_xlim(-0.5, end + 4)
    else:
        matrix = state["matrix"]
        end = _draw_matrix_grid(ax, matrix, n, state.get("zeroed", 0), state.get("pivot"), colors)
        notes = []
        if state.get("swap"):
            i, p = state["swap"]
            notes.append(f"rows {i + 1} and {p + 1} exchanged")
        for index, value in state.get("x", ()):
            notes.append(f"x{index} = {_short(value)}")
        if "column" in state:
            notes.append(f"column {state['column'] + 1} of the inverse")
        for k, text in enumerate(notes):
            ax.text(end + 0.6, n - 0.5 - 0.45 * k, text, va="center", fontsize=9, color=colors["highlight"] if k == 0 else
                    colors["ink"])
        ax.set_xlim(-0.5, end + 4)
    ax.set_ylim(-0.3, n + 1)

def _draw_lines(ax, case, result, step, colors) -> None:
    """The two equations of a 2 x 2 system as lines; Gauss-Seidel's zigzag between them (book Fig. 8.1)."""
    A, b = case.problem.A, case.problem.b
    state = result.steps[min(step, len(result.steps) - 1)]
    path = list(state.get("path", ()))
    points = path + ([tuple(case.problem.exact)] if case.problem.exact else [])
    xs = [p[0] for p in points] or [0.0]
    ys = [p[1] for p in points] or [0.0]
    low, high = min(xs + [0.0]), max(xs + [0.0])
    pad = 0.25 * (high - low) + 1
    grid = np.linspace(low - pad, high + pad, 200)
    for i in range(2):
        a1, a2, rhs = (float(v) for v in (A[i][0], A[i][1], b[i]))
        if a2 != 0:
            ax.plot(grid, (rhs - a1 * grid) / a2, color=colors["series"][i], linewidth=1.4, label=f"equation {i + 1}")
        else:
            ax.axvline(rhs / a1, color=colors["series"][i], linewidth=1.4, label=f"equation {i + 1}")
    if len(path) > 1:
        ax.plot([p[0] for p in path], [p[1] for p in path], "-", color=colors["series"][3], linewidth=1.2)   # not a line's colour
        ax.plot([path[-1][0]], [path[-1][1]], "o", color=colors["series"][3], markersize=4)
    ylow, yhigh = min(ys + [0.0]), max(ys + [0.0])
    ypad = 0.25 * (yhigh - ylow) + 1
    ax.set_xlim(low - pad, high + pad)
    ax.set_ylim(ylow - ypad, yhigh + ypad)
    ax.set_xlabel(r"$x_1$", color=colors["muted"])
    ax.set_ylabel(r"$x_2$", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_vector_error(ax, case, result, step, colors) -> None:
    """max_i |x-bar_i - x_i^(k)| and, when the method has one, the relative variation Var^(k) (both on a log scale)."""
    shown = False
    errors = result.errors[: step + 1]
    pairs = [(k, e) for k, e in enumerate(errors) if e > 0]
    if pairs:
        ax.semilogy([p[0] for p in pairs], [p[1] for p in pairs], "o-", color=colors["curve"], markersize=4,
                    label=r"$\max_i |\bar{x}_i - x_i^{(k)}|$")
        shown = True
    keys = [c.key for c in result.table.columns]
    if "var" in keys:
        column = result.table.column("var")[: step + 1]
        var = [(k, float(v)) for k, v in enumerate(column) if not isinstance(v, str) and float(v) > 0]
        if var:
            ax.semilogy([p[0] for p in var], [p[1] for p in var], "s--", color=colors["highlight"], markersize=4,
                        label=r"$\mathrm{Var}^{(k)}$")
            shown = True
    if not shown:
        ax.text(0.5, 0.5, "No error to show (the exact solution is not known)", ha="center", va="center",
                transform=ax.transAxes, color=colors["muted"])
        return
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("k", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_betas(ax, case, result, step, colors) -> None:
    betas = [float(row[1]) for row in result.table.rows[: step + 1]]
    ax.bar(range(1, len(betas) + 1), betas, color=colors["accent"])
    ax.axhline(1, color=colors["highlight"], linestyle="--", linewidth=1, label=r"$1$")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("i", color=colors["muted"])
    ax.set_ylabel(r"$\beta_i$", color=colors["muted"])
    ax.set_xlim(0.5, len(result.table.rows) + 0.5)

def _draw_curves(ax, case, result, step, colors) -> None:
    """F_1 = 0 and F_2 = 0 as curves in the plane, with Newton's iterates."""
    problem = case.problem
    points = [s["x"] for s in result.steps[: step + 1]] + ([tuple(problem.exact)] if problem.exact else [])
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    xpad, ypad = 0.5 * (max(xs) - min(xs)) + 0.5, 0.5 * (max(ys) - min(ys)) + 0.5
    gx = np.linspace(min(xs) - xpad, max(xs) + xpad, 70)
    gy = np.linspace(min(ys) - ypad, max(ys) + ypad, 70)
    names = problem.variables
    for i, f in enumerate(problem.F):
        values = np.full((len(gy), len(gx)), np.nan)
        for r, y in enumerate(gy):
            for c, x in enumerate(gx):
                try:
                    values[r, c] = f.value(**{names[0]: float(x), names[1]: float(y)})
                except (ValueError, ZeroDivisionError, OverflowError):
                    pass
        ax.contour(gx, gy, values, levels=[0], colors=[colors["series"][i]], linewidths=1.4)
        ax.plot([], [], color=colors["series"][i], label=rf"$F_{i + 1} = 0$")
    path = [s["x"] for s in result.steps[: step + 1]]
    ax.plot([p[0] for p in path], [p[1] for p in path], "o-", color=colors["series"][3], markersize=4, linewidth=1)
    ax.set_xlabel(rf"${names[0]}$", color=colors["muted"])
    ax.set_ylabel(rf"${names[1]}$", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

# ------------------------------------------------------------------------------
# Chapter 5: the polynomial, the Lagrange basis (shape functions) and the error
# ------------------------------------------------------------------------------
def _interpolation_range(problem) -> tuple[float, float]:
    points = [float(x) for x in problem.nodes] + [float(problem.point)]
    low, high = min(points), max(points)
    pad = 0.08 * (high - low or 1)
    return low - pad, high + pad

def _draw_polynomial(ax, case, result, step, colors) -> None:
    problem = case.problem
    low, high = _interpolation_range(problem)
    xs = np.linspace(low, high, 400)
    p = interpolant(problem.nodes, problem.values, problem.slopes)
    if problem.f is not None:
        _, fs = _sample(problem.f, low, high)
        ax.plot(xs, fs, color=colors["muted"], linewidth=1.2, linestyle="--", label="$f(x)$")
    ax.plot(xs, [p(x) for x in xs], color=colors["curve"], linewidth=1.6, label="$p(x)$")
    ax.plot([float(x) for x in problem.nodes], [float(y) for y in problem.values], "o", color=colors["accent"],
            label="table")
    if result.value is not None:
        ax.plot([float(problem.point)], [float(result.value)], "s", color=colors["highlight"],
                label=r"$p(\bar{x})$")
    ax.set_xlim(low, high)
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_basis(ax, case, result, step, colors) -> None:
    """L_i(x) of the nodes: the shape functions N_i of an element with these nodes; the current row highlighted."""
    problem = case.problem
    low, high = _interpolation_range(problem)
    xs = np.linspace(low, high, 400)
    n = len(problem.nodes)
    for i in range(n):
        unit = [1 if j == i else 0 for j in range(n)]
        L = interpolant(problem.nodes, unit)
        current = i == min(step, n - 1)
        ax.plot(xs, [L(x) for x in xs], color=colors["series"][i % len(colors["series"])],
                linewidth=2.2 if current else 1.0, alpha=1 if current else 0.6, label=rf"$L_{i}(x)$")
    ax.plot([float(x) for x in problem.nodes], [0] * n, "o", color=colors["ink"], markersize=4)
    ax.axhline(1, color=colors["grid"], linewidth=0.8)
    _zero_line(ax, colors)
    ax.set_xlim(low, high)
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_interpolation_error(ax, case, result, step, colors) -> None:
    problem = case.problem
    if problem.f is None:
        ax.text(0.5, 0.5, "No error to show (the function is not known)", ha="center", va="center",
                transform=ax.transAxes, color=colors["muted"])
        return
    low, high = min(float(x) for x in problem.nodes), max(float(x) for x in problem.nodes)
    low, high = min(low, float(problem.point)), max(high, float(problem.point))
    xs = np.linspace(low, high, 600)
    f = [problem.f.value_at(float(x)) for x in xs]
    table = interpolant(problem.nodes, problem.values, problem.slopes)
    exact_values = [problem.f.value_at(float(v)) for v in problem.nodes]
    truncation = interpolant(problem.nodes, exact_values, problem.slopes)
    with_table = [abs(fx - table(float(x))) for x, fx in zip(xs, f, strict=True)]
    ax.plot(xs, [abs(fx - truncation(float(x))) for x, fx in zip(xs, f, strict=True)], color=colors["curve"], linewidth=1.4,
            label=r"truncation: $p$ through exact $f(x_i)$")
    if max(abs(float(y) - e) for y, e in zip(problem.values, exact_values, strict=True)) > 1e-14:
        ax.plot(xs, with_table, color=colors["muted"], linewidth=1.0, label="with the table's values (data error added)")
    if problem.max_derivative is not None and problem.slopes is None:
        factor = problem.max_derivative / math.factorial(problem.conditions)
        bound = [factor * abs(np.prod([x - float(v) for v in problem.nodes])) for x in xs]
        ax.plot(xs, bound, color=colors["highlight"], linestyle="--", linewidth=1.2, label="bound (4.2)")
    ax.axvline(float(problem.point), color=colors["past"], linewidth=0.8)
    ax.set_xlabel("x", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

# ------------------------------------------------------------------------------
# Chapter 6: what each rule integrates
# ------------------------------------------------------------------------------
def _draw_rule(ax, case, result, step, colors) -> None:
    """f and the area the rule really computes: the trapezoids, the parabolas of Simpson, or for Gauss-Legendre one
    rectangle per point, of height f(x_i) and width (b - a) w_i / 2; the current point highlighted."""
    problem = case.problem
    a, b = (float(v) for v in problem.interval)
    pad = 0.05 * (b - a)
    xs, ys = _sample(problem.f, a - pad, b + pad)
    ax.plot(xs, ys, color=colors["curve"], linewidth=1.6, label="$f(x)$")
    _zero_line(ax, colors)
    rows = result.table.rows
    current = min(step, len(rows) - 1)
    if case.method == "gauss_legendre":
        left = a
        for k, row in enumerate(rows):
            width = (b - a) * float(row[2]) / 2
            ax.bar(left, float(row[4]), width=width, align="edge", color=colors["accent"], alpha=0.35 if k == current else 0.15,
                   edgecolor=colors["accent"], linewidth=0.8)
            ax.plot([float(row[3])], [float(row[4])], "o", color=colors["highlight"] if k == current else colors["accent"])
            left += width
        ax.plot([], [], "s", color=colors["accent"], alpha=0.35, label=r"$\frac{b-a}{2}\,w_i \times f(x_i)$")
    else:
        x = [float(row[1]) for row in rows]
        f = [float(row[2]) for row in rows]
        if case.method == "trapezoidal":
            ax.fill_between(x, f, color=colors["accent"], alpha=0.15, label="trapezoids")
            ax.plot(x, f, color=colors["accent"], linewidth=1)
        else:
            for k in range(0, len(x) - 2, 2):
                local = np.linspace(x[k], x[k + 2], 40)
                p = interpolant(x[k:k + 3], f[k:k + 3])
                values = [p(t) for t in local]
                ax.fill_between(local, values, color=colors["accent"], alpha=0.15, label="parabolas" if k == 0 else None)
                ax.plot(local, values, color=colors["accent"], linewidth=1)
        ax.plot(x, f, "o", color=colors["accent"], markersize=3)
        ax.plot([x[current]], [f[current]], "o", color=colors["highlight"])
    ax.set_xlim(a - pad, b + pad)
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

# ------------------------------------------------------------------------------
# Chapter 4: the fit and its residual
# ------------------------------------------------------------------------------
def _fit_range(problem) -> tuple[float, float]:
    if problem.discrete:
        low, high = min(float(x) for x in problem.x), max(float(x) for x in problem.x)
        pad = 0.05 * (high - low or 1)
        return low - pad, high + pad
    return tuple(float(v) for v in problem.interval)

def _fitted(problem, result):
    coefficients = [float(a) for a in result.value]
    return lambda x: sum(c * g.value_at(x) for c, g in zip(coefficients, problem.basis, strict=True))

def _draw_fit(ax, case, result, step, colors) -> None:
    problem = case.problem
    low, high = _fit_range(problem)
    xs = np.linspace(low, high, 400)
    if problem.discrete:
        ax.plot([float(x) for x in problem.x], [float(y) for y in problem.y], "o", color=colors["accent"], label="table")
    else:
        _, fs = _sample(problem.f, low, high)
        ax.plot(xs, fs, color=colors["muted"], linestyle="--", linewidth=1.2, label="$f(x)$")
    if result.value is not None:
        g = _fitted(problem, result)
        ax.plot(xs, [g(x) for x in xs], color=colors["curve"], linewidth=1.6, label=r"$g(x) = \sum_k a_k\,g_k(x)$")
    ax.set_xlim(low, high)
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_residual(ax, case, result, step, colors) -> None:
    """r = f - g: what is left is orthogonal to every g_k (the minimum of (r | r))."""
    problem = case.problem
    if result.value is None:
        return
    g = _fitted(problem, result)
    if problem.discrete:
        xs = [float(x) for x in problem.x]
        ax.bar(xs, [float(y) - g(x) for x, y in zip(xs, problem.y, strict=True)], width=0.02 * (max(xs) - min(xs) or 1) * 4,
               color=colors["accent"], label=r"$r_i = y_i - g(x_i)$")
    else:
        low, high = _fit_range(problem)
        xs = np.linspace(low, high, 400)
        ax.plot(xs, [problem.f.value_at(x) - g(x) for x in xs], color=colors["curve"], linewidth=1.4, label="$r(x) = f(x) - g(x)$")
    _zero_line(ax, colors)
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

# ------------------------------------------------------------------------------
# Chapter 7: the solution in time and in the phase plane
# ------------------------------------------------------------------------------
def _draw_solution(ax, case, result, step, colors) -> None:
    problem = case.problem
    trajectory = result.steps[-1]["trajectory"]
    current = min(step, len(trajectory) - 1)
    ts = [p[0] for p in trajectory]
    for i, name in enumerate(problem.names):
        color = colors["series"][i % len(colors["series"])]
        ax.plot(ts[: current + 1], [p[1][i] for p in trajectory[: current + 1]], "o-", color=color, markersize=3,
                linewidth=1, label=rf"${name}_l$")
        if problem.exact is not None:
            fine = np.linspace(ts[0], ts[-1], 300)
            ax.plot(fine, [problem.exact[i].value_at(t) for t in fine], "--", color=color, linewidth=1, alpha=0.7,
                    label=rf"${name}(t)$ exact")
    ax.set_xlim(ts[0], ts[-1])
    ax.set_xlabel("t", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

def _draw_phase(ax, case, result, step, colors) -> None:
    """A system of two equations as a curve in the plane (y_1, y_2): a closed orbit is a conserved energy."""
    problem = case.problem
    trajectory = result.steps[-1]["trajectory"]
    current = min(step, len(trajectory) - 1)
    ax.plot([p[1][0] for p in trajectory[: current + 1]], [p[1][1] for p in trajectory[: current + 1]], "o-",
            color=colors["curve"], markersize=3, linewidth=1, label="computed")
    if problem.exact is not None:
        fine = np.linspace(trajectory[0][0], trajectory[-1][0], 400)
        ax.plot([problem.exact[0].value_at(t) for t in fine], [problem.exact[1].value_at(t) for t in fine], "--",
                color=colors["muted"], linewidth=1, label="exact")
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel(rf"${problem.names[0]}$", color=colors["muted"])
    ax.set_ylabel(rf"${problem.names[1]}$", color=colors["muted"])
    ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])

VECTOR_METHODS = {"gaussian_elimination", "lu_decomposition", "iterative_refinement", "inverse", "gauss_seidel", "jacobi",
                  "sassenfeld", "newton_system", "euler", "heun", "runge_kutta4"}

def views(case: Case) -> tuple[str, ...]:
    """The views of a case: those of its method, without the 2 x 2 pictures for larger systems."""
    two = len(getattr(case.problem, "A", ())) == 2 or len(getattr(case.problem, "variables", ())) == 2
    plane = len(getattr(case.problem, "names", ())) == 2
    error = getattr(case.problem, "exact", None) is not None or not isinstance(case.problem, ODEProblem)
    return tuple(v for v in VIEWS[case.method] if (two or v not in ("Lines", "Curves")) and (plane or v != "Phase")
                 and (error or v != "Error"))

DRAWERS = {"Intervals": _draw_intervals, "Cobweb": _draw_cobweb, "Tangents": _draw_tangents,
           "Secants": lambda ax, c, r, s, col: _draw_tangents(ax, c, r, s, col, secant=True), "Error": _draw_error,
           "Function": _draw_isolation, "Operations": _draw_operations, "Number line": _draw_number_line,
           "Matrix": _draw_matrix, "Lines": _draw_lines, "Betas": _draw_betas, "Curves": _draw_curves,
           "Polynomial": _draw_polynomial, "Basis": _draw_basis, "Rule": _draw_rule, "Fit": _draw_fit,
           "Residual": _draw_residual, "Solution": _draw_solution, "Phase": _draw_phase}

def draw_case_view(figure: Figure, case: Case, result: MethodResult, view: str, step: int | None = None,
                   colors: dict = DEFAULT_COLORS) -> None:
    last = step_count(result) - 1
    step = last if step is None else max(0, min(step, last))
    ax = _axes(figure, colors, f"{view}, step {step + 1} of {last + 1}")     # the case's title is in the view bar
    if not result.steps and view not in ("Operations", "Number line"):
        ax.text(0.5, 0.5, result.stop_reason.text, ha="center", va="center", transform=ax.transAxes, color=colors["muted"])
        return
    if view == "Error" and case.method in VECTOR_METHODS:
        _draw_vector_error(ax, case, result, step, colors)
    elif view == "Error" and isinstance(case.problem, InterpolationProblem):
        _draw_interpolation_error(ax, case, result, step, colors)
    else:
        DRAWERS[view](ax, case, result, step, colors)
    figure.tight_layout()

def draw_compare_view(figure: Figure, view: CompareView, colors: dict = DEFAULT_COLORS) -> None:
    ax = _axes(figure, colors, view.title)
    if view.kind == "table":
        ax.set_axis_off()
        ax.text(0.5, 0.5, "See the table below", ha="center", va="center", transform=ax.transAxes, color=colors["muted"])
        return
    palette = colors["series"]
    if view.kind == "bars":
        ax.bar([s.label for s in view.series], [s.y[0] for s in view.series],
               color=[palette[i % len(palette)] for i in range(len(view.series))])
        ax.tick_params(axis="x", labelrotation=15)
    else:
        for i, s in enumerate(view.series):
            ax.plot(s.x, s.y, "o-", color=palette[i % len(palette)], markersize=3, linewidth=1.2, label=s.label)
        if view.log_y:
            ax.set_yscale("log")
        if view.kind == "loglog":
            ax.set_xscale("log")
        ax.legend(fontsize=8, frameon=False, labelcolor=colors["ink"])
    ax.set_xlabel(view.xlabel, color=colors["muted"])
    ax.set_ylabel(view.ylabel, color=colors["muted"])
    figure.tight_layout()
