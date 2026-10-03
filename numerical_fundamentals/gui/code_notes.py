# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: code_notes.py
# ==============================================================================
"""
The code of each method as the Code tab shows it: the readable cores that run, in
the order they are read, and a short description of their parts. Each part is
anchored to a piece of a line of the code, never to a line number, so the
descriptions follow the code when it changes (a test checks every anchor). The
code is shown without its docstrings: it has to explain itself. Plain data: no Qt.
"""
import ast
import inspect
import textwrap
from dataclasses import dataclass
from pathlib import Path

from numerical_fundamentals import floating_point, integration, interpolation, least_squares, linear_systems, ode, roots

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

@dataclass(frozen=True)
class CodePart:
    anchors: tuple[str, ...]      # pieces of lines of the code: each marks a line of this part
    name: str
    text: str                     # one sentence

@dataclass(frozen=True)
class MethodCode:
    functions: tuple              # the cores, in reading order
    parts: tuple[CodePart, ...]

def part(name: str, text: str, *anchors: str) -> CodePart:
    return CodePart(anchors, name, text)

STOP = part("Stopping test", "Stop when two iterates are within the precision δ.", "<= precision")
HISTORY = part("History", "Every iterate is kept: the book's table and the figure are built from them.", "iterates.append(")
ELIMINATION = (
    part("Augmented matrix", "[A | b]: the right-hand side rides along with the rows.", "M = np.column_stack([A, b])"),
    part("Partial pivoting", "The pivot row has the largest |a_ik| of the column, so no multiplier exceeds 1 in size.",
         'p = max(range(k, n), key=lambda i: abs(M[i, k]))'),
    part("Zero pivot", "Only zeros on and below the diagonal: det(A) = 0, no unique solution.", "raise SingularMatrixError(f\"no pivot in column {k"),
    part("Row exchange", "Rows k and p change places.", "M[[k, p]] = M[[p, k]]"),
    part("Elimination", "Row i loses m_ik times the pivot row: the solution does not change.",
         "m = M[i, k] / M[k, k]", "M[i, k:] = M[i, k:] - m * M[k, k:]"),
    part("Multiplier kept", "m_ik is stored where the zero appears: these are the entries of L.", "M[i, k] = m"),
    part("Back substitution", "The triangular system from the last equation up.", "x[i] = (c[i] - sum(U[i, j] * x[j]"),
)
MARCH = part("March in time", "Advance t and keep (t, y) of every step.", "solution.append((t, y))")

