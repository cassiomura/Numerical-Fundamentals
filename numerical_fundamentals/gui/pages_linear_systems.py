# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_linear_systems.py
# ==============================================================================
"""
The pages of the Linear systems chapter (the app's chapter 1, the book's chapter 3), after its design guide: the
Overview with one laboratory in three stages on a 2 x 2 system (understand the system, explore the methods, assess the
solution); three fundamentals read as observe, experiment, explain (LU with pivoting: factor and reuse; Cholesky: use
the structure of the matrix; conditioning: assess the sensitivity, with the Hilbert matrices as an advanced, optional
example); and the FEA application page (the global system K u = F of a bar: supports, load cases, the reuse of the
factor, what a small residual leaves open). Elimination is an experiment of the Overview, not a page. English defaults
of the texts; the Portuguese is in locales/pt_BR/content_linear_systems.json. Numbers quoted in the prose are computed
by the labs and checked by tests/test_labs_linear.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Card, Chain, ChapterDesign, Code, Expandable, Formula, Lab,
                                                      Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="Understand the system, explore the methods and assess the solution.",
    lab="linear.overview",
    lab_title="Linear systems laboratory",
    lab_question="",
    cards=(Card("lu_factorization", "factors", "Factor and reuse", "Explore LU with pivoting."),
           Card("cholesky", "symmetric", "Use the structure", "Explore Cholesky on symmetric positive definite matrices."),
           Card("conditioning", "sensitivity", "Assess the sensitivity", "Understand conditioning, residual and error.")),
    fea="the global system K u = F: supports and rigid-body modes, load cases and the reuse of the factors, and what a small "
        "residual does not say.")

LU = Page("lu_factorization", "LU with pivoting",
          "How is elimination organized so that its work can be reused, and why do rows change places?", (
    Section("observe", "observe", "Elimination, kept", (
        Prose("idea", "Elimination subtracts from each row a multiple of the pivot row. Kept under a unit diagonal, the "
                      "multipliers form L; the triangular system that remains is U; the row exchanges are recorded in a "
                      "permutation P:"),
        Formula(r"$PA = LU,\qquad Ly = Pb,\qquad Ux = y$"),
        Prose("pivot", "The pivot is the entry that divides. If it is zero, the elimination cannot go on with that row; if it "
                       "is tiny beside the entries below it, the multipliers are huge and rounding can wipe out the other "
                       "rows. Partial pivoting: in each active column, the entry of largest absolute value among the "
                       "available rows is taken as the pivot, so no multiplier exceeds 1 in size."),
    )),
    Section("experiment", "experiment", "Choose the pivot, eliminate, factor, reuse", (
        Lab("linear.pivoting"),
        Bullets("try", (
            "Zero pivot: the matrix is nonsingular, but its first diagonal entry is zero. One exchange, and the system is "
            "already triangular: x = (1, 1).",
            "Tiny pivot with pivoting off: the multiplier is 10¹⁷ and the computed solution is (0, 1) instead of (1, 1), "
            "although κ₂(A) = 2.62. The algorithm failed, not the problem. With the exchange the multiplier is 10⁻¹⁷ and "
            "the answer is right.",
            "After the last substitution, ask for another b: the factors stay, and only the two substitutions run again.")),
    )),
    Section("explain", "explain", "What is kept, what it costs, what it does not promise", (
        Prose("convention", "P is the identity with its rows reordered: PA is A with its rows in the order the pivots were "
                            "chosen. A library may return the permutation in another form (a list of row indices, or "
                            "A = PLU): the factors are the same, the bookkeeping differs."),
        Prose("cost", "For a dense n × n matrix the factorization takes about 2n³/3 operations, and each new right-hand side "
                      "about 2n², the two triangular substitutions. Another b is not free, but it is far cheaper than "
                      "factoring again."),
        Formula(r"$\mathrm{factorization:}\ \approx \frac{2}{3}\,n^3 \qquad\qquad \mathrm{each\ new}\ b:\ \approx 2\,n^2$", "counts"),
        Bullets("limits", (
            "These counts are for dense matrices and are not times: sparsity, the order of the unknowns and the machine "
            "change the picture.",
            "The factors belong to one matrix: when A changes, they are discarded.",
            "Partial pivoting makes elimination stable in practice. It does not improve the conditioning of the problem and "
            "does not remove rounding errors.",
            "A zero pivot with only zeros below it means a singular matrix: no exchange helps.")),
        Code("lu_factorization"),
    )),
), icon="factors")

CHOLESKY = Page("cholesky", "Cholesky",
                "What does a symmetric positive definite matrix allow that a general matrix does not?", (
    Section("observe", "observe", "One factor and its mirror", (
        Prose("hypotheses", "Cholesky requires a real, symmetric, positive definite matrix: A = Aᵀ and xᵀAx > 0 for every "
                            "x ≠ 0. Then a single triangular factor is enough, and no row exchange is needed:"),
        Formula(r"$A = LL^T,\qquad Ly = b,\qquad L^T x = y$"),
        Prose("build", "L is built column by column: each diagonal entry is a square root, each entry below it a division."),
        Formula(r"$l_{jj} = \sqrt{a_{jj} - \sum_{k<j} l_{jk}^2},\qquad "
                r"l_{ij} = \frac{a_{ij} - \sum_{k<j} l_{ik}\,l_{jk}}{l_{jj}}\quad (i > j)$"),
    )),
    Section("experiment", "experiment", "Where it works, where it stops", (
        Lab("linear.cholesky"),
        Bullets("try", (
            "Positive definite: the numbers under the roots are 2, 1.5, 1.333 and 1.25, all positive, and Lᵀ is L mirrored.",
            "Symmetric with a positive diagonal, yet indefinite: at column 3 the number under the root is −4. The matrix is "
            "not singular, and PA = LU solves the system.",
            "Rows that sum to zero: a zero under the last root.")),
    )),
    Section("explain", "explain", "What the roots say", (
        Prose("test", "In exact arithmetic the roots exist exactly when A is positive definite, so the factorization is also "
                      "the test. Symmetry alone is not enough."),
        Bullets("failure", (
            "When a root fails, Cholesky has not confirmed the hypotheses. That is no proof of singularity: the matrix may be "
            "indefinite and perfectly solvable by PA = LU.",
            "A zero or tiny number under a root has to be judged against the scale of a_jj and the rounding of the earlier "
            "columns: in double, a positive definite matrix that is nearly singular can fail, and rounding can let a "
            "singular one through.")),
        Prose("cost", "For a dense matrix the factorization takes about n³/3 operations, against 2n³/3 for LU, and reads only "
                      "half of A. Half the operations is not a promise of half the time in every implementation."),
        Formula(r"$\mathrm{Cholesky:}\ \approx \frac{1}{3}\,n^3 \qquad\qquad \mathrm{LU:}\ \approx \frac{2}{3}\,n^3$", "counts"),
        Code("cholesky"),
        Aside("normal", "bridge", "Cholesky in chapter 3", (
            Prose("gram", "AᵀA is positive definite when A has linearly independent columns: the normal equations of least "
                          "squares can be solved by Cholesky. Forming them can worsen the conditioning, since "
                          "κ₂(AᵀA) = κ₂(A)². QR is an important alternative."),
        )),
    )),
), icon="symmetric")

CONDITIONING = Page("conditioning", "Conditioning",
                    "How far can a small change in the data move the solution, and what does a small residual say about the "
                    "error?", (
    Section("observe", "observe", "Four different things", (
        Bullets("four", (
            "Conditioning: the sensitivity of the problem to its data. It belongs to A, not to the method.",
            "Stability: how the algorithm behaves under rounding. Elimination without exchanges on the tiny pivot was "
            "unstable on a well-conditioned problem.",
            "Residual: r = b − A x̂, how far the computed solution is from satisfying the equations.",
            "Error: x̂ − x, the distance to the exact solution, or to a reference.")),
        Formula(r"$\kappa_2(A) = \|A\|_2\,\|A^{-1}\|_2 = \frac{\sigma_{\max}(A)}{\sigma_{\min}(A)}$"),
        Prose("computed", "The app computes κ₂ from the singular values of A. No inverse is formed."),
    )),
    Section("experiment", "experiment", "The same change, in every direction", (
        Prose("setup", "The Overview's experiment again: A(ε), x = (1, 1), b = Ax. Now Δb keeps its size, 1% of ‖b‖₂, and "
                       "turns."),
        Lab("linear.sensitivity"),
        Prose("try", "Along (1, 1) the solution changes by the same 1%. Along (1, −1) it changes κ₂ times as much: with "
                     "ε = 0.01, by 199%."),
    )),
    Section("explain", "explain", "A bound, and what the residual leaves open", (
        Prose("bound", "For a fixed nonsingular A and b ≠ 0, a perturbation of b alone satisfies"),
        Formula(r"$\frac{\|\Delta x\|_2}{\|x\|_2} \leq \kappa_2(A)\,\frac{\|\Delta b\|_2}{\|b\|_2}$"),
        Prose("direction", "An ill-conditioned matrix allows a large amplification, depending on the direction of the "
                           "perturbation: the bound is reached only in the worst direction. It treats changes of b, with A "
                           "fixed."),
        Prose("residual", "The residual of a computed x̂ is the change of b for which x̂ is the exact solution, since "
                          "A x̂ = b − r. The same bound then reads"),
        Formula(r"$\frac{\|\hat{x} - x\|_2}{\|x\|_2} \leq \kappa_2(A)\,\frac{\|r\|_2}{\|b\|_2}$"),
        Prose("meaning", "A small residual guarantees a small error only when κ₂ is moderate. A stable algorithm delivers a "
                         "small residual; what that is worth depends on the problem. The labs show the scaled residual "
                         "η = ‖r‖₂ / (‖A‖₂ ‖x̂‖₂ + ‖b‖₂), and the error only where a reference solution is known."),
        Code("conditioning"),
        Expandable("hilbert", "Advanced: the Hilbert matrices", (
            Prose("matrix", "The Hilbert matrix is symmetric positive definite, and its condition number grows very fast with "
                            "n. The reference is x = (1, …, 1), with b = Hx computed in double."),
            Formula(r"$H_{ij} = \frac{1}{i + j - 1},\qquad i, j = 1, \ldots, n$"),
            Lab("linear.hilbert"),
            Prose("reading", "The residual stays at rounding level in every size, while the error grows with κ₂. The product "
                             "κ₂ u, or “about log₁₀ κ₂ digits lost”, is a heuristic for the order of magnitude, not a bound: "
                             "no fixed number of digits is promised for a given n."),
        )),
    )),
), icon="sensitivity")

FEA_PAGE = Page(FEA, "FEA application",
                "Where does a finite element analysis solve a linear system, and what decides how it can be solved?", (
    Section("system", "", "From the mesh to K u = F", (
        Prose("intro", "Discretization and boundary conditions turn a linear static analysis into a system for the nodal "
                       "displacements, often written K u = F: K assembled from the element stiffness matrices, F from the "
                       "loads."),
        Chain("steps", ("Mesh, material, loads", "Element matrices", "Assembly: K and F", "Supports applied", "Factor K",
                        "Substitutions: u", "Strains, stresses, reactions")),
    )),
    Section("bar", "", "One bar, four elements", (
        Lab("linear.bar"),
        Bullets("reading", (
            "Supports decide the matrix. With one end held, K is symmetric positive definite and Cholesky applies. Without "
            "supports a rigid-body motion costs no energy: K is singular and the factorization stops.",
            "A load case changes only F: the factor is reused, and each case costs two substitutions. Other supports, "
            "another material or another mesh change K, and the factor is discarded.",
            "A support on a weak spring keeps K positive definite but ill conditioned: the residual stays at rounding level "
            "while the error of u grows with κ₂.")),
    )),
    Section("practice", "", "What changes in real models", (
        Bullets("list", (
            "Symmetry and positive definiteness come from the formulation and the constraints, not from every stiffness "
            "matrix: contact, Lagrange multipliers and mixed formulations, among others, can give indefinite or unsymmetric "
            "matrices, which call for factorizations with pivoting.",
            "In a nonlinear analysis (chapter 2) the matrix may change at every iteration: the factors are reused only while "
            "the matrix is kept.",
            "Large models are sparse. Direct solvers reorder the unknowns to limit the fill-in of the factors, and iterative "
            "methods with preconditioning avoid the factorization: the dense counts of this chapter do not describe them.",
            "A small residual says that the discrete equations are satisfied. By itself it guarantees neither a small error "
            "in u nor the physical accuracy of the model.")),
    )),
), icon="fea")

LINEAR_SYSTEMS = ChapterDesign(3, OVERVIEW, (LU, CHOLESKY, CONDITIONING, FEA_PAGE))
