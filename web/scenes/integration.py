# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: integration.py
# ==============================================================================
"""
The "How it works" scenes of chapter 5, numerical integration (the model and its rules: model.py's docstring). Every
place is computed by the course's core (numerical_fundamentals.integration): the nodes and weights of the rules, the
values of the integrand, the parabolas through three points (numerical_fundamentals.interpolation), the errors the
bars compare. Texts: integration.json.

trapezoidal (e^x on [0, 1], N = 4), in four stages: [a, b] cut into N pieces of width h, f replaced in each by the
line between its ends; the trapezoids rising one after another; their halves h/2 given to their two ends, the weight
dots growing (the bench's look); N = 8 (the new nodes lit, one new piece's width h/2 bracketed), and the errors of h
and h/2 as two bars in the plot's empty corner, clear of the curve (the second a quarter of the first).
simpson (the same example), in four stages: the pieces in pairs; a parabola through each pair's three points, the
weights 1, 4, 1 times h/3; the second pair adding its 1 to the shared node: 1, 4, 2, 4, 1; N = 8 (each pair's middle
node dashed, the new nodes lit) and the two bars (the second about a sixteenth).

gauss_legendre, the reference scene (e^x on [0, 1], m = 2), in four stages:
1. the fixed rules' nodes pinned at equal spacing (Simpson's three, at a, the middle and b), their dots growing to
   their weights (the bench's weight dots: diameter 4 + 14 sqrt(W / max W) px);
2. Gauss's two nodes gliding in from a and b to x₁ and x₂ (computed by gauss_points), symmetric about the middle;
3. a rectangle W_i f(x_i) per node, centred on it, rising from the axis: their sum is Q, and they do not partition
   [a, b] (what they leave out and what they reach past it is marked on the axis);
4. a cubic p instead of e^x: with m = 2 nodes Q is exact up to degree 2m − 1 = 3, so what the rectangles add above p
   ("+") and what they leave under it ("−") are the same area (the regions computed column by column).
"""
import math

from numerical_fundamentals import integration as core
from numerical_fundamentals import interpolation

from .model import Plot, axes, circle, fade, line, polygon, polyline, rect, steps, text, track

A, B = 0.0, 1.0
PLOT = Plot((52.0, 34.0, 376.0, 210.0), (-0.12, 1.12), (0.0, 2.9))
FIXED = 3                                    # the fixed rule's nodes in stage 1 (Simpson on one pair of pieces)
DOT_LEAST, DOT_GROWTH = 2.0, 7.0             # px: a weight dot's radius, 2 + 7 sqrt(W / max W) (the bench's look)
REGION_SAMPLES = 160                         # columns per unit of x where the "+" and "−" regions are computed
TAGGED_ROOM = 18.0                           # px: a region at least this wide and this tall carries its sign
PIECES = 4                                   # the pieces of the fixed rules, then twice as many
UNDER = 24.0                                 # px under the axis: the line of a, b and the weights
BAR_LEFT, BAR_LONGEST, BAR_THICK = 130.0, 96.0, 12.0    # px: the error bars, in the plot's empty corner, clear of f
BAR_ROWS = (62.0, 86.0)                      # px: the bars' middles, h then h/2
FORMULA_Y = 296.0

def cubic(x: float) -> float:
    """Stage 4's polynomial of degree 3 = 2m − 1, rising and positive on [a, b]: 1.4 + 7 (x − ½)³ + ½ (x − ½)."""
    u = x - 0.5
    return 1.4 + 7.0 * u ** 3 + 0.5 * u

def dot_radius(weight: float, most: float) -> float:
    return DOT_LEAST + DOT_GROWTH * math.sqrt(weight / most)

