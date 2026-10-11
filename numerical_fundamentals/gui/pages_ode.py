# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: pages_ode.py
# ==============================================================================
"""
The pages of the Ordinary differential equations chapter (the app's chapter 6, the book's chapter 7), after its design
guide and the master directive's section 14: the Overview with the time evolution laboratory (y' = -lambda y by Euler
and RK4 on one plot); three fundamentals, each opening from what that laboratory showed and read as observe,
experiment, explain (Euler; Runge-Kutta, with Heun as an extra example between the two; accuracy and stability, with
stiffness and the implicit Euler method as an extra example); and the FEA application page (the equation of motion as a
system in time; one vibration mode under Euler, RK4, the central difference method and the trapezoidal rule). The page
names no source for the two structural integrators: the attribution returns when this app is joined to the finite
element one. English defaults of the texts; the Portuguese is in locales/pt_BR/content_ode.json. Numbers quoted in the
prose are computed by the labs and checked by tests/test_labs_ode.py. Plain data: no Qt here.
"""
from numerical_fundamentals.gui.chapter_pages import (FEA, Aside, Bullets, Chain, ChapterDesign, Code, Expandable,
                                                      Formula, Lab, Overview, Page, Prose, Section)

OVERVIEW = Overview(
    lead="y′ = −λy gives the slope at every state; Euler and RK4 build the next values from it, and the step decides what "
         "they do to the solution.",
    lab="ode.overview",
    lab_title="Time evolution laboratory",
    journey="Comes from chapter 5: the advance is the integral of the slope, and the weights of RK4 are Simpson's. An "
            "implicit step brings back Newton (chapter 2) and the linear system (chapter 1).",
    fea="the equation of motion as a system in time, and what an integrator does to the amplitude and the phase of one "
        "vibration mode.")

EULER = Page("euler", "Euler's method", "How does a rule of evolution become a trajectory, and how far can it be trusted?", (
    Section("observe", "observe", "A slope, an advance, and again", (
        Prose("lab", "In the laboratory, with λ = 1 and h = 0.5, Euler's eight segments ran below the reference: each left "
                     "its point along the slope found there and kept it for the whole step, and the largest error at the "
                     "instants was 0.118. 'Examine a step' showed that from the second step on the segment is tangent to "
                     "another solution, the dashed one through the numerical state. How does a rule for the slope become "
                     "a trajectory, and how far can it be trusted?"),
        Prose("problem", "An initial value problem gives a rule F, which returns the slope of the solution at any state "
                         "(t, y), and a start:"),
        Formula(r"$y'(t) = F(t,\,y(t)),\qquad y(t_0) = y_0$"),
        Prose("advance", "Euler's method evaluates the slope at the present state, keeps it for a whole step h, and repeats "
                         "from where it landed:"),
        Formula(r"$t_n = t_0 + n\,h,\qquad y_{n+1} = y_n + h\,F(t_n,\,y_n)$"),
    )),
    Section("experiment", "experiment", "Halve the step, twice", (
        Lab("ode.refinement"),
        Prose("try", "The laboratory's problem with λ = 1, run with h, h/2 and h/4. Switch the measure between the whole "
                     "interval and one step started at the exact value: the two errors shrink at different rates."),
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
            "solution does not have, the subject of Accuracy and stability.")),
        Aside("integral", "bridge", "Link with chapter 5", (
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
        Prose("lab", "In the laboratory, with the same step h = 0.5, RK4 stayed on the reference where Euler ran below it: a "
                     "largest error of 2.9 × 10⁻⁴ against 0.118, at the price of 32 evaluations of F instead of 8. "
                     "'Examine a step' showed where they go: four slopes, taken at states the method predicts inside the "
                     "step, and one advance along their weighted mean. What do the extra slopes buy?"),
        Prose("heun", "Heun's method, which is not in the laboratory, is the shortest example of the idea, halfway between "
                      "Euler and RK4: Euler predicts the end of the step, the slope is evaluated there, and the advance "
                      "uses the mean of the two slopes. No prediction needs a derivative of F."),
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
        Prose("try", "The laboratory's problem with λ = 1, run with h, h/2 and h/4, now with two and with four slopes per "
                     "step. Compare the ratios with 4 and 16, and count: with the same h, RK4 evaluates F four times per "
                     "step."),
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
            "A higher order does not remove the stability limit. On the laboratory's problem RK4 is stable up to "
            "λh ≈ 2.79, Euler up to 2; per evaluation of F that is 0.70 against 2 (Accuracy and stability).",
            "The orders assume a smooth F: a jump of F inside a step, such as a load switched on, lowers them.")),
        Code("runge_kutta"),
    )),
), icon="stages")

