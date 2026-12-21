# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: fitting.py
# ==============================================================================
"""
The "How it works" scenes of chapter 3, least squares (the model and its rules: model.py's docstring), on the
laboratory's example (explorers.least_squares): f(x) = x² on [0, 1], its five POINTS, the movable line g = a + b x
starting at the laboratory's a = 0, b = 1, and its two bases. Every sum, integral, best line and coefficient is computed
by the course's core (numerical_fundamentals.least_squares: the discrete and continuous inner products, the normal
equations, the orthogonal coefficients). Texts: fitting.json.

points, in four stages:
1. the line (BLUE) misses the five points: each residual r_i a vertical GOLD segment;
2. each residual becomes a square of side |r_i| (the laboratory's look: one display scale for both sides), and a gauge
   beside the plot rises to S = Σ r_i², the sum of their areas;
3. the line moves (a STEP track of computed lines: down to the best height, then turned about the points' centre and
   back); squares and gauge follow; the gauge's least value is marked (TEAL) when the best line is first reached;
4. the normal equations of the 2 × 2 system, written with Σ symbols.

function, in three stages:
1. the same line against f itself, with the five residuals;
2. the residuals widen to bars of width 1/N, each point's weight, for N = 5, 10, 20, and then the area between f and g;
3. the line steps down to the best line for the interval; the area and its gauge ‖f − g‖² shrink to their least and
   still leave error.

orthogonal, in four stages:
1. g = c₀φ₀ + c₁φ₁ with φ₀ = 1 (TEAL), φ₁ = x (PURPLE): the cells of the 2 × 2 system ⟨φᵢ, φⱼ⟩, all filled;
2. φ₂ = x² (GREEN) added: a 3 × 3 system, all filled; c₀ and c₁ recomputed (chips, as on the bench);
3. φ₁ turns into 2x − 1 (a STEP track of the laboratory's change of basis): the off-diagonal cells empty as ⟨φ₀, φ₁⟩
   goes to 0, the signed areas of φ₀ φ₁ above and below the axis;
4. φ₂ = 6x² − 6x + 1 added: the system is diagonal, c₀ and c₁ are kept.
"""
from numerical_fundamentals import least_squares as core
from numerical_fundamentals.explorers.least_squares import (KIND_BASIS, POINTS, best_space, interval_product, one,
                                                            phi1, target)

from .model import Plot, axes, circle, fade, line, polygon, polyline, rect, steps, text, track

PLOT = Plot((52.0, 24.0, 262.0, 214.0), (-0.05, 1.05), (-0.45, 1.1))
START = (0.0, 1.0)                           # the laboratory's first line: a = 0, b = 1
GAUGE = (400.0, 30.0, 238.0)                 # the gauge's left, its width and its baseline (px)
GAUGE_TALL = 180.0                           # px: the gauge's height for the largest value it shows
ZERO = 1e-9                                  # an inner product below this is zero (rounding)

def residual(a: float, b: float):
    def r(x: float) -> float:
        return target(x) - (a + b * x)
    return r

def sum_of_squares(a: float, b: float) -> float:
    """S = Σ r_i² over the five points: the core's discrete inner product (r | r)."""
    r = residual(a, b)
    return core.discrete_inner_product(POINTS)(r, r)

def integrated_error(a: float, b: float) -> float:
    """‖f − g‖² = ∫ (f − g)² dx on [0, 1]: the core's continuous inner product (r | r)."""
    r = residual(a, b)
    return interval_product()(r, r)

def best_line(product) -> tuple[float, float]:
    a, b = core.normal_equations([one, lambda x: x], target, product)
    return float(a), float(b)

def line_of(p: Plot, a: float, b: float) -> tuple:
    """The line g = a + b x over [0, 1], as the laboratory draws it (its handles at x = 0 and x = 1)."""
    return (p.at((0.0, a)), p.at((1.0, a + b)))

def squares(p: Plot, a: float, b: float):
    """The residual squares of the laboratory: side |r_i| in the plot's vertical px for both sides, beside the
    point toward the middle; each (corner, size) with the residual's segment (point, foot on the line)."""
    found = []
    scale = p.py(0.0) - p.py(1.0)
    for x in POINTS:
        y = target(x)
        r = y - (a + b * x)
        side = abs(r) * scale
        left = p.px(x) if x <= 0.5 else p.px(x) - side
        found.append(((left, min(p.py(y), p.py(y - r))), (side, side), (p.at((x, y)), p.at((x, y - r)))))
    return found

