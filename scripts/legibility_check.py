#!/usr/bin/env python3
"""Check extrusion depth, bevel and view angle against stroke width before rendering.

    python legibility_check.py --font Font.ttf --cap-height 1.0 --depth 0.2 --bevel 0.008 \
        --yaw 25 --pitch 8 --view-height 3.0 --frame-height 1080

--cap-height, --depth (front face to back face), --bevel, --offset and --view-height share one
scene unit. Without --font give --stem (and optionally --counter) in that unit. Exit code 1 on any
failure (or any warning with --strict). The thresholds are house limits, printed with the result.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import typecore  # noqa: E402


def colour(text: str) -> tuple[float, float, float]:
    value = text.lstrip("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("colours are #rrggbb")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def evaluate(*, stem, crossbar, counter, depth, bevel, offset, yaw, pitch, view_height=None,
             frame_height=1080, face=None, side=None, background=None) -> list[dict]:
    """One record per check: name, value, limit, status (pass, warn or fail) and advice."""
    results = []

    def add(name, value, limit, status, advice):
        results.append({"check": name, "value": round(value, 3), "limit": limit, "status": status,
                        "advice": "" if status == "pass" else advice})

    for axis, angle, stroke in (("yaw", yaw, stem), ("pitch", pitch, crossbar)):
        ratio = typecore.side_wall_ratio(depth, stroke, angle)
        status = "pass" if ratio <= typecore.SIDE_COMFORT else "warn" if ratio <= typecore.SIDE_LIMIT else "fail"
        add(f"side wall / stroke ({axis} {angle:g} deg)", ratio, f"<= {typecore.SIDE_COMFORT}", status,
            f"depth <= {typecore.max_depth_for_angle(stroke, angle):.4g}, or turn the text less")
    if counter:
        covered = typecore.side_wall_ratio(depth, counter, yaw)
        add("side wall / o counter width", covered, "< 0.5",
            "pass" if covered < 0.5 else "warn" if covered < 1 else "fail",
            "less depth, less yaw, a wider or lighter face, or darker side material")
    thinnest = min(stem, crossbar)
    if bevel or offset:
        flat = typecore.flat_face_fraction(thinnest, offset)
        add("flat face left on the thinnest stroke", flat, f">= {typecore.FLAT_FACE_MIN}",
            "pass" if flat >= typecore.FLAT_FACE_MIN else "warn" if flat > 0 else "fail",
            f"inward offset no more than {thinnest * (1 - typecore.FLAT_FACE_MIN) / 2:.4g}")
        change = abs(2 * typecore.outline_growth(bevel, offset) / thinnest)
        add("stroke weight change from bevel and offset", change, "<= 0.1",
            "pass" if change <= 0.1 else "warn" if change <= 0.25 else "fail",
            "use a smaller bevel or a lighter weight; offset = -bevel keeps the weight but can fold tight joins")
    if view_height:
        for label, length, minimum in (("thinnest stroke, px", thinnest, typecore.MIN_STEM_PX),
                                       ("o counter, px", counter, typecore.MIN_COUNTER_PX)):
            if length:
                size = typecore.pixels(length, frame_height, view_height)
                add(label, size, f">= {minimum}", "pass" if size >= minimum else "fail",
                    "set the type larger or choose a heavier or more open face")
        if bevel:
            size = typecore.pixels(bevel, frame_height, view_height)
            add("bevel radius, px", size, ">= 1.5", "pass" if size >= 1.5 else "warn",
                "a bevel under 1.5 px shimmers in motion; widen it or remove it")
    for label, other in (("face / side contrast", side), ("face / background contrast", background)):
        if face and other:
            ratio = typecore.contrast_ratio(face, other)
            add(label, ratio, f">= {typecore.MIN_CONTRAST}",
                "pass" if ratio >= typecore.MIN_CONTRAST else "warn",
                "separate the values with lighting or material, not only hue")
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check 3D type proportions for legibility.")
    parser.add_argument("--font", help="measure stem, crossbar and counter from this font (needs fontTools)")
    parser.add_argument("--cap-height", type=float, default=1.0, help="cap height in scene units")
    parser.add_argument("--stem", type=float, help="upright stroke width in scene units")
    parser.add_argument("--crossbar", type=float, help="horizontal stroke width (default: stem)")
    parser.add_argument("--counter", type=float, help="width of the o counter")
    parser.add_argument("--depth", type=float, required=True, help="front face to back face")
    parser.add_argument("--bevel", type=float, default=0.0)
    parser.add_argument("--offset", type=float, default=0.0, help="Blender curve offset (negative is inward)")
    parser.add_argument("--yaw", type=float, default=0.0, help="view angle off the face normal, sideways")
    parser.add_argument("--pitch", type=float, default=0.0, help="view angle off the face normal, vertical")
    parser.add_argument("--view-height", type=float, help="frame height at the text plane, scene units")
    parser.add_argument("--frame-height", type=int, default=1080)
    parser.add_argument("--face", type=colour, help="rendered face colour #rrggbb")
    parser.add_argument("--side", type=colour, help="rendered side colour #rrggbb")
    parser.add_argument("--background", type=colour, help="background colour #rrggbb")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    stem, crossbar, counter = args.stem, args.crossbar, args.counter
    if args.font:
        import fontmetrics

        measured = fontmetrics.proportions(fontmetrics.open_font(args.font))
        scale = args.cap_height / measured["cap_height"]
        stem = stem or measured["stem"] * scale
        crossbar = crossbar or measured["crossbar"] * scale
        counter = counter or measured["o_counter"] * scale
    if not stem:
        parser.error("give --font or --stem")
    try:
        results = evaluate(stem=stem, crossbar=crossbar or stem, counter=counter, depth=args.depth,
                           bevel=args.bevel, offset=args.offset, yaw=args.yaw, pitch=args.pitch,
                           view_height=args.view_height, frame_height=args.frame_height,
                           face=args.face, side=args.side, background=args.background)
    except ValueError as problem:
        parser.error(str(problem))
    bad = [r for r in results if r["status"] == "fail" or (args.strict and r["status"] == "warn")]
    if args.json:
        print(json.dumps({"stem": stem, "crossbar": crossbar or stem, "counter": counter,
                          "results": results, "ok": not bad}, indent=2))
    else:
        print(f"stem {stem:.4g}  crossbar {crossbar or stem:.4g}  counter {counter or 0:.4g}  depth {args.depth:g}")
        for r in results:
            print(f"{r['status']:<5} {r['check']}: {r['value']} (limit {r['limit']}) {r['advice']}".rstrip())
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
