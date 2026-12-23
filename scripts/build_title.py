"""Build a 3D title in Blender: separate kerned letters, bevel, materials, camera, lights, render.

    python fontmetrics.py layout --font Font.ttf --text "AVATAR" --out layout.json
    blender -b -t 4 --python-exit-code 1 --python build_title.py -- --text "AVATAR" \
        --font Font.ttf --layout layout.json --depth 0.2 --bevel 0.008 --render title.png

Sizes are scene units: --cap-height 1 makes capitals one unit tall. --depth is front face to back
face. Without --font the built-in Bfont is used; without --layout the advances are Blender's,
which ignore the font's kerning table. For several lines repeat --text (and --layout, one each, same
order); --line-scale sizes them. Run with --help after `--` for every option.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import animate_letters  # noqa: E402
import typecore  # noqa: E402

DEFAULT_LOOK = {
    "view_transform": "Standard",
    "background": "#101318",
    "world_strength": 1.0,
    "face": {"colour": "#f2efe8", "roughness": 0.45, "metallic": 0.0},
    "bevel": {"colour": "#ffffff", "roughness": 0.2, "metallic": 0.0},
    "side": {"colour": "#3a4658", "roughness": 0.55, "metallic": 0.0},
    "lights": [
        {"name": "key", "position": [-3.0, -4.0, 3.0], "size": 3.0, "power": 300.0, "colour": "#fff4e6"},
        {"name": "fill", "position": [4.0, -3.5, 0.5], "size": 4.0, "power": 90.0, "colour": "#dce8ff"},
        {"name": "rim", "position": [2.0, 2.5, 3.0], "size": 1.5, "power": 220.0, "colour": "#ffffff"},
    ],
}


def linear(hex_colour: str) -> tuple[float, float, float]:
    """sRGB #rrggbb to the linear values Blender colour sockets expect."""
    value = hex_colour.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"colour {hex_colour!r} must be #rrggbb")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)


def load_look(path: str | None) -> dict:
    if not path:
        return DEFAULT_LOOK
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = set(DEFAULT_LOOK) - set(data)
    if missing:
        raise ValueError(f"look file lacks {sorted(missing)}")
    return data


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="build_title.py", description="Build and render a 3D title.")
    p.add_argument("--text", required=True, action="append", help="one line; repeat for more lines, top first")
    p.add_argument("--font", help="TTF or OTF file (default: Blender's built-in Bfont)")
    p.add_argument("--layout", action="append", default=[],
                   help="JSON from fontmetrics.py layout, for font kerning and tracking; one per --text")
    p.add_argument("--line-scale", type=float, nargs="+", help="cap height of each line relative to --cap-height")
    p.add_argument("--leading", type=float, default=1.4,
                   help="baseline to baseline, in the mean cap height of the two lines")
    p.add_argument("--align", default="centre", choices=("centre", "left", "right"))
    p.add_argument("--tracking", type=float, default=0.0, help="approximate, only without --layout")
    p.add_argument("--cap-height", type=float, default=1.0)
    p.add_argument("--depth", type=float, default=0.2, help="front face to back face")
    p.add_argument("--bevel", type=float, default=0.008, help="bevel radius; 0 for none")
    weight = p.add_mutually_exclusive_group()
    weight.add_argument("--offset", type=float, default=0.0, help="curve offset; 0 lets the bevel add weight")
    weight.add_argument("--keep-weight", action="store_true",
                        help="offset = -bevel; check the report, tight joins can fold")
    p.add_argument("--bevel-resolution", type=int, default=3)
    p.add_argument("--curve-resolution", type=int, default=12)
    p.add_argument("--voxel", type=float, help="voxel remesh size, for letters that will be deformed")
    p.add_argument("--look", help="look JSON (see templates/looks)")
    p.add_argument("--yaw", type=float, default=18.0, help="camera angle off the face, sideways")
    p.add_argument("--pitch", type=float, default=6.0, help="camera angle above the face normal")
    p.add_argument("--focal", type=float, default=85.0, help="lens in mm")
    p.add_argument("--fill", type=float, default=0.8, help="largest share of the frame width or height the title takes")
    p.add_argument("--anim", choices=sorted(animate_letters.PRESETS), help="key a per-letter entrance")
    animate_letters.add_arguments(p)
    p.add_argument("--render", help="PNG for one frame")
    p.add_argument("--render-frames", help="folder for a PNG sequence of the animation")
    p.add_argument("--frame", type=int, help="frame for --render (default: the rest frame)")
    p.add_argument("--every", type=int, default=1, help="render every Nth frame of the sequence")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--fps", type=int, default=24, help="sets the scene rate and the length of the hold")
    p.add_argument("--transparent", action="store_true", help="RGBA frames without the background, for compositing")
    p.add_argument("--save", help="write a .blend")
    p.add_argument("--report", help="write the build report as JSON")
    p.add_argument("--strict", action="store_true", help="exit 3 if any letter is not watertight")
    return p