def regions(top, xs, weights, heights):
    """The sets the rectangles and the area under `top` on [A, B] differ by, as polygons in math coordinates: ("plus",
    points) where a rectangle stands above the area, ("minus", points) where the area stands above the rectangles. Between
    two neighbouring edges (a rectangle's side, A, B) the rectangles' top R and the area's top T (top(x) on [A, B], 0
    outside) are continuous: there the columns are sampled and a region runs while the sign of R − T stays, its end
    where the sign changes (between two columns, on the straight line through their differences)."""
    spans = [(x - w / 2, x + w / 2, h) for x, w, h in zip(xs, weights, heights, strict=False)]
    edges = sorted({A, B, *(end for left, right, _ in spans for end in (left, right))})
    found = []
    for start, end in zip(edges, edges[1:], strict=False):
        middle = (start + end) / 2
        lid = next((h for left, right, h in spans if left <= middle < right), 0.0)
        inside = A <= middle <= B
        count = max(2, math.ceil((end - start) * REGION_SAMPLES))
        columns = [(x, lid, top(x) if inside else 0.0) for x in (start + (end - start) * k / count for k in range(count + 1))]
        run = [columns[0]]
        for (x0, r0, t0), (x1, r1, t1) in zip(columns, columns[1:], strict=False):
            if (r0 - t0) * (r1 - t1) < 0:
                s = (r0 - t0) / ((r0 - t0) - (r1 - t1))
                cross = (x0 + (x1 - x0) * s, r0, t0 + (t1 - t0) * s)
                found.append(run + [(cross[0], cross[2], cross[2])])
                run = [(cross[0], cross[2], cross[2])]
            run.append((x1, r1, t1))
        found.append(run)
    shapes = []
    for run in found:
        sign = sum(r - t for _, r, t in run)
        if abs(sign) > 1e-12:
            outline = tuple((x, max(r, t)) for x, r, t in run) + tuple((x, min(r, t)) for x, r, t in reversed(run))
            shapes.append(("plus" if sign > 0 else "minus", outline))
    return shapes

def roomy(points) -> bool:
    """Whether a region (px points, its top then its bottom backwards) holds its sign: TAGGED_ROOM wide and tall."""
    half = len(points) // 2
    tallest = max(abs(bottom[1] - top[1]) for top, bottom in zip(points[:half], points[half:][::-1], strict=False))
    return points[half - 1][0] - points[0][0] >= TAGGED_ROOM and tallest >= TAGGED_ROOM

def centroid(points) -> tuple[float, float]:
    """The centre of a polygon's area (px points), where its sign is written."""
    pairs = list(zip(points, points[1:] + points[:1], strict=False))
    crossed = [x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairs]
    area = sum(crossed) / 2
    return (sum((x0 + x1) * c for ((x0, _), (x1, _)), c in zip(pairs, crossed, strict=False)) / (6 * area),
            sum((y0 + y1) * c for ((_, y0), (_, y1)), c in zip(pairs, crossed, strict=False)) / (6 * area))

