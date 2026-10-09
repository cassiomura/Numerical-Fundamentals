# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: palette.py
# ==============================================================================
"""
The colours of the application: a charcoal screen with a cool tint, cyan as the main accent, and the hues of
3Blue1Brown's manim (BLUE_C, YELLOW_C, TEAL_C, ...) as discreet extra colours. Each colour carries one meaning in a
chapter: blue (cyan) the function or the main object, yellow what is being computed now, teal the solution or what
converged, red an error or a divergence (drawn dashed too, never told by colour alone), gold a step or an increment,
slate a reference (the original function, an exact solution) drawn light under the method's answer. Plain data, shared by the window (gui.style), the
figures, the illustrations, the explorers and the labs.
"""
BACKGROUND = "#191C20"     # the page, and the figures drawn on it
CARD = "#1E2226"           # a raised card: the laboratories and their figures
WHITE = "#ECECEC"
GREY = "#8A939C"
DARK_GREY = "#434A51"
GRID = "#262D33"           # faint lines of the plane
SLATE = "#C3CCD5"          # a reference curve (the original function, an exact solution): light, under the answer
BLUE = "#58C4DD"
YELLOW = "#FFFF00"
TEAL = "#5CD0B3"
GREEN = "#83C167"
RED = "#FC6255"
GOLD = "#F0AC5F"
PURPLE = "#9A72AC"
MAROON = "#C55F73"

# Materials of the redesigned pages: surfaces told apart by tone, not by borders
TRACK = "#262C31"          # the track of a segmented control, a quiet button
HOVER = "#2C3338"          # a control under the pointer
PRESSED = "#343C43"        # a control while it is pressed: shown on the press, not on the release
PILL = "#3A434B"           # the chosen segment, a lighter material sliding on the track
LIFT = "#232830"           # a card under the pointer
FEA_TINT = "#1B2A30"       # an aside on finite elements (cyan tint)
CAUTION_TINT = "#2B2618"   # a caution (amber tint)
BRIDGE_TINT = "#251F2B"    # a bridge to another chapter (purple tint)
ALERT_TINT = "#3A2E17"     # the clipping alert over a plot
