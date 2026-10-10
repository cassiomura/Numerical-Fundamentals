# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: pages_ode.py
# ==============================================================================
"""
The pages of the Ordinary differential equations chapter (the app's chapter 6, the book's chapter 7), after its design
guide: the Overview with one laboratory (a trajectory of y' = -lambda y built by Euler or RK4, the step and the rate on
sliders, a comparison and one step examined on demand), three fundamentals (Euler; Runge-Kutta, with Heun as a bridge
inside it; accuracy and stability, with stiffness and the implicit Euler method inside it) read as observe,
experiment, explain, and the FEA application page (M u'' + C u' + K u = f as a system in time, and one vibration mode
under the two integrators). English defaults of the texts; the Portuguese is in locales/pt_BR/content_ode.json. Numbers
quoted in the prose are computed by the labs and checked by tests/test_labs_ode.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Card, Chain, ChapterDesign, Code, Expandable,
                                                      Formula, Lab, Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="Build a trajectory and explore how the step changes the solution.",
    lab="ode.overview",
    lab_title="Time evolution laboratory",
    lab_question="The rule gives the slope. The method builds the next values.",
    cards=(Card("euler", "march", "Euler: advance with the current slope",
                "One evaluation of the rule per step: the slope of the present state, kept until the next instant."),
           Card("runge_kutta", "stages", "Runge-Kutta: combine slopes inside the step",
                "Intermediate states are predicted to evaluate more slopes; the classical RK4 combines four."),
           Card("stability", "growth", "Accuracy and stability: assess the time advance",
                "A step can be stable and inaccurate, or create a behaviour the solution does not have.")),
    fea="the equation of motion as a system in time, and what an integrator does to the amplitude and the phase of one "
        "vibration mode.")

EULER = Page("euler", "Euler's method", "How does a rule of evolution become a trajectory, and how far can it be trusted?", (
    Section("observe", "observe", "A slope, an advance, and again", (
        Prose("problem", "An initial value problem gives a rule and a start. The rule F returns the slope of the solution at "
                         "any state (t, y):"),
        Formula(r"$y'(t) = F(t,\,y(t)),\qquad y(t_0) = y_0$"),
        Prose("advance", "Euler's method evaluates the slope at the present state, keeps it for a whole step h, and repeats "
                         "from where it landed:"),
        Formula(r"$t_n = t_0 + n\,h,\qquad y_{n+1} = y_n + h\,F(t_n,\,y_n)$"),
        Prose("state", "From the second step on the slope is evaluated at the numerical state y_n, which is no longer on the "
                       "exact solution: each step follows the tangent of a neighbouring solution of the same equation. In "
                       "the Overview's laboratory, \"Examine a step\" draws that neighbour as a dashed curve."),
    )),
    Section("experiment", "experiment", "Halve the step, twice", (
        Lab("ode.refinement"),
        Prose("try", "The three runs are computed with h, h/2 and h/4. Switch the measure between the whole interval and "
                     "one step started at the exact value: the two errors shrink at different rates."),
    )),
    Section("explain", "explain", "One step, many steps", (
        Prose("local", "A step started on the exact solution misses it by what Euler leaves out of the Taylor series:"),
        Formula(r"$y(t_n + h) - \left[\,y(t_n) + h\,F(t_n,\,y(t_n))\,\right] = \frac{h^2}{2}\,y''(\xi)$"),
        Prose("global", "To reach a fixed instant the method takes (t_F − t_0)/h steps, and each one also carries the errors "
                        "made before it. The result is one power of h lower:"),
        Formula(r"$\mathrm{one\ step:}\ \ O(h^2) \qquad\qquad \mathrm{fixed\ interval:}\ \ \max_n\,|y(t_n) - y_n| = O(h)$", "orders"),
        Bullets("facts", (
            "Convention: the error of one step is not divided by h here. Some texts divide it and call the result, of order "
            "h, the local truncation error.",
            "Hypotheses: F continuous and Lipschitz in y are the usual ones for existence, uniqueness and the convergence "
            "analysis; the orders also ask for a smooth solution.",
            "These are asymptotic trends. Halving h tends to halve the global error: from h = 0.5 the laboratory measures "
            "the ratios 2.29 and 2.12, not 2.",
            "A small error is not the only question: with a large step Euler produces oscillation or growth that the "
            "solution does not have (page 3).")),
        Aside("integral", "bridge", "From chapter 5: an integral with an unknown integrand", (
            Formula(r"$y(t + h) = y(t) + \int_t^{t+h} F(s,\,y(s))\,ds$"),
            Prose("unknown", "The exact advance is an integral, with one difficulty more than in chapter 5: the integrand "
                             "depends on the solution being sought. Euler replaces it by its value at the left end, the only "
                             "one known; the other methods build predictions to evaluate it elsewhere."),
        )),
        Code("euler"),
    )),
), icon="march")

RUNGE_KUTTA = Page("runge_kutta", "Runge-Kutta methods", "What is gained by evaluating the slope more than once inside a step?", (
    Section("observe", "observe", "Predict states, combine slopes", (
        Prose("strategy", "The strategy: predict intermediate states to combine information about the slope. Each prediction "
                          "uses the slopes already computed; none needs a derivative of F."),
        Prose("heun", "Heun's method is the shortest example. Euler predicts the end of the step, the slope is evaluated "
                      "there, and the advance uses the mean of the two slopes."),
        Lab("ode.slopes"),
        Prose("classical", "The classical method of order 4, RK4, evaluates four slopes:"),
        Formula(r"$k_1 = F(t_n,\ y_n) \qquad k_2 = F\left(t_n + \frac{h}{2},\ y_n + \frac{h}{2}\,k_1\right)$"),
        Formula(r"$k_3 = F\left(t_n + \frac{h}{2},\ y_n + \frac{h}{2}\,k_2\right) \qquad k_4 = F(t_n + h,\ y_n + h\,k_3)$"),
        Formula(r"$y_{n+1} = y_n + \frac{h}{6}\left(k_1 + 2k_2 + 2k_3 + k_4\right)$"),
        Bullets("reading", (
            "k₂ and k₃ are evaluated at the same instant, at different states: the second prediction uses the slope found at "
            "the first.",
            "The intermediate states are predictions. They need not lie on a solution, and the state where k₄ is evaluated "
            "is not, in general, y_{n+1}.",
            "The kᵢ are slopes, not increments: the advance multiplies their weighted mean by h.")),
    )),
    Section("experiment", "experiment", "The order, and its price", (
        Lab("ode.order"),
        Prose("try", "The experiment of Euler's page, now with two and with four slopes per step. Compare the ratios with 4 "
                     "and 16, and count: with the same h, RK4 evaluates F four times per step."),
    )),
    Section("explain", "explain", "What the four slopes buy", (
        Formula(r"$\mathrm{one\ step:}\ \ O(h^5) \qquad\qquad \mathrm{fixed\ interval:}\ \ \max_n\,|y(t_n) - y_n| = O(h^4)$", "orders"),
        Prose("order", "For a smooth F. In the asymptotic range, halving h tends to divide the global error by about 16: from "
                       "h = 0.5 the laboratory measures 19.7 and 17.8. The price is four evaluations of F per step: equal steps "
                       "are not equal cost."),
        Prose("integral", "The weights 1, 2, 2, 1 over 6 are those of Simpson's rule (chapter 5), and when F does not depend "
                          "on y the method is that rule. In general it is not a quadrature applied to the exact solution: the "
                          "integrand F(s, y(s)) is unknown, and the stages are predictions of it built from the numerical "
                          "state."),
        Bullets("limits", (
            "The step is fixed: the classical RK4 does not estimate its error and does not adapt h. Adaptive methods pair "
            "two formulas to estimate the error of each step and choose the next h.",
            "A higher order is not a wider stability: with a step too large RK4 also fails (page 3).",
            "The orders assume a smooth F: a jump of F inside a step, such as a load switched on, lowers them.")),
        Code("runge_kutta"),
    )),
), icon="stages")

STABILITY = Page("stability", "Accuracy and stability", "When does a step follow the solution, and when does it create a "
                                                         "behaviour that is not there?", (
    Section("observe", "observe", "One number per step", (
        Prose("factor", "On the test problem y′ = −λy every step of a one-step method multiplies the state by the same "
                        "number, the amplification factor R of the method. It depends only on q = λh, and the exact solution "
                        "multiplies the state by e^(−q)."),
        Formula(r"$y_{n+1} = R(-q)\,y_n,\qquad R_{\mathrm{Euler}}(z) = 1 + z,\qquad "
                r"R_{\mathrm{RK4}}(z) = 1 + z + \frac{z^2}{2} + \frac{z^3}{6} + \frac{z^4}{24}$"),
        Prose("questions", "Two questions, then. Stability: is |R| ≤ 1, so that the numerical solution does not grow where "
                           "the exact one decays? Accuracy: how close is R to e^(−q)?"),
    )),
    Section("experiment", "experiment", "Move q across the limits", (
        Lab("ode.stability"),
        Prose("try", "Take q through 1 and 2 for Euler, and through 2.79 for RK4. Between 2 and 2.79 only RK4 is stable, and "
                     "its factor is far from e^(−q). In the Overview's laboratory, λ = 4 with h = 2/3 is that case, and "
                     "λ = 4 with h = 1 makes both methods grow."),
    )),
    Section("explain", "explain", "Stable is not accurate", (
        Bullets("euler", (
            "0 < q < 1: R is positive, decay without change of sign.",
            "q = 1: R = 0, the solution is annihilated after one step.",
            "1 < q < 2: R is negative, decay with alternating sign. The alternation belongs to the method, not to the "
            "solution.",
            "q = 2: R = −1, alternation without decay. q > 2: |R| > 1, the size grows.")),
        Prose("rk4", "For RK4 the limit on the negative real axis is q ≈ 2.7853. Inside it the numerical solution decays; "
                     "at the limit it stays bounded without following the decay. Absolute stability, |R(z)| ≤ 1, says "
                     "nothing about accuracy: with q = 8/3 RK4 is stable and its factor is 0.835 where the solution has 0.069."),
        Prose("stiff", "Stiffness: when a problem has decay rates of very different sizes, the fastest one limits the step of "
                       "an explicit method through q = λ_max h, even after that component has vanished and the solution of "
                       "interest varies slowly."),
        Expandable("implicit", "The implicit Euler method", (
            Formula(r"$y_{n+1} = y_n + h\,F(t_{n+1},\,y_{n+1}) \qquad\qquad y' = -\lambda y:\quad y_{n+1} = \frac{y_n}{1 + \lambda h}$"),
            Prose("always", "The slope is taken at the end of the step, where the state is still unknown. On this problem "
                            "R = 1/(1 + q) lies between 0 and 1 for every h > 0: the numerical solution always decays, "
                            "although with a large step it decays at the wrong rate. Switch it on in the laboratory above."),
            Prose("solve", "For a general F each step is an equation for y_{n+1}: Newton's method (chapter 2), and for a "
                           "system a linear system at each of its iterations (chapter 1). That is the price of the wider "
                           "stability."),
        )),
        Bullets("cautions", (
            "These classifications belong to this test problem and to these methods. For another equation they hold "
            "locally, through the eigenvalues of ∂F/∂y.",
            "Stability, positivity and accuracy are three properties: a bounded trajectory can be far from the solution.")),
        Code("stability"),
    )),
), icon="growth")

FEA_PAGE = Page(FEA, "FEA application", "How does a time integrator enter a dynamic analysis, and what does its step have to "
                                        "respect?", (
    Section("chain", "", "From the mesh to a system in time", (
        Prose("intro", "The spatial discretization of a structure turns the equation of motion into a system of ordinary "
                       "differential equations for the nodal displacements u(t):"),
        Formula(r"$M\,\ddot{u} + C\,\dot{u} + K\,u = f(t)$"),
        Prose("first", "With the velocity v as a second unknown it is a first-order system for the state (u, v), the form "
                       "the methods of this chapter integrate:"),
        Formula(r"$\dot{u} = v,\qquad M\,\dot{v} = f(t) - C\,v - K\,u$"),
        Chain("steps", ("Mesh and shape functions: M, C, K", "State (u, v) at t_n", "Solve M a = f − C v − K u",
                        "Advance with the step h", "State and stresses at t_{n+1}")),
        Bullets("objects", (
            "The acceleration comes from a linear system with M (chapter 1), never from an explicit inverse. The consistent "
            "mass matrix comes from the same shape functions as K; a diagonal (lumped) one reduces the system to one division "
            "per degree of freedom.",
            "The representation in space and the advance in time are separate choices: a mesh that represents the field "
            "well does not make the time step adequate.")),
    )),
    Section("example", "", "One mode, four integrators", (
        Prose("setting", "Without damping or load, each vibration mode of the model obeys ü + ω²u = 0. With u(0) = 1 and "
                         "u̇(0) = 0 the exact response is cos ωt, of constant amplitude 1. Four integrators run over three "
                         "periods: Euler and RK4, on the system (u, v); and the two methods of the book on dynamic analysis, "
                         "applied to the equation of motion itself: the central difference method, explicit, and the "
                         "trapezoidal rule, implicit."),
        Lab("ode.oscillator"),
        Code("dynamics"),
        Bullets("reading", (
            "Explicit Euler multiplies the amplitude by √(1 + (hω)²) at every step: a pure oscillation grows for any "
            "h > 0. With hω = 0.1 the amplitude is already 2.55 after three periods.",
            "RK4 does not amplify this oscillation while hω ≤ 2√2 ≈ 2.83. Stable is not faithful: with hω = 1, about six "
            "steps per period, the amplitude falls to 0.90 and the phase is 0.10 rad late; with hω = 2 the amplitude falls "
            "to 0.07.",
            "The central difference method does not amplify the mode while hω ≤ 2, the limit h ≤ 2/ω_max of an explicit "
            "solver; beyond it each step multiplies the response by more than 1 (1.88 at hω = 2.1). Where it is stable its "
            "error is a phase advance: 0.85 rad after three periods at hω = 1.",
            "The trapezoidal rule keeps the amplitude for every hω, with no limit from stability, but the response lags: "
            "1.31 rad after three periods at hω = 1. Stability removes the limit on the step; accuracy still sets it.",
            "In all four the errors depend on hω: on the step and on the frequency of the mode.")),
    )),
    Section("spectrum", "", "A whole spectrum, and direct integration", (
        Bullets("list", (
            "A mesh has many modes. For an explicit method the limit is set by the highest frequency of the mesh, "
            "h ω_max, whichever modes matter for the response; that frequency grows as the elements shrink.",
            "Inside the stable range each mode keeps its own amplitude and phase errors, larger for the higher modes: the "
            "step is chosen by the frequencies to be reproduced. The book takes the highest frequency of interest in the "
            "load or in the response, and notes that the modes far above it respond almost statically.",
            "Direct integration advances M, C and K themselves, step by step, with no change of variables. Explicit: u_{n+1} "
            "follows from the equilibrium at t_n, and with M and C diagonal each degree of freedom is independent, with no "
            "system to solve. Implicit: the equilibrium is written at t_{n+1} and each step solves K_eff u = f_eff, with "
            "K_eff = 4M/h² + 2C/h + K, a matrix that stays the same while the step and the matrices do (a factorization "
            "reused, chapter 1).",
            "An explicit step is cheap but conditionally stable; an implicit one is stable for every step here but costs a "
            "solution per step, so it pays when the step can be much larger than the explicit limit for the same accuracy. "
            "A nonlinear problem adds Newton iterations at each step (chapter 2).",
            "Direct integration is the choice when many modes would be needed, as in impact or wave propagation, or when "
            "nonlinearity changes the modes; for a few low modes, modal superposition is the alternative.",
            "Houbolt, Newmark and Wilson are other implicit methods. Not every Newmark variant is unconditionally stable, "
            "and one that is still has a period error.",
            "Euler and RK4 are the didactic integrators of this chapter, not a recommendation for structural solvers: the "
            "central difference method and the trapezoidal rule are here because the book develops them for M, C and K.")),
    )),
    Section("source", "", "Reference", (
        Prose("book", "A. Alves Filho, Elementos Finitos: a base da tecnologia CAE / an\u00e1lise din\u00e2mica, 2nd ed., \u00c9rica, 2008: "
                      "items 4.12.4 to 4.12.6 for direct integration, the central difference method (equations 4.72 to 4.78) "
                      "and the trapezoidal rule (4.79 to 4.90); chapter 3 for the consistent and the lumped mass matrices."),
    )),
), icon="fea")

ODE = ChapterDesign(7, OVERVIEW, (EULER, RUNGE_KUTTA, STABILITY, FEA_PAGE))
