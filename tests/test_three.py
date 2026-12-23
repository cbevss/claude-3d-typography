"""Renders the Three.js example headlessly. Skipped until `npm install` has been run in its folder."""
import json
import shutil
import subprocess

import pytest

from conftest import BOLD, ROOT

EXAMPLE = ROOT / "examples" / "intermediate" / "three-title"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not (EXAMPLE / "node_modules" / "playwright-core").is_dir(),
    reason="Node dependencies of the Three.js example are not installed")


def test_render_and_kerning_agree_with_python(tmp_path):
    done = subprocess.run([shutil.which("node"), "capture.mjs", str(tmp_path / "t.png")], cwd=EXAMPLE,
                          capture_output=True, text=True, timeout=180)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["letters"] == 8 and result["groups"] == [0, 1]
    assert result["depth"] == pytest.approx(0.22, abs=1e-3)
    assert result["externalRequests"] == [] and result["consoleErrors"] == []
    import fontmetrics

    layout = fontmetrics.layout(fontmetrics.open_font(BOLD), "WAVEFORM")
    assert result["pens"] == pytest.approx([g["x"] for g in layout["letters"]])
    assert (tmp_path / "t.png").stat().st_size > 5000
