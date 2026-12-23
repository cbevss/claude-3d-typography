#!/usr/bin/env python3
"""Make an extrusion-ready static font (TrueType or CFF): pin a variable font, remove contour overlaps, subset.

    python prepare_font.py --font InterVariable.ttf --axis wght=700 --axis opsz=32 --out Bold.ttf

Modifying a font is a licence matter: the SIL Open Font License allows it (the result stays under
the OFL and may not use a Reserved Font Name); many commercial licences forbid it.
Requires fontTools and, to remove overlaps, skia-pathops (pip install fonttools skia-pathops).
WOFF2 input also needs brotli.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fontmetrics  # noqa: E402

DEFAULT_RANGES = "20-7E,A0-FF,2013-2014,2018-2019,201C-201D,2022,2026,20AC,2122"


def parse_ranges(text: str) -> list[int]:
    codes: list[int] = []
    for part in text.split(","):
        low, _, high = part.strip().partition("-")
        first, last = int(low, 16), int(high or low, 16)
        if last < first:
            raise ValueError(f"bad range {part!r}")
        codes.extend(range(first, last + 1))
    return codes


def parse_axes(pairs: list[str]) -> dict[str, float]:
    axes = {}
    for pair in pairs:
        tag, sep, value = pair.partition("=")
        if not sep:
            raise ValueError(f"axis {pair!r} must look like wght=700")
        axes[tag] = float(value)
    return axes


def prepare(source: str, out: str, axes: dict[str, float], codes: list[int]) -> None:
    fontmetrics.need_fonttools()
    from fontTools import subset
    from fontTools.ttLib import TTFont

    try:
        import pathops  # noqa: F401
    except ImportError:
        sys.exit("prepare_font: skia-pathops is required to remove overlaps: python -m pip install skia-pathops")
    font = TTFont(source, recalcTimestamp=False)
    if "fvar" in font:
        from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont

        defaults = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
        unknown = set(axes) - set(defaults)
        if unknown:
            sys.exit(f"prepare_font: font has no axis {sorted(unknown)}; it has {sorted(defaults)}")
        font = instantiateVariableFont(font, {**defaults, **axes}, overlap=OverlapMode.REMOVE)
    elif axes:
        sys.exit("prepare_font: --axis given but the font is not variable")
    else:
        from fontTools.ttLib.removeOverlaps import removeOverlaps

        try:
            removeOverlaps(font)  # glyf and, in current fontTools, CFF outlines
        except NotImplementedError as problem:
            sys.exit(f"prepare_font: {problem}; update fontTools for CFF fonts")
    font.flavor = None
    options = subset.Options()
    options.layout_features = ["kern", "liga", "tnum", "case"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    options.recalc_timestamp = False
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=codes)
    subsetter.subset(font)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    font.save(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Instance, de-overlap and subset a font for extrusion.")
    parser.add_argument("--font", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--axis", action="append", default=[], help="variable axis, e.g. wght=700 (repeatable)")
    parser.add_argument("--ranges", default=DEFAULT_RANGES, help="hex code points and ranges to keep")
    args = parser.parse_args(argv)
    if not Path(args.font).is_file():
        sys.exit(f"prepare_font: font file not found: {args.font}")
    try:
        axes, codes = parse_axes(args.axis), parse_ranges(args.ranges)
    except ValueError as problem:
        sys.exit(f"prepare_font: {problem}")
    prepare(args.font, args.out, axes, codes)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
