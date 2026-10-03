# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: theory.py
# ==============================================================================
"""
The theory behind each equation, shown when its "?" is clicked: one summary
sentence, a condensed derivation that starts from the core principle, the
source, and the live source of the function that computes it (the code's own
docstring and comments are reused, never copied). Plain data: no Qt here.
"""
import inspect
from dataclasses import dataclass
from pathlib import Path

from numerical_fundamentals import arithmetic, convergence, floating_point, linear_systems, roots

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

@dataclass(frozen=True)
class TheoryStep:
    heading: str
    formulas: tuple[str, ...]      # full mathtext strings, one line each

@dataclass(frozen=True)
class Theory:
    title: str
    summary: str
    steps: tuple[TheoryStep, ...]
    code: object | None             # the function that computes it
    source: str                     # book section, or "Standard result" for topics outside the book

def step(heading: str, *formulas: str) -> TheoryStep:
    return TheoryStep(heading, formulas)

THEORIES = {
    "expression": Theory("The formula", "Each operation of the formula is one rounding: the order of the operations matters.",
                         (step("Order", r"$(a + b) + c \neq a + (b + c)\ \mathrm{in\ floating\ point}$"),),
                         floating_point.evaluate_stepwise, "Humes 1.2b"),
    "normalized": Theory("Normalized floating point", "A number is kept as a signed mantissa of t digits and an exponent.",
                         (step("Normalized form", r"$x = \pm 0.d_1 d_2 \ldots d_t \times B^e,\quad d_1 \neq 0,\quad m \leq e \leq M$"),
                          step("Spacing", r"$\mathrm{inside\ } [B^{e-1},\,B^e):\ \Delta = B^{e-t}$")),
                         arithmetic.FloatingPointSystem.fl, "Humes 1.2a"),
    "system": Theory("The system F(B, t, m, M)", "Finitely many numbers: equally spaced inside each power of B.",
                     (step("Range", r"$0.1 \times B^m \leq |x| \leq (1 - B^{-t}) \times B^M$"),),
                     floating_point.enumerate_system, "Humes 1.2a, Fig. 1.2"),
    "rounding": Theory("Rounding every operation", "The machine computes a ∘ b exactly and keeps only t digits.",
                       (step("Model", r"$fl(a \circ b) = (a \circ b)(1 + \epsilon),\quad |\epsilon| \leq u$"),
                        step("Unit roundoff", r"$u = \frac{1}{2}B^{1-t}\ \mathrm{(rounding)},\quad u = B^{1-t}\ \mathrm{(chopping)}$")),
                       arithmetic.FloatingPointSystem.fl, "Humes 1.2b"),
    "digits": Theory("Digits in base B", "Multiplying the mantissa by B moves the next digit before the point.",
                     (step("Mantissa", r"$m_1 = |x| / B^e \in [B^{-1},\,1)$"),
                      step("Digits", r"$d_k = \lfloor B\,m_k \rfloor,\quad m_{k+1} = B\,m_k - d_k$")),
                     floating_point.represent_in_base, "Humes 1.2a"),
    "count": Theory("How many numbers", "B − 1 choices for d1, B for the others, M − m + 1 exponents, two signs, and zero.",
                    (step("Count", r"$N_F = 2(B-1)B^{t-1}(M-m+1) + 1$"),), floating_point.enumerate_system, "Humes 1.2a"),
    "unit_roundoff": Theory("Unit roundoff", "The largest relative error of a single rounding.",
                            (step("Bound", r"$\frac{|fl(x) - x|}{|x|} \leq \frac{\frac{1}{2}B^{e-t}}{B^{e-1}} = \frac{1}{2}B^{1-t}$"),),
                            floating_point.unit_roundoff, "Humes 1.2"),
    "representation_error": Theory("Representation error", "Rounding moves x to the nearest number of the system.",
                                   (step("Bound", r"$|x - fl(x)| \leq \frac{1}{2}B^{e-t}$"),),
                                   floating_point.represent_in_base, "Humes 1.2a"),
    "root_problem": Theory("Roots of equations", "Two stages: isolate a root in an interval, then refine it by iteration.",
                           (step("Notation", r"$\bar{x}:\ \mathrm{root},\quad \tilde{x}:\ \mathrm{approximation},\quad "
                                             r"|\bar{x} - \tilde{x}| \leq \delta$"),),
                           None, "Humes 2.1"),
    "fixed_point_form": Theory("Fixed-point form", "Any f(x) = 0 can be rewritten as x = phi(x) in many ways; the choice decides convergence.",
                               (step("Equivalence", r"$f(\bar{x}) = 0 \Leftrightarrow \bar{x} = \varphi(\bar{x})$"),), None, "Humes 2.3b"),
    "bolzano": Theory("Bolzano's theorem", "A continuous function that changes sign on [a, b] has a root in it.",
                      (step("Statement", r"$f \in C[a,\,b],\ f(a)\,f(b) < 0 \;\Rightarrow\; \exists\,\bar{x} \in (a,\,b):\ f(\bar{x}) = 0$"),),
                      roots.isolate_by_table, "Humes 2.2"),
    "midpoint": Theory("Bisection", "Keep the half of the interval where f changes sign.",
                       (step("Core: Bolzano", r"$f(a_i)\,f(\tilde{x}_i) < 0 \;\Rightarrow\; \bar{x} \in [a_i,\,\tilde{x}_i]$"),
                        step("Step", r"$\tilde{x}_i = \frac{a_i + b_i}{2}$")),
                       roots.bisection, "Humes 2.3a"),
    "half_width": Theory("Bisection error", "The root is inside the interval, so within half its width of the midpoint.",
                         (step("Bound", r"$|\bar{x} - \tilde{x}_i| \leq \varepsilon_i = \frac{b_i - a_i}{2} = \frac{b - a}{2^{i+1}}$"),),
                         roots.bisection, "Humes 2.3a"),
    "bisection_bound": Theory("Bisection, a priori", "The number of steps for a precision is known before computing.",
                              (step("Steps", r"$\frac{b - a}{2^{n+1}} \leq \delta \Leftrightarrow n + 1 \geq \log_2 \frac{b - a}{\delta}$"),),
                              roots.bisection, "Humes 2.3a"),
    "iteration": Theory("Fixed-point iteration", "Repeat x = phi(x); a contraction pulls every iterate towards the fixed point.",
                        (step("Core: mean value theorem", r"$\bar{x} - x_{n+1} = \varphi(\bar{x}) - \varphi(x_n) = \varphi'(\xi_n)(\bar{x} - x_n)$"),
                         step("Contraction", r"$|\bar{x} - x_{n+1}| \leq k\,|\bar{x} - x_n| \leq k^{n+1}|\bar{x} - x_0|$"),
                         step("Shape", r"$\varphi' > 0:\ \mathrm{monotone},\qquad \varphi' < 0:\ \mathrm{oscillating}$")),
                        roots.fixed_point, "Humes 2.3b, Theorem 3.1"),
    "contraction": Theory("Theorem 3.1", "a) phi, phi' continuous on I; b) k = max|phi'| < 1; c) x0 and every iterate in I.",
                          (step("Conclusion", r"$x_n \to \bar{x},\quad \mathrm{linear\ convergence,\ ratio} \approx |\varphi'(\bar{x})|$"),),
                          roots.contraction_constant, "Humes 2.3b, Theorem 3.1"),
    "corollary": Theory("Corollary 3.1", "The last step size, scaled by k/(1 − k), bounds the error.",
                        (step("Derivation", r"$|\bar{x} - x_{n-1}| \leq |\bar{x} - x_n| + |x_n - x_{n-1}| \leq k|\bar{x} - x_{n-1}| + |x_n - x_{n-1}|$"),
                         step("Bound", r"$|\bar{x} - x_n| \leq \frac{k}{1-k}\,|x_n - x_{n-1}|$")),
                        roots.fixed_point, "Humes 2.3b, Corollary 3.1"),
    "prescribed": Theory("Prescribed precision", "A small step proves nothing; a bracket of width 2 delta does.",
                         (step("Classify", r"$x_1,\,x_2,\,x_3:\ \mathrm{oscillating\ or\ monotone}$"),
                          step("Oscillating", r"$|x_{n+1} - x_n| \leq 2\delta \;\Rightarrow\; \tilde{x} = \frac{x_n + x_{n+1}}{2}$"),
                          step("Decreasing", r"$x_n - 2\delta < \varphi(x_n - 2\delta) \;\Rightarrow\; \tilde{x} = x_n - \delta$")),
                         roots.fixed_point_prescribed_precision, "Humes 2.4"),
    "prescribed_bound": Theory("Precision guaranteed", "The root lies in a bracket of width 2 delta centred at x-tilde.",
                               (step("Bound", r"$|\bar{x} - \tilde{x}| \leq \delta$"),), roots.fixed_point_prescribed_precision, "Humes 2.4"),
    "newton": Theory("Newton's method", "The root of the tangent: first-order Taylor, or the fixed point with phi'(x-bar) = 0.",
                     (step("Core: Taylor", r"$f(x) \approx f(x_n) + f'(x_n)(x - x_n) = 0$"),
                      step("As a fixed point", r"$\varphi(x) = x + A(x)f(x),\ \varphi'(\bar{x}) = 0 \;\Rightarrow\; A = -\frac{1}{f'(x)}$"),
                      step("Convergence from any x0 in [a, b]", r"$f(a)f(b) < 0,\ f' \neq 0,\ f''\ \mathrm{one\ sign},\ \varphi(a),\varphi(b) \in [a,b]$")),
                     roots.newton, "Humes 2.3c, (3.4)"),
    "quadratic": Theory("Quadratic convergence", "Near a simple root the error is squared at every step.",
                        (step("Taylor with remainder", r"$0 = f(\bar{x}) = f(x_n) + f'(x_n)(\bar{x} - x_n) + \frac{f''(\xi)}{2}(\bar{x} - x_n)^2$"),
                         step("Error", r"$\bar{x} - x_{n+1} = -\frac{f''(\xi)}{2f'(x_n)}(\bar{x} - x_n)^2$"),
                         step("Double root", r"$f'(\bar{x}) = 0:\ \mathrm{only\ linear}$")),
                        roots.newton, "Humes 2.3c"),
    "certificate": Theory("Certificate", "Bolzano on [x-tilde − eps, x-tilde + eps]: a sign change proves the error bound.",
                          (step("Test", r"$f(\tilde{x} - \varepsilon)\,f(\tilde{x} + \varepsilon) < 0 \;\Rightarrow\; |\bar{x} - \tilde{x}| < \varepsilon$"),),
                          roots.certificate, "Standard result"),
    "secant": Theory("Secant method", "Newton with f' replaced by the slope through the last two points.",
                     (step("Core: divided difference", r"$f'(x_n) \approx \frac{f(x_n) - f(x_{n-1})}{x_n - x_{n-1}}$"),
                      step("Step", r"$x_{n+1} = x_n - f(x_n)\,\frac{x_n - x_{n-1}}{f(x_n) - f(x_{n-1})}$")),
                     roots.secant, "Standard result"),
    "golden": Theory("Order of the secant method", "e(n+1) ≈ C e(n) e(n−1) gives the order of the golden ratio.",
                     (step("Order", r"$e_{n+1} \sim e_n^p \;\Rightarrow\; p^2 = p + 1,\quad p = \frac{1 + \sqrt{5}}{2} \approx 1.618$"),),
                     roots.secant, "Standard result"),
    "observed_order": Theory("Observed order", "Measured from three consecutive errors.",
                             (step("Definition", r"$e_{n+1} \approx C\,e_n^p \;\Rightarrow\; p \approx \frac{\ln(e_{n+1}/e_n)}{\ln(e_n/e_{n-1})}$"),),
                             convergence.observed_order, "Standard result"),
    "linear_system": Theory("Linear system", "Ax = b has a unique solution exactly when det(A) is not zero.",
                            (step("Cramer (cost)", r"$x_i = \frac{D_i}{D}:\ S_n \sim (n+1)!\ \mathrm{operations}$"),
                             step("Elimination (cost)", r"$G_n = \frac{4n^3 + 9n^2 - 7n}{6} \sim \frac{2}{3}n^3$")),
                            linear_systems.gaussian_elimination, "Humes 3.1, 3.3"),
    "inverse_problem": Theory("Inverse matrix", "A^-1 is the solution of n systems that share the matrix A.",
                              (step("Columns", r"$A\,A^{-1} = I \;\Leftrightarrow\; A\,x_j = e_j,\ j = 1, \ldots, n$"),),
                              linear_systems.inverse, "Humes 3.7"),
    "nonlinear_system": Theory("Nonlinear system", "F: R^n -> R^n; a root makes every component zero at once.",
                               (step("Problem", r"$F(x) = (f_1(x), \ldots, f_n(x))^T = 0$"),), roots.newton_system, "Humes 2.5"),
    "multiplier": Theory("Multipliers and pivots", "Row i loses m_ik times the pivot row; the pivot must not be zero.",
                         (step("Multiplier", r"$m_{ik} = \frac{a_{ik}}{a_{kk}}$"),
                          step("Zero pivot", r"$a_{kk} = 0:\ \mathrm{exchange\ with\ a\ row\ below};\ \mathrm{all\ zero} \Rightarrow \det A = 0$"),
                          step("Partial pivoting", r"$|a_{pk}| = \max_{i \geq k} |a_{ik}| \;\Rightarrow\; |m_{ik}| \leq 1$"),
                          step("Why", r"$|m_{ik}|\ \mathrm{large} \Rightarrow m_{ik}\,a_{kj}\ \mathrm{swamps}\ a_{ij}\ \mathrm{(Example\ 4.1)}$")),
                         linear_systems.triangularize, "Humes 3.2b, 3.4"),
    "elimination": Theory("Elimination", "Adding a multiple of one equation to another does not change the solution.",
                          (step("Property 2.1", r"$E_i \leftarrow E_i - m\,E_k$"),
                           step("Stage k", r"$a_{ij} \leftarrow a_{ij} - m_{ik}\,a_{kj},\ b_i \leftarrow b_i - m_{ik}\,b_k,\ i, j > k$"),
                           step("Multipliers kept", r"$m_{ik}\ \mathrm{stored\ where}\ a_{ik}\ \mathrm{became}\ 0\ \mathrm{(2.11)}$")),
                          linear_systems.triangularize, "Humes 3.2b"),
    "back_substitution": Theory("Back substitution", "A triangular system is solved from the last equation up.",
                                (step("Last", r"$x_n = \frac{b_n}{a_{nn}}$"),
                                 step("Others", r"$x_i = \frac{b_i - \sum_{j>i} a_{ij}\,x_j}{a_{ii}},\ i = n-1, \ldots, 1$")),
                                linear_systems.back_substitution, "Humes 3.2a, (2.2)"),
    "lu": Theory("PA = LU", "Elimination is a factorization: the multipliers form a unit lower triangular L.",
                 (step("Factors", r"$PA = LU,\quad l_{ik} = m_{ik}\ (i > k),\ l_{ii} = 1$"),
                  step("Two triangular systems", r"$L\,y = Pb,\qquad U\,x = y$")),
                 linear_systems.lu_decomposition, "Humes ch. 3, exercises"),
    "residual": Theory("Residual in double precision", "With the working digits the residual is often exactly zero: no information.",
                       (step("Correction", r"$A\,\bar{x} = b,\ \bar{x} = \tilde{x} + c \;\Rightarrow\; A\,c = b - A\,\tilde{x} = r$"),
                        step("Digits", r"$r_i = b_i - \sum_j a_{ij}\tilde{x}_j:\ \mathrm{cancellation} \Rightarrow 2t\ \mathrm{digits}$")),
                       linear_systems.residual, "Humes 3.5"),
    "correction": Theory("Refinement", "The correction solves the same matrix: the stored multipliers make it cheap.",
                         (step("Iteration", r"$x^{(k+1)} = x^{(k)} + c^{(k)},\quad A\,c^{(k)} = r^{(k)}$"),
                          step("Cost", r"$\mathrm{each\ step:}\ 2n^2\ \mathrm{for\ } r\ (2t\ \mathrm{digits}),\ 2n^2 - n\ \mathrm{for\ } c$")),
                         linear_systems.iterative_refinement, "Humes 3.5"),
    "variation": Theory("Relative variation", "Stop when the last iterate barely changes; it does not prove convergence.",
                        (step("Definition", r"$v_i = \frac{|x_i^{(k)} - x_i^{(k-1)}|}{|x_i^{(k)}|}\ (0\ \mathrm{if\ both\ } 0;\ 1\ \mathrm{if\ only\ } x_i^{(k)} = 0)$"),
                         step("Warning", r"$\mathrm{Var}^{(k)} = \frac{1}{k-2} \to 0\ \mathrm{for\ an\ inconsistent\ system\ (Ex.\ 8.6)}$")),
                        linear_systems.relative_variation, "Humes 3.5, 3.8"),
    "inverse_columns": Theory("Inverse by elimination", "One triangularization of [A | I], then n back substitutions.",
                              (step("Columns", r"$A\,x_j = e_j \;\Rightarrow\; A^{-1} = [x_1 \cdots x_n]$"),),
                              linear_systems.inverse, "Humes 3.7"),
    "seidel": Theory("Gauss-Seidel", "Solve equation i for x_i, using the newest values of the others.",
                     (step("Splitting", r"$x_i = \frac{1}{a_{ii}}\left[b_i - \sum_{j \neq i} a_{ij}x_j\right]\ (8.1)$"),
                      step("Newest values", r"$j < i:\ x_j^{(k+1)},\qquad j > i:\ x_j^{(k)}\ (8.2)$"),
                      step("Order 2 (Prop. 8.1)", r"$\Delta x_1^{(k+1)} = \frac{a_{12}a_{21}}{a_{11}a_{22}}\,\Delta x_1^{(k)}\ \Rightarrow\ \mathrm{converges\ iff\ } \left|\frac{a_{12}a_{21}}{a_{11}a_{22}}\right| < 1$")),
                     linear_systems.gauss_seidel, "Humes 3.8"),
    "sassenfeld": Theory("Sassenfeld's criterion", "beta_i bounds the error of x_i by the largest previous error (Lemma 8.1).",
                         (step("Lemma 8.1", r"$|\Delta x_i^{(k+1)}| \leq \beta_i\,\max_j |\Delta x_j^{(k)}|$"),
                          step("Prop. 8.2", r"$M = \max_i \beta_i < 1 \;\Rightarrow\; \max_i |\Delta x_i^{(k)}| \leq M^k \max_j |\Delta x_j^{(0)}| \to 0$"),
                          step("Rows (Prop. 8.4)", r"$\sum_{j \neq i}|a_{ij}| < |a_{ii}| \;\Rightarrow\; \beta_i < 1$")),
                         linear_systems.sassenfeld_betas, "Humes 3.8b"),
    "newton_system": Theory("Newton's method for systems", "First-order Taylor in R^n: the Jacobian takes the place of f'.",
                            (step("Core: Taylor", r"$F(x^{(k+1)}) \approx F(x^{(k)}) + J(x^{(k)})(x^{(k+1)} - x^{(k)}) = 0$"),
                             step("In practice", r"$J(x^{(k)})\,\Delta = -F(x^{(k)})\ \mathrm{by\ elimination,\ never\ } J^{-1}$")),
                            roots.newton_system, "Humes 2.5, (5.4)"),
    "gauss_cost": Theory("Cost of elimination", "Counted operation by operation (section 3).",
                         (step("Triangularize", r"$A_n = M_n = \frac{n^3 - n}{3},\quad D_n = \frac{n(n-1)}{2}$"),
                          step("Back substitution", r"$A'_n = M'_n = \frac{n(n-1)}{2},\quad D'_n = n$"),
                          step("Total", r"$G_n = \frac{4n^3 + 9n^2 - 7n}{6}$")),
                         linear_systems.gaussian_elimination, "Humes 3.3, Table 3.1"),
    "determinant": Theory("Determinant", "Elimination does not change det(A); exchanges change its sign.",
                          (step("Product of the pivots", r"$\det A = (-1)^s \prod_k a_{kk}^{(k)}$"),),
                          linear_systems.determinant, "Humes 3.9"),
    "lu_cost": Theory("Cost of a new right-hand side", "Factor once, then each b costs two triangular systems.",
                      (step("Forward and back", r"$n(n-1) + n^2 = 2n^2 - n$"),), linear_systems.lu_decomposition, "Standard result"),
    "seidel_bound": Theory("Error bound of Gauss-Seidel", "From Lemma 8.1: the error contracts by M at each iteration.",
                           (step("A posteriori (Prop. 8.3)", r"$e_k \leq M\,(e_k + d_k) \;\Rightarrow\; e_k \leq \frac{M}{1-M}\,d_k$"),
                            step("A priori", r"$e_k \leq \frac{M^k}{1-M}\,\max_i |x_i^{(1)} - x_i^{(0)}|$")),
                           linear_systems.gauss_seidel, "Humes 3.8b, Prop. 8.3"),
    "sassenfeld_m": Theory("Convergence by Sassenfeld", "A sufficient condition: systems may converge without it (Example 8.4).",
                           (step("Inclusions (Fig. 8.3)", r"$\mathrm{rows} \subset \mathrm{Sassenfeld} \subset \mathrm{G\!-\!S\ converges} \subset \det A \neq 0$"),),
                           linear_systems.sassenfeld, "Humes 3.8b"),
    "newton_system_quadratic": Theory("Quadratic convergence in R^n", "Near x-bar with J(x-bar) invertible, as in one dimension.",
                                      (step("Error", r"$\|x^{(k+1)} - \bar{x}\| \leq C\,\|x^{(k)} - \bar{x}\|^2$"),),
                                      roots.newton_system, "Standard result"),
}

def code_source(code) -> str:
    return inspect.getsource(code)

def code_location(code) -> tuple[str, str]:
    path = Path(inspect.getsourcefile(code)).resolve()
    try:
        relative = path.relative_to(REPOSITORY_ROOT).as_posix()
    except ValueError:
        relative = path.name
    return code.__qualname__, relative
