# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: equations.py
# ==============================================================================
"""
The equations each step block shows, as mathtext, numbered (1), (2)... in panel
order. They must match what the code computes. Plain data: no Qt here.
"""
from dataclasses import dataclass

from numerical_fundamentals.cases import Case
from numerical_fundamentals.problems import (ExpressionProblem, IntegrationProblem, InterpolationProblem, LeastSquaresProblem,
                                             LinearSystemProblem, NonlinearSystemProblem, ODEProblem, RepresentationProblem,
                                             RootProblem, SystemProblem)

@dataclass(frozen=True)
class Equation:
    key: str            # key of its theory in theory.THEORIES
    latex: str          # full mathtext string, "$...$"
    explanation: str    # one sentence, the tooltip

def problem_equations(case: Case) -> list[Equation]:
    problem = case.problem
    if isinstance(problem, ExpressionProblem):
        return [Equation("expression", f"${problem.expression.latex()}$", "The formula, evaluated one operation at a time.")]
    if isinstance(problem, RepresentationProblem):
        return [Equation("normalized", rf"$x = {problem.value} \;\to\; \pm 0.d_1 d_2 \ldots d_{{{problem.digits}}} \times {problem.base}^e$",
                         "The number to write in base B with t digits.")]
    if isinstance(problem, SystemProblem):
        return [Equation("system", rf"$F(B,\,t,\,m,\,M) = F({problem.base},\,{problem.digits},\,{problem.min_exponent},\,"
                                   rf"{problem.max_exponent})$", "The floating-point system: base, digits and exponent range.")]
    if isinstance(problem, LinearSystemProblem):
        if problem.b is None:
            return [Equation("inverse_problem", rf"$A\,A^{{-1}} = I,\quad A \in \mathbb{{R}}^{{{problem.n} \times {problem.n}}}$",
                             "Find the matrix whose product with A is the identity.")]
        return [Equation("linear_system", rf"$A\,x = b,\quad A \in \mathbb{{R}}^{{{problem.n} \times {problem.n}}}$",
                         "n linear equations in n unknowns, with a unique solution when det(A) is not zero.")]
    if isinstance(problem, ODEProblem):
        t0, tf = (f"{float(v):.4g}" for v in problem.interval)
        rows = r",\quad ".join(f"{name}' = {f.latex()}" for name, f in zip(problem.names, problem.F, strict=True))
        start = ", ".join(f"{name}({t0}) = {float(v):g}" for name, v in zip(problem.names, problem.y0, strict=True))
        return [Equation("initial_value_problem", rf"${rows},\quad {start},\quad t \in [{t0},\,{tf}]$",
                         "An initial value problem: the derivative and the starting value determine the solution.")]
    if isinstance(problem, LeastSquaresProblem):
        family = r",\ ".join(g.latex() for g in problem.basis)
        product = (r"(u\,|\,v) = \sum_i u(x_i)\,v(x_i)" if problem.discrete else
                   rf"(u\,|\,v) = \int_{{{float(problem.interval[0]):g}}}^{{{float(problem.interval[1]):.4g}}} u\,v\,dx")
        return [Equation("least_squares_problem", rf"$\min_a\,(f - g\,|\,f - g),\quad g \in \mathrm{{span}}\{{{family}\}}$",
                         "The g of the family closest to f, in the norm of the inner product."),
                Equation("inner_product", f"${product}$", "Discrete for a table, continuous for a function.")]
    if isinstance(problem, IntegrationProblem):
        a, b = (f"{float(v):g}" for v in problem.interval)
        return [Equation("integral", rf"$I = \int_{{{a}}}^{{{b}}} {problem.f.latex()}\,dx$",
                         "The integral to approximate from values of f.")]
    if isinstance(problem, InterpolationProblem):
        slopes = r",\quad p'(x_i) = y'_i" if problem.slopes is not None else ""
        return [Equation("interpolation_problem", rf"$p(x_i) = y_i,\ i = 0, \ldots, {len(problem.nodes) - 1}{slopes},"
                                                  rf"\quad \mathrm{{find}}\ p(\bar{{x}}),\ \bar{{x}} = {float(problem.point):g}$",
                         "A polynomial of degree at most n through the table, evaluated at x-bar.")]
    if isinstance(problem, NonlinearSystemProblem):
        rows = r",\quad ".join(f"{f.latex()} = 0" for f in problem.F)
        return [Equation("nonlinear_system", f"${rows}$", "n nonlinear equations F(x) = 0 in n unknowns.")]
    assert isinstance(problem, RootProblem)
    variable = problem.f.variables[0]
    symbol = {"theta": r"\theta"}.get(variable, variable)
    equations = [Equation("root_problem", f"$f({symbol}) = {problem.f.latex()} = 0$", "The equation whose root is sought.")]
    if problem.phi is not None:
        equations.append(Equation("fixed_point_form", rf"${symbol} = \varphi({symbol}) = {problem.phi.latex()}$",
                                  "The same equation written as a fixed point."))
    return equations

