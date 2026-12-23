"""Runs real Blender. Skipped unless blender is on PATH, or BLENDER or BLENDER_CMD is set."""
import json
import subprocess

import pytest

from conftest import BOLD, LIGHT, ROOT, blender_command

pytestmark = pytest.mark.skipif(blender_command() is None, reason="Blender not available")

PROBE = '''
import json, sys
sys.path.insert(0, SCRIPTS)
import bpy, bpytype, animate_letters
bpy.ops.wm.read_factory_settings(use_empty=True)
font = bpytype.load_font(FONT)
out = {}
a = bpytype.measure("A", font)[1][0]
v = bpytype.measure("V", font)[1][0]
out["pair_gap"] = bpytype.measure("AV", font)[1][0] - v
out["pens"] = bpytype.pen_positions("AVA", font)
out["cap_at_size_1"] = bpytype.measure("H", font)[1][1]
flat = bpytype.text_mesh("H", font, extrude=0.1, bevel=0.02)
out["depth"] = bpytype.extent(flat)[1][2] - bpytype.extent(flat)[0][2]
out["open_before"] = bpytype.non_manifold(flat)
out["open_after"] = bpytype.weld(flat, 1e-5)
root, letters, report = bpytype.build_letters("AV o", font, cap_height=2.0, depth=0.4, bevel=0.0, materials=[])
out["report"] = report
rest = [tuple(o.location) for o in letters]
schedule = animate_letters.animate(letters, "flip", duration=6, total=10, order="centre")
bpy.context.scene.frame_set(max(s["end"] for s in schedule))
out["drift"] = max(abs(a - b) for o, r in zip(letters, rest) for a, b in zip(o.location, r))
out["tilt"] = max(abs(o.rotation_euler.x) for o in letters)
bpy.context.scene.frame_set(1)
out["hidden_at_start"] = sum(o.hide_render for o in letters)
late_root, late, _ = bpytype.build_letters("AVA", font, cap_height=1.0, depth=0.2, bevel=0.0, materials=[])
animate_letters.animate(late, "rise", duration=4, total=6, order="centre", start=10)
bpy.context.scene.frame_set(9)
out["hidden_before_late_start"] = sum(o.hide_render for o in late)
bpy.context.scene.frame_set(16)
out["hidden_at_rest"] = sum(o.hide_render for o in late)
print("RESULT " + json.dumps(out))
'''