def gauss_legendre(say):
    p, f = PLOT, math.exp
    floor = p.py(0.0)
    s2, s3, s4, end = 7.0, 15.0, 23.5, 32.0
    fixed = [A + (B - A) * k / (FIXED - 1) for k in range(FIXED)]
    h = (B - A) / (FIXED - 1)
    fixed_weights = [h / 3 * w for w in (1, 4, 1)]                   # Simpson's 1, 4, 1 times h/3 (one pair of pieces)
    xs, weights = core.gauss_points(A, B, 2)
    most = max(fixed_weights + list(weights))
    items = [*axes(p, ("x", "y"))]
    items += [line(p.at((B, 0.0)), p.at((B, p.ys[1])), "GREY", width=1.0, dash=(3, 4), opacity=0.7),
              text((p.px(A), floor + 16), say.tag("a"), color="GREY", align="center", opacity=fade(0.3, 0.9)),
              text((p.px(B), floor + 16), say.tag("b"), color="GREY", align="center", opacity=fade(0.3, 0.9))]
    # 3, 4: the rectangles, under the curves (drawn first)
    rising = (s3 + 0.4, s3 + 2.4)
    moved = (s4 + 0.8, s4 + 2.3)
    for x, w in zip(xs, weights, strict=False):
        left, wide = p.px(x - w / 2), p.px(x + w / 2) - p.px(x - w / 2)
        corner = track((rising[0], (left, floor)), (rising[1], (left, p.py(f(x)))), (moved[0], (left, p.py(f(x)))),
                       (moved[1], (left, p.py(cubic(x)))))
        size = track((rising[0], (wide, 0.0)), (rising[1], (wide, floor - p.py(f(x)))), (moved[0], (wide, floor - p.py(f(x)))),
                     (moved[1], (wide, floor - p.py(cubic(x)))))
        items.append(rect(corner, size, fill="BLUE", fill_opacity=track((s4 + 2.4, 0.2), (s4 + 3.2, 0.0)), stroke="BLUE",
                          during=(rising[0], None)))
    # 4: what the rectangles add above p and leave under it
    shown = (s4 + 2.8, s4 + 3.8)
    differences = regions(cubic, xs, weights, [cubic(x) for x in xs])
    for _, points in differences:
        items.append(polygon(p.points(points), "BLUE", fill_opacity=0.45, opacity=fade(*shown), during=(shown[0], None)))
    for sign, points in differences:
        drawn = list(p.points(points))
        if roomy(drawn):
            items.append(text(centroid(drawn), say.tag(sign), color="WHITE", align="center", halo=False,
                              opacity=fade(shown[1], shown[1] + 0.5), during=(shown[1], None)))
    # the integrand, then the cubic
    items += [polyline(p.curve(f, A, B), "SLATE", width=2.5, opacity=fade(0.2, 1.0, s4, s4 + 0.8), during=(0.0, s4 + 0.8)),
              text((p.px(B) + 8, p.py(f(B))), say.tag("f"), color="SLATE", opacity=fade(0.6, 1.2, s4, s4 + 0.8),
                   during=(0.0, s4 + 0.8)),
              polyline(p.curve(cubic, A, B), "SLATE", width=2.5, opacity=fade(s4 + 0.8, s4 + 1.6), during=(s4 + 0.8, None)),
              text((p.px(B) + 8, p.py(cubic(B))), say.tag("p"), color="SLATE", opacity=fade(s4 + 1.2, s4 + 1.8),
                   during=(s4 + 1.2, None))]
    # 1: the fixed rule's nodes, pinned, their dots growing to their weights; gone as stage 2 starts
    for x, w in zip(fixed, fixed_weights, strict=False):
        leave = fade(1.2, 1.8, s2, s2 + 0.8)
        items += [line(p.at((x, 0.0)), p.at((x, f(x))), "GOLD", width=1.2, dash=(3, 4), opacity=leave, during=(1.2, s2 + 0.8)),
                  circle((p.px(x), floor), track((2.4, DOT_LEAST), (4.4, dot_radius(w, most))), fill="GOLD",
                         opacity=fade(1.2, 1.8, s2, s2 + 0.8), during=(1.2, s2 + 0.8))]
    # 2: Gauss's nodes glide in from a and b, then their evaluations; 3, 4: the values move to the cubic
    glide = (s2 + 1.2, s2 + 4.4)
    for k, (x, w) in enumerate(zip(xs, weights, strict=False)):
        start = A if k == 0 else B
        top = track((moved[0], p.at((x, f(x)))), (moved[1], p.at((x, cubic(x)))))
        items += [line(p.at((x, 0.0)), top, "BLUE", width=1.2, dash=(3, 4), opacity=fade(glide[1] + 0.2, glide[1] + 0.8),
                       during=(glide[1] + 0.2, None)),
                  circle(track((glide[0], (p.px(start), floor)), (glide[1], (p.px(x), floor))),
                         track((glide[0], DOT_LEAST + 3.0), (glide[1], dot_radius(w, most))),
                         fill=steps((s2, "YELLOW"), (glide[1], "BLUE")), opacity=fade(s2 + 0.4, s2 + 1.0),
                         during=(s2 + 0.4, None)),
                  circle(top, 4.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=fade(glide[1] + 0.8, glide[1] + 1.4),
                         during=(glide[1] + 0.8, None)),
                  text((p.px(x), floor + 16), say.tag(f"x{k + 1}"), color="BLUE", align="center",
                       opacity=fade(glide[1], glide[1] + 0.6), during=(glide[1], None))]
    # 3: each rectangle named, their sum, and where they do not partition [a, b]
    named = (rising[1] + 0.2, rising[1] + 0.8)
    for k, x in enumerate(xs):
        items.append(text(p.at((x, f(x) / 2 if k else f(x) * 0.62)), say.tag(f"rectangle{k + 1}"), align="center",
                          opacity=fade(*named, s4, s4 + 0.8), during=(named[0], s4 + 0.8)))
    marked = (s3 + 5.2, s3 + 6.0)
    left_end, right_end = xs[0] - weights[0] / 2, xs[1] + weights[1] / 2
    for a, b in ((left_end, A), (xs[0] + weights[0] / 2, xs[1] - weights[1] / 2), (B, right_end)):
        items.append(line(p.at((a, 0.0)), p.at((b, 0.0)), "YELLOW", width=4.0, opacity=fade(*marked, s4, s4 + 0.8),
                          during=(marked[0], s4 + 0.8)))
    formula = (s3 + 3.4, s3 + 4.2)
    items += [text((240.0, 296.0), say.tag("sum"), role="formula", align="center", opacity=fade(*formula, s4, s4 + 0.8),
                   during=(formula[0], s4 + 0.8)),
              text((240.0, 296.0), say.tag("exact"), role="formula", align="center",
                   opacity=fade(shown[1] + 0.8, shown[1] + 1.6), during=(shown[1] + 0.8, None))]
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ the fixed rules: trapezoids, Simpson
def nodes(count: int) -> list[float]:
    return [A + (B - A) * k / count for k in range(count + 1)]

