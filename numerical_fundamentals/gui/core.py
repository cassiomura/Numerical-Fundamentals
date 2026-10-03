# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                               Title: core.py
# ==============================================================================
"""
The Core card of each chapter: the few principles everything in it derives
from, each linked to the cases that show it, and the bridge to Quarteroni,
Numerical Models for Differential Problems. Plain data: no Qt here.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class CoreItem:
    title: str
    formulas: tuple[str, ...]      # full mathtext strings
    text: str                      # one or two sentences
    cases: tuple[str, ...]         # case folder names of the same chapter

@dataclass(frozen=True)
class CoreCard:
    chapter: int
    title: str
    items: tuple[CoreItem, ...]
    bridge: tuple[str, ...]        # "Next in Quarteroni"

CORE_CARDS = {
    1: CoreCard(1, "Floating point", (
        CoreItem("Normalized numbers", (r"$x = \pm 0.d_1 d_2 \ldots d_t \times B^e,\quad d_1 \neq 0,\quad m \leq e \leq M$",),
                 "Finitely many numbers: equally spaced inside each power of B, the spacing growing with the exponent.",
                 ("Toy_system", "Binary_3_6", "Binary_2_47", "Single_precision_0_1")),
        CoreItem("Every operation is rounded", (r"$fl(a \circ b) = (a \circ b)(1 + \epsilon),\quad |\epsilon| \leq u = \frac{1}{2}B^{1-t}$",),
                 "The relative error of one operation is tiny; the danger is how errors accumulate and get amplified.",
                 ("Sum_left_first", "Sum_right_first")),
        CoreItem("The laws of arithmetic fail", (r"$(a + b) + c \neq a + (b + c),\qquad a(b + c) \neq ab + ac$",),
                 "Mathematically equivalent formulas give different results: the order of the operations is part of the method.",
                 ("Subtraction_left_first", "Subtraction_right_first", "Quotient_first", "Product_first",
                  "Distributive_factored", "Distributive_expanded", "Halves_largest_first", "Halves_smallest_first")),
        CoreItem("Three sources of error", (r"$\mathrm{total} = \mathrm{data} + \mathrm{truncation} + \mathrm{rounding}$",),
                 "Exact arithmetic isolates the truncation error of a formula; t digits add the rounding error.",
                 ("Exponential_series",)),
    ), ("Quarteroni 4.5.2: the conditioning of the finite element stiffness matrix decides how much these rounding errors are amplified.",
        "Quarteroni 10.3.2: the same question for the stiffness matrix of spectral methods.")),
    2: CoreCard(2, "Roots of equations", (
        CoreItem("Bolzano: isolate, then halve", (r"$f(a)\,f(b) < 0 \;\Rightarrow\; \bar{x} \in (a,\,b),\qquad |\bar{x} - \tilde{x}_n| \leq \frac{b - a}{2^{n+1}}$",),
                 "Bisection always converges, slowly (one bit per step), and needs only signs.",
                 ("Isolation_x_ln_x", "Bisection_sqrt5", "Bisection_sqrt2", "Bisection_sqrt5_two_digits")),
        CoreItem("Fixed point and the mean value theorem", (r"$|\bar{x} - x_{n+1}| = |\varphi'(\xi_n)|\,|\bar{x} - x_n| \leq k\,|\bar{x} - x_n|$",),
                 "If phi is a contraction (k < 1) on I and the iterates stay in I, they converge linearly; the choice of phi decides everything.",
                 ("Fixed_point_cos_over_two", "Fixed_point_two_over_x_plus_one", "Fixed_point_cos_x",
                  "Fixed_point_phi1_diverges", "Fixed_point_two_minus_x_squared", "Fixed_point_phi4_four_digits")),
        CoreItem("Newton = first-order Taylor", (r"$x_{n+1} = x_n - \frac{f(x_n)}{f'(x_n)},\qquad e_{n+1} \approx \frac{|f''|}{2|f'|}\,e_n^2$",),
                 "The fixed point with phi'(x-bar) = 0: quadratic near a simple root, but only local; the convexity conditions give a safe interval.",
                 ("Newton_two_x_minus_cos_four_digits", "Newton_exp_minus_two", "Newton_middle_root", "Newton_bad_start",
                  "Circular_segment")),
        CoreItem("Secant: no derivative", (r"$f'(x_n) \approx \frac{f(x_n) - f(x_{n-1})}{x_n - x_{n-1}},\qquad p = \frac{1 + \sqrt{5}}{2}$",),
                 "One evaluation of f per step and order 1.618: often cheaper than Newton overall.", ("Secant_two_x_minus_cos",)),
        CoreItem("Stopping honestly", (r"$|x_n - x_{n-1}| \leq \delta \;\nRightarrow\; |\bar{x} - x_n| \leq \delta$",),
                 "A small step proves nothing; a bound (Corollary 3.1), a bracket or a sign change does.",
                 ("Newton_prescribed_precision",)),
    ), ("Quarteroni ch. 16 (Navier-Stokes): the nonlinear algebraic systems are solved by Newton (Newton-Krylov) or by "
        "Picard, i.e. fixed-point, iterations.",
        "Newton for systems, J(x_k)(x_{k+1} - x_k) = -f(x_k), is in this chapter's last case: each step is a linear "
        "system, solved by chapter 3.")),
    3: CoreCard(3, "Linear systems", (
        CoreItem("Elimination keeps the solution", (r"$E_i \leftarrow E_i - m_{ik}E_k,\qquad m_{ik} = \frac{a_{ik}}{a_{kk}}$",),
                 "n − 1 stages make A triangular, back substitution finishes; about 2n³/3 operations against (n + 1)! for Cramer. "
                 "A zero column below the pivot means det(A) = 0.",
                 ("Gauss_fractions", "Gauss_zero_pivot", "Gauss_singular")),
        CoreItem("Small pivots amplify rounding", (r"$|a_{pk}| = \max_{i \geq k}|a_{ik}| \;\Rightarrow\; |m_{ik}| \leq 1$",),
                 "A large multiplier lets m a_kj swamp a_ij. Partial pivoting usually fixes it, but it depends on the scale of the rows.",
                 ("Gauss_three_digits", "Gauss_partial_pivoting", "Gauss_scaled_pivoting", "Gauss_scaled_no_pivoting")),
        CoreItem("Factor once, reuse", (r"$PA = LU,\qquad A\,c = r\ \mathrm{with\ the\ same}\ L, U$",),
                 "The multipliers are L: refinement, the inverse and every new right-hand side reuse the factorization.",
                 ("LU_permutation", "Refinement_three_digits", "Refinement_two_digits", "Inverse_three_digits")),
        CoreItem("Ill-conditioning", (r"$0.98 \to 0.99:\quad (2.5,\,2.5) \to (0,\,5)$",),
                 "When a 1% change of the data moves the solution by 100%, no method can recover the lost digits.",
                 ("Ill_conditioned", "Ill_conditioned_perturbed")),
        CoreItem("Gauss-Seidel: a contraction", (r"$|\Delta x_i^{(k+1)}| \leq \beta_i \max_j |\Delta x_j^{(k)}|,\qquad M = \max_i \beta_i < 1$",),
                 "Each iteration costs about 2n² operations and ignores rounding history; it converges when the error contracts, "
                 "which Sassenfeld or the rows guarantee and Prop. 8.1 decides for order 2. Var → 0 alone proves nothing.",
                 ("Gauss_Seidel_three_digits", "Gauss_Seidel_four_digits", "Gauss_Seidel_swapped", "Sassenfeld_four_by_four",
                  "Gauss_Seidel_without_Sassenfeld", "Sassenfeld_without_rows", "Gauss_Seidel_coincident_planes",
                  "Gauss_Seidel_planes_on_a_line", "Gauss_Seidel_inconsistent")),
    ), ("Quarteroni 7.1 and 7.2: the finite element stiffness matrices are large and sparse; Gaussian elimination becomes LU or "
        "Cholesky with fill-in, and the iterative methods (Jacobi, Gauss-Seidel, then conjugate gradients) are written as "
        "x^(k+1) = B x^(k) + f, converging if and only if the spectral radius of B is below 1.",
        "The condition number κ(A) = ‖A‖ ‖A⁻¹‖, not in the book, measures the ill-conditioning of this chapter's section 6.")),
}
