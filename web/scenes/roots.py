# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: roots.py
# ==============================================================================
"""
The "How it works" scenes of chapter 2, roots of equations (the model and its rules: model.py's docstring), on the
laboratory's equation f(x) = x³ − 2x − 5 (explorers.roots: cubic, cubic_slope, its root ROOT, its start START, the
fixed point's φ(x) = ∛(2x + 5)). Every iterate is computed by the course's core (numerical_fundamentals.roots), with the
laboratory's residual test. Texts: roots.json.

fixed, in four stages:
1. φ (GOLD) and the diagonal y = x (GREY): the root r (GREEN) is where they cross;
2. one cobweb step from x₀: up to φ, across to the diagonal, down to the axis at x₁ = φ(x₀);
3. three more steps (fixed_point_iteration), and the gaps |x_k − r| stacked over the axis, each shorter: near r, φ is
   flatter than the diagonal;
4. φ₂(x) = (x³ − 5)/2, the same equation rewritten, steeper than the diagonal at r (RED): two steps from a start near r
   push the guesses away.

newton, in four stages:
1. f (SLATE) and its tangent at x₀ (BLUE);
2. the tangent's foot on the axis is x₁; again from x₁ to x₂ (newton_iteration), with the rule under the plot;
3. the correct digits of each iterate as bars (the bench's look: floor(−log₁₀ |xₖ − r|), 0 to 15), no number written;
4. Newton's φ = x − f/f′ with the diagonal: flat at r, and the same iterates as a cobweb that reaches r in two turns.
"""
import math

from numerical_fundamentals import roots as core
from numerical_fundamentals.explorers.roots import LIMIT, ROOT, START, TOLERANCE, cubic, cubic_slope, phi_cbrt

from .model import Plot, axes, circle, fade, line, polyline, rect, steps, text, track

DIGITS_MOST = 15                              # the bench's digit bars: from 0 to this many correct digits

def correct_digits(x: float) -> int:
    """floor(−log₁₀ |x − r|), between 0 and DIGITS_MOST (the bench's digit bars)."""
    error = abs(x - ROOT)
    return DIGITS_MOST if error == 0 else min(max(math.floor(-math.log10(error)), 0), DIGITS_MOST)

def phi_steep(x: float) -> float:
    """Another rewriting of x³ − 2x − 5 = 0 as x = φ₂(x): φ₂(x) = (x³ − 5)/2, steeper than the diagonal near r."""
    return (x ** 3 - 5) / 2

def cobweb(p: Plot, iterates, floor: float):
    """The segments of the cobweb of `iterates` (math coordinates in p): for each step k, the vertical from (x_k, y)
    to (x_k, x_(k+1)) (y the floor for the first, the diagonal after) and the horizontal to (x_(k+1), x_(k+1))."""
    found = []
    for k, (x, following) in enumerate(zip(iterates, iterates[1:], strict=False)):
        start = floor if k == 0 else x
        found.append((p.at((x, start)), p.at((x, following))))
        found.append((p.at((x, following)), p.at((following, following))))
    return found

def drawn(segment, when: tuple[float, float], color, settled=None, width=2.0, opacity=1.0, clip=None):
    """A segment drawn from its first end to its second between when[0] and when[1], in `color`, then in `settled`
    from `settled[0]` (a time) on."""
    a, b = segment
    ink = color if settled is None else steps((when[0], color), (settled[0], settled[1]))
    return line(a, track((when[0], a), (when[1], b)), ink, width=width, opacity=opacity, clip=clip,
                during=(when[0], None))