def frame(p):
    """The axes and the dashed line at b (drawn first: what the rules build stands over them)."""
    return [*axes(p, ("x", "y")),
            line(p.at((B, 0.0)), p.at((B, p.ys[1])), "GREY", width=1.0, dash=(3, 4), opacity=0.7)]

def ends(say, p, floor, gone, back):
    """The names a and b under the axis: shown from the start, away while the weights stand there, back at `back`."""
    found = []
    for name, x in (("a", A), ("b", B)):
        found.append(text((p.px(x), floor + UNDER), say.tag(name), color="GREY", align="center",
                          opacity=track((0.3, 0.0), (0.9, 1.0), (gone, 1.0), (gone + 0.4, 0.0), (back, 0.0), (back + 0.6, 1.0))))
    return found

def integrand(say, p):
    return [polyline(p.curve(math.exp, A, B), "SLATE", width=2.5, opacity=fade(0.2, 1.0)),
            text((p.px(B) + 8, p.py(math.e)), say.tag("f"), color="SLATE", opacity=fade(0.6, 1.2))]

def bars(say, hue, rule, start):
    """The errors of `rule` with N and 2N pieces as two bars from the plot's empty corner, the first BAR_LONGEST long
    (the second as long as its error is to the first's), each with its h; the second grows lit."""
    exact = math.e - 1.0
    first, second = (abs(rule(math.exp, A, B, n) - exact) for n in (PIECES, 2 * PIECES))
    found = [text((BAR_LEFT - 36, BAR_ROWS[0] - 26), say.tag("error"), role="word", opacity=fade(start, start + 0.6),
                  during=(start, None))]
    for k, (row, length) in enumerate(zip(BAR_ROWS, (BAR_LONGEST, BAR_LONGEST * second / first), strict=True)):
        grow = (start + 0.4 + 1.4 * k, start + 1.2 + 1.4 * k)
        found += [text((BAR_LEFT - 36, row), say.tag(f"h{k + 1}"), opacity=fade(grow[0] - 0.2, grow[0] + 0.3), during=(grow[0] - 0.2, None)),
                  rect((BAR_LEFT, row - BAR_THICK / 2), track((grow[0], (0.0, BAR_THICK)), (grow[1], (length, BAR_THICK))),
                       fill=steps((0.0, hue), (grow[0], "YELLOW"), (grow[1] + 0.6, hue)) if k else hue, fill_opacity=1.0,
                       radius=2.0, during=(grow[0], None))]
    return found

