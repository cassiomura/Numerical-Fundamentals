# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: bench.py
# ==============================================================================
"""
What the web's bench says besides the laboratory's own figure and controls: the question the chapter asks in the state on
screen, the rule (a formula) under the control that chooses the method, the scenes of "How it works" the state offers,
at most one block beside a control (correct digits, weights, the ruler of h*lambda) and the strip under the figure (at most
three readings the figure does not draw). Everything is computed from the laboratory's own state, with no extra solve
where the state already holds the number; only the bars of chapter 4 (the largest error against n) are computed apart,
once for each (strategy, distribution), and kept.

    build(chapter_key, lab, state, settings) -> dict

The dictionary has always the same keys (web/README.md, "The view"):

    question  one line, in the language on screen
    rules     [{"text", "name", "color"}]            color: the name of a palette colour, or None
    scenes    [{"key", "name", "place"}]             "How it works" scenes offered, the first one the bar's; place: the
                                                     control that carries the pill
    block     None or {"kind": "digits" | "weights" | "ruler", ...}
    strip     [{"kind": "text", "label", "value"} | {"kind": "chips", "label", "chips": [{"name", "status", "word"}]} |
               {"kind": "bars", "label", "bars": [0..1], "current", "color"}]

SERIES names the controls whose values are lessons in an order (the view's `series` flag of a `buttons` control).

Numbers go through short(): at most three significant digits (chapter 5's Q has four), the laboratory's minus sign and its
form 8.4 × 10⁻¹⁰ under 10⁻³. This module imports the laboratories' modules and no Qt: it is shipped with the bridge.
"""
import math

from numerical_fundamentals import palette
from numerical_fundamentals.explorers import interpolation, ode, roots
from numerical_fundamentals.explorers.integration import COLORS as RULE_COLORS
from numerical_fundamentals.explorers.integration import SUPERSCRIPTS, method_name, sub
from numerical_fundamentals.i18n import get_text

DIGITS_MOST = 15                # the correct digits drawn: from 0 to this
RK4_EDGE = 2.79                 # |R(-h lambda)| = 1 for RK4 on the real axis: the edge of its stable zone, 2.7853...
RULER_MOST = 4                  # h lambda goes up to 4 (h = 4/N, lambda up to 4 over N from 4)
BAR_LEAST = 0.04                # the shortest bar of the error against n: a computed zero is still seen
ROUND_OFF = 1e-12               # a squared error under this is round-off: the bench writes "≈ 0"
SCENE_OF = {"elimination": "elimination", "lu": "lu", "cholesky": "cholesky", "cg": "cg", "conditioning": "conditioning",
            "fixed": "fixed", "newton": "newton", "points": "points", "function": "function", "monomial": "orthogonal",
            "orthogonal": "orthogonal", "polynomial": "polynomial", "linear": "linear", "hermite": "hermite",
            "trapezoidal": "trapezoidal", "simpson": "simpson", "gauss_legendre": "gauss_legendre", "euler": "euler",
            "rk4": "rk4", "fill_in": "fill_in"}
# The controls whose values are LESSONS of one chapter, in the order the chapter tells them (first understand, then
# explore, then check): the page draws them as a numbered sequence of steps, every step open at any time. Every other
# choice of a laboratory (a method, a strategy, a rule, a function, a basis) is a set of options side by side.
# (laboratory key, control key); the control is a `buttons` control (tests/test_web.py).
SERIES = frozenset({("linear.overview", "stage"), ("least_squares.overview", "mode")})
HUES = {palette.GOLD: "GOLD", palette.BLUE: "BLUE", palette.GREEN: "GREEN", palette.SLATE: "SLATE", palette.TEAL: "TEAL",
        palette.RED: "RED"}
SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

bars_known: dict[tuple, tuple[float, ...]] = {}         # (strategy, distribution) -> the heights of the bars