METHOD_CODE = {
    "represent_in_base": MethodCode((floating_point.represent_in_base,), (
        part("Exact value", "0.1 is taken as 1/10, not as the double nearest to it.", "m = abs(Fraction(x))"),
        part("Normalize", "Bring the mantissa into [1/B, 1), counting the exponent e.", "m, e = m / base, e + 1", "m, e = m * base, e - 1"),
        part("Keep t digits", "The first t digits of the mantissa as an integer N; what is left is the rest.",
             "scaled = m * base ** digits", "N = math.floor(scaled)"),
        part("Round to nearest, ties to even", "IEEE 754 rounding: up when the rest exceeds one half, or equals it with N odd.",
             "if rest > Fraction(1, 2)"),
        part("fl(x)", "N units of the last place B^(e-t).", "return N * Fraction(base) ** (e - digits)"),
    )),
    "exponential_series": MethodCode((floating_point.exponential_series,), (
        part("Next term", "x^k/k! from the previous term: one multiplication and one division.", "term = term * x / k"),
        part("Partial sum", "Each sum is correct to a relative error u of itself, but the terms it adds are far larger.",
             "total = total + term"),
    )),
    "fixed_point": MethodCode((roots.fixed_point,), (
        part("Iteration", "Apply φ to the last iterate.", "x_new = phi(x)"),
        part("Corollary 3.1", "With k = max|φ′| < 1 the error is at most k/(1 − k) times the last step.",
             "error_bound = k / (1 - k) * abs(x_new - x)"),
        part("Stopping test", "Stop when that bound reaches the precision δ.", "if error_bound <= precision"),
        HISTORY,
    )),
    "newton": MethodCode((roots.newton,), (
        part("Newton step", "The root of the tangent at x: the first-order Taylor expansion f(x) + f′(x)(x_new − x) = 0.",
             "x_new = x - f(x) / df(x)"),
        STOP, HISTORY,
    )),
    "secant": MethodCode((roots.secant,), (
        part("Two starting points", "The secant needs two points and evaluates f once at each.", "f_old, fx = f(x0), f(x1)"),
        part("Slope of the secant", "The divided difference takes the place of f′(x).", "slope = (fx - f_old) / (x - x_old)"),
        part("Step", "The root of the secant line.", "x_new = x - fx / slope"),
        part("One evaluation per step", "Only the new point needs f.", "x, fx = x_new, f(x_new)"),
        STOP, HISTORY,
    )),
    "newton_system": MethodCode((roots.newton_system,), (
        part("Linear system", "J(x) Δ = −F(x) solved by Gaussian elimination: the Jacobian in place of f′, never inverted.",
             "delta = gaussian_elimination(J(x), -F(x))"),
        part("Update", "x^(k+1) = x^(k) + Δ.", "x_new = x + delta"),
        part("Stopping test", "Stop when no component moves more than δ.", "if max(abs(x_new - x)) <= precision"),
        HISTORY,
    )),
    "gaussian_elimination": MethodCode((linear_systems.triangularize, linear_systems.back_substitution,
                                        linear_systems.gaussian_elimination), ELIMINATION),
    "lu_decomposition": MethodCode((linear_systems.lu_decomposition, linear_systems.forward_substitution,
                                    linear_systems.back_substitution, linear_systems.lu_solve), (
        part("Partial pivoting", "The largest |u_ik| of the column; the exchange is recorded in P and in the multipliers already in L.",
             "p = max(range(k, n), key=lambda i: abs(U[i, k]))", "P[[k, p]] = P[[p, k]]", "L[[k, p], :k] = L[[p, k], :k]"),
        part("Multipliers into L", "l_ik = u_ik / u_kk.", "L[i, k] = U[i, k] / U[k, k]"),
        part("Elimination", "Row i of U loses l_ik times the pivot row.", "U[i, k + 1:] = U[i, k + 1:] - L[i, k] * U[k, k + 1:]"),
        part("Forward substitution", "Ly = Pb, from the first equation down.", "y[i] = (b[i] - sum(L[i, j] * y[j]"),
        part("Back substitution", "Ux = y, from the last equation up.", "x[i] = (c[i] - sum(U[i, j] * x[j]"),
        part("Reuse", "A new right-hand side costs only the two triangular systems.", "y = forward_substitution(L, P @ b)"),
    )),
    "cholesky": MethodCode((linear_systems.cholesky, linear_systems.forward_substitution, linear_systems.back_substitution,
                            linear_systems.cholesky_solve), (
        part("Diagonal", "l_jj: the square root of what the earlier columns leave of a_jj; positive when A is positive definite.",
             "L[j, j] = math.sqrt(A[j, j] - sum(L[j, k] ** 2 for k in range(j)))"),
        part("Below the diagonal", "l_ij from a_ij and the columns already computed, divided by the new l_jj.",
             "L[i, j] = (A[i, j] - sum(L[i, k] * L[j, k] for k in range(j))) / L[j, j]"),
        part("Forward substitution", "Ly = b, from the first equation down.", "y[i] = (b[i] - sum(L[i, j] * y[j]"),
        part("Back substitution", "Lᵀx = y, from the last equation up.", "x[i] = (c[i] - sum(U[i, j] * x[j]"),
        part("Reuse", "L is computed once; each new b costs only the two triangular systems.", "y = forward_substitution(L, b)"),
    )),
    "vandermonde": MethodCode((interpolation.vandermonde, interpolation.horner), (
        part("Size", "One unknown coefficient per condition: a value at each node, plus each given slope.",
             "size = len(nodes) + sum(1 for s in given_slopes if s is not None)"),
        part("Value row", "p(x_i) = a_0 + a_1 x_i + … + a_n x_i^n = y_i.", "X.append([x ** j for j in range(size)])"),
        part("Slope row (Hermite)", "p′(x_i) = a_1 + 2 a_2 x_i + … = y′_i.", "X.append([j * x ** (j - 1) if j > 0 else 0.0"),
        part("Solve", "The linear system Xa = y by Gaussian elimination.", "return gaussian_elimination(np.array(X), np.array(y))"),
        part("Horner", "p(x) by nested multiplication: n products for degree n.", "p = p * x + coefficient"),
    )),
    "lagrange": MethodCode((interpolation.lagrange_basis, interpolation.lagrange), (
        part("Basis polynomial", "L_i(x): a factor (x − x_j)/(x_i − x_j) for every other node, so L_i(x_j) = δ_ij.",
             "L = L * (x - nodes[j]) / (nodes[i] - nodes[j])"),
        part("Lagrange's form", "The values weight the basis: no system to solve.",
             "return sum(values[i] * lagrange_basis(nodes, i, x) for i in range(len(nodes)))"),
    )),
    "trapezoidal": MethodCode((integration.trapezoidal,), (
        part("Step", "h = (b − a)/n.", "h = (b - a) / n"),
        part("Ends", "f(a) and f(b) count once.", "total = f(a) + f(b)"),
        part("Inner points", "Every inner point belongs to two trapezoids: weight 2.", "total = total + 2 * f(a + i * h)"),
        part("Rule", "h/2 times the weighted sum.", "return h / 2 * total"),
    )),
    "simpson": MethodCode((integration.simpson,), (
        part("Ends", "f(a) and f(b) count once.", "total = f(a) + f(b)"),
        part("Weights 4, 2, 4, …", "Odd points are midpoints of a parabola (4); even inner points join two parabolas (2).",
             "weight = 4 if i % 2 == 1 else 2"),
        part("Rule", "h/3 times the weighted sum.", "return h / 3 * total"),
    )),
    "gauss_legendre": MethodCode((integration.legendre, integration.legendre_rule, integration.gauss_legendre), (
        part("Legendre recurrence", "k P_k = (2k − 1) z P_(k−1) − (k − 1) P_(k−2).", "previous, current = current, ((2 * k - 1)"),
        part("Starting guess", "Near the i-th root of P_n.", "z = math.cos(math.pi * (i + 0.75) / (n + 0.5))"),
        part("Newton on P_n", "The points are the roots of P_n, found by Newton's method (chapter 1).", "step = value / derivative"),
        part("Weight", "w_i = 2 / ((1 − z_i²) P_n′(z_i)²).", "weights.append(2 / ((1 - z * z) * derivative ** 2))"),
        part("Change of variables", "x = ((b − a) z + a + b)/2 moves [−1, 1] to [a, b].", "x = ((b - a) * z + a + b) / 2"),
        part("Rule", "(b − a)/2 Σ w_i f(x_i).", "return (b - a) / 2 * total"),
    )),
    "normal_equations": MethodCode((least_squares.discrete_inner_product, least_squares.continuous_inner_product,
                                    least_squares.normal_equations), (
        part("Discrete inner product", "A sum over the points of the table.", "return sum(u(x) * v(x) for x in points)"),
        part("Continuous inner product", "An integral over [a, b], by Gauss-Legendre.", "return (b - a) / 2 * sum(w * u(x) * v(x)"),
        part("Normal matrix", "G_lk = (g_l | g_k): symmetric.", "G = np.array([[inner_product(g_l, g_k)"),
        part("Right-hand side", "c_l = (g_l | f).", "c = np.array([inner_product(g_l, f)"),
        part("Solve", "Ga = c by Gaussian elimination.", "return gaussian_elimination(G, c)"),
    )),
    "euler": MethodCode((ode.euler,), (
        part("Euler step", "Follow the slope F(t, y) for a step h.", "y = y + h * F(t, y)"),
        MARCH,
    )),
    "heun": MethodCode((ode.heun,), (
        part("Slope at the start", "K1 = F(t, y).", "K1 = F(t, y)"),
        part("Slope at the predicted end", "Euler predicts y + h K1; K2 is the slope there.", "K2 = F(t + h, y + h * K1)"),
        part("Average", "The step uses the mean of the two slopes (the trapezoidal rule).", "y = y + h / 2 * (K1 + K2)"),
        MARCH,
    )),
    "runge_kutta4": MethodCode((ode.runge_kutta4,), (
        part("Four slopes", "At the start, twice at the middle (each from the previous slope), and at the end.",
             "K1 = F(t, y)", "K2 = F(t + h / 2, y + h / 2 * K1)", "K3 = F(t + h / 2, y + h / 2 * K2)", "K4 = F(t + h, y + h * K3)"),
        part("Weighted step", "Weights 1, 2, 2, 1: Simpson's rule when F does not depend on y.", "y = y + h / 6 * (K1 + 2 * K2 + 2 * K3 + K4)"),
        MARCH,
    )),
}

