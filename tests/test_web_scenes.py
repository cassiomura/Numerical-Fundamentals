# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_web_scenes.py
# ==============================================================================
"""
The "How it works" scenes of the web version (web/scenes/, built by web/build.py write_scenes, played by
web/shell/scene.js): every scene registered is one the bench plans; its texts are written in both languages with the
same keys; each scene, in each language, keeps the rules of web/scenes/model.py (3 to 5 stages of at least 3 s, at most
40 s, captions of at most 110 characters, no number of more than 2 significant digits, every item inside the 480 x 320
stage, a picture at t = 0); a scene that breaks a rule is refused; the JSON the build writes is to_json's and the same
at every build; the player evaluates tracks as the model does and says only texts the bridge sends.
"""
import json
import re
import sys
from pathlib import Path

import pytest

from numerical_fundamentals import i18n

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SCENES = WEB / "scenes"
LANGUAGES = ("en", "pt_BR")
# The scenes the bench offers (each method a reader can pick; the conjugate gradient's convergence layer has none), by
# the module that writes them.
PLANNED = {
    "linear": ("elimination", "lu", "cholesky", "cg", "conditioning"),
    "sparse": ("fill_in",),
    "roots": ("fixed", "newton"),
    "fitting": ("points", "function", "orthogonal"),
    "interpolation": ("polynomial", "linear", "hermite"),
    "integration": ("trapezoidal", "simpson", "gauss_legendre"),
    "ode": ("euler", "rk4"),
}
# True once every planned scene is written: then a missing one fails instead of being reported as skipped.
ALL_WRITTEN = False

def package():
    """web/scenes/ as the package `scenes` (web/ is not a package), the same one web/build.py imports."""
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    import scenes
    return scenes

def load_build():
    from tests.test_web_build import load
    return load("build")

def registered() -> tuple[str, ...]:
    return package().keys()

def every_scene():
    return [(key, language) for key in registered() for language in LANGUAGES]

@pytest.fixture(scope="module")
def built() -> dict:
    return {(key, language): package().build(key, language) for key, language in every_scene()}

# ------------------------------------------------------------------------------ the registry and the texts
def test_every_registered_scene_is_planned_in_its_module() -> None:
    scenes = package()
    assert set(scenes.MODULES) == set(PLANNED)
    for key, (path, _) in scenes.builders().items():
        assert key in PLANNED[path.stem], (key, path.stem)

def test_every_planned_scene_has_a_builder() -> None:
    planned = {key for keys in PLANNED.values() for key in keys}
    missing = sorted(planned - set(registered()))
    if missing and not ALL_WRITTEN:
        pytest.skip(f"not written yet: {', '.join(missing)}")
    assert missing == []

def test_the_bench_offers_the_planned_scenes() -> None:
    from tests.test_web_build import load
    offered = getattr(load("bridge"), "SCENE_OF", None)
    if not isinstance(offered, dict):
        pytest.skip("the bridge names no SCENE_OF yet")
    assert set(offered.values()) == {key for keys in PLANNED.values() for key in keys}

def test_each_module_says_its_scenes_in_both_languages() -> None:
    """Every key in both languages, none empty; each scene has its title, example and one caption per stage; the
    captions are each language's own."""
    scenes = package()
    for path in sorted(SCENES.glob("*.json")):
        texts = json.loads(path.read_text(encoding="utf-8"))
        assert set(texts) == set(LANGUAGES), path.name
        assert set(texts["en"]) == set(texts["pt_BR"]), (path.name, sorted(set(texts["en"]) ^ set(texts["pt_BR"])))
        assert all(value.strip() for table in texts.values() for value in table.values()), path.name
        keys = {key for key, (where, _) in scenes.builders().items() if where == path}
        assert {name.split(".")[0] for name in texts["en"]} == keys, path.name
    for key in registered():
        english, portuguese = scenes.build(key, "en"), scenes.build(key, "pt_BR")
        assert len(english.stages) == len(portuguese.stages), key
        assert all(a.caption != b.caption for a, b in zip(english.stages, portuguese.stages, strict=False)), key

