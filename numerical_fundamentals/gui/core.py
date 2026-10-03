# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                               Title: core.py
# ==============================================================================
"""
The Overview card of each chapter: one block per topic, in the order of
chapter.toml (a headline, why the topic exists, its idea told as its picture
shows it, a formula that completes the picture's own), where the chapter is at work inside a finite element solver
(in general terms), and the bridge to Quarteroni, Numerical Models for
Differential Problems. Plain data: no Qt here.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class CoreItem:
    topic: str                     # topic name of the same chapter (chapter.toml): its picture stands beside the text
    title: str                     # the idea as a headline
    goal: str                      # why the topic exists: the problem it solves, in one sentence
    formulas: tuple[str, ...]      # full mathtext strings, completing the picture's own formula
    text: str                      # the idea in plain words, told as the picture shows it
    leads_to: str = ""             # what this topic leads to: the next step of the story (CLAUDE.md, "The north")

@dataclass(frozen=True)
class CoreCard:
    chapter: int
    title: str
    items: tuple[CoreItem, ...]
    cae: tuple[str, ...]           # "In a finite element solver": where the chapter is at work, in general terms
    bridge: tuple[str, ...]        # "Next in Quarteroni"
    notes: tuple[tuple[str, tuple[str, ...]], ...] = ()   # extra asides before "In a finite element solver": (title, paragraphs)

CORE_CARDS = {
    2: CoreCard(2, "Roots of equations", (
        CoreItem("fixed_point", "Converging is contracting",
                 "Solve f(x) = 0 when no formula gives the root, by improving a guess step by step.",
                 (r"$|\bar{x} - x_{n+1}| \leq k\,|\bar{x} - x_n|$",),
                 "Rewrite the equation as x = φ(x) and feed each answer back in: x_{n+1} = φ(x_n). In the picture the "
                 "iterates bounce between the curve and the line y = x; if φ is a contraction (|φ'| ≤ k < 1), every "
                 "step shrinks the error by the factor k and the staircase closes in on the root.",
                 leads_to="The contraction constant and the order of convergence are the language that measures Newton's method."),
        CoreItem("newton", "Follow the tangent to zero",
                 "Find a root fast: near it, the number of correct digits doubles at every step.",
                 (r"$e_{n+1} \approx \frac{|f''|}{2|f'|}\,e_n^2$",),
                 "Replace the curve by its tangent at x_n and take the point where the tangent crosses zero as x_{n+1}. "
                 "Near a simple root the error is squared at every step; from a bad start the tangent can throw the "
                 "iterate far away. The secant does the same with the line through the last two points, without f'.",
                 leads_to="Newton's method finds the roots of the Legendre polynomials (chapter 5): the Gauss points."),
        CoreItem("newton_system", "Linearize every equation",
                 "Solve several nonlinear equations at once, as a nonlinear structural analysis does at every load step.",
                 (r"$x^{(k+1)} = x^{(k)} + \Delta^{(k)}$",),
                 "Replace each equation by its tangent at x^(k): the curves become straight lines, and where the lines "
                 "cross is the next iterate x^(k+1). Each step is one linear system with the Jacobian J, the f' of "
                 "several variables, solved by chapter 1.",
                 leads_to="Each step is a linear system of chapter 1: the loop a nonlinear analysis repeats."),
    ), ("Linear statics is one system [K]{u} = {F}. A nonlinear analysis (large displacements, plasticity, contact) "
        "repeats it inside Newton-Raphson: the tangent stiffness [K_T] is the Jacobian of the residual "
        "{R(u)} = {F} − {f_int(u)}.",
        "Keeping [K] from the first step is the fixed-point iteration (the initial stiffness method): cheaper steps, linear "
        "convergence. When Newton fails to converge from the last equilibrium, solvers cut the load increment: a "
        "better starting point."),
        ("Quarteroni ch. 16 (Navier-Stokes): the nonlinear algebraic systems are solved by Newton or by Picard, i.e. "
         "fixed-point, iterations.",)),
    3: CoreCard(3, "Linear systems", (
        CoreItem("lu_factorization", "Factor once, solve many",
                 "Solve K u = F directly, and every further load for almost nothing: what numpy.linalg.solve does.",
                 (r"$PA = LU:\ \approx \frac{2n^3}{3}\ \mathrm{once};\qquad Ly = Pb,\ Ux = y:\ \approx 2n^2\ \mathrm{per}\ b$",),
                 "Elimination makes A triangular: that triangle is U, and the multipliers it used, kept under a unit "
                 "diagonal, are L. Partial pivoting takes the largest entry of each column as pivot; the rows it exchanges "
                 "are recorded in P, the identity with its rows reordered, so PA = LU after every stage. The expensive "
                 "part is done once; each new right-hand side costs only two triangular solves.",
                 leads_to="Factor once, solve many: every step of Newton's method for systems (chapter 2) is one more linear system."),
        CoreItem("cholesky", "Half the work, no pivoting",
                 "Solve the symmetric positive definite systems of structures at half the cost of LU.",
                 (r"$K = LL^T,\qquad \frac{n(n+1)(2n+1)}{6} \approx \frac{n^3}{3}\ \mathrm{operations}$",),
                 "When K is symmetric positive definite one triangle is enough: K = LLᵀ, column by column, each diagonal "
                 "entry the square root of what the earlier columns leave of k_jj. Positive definiteness keeps those "
                 "numbers positive, so no pivoting is needed; a zero one means a structure that is not held, a "
                 "negative one a matrix that is not what it should be.",
                 leads_to="The normal matrices of least squares (chapter 3) are symmetric positive definite: Cholesky solves them."),
        CoreItem("conditioning", "The matrix, not the method, loses the digits",
                 "Know how many digits of u a direct solver can deliver for a given K.",
                 (r"$\frac{\|\delta x\|}{\|x\|} \leq \kappa(A)\,\frac{\|\delta b\|}{\|b\|},\qquad "
                  r"\mathrm{digits\ lost} \approx \log_{10}\kappa(A)$",),
                 "Storing the data with 16 digits is already a relative change of about 10⁻¹⁶; κ = ‖A‖ ‖A⁻¹‖ says how much "
                 "the solution can amplify it. The Hilbert matrices are symmetric positive definite like K, yet κ grows so "
                 "fast that by n = 12 no digit is left, whether by LU, by Cholesky or by numpy.linalg.solve.",
                 leads_to="The Hilbert matrix returns as the normal matrix of the monomials (chapter 3): the reason to look for orthogonal bases."),
    ), ("A linear static analysis is one system K u = F, and with the supports applied K is symmetric positive definite. "
        "numpy.linalg.solve factors a dense K by PA = LU (LAPACK's getrf and getrs) and scipy.sparse.linalg.spsolve does a "
        "sparse LU; dedicated solvers use Cholesky (LLᵀ or LDLᵀ) and reorder the unknowns to limit the fill-in.",
        "One factorization serves every load case, and the modified Newton iterations of chapter 2 reuse it while the "
        "stiffness is kept.",
        "A penalty support adds a stiffness C to a diagonal entry: κ(K) grows with C, so a stiffer penalty enforces the "
        "support better and loses more digits. Refining the mesh also makes κ(K) grow, like h⁻².",
        "A missing support or a mechanism makes K singular: the factorization meets a zero, or after rounding a negative, "
        "pivot."),
        ("Quarteroni 7.1 and 7.2: LU and Cholesky for large sparse stiffness matrices, with fill-in and reordering, and the "
         "iterative methods x^(k+1) = B x^(k) + f, converging iff ρ(B) < 1, up to preconditioned conjugate gradients.",),
        notes=(("Direct and iterative solvers", (
            "A direct solver transforms the system: a fixed, countable sequence of operations (about 2n³/3 for PA = LU, "
            "n³/3 for Cholesky, on a dense matrix) ends with the solution, exact but for rounding, and its factors serve "
            "every further right-hand side. Its price is memory: factoring a sparse K fills in many of its zeros. Direct: "
            "Gaussian elimination, PA = LU, Cholesky (LLᵀ, LDLᵀ); in Ansys, the Sparse Direct solver, its default.",
            "An iterative solver improves a guess, x^(k+1) from x^(k), and uses K only through products K·p, so memory "
            "stays at the nonzero entries of K. It stops when the residual F − K x^(k) is below a tolerance, so the answer "
            "is as good as that tolerance, and the number of iterations grows with κ(K) (like √κ for conjugate "
            "gradients), which is why it needs a preconditioner. Iterative: Jacobi, Gauss-Seidel (Humes 3.8), SOR, "
            "conjugate gradients and preconditioned CG; in Ansys, PCG (also JCG and ICCG).",
            "The core of the difference: a direct solver factors K and then substitutes, its cost set by n and the "
            "fill-in, robust and reusable for many loads; an iterative solver never factors K, it multiplies by it, its "
            "cost set by κ and the tolerance, light in memory, one run per load. Ansys uses the sparse direct solver for "
            "most models and PCG for large, bulky 3D solid models; ill-conditioned models (thin shells, beams, contact, "
            "penalties) favour the direct solver.",
            "This app builds only the direct methods and compares each with numpy.linalg.solve. Gauss-Seidel and conjugate "
            "gradients are left for the Quarteroni app."),),)),
    4: CoreCard(4, "Least squares", (
        CoreItem("discrete", "Minimize the squared residuals",
                 "Fit a simple law to measured data that no curve of the family passes through exactly.",
                 (r"$\sum_k (g_l,\,g_k)\,a_k = (g_l,\,y)$",),
                 "Choose the coefficients that make the sum of the squared vertical distances rᵢ between the points and "
                 "the curve as small as possible, the gold segments of the picture. The family only has to be linear in "
                 "its coefficients (a x + b cos x is allowed); the minimum solves a small linear system, the normal "
                 "equations.",
                 leads_to="With as many functions as points the residual vanishes: the fit becomes interpolation (chapter 4)."),
        CoreItem("continuous", "Minimize the squared gap",
                 "Replace a complicated function by a simple one that stays close on a whole interval, not only at points.",
                 (r"$(f - g,\,g_l) = 0,\qquad (f,\,g) = \int_a^b f(x)\,g(x)\,dx$",),
                 "The same idea as for a table, with the sum replaced by an integral: make the squared gap between f and "
                 "g as small as possible over the interval. At the minimum the error f − g is orthogonal to every "
                 "function of the family: g is the projection of f.",
                 leads_to="The integral inner product on [−1, 1] defines the Legendre polynomials (chapter 5)."),
        CoreItem("orthogonal_basis", "Project on each direction",
                 "Get each coefficient on its own, without solving an ill-conditioned system.",
                 (r"$(g_k,\,g_l) = 0\ \ (k \neq l)$",),
                 "When the basis functions are orthogonal, like perpendicular axes, the coefficient on each one is just "
                 "the projection of f on it, as the picture shows. Monomials are nearly parallel on [0, 1] and give the "
                 "ill-conditioned Hilbert matrix; Legendre polynomials make the system diagonal.",
                 leads_to="Orthogonality is what will make Gauss's rule exact to degree 2n − 1 (chapter 5)."),
    ), ("The Galerkin method is this chapter with another inner product: the finite element solution u_h makes the error "
        "orthogonal to every shape function, a(u − u_h, N_i) = 0, and [K]{u} = {F} is its normal system, with "
        "K_ij = a(N_j, N_i).",
        "Least squares fits are also how results are smoothed and transferred, for example values known at integration "
        "points fitted by a field known at the nodes."),
        ("Quarteroni 4.1: the Galerkin approximation as an orthogonal projection in the energy norm; 10.2.1: the Legendre "
         "series and its coefficients.",)),
    5: CoreCard(5, "Interpolation", (
        CoreItem("polynomial", "One polynomial through the points",
                 "Rebuild a function between the points where it is known: the idea behind every shape function.",
                 (r"$p \in P_n,\ p(x_i) = y_i\ \Rightarrow\ p\ \mathrm{exists\ and\ is\ unique}$",),
                 "Through n + 1 points passes exactly one polynomial of degree n. Lagrange writes it as the sum of the "
                 "values, each weighting a basis polynomial Lᵢ that is 1 at its own node and 0 at the others; these Lᵢ "
                 "are the shape functions of a finite element.",
                 leads_to="Integrating the basis Lᵢ gives the weights of a quadrature rule (chapter 5)."),
        CoreItem("interpolation_error", "Small spacing, not high degree",
                 "Know when an interpolant can be trusted, and why a mesh is refined rather than its degree raised.",
                 (r"$|E(x)| = O(h^{n+1})$",),
                 "The error is the next Taylor term times the product of the distances to the nodes, so it shrinks like "
                 "h^(n+1) as the spacing h shrinks. Raising the degree on equally spaced nodes does the opposite near "
                 "the ends: the polynomial oscillates wildly (Runge's example, in the picture).",
                 leads_to="Which nodes make ω(x) orthogonal to every polynomial of lower degree? The roots of Legendre (chapter 5)."),
        CoreItem("hermite", "Match the values and the slopes",
                 "Interpolate when slopes matter as much as values, like the rotations of a beam.",
                 (r"$2\ \mathrm{nodes} \times (y,\ y') = 4\ \mathrm{conditions} \;\Rightarrow\; p \in P_3$",),
                 "Ask the polynomial to match the slope at each node as well as the value: two nodes give four "
                 "conditions, so a cubic. Neighbouring pieces then join without a kink, which is what a beam element "
                 "needs between its displacements and rotations.",
                 leads_to="Values and slopes at n nodes reach degree 2n − 1, the degree of Gauss's rule."),
    ), ("Shape functions are interpolation: inside an element u(r) = Σ Nᵢ(r) uᵢ, with Nᵢ the Lagrange polynomials of "
        "the element's nodes (Nᵢ(rⱼ) = δᵢⱼ: a nodal value is the displacement of that node).",
        "Elements that carry slopes as unknowns (beams, plates) use Hermite interpolation: their shape functions solve a "
        "Vandermonde system with derivative rows, as in this chapter.",
        "Refining the mesh is choosing small h with low degree, the piecewise interpolants of Compare; the error "
        "estimate ‖u − u_h‖ ≤ C h^(p+1) is the interpolation error (4.2) carried to the finite element solution."),
        ("Quarteroni 4.3.4: the interpolation operator Π_h and its error estimate, the core of the a priori error "
         "estimates of the finite element method (Céa's lemma: the Galerkin solution is as good as the interpolant).",)),
    6: CoreCard(6, "Numerical integration", (
        CoreItem("newton_cotes", "Integrate the interpolant",
                 "Compute an integral when f has no antiderivative, or is known only at points.",
                 (r"$E_T \sim h^2,\qquad E_S \sim h^4$",),
                 "Join the values of f at equally spaced points by straight lines (the trapezoids) or by a parabola "
                 "through each three (Simpson), and integrate those polynomials, as the picture shows: every such rule "
                 "is a weighted sum Σ wᵢ f(xᵢ), with wᵢ the integral of the Lagrange basis. Halving h divides the error "
                 "by about 4 for the lines and 16 for the parabolas. The points were fixed in advance; the next topics "
                 "ask where they should be.",
                 leads_to="Equally spaced points reach degree n or n + 1. What if the points are chosen too?"),
        CoreItem("legendre", "Orthogonal polynomials, roots by Newton",
                 "Find the best places to sample f before integrating it.",
                 (r"$k\,P_k = (2k-1)\,z\,P_{k-1} - (k-1)\,P_{k-2}$",),
                 "Orthogonalize 1, z, z², … on [−1, 1] with the inner product of least squares and you get the Legendre "
                 "polynomials: Pₙ is orthogonal to every polynomial of lower degree. Pₙ has n real roots inside (−1, 1), "
                 "and Newton's method of chapter 2, started from a close guess, finds each one in a few steps, as the "
                 "picture shows.",
                 leads_to="Their roots are the points of the Gauss-Legendre rule."),
        CoreItem("gauss_legendre", "Choose where to sample",
                 "Integrate with the fewest evaluations of f: what a finite element solver does inside every element.",
                 (r"$n\ \mathrm{points} \;\Rightarrow\; \mathrm{exact\ on}\ P_{2n-1}$",),
                 "Instead of equally spaced points, sample f at the roots of Pₙ found in the previous topic. Divide a "
                 "polynomial of degree 2n − 1 by Pₙ: the quotient integrates to zero against Pₙ by orthogonality, the "
                 "remainder is integrated exactly by interpolation, so n points integrate every polynomial of degree "
                 "2n − 1 exactly. These are the Gauss points of an element.",
                 leads_to="These weighted sums evaluate every integral of a finite element; the matrices they fill are solved by chapter 1."),
    ), ("Element matrices and load vectors are integrals over the reference element [−1, 1]ᵈ, evaluated as weighted sums "
        "at Gauss points: legendre_rule(n) gives the points and weights a solver tabulates, for any n.",
        "Choosing n per element is the degree rule of this chapter: an integrand of degree p + q needs 2n − 1 ≥ p + q; "
        "fewer points (reduced integration) is a deliberate choice, not an accident."),
        ("Quarteroni 8.2: the numerical computation of the integrals of the finite element method; 10.2.2 and 10.2.3: "
         "Gaussian integration and the Gauss-Legendre-Lobatto points of spectral methods.",)),
    7: CoreCard(7, "Ordinary differential equations", (
        CoreItem("euler", "Follow the slope, step by step",
                 "Follow a system in time when its differential equation cannot be solved by hand.",
                 (r"$|y(t_F) - y_n| = O(h)$",),
                 "From the current point, move a step h along the slope the equation gives there. Each step misses the "
                 "curve a little and the next one starts from the wrong place, so the error grows with time and goes "
                 "like h; a step too large for the problem amplifies its oscillations.",
                 leads_to="Its first-order error asks for better steps: several slopes in one step."),
        CoreItem("runge_kutta", "Average several slopes in one step",
                 "Reach high accuracy in time without computing derivatives of the equation.",
                 (r"$|y(t_F) - y_n| = O(h^4)$",),
                 "Sample the slope at a few points inside the step, four for the classical method, and advance with "
                 "their weighted average. The combination matches the Taylor series up to h⁴: halving h divides the "
                 "error by 16."),
    ), ("A dynamic analysis M ü + C u̇ + K u = F(t) is this chapter's initial value problem, with the state (u, u̇): its "
        "modes are oscillations with λ ≈ ±iω for each natural frequency ω of the mesh.",
        "Explicit methods are stable only below a critical step set by the highest frequency (h ω_max ≤ a constant), "
        "which shrinks with the element size; implicit methods (implicit Euler, the trapezoidal rule, Newmark) remove "
        "that limit at the price of a linear system per step."),
        ("Quarteroni 5.4 and 5.5: the θ-method (Crank-Nicolson is the trapezoidal rule), its stability and convergence; "
         "8.5: the integration in time of parabolic problems.",)),
}
