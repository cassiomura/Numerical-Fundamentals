# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: interpolation.py
# ==============================================================================
"""
The "How it works" scenes of chapter 4, interpolation (the model and its rules: model.py's docstring). Every place is
computed by the course's core (numerical_fundamentals.interpolation: the nodes, Lagrange's basis and polynomial, the
straight pieces, the cubic Hermite pieces) on the laboratory's own function, Runge's f(x) = 1/(1 + 25x²) on [−1, 1]
with its slope f′ (explorers.interpolation). Texts: interpolation.json.

polynomial, in five stages: three nodes and the one degree-2 polynomial through them; Lagrange's L₀, L₁, L₂, each 1 at
its own node and 0 at the others; the L scaled by f(xᵢ) and summed into p, the gap to f shaded; 3, 5, 7, 9 equally
spaced nodes, p swinging near the ends; the nine nodes gliding along f to Chebyshev's, p by steps.
linear, in four stages: five nodes joined by straight pieces; one node moved along f, only its two pieces change; the
corner at the peak; 5 → 9 nodes, the gap to f shrinking.
hermite, in four stages: values and slopes at five nodes; one cubic piece through two values with two slopes; every
piece, smooth at the joins beside the straight pieces' corner; the data each node carries, f and f′.
"""
import math

from numerical_fundamentals import interpolation as core
from numerical_fundamentals.explorers.interpolation import runge, runge_slope

from .model import Plot, axes, circle, fade, line, polygon, polyline, steps, text, track

SAMPLES = 128                                # points of a drawn curve
TICK = 17.0                                  # px: half the length of a slope tick (the lab's 34 px tangent)
FORMULA_Y = 292.0                            # px: the formula's line, under the plot

def dot(centre, opacity, during=None, fill="WHITE"):
    """A node: the lab's white point with a dark rim."""
    return circle(centre, 4.5, fill=fill, stroke="BACKGROUND", width=2.0, opacity=opacity, during=during)

def lagrange_curve(nodes):
    """The degree n − 1 polynomial through f at `nodes` (Lagrange's form, in barycentric form), as math points."""
    values = [runge(x) for x in nodes]
    weights = core.barycentric_weights(nodes)
    return [(x, core.barycentric(nodes, weights, values, x)) for x in (-1.0 + 2.0 * k / SAMPLES for k in range(SAMPLES + 1))]

def linear_curve(nodes):
    """The straight pieces through f at `nodes`: the nodes themselves (a piece is straight between two of them)."""
    return [(x, core.piecewise_linear(nodes, [runge(x) for x in nodes], x)) for x in nodes]

def hermite_curve(nodes, a=-1.0, b=1.0, count=SAMPLES):
    """The cubic Hermite pieces through f and f′ at `nodes`, sampled on [a, b], as math points."""
    values, slopes = [runge(x) for x in nodes], [runge_slope(x) for x in nodes]
    return [(x, core.piecewise_hermite(nodes, values, slopes, x)) for x in (a + (b - a) * k / count for k in range(count + 1))]

def gap(plot, curve):
    """The region between f and a curve given as math points (its x ascending): f forward, the curve backward."""
    xs = [x for x, _ in curve]
    dense = [-1.0 + 2.0 * k / SAMPLES for k in range(SAMPLES + 1)]
    upper = [(x, runge(x)) for x in dense]
    lower = [(x, core.piecewise_linear(xs, [y for _, y in curve], x)) for x in reversed(dense)]
    return plot.points(upper + lower)

def tail_tag(say, plot, opacity):
    """f's name above its left tail, clear of the pieces (they run under it there)."""
    return text((plot.px(-0.75), plot.py(runge(-0.75)) - 20), say.tag("f"), color="SLATE", align="center", opacity=opacity)

def tick(plot, x, slope, half=TICK):
    """A slope tick: the tangent of f at x, `half` px on each side of the node, measured on screen."""
    sx = plot.px(1.0) - plot.px(0.0)
    sy = plot.py(0.0) - plot.py(1.0)
    dx, dy = sx, -slope * sy
    length = math.hypot(dx, dy)
    cx, cy = plot.at((x, runge(x)))
    return (cx - dx / length * half, cy - dy / length * half), (cx + dx / length * half, cy + dy / length * half)

