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