# ------------------------------------------------------------------------------ the rules, scene by scene
@pytest.mark.parametrize(("key", "language"), every_scene())
def test_a_scene_keeps_the_rules(built, key: str, language: str) -> None:
    model = package().model
    scene = built[(key, language)]
    assert scene.key == key and scene.language == language
    assert model.STAGES_FEWEST <= len(scene.stages) <= model.STAGES_MOST == 5 and model.STAGES_FEWEST == 3
    assert scene.duration <= model.LONGEST == 40
    starts = [stage.start for stage in scene.stages]
    assert starts[0] == 0 and all(end - start >= 3 for start, end in zip(starts, scene.ends(), strict=False))
    assert all(0 < len(stage.caption) <= 110 for stage in scene.stages)
    for string in model.texts_of(scene):
        assert not re.search(r"\d{3}", string), string                           # no run of 3 digits
        for decimal in re.findall(r"\d+\.\d+", string):                          # no decimal of 3 significant digits
            assert len(decimal.replace(".", "").lstrip("0")) <= 2, string
        assert model.long_numbers(string) == [], string
    assert model.frame(scene, 0.0).shapes, "the picture is empty at t = 0"
    for t in model.check_times(scene):
        for shape in model.frame(scene, t).shapes:
            x0, y0, x1, y1 = model.seen(shape)
            assert x0 >= -0.5 and y0 >= -0.5 and x1 <= 480.5 and y1 <= 320.5, (t, shape["kind"], (x0, y0, x1, y1))
    assert model.problems(scene) == []

@pytest.mark.parametrize(("key", "language"), every_scene())
def test_a_scene_names_only_the_palette_and_its_roles(built, key: str, language: str) -> None:
    model = package().model
    for each in built[(key, language)].items:
        for name in model.COLORED:
            for value in model.values_of(each.props.get(name)):
                assert value is None or value in model.COLORS, (key, value)
        if each.kind == "text":
            assert each.props["role"] in model.ROLES

# ------------------------------------------------------------------------------ the model
def test_long_numbers_are_those_of_three_significant_digits_or_more() -> None:
    model = package().model
    assert model.long_numbers("Q = 1.25, 0.125 and 125") == ["1.25", "0.125", "125"]
    assert model.long_numbers("h = 0.25, 16 times, 2m − 1, x₁₂₃, 10⁻⁸, 1/20, 2 × 2") == []

def test_a_scene_that_breaks_a_rule_is_refused() -> None:
    model = package().model
    still = [model.line((10, 10), (100, 10), "DARK_GREY")]

    def scene(stages, items=still, duration=12.0, example="Example"):
        return model.Scene("demo", "Demo", example, "en", duration, stages, tuple(items))

    three = (model.Stage(0, "One."), model.Stage(4, "Two."), model.Stage(8, "Three."))
    assert scene(three).duration == 12.0
    for stages, items, duration, example, said in (
            (three[:2], still, 12.0, "Example", "2 stages"),
            (three, still, 41.0, "Example", "lasts"),
            ((model.Stage(0, "One."), model.Stage(2, "Two."), model.Stage(8, "Three.")), still, 12.0, "Example", "lasts 2.00 s"),
            ((model.Stage(0, "x" * 111), *three[1:]), still, 12.0, "Example", "characters"),
            (three, still, 12.0, "Q = 1.72", "1.72"),
            (three, [model.text((470, 20), "too long a word"), *still], 12.0, "Example", "leaves"),
            (three, [model.circle((40, 40), 5, fill="BLUE", during=(1.0, None))], 12.0, "Example", "empty"),
            (three, [*still, model.circle(model.track((0, (40.0, 40.0)), (6, (600.0, 40.0))), 5, fill="BLUE")], 12.0,
             "Example", "leaves")):
        with pytest.raises(ValueError, match=re.escape(said)):
            scene(stages, items, duration, example)
    with pytest.raises(ValueError, match="colour"):
        model.line((0, 0), (1, 1), "MAGENTA")

