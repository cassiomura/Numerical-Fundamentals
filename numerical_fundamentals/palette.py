# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: palette.py
# ==============================================================================
"""
The colours of the application: a slate screen (the LAB's, the face of the whole product: cae_fundamentals/theme.py),
cyan as the main accent, and the hues of 3Blue1Brown's manim (BLUE_C, YELLOW_C, TEAL_C, ...) as discreet extra
colours. Each colour carries one meaning in a chapter: blue (cyan) the function or the main object, yellow what is
being computed now, teal the solution or what converged, red an error or a divergence (drawn dashed too, never told by
colour alone), gold a step or an increment, slate a reference (the original function, an exact solution) drawn light
under the method's answer. Plain data, shared by the window (gui.style), the cover and the laboratories.
"""
from cae_fundamentals import theme

BACKGROUND = theme.SURFACE # the page, and the figures drawn on it
WHITE = "#ECECEC"
GREY = "#8A939C"
DARK_GREY = "#434A51"
SLATE = "#C3CCD5"          # a reference curve (the original function, an exact solution): light, under the answer
BLUE = "#58C4DD"
YELLOW = "#FFFF00"
TEAL = "#5CD0B3"
GREEN = "#83C167"
RED = "#FC6255"
GOLD = "#F0AC5F"
PURPLE = "#9A72AC"
MAROON = "#C55F73"

def tone(red: int, green: int, blue: int) -> str:
    """A material of the pages: BACKGROUND lifted by the same steps as before the LAB's colours, so that the surfaces
    keep telling themselves apart by tone (the steps were measured on the former background, #191C20)."""
    channels = (int(BACKGROUND[i:i + 2], 16) + step for i, step in zip((1, 3, 5), (red, green, blue), strict=True))
    return "#" + "".join(f"{min(max(channel, 0), 255):02X}" for channel in channels)

# Materials of the pages: surfaces told apart by tone, not by borders
CARD = tone(5, 6, 6)            # a raised card: the laboratories and their figures
TRACK = tone(13, 16, 17)        # the track of a segmented control, a quiet button
HOVER = tone(19, 23, 24)        # a control under the pointer
PRESSED = tone(27, 32, 35)      # a control while it is pressed: shown on the press, not on the release
PILL = tone(33, 39, 43)         # the chosen segment, a lighter material sliding on the track
LIFT = tone(10, 12, 16)         # a card under the pointer
FEA_TINT = tone(2, 14, 16)      # an aside on finite elements (cyan tint)
CAUTION_TINT = tone(18, 10, -8) # a caution (amber tint)
BRIDGE_TINT = tone(12, 3, 11)   # a bridge to another chapter (purple tint)
ALERT_TINT = tone(33, 18, -9)   # the clipping alert over a plot