# ------------------------------------------------------------------------------
# Numbers
# ------------------------------------------------------------------------------
def short(x: float, digits: int = 3) -> str:
    """A reading of the bench: `digits` significant digits (trailing zeros dropped), a minus sign, and the form
    8.4 × 10⁻¹⁰ for what is under 10⁻³ (or from 10⁴ on)."""
    if x != x:
        return "nan"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    if x == 0:
        return "0"
    if 1e-3 <= abs(x) < 1e4:
        text = f"{float(f'{x:.{digits}g}'):g}"
    else:
        mantissa, exponent = f"{x:.{digits - 1}e}".split("e")
        text = f"{float(mantissa):g} × 10{str(int(exponent)).translate(SUPERSCRIPTS)}"
    return text.replace("-", "−")

def power_of_ten(x: float) -> str:
    """The nearest power of ten, "~10⁴"."""
    return "~10" + str(round(math.log10(x))).translate(SUPERSCRIPTS)

def hue(color: str) -> str:
    return HUES[color]

def empty() -> dict:
    return {"question": "", "rules": [], "scenes": [], "block": None, "strip": []}

def text(label: str, value: str) -> dict:
    return {"kind": "text", "label": label, "value": value}

def rule(key: str, name: str, color: str | None = None) -> dict:
    return {"text": get_text(f"web.bench.rule.{key}"), "name": name, "color": color}

def scene(reading: str, name: str, place: str) -> list:
    return [{"key": SCENE_OF[reading], "name": name, "place": place}] if reading in SCENE_OF else []

# ------------------------------------------------------------------------------
# Chapter 1: linear systems (and the two layers apart)
# ------------------------------------------------------------------------------
def linear(lab, s, settings) -> dict:
    stage = settings["stage"]
    out = empty()
    if stage == "understand":
        out["question"] = get_text("web.bench.q.linear_understand")
    elif stage == "assess":
        out["question"] = get_text("web.bench.q.linear_assess")
        name = get_text("lab.lin.stage.assess")
        out["rules"] = [rule("conditioning", name)]
        out["scenes"] = scene("conditioning", name, "stage")
        eps = s.eps
        cosine = 2 * (1 - eps) / (1 + (1 - eps) ** 2)                 # the rows (1, 1 - eps) and (1 - eps, 1)
        angle = math.degrees(math.acos(min(max(cosine, -1.0), 1.0)))
        value = "< 1°" if angle < 1 else f"≈ {short(angle, 2)}°"
        out["strip"] = [text(get_text("web.bench.angle"), value)]
    else:
        method = settings["method"]
        name = get_text(f"lab.lin.method.{method}")
        out["question"] = get_text(f"web.bench.q.linear_{method}")
        out["rules"] = [rule(method, name)]
        out["scenes"] = scene(method, name, "method")
    return out

def fill_in(lab, s, settings) -> dict:
    out = empty()
    out["question"] = get_text("web.bench.q.fill_in")
    out["scenes"] = scene("fill_in", get_text("lab.fill.window.title"), "order")
    out["strip"] = [text(metric.title, metric.value) for metric in lab.metrics(s)[:3]]
    return out

def cg_convergence(lab, s, settings) -> dict:
    out = empty()
    out["question"] = get_text("web.bench.q.cg")
    out["strip"] = [text(get_text("web.bench.cg_kappa"), f"{power_of_ten(s.kappa)} → {power_of_ten(s.kappa_jacobi)}"),
                    text(get_text("web.bench.cg_iterations"), f"{s.plain.iterates} → {s.jacobi.iterates}")]
    return out

# ------------------------------------------------------------------------------
# Chapter 2: roots
# ------------------------------------------------------------------------------
def correct_digits(run, root: float) -> list[int]:
    """floor(-log10 |x_k - r|) for every iterate, between 0 and DIGITS_MOST."""
    found = []
    for x in run.iterates:
        error = abs(x - root)
        found.append(DIGITS_MOST if error == 0 else min(max(math.floor(-math.log10(error)), 0), DIGITS_MOST))
    return found

