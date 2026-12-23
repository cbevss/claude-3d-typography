import json
import re

import pytest

import build_title
from conftest import ROOT

LOOKS = sorted((ROOT / "templates" / "looks").glob("*.json"))


@pytest.mark.parametrize("path", LOOKS, ids=lambda p: p.stem)
def test_look_has_the_keys_the_builder_reads(path):
    look = build_title.load_look(str(path))
    for part in ("face", "bevel", "side"):
        assert re.fullmatch(r"#[0-9a-f]{6}", look[part]["colour"])
        assert 0 <= look[part]["roughness"] <= 1 and look[part]["metallic"] in (0.0, 1.0)
    assert look["view_transform"] in ("Standard", "AgX")
    for light in look["lights"]:
        assert set(light) == {"name", "position", "size", "power", "colour"} and light["power"] > 0


def test_incomplete_look_is_refused(tmp_path):
    path = tmp_path / "look.json"
    path.write_text(json.dumps({"background": "#000000"}), encoding="utf-8")
    with pytest.raises(ValueError):
        build_title.load_look(str(path))


def test_colour_conversion_is_srgb_to_linear():
    assert build_title.linear("#ffffff") == (1.0, 1.0, 1.0)
    assert build_title.linear("#808080")[0] == pytest.approx(0.2158, abs=1e-3)
    with pytest.raises(ValueError):
        build_title.linear("#fff")


def test_example_dependencies_are_pinned_exactly():
    package = json.loads((ROOT / "examples/intermediate/three-title/package.json").read_text(encoding="utf-8"))
    for group in ("dependencies", "devDependencies"):
        for version in package[group].values():
            assert re.fullmatch(r"\d+\.\d+\.\d+", version)