def gauge(value: float, most: float) -> tuple:
    """The gauge's bar for `value`: (corner, size), its height ∝ value / most."""
    left, wide, base = GAUGE
    tall = GAUGE_TALL * value / most
    return ((left, base - tall), (wide, tall))

# ------------------------------------------------------------------------------ points
def points(say):
    p = PLOT
    s2, s3, s4, end = 6.0, 13.0, 24.0, 33.0
    best = best_line(core.discrete_inner_product(POINTS))
    mean_x = sum(POINTS) / len(POINTS)
    mean_y = sum(target(x) for x in POINTS) / len(POINTS)
    # 3: the line's path: down to the best height, then turned about the points' centre and back
    path = [START]
    path += [(START[0] + (best[0] - START[0]) * k / 4, START[1]) for k in range(1, 5)]
    path += [(mean_y - b * mean_x, b) for b in (0.8, 0.6, 0.8, 1.0, 1.2, 1.4, 1.2, 1.0)]
    path[-1] = best
    times = [0.0] + [s3 + 0.6 + 0.55 * k for k in range(len(path) - 1)]
    most = sum_of_squares(*START)
    least = sum_of_squares(*best)
    reached = times[4]
    items = [*axes(p, ("x", "y")),
             polyline(p.curve(target, 0.0, 1.0), "SLATE", width=1.5, opacity=0.4)]
    # 2, 3: the squares (under the residuals), then the gauge
    grown = (s2 + 0.4, s2 + 1.8)
    for k in range(len(POINTS)):
        shapes = [squares(p, a, b)[k] for a, b in path]
        corner = steps(*((t, shape[0]) for t, shape in zip(times, shapes, strict=False)))
        size = stepped([(grown[0], (0.0, shapes[0][1][1])), (grown[1], shapes[0][1])]
                       + [(t, shape[1]) for t, shape in zip(times[1:], shapes[1:], strict=False)], 2)
        items.append(rect(corner, size, fill="GOLD", fill_opacity=0.22, stroke="GOLD", width=1.0,
                          opacity=fade(grown[0], grown[0] + 0.3), during=(grown[0], None)))
    left, wide, base = GAUGE
    rise = (s2 + 2.4, s2 + 3.6)
    bars = [gauge(sum_of_squares(a, b), most) for a, b in path]
    items += [line((left - 8, base), (left + wide + 8, base), "DARK_GREY", width=1.0, opacity=fade(rise[0], rise[0] + 0.4),
                   during=(rise[0], None)),
              rect(bar_corner(rise, bars, times), bar_size(rise, bars, times), fill="GOLD", fill_opacity=0.22, stroke="GOLD",
                   width=1.0, during=(rise[0], None)),
              text((left + wide / 2, base + 16), say.tag("S"), color="GOLD", align="center",
                   opacity=fade(rise[0], rise[0] + 0.4), during=(rise[0], None)),
              line((left - 8, base - GAUGE_TALL * least / most), (left + wide + 8, base - GAUGE_TALL * least / most), "TEAL",
                   width=1.5, dash=(4, 3), opacity=fade(reached, reached + 0.4), during=(reached, None)),
              text((left + wide + 12, base - GAUGE_TALL * least / most), say.tag("least"), color="TEAL",
                   opacity=fade(reached, reached + 0.4), during=(reached, None))]
    # 1: the residuals, the line, the points
    for k in range(len(POINTS)):
        segments = [squares(p, a, b)[k][2] for a, b in path]
        top, foot = segments[0]
        drop = (1.6 + 0.25 * k, 2.4 + 0.25 * k)
        ends = stepped([(drop[0], top), (drop[1], foot)] + [(t, s[1]) for t, s in zip(times[1:], segments[1:], strict=False)], 2)
        items.append(line(steps(*((t, s[0]) for t, s in zip(times, segments, strict=False))), ends, "GOLD", width=2.0,
                          during=(drop[0], None)))
    lines = [line_of(p, a, b) for a, b in path]
    items += [line(steps(*((t, l[0]) for t, l in zip(times, lines, strict=False))),
                   steps(*((t, l[1]) for t, l in zip(times, lines, strict=False))), "BLUE", width=2.5, clip=p.box,
                   opacity=fade(0.4, 1.2)),
              text(steps(*((t, (l[1][0] + 10, l[1][1])) for t, l in zip(times, lines, strict=False))), say.tag("g"),
                   color="BLUE", opacity=fade(0.8, 1.4))]
    for x in POINTS:
        items.append(circle(p.at((x, target(x))), 4.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=fade(0.2, 0.8)))
    # the formulas under the plot
    items += [text((240.0, 282.0), say.tag("residual"), role="formula", align="center", opacity=fade(1.6, 2.4, s2, s2 + 0.5),
                   during=(0.0, s2 + 0.5)),
              text((240.0, 282.0), say.tag("criterion"), role="formula", align="center",
                   opacity=fade(s2 + 0.5, s2 + 1.1, s4, s4 + 0.5), during=(s2 + 0.5, s4 + 0.5)),
              text((240.0, 268.0), say.tag("normal1"), role="formula", align="center", opacity=fade(s4 + 0.6, s4 + 1.4),
                   during=(s4 + 0.6, None)),
              text((240.0, 298.0), say.tag("normal2"), role="formula", align="center", opacity=fade(s4 + 1.4, s4 + 2.2),
                   during=(s4 + 1.4, None))]
    return say.scene(end, (0.0, s2, s3, s4), items)