def roots_bench(lab, s, settings) -> dict:
    out = empty()
    names = {name: get_text(f"lab.roots.method.{name}") for name in ("fixed", "newton")}
    colors = {"fixed": "GOLD", "newton": "BLUE"}
    out["question"] = get_text("web.bench.q.roots")
    out["rules"] = [rule(s.method, names[s.method], colors[s.method])]
    out["scenes"] = scene(s.method, names[s.method], "method")
    runs = {"fixed": s.fixed, "newton": s.newton}
    out["block"] = {"kind": "digits", "title": get_text("web.bench.digits"), "most": DIGITS_MOST,
                    "rows": [{"name": names[name], "color": colors[name], "values": correct_digits(runs[name], roots.ROOT)}
                             for name in runs]}
    strip = []
    for name, run in runs.items():
        error = abs(run.iterates[-1] - roots.ROOT)
        reading = f"|x{sub(run.last)} − r| " + ("= 0" if error == 0 else f"≈ {short(error, 2)}")
        strip.append(text(names[name], reading))
    strip.append(text(get_text("web.bench.stop"), f"|f(xₖ)| < 10{str(-8).translate(SUPERSCRIPTS)}"))
    out["strip"] = strip
    return out

# ------------------------------------------------------------------------------
# Chapter 3: least squares
# ------------------------------------------------------------------------------
def chips_of(lab, s, settings) -> dict:
    """One chip for each coefficient: kept, recomputed, or the new one, against the state with one function less."""
    names = ["c" + str(i).translate(SUBSCRIPTS) for i in range(s.count)]
    before = lab.state(dict(settings) | {"count": s.count - 1}).c if s.count > 1 else ()
    chips = []
    for i, name in enumerate(names):
        if i == s.count - 1:
            status = "new"
        else:
            a, b = before[i], s.c[i]
            status = "kept" if abs(a - b) <= 1e-9 * max(abs(a), abs(b)) + 1e-12 else "changed"
        chips.append({"name": name, "status": status, "word": get_text(f"web.bench.chip.{status}")})
    return {"kind": "chips", "label": get_text("web.bench.chips"), "chips": chips}

def squared_error(value: float) -> str:
    """‖f − g‖² as the bench writes it: "≈ 0" where only round-off is left (f lies in the span of the basis)."""
    return "≈ 0" if abs(value) < ROUND_OFF else short(value)

def least_squares_bench(lab, s, settings) -> dict:
    out = empty()
    mode = s.mode
    out["question"] = get_text(f"web.bench.q.ls_{mode}")
    if mode == "basis":
        terms = " + ".join("c" + str(i).translate(SUBSCRIPTS) + "φ" + str(i).translate(SUBSCRIPTS) for i in range(s.count))
        out["rules"] = [{"text": f"g = {terms}", "name": get_text("lab.ls.mode.basis"), "color": None}]
        out["scenes"] = scene(s.kind, get_text(f"lab.ls.kind.{s.kind}"), "mode")
        out["strip"] = [chips_of(lab, s, settings), text("‖f − g‖²", squared_error(s.E))]
    else:
        out["rules"] = [rule(mode, get_text(f"lab.ls.mode.{mode}"))]
        out["scenes"] = scene(mode, get_text(f"lab.ls.mode.{mode}"), "mode")
        out["strip"] = [text("S = Σ rᵢ²", short(s.S))] if mode == "points" else [text("‖f − g‖²", squared_error(s.E))]
    return out

# ------------------------------------------------------------------------------
# Chapter 4: interpolation
# ------------------------------------------------------------------------------
def error_bars(lab, strategy: str, distribution: str) -> tuple[float, ...]:
    """The largest sampled error for n = 3 ... 21 as heights between 0.04 and 1, one scale for every strategy."""
    key = (strategy, distribution)
    if key not in bars_known:
        heights = []
        for n in range(3, 22):
            error = lab.cache.get(strategy, distribution, n).error
            height = (math.log10(error) + 3) / 5 if error > 0 else 0.0
            heights.append(round(min(max(height, BAR_LEAST), 1.0), 4))
        bars_known[key] = tuple(heights)
    return bars_known[key]

