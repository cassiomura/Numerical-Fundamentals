# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: __init__.py
# ==============================================================================
"""
The "How it works" scenes, built at build time only (web/build.py write_scenes writes scenes/<language>/<key>.json; no
module of this package is in app.zip). The model and the rules of a scene are model.py's docstring.

THE REGISTRY: each scene module of MODULES (web/scenes/<name>.py, its texts in web/scenes/<name>.json) defines
SCENES = {key: builder}, a builder a function of the scene's Texts (`say`) that returns its Scene. A module not written
yet is skipped, never an error; a key registered twice stops the build. builders() finds them once, keys() lists them,
build(key, language) makes one scene in one language.
"""
import importlib
import importlib.util
from functools import cache
from pathlib import Path

from .model import Scene, Texts

MODULES = ("linear", "sparse", "roots", "fitting", "interpolation", "integration", "ode")
HERE = Path(__file__).resolve().parent

@cache
def builders() -> dict:
    """Every scene a module registers, by key: (the module's texts file, its builder)."""
    found = {}
    for name in MODULES:
        module_name = f"{__name__}.{name}"
        if importlib.util.find_spec(module_name) is None:
            continue
        module = importlib.import_module(module_name)
        for key, builder in getattr(module, "SCENES", {}).items():
            if key in found:
                raise ValueError(f"the scene {key!r} is registered twice ({name} and {found[key][0].stem})")
            found[key] = (HERE / f"{name}.json", builder)
    return found

def keys() -> tuple[str, ...]:
    """The keys of every scene registered, in their order."""
    return tuple(sorted(builders()))

def build(key: str, language: str) -> Scene:
    """The scene `key` in `language` ("en" or "pt_BR")."""
    path, builder = builders()[key]
    made = builder(Texts(path, key, language))
    if made.key != key or made.language != language:
        raise ValueError(f"the builder of {key!r} returned {made.key!r} in {made.language!r}")
    return made