MULTIPLIER = Equation("multiplier", r"$m_{ik} = \frac{a_{ik}}{a_{kk}},\quad |a_{kk}| = \max_{i \geq k} |a_{ik}|\ \mathrm{(pivoting)}$",
                      "The multiplier of row i at stage k; with pivoting, the pivot is the largest entry of the column.")
ELIMINATION = Equation("elimination", r"$a_{ij} \leftarrow a_{ij} - m_{ik}\,a_{kj},\qquad b_i \leftarrow b_i - m_{ik}\,b_k$",
                       "Subtract m_ik times the pivot row: the solution does not change (Property 2.1).")
BACK = Equation("back_substitution", r"$x_i = \frac{b_i - \sum_{j > i} a_{ij}\,x_j}{a_{ii}}$",
                "Solve the triangular system from the last unknown up.")
VARIATION = Equation("variation", r"$\mathrm{Var}^{(k)} = \max_i \frac{|x_i^{(k)} - x_i^{(k-1)}|}{|x_i^{(k)}|} \leq \varepsilon$",
                     "The stopping test of the iterative methods: the relative change of the last iterate.")

METHOD_EQUATIONS = {
    "evaluate_stepwise": [Equation("rounding", r"$fl(a \circ b) = (a \circ b)(1 + \epsilon),\quad |\epsilon| \leq u$",
                                   "Every operation is done exactly and then rounded to t digits.")],
    "represent_in_base": [Equation("digits", r"$d_k = \lfloor B\,m_k \rfloor,\quad m_{k+1} = B\,m_k - d_k$",
                                   "Each multiplication of the mantissa by B gives the next digit.")],
    "enumerate_system": [Equation("count", r"$N_F = 2(B-1)B^{t-1}(M-m+1) + 1$",
                                  "How many numbers the system has, zero and negatives included.")],
    "isolate_by_table": [Equation("bolzano", r"$f(a)\,f(b) < 0 \;\Rightarrow\; \exists\,\bar{x} \in (a,\,b)$",
                                  "A sign change of a continuous f traps a root.")],
    "bisection": [Equation("midpoint", r"$\tilde{x}_i = \frac{a_i + b_i}{2}$", "The midpoint of the current interval."),
                  Equation("half_width", r"$\varepsilon_i = \frac{|b_i - a_i|}{2}$", "Half the interval: the root is within it.")],
    "fixed_point": [Equation("iteration", r"$x_{n+1} = \varphi(x_n)$", "Apply phi to the last iterate."),
                    Equation("contraction", r"$k = \max_I |\varphi'(x)| < 1$", "Theorem 3.1: phi must shrink distances on I.")],
    "fixed_point_prescribed_precision": [
        Equation("iteration", r"$x_{n+1} = \varphi(x_n)$", "Apply phi to the last iterate."),
        Equation("prescribed", r"$x_n - 2\delta < \varphi(x_n - 2\delta) \;\Rightarrow\; \tilde{x} = x_n - \delta$",
                 "For a decreasing sequence: once x_n - 2 delta is below the root, the root is bracketed.")],
    "newton": [Equation("newton", r"$x_{n+1} = x_n - \frac{f(x_n)}{f'(x_n)}$", "The root of the tangent at x_n.")],
    "secant": [Equation("secant", r"$x_{n+1} = x_n - f(x_n)\,\frac{x_n - x_{n-1}}{f(x_n) - f(x_{n-1})}$",
                        "The root of the secant through the last two points.")],
    "newton_system": [Equation("newton_system", r"$J(x^{(k)})\,\Delta^{(k)} = -F(x^{(k)}),\quad x^{(k+1)} = x^{(k)} + \Delta^{(k)}$",
                               "Linearize F at x^(k) and solve the linear system by Gaussian elimination.")],
    "gaussian_elimination": [MULTIPLIER, ELIMINATION, BACK],
    "lu_decomposition": [Equation("lu", r"$PA = LU,\qquad L\,y = Pb,\qquad U\,x = y$",
                                  "The elimination written as a factorization: L holds the multipliers."), BACK],
    "iterative_refinement": [Equation("residual", r"$r^{(k)} = b - A\,x^{(k)}\quad (2t\ \mathrm{digits})$",
                                      "The residual, computed with twice the digits and rounded back."),
                             Equation("correction", r"$A\,c^{(k)} = r^{(k)},\qquad x^{(k+1)} = x^{(k)} + c^{(k)}$",
                                      "Solve for the correction with the stored multipliers and swaps."), VARIATION],
    "inverse": [Equation("inverse_columns", r"$A\,x_j = e_j,\quad j = 1, \ldots, n$",
                         "Column j of the inverse solves a system with the j-th column of I."), MULTIPLIER, BACK],
    "gauss_seidel": [Equation("seidel", r"$x_i^{(k+1)} = \frac{1}{a_{ii}}\left[b_i - \sum_{j<i} a_{ij}x_j^{(k+1)} - \sum_{j>i} a_{ij}x_j^{(k)}\right]$",
                              "Each new component is used at once in the next ones."), VARIATION],
    "jacobi": [Equation("jacobi", r"$x_i^{(k+1)} = \frac{1}{a_{ii}}\left[b_i - \sum_{j \neq i} a_{ij}x_j^{(k)}\right]$",
                        "Every component from the previous iterate only (beyond the book)."), VARIATION],
    "vandermonde": [Equation("vandermonde", r"$p(x_i) = \sum_{j=0}^{n} a_j\,x_i^j = y_i \;\Leftrightarrow\; X\,a = y,\quad X_{ij} = x_i^j$",
                             "One equation per node: a linear system for the coefficients."),
                    Equation("hermite_row", r"$p'(x_i) = \sum_{j=1}^{n} j\,a_j\,x_i^{j-1} = y'_i$",
                             "A given slope adds one more row (Hermite): the beam element's [A]{C} = {V}.")],
    "lagrange": [Equation("lagrange_basis", r"$L_i(x) = \prod_{j \neq i} \frac{x - x_j}{x_i - x_j},\qquad L_i(x_j) = \delta_{ij}$",
                          "One polynomial per node: 1 at its node, 0 at the others (the shape functions)."),
                 Equation("lagrange_form", r"$p(x) = \sum_{i=0}^{n} y_i\,L_i(x)$", "The table's values weight the basis: no system.")],
    "trapezoidal": [Equation("trapezoids", r"$I \approx \frac{h}{2}\left[f_0 + 2f_1 + \cdots + 2f_{n-1} + f_n\right],\quad h = \frac{b-a}{n}$",
                             "The integral of the piecewise linear interpolant.")],
    "simpson": [Equation("simpson", r"$I \approx \frac{h}{3}\left[f_0 + 4f_1 + 2f_2 + \cdots + 4f_{n-1} + f_n\right],\quad n\ \mathrm{even}$",
                         "The integral of a parabola through each pair of subintervals.")],
    "gauss_legendre": [Equation("legendre_points", r"$P_n(z_i) = 0,\qquad w_i = \frac{2}{(1 - z_i^2)\,P_n'(z_i)^2}$",
                                "The points are the roots of the Legendre polynomial, found by Newton's method."),
                       Equation("gauss_formula", r"$I \approx \frac{b-a}{2}\sum_{i=1}^{n} w_i\,f\left(\frac{(b-a)\,z_i + a + b}{2}\right)$",
                                "The rule on [-1, 1], moved to [a, b].")],
    "normal_equations": [Equation("normal_system", r"$\sum_{k=0}^{m} (g_l\,|\,g_k)\,a_k = (g_l\,|\,f),\quad l = 0, \ldots, m$",
                                  "The normal system: symmetric, solved by Gaussian elimination.")],
    "euler": [Equation("step", r"$t_l = t_0 + l\,h,\qquad h = \frac{t_F - t_0}{n}$", "Equally spaced steps."), Equation("euler", r"$y_{l+1} = y_l + h\,F(t_l,\,y_l)$",
                       "Follow the tangent for one step.")],
    "heun": [Equation("step", r"$t_l = t_0 + l\,h,\qquad h = \frac{t_F - t_0}{n}$", "Equally spaced steps."), Equation("heun", r"$K_1 = F(t_l, y_l),\ K_2 = F(t_l + h,\ y_l + h K_1),\ y_{l+1} = y_l + \frac{h}{2}(K_1 + K_2)$",
                      "Average the slope at the start and at the end predicted by Euler.")],
    "runge_kutta4": [Equation("step", r"$t_l = t_0 + l\,h,\qquad h = \frac{t_F - t_0}{n}$", "Equally spaced steps."), Equation("runge_kutta4", r"$y_{l+1} = y_l + \frac{h}{6}\left(K_1 + 2K_2 + 2K_3 + K_4\right)$",
                              "Four slopes: at the start, twice at the middle, at the end (3.11).")],
    "sassenfeld": [Equation("sassenfeld", r"$\beta_i = \frac{1}{|a_{ii}|}\left[\sum_{j<i}|a_{ij}|\,\beta_j + \sum_{j>i}|a_{ij}|\right]$",
                            "How much of the previous error can reach x_i (8.6).")],
}

