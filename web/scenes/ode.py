# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: ode.py
# ==============================================================================
"""
The "How it works" scenes of chapter 6, ordinary differential equations (the model and its rules: model.py's
docstring). Every state is computed by the course's core (numerical_fundamentals.ode: euler, euler_step,
runge_kutta4_step) on the laboratory's test equation y' = −λ y, y(0) = 1; the reference is its exact solution e^(−λt).
Texts: ode.json.

euler (λ = 1, h = ½), in four stages:
1. the slope the equation gives at every state (a few short ticks of the field F(t, y) = −λ y) and the arrow of the
   slope at (t₀, y₀), over the exact solution;
2. one step: the segment of that slope over the width h, its end y₁ = y₀ + h F(t₀, y₀) gliding along it;
3. three more steps, each from the state just computed with the slope there; then what separates each computed value
   from the solution at its instant;
4. λ = 4 and h = 2/3 (h·λ = 8/3, a step of the laboratory's ladder): every step overshoots zero and the size grows (a new
   scale, the picture before it fading out).

rk4 (the same equation, ONE step of h = 1, the laboratory's widest: its four states stand apart), in four stages:
1. k₁, the slope at (t₀, y₀);
2. half a step along k₁ to a predicted state, its slope k₂; half a step along k₂ from (t₀, y₀), its slope k₃;
3. a whole step along k₃, its slope k₄ at a state ringed: the predictions lie off the solution;
4. the step along (k₁ + 2k₂ + 2k₃ + k₄)/6 lands y₁ on the solution (the predicted states dimmed).
"""
import math

from numerical_fundamentals import ode as core

from .model import Plot, axes, circle, fade, line, mark, polyline, steps, text, track

ARROW = 54.0                         # px: the length of a slope's arrow
HEAD = 5.0                           # px: the half-width of its head
FORMULA_AT = (240.0, 296.0)          # the stage's formula, under the plot

def decay(rate: float):
    """The laboratory's test equation y' = F(t, y) = −λ y."""
    def F(t, y):
        return -rate * y
    return F

def exact(rate: float):
    """Its solution through y(0) = 1."""
    return lambda t: math.exp(-rate * t)

def toward(start, end, length: float) -> tuple[float, float]:
    """The point `length` px from `start` toward `end` (px points)."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    size = math.hypot(dx, dy)
    return (start[0] + dx / size * length, start[1] + dy / size * length)

def slope_tip(plot: Plot, state, slope: float, length: float = ARROW) -> tuple[float, float]:
    """The end of an arrow of `length` px from `state` (math) along `slope` (dy/dt), drawn in the plot's px."""
    t, y = state
    return toward(plot.at(state), plot.at((t + 1.0, y + slope)), length)

def arrow(start, tip, color, width=2.0, opacity=1.0, during=None) -> list:
    """A slope's arrow from `start` to `tip` (px): a segment and a triangle at its tip."""
    angle = math.atan2(tip[1] - start[1], tip[0] - start[0])
    base = toward(tip, start, HEAD)
    return [line(start, base, color, width=width, opacity=opacity, during=during),
            mark(tip, "triangle", HEAD, fill=color, angle=angle, opacity=opacity, during=during)]

def held(out: float, gone: float):
    """Fully seen from the start, fading out from `out` to `gone`."""
    return track((0.0, 1.0), (out, 1.0), (gone, 0.0))

def state_dot(centre, fill, opacity=1.0, during=None, radius=5.0):
    return circle(centre, radius, fill=fill, stroke="BACKGROUND", width=2.0, opacity=opacity, during=during)

def formulas(say, changes, end) -> list:
    """The stage's formula under the plot: (start, name) pairs, each fading in at its start and out at the next."""
    found = []
    for (start, name), (out, _) in zip(changes, changes[1:] + [(end, None)], strict=False):
        last = out >= end
        found.append(text(FORMULA_AT, say.tag(name), role="formula", align="center",
                          opacity=fade(start, start + 0.6) if last else fade(start, start + 0.6, out, out + 0.4),
                          during=(start, None if last else out + 0.4)))
    return found

