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
from collections.abc import Callable
from dataclasses import dataclass

import matplotlib
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch

from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BACKGROUND, GOLD, GREY, WHITE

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


ILLUSTRATIONS: dict[str, Illustration] = {}     # every chapter is redesigned: none is left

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