def blender(*args):
    return subprocess.run([*blender_command(), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    script = tmp_path_factory.mktemp("probe") / "probe.py"
    header = f"SCRIPTS = {str(ROOT / 'scripts')!r}\nFONT = {str(BOLD)!r}\n"
    script.write_text(header + PROBE, encoding="utf-8")
    done = blender("--python-exit-code", "1", "--python", script)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    line = next(line for line in done.stdout.splitlines() if line.startswith("RESULT "))
    return json.loads(line[7:])


def test_text_objects_ignore_font_kerning(probe):
    assert probe["pair_gap"] == pytest.approx(1461 / 2529, abs=1e-4)
    assert probe["pens"][1] == pytest.approx(1461 / 2529, abs=1e-4)


def test_size_is_the_font_bounding_box_height(probe):
    assert probe["cap_at_size_1"] == pytest.approx(1490 / 2529, abs=1e-4)


def test_depth_and_welding(probe):
    assert probe["depth"] == pytest.approx(0.24, abs=1e-5)
    assert probe["open_before"] > 0 and probe["open_after"] == 0


def test_built_letters(probe):
    report = probe["report"]
    assert [r["char"] for r in report["letters"]] == ["A", "V", "o"]
    assert report["letters"][2]["word"] == 1
    for r in report["letters"]:
        assert r["non_manifold_edges"] == 0
        assert r["depth"] == pytest.approx(0.4, abs=1e-5)
    assert report["letters"][0]["top"] == pytest.approx(2.0, abs=0.01)
    assert report["letters"][0]["left"] == pytest.approx(-report["letters"][-1]["right"], abs=1e-4)


def test_animation_lands_on_rest(probe):
    assert probe["drift"] < 1e-5 and probe["tilt"] < 1e-5
    assert probe["hidden_at_start"] == 2


def test_no_letter_shows_before_a_delayed_entrance(probe):
    assert probe["hidden_before_late_start"] == 3 and probe["hidden_at_rest"] == 0


def test_cli_build_save_animate_and_report(tmp_path):
    layout = tmp_path / "layout.json"
    import fontmetrics

    layout.write_text(json.dumps(fontmetrics.layout(fontmetrics.open_font(BOLD), "AVATAR")), encoding="utf-8")
    blend, report = tmp_path / "t.blend", tmp_path / "r.json"
    done = blender("--python-exit-code", "1", "--python", ROOT / "scripts" / "build_title.py", "--",
                   "--text", "AVATAR", "--font", BOLD, "--layout", layout, "--save", blend,
                   "--report", report, "--strict")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["kerning"] is True and len(data["letters"]) == 6
    moved = tmp_path / "a.blend"
    done = blender(blend, "--python-exit-code", "1", "--python", ROOT / "scripts" / "animate_letters.py", "--",
                   "--preset", "rise", "--save", moved)
    assert done.returncode == 0 and moved.is_file(), done.stdout[-3000:]


def test_two_lines_frame_rate_alpha_and_framing(tmp_path):
    image = pytest.importorskip("PIL.Image")
    report, still = tmp_path / "r.json", tmp_path / "t.png"
    done = blender("--python-exit-code", "1", "--python", ROOT / "scripts" / "build_title.py", "--",
                   "--text", "GO", "--text", "on time", "--font", BOLD, "--line-scale", 1, 0.5, "--align", "left",
                   "--anim", "turn", "--total", 30, "--fps", 25, "--transparent", "--samples", 1,
                   "--width", 160, "--height", 90, "--render", still, "--report", report, "--strict")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    data = json.loads(report.read_text(encoding="utf-8"))
    letters = data["letters"]
    assert [r["index"] for r in letters] == list(range(8))
    assert [r["word"] for r in letters] == [0, 0, 1, 1, 2, 2, 2, 2]
    assert letters[0]["left"] == pytest.approx(letters[2]["left"], abs=1e-3)
    assert data["frame_end"] - data["rest_frame"] == 30  # 1.2 s at 25 fps
    height = max(r["top"] for r in letters) - min(r["bottom"] for r in letters)
    assert data["view_height"] >= height / 0.8 - 1e-3
    with image.open(still) as picture:
        assert picture.mode == "RGBA"
        alpha = picture.getchannel("A")
        assert alpha.getextrema() == (0, 255)
        left, top, right, bottom = alpha.getbbox()
        assert left > 0 and top > 0 and right < 160 and bottom < 90  # nothing cropped


@pytest.mark.parametrize("options,message", [
    (["--text", "A", "--depth", "0.01", "--bevel", "0.02"], "bevel is more than half"),
    (["--text", "AVATAR", "--font", LIGHT, "--layout", "LAYOUT"], "different font file"),
    (["--text", "AVATAR", "--font", BOLD, "--layout", "LAYOUT", "--tracking", "20"], "no effect"),
    (["--text", "AVATAR", "--text", "TWO", "--font", BOLD, "--layout", "LAYOUT"], "one per line"),
])
def test_cli_reports_bad_input(tmp_path, options, message):
    import fontmetrics

    layout = tmp_path / "layout.json"
    fontmetrics.main(["layout", "--font", str(BOLD), "--text", "AVATAR", "--out", str(layout)])
    options = [layout if option == "LAYOUT" else option for option in options]
    done = blender("--python-exit-code", "1", "--python", ROOT / "scripts" / "build_title.py", "--", *options)
    assert done.returncode == 2 and message in done.stderr
