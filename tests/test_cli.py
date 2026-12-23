import json
import subprocess
import sys

import pytest

from conftest import BOLD, LIGHT, ROOT

SCRIPTS = ["fontmetrics.py", "font_to_typeface.py", "prepare_font.py", "legibility_check.py",
           "frames_to_preview.py", "build_title.py", "animate_letters.py"]
EXAMPLES = ["examples/make_previews.py", "examples/advanced/end_card.py"]


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=ROOT)


@pytest.mark.parametrize("path", [f"scripts/{name}" for name in SCRIPTS] + EXAMPLES)
def test_help(path):
    done = run(ROOT / path, "--help")
    assert done.returncode == 0, done.stderr
    assert "usage" in done.stdout


def check(*args):
    return run(ROOT / "scripts" / "legibility_check.py", *args)


def test_checker_passes_a_shallow_title_and_fails_a_deep_one():
    pytest.importorskip("fontTools")
    good = check("--font", BOLD, "--depth", 0.12, "--yaw", 18, "--pitch", 6, "--view-height", 5, "--json")
    assert good.returncode == 0, good.stdout
    assert all(r["status"] == "pass" for r in json.loads(good.stdout)["results"])
    bad = check("--font", LIGHT, "--depth", 0.8, "--yaw", 32)
    assert bad.returncode == 1 and "fail" in bad.stdout


def test_checker_from_plain_numbers_and_colours():
    done = check("--stem", 0.2, "--depth", 0.1, "--yaw", 30, "--face", "#ffffff", "--side", "#eeeeee",
                 "--background", "#000000", "--json")
    results = {r["check"]: r for r in json.loads(done.stdout)["results"]}
    assert results["face / side contrast"]["status"] == "warn"
    assert results["face / background contrast"]["value"] == 21.0
    assert done.returncode == 0
    assert check("--stem", 0.2, "--depth", 0.1, "--face", "#ffffff", "--side", "#eeeeee", "--strict").returncode == 1


def test_checker_flags_weight_change_and_small_pixels():
    done = check("--stem", 0.2, "--depth", 0.1, "--bevel", 0.03, "--view-height", 100, "--json")
    results = {r["check"]: r["status"] for r in json.loads(done.stdout)["results"]}
    assert results["stroke weight change from bevel and offset"] == "fail"
    assert results["thinnest stroke, px"] == "fail"


def test_checker_needs_a_stroke_width():
    assert check("--depth", 0.1).returncode == 2


def test_layout_cli_writes_json(tmp_path):
    pytest.importorskip("fontTools")
    out = tmp_path / "l.json"
    done = run(ROOT / "scripts" / "fontmetrics.py", "layout", "--font", BOLD, "--text", "To", "--out", out)
    assert done.returncode == 0, done.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["letters"][1]["kern"] == -251 and len(data["font_sha256"]) == 64
    assert 1.0 < data["width_in_caps"] < data["width"] / data["reference"]["y_max"]


def test_frames_to_preview(tmp_path):
    image = pytest.importorskip("PIL.Image")
    for i in range(3):
        image.new("RGB", (64, 36), (i * 80, 0, 0)).save(tmp_path / f"frame_{i:04d}.png")
    done = run(ROOT / "scripts" / "frames_to_preview.py", "--frames", tmp_path, "--gif", tmp_path / "a.gif",
               "--sheet", tmp_path / "sheet" / "s.png", "--width", 32)
    assert done.returncode == 0, done.stderr
    with image.open(tmp_path / "a.gif") as gif:
        assert gif.n_frames == 3 and gif.width == 32
    assert (tmp_path / "sheet" / "s.png").is_file()