def halved(say, p, floor, f, hue, start, dashed):
    """Stage 4's partition with h halved: a dot on f at each of the 2N nodes, the N new ones lit while they come, the
    new nodes' edges dashed when `dashed` (Simpson: its pairs' areas draw only every second edge), and the width h/2 of
    one new piece bracketed under the axis."""
    found = []
    for k, x in enumerate(nodes(2 * PIECES)):
        new = k % 2 == 1
        shown = start + (0.6 if new else 0.0)
        if new and dashed:
            found.append(line(p.at((x, 0.0)), p.at((x, f(x))), hue, width=1.2, dash=(3, 4), opacity=fade(shown, shown + 0.5),
                              during=(shown, None)))
        found.append(circle(p.at((x, f(x))), 4.0, fill=steps((0.0, "YELLOW"), (shown + 1.6, "WHITE")) if new else "WHITE",
                            stroke="BACKGROUND", width=2.0, opacity=fade(shown, shown + 0.5), during=(shown, None)))
    bracket = (p.px(A + 2 * (B - A) / (2 * PIECES)), p.px(A + 3 * (B - A) / (2 * PIECES)))
    found += [polyline(((bracket[0], floor + 6), (bracket[0], floor + 12), (bracket[1], floor + 12), (bracket[1], floor + 6)),
                       "GREY", width=1.5, opacity=fade(start + 1.0, start + 1.6), during=(start + 1.0, None)),
              text(((bracket[0] + bracket[1]) / 2, floor + UNDER + 2), say.tag("h2"), color="GREY", align="center",
                   opacity=fade(start + 1.2, start + 1.8), during=(start + 1.2, None))]
    return found

def weight_dot(p, floor, x, grows, most, hue, leave):
    """A weight dot on the axis at x (the bench's look): it appears at the first growth's start and grows to each weight
    over its span; grows is a list of ((start, end), weight); it leaves over `leave`."""
    keys, radius = [(grows[0][0][0], DOT_LEAST)], DOT_LEAST
    for (start, end), weight in grows:
        if start > keys[-1][0]:
            keys.append((start, radius))
        radius = dot_radius(weight, most)
        keys.append((end, radius))
    return circle((p.px(x), floor), track(*keys), fill=hue, opacity=fade(keys[0][0], keys[0][0] + 0.3, *leave),
                  during=(keys[0][0], leave[1]))