def test_tracks_interpolate_as_the_player_does() -> None:
    model = package().model
    linear = model.track((1.0, 0.0), (3.0, 10.0), mode=model.LINEAR)
    smooth = model.track((1.0, (0.0, 0.0)), (3.0, (10.0, 20.0)))
    held = model.steps((0.0, "a"), (2.0, "b"))
    assert (linear.at(0.0), linear.at(1.5), linear.at(9.0)) == (0.0, 2.5, 10.0)
    assert smooth.at(1.5) == pytest.approx((10 * 0.15625, 20 * 0.15625))      # s = 1/4: s² (3 − 2s) = 5/32
    assert (held.at(1.99), held.at(2.0)) == ("a", "b")
    assert model.fade(1.0, 2.0, 4.0, 5.0).at(4.5) == pytest.approx(0.5)
    jump = model.track((0.0, 0.0), (1.0, 1.0), (1.0, 5.0), mode=model.LINEAR)
    assert (jump.at(0.99), jump.at(1.0)) == (pytest.approx(0.99), 5.0)
    with pytest.raises(ValueError):
        model.track((0.0, 0.0), (0.0, 1.0))
    with pytest.raises(ValueError):
        model.track((0.0, "a"), (1.0, "b"))
    item = model.circle(model.track((0.0, (1.234, 5.678)), (1.0, (2.0, 3.0))), 4.56, opacity=0.123)
    assert item.props["centre"].values[0] == (1.2, 5.7) and item.props["radius"] == 4.6 and item.props["opacity"] == 0.12

def test_the_player_evaluates_the_model_as_model_py_does() -> None:
    """scene.js mirrors model.py: its constants, the smoothstep, the step mode, the item's span, the stage's end."""
    model = package().model
    player = (WEB / "shell" / "scene.js").read_text(encoding="utf-8")
    assert f"const REST_END = {model.REST_END};" in player
    assert f"const OPACITY_LEAST = {model.OPACITY_LEAST};" in player
    assert f"const SIZE = [{model.STAGE[0]:g}, {model.STAGE[1]:g}];" in player
    for needed in ("share * share * (3 - 2 * share)", 'track.mode === "step"', "during[0] <= t && (during[1] === null || t < during[1])",
                   "data.stages[index + 1][0] - REST_END"):
        assert needed in player, needed

# ------------------------------------------------------------------------------ the build
def test_the_built_json_is_to_json_and_the_same_at_every_build(tmp_path) -> None:
    build, model = load_build(), package().model
    first = build.write_scenes(tmp_path / "a")
    second = build.write_scenes(tmp_path / "b")
    assert [path.relative_to(tmp_path / "a") for path in first] == [path.relative_to(tmp_path / "b") for path in second]
    assert all(a.read_bytes() == b.read_bytes() for a, b in zip(first, second, strict=False))
    assert len(first) == len(LANGUAGES) * len(registered())
    for path in first:
        language, key = path.parent.name, path.stem
        written = path.read_text(encoding="utf-8")
        assert written == model.to_json(package().build(key, language))
        assert model.to_json(model.from_json(written)) == written
        data = json.loads(written)
        assert set(data) == {"version", "key", "title", "example", "language", "duration", "size", "stages", "items",
                             "colors", "roles"}
        assert data["size"] == [480.0, 320.0] and data["key"] == key and data["language"] == language
        assert all(re.fullmatch(r"#[0-9A-F]{6}", ink) for ink in data["colors"].values())

def test_the_player_says_only_texts_the_bridge_sends_in_both_languages() -> None:
    from tests.test_web_build import load
    bridge = load("bridge")
    player = (WEB / "shell" / "scene.js").read_text(encoding="utf-8")
    read = set(re.findall(r"""\btext\(\s*"(scene_\w+)""", player)) | {f"scene_{state}" for state in ("play", "pause", "again")}
    assert read and read <= set(bridge.SHELL_TEXTS), sorted(read - set(bridge.SHELL_TEXTS))
    said = {}
    try:
        for language in LANGUAGES:
            i18n.set_language(language)
            said[language] = {name: i18n.get_text(bridge.SHELL_TEXTS[name]) for name in read | {"scene_button", "scene_named"}}
    finally:
        i18n.set_language("en")
    assert said["pt_BR"]["scene_button"] == "Como funciona?" and said["en"]["scene_button"] == "How it works"
    assert said["pt_BR"]["scene_stage"] == "Etapa {n} de {total}" and "{method}" in said["en"]["scene_named"]
    assert all(said["en"][name] != said["pt_BR"][name] for name in said["en"])