def interpolation_bench(lab, s, settings) -> dict:
    out = empty()
    strategy = s.strategy
    color = hue(interpolation.COLORS[strategy])
    name = get_text(f"lab.interp.strategy_button.{strategy}")
    out["question"] = get_text(f"web.bench.q.interp_{strategy}")
    out["rules"] = [rule(strategy, name, color)]
    out["scenes"] = scene("polynomial" if strategy == "lagrange" else strategy, name, "strategy")
    data = get_text("lab.interp.metric.data_values" if s.active.slopes is None else "lab.interp.metric.data_slopes", n=s.n)
    out["strip"] = [text(get_text("web.bench.error_max"), short(s.active.error)), text(get_text("web.bench.data_used"), data)]
    if s.distribution != "custom":
        out["strip"].append({"kind": "bars", "label": get_text("web.bench.bars"), "bars": list(error_bars(lab, strategy, s.distribution)),
                             "current": s.n - 3, "color": color})
    return out

# ------------------------------------------------------------------------------
# Chapter 5: integration
# ------------------------------------------------------------------------------
def integration_bench(lab, s, settings) -> dict:
    out = empty()
    out["question"] = get_text("web.bench.q.quad_errors" if s.view == "errors" else "web.bench.q.quad_rules")
    out["scenes"] = scene(s.method, method_name(s.method), "method")
    a, b = s.item.a, s.item.b
    largest = max(max(run.weights) for run in s.runs)
    rows = [{"name": method_name(run.method), "color": hue(RULE_COLORS[run.method]), "focus": run.method == s.method,
             "nodes": [round((x - a) / (b - a), 4) for x in run.nodes],
             "sizes": [round(math.sqrt(max(w, 0.0) / largest), 4) for w in run.weights]} for run in s.runs]
    out["block"] = {"kind": "weights", "title": get_text("web.bench.weights"), "rows": rows}
    out["strip"] = [text(get_text("web.bench.q", rule=method_name(s.method)), "≈ " + short(s.run.value, 4))]
    return out

# ------------------------------------------------------------------------------
# Chapter 6: ODEs
# ------------------------------------------------------------------------------
ZONES = ((0, 1, "decays"), (1, 2, "alternating"), (2, 4, "grows"))

def ode_bench(lab, s, settings) -> dict:
    out = empty()
    out["question"] = get_text("web.bench.q.ode")
    order = [run.method for run in s.runs]
    if s.focus:
        order.sort(key=lambda method: method != s.focus)
    out["rules"] = [rule(method, ode.method_name(method), "GOLD" if method == "euler" else "BLUE") for method in ode.METHODS]
    out["scenes"] = [item for method in order for item in scene(method, ode.method_name(method), "rules")]
    q = s.runs[0].q
    out["block"] = {"kind": "ruler", "label": f"h·λ = {short(q, 2)}", "value": q, "most": RULER_MOST,
                    "zones": [{"from": low, "to": high, "word": get_text(f"web.bench.zone.{word}")} for low, high, word in ZONES],
                    "marks": [{"at": RK4_EDGE, "name": ode.method_name("rk4"), "color": "BLUE"}]}
    out["strip"] = [text(ode.method_name(run.method), get_text("web.bench.cost", error=short(run.error), n=run.evaluations))
                    for run in s.runs]
    return out

BUILDERS = {"linear.overview": linear, "linear.fill_in": fill_in, "linear.cg": cg_convergence, "roots.overview": roots_bench,
            "least_squares.overview": least_squares_bench, "interpolation.overview": interpolation_bench,
            "integration.overview": integration_bench, "ode.overview": ode_bench}

def build(chapter_key: str, lab, state, settings: dict) -> dict:
    """The bench of a laboratory in the state on screen (empty while there is no state)."""
    if state is None or chapter_key not in BUILDERS:
        return empty()
    return BUILDERS[chapter_key](lab, state, settings)