ITERATIVE = {"bisection", "fixed_point", "fixed_point_prescribed_precision", "newton", "secant"}
ORDER = Equation("observed_order", r"$p \approx \frac{\ln(e_{n+1}/e_n)}{\ln(e_n/e_{n-1})}$",
                 "The order measured on the errors e_n = |x-bar - x_n|.")
CERTIFICATE = Equation("certificate", r"$f(\tilde{x} - \varepsilon)\,f(\tilde{x} + \varepsilon) < 0$",
                       "A sign change around x-tilde proves the error is below epsilon.")
RESULT_EQUATIONS = {
    "evaluate_stepwise": [Equation("unit_roundoff", r"$\frac{|fl(a \circ b) - a \circ b|}{|a \circ b|} \leq u = \frac{1}{2}B^{1-t}\ \mathrm{(round)},\ B^{1-t}\ \mathrm{(chop)}$",
                                   "The relative error of one rounding is at most u; chopping doubles it.")],
    "represent_in_base": [Equation("representation_error", r"$|x - fl(x)| \leq \frac{1}{2}B^{e-t}\ \mathrm{(round)},\ B^{e-t}\ \mathrm{(chop)}$",
                                   "The representation error is at most half the spacing (a whole spacing when chopping).")],
    "enumerate_system": [],
    "isolate_by_table": [],
    "bisection": [Equation("bisection_bound", r"$|\bar{x} - \tilde{x}_n| \leq \varepsilon_n = \frac{b - a}{2^{n+1}}$",
                           "Known before computing: each step halves the error bound.")],
    "fixed_point": [Equation("corollary", r"$|\bar{x} - x_n| \leq \frac{k}{1-k}\,|x_n - x_{n-1}|$",
                             "Corollary 3.1: the step size bounds the error when k < 1.")],
    "fixed_point_prescribed_precision": [Equation("prescribed_bound", r"$|\bar{x} - \tilde{x}| \leq \delta$",
                                                  "The bracket guarantees the prescribed precision.")],
    "newton": [Equation("quadratic", r"$e_{n+1} \approx \frac{|f''(\bar{x})|}{2\,|f'(\bar{x})|}\,e_n^2$",
                        "Quadratic convergence when f'(x-bar) is not zero."), CERTIFICATE],
    "secant": [Equation("golden", r"$e_{n+1} \approx C\,e_n\,e_{n-1},\quad p = \frac{1 + \sqrt{5}}{2}$",
                        "Superlinear: order about 1.618 with one evaluation of f per step."), CERTIFICATE],
    "newton_system": [Equation("newton_system_quadratic", r"$\max_i |\bar{x}_i - x_i^{(k+1)}| \leq C \left(\max_i |\bar{x}_i - x_i^{(k)}|\right)^2$",
                               "Quadratic near a solution where J is invertible, as for one equation.")],
    "gaussian_elimination": [Equation("gauss_cost", r"$G_n = \frac{4n^3 + 9n^2 - 7n}{6}$",
                                      "Operations of elimination and back substitution (Table 3.1)."),
                             Equation("determinant", r"$\det A = (-1)^s\,a_{11}\,a_{22} \cdots a_{nn}$",
                                      "The product of the pivots, s the number of row exchanges.")],
    "lu_decomposition": [Equation("lu_cost", r"$\mathrm{each\ new\ } b:\ 2n^2 - n\ \mathrm{operations}$",
                                  "Once A is factored, a right-hand side costs only the two triangular systems.")],
    "iterative_refinement": [],
    "inverse": [],
    "gauss_seidel": [Equation("seidel_bound", r"$\max_i |\bar{x}_i - x_i^{(k)}| \leq \frac{M}{1-M}\,\max_i |x_i^{(k)} - x_i^{(k-1)}|$",
                              "Prop. 8.3: with Sassenfeld's M < 1, the last step bounds the error.")],
    "jacobi": [Equation("jacobi_rate", r"$\rho_{\mathrm{Jacobi}}^2 = \rho_{\mathrm{Gauss\!-\!Seidel}} = \left|\frac{a_{12}a_{21}}{a_{11}a_{22}}\right|\ (n = 2)$",
                        "For order 2 Gauss-Seidel gains in one iteration what Jacobi gains in two.")],
    "vandermonde": [Equation("vandermonde_kappa", r"$\kappa_\infty(X) = \|X\|_\infty\,\|X^{-1}\|_\infty$",
                             "How much the system amplifies errors in the table: large for close nodes or high degree.")],
    "lagrange": [Equation("interpolation_error", r"$E(x) = f(x) - p(x) = (x - x_0)\cdots(x - x_n)\,\frac{f^{(n+1)}(\xi)}{(n+1)!}$",
                          "The truncation error (4.1); its bound (4.2) takes the largest |f^(n+1)| on the interval.")],
    "trapezoidal": [Equation("trapezoid_bound", r"$|E_T| \leq \frac{(b-a)^3}{12\,n^2}\,\max_{[a,b]} |f''|$",
                             "Error of order h^2 (1.12).")],
    "simpson": [Equation("simpson_bound", r"$|E_T| \leq \frac{(b-a)^5}{2880\,m^4}\,\max_{[a,b]} |f^{(4)}|,\quad n = 2m$",
                         "Error of order h^4 (1.21): one order better than its degree.")],
    "gauss_legendre": [Equation("gauss_degree", r"$\mathrm{exact\ for\ every\ } p \in P_{2n-1}$",
                                "n points and n weights: 2n conditions, so degree 2n - 1.")],
    "normal_equations": [Equation("orthogonal_residual", r"$(f - g\,|\,g_k) = 0,\quad k = 0, \ldots, m$",
                                  "At the minimum the residual is orthogonal to the whole family: g is the projection of f.")],
    "euler": [Equation("euler_order", r"$|y(t_F) - y_n| = O(h)$", "First order: halving h halves the error."), Equation("absolute_stability", r"$y' = \lambda y:\ y_{l+1} = R(h\lambda)\,y_l,\quad |R(h\lambda)| \leq 1$",
                                    "The step must not amplify the modes of the problem.")],
    "heun": [Equation("heun_order", r"$|y(t_F) - y_n| = O(h^2)$", "Second order: halving h divides the error by 4."), Equation("absolute_stability", r"$y' = \lambda y:\ y_{l+1} = R(h\lambda)\,y_l,\quad |R(h\lambda)| \leq 1$",
                                    "The step must not amplify the modes of the problem.")],
    "runge_kutta4": [Equation("rk4_order", r"$|y(t_F) - y_n| = O(h^4)$", "Fourth order: halving h divides the error by 16."),
                     Equation("absolute_stability", r"$y' = \lambda y:\ y_{l+1} = R(h\lambda)\,y_l,\quad |R(h\lambda)| \leq 1$",
                                    "The step must not amplify the modes of the problem.")],
    "sassenfeld": [Equation("sassenfeld_m", r"$M = \max_i \beta_i < 1 \;\Rightarrow\; \mathrm{Gauss\!-\!Seidel\ converges}$",
                            "Prop. 8.2: a sufficient condition, for any starting vector.")],
}

def method_equations(method: str) -> list[Equation]:
    return list(METHOD_EQUATIONS[method])

def result_equations(method: str) -> list[Equation]:
    return list(RESULT_EQUATIONS[method]) + ([ORDER] if method in ITERATIVE else [])

def equation_numbers(case: Case) -> dict[str, int]:
    keys = [e.key for e in problem_equations(case) + method_equations(case.method) + result_equations(case.method)]
    return {key: number for number, key in enumerate(keys, start=1)}
