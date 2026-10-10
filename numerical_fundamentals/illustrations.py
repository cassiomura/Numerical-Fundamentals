# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: illustrations.py
# ==============================================================================
"""
One still picture per topic, the idea of the method at a glance, in the style
of 3Blue1Brown: a dark screen, few elements, colour with a meaning (palette.py),
a short title above and the governing formula below. They are drawn with
matplotlib on a Figure (no pyplot, no Qt), and their numbers come from the
readable cores whenever a core computes them, so the picture shows what the
code does. The Overview shows them side by side, a topic page and the theory
panel show its own.
"""
import math
from collections.abc import Callable
from dataclasses import dataclass

import matplotlib
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch

from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.ode import euler
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, PURPLE, RED, TEAL, WHITE, YELLOW

matplotlib.rcParams.update({"mathtext.fontset": "cm"})
TEXT_FONT = ["cmr10", "DejaVu Serif"]     # Computer Modern, shipped with matplotlib; DejaVu for the letters it lacks (accents)

@dataclass(frozen=True)
class Illustration:
    title: str
    caption: str              # the governing formula (mathtext)
    draw: Callable            # draw(ax): the picture on an axes without frame

def _plane(ax, xlim, ylim, axes: bool = True) -> None:
    """manim's simplest NumberPlane: two thin grey axes, no frame, no ticks."""
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor(BACKGROUND)
    for spine in ax.spines.values():
        spine.set_visible(False)
    if axes:
        ax.axhline(0, color=GREY, lw=1.0, zorder=0)
        ax.axvline(0, color=GREY, lw=1.0, zorder=0)

def _label(ax, x, y, text, color=WHITE, size=12, **kwargs) -> None:
    ax.text(x, y, text, color=color, fontsize=size, fontfamily=TEXT_FONT, **kwargs)

def _dot(ax, x, y, color=WHITE, size=6, zorder=5) -> None:
    ax.plot([x], [y], "o", color=color, ms=size, zorder=zorder)

def _arrow(ax, start, end, color=GOLD, width=1.6) -> None:
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, color=color, lw=width, zorder=4))


# ------------------------------------------------------------------------------ ordinary differential equations
def _euler(ax) -> None:
    solution = euler(lambda t, y: y, 0.0, [1.0], 0.5, 4)
    _plane(ax, (-0.15, 2.55), (-0.3, 7.8))
    ts = np.linspace(0, 2.1, 200)
    ax.plot(ts, np.exp(ts), color=BLUE, lw=2.6)
    points = [(t, float(y[0])) for t, y in solution]
    ax.plot(*zip(*points, strict=True), color=YELLOW, lw=2)
    for t, y in points:
        _dot(ax, t, y, YELLOW, 6)
    t, y = points[-1]
    ax.plot([t, t], [y, math.exp(t)], color=RED, lw=1.6, ls=(0, (3, 2)))
    _label(ax, t + 0.06, (y + math.exp(t)) / 2, "error", RED, 11, va="center")
    _label(ax, 1.9, 7.3, r"$y(t)$", BLUE, 13, ha="right")
    _label(ax, 2.5, 0.4, "the slope at the start of each step", YELLOW, 10, ha="right")

def _runge_kutta(ax) -> None:
    h, y0 = 1.0, 1.0                              # y' = y: each slope is the value where it is taken
    K1 = y0
    K2 = y0 + h / 2 * K1
    K3 = y0 + h / 2 * K2
    K4 = y0 + h * K3
    y1 = y0 + h / 6 * (K1 + 2 * K2 + 2 * K3 + K4)
    _plane(ax, (-0.15, 1.35), (0.75, 3.0), axes=False)
    for t in (0, h / 2, h):
        ax.axvline(t, color=DARK_GREY, lw=1.0, zorder=0)
    ts = np.linspace(-0.05, 1.15, 200)
    ax.plot(ts, np.exp(ts), color=BLUE, lw=2.4)
    for (t, y, slope, color, name, side) in ((0, y0, K1, YELLOW, "K_1", 1), (h / 2, y0 + h / 2 * K1, K2, GOLD, "K_2", -1),
                                              (h / 2, y0 + h / 2 * K2, K3, TEAL, "K_3", -1),
                                              (h, y0 + h * K3, K4, PURPLE, "K_4", 1)):
        dt = 0.07
        ax.plot([t - dt, t + dt], [y - slope * dt, y + slope * dt], color=color, lw=3)
        _dot(ax, t, y, color, 6)
        _label(ax, t + side * 0.1, y, rf"${name}$", color, 13, ha="left" if side > 0 else "right", va="center")
    _dot(ax, h, y1, WHITE, 8, 6)
    _label(ax, h + 0.1, y1 - 0.17, r"$y_1$", WHITE, 13, va="center")
    _label(ax, 0, 0.8, r"$t_l$", GREY, 12, ha="center")
    _label(ax, h / 2, 0.8, r"$t_l + h/2$", GREY, 12, ha="center")
    _label(ax, h, 0.8, r"$t_l + h$", GREY, 12, ha="center")

ILLUSTRATIONS = {
    "euler": Illustration("Follow the slope, step by step", r"$y_{l+1} = y_l + h\,F(t_l,\,y_l)$", _euler),
    "runge_kutta": Illustration("Four slopes in one step", r"$y_{l+1} = y_l + \dfrac{h}{6}\,(K_1 + 2K_2 + 2K_3 + K_4)$",
                                _runge_kutta),
}

def draw_illustration(figure: Figure, topic: str, title_size: float = 13, caption_size: float = 13,
                      titled: bool = True) -> None:
    """The still picture of a topic on a figure: its title above (unless a headline beside it already says it), the
    picture, its formula below."""
    illustration = ILLUSTRATIONS[topic]
    figure.clear()
    figure.set_facecolor(BACKGROUND)
    ax = figure.add_axes((0.04, 0.2, 0.92, 0.66 if titled else 0.76))
    illustration.draw(ax)
    if titled:
        figure.text(0.5, 0.96, get_text(f"illustration.{topic}.title", illustration.title), ha="center", va="top", color=WHITE,
                    fontsize=title_size, fontfamily=TEXT_FONT)
    figure.text(0.5, 0.04, get_text(f"illustration.{topic}.caption", illustration.caption), ha="center", va="bottom", color=WHITE,
                fontsize=caption_size)
