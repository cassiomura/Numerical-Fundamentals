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

from numerical_fundamentals import integration, interpolation, least_squares, linear_systems, ode, roots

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
MARCH = part("March in time", "N equal steps. Each instant is t₀ + n (t_F − t₀)/N, not a sum of rounded steps; the stages of "
             "every step are kept.", "h = (tF - t0) / N", "t = t0 + (n + 1) * (tF - t0) / N", "solution.append((t, y))",
             "stages.append(evaluated)")
EULER_PARTS = (
    part("Slope", "The rule gives the slope of the present state, numerical from the second step on.", "k1 = F(t, y)"),
    part("Advance", "That slope is kept for the whole step.", "y_next = y + h * k1"),
    part("What was evaluated", "The instant, the state and the slope: one evaluation of F.", "return y_next, [(t, y, k1)]"),
    MARCH)
HEUN_PARTS = (
    part("Predicted end", "Euler predicts the state at the end of the step; k₂ is the slope there.", "y2 = y + h * k1",
         "k2 = F(t + h, y2)"),
    part("Average", "The advance uses the mean of the two slopes (the trapezoidal rule of chapter 5 when F does not depend on y).",
         "y_next = y + h / 2 * (k1 + k2)"))
RK4_PARTS = (
    part("Predicted states", "Each state comes from y_n along the slope found before it: the middle twice, then the end.",
         "y2 = y + h / 2 * k1", "y3 = y + h / 2 * k2", "y4 = y + h * k3"),
    part("Four slopes", "k₂ and k₃ at the same instant, at different states; k₄ at a predicted end that is not y_{n+1}.",
         "k2 = F(t + h / 2, y2)", "k3 = F(t + h / 2, y3)", "k4 = F(t + h, y4)"),
    part("Weighted step", "Weights 1, 2, 2, 1: Simpson's rule when F does not depend on y.",
         "y_next = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)"))

METHOD_CODE = {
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
    "legendre_roots": MethodCode((integration.legendre, integration.legendre_guess, roots.newton, integration.legendre_rule), (
        part("Legendre recurrence", "k P_k = (2k − 1) z P_(k−1) − (k − 1) P_(k−2): P_n and P_n′ without coefficients.",
             "previous, current = current, ((2 * k - 1)"),
        part("Starting guess", "cos(π(i + 3/4)/(n + 1/2)) lies close to the i-th root.", "math.cos(math.pi * (i + 0.75) / (n + 0.5))"),
        part("Newton's step (chapter 2)", "The root of the tangent: the method of chapter 2, unchanged.", "x_new = x - f(x) / df(x)"),
        part("One root per guess", "Newton on P_n from each guess finds the n roots.",
             "z = newton(P, dP, legendre_guess(n, i), precision, max_iterations)[-1]"),
        part("Weight", "w_i = 2 / ((1 − z_i²) P_n′(z_i)²).", "weights.append(2 / ((1 - z * z) * dP(z) ** 2))"),
    )),
    "gauss_legendre": MethodCode((integration.legendre, integration.legendre_guess, integration.legendre_rule,
                                  integration.gauss_points, integration.gauss_legendre), (
        part("Legendre recurrence", "k P_k = (2k − 1) z P_(k−1) − (k − 1) P_(k−2).", "previous, current = current, ((2 * k - 1)"),
        part("Starting guess", "Near the i-th root of P_n.", "math.cos(math.pi * (i + 0.75) / (n + 0.5))"),
        part("Newton on P_n", "The points are the roots of P_n, found by Newton's method of chapter 2.",
             "z = newton(P, dP, legendre_guess(n, i), precision, max_iterations)[-1]"),
        part("Weight", "w_i = 2 / ((1 − z_i²) P_n′(z_i)²).", "weights.append(2 / ((1 - z * z) * dP(z) ** 2))"),
        part("Change of variables", "x_i = (a + b)/2 + (b − a)/2 z_i moves [−1, 1] to [a, b].",
             "xs = [(a + b) / 2 + (b - a) / 2 * z for z in points]"),
        part("Weights on [a, b]", "dx = (b − a)/2 dz: W_i = (b − a)/2 w_i.", "Ws = [(b - a) / 2 * w for w in weights]"),
        part("Rule", "Σ W_i f(x_i): n evaluations of f.", "total = total + W * f(x)"),
    )),
    "normal_equations": MethodCode((least_squares.discrete_inner_product, least_squares.continuous_inner_product,
                                    least_squares.normal_equations), (
        part("Discrete inner product", "A sum over the points of the table.", "return sum(u(x) * v(x) for x in points)"),
        part("Continuous inner product", "An integral over [a, b], by Gauss-Legendre.", "return (b - a) / 2 * sum(w * u(x) * v(x)"),
        part("Normal matrix", "G_lk = (g_l | g_k): symmetric.", "G = np.array([[inner_product(g_l, g_k)"),
        part("Right-hand side", "c_l = (g_l | f).", "c = np.array([inner_product(g_l, f)"),
        part("Cholesky", "G is symmetric positive definite: G = LLᵀ, then two triangular systems (chapter 1).",
             "L = cholesky(G)", "return cholesky_solve(L, c)"),
    )),
    "euler": MethodCode((ode.euler_step, ode.march), EULER_PARTS),
    "heun": MethodCode((ode.heun_step, ode.march), (
        part("Slope at the start", "k₁ = F(t_n, y_n).", "k1 = F(t, y)"), *HEUN_PARTS, MARCH)),
    "runge_kutta4": MethodCode((ode.runge_kutta4_step, ode.march), (*RK4_PARTS, MARCH)),
}