def stepped(keys, glide: int):
    """A track whose first `glide` keys are joined linearly and every later key is a step (a jump, at its time)."""
    out = list(keys[:glide])
    for t, value in keys[glide:]:
        out += [(t, out[-1][1]), (t, value)]
    return track(*out, mode="linear")

def bar_corner(rise, bars, times):
    left, _, base = GAUGE
    return stepped([(rise[0], (left, base)), (rise[1], bars[0][0])] + [(t, bar[0]) for t, bar in zip(times[1:], bars[1:], strict=False)], 2)

def bar_size(rise, bars, times):
    _, wide, _ = GAUGE
    return stepped([(rise[0], (wide, 0.0)), (rise[1], bars[0][1])] + [(t, bar[1]) for t, bar in zip(times[1:], bars[1:], strict=False)], 2)

# ------------------------------------------------------------------------------ function
def function(say):
    p = PLOT
    s2, s3, end = 6.0, 17.0, 28.0
    best = best_line(interval_product())
    a0, b0 = START
    g0 = residual(a0, b0)
    items = [*axes(p, ("x", "y")),
             polyline(p.curve(target, 0.0, 1.0), "SLATE", width=2.5, opacity=fade(0.0, 0.6)),
             text((p.px(1.0) + 10, p.py(target(1.0)) - 12), say.tag("f"), color="SLATE", opacity=fade(0.4, 1.0))]
    # 2: the residuals widen to bars of width 1/N, N = 5, 10, 20; then the area between f and g
    counts = (5, 10, 20)
    shown = (s2 + 0.4, s2 + 3.4, s2 + 6.0, s2 + 8.6)          # each N from here; the area from the last
    for n, (start, stop) in zip(counts, zip(shown, shown[1:], strict=False), strict=False):
        width = p.px(1.0 / n) - p.px(0.0)
        for k in range(n):
            x = (k + 0.5) / n
            top, bottom = p.py(a0 + b0 * x), p.py(target(x))
            left = p.px(x) - width / 2
            grow = (start, start + 1.2) if n == counts[0] else (start, start + 0.01)
            corner = track((grow[0], (p.px(x), top)), (grow[1], (left, top)), mode="linear")
            size = track((grow[0], (0.0, bottom - top)), (grow[1], (width, bottom - top)), mode="linear")
            items.append(rect(corner, size, fill="GOLD", fill_opacity=0.22, stroke="GOLD", width=1.0 if n < 20 else 0.6,
                              opacity=fade(start, start + 0.01, stop, stop + 0.5) if n > counts[0] else
                              fade(start, start + 0.01, stop, stop + 0.5), during=(start, stop + 0.5)))
            if n > counts[0]:
                items.append(circle(p.at((x, target(x))), 2.5, fill="WHITE", opacity=fade(start, start + 0.3, stop, stop + 0.5),
                                    during=(start, stop + 0.5)))
    # 1: the five residuals (they become the first bars)
    for x in POINTS:
        items += [line(p.at((x, target(x))), p.at((x, a0 + b0 * x)), "GOLD", width=2.0,
                       opacity=fade(1.4, 1.9, shown[0], shown[0] + 0.4), during=(1.4, shown[0] + 0.4))]
    # 2, 3: the area between f and g, its line stepping down to the best line for the interval
    path = [(a0 + (best[0] - a0) * k / 8, b0 + (best[1] - b0) * k / 8) for k in range(9)]
    times = [shown[-1]] + [s3 + 0.8 + 0.6 * k for k in range(1, 9)]
    xs = [k / 64 for k in range(65)]
    def area(a, b):
        return tuple(p.at((x, target(x))) for x in xs) + tuple(p.at((x, a + b * x)) for x in reversed(xs))
    items.append(polygon(steps(*((t, area(a, b)) for t, (a, b) in zip(times, path, strict=False))), "GOLD", fill_opacity=0.22,
                         opacity=fade(shown[-1], shown[-1] + 0.6), during=(shown[-1], None)))
    # 3: the gauge of ‖f − g‖², down to its least
    left, wide, base = GAUGE
    most = integrated_error(a0, b0)
    bars = [gauge(integrated_error(a, b), most) for a, b in path]
    least = base - GAUGE_TALL * integrated_error(*best) / most
    rise = (s3 + 0.1, s3 + 0.7)
    items += [line((left - 8, base), (left + wide + 8, base), "DARK_GREY", width=1.0, opacity=fade(*rise), during=(rise[0], None)),
              rect(bar_corner(rise, bars, times), bar_size(rise, bars, times), fill="GOLD", fill_opacity=0.22, stroke="GOLD",
                   width=1.0, during=(rise[0], None)),
              text((left + wide / 2, base + 16), say.tag("error"), color="GOLD", align="center", opacity=fade(*rise),
                   during=(rise[0], None)),
              line((left - 8, least), (left + wide + 8, least), "TEAL", width=1.5, dash=(4, 3),
                   opacity=fade(times[-1], times[-1] + 0.4), during=(times[-1], None)),
              text((left + wide + 12, least), say.tag("least"), color="TEAL", opacity=fade(times[-1], times[-1] + 0.4),
                   during=(times[-1], None))]
    lines = [line_of(p, a, b) for a, b in path]
    items += [line(steps(*((t, l[0]) for t, l in zip(times, lines, strict=False))),
                   steps(*((t, l[1]) for t, l in zip(times, lines, strict=False))), "BLUE", width=2.5, opacity=fade(0.4, 1.0)),
              text(steps(*((t, (l[1][0] + 10, l[1][1] + 12)) for t, l in zip(times, lines, strict=False))), say.tag("g"),
                   color="BLUE", opacity=fade(0.8, 1.4))]
    for x in POINTS:
        items.append(circle(p.at((x, target(x))), 4.0, fill="WHITE", stroke="BACKGROUND", width=2.0,
                            opacity=fade(0.6, 1.0, shown[1], shown[1] + 0.5), during=(0.0, shown[1] + 0.5)))
    # the formulas under the plot
    items += [text((240.0, 282.0), say.tag("points"), role="formula", align="center", opacity=fade(1.6, 2.4, s2, s2 + 0.5),
                   during=(0.0, s2 + 0.5)),
              text((240.0, 282.0), say.tag("limit"), role="formula", align="center", opacity=fade(s2 + 0.5, s2 + 1.1, s3, s3 + 0.5),
                   during=(s2 + 0.5, s3 + 0.5)),
              text((240.0, 282.0), say.tag("criterion"), role="formula", align="center", opacity=fade(s3 + 0.5, s3 + 1.1),
                   during=(s3 + 0.5, None))]
    del g0
    return say.scene(end, (0.0, s2, s3), items)

