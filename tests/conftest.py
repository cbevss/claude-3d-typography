import os
import shlex
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
FONTS = ROOT / "templates" / "fonts"
BOLD = FONTS / "Inter-Bold-subset.ttf"
LIGHT = FONTS / "Inter-Light-subset.ttf"


def blender_command() -> list[str] | None:
    """BLENDER_CMD (a full command, e.g. a wrapper) or a blender executable on PATH or in BLENDER."""
    custom = os.environ.get("BLENDER_CMD")
    if custom:
        return shlex.split(custom)
    executable = os.environ.get("BLENDER") or shutil.which("blender")
    return [executable, "-b", "-t", "4"] if executable else None