# ------------------------------------------------------------------------------ the interpolating polynomial
def polynomial(say):
    p = Plot((52.0, 28.0, 376.0, 232.0), (-1.12, 1.12), (-1.05, 1.3))
    s2, s3, s4, s5, end = 6.5, 15.0, 23.5, 31.0, 39.0
    floor = p.py(0.0)
    three = core.equally_spaced_nodes(3)
    items = [*axes(p, ("x", "y"))]
    # 3: the gap between p and f, under everything
    p3 = lagrange_curve(three)
    items.append(polygon(gap(p, p3), "BLUE", fill_opacity=0.2, opacity=fade(s3 + 4.0, s3 + 4.8, s4, s4 + 0.6),
                         during=(s3 + 4.0, s4 + 0.6)))
    # 2, 3: Lagrange's basis, each in its turn, then scaled by f(x_i)
    scaled = (s3 + 0.4, 0.25)                                            # the first step, the time between steps
    for i, xi in enumerate(three):
        turn = s2 + 0.6 + 2.6 * i
        grid = [-1.0 + 2.0 * k / SAMPLES for k in range(SAMPLES + 1)]
        basis = [(x, core.lagrange_basis(three, i, x)) for x in grid]
        keys = [(0.0, p.points(basis))]
        for k in range(1, 9):
            c = 1.0 + (runge(xi) - 1.0) * k / 8
            keys.append((scaled[0] + scaled[1] * k, p.points([(x, c * y) for x, y in basis])))
        items.append(polyline(steps(*keys), steps((0.0, "YELLOW"), (turn + 2.2, "BLUE")), width=2.0, dash=(6, 4),
                              opacity=fade(turn, turn + 0.6, s3 + 2.6, s3 + 3.4), during=(turn, s3 + 3.4)))
        marked = (turn + 0.4, turn + 2.2)
        items.append(circle(p.at((xi, 1.0)), 8.0, stroke="YELLOW", width=2.0, opacity=fade(marked[0], marked[0] + 0.4),
                            during=marked))
        for j, xj in enumerate(three):
            if j != i:
                items.append(circle(p.at((xj, 0.0)), 4.0, fill="YELLOW", opacity=fade(marked[0], marked[0] + 0.4),
                                    during=marked))
        items.append(text((p.px(xi), p.py(1.0) - 18), say.tag(f"L{i}"), align="center",
                          opacity=fade(turn + 0.3, turn + 0.9, s3, s3 + 0.4), during=(turn + 0.3, s3 + 0.4)))
    # the function, dimmed while the basis is shown
    items += [polyline(p.curve(runge, -1.0, 1.0, SAMPLES), "SLATE", width=2.5,
                       opacity=track((0.2, 0.0), (1.0, 1.0), (s2 + 0.2, 1.0), (s2 + 0.8, 0.3), (s3 + 0.2, 0.3), (s3 + 0.8, 1.0))),
              text((p.px(-0.17) - 10, p.py(runge(-0.17))), say.tag("f"), color="SLATE", align="right",
                   opacity=track((0.6, 0.0), (1.2, 1.0), (s2 + 0.2, 1.0), (s2 + 0.8, 0.3), (s3 + 0.2, 0.3), (s3 + 0.8, 1.0),
                                 (s5, 1.0), (s5 + 0.4, 0.0)), during=(0.0, s5 + 0.4)),
              text((p.px(-0.1) - 14, p.py(1.0)), say.tag("f"), color="SLATE", align="right", opacity=fade(s5 + 0.4, s5 + 1.0),
                   during=(s5 + 0.4, None))]
    # 3, 4, 5: p, by steps: 3 nodes, 5, 7, 9 equally spaced, then the nine gliding to Chebyshev's
    counts = {3: s4, 5: s4 + 0.6, 7: s4 + 1.8, 9: s4 + 3.0}
    uniform = core.equally_spaced_nodes(9)
    chebyshev = core.chebyshev_lobatto_nodes(9)
    glide = [(s5 + 0.6 + 0.3 * k, [u + (c - u) * k / 12 for u, c in zip(uniform, chebyshev, strict=True)]) for k in range(13)]
    curves = [(s3, p.points(p3))]
    curves += [(counts[n], p.points(lagrange_curve(core.equally_spaced_nodes(n)))) for n in (5, 7, 9)]
    curves += [(t, p.points(lagrange_curve(nodes))) for t, nodes in glide[1:]]
    items.append(polyline(steps(*curves), "BLUE", width=2.5, opacity=fade(s3 + 2.8, s3 + 3.6), clip=p.box,
                          during=(s3 + 2.8, None)))
    nine = lagrange_curve(uniform)
    low = min(nine, key=lambda point: point[1])
    for at, align, shown, gone in (((p.px(0.5), p.py(core.lagrange(three, [runge(x) for x in three], 0.5)) - 18), "center", s3 + 3.2, s4),
                                   ((p.px(low[0]) - 16, p.py(low[1])), "right", s4 + 3.0, s5),
                                   ((p.px(0.5) + 12, p.py(runge(0.5)) - 6), "left", glide[-1][0] + 0.2, None)):
        items.append(text(at, say.tag("p"), color="BLUE", align=align,
                          opacity=fade(shown, shown + 0.6, gone, None if gone is None else gone + 0.5),
                          during=(shown, None if gone is None else gone + 0.5)))
    # 4: where the nine equally spaced nodes swing
    for x, y in (low, (-low[0], low[1])):
        items.append(circle(p.at((x, y)), 11.0, stroke="YELLOW", width=2.0, opacity=fade(s4 + 3.6, s4 + 4.2, s5, s5 + 0.4),
                            during=(s4 + 3.6, s5 + 0.4)))
    # the nodes: three, then 5, 7, 9, the nine gliding along f
    items += [dot(p.at((x, runge(x))), fade(1.2, 1.8), during=(0.0, counts[5])) for x in three]
    for n, nxt in ((5, 7), (7, 9)):
        items += [dot(p.at((x, runge(x))), 1.0, during=(counts[n], counts[nxt])) for x in core.equally_spaced_nodes(n)]
    for k in range(9):
        path = track(*((t, p.at((nodes[k], runge(nodes[k])))) for t, nodes in glide), mode="linear")
        items.append(dot(path, 1.0, during=(counts[9], None)))
    for i, x in enumerate(three):
        items.append(text((p.px(x), floor + 16), say.tag(f"x{i}"), align="center", opacity=fade(1.6, 2.2, s4, s4 + 0.5),
                          during=(1.6, s4 + 0.5)))
    # the formulas, one at a time
    for name, shown, gone in (("conditions", 2.0, s2), ("basis", s2 + 0.6, s3), ("sum", s3 + 0.6, s4),
                              ("uniform", s4 + 3.4, s5), ("chebyshev", s5 + 0.6, None)):
        items.append(text((240.0, FORMULA_Y), say.tag(name), role="formula", align="center",
                          opacity=fade(shown, shown + 0.6, gone, None if gone is None else gone + 0.5),
                          during=(shown, None if gone is None else gone + 0.5)))
    return say.scene(end, (0.0, s2, s3, s4, s5), items)

