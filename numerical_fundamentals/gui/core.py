# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                               Title: core.py
# ==============================================================================
"""
The Overview card of each chapter not yet redesigned (a redesigned chapter has its
pages in gui/chapter_pages.py instead): one block per topic, in the order of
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
