"""End card: a brass wordmark unrolls from a curve while the line under it rises letter by letter.

    python scripts/fontmetrics.py layout --font templates/fonts/Inter-Bold-subset.ttf \
        --text NORTHLINE --tracking 60 --out out/name.json
    python scripts/fontmetrics.py layout --font templates/fonts/Inter-Light-subset.ttf \
        --text "made to be read" --tracking 40 --out out/line.json
    blender -b -t 4 --python-exit-code 1 --python examples/advanced/end_card.py -- \
        --layouts out/name.json out/line.json --render out/end_card.png

The wordmark is joined into one voxel-remeshed mesh because a bend needs evenly spaced vertices
along the line; --compare builds it from the raw text triangulation instead, to show why.
NORTHLINE is a fictional name.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import animate_letters  # noqa: E402
import build_title  # noqa: E402
import typecore  # noqa: E402

NAME_FRAMES, LINE_START, LINE_TOTAL, FPS = 30, 19, 24, 24
BEND_DEGREES = 150.0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="end_card.py", description="Animated brass end card.")
    parser.add_argument("--layouts", nargs=2, required=True, metavar=("NAME_JSON", "LINE_JSON"))
    parser.add_argument("--render", help="PNG of one frame")
    parser.add_argument("--frame", type=int, help="frame for --render (default: last)")
    parser.add_argument("--render-frames", help="folder for a PNG sequence")
    parser.add_argument("--every", type=int, default=2)
    parser.add_argument("--compare", action="store_true", help="skip the remesh to show the artefacts")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--samples", type=int, default=48)
    args = parser.parse_args(argv)

    import bmesh
    import bpy

    import bpytype

    bpy.ops.wm.read_factory_settings(use_empty=True)
    look = build_title.load_look(str(ROOT / "templates" / "looks" / "brass.json"))
    materials = [build_title.material(k, look[k]) for k in ("face", "bevel", "side")]
    name, line = (json.loads(Path(p).read_text(encoding="utf-8")) for p in args.layouts)
    bold = bpytype.load_font(str(ROOT / "templates" / "fonts" / "Inter-Bold-subset.ttf"))
    light = bpytype.load_font(str(ROOT / "templates" / "fonts" / "Inter-Light-subset.ttf"))

    # Wordmark: one object, so the bend acts on the whole line.
    root, letters, report = bpytype.build_letters(name["text"], bold, cap_height=1.0, depth=0.18, bevel=0.008,
                                                  materials=materials, layout=name)
    joined = bmesh.new()
    for obj in letters:
        piece = obj.data.copy()
        piece.transform(obj.matrix_basis)
        joined.from_mesh(piece)
        bpy.data.meshes.remove(piece)
    mesh = bpy.data.meshes.new("wordmark")
    joined.to_mesh(mesh)
    joined.free()
    for obj in letters:
        bpy.data.objects.remove(obj)
    mesh.materials.clear()
    if not args.compare:
        mesh = bpytype.remeshed(mesh, 0.012)  # about one seventeenth of the 0.2 stem
    mesh.transform(bpytype.UP.inverted())  # shade() reads face direction in text space
    bpytype.shade(mesh, materials)
    mesh.transform(bpytype.UP)
    wordmark = bpy.data.objects.new("wordmark", mesh)
    wordmark.parent = root
    bpy.context.scene.collection.objects.link(wordmark)
    bend = wordmark.modifiers.new("unroll", "SIMPLE_DEFORM")
    bend.deform_method = "BEND"
    bend.deform_axis = "Z"
    for frame in range(1, NAME_FRAMES + 1):
        bend.angle = math.radians(BEND_DEGREES) * (1 - typecore.ease_out_cubic((frame - 1) / (NAME_FRAMES - 1)))
        bend.keyframe_insert("angle", frame=frame)

    # Sub-line: separate letters, smaller, no bevel (it would be under a pixel).
    sub_root, sub_letters, _ = bpytype.build_letters(line["text"], light, cap_height=0.36, depth=0.04, bevel=0.0,
                                                     materials=materials, layout=line)
    sub_root.location.z = -0.8
    animate_letters.animate(sub_letters, "rise", duration=14, total=LINE_TOTAL, order="centre", start=LINE_START)

    scene = bpy.context.scene
    landed = LINE_START + LINE_TOTAL
    hold = math.ceil(typecore.reading_hold_seconds(name["text"] + " " + line["text"]) * FPS)
    scene.frame_start, scene.frame_end = 1, landed + hold
    shot = argparse.Namespace(width=args.width, height=args.height, samples=args.samples,
                              focal=85.0, fill=0.74, yaw=10.0, pitch=4.0)
    build_title.stage(look, shot, report["width"], 0.4)
    build_title.render_settings(shot)
    if args.render:
        scene.frame_set(args.frame or landed)
        scene.render.filepath = str(Path(args.render).resolve())
        bpy.ops.render.render(write_still=True)
    if args.render_frames:
        folder = Path(args.render_frames).resolve()
        for frame in sorted(set(range(1, landed + 1, args.every)) | {landed}):
            scene.frame_set(frame)
            scene.render.filepath = str(folder / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    print(f"end_card: {len(mesh.vertices)} wordmark vertices, lands on frame {landed}, ends {scene.frame_end}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
