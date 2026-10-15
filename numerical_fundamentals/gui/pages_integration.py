# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_integration.py
# ==============================================================================
"""
The pages of the Numerical integration chapter (the app's chapter 5, the book's chapter 6): the Overview with the quadrature laboratory (one function, three rules, the same
number of points), two fundamentals, each opening from what that laboratory showed and read as observe, experiment,
explain (trapezoids and Simpson; Gauss-Legendre, with the Legendre polynomials and their roots inside it), and the FEA
application page (reference element, Jacobian, Gauss points per direction, full and reduced integration). English
defaults of the texts; the Portuguese is in locales/pt_BR/content_integration.json. Numbers quoted in the prose are
computed by the labs and checked by tests/test_labs_integration.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Arrival, Aside, Bullets, CaseTable, Chain, ChapterDesign, Code, Expandable,
                                                      RuleStudy,
                                                      Formula, Lab, Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="An integral computed from a few values of the function, I ≈ Σ W_i f(x_i): three rules with the same number of "
         "points, and how their errors fall as the points grow.",
    lab="integration.overview",
    lab_title="Quadrature laboratory",
    journey="Comes from chapters 2, 3 and 4: an interpolant to integrate, orthogonal polynomials, and their roots found "
            "by Newton. Leads to chapter 6: a step in time is an integral whose integrand is not known.",
    fea="the reference element, the Jacobian, Gauss points per direction, full and reduced integration: where quadrature "
        "enters a finite element analysis.")

NEWTON_COTES = Page("newton_cotes", "Trapezoids and Simpson", "How do equally spaced values of f give an integral?", (
    Section("observe", "observe", "Integrate the interpolant", (
        Prose("lab", "In the laboratory, with 5 equally spaced points on eˣ the trapezoids missed the integral by "
                     "8.9 × 10⁻³ and Simpson by 3.7 × 10⁻⁵, from the very same five values: the chords stood slightly "
                     "above the curve, the parabolas could not be told from it. How do equally spaced values become an "
                     "integral, and why do the same values give such different errors?"),
        Prose("idea", "Replace f by a polynomial p that interpolates it at the nodes (chapter 4) and integrate p instead: "
                      "its integral is a weighted sum of the values of f."),
        Formula(r"$p(x) = \sum_i f(x_i)\,L_i(x),\qquad Q = \int_a^b p\,dx = \sum_i W_i\,f(x_i),\qquad "
                r"W_i = \int_a^b L_i(x)\,dx$"),
        Prose("local", "The composite rules do this piece by piece: a line on each subinterval (trapezoids), a parabola on "
                       "each pair of subintervals (Simpson). The weights depend on the nodes only, never on f."),
    )),
    Section("experiment", "experiment", "Build the pieces, refine the mesh", (
        Lab("integration.composite"),
        Prose("try", "Point at a piece to read its contribution. The lower panel is f − p: its integral is the error I − Q, "
                     "so its positive and negative parts cancel or add up. Halve h with the shortcuts and read the ratio of "
                     "the errors. Three integrands here are not the laboratory's: x³, x⁴ and sin²x, brought in to show "
                     "exactness and a special symmetry. Try x³ with Simpson."),
    )),
    Section("explain", "explain", "Formulas, exactness and order", (
        Prose("formulas", "With h = (b − a)/N and f_i = f(a + ih):"),
        Formula(r"$Q_T = h\left[\frac{f_0}{2} + f_1 + \cdots + f_{N-1} + \frac{f_N}{2}\right]$"),
        Formula(r"$Q_S = \frac{h}{3}\left[f_0 + 4\sum_{i\ \mathrm{odd}} f_i + 2\sum_{i\ \mathrm{even,\ inner}} f_i + f_N\right],"
                r"\qquad N\ \mathrm{even}$", "simpson"),
        Bullets("exactness", (
            "The trapezoids integrate exactly every polynomial of degree up to 1.",
            "Simpson integrates exactly every polynomial of degree up to 3, although its pieces are parabolas: on each pair "
            "the cubic part of f − p is antisymmetric about the middle node and integrates to zero.")),
        Prose("order", "For f smooth enough (C² for the trapezoids, C⁴ for Simpson) the composite errors are O(h²) and "
                       "O(h⁴). Halving h then divides the error by about 4 and 16 in the usual asymptotic regime, when the "
                       "leading term does not vanish: for eˣ the laboratory measures 3.99 and 15.7 from N = 2 to N = 4. A "
                       "tendency, not an identity: for sin²x on [0, π/2] both rules are exact to rounding for every N, by a "
                       "symmetry of that example."),
        Expandable("terms", "The error terms", (
            Prose("terms", "For some ξ in [a, b]:"),
            Formula(r"$I - Q_T = -\frac{(b-a)\,h^2}{12}\,f''(\xi),\qquad I - Q_S = -\frac{(b-a)\,h^4}{180}\,f^{(4)}(\xi)$"),
            Prose("reading", "ξ is unknown; with a bound of |f''| or |f⁽⁴⁾| on [a, b] they give bounds of the error. They "
                             "explain the exactness: f'' = 0 for a line, f⁽⁴⁾ = 0 for a cubic."),
        )),
        Prose("practice", "These rules suit values already sampled on a uniform grid: measurements, a time series. "
                          "Gauss-Legendre needs f at the specific points of its rule and cannot reuse such samples."),
        Code("newton_cotes"),
    )),
), icon="panels")

GAUSS = Page("gauss_legendre", "Gauss-Legendre", "What if the points can be chosen as well as the weights?", (
    Section("observe", "observe", "Other points, another error", (
        Prose("lab", "In the laboratory, with the same 5 points on eˣ, Gauss-Legendre missed the integral by 6.5 × 10⁻¹³, "
                     "where Simpson left 3.7 × 10⁻⁵. Its dashed lines were not equally spaced, closer together near the "
                     "ends, and no region was coloured: the rule integrates no polygon that can be drawn. Why these "
                     "points, and why does choosing them buy so much?"),
        Prose("steps", "The rule is used like the others: n nodes z_i and weights w_i on [−1, 1], moved to [a, b], then "
                       "Σ W_i f(x_i). The table of the first experiment follows these steps, column by column."),
    )),
    Section("experiment", "experiment", "Points, weights, exactness", (
        Lab("integration.gauss_rule"),
        Prose("table", "The last column of the table adds up to Q. The weights are not widths of regions under the curve: "
                       "they belong to the rule, not to the spacing of the points."),
        Lab("integration.exactness"),
        Prose("monomials", "In exact arithmetic n points integrate exactly every polynomial of degree up to 2n − 1. On "
                           "[−1, 1], ∫ z^k dz = 2/(k + 1) for even k and 0 for odd k: the first power missed is k = 2n. "
                           "Odd powers stay exact beyond the guarantee because the points and weights are symmetric, not "
                           "because the degree is higher. Exactness for polynomials is not exactness for every function: "
                           "eˣ is integrated exactly by no n."),
    )),
    Section("explain", "explain", "Where the points come from", (
        Prose("question", "Why these points? Three ideas meet: the inner product and orthogonality (chapter 3), the roots of "
                          "a function (chapter 2) and the nodes of a quadrature rule."),
        Formula(r"$\langle u, v\rangle = \int_{-1}^{1} u(z)\,v(z)\,dz$"),
        Prose("legendre", "The Legendre polynomials are orthogonal for this inner product: P_n is orthogonal to every "
                          "polynomial of degree less than n. A three-term recurrence builds them:"),
        Formula(r"$P_0 = 1,\qquad P_1 = z,\qquad (k+1)\,P_{k+1} = (2k+1)\,z\,P_k - k\,P_{k-1}$"),
        Lab("integration.legendre"),
        Prose("roots", "P_n has n real, distinct roots in (−1, 1), symmetric about 0: they are the nodes z_i of the n-point "
                       "rule. The app finds each one by Newton's method and checks the residual, the symmetry, the gaps "
                       "and the orthogonality (strip above)."),
        Expandable("newton", "Newton's method on P_n", (
            Prose("guess", "The guess for the i-th root, counted from the right, is cos(π(i + 3/4)/(n + 1/2)); then "
                           "z ← z − P_n(z)/P_n'(z) until two iterates are within 10⁻¹⁵, the method of chapter 2. 'Newton's "
                           "iterations' draws the steps of the root under the pointer."),
        )),
        Prose("weights", "The weights on [−1, 1], and the move to [a, b], where dx = (b − a)/2 dz:"),
        Formula(r"$w_i = \frac{2}{(1 - z_i^2)\,P_n'(z_i)^2},\qquad x_i = \frac{a+b}{2} + \frac{b-a}{2}\,z_i,\qquad "
                r"W_i = \frac{b-a}{2}\,w_i$"),
        Prose("two", "Two points: z = ±1/√3 ≈ ±0.5773502692 and w = 1 each. Every weight is positive, Σ w_i = 2 and "
                     "Σ W_i = b − a, as the first experiment checks."),
        Expandable("proof", "Why the exactness reaches 2n − 1", (
            Prose("division", "Let p have degree at most 2n − 1 and divide it by P_n:"),
            Formula(r"$p = q\,P_n + r,\qquad \deg q \leq n - 1,\qquad \deg r \leq n - 1$"),
            Bullets("steps", (
                "Orthogonality: the integral of q P_n is zero, since deg q < n.",
                "At the nodes P_n(z_i) = 0, so p(z_i) = r(z_i): the rule only sees r.",
                "The weights are the integrals of the Lagrange basis on the n nodes, so the rule integrates r exactly.",
                "Hence the rule gives ∫ r = ∫ p.")),
            Prose("count", "Counting 2n free values, n points and n weights, suggests the degree 2n − 1; the division "
                           "proves it. For k = 2n it fails: P_n² is positive but vanishes at every node."),
        )),
        Code("gauss_legendre"),
        Aside("reuse", "bridge", "Links with chapters 2 and 3", (
            Prose("rule", "The same rule, built on the Newton's method of chapter 2, computes the inner products of the "
                          "continuous least squares of chapter 3 and the element integrals of the FEA application page."),
        )),
    )),
), icon="gauss")

FEA_PAGE = Page(FEA, "Gauss points in a real case",
                "Which rule does each element of the cases use, and what does it compute?", (
    Section("arrival", "", "From the case", (Arrival("arrival"),)),
    Section("why", "", "Why this rule", (
        Prose("reading", "This page computes [k] of the element of the case with n Gauss points per direction, on a regular "
                         "element and on a distorted copy (corners moved, straight edges), and shows how much it still changes "
                         "against a much finer rule (n = 12). Where the change falls to round-off, about 10⁻¹⁵, the rule "
                         "integrates [k] exactly; on the distorted element the Jacobian varies inside it, the integrand is "
                         "rational and no rule is exact."),
        RuleStudy("study"),
    )),
    Section("chain", "", "From the element integral to the result", (
        Prose("intro", "Element matrices and load vectors are integrals over each element. They are usually computed by "
                       "quadrature on a reference element:"),
        Chain("steps", ("Element integral kₑ = ∫ Bᵀ D B dΩ", "Reference element: dΩ = det J dξ dη",
                        "Gauss points: Σ wᵢwⱼ Bᵀ D B det J", "Assembly: K u = F",
                        "Strains and stresses, often at the integration points")),
        Bullets("objects", (
            "B holds the derivatives of the shape functions in x and y, obtained through the Jacobian J of the map "
            "x(ξ, η) (chapter 4); D is the material law; det J is the change of area.",
            "On segments, quadrilaterals and hexahedra the reference element is a product of intervals: Gauss-Legendre "
            "with n points per direction gives n^d points in d dimensions (2 × 2 = 4, 2 × 2 × 2 = 8).",
            "Triangles and tetrahedra are not products of intervals: they use quadrature rules of their own.")),
    )),
    Section("cases", "", "The cases with Gauss-Legendre points", (
        Prose("reading", "Each element of this table integrates its stiffness with n Gauss-Legendre points per direction, "
                         "generated by the rule of this chapter: n points are exact for polynomials up to degree 2n − 1 "
                         "in each direction. Triangles and tetrahedra use tabulated points of their own."),
        CaseTable("table"),
    )),
    Section("element", "", "One quadrilateral, three rules", (
        Prose("setting", "A four-node quadrilateral in plane stress. The laboratory computes kₑ with n × n points and the "
                         "strain energy U = ½ dᵀ kₑ d of three displacement patterns."),
        Lab("integration.element"),
        Bullets("reading", (
            "Rectangle: J is constant and Bᵀ D B det J is a polynomial of degree 2 in each direction, so 2 × 2 points are "
            "exact; 3 × 3 give the same matrix to rounding.",
            "Distorted element: B contains 1/det J and the integrand is rational; no rule is exact and the result changes "
            "with n. Geometry, material and formulation shape the integrand: exactness is never automatic.",
            "A constant strain is integrated exactly by one point on both shapes, since det J is linear in ξ and η.")),
    )),
    Section("reduced", "", "Full and reduced integration", (
        Prose("choice", "Fewer points than full integration is a deliberate choice. With 2 × 2 points the bending pattern of "
                        "the rectangle stores 7.25 times the energy of exact bending: the bilinear element also strains in "
                        "shear, a form of locking. With 1 × 1 the same pattern stores no energy: the only point sees no "
                        "strain, and the element gains two zero-energy (hourglass) modes besides its three rigid-body "
                        "motions."),
        Prose("practice", "Reduced integration lowers the cost and can relieve locking in suitable formulations, but its "
                          "spurious modes must be controlled, usually by a stabilization, or they can show up in the solution "
                          "as zigzag deformations."),
    )),
    Section("cautions", "", "When reading results", (
        Bullets("list", (
            "Reduced integration is not always beneficial: it can introduce zero-energy modes.",
            "n Gauss points per direction are exact only for polynomials of degree up to 2n − 1 in each direction; "
            "distorted elements make the integrand rational.",
            "Values at the integration points and at the nodes are different quantities: nodal stresses usually come "
            "from extrapolation or averaging.")),
    )),
), icon="fea")

INTEGRATION = ChapterDesign(6, OVERVIEW, (NEWTON_COTES, GAUSS, FEA_PAGE))
