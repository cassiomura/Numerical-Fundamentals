# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_least_squares.py
# ==============================================================================
"""
The pages of the Least squares chapter (the app's chapter 3, the book's chapter 4), after its design guide and the
master directive's section 14: the Overview with one laboratory in three free modes that share one line (fit five
points, approximate x^2 on the interval, explore the basis); three fundamentals, each opening from what that laboratory
showed and read as observe, experiment, explain (fitting points; approximating functions as a projection; orthogonal
bases, with conditioning as an expandable detail); and the FEA application page (element stresses of a bar fitted by a
nodal field). Notation: S the sum of the squared residuals at the points, ||f - g||^2 the integrated squared error (E is
kept for Young's modulus in the whole app). English defaults of the texts; the Portuguese is in
locales/pt_BR/content_least_squares.json. Numbers quoted in the prose are computed by the labs and checked by
tests/test_labs_least_squares.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Chain, ChapterDesign, Code, Expandable,
                                                      Formula, Lab, Overview, Page, Prose, Section)

OVERVIEW = Overview(
    title="Least squares and orthogonal bases",
    lead="f(x) = x² on [0, 1] against a line g(x) = a + bx: find the line of least error, and see how the basis organizes "
         "the computation.",
    lab="least_squares.overview",
    lab_title="Approximation laboratory",
    journey="Comes from chapter 1: the normal system is solved by Cholesky. Leads to chapter 4, where the curve has to pass "
            "through the data, and to chapter 5, whose points are the roots of orthogonal polynomials.",
    fea="a stress field fitted to sampled values: data, space, weights and residuals of a least squares fit in a finite "
        "element analysis.")

DISCRETE = Page("discrete", "Fitting points", "Within a family of curves, which one best represents the data?", (
    Section("observe", "observe", "Residuals, and a criterion to weigh them", (
        Prose("lab", "In the laboratory, five points of x² stood against a line, and moving the line shrank some residuals "
                     "while others grew: with a = 0 and b = 1 their squares added up to S = 0.1669. 'Show best fit' put "
                     "the line at x − 0.17, where S = 0.0224 and any move raises it. What makes that line the best, and "
                     "how is it found without trying?"),
        Prose("criterion", "To choose one line we need one number that measures all the residuals rᵢ = yᵢ − g(xᵢ). Their "
                           "plain sum fails: positive and negative residuals cancel, and a poor line can score zero. "
                           "Squaring removes the sign, makes large residuals count more and leads to linear equations. It "
                           "is a choice, not the only one: the sum of |rᵢ| or the largest |rᵢ| define other best lines."),
        Formula(r"$g(x) = \sum_j c_j\,\varphi_j(x),\qquad S(c) = \sum_i r_i^2,\qquad r_i = y_i - g(x_i)$"),
    )),
    Section("experiment", "experiment", "Drag the data, change the family", (
        Lab("least_squares.fitting"),
        Prose("try", "The laboratory's five points again, now free: drag one and watch the fit answer to all five. Then "
                     "change the family: linear refers to the coefficients cⱼ, the basis functions φⱼ need not be lines."),
    )),
    Section("explain", "explain", "From the criterion to a linear system", (
        Prose("matrix", "Put the values of the basis functions at the points in a matrix B, one row per point and one "
                        "column per function. The fit is the vector Bc closest to the data y:"),
        Formula(r"$B_{ij} = \varphi_j(x_i),\qquad r = y - Bc,\qquad \min_c\ \|y - Bc\|_2^2$"),
        Prose("normal", "At the minimum the derivative of S with respect to each cⱼ vanishes: the residual is orthogonal to "
                        "every column of B."),
        Formula(r"$B^T (y - Bc) = 0 \quad\Longleftrightarrow\quad B^T B\,c = B^T y$"),
        Prose("system", "The conditions of best fit produce a linear system for the coefficients, the normal system: "
                        "symmetric, and positive definite when the columns of B are independent, so Cholesky (chapter 1) "
                        "solves it. For the five points and the line its rows are 5a + 2.5b = 1.65 and "
                        "2.5a + 1.65b = 1.225: g(x) = x − 0.17, with S = 0.0224."),
        Bullets("conditions", (
            "Full column rank of B gives unique coefficients. For a line, the xᵢ must not all be equal.",
            "A redundant basis, with a function that the others already reproduce at the points, leaves the coefficients "
            "undetermined.",
            "A nonzero residual can be the correct result: it is what the family cannot represent, or the scatter of the "
            "data.",
            "A small residual is a statement about the points used. It does not guarantee the quality of g between them or "
            "beyond them.")),
        Aside("local", "bridge", "Link with chapter 2", (
            Prose("tangent", "Newton's tangent and this line both replace a function by a simpler one, with different "
                             "criteria: the tangent is the best line near one point; least squares balances an error "
                             "accumulated over all the data."),
        )),
        Code("discrete"),
    )),
), icon="residuals")

CONTINUOUS = Page("continuous", "Approximating functions", "How does the idea carry over to a function on a whole interval?", (
    Section("observe", "observe", "From a weighted sum to an integral", (
        Prose("lab", "In the laboratory, the second mode measured the error along the whole interval: a shaded band between "
                     "x² and the line, and one number, the integral of its square. 'Show best approximation' moved the "
                     "line to x − 1/6, close to the x − 0.17 of the five points and not equal to it, and left 1/180. Why "
                     "did the best line change with the measure?"),
        Prose("sampling", "Sample f(x) = x² at N midpoints xᵢ = (i − 1/2)/N and give each sample the weight 1/N. For a "
                          "fixed line g, the weighted sum approaches an integral as N grows:"),
        Formula(r"$Q_N(g) = \frac{1}{N}\sum_{i=1}^{N} \left[f(x_i) - g(x_i)\right]^2 \ \longrightarrow\ "
                r"\|f - g\|^2 = \int_0^1 \left[f(x) - g(x)\right]^2 dx$"),
        Prose("five", "With N = 5 these are the five points of the laboratory and Q₅ = S/5: the factor does not move the "
                      "best line, it makes the sum an approximation of the integral. The criterion is part of the problem."),
    )),
    Section("experiment", "experiment", "Refine the sampling", (
        Lab("least_squares.sampling"),
        Prose("try", "Keep g fixed and raise N: the bars fill the area under [f − g]². Then let the line be recomputed "
                     "for each N: two things now change at once, the measure and the line. The last value of the strip "
                     "is a caution: the integral of the squared error is not the square of the area between the curves."),
    )),
    Section("explain", "explain", "A space, an inner product, a projection", (
        Prose("space", "Choose basis functions φ₀, …, φₙ. Their linear combinations form the space V of the "
                       "approximations, and the integral defines an inner product and a norm:"),
        Formula(r"$V = \mathrm{span}\{\varphi_0, \ldots, \varphi_n\},\qquad g = \sum_j c_j\,\varphi_j,\qquad "
                r"\langle u, v\rangle = \int_0^1 u(x)\,v(x)\,dx,\qquad \|u\|^2 = \langle u, u\rangle$"),
        Prose("projection", "The best approximation is the function of V closest to f in this norm, the orthogonal "
                            "projection of f onto V. Its error is orthogonal to the whole space:"),
        Formula(r"$\langle f - g,\ \varphi_i\rangle = 0,\qquad i = 0, \ldots, n$"),
        Prose("unique", "This holds for any basis of V, orthogonal or not. With a valid inner product and a "
                        "finite-dimensional V the projection exists and is unique; a linearly independent basis then gives "
                        "it one set of coefficients."),
        Bullets("words", (
            "Target: f(x) = x². Space: the lines on [0, 1].",
            "Basis: {1, x} or {1, 2x − 1}, two descriptions of that space. Coefficients: they belong to the basis.",
            "Approximation: g(x) = x − 1/6, the same in every basis. Criterion: ‖f − g‖², here with minimum 1/180; another "
            "criterion gives another g.")),
        Expandable("objective", "The objective of this example", (
            Formula(r"$\|f - g\|^2 = \frac{1}{5} - \frac{2a}{3} - \frac{b}{2} + a^2 + ab + \frac{b^2}{3}$"),
            Prose("minimum", "Setting its derivatives with respect to a and to b to zero gives a + b/2 = 1/3 and "
                             "a/2 + b/3 = 1/4, that is a = −1/6, b = 1 and ‖f − g‖² = 1/180."),
        )),
        Prose("quadrature", "These inner products are integrals. The app computes them by the Gauss-Legendre rule, exact "
                            "for these polynomials; how such rules are built is the subject of chapter 5."),
        Code("continuous"),
    )),
), icon="projection")

ORTHOGONAL = Page("orthogonal_basis", "Orthogonal bases", "How does the choice of the basis organize the computation of the "
                                                         "coefficients?", (
    Section("observe", "observe", "One line, two systems", (
        Prose("lab", "In the laboratory's third mode the slider took φ₁ from x to 2x − 1 and the line did not move: only "
                     "the numbers that describe it changed, for the best line from −1/6 and 1 to 1/3 and 1/2. With "
                     "'Manipulate coefficients', in the first basis the best value of one coefficient depended on where "
                     "the other stood; in the second, each had its own. What does the basis change, if not the line?"),
        Prose("gram", "Write g = Σ cⱼφⱼ in the orthogonality condition of the projection: the coefficients solve a linear "
                      "system whose matrix G, the Gram matrix, holds the inner products of the basis functions. Its "
                      "off-diagonal entries, the cross terms, couple the coefficients: none can be found without the "
                      "others."),
        Formula(r"$G\,c = d,\qquad G_{ij} = \langle \varphi_i, \varphi_j\rangle,\qquad d_i = \langle f, \varphi_i\rangle$"),
        Formula(r"$\{1,\ x\}:\ \ G = \genfrac{[}{]}{0}{0}{1 \quad\ \frac{1}{2}}{\frac{1}{2} \quad\ \frac{1}{3}}"
                r"\qquad\qquad \{1,\ 2x - 1\}:\ \ G = \genfrac{[}{]}{0}{0}{1 \quad\ 0}{0 \quad\ \frac{1}{3}}$"),
    )),
    Section("experiment", "experiment", "Uncouple the coefficients, then add a function", (
        Lab("least_squares.coupling"),
        Prose("try", "Move the basis from canonical to orthogonal: the line stays, and the level curves of ‖f − g‖² turn "
                     "until their axes are those of the plane. Each coefficient then has a best value that does not "
                     "depend on the other."),
        Lab("least_squares.enlarge"),
        Prose("enlarge", "With φ₂(x) = 6x² − 6x + 1 the space contains x² itself. In the orthogonal basis the "
                         "coefficients 1/3 and 1/2 stay when the third function arrives; with the monomials every "
                         "coefficient changes."),
    )),
    Section("explain", "explain", "What orthogonality gives, and what it does not", (
        Prose("diagonal", "G is symmetric, and positive definite when the basis functions are linearly independent. With an "
                          "orthogonal basis it is diagonal, and the system falls apart into one equation per coefficient:"),
        Formula(r"$c_i = \frac{\langle f, \varphi_i\rangle}{\langle \varphi_i, \varphi_i\rangle}$"),
        Bullets("facts", (
            "Orthogonal: G is diagonal. Orthonormal: G is the identity.",
            "Orthogonality depends on the interval, the weight and the inner product: 1 and 2x − 1 are orthogonal on "
            "[0, 1], not on [0, 2].",
            "Two bases of the same space, with the same criterion, give the same best approximation in exact arithmetic. "
            "The same number of functions does not mean the same space.",
            "Adding an orthogonal function keeps the earlier coefficients, as long as f, the inner product and the earlier "
            "functions are kept.")),
        Expandable("conditioning", "Conditioning and stability", (
            Formula(r"$\kappa_2(B^T B) = \kappa_2(B)^2$"),
            Prose("normal", "For B of full column rank. The normal equations are the natural derivation, but forming BᵀB "
                            "squares the condition number of chapter 1: a problem that was only delicate can become "
                            "ill conditioned, which is why libraries work on B itself, with an orthogonal "
                            "factorization such as QR."),
            Bullets("cautions", (
                "Orthogonality removes the coupling, not the approximation error.",
                "A diagonal matrix can still be ill-conditioned when its entries have very different sizes: scaling and "
                "normalization matter.",
                "A basis orthogonal for the integral is not automatically orthogonal for a sum over sample points: the "
                "points and the weights matter.")),
        )),
        Aside("next", "bridge", "Links with chapters 4 and 5", (
            Prose("interpolation", "Interpolation (chapter 4) changes the requirement: instead of minimizing the error on "
                                   "the data, the approximation passes through them. With distinct nodes and a "
                                   "polynomial space whose dimension equals the number of data, the interpolant is the "
                                   "fit of zero residual; other families give no such guarantee. Orthogonal polynomials "
                                   "return in chapter 5: their roots are the points of Gauss's rule."),
        )),
        Code("orthogonal_basis"),
    )),
), icon="orthogonal")

FEA_PAGE = Page(FEA, "FEA application", "Where does a least squares fit enter a finite element analysis, and what does it "
                                        "promise?", (
    Section("chain", "", "From sampled values to a field", (
        Prose("intro", "In a displacement-based analysis the stresses come from derivatives of the shape functions: they "
                       "are computed inside each element, usually at its integration points, and jump between elements. "
                       "Post-processing often fits a continuous field to those sampled values."),
        Chain("steps", ("Element solution: σ_h at the sampling points", "Space: σ* = Σ Nᵢ sᵢ", "Criterion: Σ wₖ (σ_h − σ*)²",
                        "Normal system: M s = b", "Nodal values and residuals")),
        Bullets("objects", (
            "Data: the values of σ_h at the sampling points. Space: the fields spanned by the shape functions Nᵢ. Weights: "
            "wₖ. Unknowns: the nodal values sᵢ.",
            "With the quadrature weights the sum is ∫ (σ_h − σ*)² dx, an L² projection, and M_ij = ∫ Nᵢ Nⱼ dx is the "
            "Gram matrix of the shape functions.")),
    )),
    Section("example", "", "A bar, its element stresses, a fitted field", (
        Prose("setting", "A bar of axial stiffness EA = 1, fixed at x = 0, under the axial load q(x) = 2x: the exact stress "
                         "is σ(x) = 1 − x². Linear elements give one constant stress per element. In this example the "
                         "nodal displacements are exact, so each element stress is the mean of the exact stress over its "
                         "element."),
        Lab("least_squares.recovery"),
        Bullets("reading", (
            "With 4 elements and the quadrature weights the fit lowers the L² error of the stress from 0.074 to 0.020 and "
            "keeps its integral.",
            "Its largest nodal error, 0.046, is at the free end, where the exact stress is zero: nothing in the fit "
            "imposes that condition.",
            "With equal weights the nodal values change and the integral is no longer kept (difference −0.0061): the "
            "weights are part of the criterion.")),
    )),
    Section("galerkin", "", "Least squares and Galerkin", (
        Prose("energy", "The finite element solution is itself characterized by an orthogonality, but not that of L²: "
                        "the error u − u_h is orthogonal to every shape function in the bilinear form of the variational "
                        "problem, a(u − u_h, Nᵢ) = 0. For a symmetric, positive definite form this is a projection in the "
                        "energy norm; it is not a least squares fit of u in L²."),
        Prose("stiffness", "Hence shape functions orthogonal in L² do not make the stiffness matrix diagonal: "
                           "K_ij = a(Nⱼ, Nᵢ) involves their derivatives, M_ij = ⟨Nᵢ, Nⱼ⟩ does not."),
    )),
    Section("cautions", "", "When reading results", (
        Bullets("list", (
            "A smoothed field looks better; it is not automatically more accurate. Here it improved the L² error and "
            "missed the free end.",
            "Whether a fit preserves a quantity, an integral or a resultant, depends on its weights and on its space.",
            "A fit across a material or thickness change averages stresses that may be truly discontinuous.",
            "A small residual of the fit measures agreement with the sampled values, not with the exact field.")),
    )),
), icon="fea")

LEAST_SQUARES = ChapterDesign(4, OVERVIEW, (DISCRETE, CONTINUOUS, ORTHOGONAL, FEA_PAGE))