STABILITY = Page("stability", "Accuracy and stability", "When does a step follow the solution, and when does it create a "
                                                         "behaviour that is not there?", (
    Section("observe", "observe", "One number per step", (
        Prose("lab", "In the laboratory, 'Explore stability' set λ = 4 and h = 2/3: Euler grew, alternating in sign, where "
                     "the solution only decays, and RK4 stayed bounded, yet up to 0.77 away from the reference. Nothing "
                     "was wrong with the arithmetic: the strip read each behaviour from one number, the factor R. What is "
                     "that number, and what does it decide?"),
        Prose("factor", "On this problem every step of a one-step method multiplies the state by the same number, the "
                        "amplification factor R of the method. It depends only on q = λh, and the exact solution multiplies "
                        "the state by e^(−q)."),
        Formula(r"$y_{n+1} = R(-q)\,y_n,\qquad R_{\mathrm{Euler}}(z) = 1 + z,\qquad "
                r"R_{\mathrm{RK4}}(z) = 1 + z + \frac{z^2}{2} + \frac{z^3}{6} + \frac{z^4}{24}$"),
        Prose("questions", "Two questions, then. Stability: is |R| ≤ 1, so that the numerical solution does not grow where "
                           "the exact one decays? Accuracy: how close is R to e^(−q)?"),
    )),
    Section("experiment", "experiment", "Move q across the limits", (
        Lab("ode.stability"),
        Prose("try", "Take q through 1 and 2 for Euler, and through 2.79 for RK4. Between 2 and 2.79 only RK4 is stable, and "
                     "its factor is far from e^(−q): the laboratory's λ = 4 with h = 2/3 is that case, q = 8/3, and λ = 4 "
                     "with h = 1 makes both methods grow."),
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
            Prose("always", "An extra example, not in the main laboratory, for what an explicit method cannot do. The slope "
                            "is taken at the end of the step, where the state is still unknown. On this problem "
                            "R = 1/(1 + q) lies between 0 and 1 for every h > 0: the numerical solution always decays, "
                            "although with a large step it decays at the wrong rate. Switch it on in the experiment above."),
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
                         "periods: Euler and RK4, on the system (u, v); and two that work on the equation of motion itself, "
                         "as structural solvers do: the central difference method, explicit, and the trapezoidal rule "
                         "(constant average acceleration), implicit."),
        Lab("ode.oscillator"),
        Code("dynamics"),
        Bullets("reading", (
            "Explicit Euler multiplies the amplitude by √(1 + (hω)²) at every step: a pure oscillation grows for any "
            "h > 0. With hω = 0.1 the amplitude is already 2.55 after three periods.",
            "RK4 does not amplify this oscillation while hω ≤ 2√2 ≈ 2.83. Stable is not faithful: with hω = 1, about six "
            "steps per period, the amplitude falls to 0.90 and the phase is 0.10 rad late; with hω = 2 the amplitude falls "
            "to 0.07.",
            "The central difference method does not amplify the mode while hω ≤ 2; beyond it each step multiplies the "
            "response by more than 1 (1.88 at hω = 2.1). Where it is stable its error is a phase advance: 0.85 rad after "
            "three periods at hω = 1.",
            "The trapezoidal rule keeps the amplitude for every hω, with no limit from stability, but the response lags: "
            "1.31 rad after three periods at hω = 1. Stability removes the limit on the step; accuracy still sets it.",
            "In all four the errors depend on hω: on the step and on the frequency of the mode.")),
    )),
    Section("step", "", "How the step is chosen", (
        Bullets("list", (
            "A mesh has many modes. For an explicit method the limit is set by the highest frequency of the mesh, "
            "h ≤ 2/ω_max for the central difference method, whichever modes matter for the response; that frequency grows "
            "as the elements shrink.",
            "Inside the stable range each mode keeps its own amplitude and phase errors, larger for the higher modes: the "
            "step is chosen by the highest frequency to be reproduced, in the load or in the response. The modes far above "
            "it respond almost statically.")),
    )),
    Section("choice", "", "Explicit or implicit", (
        Bullets("list", (
            "Explicit: u_{n+1} follows from the equilibrium at t_n, and with M and C diagonal each degree of freedom is "
            "independent, with no system to solve. Cheap steps, conditionally stable.",
            "Implicit: the equilibrium is written at t_{n+1} and each step solves K_eff u = f_eff, with "
            "K_eff = 4M/h² + 2C/h + K for the trapezoidal rule, a matrix that stays the same while the step and the "
            "matrices do (a factorization reused, chapter 1). It pays when the step can be much larger than the explicit "
            "limit for the same accuracy; a nonlinear problem adds Newton iterations at each step (chapter 2).",
            "Not every implicit method is unconditionally stable, and one that is still has a period error.",
            "Stepping in time with M, C and K themselves is the choice when many modes take part, as in impact or wave "
            "propagation, or when nonlinearity changes the modes; for a few low modes, modal superposition is the "
            "alternative.",
            "Euler and RK4 are the didactic integrators of this chapter, not a recommendation for structural solvers.")),
    )),
), icon="fea")

ODE = ChapterDesign(7, OVERVIEW, (EULER, RUNGE_KUTTA, STABILITY, FEA_PAGE))