# ------------------------------------------------------------------------------ piecewise lines
PIECES = Plot((52.0, 40.0, 376.0, 196.0), (-1.12, 1.12), (0.0, 1.25))

def linear(say):
    p = PIECES
    s2, s3, s4, end = 7.0, 15.0, 23.0, 31.0
    five = core.equally_spaced_nodes(5)
    nine = core.equally_spaced_nodes(9)
    moved, to = 3, 0.2                                             # stage 2: the node at ½ slides along f to 0.2
    out = [(s2 + 0.8 + 0.2 * k, five[moved] + (to - five[moved]) * k / 10) for k in range(11)]
    back = [(s3 + 0.2 + 0.1 * k, to + (five[moved] - to) * k / 10) for k in range(11)]
    slide = track(*((t, p.at((x, runge(x)))) for t, x in [(0.0, five[moved])] + out + back), mode="linear")
    items = [*axes(p, ("x", "y"))]
    # 4: the gap to f, five nodes then nine
    items.append(polygon(steps((0.0, gap(p, linear_curve(five))), (s4 + 3.0, gap(p, linear_curve(nine)))), "GOLD",
                         fill_opacity=0.22, opacity=fade(s4 + 0.4, s4 + 1.2), during=(s4 + 0.4, None)))
    # 2: the old pieces beside the moved node, left behind
    for k in (moved - 1, moved):
        items.append(line(p.at((five[k], runge(five[k]))), p.at((five[k + 1], runge(five[k + 1]))), "GREY", width=1.5,
                          dash=(4, 4), opacity=fade(s2 + 0.8, s2 + 1.4, s3 + 0.2, s3 + 1.2), during=(s2 + 0.8, s3 + 1.2)))
    items += [polyline(p.curve(runge, -1.0, 1.0, SAMPLES), "SLATE", width=2.5, opacity=fade(0.2, 1.0)),
              tail_tag(say, p, fade(0.6, 1.2))]
    # 1: each piece drawn from its left node to its right one; 2: the two beside the moved node follow it
    for k in range(4):
        grow = (2.2 + 0.7 * k, 2.8 + 0.7 * k)
        a, b = p.at((five[k], runge(five[k]))), p.at((five[k + 1], runge(five[k + 1])))
        start = slide if k == moved else a
        finish = slide if k + 1 == moved else track((grow[0], a), (grow[1], b))
        if k == moved - 1:
            finish = track((grow[0], a), (grow[1], b), *((t, slide.at(t)) for t in slide.times if t > grow[1]), mode="linear")
        hue = steps((0.0, "GOLD"), (s2 + 0.4, "YELLOW"), (s3 + 1.2, "GOLD")) if k in (moved - 1, moved) else "GOLD"
        items.append(line(start, finish, hue, width=2.5, opacity=fade(grow[0], grow[0] + 0.2, s4 + 3.0, s4 + 3.0),
                          during=(grow[0], s4 + 3.0)))
    items.append(polyline(p.points(linear_curve(nine)), "GOLD", width=2.5, during=(s4 + 3.0, None)))
    # 3: the corner at the peak, the left piece's slope carried past it
    peak = p.at((0.0, 1.0))
    rise = (1.0 - runge(-0.5)) / 0.5
    items += [line(peak, p.at((0.12, 1.0 + 0.12 * rise)), "GREY", width=1.5, dash=(4, 4), opacity=fade(s3 + 2.0, s3 + 2.6, s4, s4 + 0.4),
                   during=(s3 + 2.0, s4 + 0.4)),
              circle(peak, 12.0, stroke="YELLOW", width=2.0, opacity=fade(s3 + 1.6, s3 + 2.2, s4, s4 + 0.4), during=(s3 + 1.6, s4 + 0.4)),
              text((peak[0] - 20, peak[1] - 16), say.tag("corner"), color="YELLOW", align="right",
                   opacity=fade(s3 + 2.4, s3 + 3.0, s4, s4 + 0.4), during=(s3 + 2.4, s4 + 0.4))]
    # the nodes: five (one slides in stage 2), then nine
    for k, x in enumerate(five):
        centre = slide if k == moved else p.at((x, runge(x)))
        fill = steps((0.0, "WHITE"), (s2 + 0.4, "YELLOW"), (s3 + 1.2, "WHITE")) if k == moved else "WHITE"
        items.append(dot(centre, fade(1.2, 1.8), fill=fill))
    for x in nine[1::2]:
        items.append(dot(p.at((x, runge(x))), fade(s4 + 3.0, s4 + 3.4), fill=steps((0.0, "YELLOW"), (s4 + 4.4, "WHITE")),
                         during=(s4 + 3.0, None)))
    items.append(text((240.0, FORMULA_Y), say.tag("shorter"), role="formula", align="center", opacity=fade(s4 + 3.6, s4 + 4.2),
                      during=(s4 + 3.6, None)))
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ cubic Hermite
def hermite(say):
    p = PIECES
    s2, s3, s4, end = 7.0, 15.0, 23.0, 31.0
    floor = p.py(0.0)
    five = core.equally_spaced_nodes(5)
    piece = (2, 3)                                                   # stage 2: the piece from 0 to ½
    a, b = five[piece[0]], five[piece[1]]
    items = [*axes(p, ("x", "y"))]
    # 3: the straight pieces beside, their corner at the peak
    items.append(polyline(p.points(linear_curve(five)), "GREY", width=2.0, dash=(6, 4),
                          opacity=fade(s3 + 2.4, s3 + 3.0, s4, s4 + 0.6), during=(s3 + 2.4, s4 + 0.6)))
    items += [polyline(p.curve(runge, -1.0, 1.0, SAMPLES), "SLATE", width=2.5, opacity=fade(0.2, 1.0)),
              tail_tag(say, p, fade(0.6, 1.2))]
    # 2: one piece, drawn from its left node to its right one by computed points; 3: every piece
    drawn = [(s2 + 0.8 + 0.2 * k, p.points(hermite_curve(five, a, a + (b - a) * k / 12, 4 * k))) for k in range(1, 13)]
    items.append(polyline(steps(*drawn), steps((0.0, "YELLOW"), (s2 + 4.6, "GREEN")), width=3.0,
                          opacity=fade(s2 + 0.8, s2 + 1.0, s3 + 1.0, s3 + 1.0), during=(s2 + 0.8, s3 + 1.0)))
    items.append(polyline(p.points(hermite_curve(five)), "GREEN", width=3.0, opacity=fade(s3 + 0.4, s3 + 1.0),
                          during=(s3 + 0.4, None)))
    # 1: the slopes at the nodes (the lab's gold ticks); 2: the piece's two, longer and lit
    for k, x in enumerate(five):
        m = runge_slope(x)
        ends = tick(p, x, m)
        if k in piece:
            longer = tick(p, x, m, TICK * 1.5)
            ends = (track((s2 + 0.2, ends[0]), (s2 + 0.6, longer[0]), (s3, longer[0]), (s3 + 0.4, ends[0])),
                    track((s2 + 0.2, ends[1]), (s2 + 0.6, longer[1]), (s3, longer[1]), (s3 + 0.4, ends[1])))
            hue = steps((0.0, "GOLD"), (s2 + 0.2, "YELLOW"), (s3, "GOLD"), (s4 + 0.6, "YELLOW"))
        else:
            hue = steps((0.0, "GOLD"), (s4 + 0.6, "YELLOW"))
        items.append(line(*ends, hue, width=2.5, opacity=fade(2.0 + 0.3 * k, 2.6 + 0.3 * k)))
    # 3: the smooth join at the peak
    peak = p.at((0.0, 1.0))
    items += [circle(peak, 12.0, stroke="TEAL", width=2.0, opacity=fade(s3 + 3.2, s3 + 3.8, s4, s4 + 0.4), during=(s3 + 3.2, s4 + 0.4)),
              text((peak[0] - 20, peak[1] - 16), say.tag("smooth"), color="TEAL", align="right",
                   opacity=fade(s3 + 3.6, s3 + 4.2, s4, s4 + 0.4), during=(s3 + 3.6, s4 + 0.4))]
    items += [dot(p.at((x, runge(x))), fade(1.2, 1.8)) for x in five]
    # 4: the data each node carries
    for k, x in enumerate(five):
        items.append(text((p.px(x), floor + 16), say.tag("data"), align="center",
                          opacity=fade(s4 + 1.2 + 0.2 * k, s4 + 1.8 + 0.2 * k), during=(s4 + 1.2 + 0.2 * k, None)))
    for name, shown, gone in (("four", s2 + 4.8, s3), ("twice", s4 + 2.8, None)):
        items.append(text((240.0, FORMULA_Y), say.tag(name), role="formula", align="center",
                          opacity=fade(shown, shown + 0.6, gone, None if gone is None else gone + 0.5),
                          during=(shown, None if gone is None else gone + 0.5)))
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"polynomial": polynomial, "linear": linear, "hermite": hermite}