# ------------------------------------------------------------------------------ fixed point
def fixed(say):
    p = Plot((104.0, 28.0, 272.0, 255.0), (0.0, 3.2), (0.0, 3.0))       # 85 px per unit on both axes: y = x at 45°
    floor = p.py(0.0)
    s2, s3, s4, end = 7.0, 14.0, 22.0, 32.0
    start = 0.6
    iterates = core.fixed_point_iteration(phi_cbrt, cubic, start, TOLERANCE, LIMIT)[:5]
    steep_start = 2.04
    steep = core.fixed_point_iteration(phi_steep, cubic, steep_start, TOLERANCE, 2)
    dim = track((s4, 1.0), (s4 + 0.8, 0.3))
    items = [*axes(p, ("x", "y"))]
    # 1: the diagonal, φ, and r where they cross
    items += [line(p.at((0.0, 0.0)), p.at((3.0, 3.0)), "GREY", width=1.5, opacity=fade(0.2, 0.9)),
              text((p.px(3.0) + 8, p.py(3.0) + 4), say.tag("diagonal"), color="GREY", opacity=fade(0.6, 1.2)),
              polyline(p.curve(phi_cbrt, 0.0, 3.2), "GOLD", width=2.5, opacity=fade(0.8, 1.6)),
              text((p.px(3.2) + 8, p.py(phi_cbrt(3.2))), say.tag("phi"), color="GOLD", opacity=fade(1.2, 1.8)),
              text((112.0, 48.0), say.tag("rule"), role="formula", opacity=fade(1.6, 2.4, s2, s2 + 0.6),
                   during=(0.0, s2 + 0.6))]
    # 2, 3: the cobweb from x₀, each step YELLOW while it is drawn, GOLD once the next stage starts
    segments = cobweb(p, iterates, 0.0)
    items += [circle((p.px(start), floor), 4.5, fill="GOLD", opacity=fade(s2 + 0.6, s2 + 1.0, s4, s4 + 0.8),
                     during=(s2 + 0.6, s4 + 0.8)),
              text((p.px(start), floor + 16), say.tag("x0"), color="GOLD", align="center",
                   opacity=fade(s2 + 0.6, s2 + 1.0, s4, s4 + 0.8), during=(s2 + 0.6, s4 + 0.8))]
    first = ((s2 + 1.4, s2 + 2.8), (s2 + 3.0, s2 + 4.4))
    for segment, when in zip(segments[:2], first, strict=False):
        items.append(drawn(segment, when, "YELLOW", (s3, "GOLD"), opacity=dim))
    dropped = s2 + 4.6
    x1 = iterates[1]
    items += [line(p.at((x1, x1)), track((dropped, p.at((x1, x1))), (dropped + 0.6, (p.px(x1), floor))), "GOLD", width=1.2,
                   dash=(3, 4), opacity=fade(dropped, dropped + 0.2, s4, s4 + 0.8), during=(dropped, s4 + 0.8)),
              text((p.px(x1), floor + 16), say.tag("x1"), color="GOLD", align="center",
                   opacity=fade(dropped + 0.6, dropped + 1.0, s4, s4 + 0.8), during=(dropped + 0.6, s4 + 0.8)),
              text((112.0, 48.0), say.tag("step"), role="formula", opacity=fade(s2 + 0.8, s2 + 1.4, s3, s3 + 0.6),
                   during=(s2 + 0.8, s3 + 0.6))]
    # 3: three more steps, and the gaps |x_k − r| stacked over the axis (YELLOW), one after each: shorter every turn
    shortened = [s3 + 0.3, s3 + 1.0]
    for k, segment in enumerate(segments[2:]):
        turn = s3 + 1.8 + 1.8 * (k // 2) + 0.7 * (k % 2)
        items.append(drawn(segment, (turn, turn + 0.6), "GOLD", opacity=dim))
        if k % 2:
            shortened.append(turn + 0.8)
    items.append(line(p.at((ROOT, ROOT)), (p.px(ROOT), floor), "GREEN", width=1.2, dash=(3, 4),
                      opacity=fade(s3 + 0.1, s3 + 0.4, s4, s4 + 0.6), during=(s3 + 0.1, s4 + 0.6)))
    for k, (t, x) in enumerate(zip(shortened, iterates[:4], strict=False)):
        height = floor - 10.0 * (k + 1)
        items.append(line((p.px(x), height), (p.px(ROOT), height), "YELLOW", width=4.0,
                          opacity=fade(t, t + 0.3, s4, s4 + 0.6), during=(t, s4 + 0.6)))
    # 4: φ₂, steeper than the diagonal at r, and two steps from a start near r
    items += [polyline(p.curve(phi_steep, 1.4, 2.4, 80), "RED", width=2.5, opacity=fade(s4 + 0.4, s4 + 1.2),
                       clip=p.box, during=(s4 + 0.4, None)),
              text((p.px(2.24) + 8, p.py(2.9)), say.tag("phi2"), color="RED", opacity=fade(s4 + 0.8, s4 + 1.4),
                   during=(s4 + 0.8, None)),
              text((112.0, 48.0), say.tag("iteration"), role="formula", opacity=fade(s3 + 0.8, s3 + 1.4, s4, s4 + 0.6),
                   during=(s3 + 0.8, s4 + 0.6)),
              text((112.0, 48.0), say.tag("steep"), role="formula", color="RED", opacity=fade(s4 + 0.8, s4 + 1.6),
                   during=(s4 + 0.8, None))]
    away = cobweb(p, steep, 0.0)
    begin = s4 + 1.8
    items += [circle((p.px(steep_start), floor), 4.5, fill="RED", opacity=fade(begin, begin + 0.4), during=(begin, None)),
              text((p.px(steep_start), floor + 16), say.tag("x0"), color="RED", align="center",
                   opacity=fade(begin, begin + 0.4), during=(begin, None))]
    for k, segment in enumerate(away):
        when = (begin + 0.6 + 1.6 * (k // 2) + 0.8 * (k % 2), begin + 1.3 + 1.6 * (k // 2) + 0.8 * (k % 2))
        items.append(drawn(segment, when, "RED", clip=p.box))
        if k % 2:
            x = steep[k // 2 + 1]
            items += [line(p.at((x, x)), (p.px(x), floor), "RED", width=1.2, dash=(3, 4),
                           opacity=fade(when[1], when[1] + 0.3), during=(when[1], None)),
                      text((p.px(x), floor + 16), say.tag(f"x{k // 2 + 1}"), color="RED", align="center",
                           opacity=fade(when[1] + 0.2, when[1] + 0.6), during=(when[1] + 0.2, None))]
    # r over everything: where φ crosses the diagonal
    items += [circle(p.at((ROOT, ROOT)), 5.5, fill="GREEN", stroke="BACKGROUND", width=2.0, opacity=fade(1.8, 2.4)),
              text((p.px(ROOT) - 22, p.py(ROOT) - 18), say.tag("r"), color="GREEN", align="center", opacity=fade(2.0, 2.6))]
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ Newton
def newton(say):
    p = Plot((56.0, 30.0, 236.0, 214.0), (1.75, 3.25), (-4.0, 18.0))     # f and its tangents
    q = Plot((56.0, 30.0, 236.0, 214.0), (1.75, 3.25), (1.8, 3.16))       # φ = x − f/f′ with the diagonal, same box
    axis = p.py(0.0)
    s2, s3, s4, end = 7.0, 15.0, 24.0, 34.0
    iterates = core.newton_iteration(cubic, cubic_slope, START, TOLERANCE, LIMIT)
    phi = core.newton_phi(cubic, cubic_slope)
    gone = (s4, s4 + 0.8)                                                 # the plot of f gives way to the plot of φ
    shown = (s4 + 0.8, s4 + 1.6)
    leaving = track((gone[0], 1.0), (gone[1], 0.0))
    items = [*axes(p, ("x", "y"), opacity=leaving, during=(0.0, gone[1]))]
    items += [polyline(p.curve(cubic, 1.75, 3.25, 80), "SLATE", width=2.5, opacity=fade(0.2, 1.0, *gone), clip=p.box,
                       during=(0.0, gone[1])),
              text((p.px(3.08) + 10, p.py(17.0)), say.tag("f"), color="SLATE", opacity=fade(0.6, 1.2, *gone),
                   during=(0.0, gone[1]))]
    # 1, 2: a tangent at x_k, its foot x_(k+1) on the axis
    times = ((1.0, 2.4), (s2 + 3.2, s2 + 4.4))
    for k, (start, grown) in enumerate(times):
        x, following = iterates[k], iterates[k + 1]
        slope, value = cubic_slope(x), cubic(x)
        here = p.at((x, value))
        ahead = p.at((x + 0.12, value + slope * 0.12))
        beyond = p.at((following - 0.08, -slope * 0.08))
        rising = (start - 0.8, start - 0.2)
        items += [line((p.px(x), axis), track((rising[0], (p.px(x), axis)), (rising[1], here)), "GREY", width=1.2,
                       dash=(3, 4), opacity=fade(rising[0], rising[0] + 0.2, *gone), during=(rising[0], gone[1])),
                  line(track((start, here), (grown, ahead)), track((start, here), (grown, beyond)), "BLUE", width=2.0,
                       clip=p.box, opacity=fade(start, start + 0.2, *gone), during=(start, gone[1])),
                  circle(here, 4.5, fill="WHITE", stroke="BACKGROUND", width=2.0,
                         opacity=fade(rising[1], rising[1] + 0.3, *gone), during=(rising[1], gone[1]))]
        if k == 0:
            items.append(text((p.px(x), axis + 16), say.tag("x0"), align="center", opacity=fade(0.4, 1.0, *gone),
                              during=(0.0, gone[1])))
        # 2: the foot glides down the tangent to the axis
        foot = (s2 + 0.6, s2 + 2.4) if k == 0 else (s2 + 4.8, s2 + 6.4)
        items += [circle(track((foot[0], here), (foot[1], (p.px(following), axis))), 5.0,
                         fill=steps((foot[0], "YELLOW"), (foot[1], "BLUE")),
                         opacity=fade(foot[0], foot[0] + 0.2, *gone), during=(foot[0], gone[1])),
                  text((p.px(following), axis + 16), say.tag(f"x{k + 1}"), color="BLUE", align="center",
                       opacity=fade(foot[1], foot[1] + 0.5, *gone), during=(foot[1], gone[1]))]
    items.append(text((240.0, 290.0), say.tag("rule"), role="formula", align="center", opacity=fade(s2 + 1.0, s2 + 1.8, *gone),
                      during=(s2 + 1.0, gone[1])))
    # 3: the correct digits of each iterate, one bar each (the bench's look), none written
    left, wide, gap, base, tall = 330.0, 14.0, 8.0, axis, 150.0
    items += [text((left + (len(iterates) * (wide + gap) - gap) / 2, 46.0), say.tag("digits"), role="word",
                   align="center", opacity=fade(s3 + 0.2, s3 + 0.8), during=(s3 + 0.2, None)),
              line((left - 4, base), (left + len(iterates) * (wide + gap) - gap + 4, base), "DARK_GREY", width=1.0,
                   opacity=fade(s3 + 0.2, s3 + 0.8), during=(s3 + 0.2, None))]
    for k, x in enumerate(iterates):
        height = max(2.0, tall * correct_digits(x) / DIGITS_MOST)
        rise = (s3 + 1.0 + 0.9 * k, s3 + 1.6 + 0.9 * k)
        corner = left + k * (wide + gap)
        items += [rect(track((rise[0], (corner, base)), (rise[1], (corner, base - height))),
                       track((rise[0], (wide, 0.0)), (rise[1], (wide, height))), fill="BLUE", fill_opacity=1.0,
                       during=(rise[0], None)),
                  text((corner + wide / 2, base + 16), say.tag(f"x{k}"), color="BLUE", align="center",
                       opacity=fade(rise[0], rise[0] + 0.4), during=(rise[0], None))]
    # 4: Newton's φ, flat at r, and the same iterates as a cobweb
    floor = q.py(q.ys[0])
    items += [*axes(q, ("x", "y"), opacity=fade(*shown), during=(shown[0], None)),
              line(q.at((1.8, 1.8)), q.at((3.16, 3.16)), "GREY", width=1.5, opacity=fade(*shown), during=(shown[0], None)),
              text((q.px(2.9) + 12, q.py(2.9) + 12), say.tag("diagonal"), color="GREY",
                   opacity=fade(*shown), during=(shown[0], None)),
              polyline(q.curve(phi, 1.75, 3.25, 80), "BLUE", width=2.5, opacity=fade(*shown), during=(shown[0], None)),
              text((q.px(3.25) + 8, q.py(phi(3.25))), say.tag("phi"), color="BLUE", opacity=fade(shown[1], shown[1] + 0.4),
                   during=(shown[1], None)),
              text((240.0, 290.0), say.tag("flat"), role="formula", align="center", opacity=fade(shown[1], shown[1] + 0.6),
                   during=(shown[1], None))]
    for k, segment in enumerate(cobweb(q, iterates[:4], q.ys[0])):
        when = (s4 + 2.4 + 0.8 * k, s4 + 3.1 + 0.8 * k)
        items.append(drawn(segment, when, "BLUE", width=1.8))
    items += [circle((q.px(START), floor), 4.5, fill="BLUE", opacity=fade(s4 + 2.0, s4 + 2.4), during=(s4 + 2.0, None)),
              line(q.at((ROOT - 0.3, ROOT)), q.at((ROOT + 0.3, ROOT)), "YELLOW", width=3.0,
                   opacity=fade(s4 + 6.4, s4 + 7.0), during=(s4 + 6.4, None)),
              circle(q.at((ROOT, ROOT)), 5.5, fill="GREEN", stroke="BACKGROUND", width=2.0, opacity=fade(*shown),
                     during=(shown[0], None)),
              text((q.px(ROOT) - 10, q.py(ROOT) - 20), say.tag("r"), color="GREEN", align="center", opacity=fade(*shown),
                   during=(shown[0], None))]
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"fixed": fixed, "newton": newton}
