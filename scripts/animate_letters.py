"""Keyframe per-letter entrances on objects made by build_title.py.

    blender -b -t 4 title.blend --python-exit-code 1 --python animate_letters.py -- \
        --preset flip --duration 18 --total 36 --order centre --save animated.blend

Every letter ends exactly on its rest transform at frame start + total, then the scene runs on for
the reading hold at the scene's frame rate. Durations are frames, not seconds.
A letter is hidden until its first frame and then simply appears: the presets do not fade. Keys are baked on each
frame, so the motion is identical in any Blender version; delete and re-key if you want to edit.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import typecore  # noqa: E402

PRESETS = {
    "rise": "lifts from below the baseline, ease out",
    "flip": "hinges up from flat on the baseline, slight overshoot",
    "push": "arrives from toward the camera, ease out",
    "turn": "rotates about its vertical axis, slight overshoot",
    "grow": "extrudes in depth from a flat plate",
}


def pose(preset: str, t: float, cap: float) -> dict:
    """Offset from rest at normalised time t; every preset returns the rest pose at t = 1."""
    out = {"location": (0.0, 0.0, 0.0), "rotation": (0.0, 0.0, 0.0), "scale": (1.0, 1.0, 1.0)}
    if preset == "rise":
        out["location"] = (0.0, 0.0, -(1 - typecore.ease_out_cubic(t)) * 1.2 * cap)
    elif preset == "flip":
        out["rotation"] = ((1 - typecore.ease_out_back(t)) * math.radians(90), 0.0, 0.0)
    elif preset == "push":
        out["location"] = (0.0, -(1 - typecore.ease_out_cubic(t)) * 3.0 * cap, 0.0)
    elif preset == "turn":
        out["rotation"] = (0.0, 0.0, (1 - typecore.ease_out_back(t)) * math.radians(-90))
    elif preset == "grow":
        out["scale"] = (1.0, 0.02 + 0.98 * typecore.ease_out_cubic(t), 1.0)
    else:
        raise ValueError(f"unknown preset {preset!r}")
    return out


def animate(objects, preset="rise", duration=18, total=36, order="ltr", seed=1, start=1) -> list[dict]:
    """Key the letters and return each one's start and end frame."""
    offsets = typecore.stagger_frames(len(objects), duration, total, order, seed)
    schedule = []
    for obj, offset in zip(sorted(objects, key=lambda o: o["glyph_index"]), offsets):
        first = start + offset
        rest = (tuple(obj.location), tuple(obj.rotation_euler), tuple(obj.scale))
        cap = obj.get("cap_height", 1.0)
        if first > 1:  # hidden from the start of the scene, also when `start` is later
            for frame, hidden in ((1, True), (first, False)):
                obj.hide_render = obj.hide_viewport = hidden
                obj.keyframe_insert("hide_render", frame=frame)
                obj.keyframe_insert("hide_viewport", frame=frame)
        for step in range(duration + 1):
            values = pose(preset, step / duration, cap)
            obj.location = [r + d for r, d in zip(rest[0], values["location"])]
            obj.rotation_euler = [r + d for r, d in zip(rest[1], values["rotation"])]
            obj.scale = [r * d for r, d in zip(rest[2], values["scale"])]
            for path in ("location", "rotation_euler", "scale"):
                obj.keyframe_insert(path, frame=first + step)
        schedule.append({"index": obj["glyph_index"], "start": first, "end": first + duration})
    return schedule


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--duration", type=int, default=18, help="frames for one letter")
    parser.add_argument("--total", type=int, default=36, help="frames until the last letter has landed")
    parser.add_argument("--order", default="ltr", choices=("ltr", "rtl", "centre", "random"))
    parser.add_argument("--seed", type=int, default=1)


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="animate_letters.py", description="Animate the letters in the open .blend.",
                                     epilog="presets: " + "; ".join(f"{k}: {v}" for k, v in PRESETS.items()))
    parser.add_argument("--preset", default="rise", choices=sorted(PRESETS))
    add_arguments(parser)
    parser.add_argument("--save", required=True, help="output .blend")
    args = parser.parse_args(argv)
    import bpy

    letters = [o for o in bpy.context.scene.objects if "glyph_index" in o]
    if not letters:
        print("animate_letters: no objects with glyph_index; build them with build_title.py --save", file=sys.stderr)
        return 2
    if any(o.animation_data and o.animation_data.action for o in letters):
        print("animate_letters: letters are already animated; start from the static .blend", file=sys.stderr)
        return 2
    try:
        schedule = animate(letters, args.preset, args.duration, args.total, args.order, args.seed)
    except ValueError as problem:
        print(f"animate_letters: {problem}", file=sys.stderr)
        return 2
    scene = bpy.context.scene
    landed = max(s["end"] for s in schedule)
    words = len({o["glyph_word"] for o in letters})
    hold = math.ceil(typecore.reading_hold_seconds("w " * words) * scene.render.fps / scene.render.fps_base)
    scene.frame_start, scene.frame_end = 1, landed + hold
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save).resolve()))
    print(f"animate_letters: {len(schedule)} letters, at rest on frame {landed}, ends {scene.frame_end}, saved {args.save}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