# A topic whose idea lives in other functions than its example's method
TOPIC_CODE = {
    "conditioning": MethodCode((linear_systems.infinity_norm, linear_systems.inverse, linear_systems.condition_number), (
        part("Norm", "‖A‖∞: the largest sum of |a_ij| along a row.", "return max(sum(abs(a) for a in row) for row in A)"),
        part("Inverse", "Column j of A⁻¹ solves A x = e_j, by Gaussian elimination.",
             "columns = [gaussian_elimination(A, e) for e in np.eye(n)]"),
        part("Condition number", "κ(A) = ‖A‖ ‖A⁻¹‖: how much a relative change of the data can grow in the solution.",
             "return infinity_norm(A) * infinity_norm(inverse(A))"),
    )),
}

def code_for(method: str, topic: str | None = None) -> MethodCode:
    return TOPIC_CODE.get(topic) or METHOD_CODE[method]

def without_docstring(function) -> str:
    """The source of a function with its docstring removed and its indentation undone."""
    source = textwrap.dedent(inspect.getsource(function))
    body = ast.parse(source).body[0].body
    lines = source.splitlines()
    first = body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        del lines[first.lineno - 1:first.end_lineno]
    return "\n".join(lines)

def readable_source(code: MethodCode) -> str:
    return "\n\n".join(without_docstring(function) for function in code.functions)