# ------------------------------------------------------------------------------ euler
EULER_PLOT = Plot((56.0, 30.0, 372.0, 214.0), (-0.1, 2.2), (0.0, 1.12))
EULER_RATE, EULER_STEPS, EULER_END = 1.0, 4, 2.0               # h = ½
UNSTABLE_RATE, UNSTABLE_STEPS, UNSTABLE_END = 4.0, 3, 2.0      # h = 2/3: h·λ = 8/3 > 2
UNSTABLE_PLOT = Plot((56.0, 30.0, 372.0, 214.0), (-0.1, 2.2), (-5.2, 3.3))
FIELD_T = (0.5, 1.0, 1.5, 2.0)                                 # where stage 1 draws the slope field
FIELD_Y = (0.2, 0.45, 0.7, 0.95)
FIELD_TICK = 22.0                                              # px: a tick of the field
FIELD_CLEAR = 0.1                                              # how far from the solution a tick stays

def euler(say):
    p, f = EULER_PLOT, exact(EULER_RATE)
    s2, s3, s4, end = 6.0, 13.0, 23.0, 33.0
    floor = p.py(0.0)
    solution, _ = core.euler(decay(EULER_RATE), 0.0, EULER_END, 1.0, EULER_STEPS)
    states = [(float(t), float(y)) for t, y in solution]
    leave = (s4, s4 + 0.6)                                     # the first picture leaves as stage 4 starts
    items = [*axes(p, (say.tag("t"), say.tag("y")), opacity=held(*leave), during=(0.0, leave[1]))]
    # 1: the slope field, then the exact solution and the slope's arrow at (t0, y0)
    F = decay(EULER_RATE)
    for t in FIELD_T:
        for y in FIELD_Y:
            if abs(y - f(t)) < FIELD_CLEAR:                    # a tick that would cross the solution is left out
                continue
            centre = p.at((t, y))
            ahead = slope_tip(p, (t, y), F(t, y), FIELD_TICK / 2)
            behind = (2 * centre[0] - ahead[0], 2 * centre[1] - ahead[1])
            items.append(line(behind, ahead, "GREY", width=1.5, opacity=fade(0.2, 1.0, s2, s2 + 0.8, high=0.55),
                              during=(0.0, s2 + 0.8)))
    items += [polyline(p.curve(f, 0.0, EULER_END), "SLATE", width=2.5, opacity=fade(0.6, 1.4, *leave), during=(0.0, leave[1])),
              text((p.px(EULER_END) + 8, p.py(f(EULER_END)) - 4), say.tag("exact"), color="SLATE",
                   opacity=fade(1.0, 1.6, *leave), during=(1.0, leave[1]))]
    t0, y0 = states[0]
    first_tip = slope_tip(p, (t0, y0), F(t0, y0))
    items += arrow(p.at((t0, y0)), first_tip, steps((0.0, "YELLOW"), (s2, "GOLD")), opacity=fade(2.2, 2.8, s2 + 2.4, s2 + 3.0),
                   during=(2.2, s2 + 3.0))
    items.append(text((first_tip[0] + 6, first_tip[1] - 14), say.tag("slope"), color="YELLOW",
                      opacity=fade(2.8, 3.4, s2, s2 + 0.6), during=(2.8, s2 + 0.6)))
    # 2, 3: the steps; each new state's arrow first (YELLOW), then the segment over h, its end gliding along it
    starts = [s2 + 1.4] + [s3 + 0.6 + 2.4 * k for k in range(EULER_STEPS - 1)]
    for k, ((ta, ya), (tb, yb)) in enumerate(zip(states, states[1:], strict=False)):
        go = starts[k]
        a, b = p.at((ta, ya)), p.at((tb, yb))
        if k:                                                  # the slope at the state just computed
            tip = slope_tip(p, (ta, ya), F(ta, ya))
            items += arrow(a, tip, "YELLOW", opacity=fade(go - 0.6, go - 0.2, go + 1.0, go + 1.4), during=(go - 0.6, go + 1.4))
        glide = (go, go + 1.6)
        moving = track((glide[0], a), (glide[1], b), mode="linear")
        items += [line(a, moving, "GOLD", width=2.5, opacity=held(*leave), during=(glide[0], leave[1])),
                  state_dot(moving, steps((0.0, "YELLOW"), (glide[1], "GOLD")), opacity=held(*leave),
                            during=(glide[0], leave[1]))]
    items.append(state_dot(p.at((t0, y0)), "WHITE", opacity=fade(1.6, 2.2, *leave), during=(1.6, leave[1])))
    # the instants under the axis, the width h, the names of y0 and y1
    for k, (t, _) in enumerate(states):
        shown = 1.6 if k == 0 else starts[k - 1] + 1.6
        items.append(text((p.px(t), floor + 16), say.tag(f"t{k}"), color="GREY", align="center",
                          opacity=fade(shown, shown + 0.6, *leave), during=(shown, leave[1])))
    h_start, h_end = p.px(states[0][0]), p.px(states[1][0])
    brace = floor + 30
    items += [line((h_start, brace), (h_end, brace), "GOLD", width=1.5, opacity=fade(s2 + 0.4, s2 + 1.0, *leave),
                   during=(s2 + 0.4, leave[1])),
              line((h_start, brace - 5), (h_start, brace + 5), "GOLD", width=1.5, opacity=fade(s2 + 0.4, s2 + 1.0, *leave),
                   during=(s2 + 0.4, leave[1])),
              line((h_end, brace - 5), (h_end, brace + 5), "GOLD", width=1.5, opacity=fade(s2 + 0.4, s2 + 1.0, *leave),
                   during=(s2 + 0.4, leave[1])),
              text(((h_start + h_end) / 2, floor + 16), say.tag("h"), color="GOLD", align="center",
                   opacity=fade(s2 + 0.6, s2 + 1.2, *leave), during=(s2 + 0.6, leave[1])),
              text((p.px(t0) + 12, p.py(y0) - 16), say.tag("y0"), opacity=fade(1.8, 2.4, *leave), during=(1.8, leave[1]))]
    t1, y1 = states[1]
    items.append(text((p.px(t1) - 9, p.py(y1) + 15), say.tag("y1"), color="GOLD", align="right",
                      opacity=fade(s2 + 3.0, s2 + 3.6, *leave), during=(s2 + 3.0, leave[1])))
    # 3: what separates each computed value from the solution at its instant
    gaps = (s3 + 0.6 + 2.4 * (EULER_STEPS - 1) + 0.4, s3 + 0.6 + 2.4 * (EULER_STEPS - 1) + 1.2)
    for t, y in states[1:]:
        items.append(line(p.at((t, y)), p.at((t, f(t))), "YELLOW", width=3.0, opacity=fade(*gaps, *leave),
                          during=(gaps[0], leave[1])))
    # 4: a new scale, λ = 4 and h = 2/3: each step overshoots zero and the size grows
    q = UNSTABLE_PLOT
    g = exact(UNSTABLE_RATE)
    unstable, _ = core.euler(decay(UNSTABLE_RATE), 0.0, UNSTABLE_END, 1.0, UNSTABLE_STEPS)
    rising = [(float(t), float(y)) for t, y in unstable]
    come = (s4 + 0.4, s4 + 1.0)
    items += [*axes(q, (say.tag("t"), say.tag("y")), opacity=fade(*come), during=(come[0], None)),
              polyline(q.curve(g, 0.0, UNSTABLE_END), "SLATE", width=2.5, opacity=fade(come[0] + 0.3, come[1] + 0.3),
                       during=(come[0] + 0.3, None)),
              text((q.px(0.0) + 14, 44.0), say.tag("unstable"), color="RED", opacity=fade(s4 + 1.2, s4 + 1.8),
                   during=(s4 + 1.2, None))]
    for k, ((ta, ya), (tb, yb)) in enumerate(zip(rising, rising[1:], strict=False)):
        go = s4 + 1.6 + 2.2 * k
        a, b = q.at((ta, ya)), q.at((tb, yb))
        moving = track((go, a), (go + 1.4, b), mode="linear")
        items += [line(a, moving, "RED", width=2.5, during=(go, None)),
                  state_dot(moving, steps((0.0, "YELLOW"), (go + 1.4, "RED")), during=(go, None))]
    items.append(state_dot(q.at(rising[0]), "WHITE", opacity=fade(*come), during=(come[0], None)))
    # the formula of each stage
    items += formulas(say, [(0.4, "equation"), (s2 + 0.2, "step"), (s3 + 0.2, "steps"), (s4 + 0.2, "factor")], end)
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ rk4
RK4_PLOT = Plot((62.0, 30.0, 350.0, 214.0), (-0.06, 1.2), (0.1, 1.08))
RK4_RATE, RK4_H = 1.0, 1.0                                   # one step of the laboratory's widest h: the four states apart
RK4_CURVE_END = 1.1

