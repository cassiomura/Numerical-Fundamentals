# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: pages_interpolation.py
# ==============================================================================
"""
The pages of the Interpolation chapter (the app's chapter 4, the book's chapter 5), after its design guide: the
Overview with the unified laboratory, three fundamentals (polynomial interpolation; reliability, with the node
distribution and the pieces; Hermite) read as observe, experiment, explain, and the FEA application page, which holds
every application to finite elements. English defaults of the texts; the Portuguese is in
locales/pt_BR/content_interpolation.json. Numbers quoted in the prose are computed by the labs and checked by
tests/test_labs.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Card, Chain, ChapterDesign, Code, Expandable,
                                                      Formula, Lab, Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="Knowing a few values does not determine everything that happens between them. Interpolating is building a "
         "function that honours those data. Where the nodes are, whether the curve is built in pieces and whether the "
         "slopes are known as well change the result.",
    lab="interpolation.overview",
    lab_title="Interpolation laboratory",
    lab_question="Does passing through the points suffice to represent what happens between them?",
    cards=(Card("polynomial", "values", "Pass through the values", "Build one polynomial that passes through every known point."),
           Card("interpolation_error", "reliability", "Trust between the points",
                "More points do not guarantee a better curve. See the effect of where the nodes are and of building in pieces."),
           Card("hermite", "slopes", "Match the slopes",
                "When the derivatives are known as well, build pieces that honour values and tangents.")),
    fea="nodal values, shape functions, strains, stresses and Hermite beams: where interpolation enters a finite element "
        "analysis.")

POLYNOMIAL = Page("polynomial", "Polynomial interpolation", "How do we build a curve that honours known values?", (
    Section("observe", "observe", "Points, and one curve through them", (
        Prose("table", "We know n values y_0, ..., y_{n-1} at distinct nodes x_0, ..., x_{n-1}. Interpolating asks for a "
                       "function that takes exactly these values at the nodes; between the nodes the data say nothing. A "
                       "polynomial is the simplest choice: easy to evaluate, to differentiate and to integrate."),
    )),
    Section("experiment", "experiment", "The Lagrange basis at work", (
        Lab("interpolation.basis"),
        Prose("try", "Choose a basis polynomial L_i: it is 1 at its own node and 0 at the others. Drag a value, or use the "
                     "arrow keys on the figure: the whole curve changes, because L_i vanishes only at the other nodes. "
                     "'Values on a line' gives a line, and the degree drops to 1."),
    )),
    Section("explain", "explain", "Formulation", (
        Prose("basis", "With n distinct nodes, each basis polynomial is a product of n − 1 factors, and the values weight "
                       "the basis:"),
        Formula(r"$L_i(x) = \prod_{j \neq i} \frac{x - x_j}{x_i - x_j},\qquad L_i(x_j) = \delta_{ij}$"),
        Formula(r"$p(x) = \sum_{i=0}^{n-1} y_i\,L_i(x)$"),
        Prose("unique", "For n distinct nodes there is exactly one polynomial of degree at most n − 1 that interpolates the "
                        "values; its degree may be lower, as the line above shows (Humes 5.1, Proposition 1.1)."),
        Bullets("notes", (
            "Interpolation imposes p(x_i) = y_i at every node. Least squares (chapter 3) minimizes a measure of the "
            "discrepancy and, in general, passes through none of the points.",
            "The Vandermonde system, Lagrange's form and Newton's divided differences write the same polynomial in "
            "different bases: in exact arithmetic the curve is the same; in floating point they differ in cost and in "
            "sensitivity to rounding.")),
        Expandable("evaluation", "How the app evaluates p: the barycentric form", (
            Formula(r"$w_i = \frac{1}{\prod_{j \neq i}(x_i - x_j)},\qquad "
                    r"p(x) = \frac{\sum_i w_i\,y_i\,/\,(x - x_i)}{\sum_i w_i\,/\,(x - x_i)}$"),
            Prose("node", "The weights depend only on the nodes; each evaluation then costs a number of operations "
                          "proportional to n. At a node the code returns y_i directly, without dividing by zero. It is the "
                          "same polynomial written another way: it does not cure a poor choice of nodes. The monomial "
                          "Vandermonde system is not used, because its matrix becomes ill conditioned as n grows."),
        )),
        Code("polynomial"),
        Aside("bridge", "bridge", "Next: numerical integration", (
            Prose("weights", "Integrating the basis functions gives the weights of interpolatory quadrature rules: the "
                             "integral of p is Σ y_i ∫ L_i (chapter 5)."),
        )),
    )),
), icon="values")

RELIABILITY = Page("interpolation_error", "Reliability of interpolation",
                   "If every construction passes through the data, why can their curves be so different?", (
    Section("observe", "observe", "The same number of values, three curves", (
        Prose("setting", "Runge's function f(x) = 1/(1 + 25x^2) on [−1, 1], n values each time: one global polynomial on "
                         "equally spaced nodes, one on Chebyshev nodes, and straight lines between equally spaced nodes. "
                         "All three pass through their n values."),
    )),
    Section("experiment", "experiment", "Two separate decisions", (
        Lab("interpolation.reliability"),
        Bullets("decisions", (
            "Where to sample the function: the distribution of the nodes (first and second panels).",
            "One global construction or local ones (first and third panels).")),
        Prose("views", "'Error against n' repeats the comparison for n from 3 to 21; the zigzag comes from a symmetry of "
                       "the example, since the peak x = 0 is a node only when n is odd. 'Node polynomial' shows the factor "
                       "the nodes contribute to the error."),
    )),
    Section("explain", "explain", "Why the curves differ", (
        Prose("remainder", "When f is regular enough, the error of the polynomial through n nodes is:"),
        Formula(r"$f(x) - p(x) = \frac{f^{(n)}(\xi_x)}{n!}\,\prod_{i=0}^{n-1}(x - x_i)$"),
        Bullets("conditions", (
            "distinct nodes; f with n continuous derivatives (f ∈ C^n) on an interval that contains the nodes and x;",
            "ξ_x is a point of that interval; it depends on x and is not known.")),
        Prose("reading", "The error depends on the function, through f⁽ⁿ⁾, and on the nodes, through "
                         "ω(x) = (x − x_0)⋯(x − x_{n-1}). With equally spaced nodes |ω| is much larger near the ends, and "
                         "for Runge's function the product does not go to zero there: the oscillation comes from the two "
                         "factors together, not from a derivative alone. It is an approximation error, present in exact "
                         "arithmetic; rounding is another matter."),
        Prose("chebyshev", "Chebyshev–Lobatto nodes, listed by the app from −1 to 1, cluster near the ends, where equally "
                           "spaced nodes leave |ω| large:"),
        Formula(r"$x_i = \cos\left(\frac{i\pi}{n-1}\right),\qquad i = 0, \ldots, n-1$"),
        Prose("limits", "For functions regular enough, Lipschitz continuous for example, interpolation at these nodes "
                        "converges as n grows; for any rule of choosing nodes there is a continuous function for which it "
                        "does not (Faber's theorem). With few nodes the gain may be absent: with n = 5 the sampled error is "
                        "0.46 on Chebyshev nodes and 0.44 on equally spaced ones."),
        Prose("pieces", "In pieces the degree stays low and the intervals shrink: their length h becomes the variable that "
                        "controls the error. For the lines, with f ∈ C^2:"),
        Formula(r"$|f(x) - p(x)| \leq \frac{h^2}{8}\,\max\,|f''|,\qquad h = \max_k\,(x_{k+1} - x_k)$"),
        Prose("tendency", "The error is O(h^2): a tendency for small h, not a promise for each step. Here the lines miss "
                          "the peak by 0.50 with n = 6, where no node falls on x = 0, against 0.18 with n = 5."),
        Expandable("orders", "Higher local degree", (
            Prose("order", "With a fixed local degree p, f regular enough and the nodes inside each piece placed in a "
                           "controlled way, the error goes like h^(p+1). This order describes shrinking h with p fixed; it "
                           "does not apply to raising the degree of one global polynomial. Nor is it monotone: with 11 "
                           "nodes the lines give a sampled error of 0.067, with 7 nodes 0.062."),
        )),
        Code("interpolation_error"),
    )),
), icon="reliability")

HERMITE = Page("hermite", "Hermite interpolation", "What can we build when we know the value and the slope?", (
    Section("observe", "observe", "Two values, two slopes", (
        Prose("conditions", "With two nodes x_0 and x_1 we know the values y_0, y_1 and the slopes m_0, m_1. Four "
                            "conditions determine one cubic."),
    )),
    Section("experiment", "experiment", "Drag the values and the slopes", (
        Lab("interpolation.hermite"),
        Prose("try", "Drag the end of a tangent: the curve changes between the nodes while the end values stay; the strip "
                     "checks the four conditions on the computed cubic. With 'Two pieces' the middle node is shared: untick "
                     "the shared slope and drag one side to see the kink, and watch p'' in the lower panel."),
    )),
    Section("explain", "explain", "The cubic Hermite basis", (
        Prose("basis", "On [x_0, x_1] write h = x_1 − x_0 and t = (x − x_0)/h. Four cubics in t, each matching one "
                       "condition and vanishing in the other three, form the basis:"),
        Formula(r"$H_{00}(t) = 2t^3 - 3t^2 + 1,\qquad H_{10}(t) = t^3 - 2t^2 + t$"),
        Formula(r"$H_{01}(t) = -2t^3 + 3t^2,\qquad H_{11}(t) = t^3 - t^2$"),
        Formula(r"$p(x) = H_{00}(t)\,y_0 + h\,H_{10}(t)\,m_0 + H_{01}(t)\,y_1 + h\,H_{11}(t)\,m_1$"),
        Prose("factor", "The factors h are needed because the slopes are derivatives with respect to x while the basis is "
                        "written in t: dp/dx = (1/h) dp/dt. Without them the slopes would be honoured only when h = 1; the "
                        "laboratory uses h = 2 for one piece, and h = 1 and 1.5 for two. The result satisfies:"),
        Formula(r"$p(x_0) = y_0,\quad p(x_1) = y_1,\quad p'(x_0) = m_0,\quad p'(x_1) = m_1$"),
        Prose("joining", "Joining pieces: shared values make the union continuous (C^0); shared values and slopes make it "
                         "C^1; nothing makes the second derivatives agree, so p'' generally jumps at the nodes."),
        Aside("smoothness", "caution", "One polynomial, or a union of pieces", (
            Prose("correction", "A global Lagrange polynomial is smooth: it has derivatives of every order. The difference "
                                "between C^0 and C^1 discussed here concerns the union of polynomial pieces at the nodes "
                                "where they meet."),
        )),
        Bullets("degrees", (
            "Global Hermite interpolation, with values and first derivatives at n nodes: one polynomial of degree at most "
            "2n − 1. Like Lagrange's global polynomial it can oscillate between equally spaced nodes: the slopes do not "
            "remove Runge's phenomenon.",
            "Piecewise cubic Hermite, the construction of the Overview: degree at most 3 on each interval, whatever the "
            "number of nodes.")),
        Expandable("error", "The error of a cubic Hermite piece", (
            Prose("hypotheses", "With exact slopes and f ∈ C^4 on [x_0, x_1]:"),
            Formula(r"$f(x) - p(x) = \frac{f^{(4)}(\xi_x)}{4!}\,(x - x_0)^2\,(x - x_1)^2$"),
            Prose("order", "The product is at most h^4/16, so the error of each piece is O(h^4) under these conditions. "
                           "Slopes estimated from the data, or measured with noise, add their own errors: when they are not "
                           "given, they are not free."),
            Prose("compare", "Hermite does not always give the smaller error, and it uses twice as many data: on the "
                             "Overview, with 5 nodes, its sampled error (0.22) is larger than that of the lines (0.18); with "
                             "11 nodes it is smaller (0.013 against 0.067)."),
        )),
        Code("hermite"),
    )),
), icon="slopes")

FEA_PAGE = Page(FEA, "FEA application",
                "Where does interpolation enter a finite element analysis, and what does it imply when reading the results?", (
    Section("chain", "", "From the field to the result", (
        Prose("intro", "Interpolation is part of the formulation, not only of the drawing. For nodal elements an analysis "
                       "runs:"),
        Chain("steps", ("Approximate field u_h = Σ N_i u_i", "Element matrices from N_i and its derivatives (k_e = ∫ Bᵀ D B)",
                        "Global system K u = F", "Degrees of freedom: nodal values of u_h",
                        "Inside the elements: u_h, strains, stresses")),
        Bullets("flow", (
            "The system K u = F determines the coefficients of the approximate field, its degrees of freedom.",
            "In nodal Lagrange elements they are the nodal values of the approximate field: approximations, not the exact "
            "physical response at the nodes.",
            "The shape functions evaluate the field inside the elements, and their derivatives enter the stiffness matrix.")),
    )),
    Section("shape", "", "Shape functions: interpolation inside each element", (
        Prose("nodal", "In nodal Lagrange elements the shape functions satisfy N_i(x_j) = δ_ij, the property of the "
                       "Lagrange basis, and the field is u_h(x) = Σ N_i(x) u_i. In one dimension, linear elements give "
                       "the hat functions below."),
        Lab("interpolation.shape"),
        Prose("local", "The interpolation is local: each element has its own polynomial of low degree, and neighbours share "
                       "the value of their common node. It is not one global polynomial through every node of the mesh "
                       "(tick the comparison), so the oscillations of a global polynomial of high degree are not the "
                       "behaviour to expect from these elements. Not every shape function is a Lagrange polynomial: Hermite "
                       "beams (below) also carry slopes, and serendipity and hierarchical bases are other families."),
    )),
    Section("bar", "", "Bar: displacement, strain, stress", (
        Prose("setting", "A tapered bar, fixed at x = 0 and pulled at the tip, with area A(x) = A_0 (1 − x/(2L)), in linear "
                         "elements. The strain ε_h, derivative of u_h, is constant in each element, and so is the stress "
                         "σ_h = E ε_h. Each element stiffness integrates the area with Gauss points; K u = F is solved by "
                         "Cholesky (chapter 1)."),
        Lab("interpolation.bar"),
        Bullets("elasticity", (
            "The nodal displacements are not the exact ones here: an element uses the average of the area, while the exact "
            "solution integrates 1/A. With constant properties in one dimension they could coincide, a special property.",
            "Strains come from the derivatives of the shape functions; stresses from the strains and the constitutive "
            "relation.",
            "Stresses may jump between elements; a smooth contour map may include averaging at the nodes, a "
            "post-processing step ('Nodal smoothing').")),
    )),
    Section("beam", "", "Beam: values and slopes at the nodes", (
        Prose("setting", "The bending energy of an Euler–Bernoulli beam contains v'', so the classical conforming "
                         "displacement formulation needs the deflection v and its slope continuous between elements. Cubic "
                         "Hermite shape functions give it, with two unknowns per node: v and θ = dv/dx (x to the right, v "
                         "upwards, θ counterclockwise positive). Here a cantilever, clamped at x = 0, carries a load that "
                         "grows towards the tip; the element matrices use three Gauss points, exact for these degrees."),
        Lab("interpolation.beam"),
        Prose("reading", "The nodal values coincide with the exact solution up to rounding: a property of uniform beams with "
                         "consistently integrated loads, not a rule of the method. Between the nodes v_h is a cubic, while "
                         "the exact deflection has degree 5. The moment M_h = EI v_h'' is linear in each element and jumps "
                         "at the nodes although v_h is C^1. Hermite elements are not the only option: shear-deformable "
                         "(Timoshenko) beams and many plate and shell elements use C^0 interpolations of displacements and "
                         "rotations."),
    )),
    Section("size", "", "Element size and order", (
        Prose("strategies", "Refining the mesh reduces the size of the elements; raising the order enriches the "
                            "approximation inside each element. Both have their uses: smooth solutions often reward a higher "
                            "order, while local features (stress concentrations, re-entrant corners, contact) often call for "
                            "local refinement."),
        Prose("rates", "The interpolation error is one ingredient of the error estimates of the method, not the estimate "
                       "itself: the rate observed depends on the norm (displacements, energy, stresses), on the regularity "
                       "of the exact solution, on the element order and on the formulation."),
    )),
    Section("cautions", "", "When reading results", (
        Bullets("list", (
            "Nodal values are values of the approximate field, not automatically exact.",
            "Shape functions enter the formulation (stiffness, loads, mass), not only the plots.",
            "Stresses are not necessarily continuous between elements; smoothing is post-processing.",
            "C^1 continuity of the displacement does not guarantee continuous bending moments.")),
        Expandable("summary", "Summary: from the approximate field to the result", (
            Prose("steps", "The discretization builds the approximate field in the space spanned by the shape functions; "
                           "K u = F determines its degrees of freedom; in nodal Lagrange elements these are the nodal values "
                           "of the approximate field; the shape functions evaluate the field inside the elements, their "
                           "derivatives give the strains and the constitutive relation gives the stresses."),
        )),
    )),
), icon="fea")

INTERPOLATION = ChapterDesign(5, OVERVIEW, (POLYNOMIAL, RELIABILITY, HERMITE, FEA_PAGE))