def locations(code: MethodCode) -> list[str]:
    """module.function of each core, with its file, for the caption of the Code tab."""
    result = []
    for function in code.functions:
        path = Path(inspect.getsourcefile(function)).resolve()
        try:
            relative = path.relative_to(REPOSITORY_ROOT).as_posix()
        except ValueError:
            relative = path.name
        result.append(f"{function.__name__}  ({relative})")
    return result

def anchor_lines(source: str, anchor: str) -> list[int]:
    """The 0-based lines of the source that contain the anchor."""
    return [i for i, line in enumerate(source.splitlines()) if anchor in line]

# The token kinds of VS Code's Dark+ theme with Pylance's semantic colours: def, lambda, None and the logical operators
# are "keyword"; the words that change the flow are "control"; names are a function (defined, called or built in), a
# class or module, or a variable.
KEYWORDS = {"def", "lambda", "None", "True", "False", "and", "or", "not", "is", "class", "global", "nonlocal"}
CONTROL = {"for", "in", "if", "elif", "else", "while", "return", "break", "continue", "raise", "try", "except", "finally",
           "with", "as", "import", "from", "pass", "yield"}
MODULES = {"np", "numpy", "math"}

def python_tokens(source: str) -> list[tuple[int, int, int, str]]:
    """(line, column, length, kind) of each coloured token of the source, lines 0-based; operators are left plain."""
    import builtins
    import io
    import keyword
    import tokenize

    tokens = [t for t in tokenize.generate_tokens(io.StringIO(source).readline)
              if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER)]
    result = []
    for index, token in enumerate(tokens):
        previous = tokens[index - 1].string if index > 0 else ""
        following = tokens[index + 1].string if index + 1 < len(tokens) else ""
        if token.type == tokenize.NAME:
            name = token.string
            built_in = getattr(builtins, name, None) if previous not in (".", "def") else None
            if name in CONTROL:
                kind = "control"
            elif name in KEYWORDS or keyword.iskeyword(name):
                kind = "keyword"
            elif isinstance(built_in, type):
                kind = "class"                       # range, zip, float are classes; abs, max are functions
            elif built_in is not None and following == "(":
                kind = "function"
            elif name in MODULES or name.endswith("Error") or previous in ("raise", "except"):
                kind = "class"
            elif previous == "def" or following == "(":
                kind = "function"
            else:
                kind = "variable"
        elif token.type == tokenize.NUMBER:
            kind = "number"
        elif token.type == tokenize.STRING:
            kind = "string"
        elif token.type == tokenize.COMMENT:
            kind = "comment"
        else:
            continue
        (line, column), (end_line, end_column) = token.start, token.end
        if end_line == line:
            result.append((line - 1, column, end_column - column, kind))
    return result
