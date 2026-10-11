# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: pages_roots.py
# ==============================================================================
"""
The pages of the Roots of equations chapter (the app's chapter 2, the book's chapter 2), after its design guide and the
master directive's section 14: the Overview with one laboratory, one method at a time on one large picture (the start
dragged, a step played in stages), the two methods side by side from the same start and with the same residual test on
demand; two fundamentals (the fixed-point iteration, Newton's method, with Newton for systems as a closing detail),
each opening from what that laboratory showed and read as observe, experiment, explain; and the FEA application page
(nonlinear equilibrium, residual, tangent stiffness, increments and iterations, updated or frozen tangent). The central
link of the chapter is Newton as a fixed-point iteration with phi_N'(r) = 0. English defaults of the texts; the
Portuguese is in locales/pt_BR/content_roots.json. Numbers quoted in the prose are computed by the labs and checked by
tests/test_labs_roots.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Chain, ChapterDesign, Code, Expandable, Formula, Lab,
                                                      Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="x³ − 2x − 5 = 0 has one real root, r ≈ 2.0946. Two methods approach it by turning each guess into the next one.",
    lab="roots.overview",
    lab_title="",
    journey="Comes from chapter 1: for a system of equations, each Newton iteration solves a linear system. Leads to "
            "chapter 5, whose Gauss points are roots found by Newton, and to chapter 6, where an implicit step is an "
            "equation to solve.",
    fea="nonlinear equilibrium, force residual, tangent stiffness, increments and iterations: where Newton enters a finite "
        "element analysis.")

FIXED_POINT = Page("fixed_point", "Fixed-point iteration",
                   "Why does repeating x_{k+1} = φ(x_k) approach a root for some φ and not for others?", (
    Section("observe", "observe", "From f(x) = 0 to x = φ(x)", (
        Prose("lab", "In the laboratory, the fixed-point mode left x₀ = 3, went up to the curve y = φ(x) and across to the "
                     "line y = x, again and again: a staircase that met the test after 11 steps, each about 0.15 of the "
                     "one before. That curve was φ(x) = ∛(2x + 5), one way of isolating x in the equation. Why does "
                     "this rewriting converge, and would any other?"),
        Formula(r"$x^3 - 2x - 5 = 0 \;\Leftrightarrow\; x = \sqrt[3]{2x + 5} = \varphi_1(x) \;\Leftrightarrow\; "
                r"x = \frac{x^3 - 5}{2} = \varphi_2(x)$"),
        Prose("fixed", "A root r of f is a fixed point of φ, r = φ(r): the abscissa where y = φ(x) meets y = x. The rewriting "
                       "must be an equivalence on the domain considered: φ₁ uses the real cube root, defined for every x, while "
                       "x = 5/(x² − 2) would exclude x = ±√2."),
    )),
    Section("experiment", "experiment", "Four rewritings, one equation", (
        Lab("roots.fixed_point"),
        Prose("try", "From the same x₀ = 3, φ₁ repeats the 11 iterations of the laboratory; φ₂ runs away until f overflows the "
                     "double range; Newton's φ is flat at the root. The third option keeps the slope of the first tangent, "
                     "f′(x₀): how it behaves depends on where the slope was frozen (try x₀ = 2 and x₀ = 0)."),
    )),
    Section("explain", "explain", "The slope at the fixed point", (
        Prose("mvt", "Subtract r = φ(r) from x_{k+1} = φ(x_k) and write e_k = x_k − r. By the mean value theorem, for some ξ_k "
                     "between x_k and r:"),
        Formula(r"$e_{k+1} = \varphi'(\xi_k)\,e_k,\qquad e_{k+1} = \varphi'(r)\,e_k + O(e_k^2)\quad \mathrm{if}\ "
                r"\varphi \in C^2$", "error"),
        Bullets("slope", (
            "|φ′(r)| < 1: r attracts the iterates that start close enough, and the error shrinks by about |φ′(r)| per "
            "iteration (linear convergence), from one side when φ′(r) > 0, alternating when φ′(r) < 0. For φ₁, "
            "φ₁′(r) = 0.152, the value the laboratory's ratio e_{k+1}/e_k approaches.",
            "|φ′(r)| > 1: r repels the iterates near it. Where they go is another matter: they may run away, wander or reach "
            "another fixed point. For φ₂, φ₂′(r) = 6.58.",
            "φ′(r) = 0: the linear term vanishes and the convergence is faster than linear. Newton's φ is built for this.")),
        Prose("local", "Attraction is local: it does not say how close x₀ must be. A guarantee on an interval I = [a, b]:"),
        Formula(r"$\varphi(I) \subseteq I,\ \ |\varphi'(x)| \leq q < 1\ \ \forall x \in I \;\Rightarrow\; "
                r"|x_k - r| \leq q^k\,|x_0 - r|,\ \ |x_k - r| \leq \frac{q}{1-q}\,|x_k - x_{k-1}|$"),
        Prose("interval", "Then φ has exactly one fixed point in I, and every x₀ in I converges to it. For φ₁ on [2, 3]: φ₁ "
                          "increases, φ₁(2) = 2.0801 and φ₁(3) = 2.2240, so φ₁(I) ⊆ I; |φ₁′| decreases, so q = φ₁′(2) = "
                          "0.1541. The option 'Interval [2, 3]' draws the square I × I, which the graph of φ₁ over I never "
                          "leaves."),
        Prose("speed", "The speed belongs to φ: linear with rate |φ′(r)| when φ′(r) ≠ 0, faster when φ′(r) = 0."),
        Code("fixed_point"),
    )),
), icon="cobweb")

NEWTON = Page("newton", "Newton's method",
              "If the curve is replaced by its tangent at the current point, where does that line predict the root?", (
    Section("observe", "observe", "Replace the curve by its tangent", (
        Prose("lab", "In the laboratory, Newton's mode left x₀ = 3: up to the curve, along the tangent down to the axis, "
                     "x₁ = 2.36, then 2.127, and the test was met after five steps, where the fixed point took eleven. "
                     "Dragging the start to where the curve is nearly flat sent the next guess far outside the window. "
                     "Why is the tangent so fast near the root, and so unreliable far from it?"),
        Formula(r"$0 = f(x_k) + f'(x_k)\,(x_{k+1} - x_k) \;\Rightarrow\; x_{k+1} = x_k - \frac{f(x_k)}{f'(x_k)},\qquad "
                r"f'(x_k) \neq 0$"),
        Prose("cost", "Near x_k, f is close to its tangent line: the root of that line is x_{k+1}. Each iteration evaluates f "
                      "and f′ at x_k. When |f(x_k)| is already below the tolerance the iteration stops before computing a "
                      "step."),
    )),
    Section("experiment", "experiment", "Starts that help, starts that hurt", (
        Prose("context", "The laboratory's equation first. Then two others, cos x and x³ − 2x + 2, brought in for what that "
                         "cubic cannot show: a horizontal tangent and a cycle."),
        Lab("roots.newton"),
        Bullets("cases", (
            "x³ − 2x − 5 from 3: five iterations; the column e_{k+1}/e_k² approaches f″(r)/(2f′(r)) = 0.563.",
            "From 0.8 the tangent is nearly horizontal, f′(0.8) = −0.08: x₁ = −75.3, outside the window but not outside the "
            "domain. Newton needs 16 iterations to come back.",
            "cos x from 0.1 jumps to x₁ = 10.07 and converges to another root, 7π/2. From 0, f′(0) = 0 while f(0) = 1: the "
            "step is undefined and the run stops there.",
            "x³ − 2x + 2 from 0 gives x₁ = 1 and x₂ = 0 exactly: a cycle that repeats forever.")),
    )),
    Section("explain", "explain", "Why it is fast, and when", (
        Prose("hypotheses", "The formula comes from the linearization; the speed comes from what the linearization leaves "
                            "out. If f is three times continuously differentiable near a simple root r (f′(r) ≠ 0) and x₀ is "
                            "close enough to r:"),
        Formula(r"$e_{k+1} = \frac{f''(r)}{2\,f'(r)}\,e_k^2 + O(e_k^3)$"),
        Prose("digits", "Each error is about a constant times the square of the previous one: near r the number of correct "
                        "digits roughly doubles per iteration. Far from r the estimate says nothing, as the starts above show."),
        Expandable("remainder", "The error, step by step", (
            Prose("taylor", "Expand f around x_k and evaluate it at r, with ξ_k between x_k and r (f ∈ C²):"),
            Formula(r"$0 = f(r) = f(x_k) + f'(x_k)\,(r - x_k) + \frac{f''(\xi_k)}{2}\,(r - x_k)^2$"),
            Prose("divide", "Divide by f′(x_k) and use the definition of x_{k+1}:"),
            Formula(r"$e_{k+1} = \frac{f''(\xi_k)}{2\,f'(x_k)}\,e_k^2$"),
            Prose("reading", "An identity, not an approximation: dropping the remainder gives the method, keeping it gives its "
                             "speed. As x_k → r the factor tends to f″(r)/(2f′(r))."),
        )),
        Prose("bridge", "Newton is a fixed-point iteration, with"),
        Formula(r"$\varphi_N(x) = x - \frac{f(x)}{f'(x)},\qquad \varphi_N'(x) = \frac{f(x)\,f''(x)}{f'(x)^2},\qquad "
                r"\varphi_N'(r) = 0$"),
        Prose("why", "At a simple root the slope of φ_N vanishes, so the linear term of e_{k+1} = φ′(r) e_k + O(e_k²) "
                     "disappears: the square comes from there. At a multiple root f′(r) = 0 and the convergence becomes linear."),
        Bullets("limits", (
            "f′(x_k) = 0 with f(x_k) ≠ 0: no step exists. A small f′(x_k) gives a large step.",
            "Newton may wander, cycle or reach another root: the root found depends on x₀.",
            "Leaving the plotted window is not leaving the domain: the iterates are still real numbers.")),
        Code("newton"),
        Expandable("systems", "Newton for systems", (
            Prose("jacobian", "For F(x) = 0 with x in ℝⁿ the tangent becomes the Jacobian matrix J. Each iteration solves a "
                              "linear system for the correction; the inverse of J is never formed:"),
            Formula(r"$J(x_k)\,\Delta x = -F(x_k),\qquad x_{k+1} = x_k + \Delta x$"),
            Prose("example", "For x² + y² = 2 and x² − y² = 1 from (1, 1), the app computes (1.25, 0.75), (1.225, 0.70833) "
                             "and (1.22474, 0.70711), approaching (√1.5, √0.5). A finite element model does the same with "
                             "thousands of unknowns."),
        )),
        Aside("reuse", "bridge", "Links with chapters 1 and 5", (
            Prose("chapters", "Each iteration for systems is a linear system of chapter 1. And the Gauss points of chapter 5 are "
                              "roots of Legendre polynomials, found by this same Newton's method from close guesses."),
        )),
    )),
), icon="tangent")

FEA_PAGE = Page(FEA, "FEA application",
                "Where does Newton's method enter a nonlinear finite element analysis, and what do its choices cost?", (
    Section("chain", "", "From the residual to the next configuration", (
        Prose("intro", "In a nonlinear static analysis the unknowns are the nodal displacements u, and equilibrium is a system "
                       "of equations, solved iteratively:"),
        Formula(r"$R(u) = F_{\mathrm{ext}} - f_{\mathrm{int}}(u) = 0$"),
        Chain("steps", ("Displacements u_k", "Element stresses, internal forces f_int(u_k)", "Residual R = F_ext − f_int(u_k)",
                        "Tangent K_T = ∂f_int/∂u, assembled", "Solve K_T Δu = R (chapter 1)", "u_{k+1} = u_k + Δu, test")),
        Bullets("objects", (
            "R is the out-of-balance force, zero at equilibrium; its size is the usual convergence measure, often with the "
            "size of Δu.",
            "K_T is the Jacobian of f_int: the material's tangent and, with large displacements, the effect of the current "
            "geometry and stresses.",
            "Each iteration solves a linear system with K_T: with n unknowns, a factorization of an n × n sparse matrix.")),
    )),
    Section("truss", "", "One structure, two tangents", (
        Prose("setting", "A shallow two-bar truss, 2 m span and 100 mm rise, steel bars of 500 mm², pushed down at the apex by "
                         "30 kN. Large rotations make f_int nonlinear in the apex deflection w while the material stays "
                         "linear. The stiffness falls as the truss flattens and vanishes at the limit load, 38.1 kN."),
        Lab("roots.truss"),
        Bullets("reading", (
            "Updated tangent (Newton-Raphson), one increment: |R|/P falls 1, 0.22, 0.026, 6.2 × 10⁻⁴, 3.9 × 10⁻⁷, quadratic "
            "near equilibrium, with a new factorization per iteration.",
            "Frozen tangent (modified Newton): one factorization per increment but many more iterations, each multiplying the "
            "residual by about 1 − K_T(w*)/K_frozen. A frozen matrix turns Newton into a fixed-point iteration.",
            "More increments: each starts closer to its equilibrium and needs fewer iterations, but the total grows here. "
            "Increments follow the load path; iterations restore equilibrium within each one.")),
    )),
    Section("criteria", "", "Convergence criteria and their limits", (
        Bullets("list", (
            "A force criterion such as |R| ≤ 10⁻⁶ P measures the residual, not the error in u. Where K_T is small, near a "
            "limit point, a small residual can hide a large displacement error, as with an ill-conditioned K u = F "
            "(chapter 1).",
            "Quadratic convergence needs the consistent tangent of the formulation and a start close enough. A matrix that "
            "is only an approximation of it loses the square: with a fixed matrix the convergence is linear, and a matrix "
            "updated at each iteration by a quasi-Newton formula can be faster than linear, not quadratic.",
            "A frozen matrix converges near equilibrium only while |1 − K_T/K_frozen| < 1 (in many unknowns, the eigenvalues "
            "of I − K_frozen⁻¹ K_T): a matrix much softer than the current tangent makes it diverge.",
            "Under load control Newton cannot pass the limit load: beyond 38.1 kN no equilibrium lies near the previous one. "
            "Arc-length methods, outside this app, follow such paths.")),
    )),
), icon="fea")

ROOTS = ChapterDesign(2, OVERVIEW, (FIXED_POINT, NEWTON, FEA_PAGE))