def trapezoidal(say):
    p, f = PLOT, math.exp
    floor = p.py(0.0)
    s2, s3, s4, end = 7.0, 15.0, 23.0, 31.0
    four, eight = nodes(PIECES), nodes(2 * PIECES)
    h = (B - A) / PIECES
    leave = (s4, s4 + 0.6)
    items = frame(p) + ends(say, p, floor, s3, s4 + 0.4)
    # 2: each trapezoid rising from the axis, lit while it rises; 3: lit again while it gives its halves
    give = [s3 + 0.6 + 1.2 * k for k in range(PIECES)]
    for k in range(PIECES):
        left, right = four[k], four[k + 1]
        flat = ((p.px(left), floor), (p.px(right), floor), (p.px(right), floor), (p.px(left), floor))
        full = ((p.px(left), floor), (p.px(right), floor), p.at((right, f(right))), p.at((left, f(left))))
        rise = (s2 + 0.6 + 1.0 * k, s2 + 1.4 + 1.0 * k)
        items.append(polygon(track((rise[0], flat), (rise[1], full)), "GOLD", fill_opacity=0.22,
                             stroke=steps((0.0, "YELLOW"), (rise[1] + 0.2, "GOLD"), (give[k], "YELLOW"), (give[k] + 1.0, "GOLD")),
                             width=1.5, opacity=fade(rise[0], rise[0] + 0.2, *leave), during=(rise[0], leave[1])))
    # 4: twice as many pieces
    for k in range(2 * PIECES):
        left, right = eight[k], eight[k + 1]
        items.append(polygon(((p.px(left), floor), (p.px(right), floor), p.at((right, f(right))), p.at((left, f(left)))),
                             "GOLD", fill_opacity=0.22, stroke="GOLD", width=1.5, opacity=fade(s4 + 0.6, s4 + 1.2),
                             during=(s4 + 0.6, None)))
    items += integrand(say, p)
    # 1: the pieces' edges, then the line between the ends of each piece
    for x in four:
        items.append(line(p.at((x, 0.0)), p.at((x, f(x))), "GOLD", width=1.2, dash=(3, 4), opacity=fade(1.2, 1.8, *leave),
                          during=(1.2, leave[1])))
    for k in range(PIECES):
        a, b = p.at((four[k], f(four[k]))), p.at((four[k + 1], f(four[k + 1])))
        grow = (2.6 + 0.6 * k, 3.2 + 0.6 * k)
        items.append(line(a, track((grow[0], a), (grow[1], b)), "GOLD", width=2.5, opacity=fade(grow[0], grow[0] + 0.2, *leave),
                          during=(grow[0], leave[1])))
    items += [circle(p.at((x, f(x))), 4.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=fade(1.8, 2.4, *leave),
                     during=(1.8, leave[1])) for x in four]
    # 1: the width h of a piece
    bracket = (p.px(four[1]), p.px(four[2]))
    items += [polyline(((bracket[0], floor + 6), (bracket[0], floor + 12), (bracket[1], floor + 12), (bracket[1], floor + 6)),
                       "GREY", width=1.5, opacity=fade(4.6, 5.2, s3, s3 + 0.4), during=(4.6, s3 + 0.4)),
              text(((bracket[0] + bracket[1]) / 2, floor + UNDER + 2), say.tag("h"), color="GREY", align="center",
                   opacity=fade(4.8, 5.4, s3, s3 + 0.4), during=(4.8, s3 + 0.4))]
    # 3: each trapezoid gives h/2 to each of its ends; the dots grow to their weights h/2, h, ..., h, h/2
    for i, x in enumerate(four):
        given = [(give[k], give[k] + 0.5) for k in (i - 1, i) if 0 <= k < PIECES]
        items.append(weight_dot(p, floor, x, [(span, h / 2 * (n + 1)) for n, span in enumerate(given)], h, "GOLD", leave))
        items.append(text((p.px(x), floor + UNDER), say.tag("half" if i in (0, PIECES) else "whole"), color="GOLD",
                          align="center", opacity=fade(give[-1] + 1.0, give[-1] + 1.6, *leave), during=(give[-1] + 1.0, leave[1])))
    # 4: the nodes of h/2, then the errors of h and h/2
    items += halved(say, p, floor, f, "GOLD", s4 + 0.6, dashed=False)
    items += bars(say, "GOLD", core.trapezoidal, s4 + 1.6)
    for name, shown, gone in (("area", s2 + 1.0, s3), ("sum", give[-1] + 1.4, s4), ("order", s4 + 4.6, None)):
        items.append(text((240.0, FORMULA_Y), say.tag(name), role="formula", align="center",
                          opacity=fade(shown, shown + 0.6, gone, None if gone is None else gone + 0.5),
                          during=(shown, None if gone is None else gone + 0.5)))
    return say.scene(end, (0.0, s2, s3, s4), items)

def parabola(p, xs, f, count=24):
    """The parabola through f at three nodes (the interpolating polynomial of the course's core), as px points."""
    values = [f(x) for x in xs]
    return p.curve(lambda x: interpolation.lagrange(xs, values, x), xs[0], xs[-1], count)