def material(name: str, spec: dict):
    import bpy

    result = bpy.data.materials.new(name)
    if result.node_tree is None:  # before 5.0 materials start without nodes
        result.use_nodes = True
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*linear(spec["colour"]), 1.0)
    shader.inputs["Roughness"].default_value = spec["roughness"]
    shader.inputs["Metallic"].default_value = spec["metallic"]
    return result


def reflection_world(world, look: dict) -> None:
    """Flat colour for the camera, a gradient for everything that reflects the world.

    Metal type is mostly a picture of its surroundings; a black room gives flat faces and black walls.
    """
    tree = world.node_tree
    nodes, links = tree.nodes, tree.links
    spec = look["reflections"]
    coordinates = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coordinates.outputs["Generated"], split.inputs[0])
    remap = nodes.new("ShaderNodeMapRange")
    remap.inputs["From Min"].default_value, remap.inputs["From Max"].default_value = spec.get("range", [-0.5, 0.7])
    # A flat face mirrors a narrow cone, so a purely vertical gradient tints it one tone. `sweep` tilts the
    # gradient sideways, which lets the tone change along the word.
    tilt = nodes.new("ShaderNodeMath")
    tilt.operation = "MULTIPLY_ADD"
    links.new(split.outputs["X"], tilt.inputs[0])
    tilt.inputs[1].default_value = spec.get("sweep", 0.0)
    links.new(split.outputs["Z"], tilt.inputs[2])
    links.new(tilt.outputs["Value"], remap.inputs["Value"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*linear(spec["low"]), 1.0)
    ramp.color_ramp.elements[1].color = (*linear(spec["high"]), 1.0)
    links.new(remap.outputs["Result"], ramp.inputs["Fac"])
    room = nodes.new("ShaderNodeBackground")
    links.new(ramp.outputs["Color"], room.inputs["Color"])
    room.inputs["Strength"].default_value = spec["strength"]
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(room.outputs["Background"], mix.inputs[1])
    links.new(nodes["Background"].outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["World Output"].inputs["Surface"])


def stage(look: dict, args, width: float, cap: float, low: float = 0.0, high: float | None = None) -> float:
    """World, area lights and a camera framed on the title; returns the frame height at the title.

    `cap` scales the lights; `low` and `high` are the vertical extent to centre on and fit.
    """
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    world = bpy.data.worlds.new("backdrop")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (*linear(look["background"]), 1.0)
    background.inputs["Strength"].default_value = look["world_strength"]
    if look.get("reflections"):
        reflection_world(world, look)
    scene.view_settings.view_transform = look["view_transform"]

    high = cap if high is None else high
    target = Vector((0.0, 0.0, (low + high) / 2))
    reach = max(cap, width / 5)  # a long line needs the lights further out to stay even
    for spec in look["lights"]:
        data = bpy.data.lights.new(spec["name"], "AREA")
        data.shape = "SQUARE"
        data.size = spec["size"] * reach
        data.energy = spec["power"] * reach * reach  # inverse square: same exposure at any scale
        data.color = linear(spec["colour"])
        light = bpy.data.objects.new(spec["name"], data)
        light.location = Vector(spec["position"]) * reach + Vector((0.0, 0.0, target.z - cap / 2))
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)

    camera = bpy.data.cameras.new("camera")
    camera.lens, camera.sensor_width = args.focal, 36.0
    camera.sensor_fit = "HORIZONTAL"
    aspect = args.width / args.height
    frame_width = max(width, (high - low) * aspect) / args.fill  # short words are limited by height
    distance = frame_width * args.focal / 36.0
    yaw, pitch = math.radians(args.yaw), math.radians(args.pitch)
    direction = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    eye = bpy.data.objects.new("camera", camera)
    eye.location = target + direction * distance
    eye.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.clip_end = max(1000.0, distance * 4)
    scene.collection.objects.link(eye)
    scene.camera = eye
    return frame_width / aspect


def check_layouts(args) -> list:
    """Load one layout per line and refuse one that was made from a different font file."""
    if not args.layout:
        return [None] * len(args.text)
    if len(args.layout) != len(args.text):
        raise ValueError(f"{len(args.text)} --text but {len(args.layout)} --layout; give one per line, in order")
    if args.tracking:
        raise ValueError("--tracking has no effect with --layout; set it in fontmetrics.py layout")
    layouts = [json.loads(Path(path).read_text(encoding="utf-8")) for path in args.layout]
    digest = hashlib.sha256(Path(args.font).read_bytes()).hexdigest() if args.font else None
    for path, layout in zip(args.layout, layouts):
        if layout.get("font_sha256", digest) != digest:
            raise ValueError(f"{path} was made from a different font file; run fontmetrics.py layout again")
    return layouts


