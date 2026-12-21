# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: integration.py
# ==============================================================================
"""
The "How it works" scenes of chapter 5, numerical integration (the model and its rules: model.py's docstring). Every
place is computed by the course's core (numerical_fundamentals.integration): the nodes and weights of the rules, the
values of the integrand. Texts: integration.json.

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

from .model import Plot, axes, circle, fade, line, polygon, polyline, rect, steps, text, track

A, B = 0.0, 1.0
PLOT = Plot((52.0, 34.0, 376.0, 210.0), (-0.12, 1.12), (0.0, 2.9))
FIXED = 3                                    # the fixed rule's nodes in stage 1 (Simpson on one pair of pieces)
DOT_LEAST, DOT_GROWTH = 2.0, 7.0             # px: a weight dot's radius, 2 + 7 sqrt(W / max W) (the bench's look)
REGION_SAMPLES = 160                         # columns per unit of x where the "+" and "−" regions are computed
TAGGED_ROOM = 18.0                           # px: a region at least this wide and this tall carries its sign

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
        items.append(polygon(p.points(points), "YELLOW", fill_opacity=0.5, opacity=fade(*shown), during=(shown[0], None)))
    for sign, points in differences:
        drawn = list(p.points(points))
        if roomy(drawn):
            items.append(text(centroid(drawn), say.tag(sign), color="BACKGROUND", align="center", halo=False,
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

SCENES = {"gauss_legendre": gauss_legendre}
