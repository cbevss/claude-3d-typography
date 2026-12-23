#!/usr/bin/env python3
"""Regenerate the Blender previews in assets/previews from this repository's scripts.

    python examples/make_previews.py                      # blender on PATH
    BLENDER=/path/to/blender python examples/make_previews.py

Needs Blender, fontTools and Pillow. Takes a few minutes on a CPU. The Three.js preview comes
from examples/intermediate/three-title/capture.mjs.
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
BOLD = ROOT / "templates" / "fonts" / "Inter-Bold-subset.ttf"
LIGHT = ROOT / "templates" / "fonts" / "Inter-Light-subset.ttf"
LOOKS = ROOT / "templates" / "looks"


def run(command: list) -> str:
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    if done.returncode:
        sys.exit(f"make_previews: command failed ({done.returncode}):\n{done.stdout[-3000:]}\n{done.stderr[-3000:]}")
    return done.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate the Blender preview images.")
    parser.add_argument("--blender", default=None,
                        help="command that starts Blender in the background (default: $BLENDER -b -t 4)")
    parser.add_argument("--only", nargs="*", help="hero looks kerning depth flip endcard")
    args = parser.parse_args()
    blender = shlex.split(args.blender, posix=os.name != "nt") if args.blender else [
        os.environ.get("BLENDER", "blender"), "-b", "-t", "4"]
    from PIL import Image, ImageDraw

    out = ROOT / "assets" / "previews"
    out.mkdir(parents=True, exist_ok=True)
    wanted = set(args.only or ["hero", "looks", "kerning", "depth", "flip", "endcard"])

    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)

        def script(path, *options):
            return run([*blender, "--python-exit-code", "1", "--python", path, "--", *options])

        def layout(name, text, font=BOLD, tracking=0):
            target = tmp / f"{name}.json"
            run([sys.executable, SCRIPTS / "fontmetrics.py", "layout", "--font", font, "--text", text,
                 "--tracking", tracking, "--out", target])
            return target

        def title(name, text, *options, font=BOLD, tracking=30, kerned=True):
            target = tmp / f"{name}.png"
            extra = ["--layout", layout(name, text, font, tracking)] if kerned else []
            script(SCRIPTS / "build_title.py", "--text", text, "--font", font, *extra, "--render", target, *options)
            return target

        def jpeg(source, name):
            Image.open(source).convert("RGB").save(out / name, quality=88, optimize=True, progressive=True)

        def stack(images, labels, name, width=640, columns=1):
            cells = [Image.open(p).convert("RGB") for p in images]
            cells = [c.resize((width, round(c.height * width / c.width)), Image.LANCZOS) for c in cells]
            height = cells[0].height + 24
            rows = -(-len(cells) // columns)
            sheet = Image.new("RGB", (width * columns, height * rows), (30, 31, 36))
            draw = ImageDraw.Draw(sheet)
            for i, cell in enumerate(cells):
                x, y = (i % columns) * width, (i // columns) * height
                sheet.paste(cell, (x, y + 24))
                draw.text((x + 8, y + 7), labels[i], fill=(240, 240, 240))
            sheet.save(out / name, quality=88, optimize=True)

        if "hero" in wanted:
            jpeg(title("hero", "DIMENSION", "--look", LOOKS / "brass.json", "--yaw", 20, "--pitch", 7,
                       "--depth", 0.22, "--bevel", 0.016, "--samples", 96), "hero-brass.jpg")
        if "looks" in wanted:
            stack([title("dark", "Type & Depth", "--look", LOOKS / "studio-dark.json", "--samples", 48),
                   title("paper", "Type & Depth", "--look", LOOKS / "paper-light.json", "--samples", 48)],
                  ["studio-dark.json", "paper-light.json"], "looks.jpg", columns=2, width=480)
        if "kerning" in wanted:
            flat = ["--yaw", 0, "--pitch", 0, "--depth", 0.1, "--height", 260, "--width", 960, "--samples", 32]
            stack([title("nokern", "AVATAR To. LT", *flat, tracking=0, kerned=False),
                   title("kern", "AVATAR To. LT", *flat, tracking=0)],
                  ["Blender text object advances: the font's kerning table is not applied",
                   "fontmetrics.py layout: GPOS kerning applied"], "kerning.jpg", width=960)
        if "depth" in wanted:
            cells, labels = [], []
            for depth in (0.08, 0.3, 0.8):
                cells.append(title(f"d{int(depth * 100)}", "Readable", "--depth", depth, "--yaw", 32,
                                   "--pitch", 10, "--height", 360, "--width", 640, "--samples", 32,
                                   font=LIGHT))
                checked = subprocess.run(
                    [sys.executable, str(SCRIPTS / "legibility_check.py"), "--font", str(LIGHT), "--depth",
                     str(depth), "--yaw", "32", "--pitch", "10", "--json"], capture_output=True, text=True)
                import json
                first = json.loads(checked.stdout)["results"][0]
                labels.append(f"depth {depth} x cap: side/stroke {first['value']} at 32 deg yaw ({first['status']})")
            stack(cells, labels, "depth-legibility.jpg", width=480, columns=3)
        if "flip" in wanted:
            frames = tmp / "flip"
            script(SCRIPTS / "build_title.py", "--text", "FLIP IN", "--font", BOLD, "--layout",
                   layout("flip", "FLIP IN", tracking=40), "--anim", "flip", "--order", "centre",
                   "--duration", 18, "--total", 34, "--render-frames", frames, "--every", 2,
                   "--width", 640, "--height", 360, "--samples", 24)
            run([sys.executable, SCRIPTS / "frames_to_preview.py", "--frames", frames, "--gif",
                 out / "flip-entrance.gif", "--width", 480, "--fps", 12])
        if "endcard" in wanted:
            card = ROOT / "examples" / "advanced" / "end_card.py"
            layouts = [layout("name", "NORTHLINE", tracking=60), layout("line", "made to be read", LIGHT, 40)]
            frames = tmp / "card"
            script(card, "--layouts", *layouts, "--render-frames", frames, "--every", 2,
                   "--width", 640, "--height", 360, "--samples", 32)
            run([sys.executable, SCRIPTS / "frames_to_preview.py", "--frames", frames, "--gif",
                 out / "end-card.gif", "--width", 480, "--fps", 12])
            pair = []
            for name, extra in (("raw", ["--compare"]), ("voxel", [])):
                target = tmp / f"bend-{name}.png"
                script(card, "--layouts", *layouts, "--render", target, "--frame", 9, "--samples", 48, *extra)
                crop = Image.open(target).crop((150, 150, 870, 330))
                crop.save(target)
                pair.append(target)
            stack(pair, ["bent raw text triangulation: facets across N, L and E",
                         "voxel remesh first (0.012), then bend"], "bend-remesh.jpg", width=720)
    print("make_previews: done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