# ------------------------------------------------------------------------------ orthogonal bases
BASIS_PLOT = Plot((52.0, 28.0, 200.0, 150.0), (-0.08, 1.08), (-1.2, 1.25))
INKS = ("TEAL", "PURPLE", "GREEN")             # φ₀, φ₁, φ₂: the laboratory's colours of the basis
CELL, CELL_GAP = 30.0, 4.0                     # px: a cell of the system and the gap between two
GRID = (318.0, 40.0)                           # px: the system's top-left cell
ROWS = (212.0, 240.0, 268.0)                   # px: the middle of each basis function's row (its name, its chip)
CHIP = (300.0, 158.0, 22.0)                    # px: a chip's left, width and height

def gram(basis) -> list[list[float]]:
    """⟨φᵢ, φⱼ⟩ on [0, 1]: the core's continuous inner product."""
    product = interval_product()
    return [[product(u, v) for v in basis] for u in basis]

def kept(kind: str) -> list[str]:
    """The status of each coefficient when the third function is added (the bench's chips): kept, changed or new."""
    before, after = best_space(kind, 2), best_space(kind, 3)
    return ["kept" if abs(a - b) <= 1e-9 * max(abs(a), abs(b)) + 1e-12 else "changed" for a, b in zip(before, after, strict=False)] + ["new"]