# A topic whose idea lives in other functions than its example's method
TOPIC_CODE = {
    "lu_factorization": MethodCode((linear_systems.lu_decomposition, linear_systems.forward_substitution,
                                    linear_systems.back_substitution, linear_systems.lu_solve), (
        part("Partial pivoting", "The entry of largest absolute value in the active column, among the rows still available.",
             "p = max(range(k, n), key=lambda i: abs(U[i, k]))"),
        part("Row exchange", "Rows k and p change places in U, in P and in the multipliers already stored in L.",
             "U[[k, p]] = U[[p, k]]", "P[[k, p]] = P[[p, k]]", "L[[k, p], :k] = L[[p, k], :k]"),
        part("Multipliers into L", "l_ik = u_ik / u_kk: what elimination multiplies the pivot row by.", "L[i, k] = U[i, k] / U[k, k]"),
        part("Elimination", "Row i of U loses l_ik times the pivot row: the solution does not change.",
             "U[i, k + 1:] = U[i, k + 1:] - L[i, k] * U[k, k + 1:]"),
        part("Forward substitution", "Ly = Pb, from the first equation down.", "y[i] = (b[i] - sum(L[i, j] * y[j]"),
        part("Back substitution", "Ux = y, from the last equation up.", "x[i] = (c[i] - sum(U[i, j] * x[j]"),
        part("Reuse", "A new right-hand side takes only the two triangular systems; the factors are not computed again.",
             "y = forward_substitution(L, P @ b)"),
    )),
    "cholesky": MethodCode((linear_systems.cholesky, linear_systems.forward_substitution, linear_systems.back_substitution,
                            linear_systems.cholesky_solve), (
        part("Diagonal", "l_jj: the square root of what the earlier columns leave of a_jj. It exists in every column when A is "
                         "positive definite; math.sqrt refuses a negative number.",
             "L[j, j] = math.sqrt(A[j, j] - sum(L[j, k] ** 2 for k in range(j)))"),
        part("Below the diagonal", "l_ij from a_ij and the columns already computed, divided by the new l_jj. Only the lower half "
                                   "of A is read.",
             "L[i, j] = (A[i, j] - sum(L[i, k] * L[j, k] for k in range(j))) / L[j, j]"),
        part("Two triangular systems", "Ly = b, then Lᵀx = y: the second factor is the transpose of the first.",
             "y = forward_substitution(L, b)", "return back_substitution(L.T, y)"),
    )),
    "conditioning": MethodCode((linear_systems.norm, linear_systems.singular_values, linear_systems.condition_number,
                                linear_systems.residual, linear_systems.scaled_residual), (
        part("Already orthogonal", "A pair of columns orthogonal to rounding is left alone; a sweep without rotations ends the work.",
             "if abs(gamma) <= EPSILON * math.sqrt(alpha * beta):"),
        part("Rotate two columns", "Columns p and q are turned in their plane by the angle that makes them orthogonal.",
             "zeta = (beta - alpha) / (2 * gamma)", "U[:, p], U[:, q] = c * U[:, p] - s * U[:, q], s * U[:, p] + c * U[:, q]"),
        part("Singular values", "The lengths of the orthogonal columns, largest first.",
             "return sorted((norm(U[:, j]) for j in range(n)), reverse=True)"),
        part("Condition number", "κ₂(A) = σ_max / σ_min: no inverse is formed.", "return sigma[0] / sigma[-1]"),
        part("Residual", "r = b − A x: what the computed x leaves of each equation.", "return b - A @ x"),
        part("Scaled residual", "η compares the residual with the sizes of the data and of the solution. It is not the error.",
             "return norm(residual(A, x, b)) / (singular_values(A)[0] * norm(x) + norm(b))"),
    )),
    "polynomial": MethodCode((interpolation.lagrange_basis, interpolation.lagrange, interpolation.barycentric_weights,
                              interpolation.barycentric), (
        part("Basis polynomial", "L_i(x): one factor (x − x_j)/(x_i − x_j) for every other node, so L_i(x_j) = δ_ij.",
             "L = L * (x - nodes[j]) / (nodes[i] - nodes[j])"),
        part("Lagrange's form", "The values weight the basis: no system to solve.",
             "return sum(values[i] * lagrange_basis(nodes, i, x) for i in range(len(nodes)))"),
        part("Barycentric weights", "w_i = 1/∏(x_i − x_j), computed once: they depend on the nodes only.",
             "product = product * (nodes[i] - nodes[j])", "weights.append(1.0 / product)"),
        part("At a node", "The value itself is returned: no division by zero.", "if x == x_i:"),
        part("Barycentric formula", "The same polynomial as Lagrange's form, n terms per point.",
             "numerator = numerator + w_i * y_i / (x - x_i)", "return numerator / denominator"),
    )),
    "discrete": MethodCode((least_squares.discrete_inner_product, least_squares.weighted_inner_product,
                            least_squares.normal_equations), (
        part("Inner product of a table", "(u | v): the sum of u(x_i) v(x_i) over the points. Σ r_i² is (r | r).",
             "return sum(u(x) * v(x) for x in points)"),
        part("Weights", "Each point may count with its own weight w_i.", "return sum(w * u(x) * v(x) for x, w in zip(points, weights))"),
        part("Normal matrix", "G_lk = (g_l | g_k), the entries of BᵀB: symmetric.", "G = np.array([[inner_product(g_l, g_k)"),
        part("Right-hand side", "c_l = (g_l | f), the entries of Bᵀy.", "c = np.array([inner_product(g_l, f)"),
        part("Cholesky", "G is symmetric positive definite when the g_k are independent on the points: G = LLᵀ, then two "
                         "triangular systems (chapter 1).", "L = cholesky(G)", "return cholesky_solve(L, c)"),
    )),
    "continuous": MethodCode((least_squares.continuous_inner_product, least_squares.normal_equations), (
        part("Points of the rule", "The Gauss-Legendre points of chapter 5, moved from [−1, 1] to [a, b].",
             "xs = [((b - a) * z + a + b) / 2 for z in points]"),
        part("Inner product of an interval", "(u | v) = ∫ u v dx as a weighted sum: exact for polynomial products up to degree 79.",
             "return (b - a) / 2 * sum(w * u(x) * v(x)"),
        part("Gram matrix", "G_lk = (g_l | g_k): the same normal system as for a table, with another inner product.",
             "G = np.array([[inner_product(g_l, g_k)"),
        part("Right-hand side", "c_l = (g_l | f).", "c = np.array([inner_product(g_l, f)"),
        part("Cholesky", "G = LLᵀ, then two triangular systems (chapter 1).", "L = cholesky(G)", "return cholesky_solve(L, c)"),
    )),
    "orthogonal_basis": MethodCode((least_squares.orthogonal_coefficients, least_squares.normal_equations), (
        part("One coefficient at a time", "With (g_l | g_k) = 0 for l ≠ k the system is diagonal: a_k = (g_k | f)/(g_k | g_k).",
             "return [inner_product(g_k, f) / inner_product(g_k, g_k) for g_k in basis]"),
        part("The general case", "Any basis: the whole Gram matrix, and a system to solve.", "G = np.array([[inner_product(g_l, g_k)",
             "return cholesky_solve(L, c)"),
    )),
    "fixed_point": MethodCode((roots.fixed_point_iteration,), (
        part("Start", "x_0 is the first iterate; the list keeps every one, for the table and the figure.", "iterates = [x]"),
        part("Residual test", "Stop at the first x_k with |f(x_k)| below the tolerance: the same test for every φ.",
             "if abs(f(x)) < tolerance:"),
        part("Iteration", "x_{k+1} = φ(x_k): the only place where φ appears.", "x = phi(x)"),
        part("Limit", "At most max_iterations steps: a sequence that never meets the test still ends.",
             "for k in range(max_iterations):"),
    )),
    "newton": MethodCode((roots.newton_phi, roots.newton_iteration, roots.fixed_point_iteration), (
        part("Newton's φ", "φ_N(x) = x − f(x)/f′(x): the root of the tangent at x. It divides by f′(x): a zero slope stops it.",
             "return x - f(x) / df(x)"),
        part("Newton is a fixed point", "The iteration of φ_N with the same residual test as any other φ.",
             "return fixed_point_iteration(newton_phi(f, df), f, x0, tolerance, max_iterations)"),
        part("Residual test", "Stop at the first x_k with |f(x_k)| below the tolerance.", "if abs(f(x)) < tolerance:"),
        part("Iteration", "x_{k+1} = φ_N(x_k).", "x = phi(x)"),
    )),
    "newton_cotes": MethodCode((integration.trapezoidal, integration.simpson), (
        part("Step", "h = (b − a)/n: n subintervals, n + 1 values of f.", "h = (b - a) / n"),
        part("Ends", "f(a) and f(b) belong to one piece each.", "total = f(a) + f(b)"),
        part("Trapezoids", "Every inner point belongs to two lines: weight 2, then h/2.", "total = total + 2 * f(a + i * h)",
             "return h / 2 * total"),
        part("Simpson", "Odd points are the middles of parabolas (4), even inner points join two parabolas (2); then h/3.",
             "weight = 4 if i % 2 == 1 else 2", "return h / 3 * total"),
    )),
    "gauss_legendre": MethodCode((integration.legendre, integration.legendre_guess, roots.newton, integration.legendre_rule,
                                  integration.gauss_points, integration.gauss_legendre), (
        part("Legendre recurrence", "k P_k = (2k − 1) z P_(k−1) − (k − 1) P_(k−2): P_n and P_n′ without coefficients.",
             "previous, current = current, ((2 * k - 1)"),
        part("Starting guess", "cos(π(i + 3/4)/(n + 1/2)) lies close to the i-th root.", "math.cos(math.pi * (i + 0.75) / (n + 0.5))"),
        part("Newton's step (chapter 2)", "The root of the tangent: the method of chapter 2, unchanged.", "x_new = x - f(x) / df(x)"),
        part("One root per guess", "Newton on P_n from each guess finds the n nodes.",
             "z = newton(P, dP, legendre_guess(n, i), precision, max_iterations)[-1]"),
        part("Weight", "w_i = 2 / ((1 − z_i²) P_n′(z_i)²).", "weights.append(2 / ((1 - z * z) * dP(z) ** 2))"),
        part("Map to [a, b]", "x_i = (a + b)/2 + (b − a)/2 z_i and W_i = (b − a)/2 w_i, since dx = (b − a)/2 dz.",
             "xs = [(a + b) / 2 + (b - a) / 2 * z for z in points]", "Ws = [(b - a) / 2 * w for w in weights]"),
        part("Rule", "Σ W_i f(x_i): n evaluations of f.", "total = total + W * f(x)"),
    )),
    "interpolation_error": MethodCode((interpolation.equally_spaced_nodes, interpolation.chebyshev_lobatto_nodes,
                                       interpolation.interval_of, interpolation.piecewise_linear), (
        part("Equally spaced nodes", "x_i from a to b with a constant spacing, the ends included and exactly symmetric.",
             "return [(a * (n - 1 - i) + b * i) / (n - 1) for i in range(n)]"),
        part("Chebyshev-Lobatto nodes", "cos(iπ/(n − 1)) written as a sine: the same points, from −1 to 1, exactly symmetric.",
             "return [math.sin(math.pi * (2 * i - n + 1) / (2 * (n - 1))) for i in range(n)]"),
        part("The piece of x", "The interval [x_k, x_{k+1}] that contains x.", "while k < len(nodes) - 2 and x > nodes[k + 1]:"),
        part("A line through two values", "Only the two neighbouring values are used: a local construction.",
             "return (1 - t) * values[k] + t * values[k + 1]"),
    )),
    "hermite": MethodCode((interpolation.hermite_basis, interpolation.cubic_hermite, interpolation.cubic_hermite_slope,
                           interpolation.piecewise_hermite), (
        part("Basis in t", "H_00, H_10, H_01, H_11 on [0, 1]: each matches one of the four conditions.",
             "return (2 * t ** 3 - 3 * t ** 2 + 1,"),
        part("Local variable", "h = x_1 − x_0 and t = (x − x_0)/h: the actual length of the piece.", "t = (x - x0) / h"),
        part("Factor h", "The slopes are derivatives in x and the basis is in t: dx = h dt.",
             "return H00 * y0 + h * H10 * m0 + H01 * y1 + h * H11 * m1"),
        part("Slope", "p′(x) = (1/h) dp/dt: it gives m_0 at x_0 and m_1 at x_1.",
             "return (dH00 * y0 + h * dH10 * m0 + dH01 * y1 + h * dH11 * m1) / h"),
        part("Pieces", "Each piece takes the values and slopes of its two nodes; neighbours share them.",
             "return cubic_hermite(nodes[k], nodes[k + 1], values[k], values[k + 1], slopes[k], slopes[k + 1], x)"),
    )),
    "euler": MethodCode((ode.euler_step, ode.march), EULER_PARTS),
    "runge_kutta": MethodCode((ode.heun_step, ode.runge_kutta4_step, ode.march), (*HEUN_PARTS, *RK4_PARTS, MARCH)),
    "stability": MethodCode((ode.euler_amplification, ode.runge_kutta4_amplification, ode.implicit_euler_amplification,
                             ode.implicit_euler_step), (
        part("Euler's factor", "On y′ = λy one step multiplies y by 1 + z, with z = hλ.", "return 1 + z"),
        part("RK4's factor", "The Taylor series of e^z up to z⁴: what the four slopes reproduce on this problem.",
             "return 1 + z + z ** 2 / 2 + z ** 3 / 6 + z ** 4 / 24"),
        part("Implicit Euler's factor", "Between 0 and 1 in size for every z on the negative real axis.", "return 1 / (1 - z)"),
        part("An equation per step", "y_{n+1} appears on both sides: it is the root of g.", "return Y - y - h * F(t + h, Y)"),
        part("Newton inside the step", "The root by Newton's method (chapter 2), from y_n.",
             "y_next = newton(g, dg, y, precision)[-1]"),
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