def simpson(say):
    p, f = PLOT, math.exp
    floor = p.py(0.0)
    s2, s3, s4, end = 7.0, 15.0, 23.0, 31.0
    four, eight = nodes(PIECES), nodes(2 * PIECES)
    h = (B - A) / PIECES
    leave = (s4, s4 + 0.6)
    most = 4 * h / 3
    items = frame(p) + ends(say, p, floor, s2, s4 + 0.4)
    # 2: a parabola through each pair's three points, its area; 4: twice as many pairs
    def pair(xs, shown, gone=None):
        arc = parabola(p, xs, f)
        area = ((p.px(xs[0]), floor),) + arc + ((p.px(xs[-1]), floor),)
        out = () if gone is None else gone
        return (polygon(area, "GREEN", fill_opacity=0.22, stroke="GREEN", width=1.5, opacity=fade(shown, shown + 0.8, *out),
                        during=(shown, None if gone is None else gone[1])),
                polyline(arc, "GREEN", width=2.5, opacity=fade(shown, shown + 0.8, *out),
                         during=(shown, None if gone is None else gone[1])))
    pairs = [pair(four[2 * k: 2 * k + 3], shown, leave) for k, shown in enumerate((s2 + 0.6, s2 + 3.6))]
    pairs += [pair(eight[2 * k: 2 * k + 3], s4 + 0.6) for k in range(PIECES)]
    items += [area for area, _ in pairs] + integrand(say, p) + [arc for _, arc in pairs]   # the arcs over f, as the chords
    # 1: the nodes, then the pairs bracketed under the axis
    for x in four:
        items.append(line(p.at((x, 0.0)), p.at((x, f(x))), "GREEN", width=1.2, dash=(3, 4), opacity=fade(1.2, 1.8, *leave),
                          during=(1.2, leave[1])))
    items += [circle(p.at((x, f(x))), 4.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=fade(1.8, 2.4, *leave),
                     during=(1.8, leave[1])) for x in four]
    for k in range(PIECES // 2):
        left, right = p.px(four[2 * k]) + (2 if k else 0), p.px(four[2 * k + 2]) - (0 if k else 2)
        shown = 2.8 + 1.0 * k
        items.append(polyline(((left, floor + 6), (left, floor + 12), (right, floor + 12), (right, floor + 6)), "GREY", width=1.5,
                              opacity=fade(shown, shown + 0.6, s3, s3 + 0.4), during=(shown, s3 + 0.4)))
    # 2: the first pair's weights 1, 4, 1 (times h/3); 3: the second pair adds its own, 2 at the node they share
    first, second = s2 + 1.6, s3 + 0.8
    said = s2 + 2.4
    for i, x in enumerate(four):
        mine = [((first, first + 0.6), (1, 4, 1)[i] * h / 3)] if i <= 2 else []
        if i >= 2:
            mine.append(((second, second + 0.6), (1, 4, 1)[i - 2] * h / 3 + (h / 3 if i == 2 else 0.0)))
        lit = steps((0.0, "GREEN"), (second, "YELLOW"), (second + 1.4, "GREEN")) if i >= 2 else "GREEN"
        items.append(weight_dot(p, floor, x, mine, most, lit, leave))
        label = steps((0.0, say.tag("w1")), (second + 0.6, say.tag("w2"))) if i == 2 else say.tag(("w1", "w4", "", "w4", "w1")[i])
        shown = said if i <= 2 else second + 0.6
        items.append(text((p.px(x), floor + UNDER), label, color=lit if i == 2 else "GREEN", align="center",
                          opacity=fade(shown, shown + 0.6, *leave), during=(shown, leave[1])))
    # 4: the nodes of h/2, then the errors of h and h/2
    items += halved(say, p, floor, f, "GREEN", s4 + 0.6, dashed=True)
    items += bars(say, "GREEN", core.simpson, s4 + 1.6)
    for name, shown, gone in (("pair", said + 0.4, s3), ("sum", s3 + 2.6, s4), ("order", s4 + 4.6, None)):
        items.append(text((240.0, FORMULA_Y), say.tag(name), role="formula", align="center",
                          opacity=fade(shown, shown + 0.6, gone, None if gone is None else gone + 0.5),
                          during=(shown, None if gone is None else gone + 0.5)))
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"trapezoidal": trapezoidal, "simpson": simpson, "gauss_legendre": gauss_legendre}