def orthogonal(say):
    p = BASIS_PLOT
    s2, s3, s4, end = 7.0, 15.0, 25.0, 34.0
    monomial, orthogonal_basis = KIND_BASIS["monomial"], KIND_BASIS["orthogonal"]
    turns = [k / 8 for k in range(9)]                            # 3: x turns into 2x − 1 (the laboratory's phi1(t))
    turned = [s3 + 0.8 + 0.5 * k for k in range(9)]
    items = [*axes(p, ("x", "y"))]
    # the basis curves
    items += [polyline(p.curve(one, 0.0, 1.0, 8), INKS[0], width=2.5, opacity=fade(0.2, 0.8)),
              polyline(steps(*((t, p.curve(phi1(turn), 0.0, 1.0, 8)) for t, turn in zip([0.0] + turned[1:], turns, strict=False))),
                       INKS[1], width=2.5, opacity=fade(0.6, 1.2)),
              polyline(p.curve(monomial[2], 0.0, 1.0), INKS[2], width=2.5, opacity=fade(s2 + 0.6, s2 + 1.2, s3, s3 + 0.6),
                       during=(s2 + 0.6, s3 + 0.6)),
              polyline(p.curve(orthogonal_basis[2], 0.0, 1.0), INKS[2], width=2.5, opacity=fade(s4 + 0.6, s4 + 1.2),
                       during=(s4 + 0.6, None))]
    # 3: the signed area of φ₀ φ₁ = 2x − 1 on each side of the axis
    signed = (turned[-1] + 0.4, turned[-1] + 1.0)
    half = 0.5
    for sign, (a, b) in (("minus", (0.0, half)), ("plus", (half, 1.0))):
        corners = (p.at((a, 0.0)), p.at((b, 0.0)), p.at((b if sign == "plus" else a, orthogonal_basis[1](b if sign == "plus" else a))))
        items += [polygon(corners, INKS[1], fill_opacity=0.35, opacity=fade(*signed, s4, s4 + 0.6), during=(signed[0], s4 + 0.6)),
                  text(((corners[0][0] + corners[1][0] + corners[2][0]) / 3, (corners[0][1] + corners[1][1] + corners[2][1]) / 3),
                       say.tag(sign), color="WHITE", align="center", halo=False, opacity=fade(signed[1], signed[1] + 0.4, s4, s4 + 0.6),
                       during=(signed[1], s4 + 0.6))]
    # the system's cells ⟨φᵢ, φⱼ⟩: filled where the product is not zero
    G2, G3 = gram(monomial[:2]), gram(monomial)
    O3 = gram(orthogonal_basis)
    G_turn = [gram((one, phi1(turn))) for turn in turns]
    third = (s2 + 0.6, s2 + 1.2)
    items.append(text((GRID[0] + (3 * CELL + 2 * CELL_GAP) / 2, GRID[1] - 18), say.tag("products"), align="center",
                      opacity=fade(0.6, 1.2)))
    for i in range(3):
        for j in range(3):
            corner = (GRID[0] + j * (CELL + CELL_GAP), GRID[1] + i * (CELL + CELL_GAP))
            filled = 0.55
            if i < 2 and j < 2:
                fills = [(0.0, filled if abs(G2[i][j]) > ZERO else 0.0)]
                fills += [(t, filled * abs(G[i][j]) / abs(G_turn[0][i][j])) for t, G in zip(turned[1:], G_turn[1:], strict=False)]
                fills += [(s4 + 0.6, filled if abs(O3[i][j]) > ZERO else 0.0)]
                during, opacity = None, fade(0.4, 1.0)
            else:
                fills = [(third[0], filled if abs(G3[i][j]) > ZERO else 0.0), (s4 + 0.6, filled if abs(O3[i][j]) > ZERO else 0.0)]
                during = (third[0], None)
                opacity = track((third[0], 0.0), (third[1], 1.0), (s3, 1.0), (s3 + 0.6, 0.0), (s4 + 0.6, 0.0), (s4 + 1.2, 1.0))
            edge = steps((0.0, "YELLOW"), (s3, "DARK_GREY"), (s4 + 0.6, "YELLOW")) if (i == 2 or j == 2) else "DARK_GREY"
            items.append(rect(corner, (CELL, CELL), fill="BLUE", fill_opacity=stepped_fill(fills), stroke=edge, width=1.5,
                              radius=3.0, opacity=opacity, during=during))
    # the rows: each function's name, then its coefficient's chip when the third function is added
    names = {0: [(0.0, "phi0")], 1: [(0.0, "phi1x"), (turned[-1], "phi1")], 2: [(s2 + 0.6, "phi2x"), (s4 + 0.6, "phi2")]}
    for i, keys in names.items():
        start = keys[0][0]
        if i < 2:
            opacity = fade(0.4 + 0.4 * i, 1.0 + 0.4 * i)
        else:
            opacity = track((s2 + 0.6, 0.0), (s2 + 1.2, 1.0), (s3, 1.0), (s3 + 0.6, 0.0), (s4 + 0.6, 0.0), (s4 + 1.2, 1.0))
        string = steps(*((t, say.tag(name)) for t, name in keys)) if len(keys) > 1 else say.tag(keys[0][1])
        items.append(text((p.box[0], ROWS[i]), string, color=INKS[i], opacity=opacity, during=(start, None)))
    for i, (before, after) in enumerate(zip(kept("monomial"), kept("orthogonal"), strict=False)):
        y = ROWS[i]
        left, wide, tall = CHIP
        shown = track((s2 + 1.8, 0.0), (s2 + 2.4, 1.0), (s3, 1.0), (s3 + 0.6, 0.0), (s4 + 1.8, 0.0), (s4 + 2.4, 1.0))
        ink = steps((s2 + 1.8, STATUS_INKS[before]), (s4 + 1.8, STATUS_INKS[after]))
        word = steps((s2 + 1.8, say.tag(f"chip_{before}", c=SUBSCRIPTS[i])), (s4 + 1.8, say.tag(f"chip_{after}", c=SUBSCRIPTS[i])))
        items += [rect((left, y - tall / 2), (wide, tall), stroke=ink, width=1.2, radius=tall / 2, opacity=shown,
                       during=(s2 + 1.8, None)),
                  text((left + 12, y), word, color=ink, opacity=shown, during=(s2 + 1.8, None))]
    # the formula under everything
    for name, (start, stop) in (("sum2", (0.0, s2)), ("sum3", (s2, s3)), ("orthogonal", (s3, s4)), ("alone", (s4, None))):
        appear = (1.4, 2.0) if start == 0 else (start + 0.4, start + 1.0)
        opacity = fade(*appear) if stop is None else fade(*appear, stop, stop + 0.4)
        items.append(text((240.0, 300.0), say.tag(name), role="formula", align="center", opacity=opacity,
                          during=(0.0 if start == 0 else start + 0.4, None if stop is None else stop + 0.4)))
    return say.scene(end, (0.0, s2, s3, s4), items)

SUBSCRIPTS = "₀₁₂"
STATUS_INKS = {"kept": "TEAL", "changed": "GOLD", "new": "WHITE"}

def stepped_fill(keys):
    """A fill opacity held at each value from its time (a step track)."""
    return steps(*keys)

SCENES = {"points": points, "function": function, "orthogonal": orthogonal}