def rk4(say):
    p, f = RK4_PLOT, exact(RK4_RATE)
    s2, s3, s4, end = 6.0, 15.0, 22.0, 31.0
    floor = p.py(RK4_PLOT.ys[0])
    F = decay(RK4_RATE)
    t0, y0 = 0.0, 1.0
    y1, evaluated = core.runge_kutta4_step(F, t0, y0, RK4_H)
    (_, _, k1), (tm, ym2, k2), (_, ym3, k3), (tn, yn4, k4) = evaluated
    S0, P2, P3, P4, Y1 = p.at((t0, y0)), p.at((tm, ym2)), p.at((tm, ym3)), p.at((tn, yn4)), p.at((tn, float(y1)))
    dim = 0.35                                               # what stage 4 keeps in the back
    items = [*axes(p, (say.tag("t"), say.tag("y"))),
             polyline(p.curve(f, t0, RK4_CURVE_END), "SLATE", width=2.5, opacity=fade(0.2, 1.0)),
             text((p.px(RK4_CURVE_END) + 6, p.py(f(RK4_CURVE_END)) - 16), say.tag("exact"), color="SLATE",
                  opacity=fade(0.6, 1.2))]
    for t, name in ((t0, "t0"), (tm, "half"), (tn, "full")):
        items.append(text((p.px(t), floor + 16), say.tag(name), color="GREY", align="center",
                          opacity=fade(0.4, 1.0) if t == t0 else fade(s2 + 0.4, s2 + 1.0) if t == tm else fade(s3 + 0.4, s3 + 1.0),
                          during=(0.4 if t == t0 else s2 + 0.4 if t == tm else s3 + 0.4, None)))
    # the walks from (t0, y0) to each predicted state: along k1 for h/2, along k2 for h/2, along k3 for h
    walks = ((P2, s2 + 0.6, s2 + 4.4), (P3, s2 + 4.4, s3), (P4, s3 + 0.6, s4))
    for target, go, settle in walks:
        moving = track((go, S0), (go + 1.6, target), mode="linear")
        items += [line(S0, moving, steps((0.0, "YELLOW"), (settle, "BLUE")), width=1.5, dash=(5, 4),
                       opacity=track((go, 1.0), (s4, 1.0), (s4 + 0.8, dim)), during=(go, None)),
                  circle(moving, 5.0, stroke=steps((0.0, "YELLOW"), (go + 1.6, "BLUE")), width=2.0,
                         opacity=track((go, 1.0), (s4, 1.0), (s4 + 0.8, dim)), during=(go, None))]
    # the four slopes, each an arrow from the state where F was evaluated, with its name
    slopes = ((S0, (t0, y0), k1, 2.0, s2, "k1", (-14, 14)), (P2, (tm, ym2), k2, s2 + 2.4, s2 + 6.2, "k2", (2, 16)),
              (P3, (tm, ym3), k3, s2 + 6.2, s3, "k3", (2, -16)), (P4, (tn, yn4), k4, s3 + 2.4, s4, "k4", (-8, -17)))
    for start, state, k, go, settle, name, (dx, dy) in slopes:
        tip = slope_tip(p, state, float(k))
        items += arrow(start, tip, steps((0.0, "YELLOW"), (settle, "BLUE")),
                       opacity=track((go, 0.0), (go + 0.6, 1.0), (s4, 1.0), (s4 + 0.8, dim)), during=(go, None))
        items.append(text((tip[0] + dx, tip[1] + dy), say.tag(name), color=steps((0.0, "YELLOW"), (settle, "BLUE")),
                          align="center", opacity=fade(go + 0.4, go + 1.0), during=(go + 0.4, None)))
    # 3: the last prediction ringed, off the solution
    items.append(circle(P4, 11.0, stroke="YELLOW", width=2.0, opacity=fade(s3 + 2.6, s3 + 3.2, s4, s4 + 0.8),
                        during=(s3 + 2.6, s4 + 0.8)))
    # 4: the step along the weighted slope; y1 on the solution
    glide = (s4 + 1.0, s4 + 3.0)
    moving = track((glide[0], S0), (glide[1], Y1), mode="linear")
    items += [line(S0, moving, "BLUE", width=3.0, during=(glide[0], None)),
              state_dot(moving, steps((0.0, "YELLOW"), (glide[1], "BLUE")), radius=6.0, during=(glide[0], None)),
              text((Y1[0] + 2, Y1[1] - 22), say.tag("y1"), color="BLUE", align="center",
                   opacity=fade(glide[1] + 0.2, glide[1] + 0.8), during=(glide[1] + 0.2, None)),
              state_dot(S0, "WHITE", opacity=fade(0.8, 1.4)),
              text((S0[0] + 12, S0[1] - 16), say.tag("y0"), opacity=fade(1.0, 1.6))]
    items += formulas(say, [(0.4, "formula_k1"), (s2 + 2.4, "formula_k2"), (s2 + 6.2, "formula_k3"), (s3 + 2.4, "formula_k4"),
                           (s4 + 0.6, "formula_step")], end)
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"euler": euler, "rk4": rk4}
