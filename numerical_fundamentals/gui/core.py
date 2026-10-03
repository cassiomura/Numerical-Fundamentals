# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                               Title: core.py
# ==============================================================================
"""
The Core card of each chapter: the few principles everything in it derives
from, each linked to the cases that show it, where the chapter is at work
inside a finite element solver (in general terms), and the bridge to
Quarteroni, Numerical Models for Differential Problems. Plain data: no Qt here.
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
    cae: tuple[str, ...]           # "In a finite element solver": where the chapter is at work, in general terms
    bridge: tuple[str, ...]        # "Next in Quarteroni"

CORE_CARDS = {
    1: CoreCard(1, "Floating point", (
        CoreItem("Normalized numbers", (r"$x = \pm 0.d_1 d_2 \ldots d_t \times B^e,\quad d_1 \neq 0,\quad m \leq e \leq M$",),
                 "Finitely many numbers: equally spaced inside each power of B, the spacing growing with the exponent. "
                 "0.1 has no exact binary form.",
                 ("Toy_system", "Single_precision_0_1")),
        CoreItem("Every operation is rounded", (r"$fl(a \circ b) = (a \circ b)(1 + \epsilon),\quad |\epsilon| \leq u = \frac{1}{2}B^{1-t}$",
                                                r"$(a + b) + c \neq a + (b + c)$"),
                 "The relative error of one operation is tiny; the danger is how errors accumulate, and the order of the "
                 "operations is part of the method.",
                 ("Sum_left_first", "Sum_right_first")),
        CoreItem("Three sources of error", (r"$\mathrm{total} = \mathrm{data} + \mathrm{truncation} + \mathrm{rounding}$",),
                 "Exact arithmetic isolates the truncation error of a formula; t digits add the rounding error.",
                 ("Exponential_series",)),
    ), ("Results written in single precision (24 binary digits, u ≈ 6e-8) can agree with a double precision solution to "
        "about 1e-7 at best: a comparison between solvers cannot ask for more.",
        "Assembling [K] sums the contributions of every element at each node; a penalty that adds a huge C to a "
        "diagonal entry loses every digit of K_ii below C · u."),
        ("Quarteroni 4.5.2: the conditioning of the finite element stiffness matrix decides how much these rounding "
         "errors are amplified.",)),
    2: CoreCard(2, "Roots of equations", (
        CoreItem("Bolzano: isolate, then halve", (r"$f(a)\,f(b) < 0 \;\Rightarrow\; \bar{x} \in (a,\,b),\qquad |\bar{x} - \tilde{x}_n| \leq \frac{b - a}{2^{n+1}}$",),
                 "Bisection always converges, slowly (one bit per step), and needs only signs.", ("Bisection_sqrt5",)),
        CoreItem("Fixed point and the mean value theorem", (r"$|\bar{x} - x_{n+1}| = |\varphi'(\xi_n)|\,|\bar{x} - x_n| \leq k\,|\bar{x} - x_n|$",),
                 "If phi is a contraction (k < 1) the iterates converge linearly; the choice of phi decides everything.",
                 ("Fixed_point_two_over_x_plus_one",)),
        CoreItem("Newton = first-order Taylor", (r"$x_{n+1} = x_n - \frac{f(x_n)}{f'(x_n)},\qquad e_{n+1} \approx \frac{|f''|}{2|f'|}\,e_n^2$",),
                 "Quadratic near a simple root, but only local: from a bad start it runs away.",
                 ("Newton_exp_minus_two", "Newton_bad_start")),
        CoreItem("Newton for systems", (r"$J(x^{(k)})\,\Delta^{(k)} = -F(x^{(k)}),\qquad x^{(k+1)} = x^{(k)} + \Delta^{(k)}$",),
                 "The Jacobian takes the place of f'; each step is a linear system, solved by chapter 3.",
                 ("Newton_system_circle_hyperbola",)),
    ), ("Linear statics is one system [K]{u} = {F}. A nonlinear analysis (large displacements, plasticity, contact) "
        "repeats it inside Newton-Raphson: the tangent stiffness [K_T] is the Jacobian of the residual "
        "{R(u)} = {F} − {f_int(u)}.",
        "Keeping [K] from the first step is the fixed-point iteration (the initial stiffness method): cheaper steps, linear "
        "convergence. When Newton fails to converge, solvers cut the load increment in half, as bisection halves an "
        "interval."),
        ("Quarteroni ch. 16 (Navier-Stokes): the nonlinear algebraic systems are solved by Newton or by Picard, i.e. "
         "fixed-point, iterations.",)),
    3: CoreCard(3, "Linear systems", (
        CoreItem("Elimination and small pivots", (r"$m_{ik} = \frac{a_{ik}}{a_{kk}},\qquad |a_{pk}| = \max_{i \geq k}|a_{ik}| \;\Rightarrow\; |m_{ik}| \leq 1$",),
                 "About 2n³/3 operations against (n + 1)! for Cramer. A large multiplier lets m a_kj swamp a_ij; partial "
                 "pivoting keeps every |m| ≤ 1.",
                 ("Gauss_three_digits", "Gauss_partial_pivoting")),
        CoreItem("Factor once, reuse", (r"$PA = LU,\qquad L\,y = Pb,\qquad U\,x = y$",),
                 "The multipliers are L: every new right-hand side costs only two triangular systems (2n² − n).",
                 ("LU_permutation",)),
        CoreItem("Ill-conditioning", (r"$\kappa_\infty(A) = \|A\|_\infty\,\|A^{-1}\|_\infty$",),
                 "When a 1% change of the data moves the solution by 100%, no method can recover the lost digits: about "
                 "log10 κ of them are gone.",
                 ("Ill_conditioned",)),
        CoreItem("Iterations for positive definite matrices", (r"$A = A^T,\ x^TAx > 0 \;\Rightarrow\; \mathrm{Gauss\!-\!Seidel\ converges}$",),
                 "Each iteration costs about 2n² operations (much less for a sparse matrix); the book's criteria are "
                 "sufficient only, and a stiffness matrix converges by being positive definite.",
                 ("Gauss_Seidel_positive_definite",)),
    ), ("A direct solver is PA = LU with partial pivoting (LAPACK's getrf for a dense matrix, a sparse LU otherwise). "
        "With the supports applied, [K] is symmetric positive definite: pivoting is not needed, and Cholesky (LLᵀ, half "
        "the work) is what dedicated sparse solvers use.",
        "One factorization serves every load case: only the forward and back substitutions are repeated.",
        "A penalty support makes κ(K) grow with C: a stiffer penalty enforces the support better and loses more digits.",
        "Iterative solvers for large models are conjugate gradients, preconditioned at the simplest by Jacobi's "
        "diagonal D⁻¹."),
        ("Quarteroni 7.1 and 7.2: the stiffness matrices are large and sparse; elimination becomes LU or Cholesky with "
         "fill-in, and the iterative methods are written as x^(k+1) = B x^(k) + f, converging iff ρ(B) < 1.",)),
    4: CoreCard(4, "Least squares", (
        CoreItem("Minimize the squared residual", (r"$\min_a\,(f - g\,|\,f - g),\qquad g = \sum_k a_k\,g_k$",),
                 "For a table the inner product is a sum, for a function an integral; the family only has to be linear in "
                 "the coefficients, not in x.", ("Regression_line", "Oscilloscope_four_digits", "Continuous_line_exp")),
        CoreItem("The residual is orthogonal to the family", (r"$(f - g\,|\,g_l) = 0\ \Leftrightarrow\ \sum_k (g_l\,|\,g_k)\,a_k = (g_l\,|\,f)$",),
                 "The minimum is the orthogonal projection of f onto the span of the g_k; the normal system says it.",
                 ("Regression_line",)),
        CoreItem("Choose an orthogonal basis", (r"$(g_k\,|\,g_l) = 0\ (k \neq l)\ \Rightarrow\ a_k = \frac{(g_k\,|\,f)}{(g_k\,|\,g_k)}$",),
                 "Monomials make the normal matrix ill-conditioned (Hilbert's on [0, 1]); orthogonal polynomials make it "
                 "diagonal.", ("Legendre_sin",)),
    ), ("The Galerkin method is this chapter with another inner product: the finite element solution u_h makes the error "
        "orthogonal to every shape function, a(u − u_h, N_i) = 0, and [K]{u} = {F} is its normal system, with "
        "K_ij = a(N_j, N_i).",
        "Least squares fits are also how results are smoothed and transferred, for example values known at integration "
        "points fitted by a field known at the nodes."),
        ("Quarteroni 4.1: the Galerkin approximation as an orthogonal projection in the energy norm; 10.2.1: the Legendre "
         "series and its coefficients.",)),
    5: CoreCard(5, "Interpolation", (
        CoreItem("One polynomial through the table", (r"$p \in P_n,\ p(x_i) = y_i\ \Rightarrow\ X\,a = y,\ \det X \neq 0$",),
                 "It exists and is unique (Proposition 1.1); every method finds the same p. The monomial basis makes X "
                 "ill-conditioned.", ("Vandermonde_e_x",)),
        CoreItem("Lagrange: a basis local to the nodes", (r"$p(x) = \sum_i y_i\,L_i(x),\qquad L_i(x_j) = \delta_{ij}$",),
                 "No system to solve: the values weight the basis. These L_i are the shape functions of an element.",
                 ("Lagrange_e_x",)),
        CoreItem("The error goes like h^(n+1)", (r"$|E(x)| \leq \frac{|(x - x_0)\cdots(x - x_n)|}{(n+1)!}\,\max_I |f^{(n+1)}|$",),
                 "Small spacing, not high degree, makes interpolation accurate: a high degree on equally spaced nodes can "
                 "diverge (Runge).", ("Error_bound_four_digits", "Runge_eleven_nodes")),
        CoreItem("Hermite: values and slopes", (r"$p(x_i) = y_i,\quad p'(x_i) = y'_i$",),
                 "Each slope adds a row to the system and a degree to p: two nodes with value and slope give a cubic "
                 "that is continuously differentiable from one interval to the next.", ("Hermite_two_points",)),
    ), ("Shape functions are interpolation: inside an element u(r) = Σ Nᵢ(r) uᵢ, with Nᵢ the Lagrange polynomials of "
        "the element's nodes (Nᵢ(rⱼ) = δᵢⱼ: a nodal value is the displacement of that node).",
        "Elements that carry slopes as unknowns (beams, plates) use Hermite interpolation: their shape functions solve a "
        "Vandermonde system with derivative rows, as in this chapter.",
        "Refining the mesh is choosing small h with low degree, the piecewise interpolants of Compare; the error "
        "estimate ‖u − u_h‖ ≤ C h^(p+1) is the interpolation error (4.2) carried to the finite element solution."),
        ("Quarteroni 4.3.4: the interpolation operator Π_h and its error estimate, the core of the a priori error "
         "estimates of the finite element method (Céa's lemma: the Galerkin solution is as good as the interpolant).",)),
    6: CoreCard(6, "Numerical integration", (
        CoreItem("Interpolate, then integrate", (r"$\int_a^b f \approx \int_a^b p = \sum_i w_i\,f(x_i),\qquad w_i = \int_a^b L_i$",),
                 "Every rule is a weighted sum of values of f; the weights are integrals of the Lagrange basis of chapter 5.",
                 ("Trapezoids_log10",)),
        CoreItem("Order of the error", (r"$E_{\mathrm{trap}} \sim h^2,\qquad E_{\mathrm{Simpson}} \sim h^4$",),
                 "The same values of f, weighted better, gain two orders: Simpson is exact for cubics by symmetry.",
                 ("Simpson_log10",)),
        CoreItem("Gauss: choose the points too", (r"$P_n(z_i) = 0,\quad w_i = \frac{2}{(1 - z_i^2)\,P_n'(z_i)^2},\quad \mathrm{exact\ on}\ P_{2n-1}$",),
                 "n points and n weights are 2n conditions. The points are roots of the Legendre polynomial, computed by "
                 "Newton's method for any n.",
                 ("Gauss_three_points_quartic", "Gauss_degree_limit", "Gauss_four_points_exp")),
    ), ("Element matrices and load vectors are integrals over the reference element [−1, 1]ᵈ, evaluated as weighted sums "
        "at Gauss points: legendre_rule(n) gives the points and weights a solver tabulates, for any n.",
        "Choosing n per element is the degree rule of this chapter: an integrand of degree p + q needs 2n − 1 ≥ p + q; "
        "fewer points (reduced integration) is a deliberate choice, not an accident."),
        ("Quarteroni 8.2: the numerical computation of the integrals of the finite element method; 10.2.2 and 10.2.3: "
         "Gaussian integration and the Gauss-Legendre-Lobatto points of spectral methods.",)),
    7: CoreCard(7, "Ordinary differential equations", (
        CoreItem("Follow the slope, step by step", (r"$y_{l+1} = y_l + h\,F(t_l,\,y_l)$",),
                 "Euler cuts the Taylor series after y'; each step's error is carried into the next, and the global error "
                 "is of order h.", ("Euler_decay",)),
        CoreItem("Runge-Kutta: Taylor without derivatives", (r"$y_{l+1} = y_l + h \sum_j b_j K_j,\qquad |y(t_F) - y_n| = O(h^p)$",),
                 "Several slopes inside the step match the Taylor series to order p: 2 for Heun, 4 for the classical method.",
                 ("Heun_decay", "Runge_Kutta4_decay")),
        CoreItem("Systems and stability", (r"$y' = \lambda y:\ y_{l+1} = R(h\lambda)\,y_l,\qquad |R(h\lambda)| \leq 1$",),
                 "A higher-order equation is a first-order system. An explicit step must not amplify the modes of the "
                 "problem: Euler amplifies every oscillation, Runge-Kutta 4 does not for small enough h.",
                 ("Oscillator_runge_kutta4", "Oscillator_euler")),
    ), ("A dynamic analysis M ü + C u̇ + K u = F(t) is this chapter's initial value problem, with the state (u, u̇): its "
        "modes are oscillations with λ ≈ ±iω for each natural frequency ω of the mesh.",
        "Explicit methods are stable only below a critical step set by the highest frequency (h ω_max ≤ a constant), "
        "which shrinks with the element size; implicit methods (implicit Euler, the trapezoidal rule, Newmark) remove "
        "that limit at the price of a linear system per step."),
        ("Quarteroni 5.4 and 5.5: the θ-method (Crank-Nicolson is the trapezoidal rule), its stability and convergence; "
         "8.5: the integration in time of parabolic problems.",)),
}