def build_lines(args, font, materials, layouts):
    """One build_letters call per line, stacked by leading; letter and word numbers run on across lines."""
    import bpytype

    scales = args.line_scale or [1.0] * len(args.text)
    if len(scales) != len(args.text) or min(scales) <= 0:
        raise ValueError("--line-scale needs one positive number per --text")
    lines, baseline = [], 0.0
    for i, (text, layout, scale) in enumerate(zip(args.text, layouts, scales)):
        if i:
            baseline -= args.leading * args.cap_height * (scale + scales[i - 1]) / 2
        root, letters, report = bpytype.build_letters(
            text, font, cap_height=args.cap_height * scale, depth=args.depth, bevel=args.bevel,
            offset=-args.bevel if args.keep_weight else args.offset, materials=materials,
            bevel_resolution=args.bevel_resolution, curve_resolution=args.curve_resolution,
            layout=layout, voxel=args.voxel, tracking=args.tracking)
        root.location.z = baseline
        lines.append((root, letters, report))
    width = max(report["width"] for _, _, report in lines)
    objects, records, words = [], [], 0
    for i, (root, letters, report) in enumerate(lines):
        slack = (width - report["width"]) / 2
        root.location.x = {"centre": 0.0, "left": -slack, "right": slack}[args.align]
        for obj, record in zip(letters, report["letters"]):
            record["index"], record["line"] = len(objects), i
            record["word"] += words
            for key in ("x", "left", "right"):
                record[key] = round(record[key] + root.location.x, 5)
            for key in ("bottom", "top"):
                record[key] = round(record[key] + root.location.z, 5)
            obj["glyph_index"], obj["glyph_word"], obj["glyph_line"] = record["index"], record["word"], i
            objects.append(obj)
            records.append(record)
        words += len(args.text[i].split())
    merged = dict(lines[0][2], width=width, letters=records)
    return objects, merged


def render_settings(args) -> None:
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 0
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    transparent = getattr(args, "transparent", False)
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.render.fps = getattr(args, "fps", 24)
    scene.render.fps_base = 1.0


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = parser().parse_args(argv)
    import bpy

    import bpytype

    try:
        look = load_look(args.look)
        for path in (args.font, *args.layout):
            if path and not Path(path).is_file():
                raise ValueError(f"file not found: {path}")
        layouts = check_layouts(args)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        font = bpytype.load_font(str(Path(args.font).resolve()) if args.font else None)
        materials = [material(k, look[k]) for k in ("face", "bevel", "side")]
        letters, report = build_lines(args, font, materials, layouts)
        schedule = []
        if args.anim:
            schedule = animate_letters.animate(letters, args.anim, args.duration, args.total,
                                               args.order, args.seed)
    except (ValueError, OSError) as problem:
        print(f"build_title: {problem}", file=sys.stderr)
        return 2

    scene = bpy.context.scene
    last = max((s["end"] for s in schedule), default=1)
    hold = math.ceil(typecore.reading_hold_seconds(" ".join(args.text)) * args.fps) if schedule else 0
    scene.frame_start, scene.frame_end = 1, last + hold
    view_height = stage(look, args, report["width"], args.cap_height,
                        min(0.0, *(r["bottom"] for r in report["letters"])),
                        max(args.cap_height, *(r["top"] for r in report["letters"])))
    render_settings(args)
    report.update({"text": "\n".join(args.text), "view_height": round(view_height, 4),
                   "bevel_px": round(typecore.pixels(args.bevel, args.height, view_height), 2), "fps": args.fps,
                   "font": Path(args.font).name if args.font else "Bfont (built in)",
                   "rest_frame": last, "frame_end": scene.frame_end, "schedule": schedule,
                   "blender": bpy.app.version_string})
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.save:
        Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save).resolve()))
    if args.render:
        scene.frame_set(args.frame or last)
        scene.render.filepath = str(Path(args.render).resolve())
        bpy.ops.render.render(write_still=True)
    if args.render_frames:
        folder = Path(args.render_frames).resolve()
        for frame in range(1, last + 1):
            if (frame - 1) % args.every and frame != last:
                continue
            scene.frame_set(frame)
            scene.render.filepath = str(folder / f"frame_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    broken = [r["char"] for r in report["letters"] if r["non_manifold_edges"]]
    print(f"build_title: {len(letters)} letters, width {report['width']}, view height {view_height:.3f}, "
          f"non-watertight: {''.join(broken) or 'none'}")
    return 3 if broken and args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
